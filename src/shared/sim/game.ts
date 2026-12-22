import { NET, Q, TICK_MS } from '../config.ts';
import type { Entities, Json } from '../entities.ts';
import { cellOf, cellX, cellY, FACING_DX, FACING_DY, inGrid, standCells } from '../grid.ts';
import { canReach } from '../levels/parse.ts';
import { Terrain } from '../levels/terrain.ts';
import type { LevelDef, LevelMap, Station } from '../levels/types.ts';
import {
  cellAt,
  type Motion,
  motionAtCell,
  pathClear,
  planInteract,
  planMove,
  poseAt,
  settle,
} from '../motion.ts';
import type { ChefStats, GameEvent } from '../protocol.ts';

import { heatOf, isWare } from './cooking.ts';
import { Kitchen, type Outcome, type StationState } from './kitchen.ts';
import { type LevelPlan, planLevel, priceOfId, starsFor, tipFor } from './orders.ts';
import { RULES } from './rules.ts';
import {
  type BoardWire,
  type ChefWire,
  type EventMap,
  emptyStats,
  type Item,
  type OrderWire,
  type StationWire,
  type TerrainWire,
} from './types.ts';

/**
 * 一局遊戲的權威模擬。只依 tick 前進，不碰時間、網路、畫面，所以能在 Durable Object、
 * 測試、客戶端裡跑出同樣結果。整個狀態可以轉成 JSON 存起來再接著跑。
 */
export interface ChefState {
  seat: number;
  m: Motion;
  /** 走到後要動手的工作站。had = 出發時那裡有東西可拿 */
  goal: { id: string; at: number; had: boolean } | null;
  hold: Item | null;
  /** 正在做的工作站（切、洗、滅火） */
  job: string | null;
  /** 按住動作鈕（RULES.autoWork = false 時才需要） */
  acting: boolean;
  /** 移動起點最多只能往回推到這個 tick（上次改變路線或動手的時間） */
  fence: number;
  /** 斷線太久：手上的東西要放到檯面給隊友 */
  dropping: boolean;
  stats: ChefStats;
}

interface OrderState {
  id: number;
  r: string;
  b: number;
  n: number;
  /** 過期 tick；尚未開始計時為 null */
  d: number | null;
}

export interface GameSave {
  v: 1;
  level: string;
  crew: number;
  tick: number;
  start: number | null;
  chefs: ChefState[];
  stations: [string, StationState][];
  orders: OrderState[];
  /** 下一張要出的單 */
  next: number;
  earned: number;
  served: number;
  missed: number;
  /** 盤子回來的 tick */
  returning: number[];
  terrain: TerrainWire;
  over: boolean;
}

export interface GameSummary {
  score: number;
  stars: number;
  marks: [number, number, number];
  served: number;
  missed: number;
  stats: Record<string, ChefStats>;
}

const BACKDATE_TICKS = Math.floor(NET.backdateMaxMs / TICK_MS);
/** 第 1 關教學：太久沒送出第一道菜也要開始計時，房間才不會永遠掛著 */
const TEACH_LIMIT_TICKS = Math.round((5 * 60_000) / TICK_MS);
/** 所有單都處理完後，留一點時間看完最後的金幣動畫再結束 */
const WRAP_UP_TICKS = Math.round(2000 / TICK_MS);

export class Game {
  readonly map: LevelMap;
  readonly terrain: Terrain;
  readonly plan: LevelPlan;
  readonly chefs = new Map<number, ChefState>();
  readonly kitchen: Kitchen;
  tick = 0;
  over = false;
  /** 關卡開始計時的 tick */
  private start: number | null;
  private readonly length: number;
  private orders: OrderState[] = [];
  private next = 0;
  private earned = 0;
  private served = 0;
  private missed = 0;
  private returning: number[] = [];
  private events: GameEvent[] = [];
  private idleSince: number | null = null;
  private ground: TerrainWire;

  constructor(
    readonly level: LevelDef,
    readonly crew = 1,
  ) {
    this.terrain = new Terrain(level);
    this.map = this.terrain.map;
    // 一個人玩：分隔廚房的小門一開始就開著
    this.ground = { ...this.terrain.initial(), door: crew === 1 ? 1 : 0 };
    this.terrain.update(this.ground, 0);
    this.plan = planLevel(level, crew);
    this.kitchen = new Kitchen(level, this.map.stations, this.plan.plates);
    this.length = Math.round((level.seconds * 1000) / TICK_MS);
    this.start = level.teach ? null : 0;
    this.releaseOrders();
    this.events = [];
  }

  // ───────── 角色與意圖 ─────────

  addChef(seat: number): void {
    if (this.chefs.has(seat)) return;
    // 依加入順序而不是座位編號：分隔廚房才能讓兩側都有人
    const spawn = this.map.spawns[this.chefs.size % this.map.spawns.length]!;
    this.chefs.set(seat, {
      seat,
      m: motionAtCell(this.map.grid, spawn),
      goal: null,
      hold: null,
      job: null,
      acting: false,
      fence: this.tick,
      dropping: false,
      stats: emptyStats(),
    });
  }

  removeChef(seat: number): void {
    const chef = this.chefs.get(seat);
    if (!chef) return;
    this.leaveJob(chef);
    this.dropNow(chef);
    this.chefs.delete(seat);
    this.openDoorIfStranded();
  }

  /** 客戶端回報的 tick 只採信到合理範圍：不能早於上次改變，也不能晚於現在 */
  private startTick(chef: ChefState, claimed: number): number {
    return Math.max(chef.fence, this.tick - BACKDATE_TICKS, Math.min(claimed, this.tick));
  }

  move(seat: number, cell: number, claimed: number): boolean {
    const chef = this.chefs.get(seat);
    if (!chef || this.over) return false;
    const k = this.startTick(chef, claimed);
    const m = planMove(this.map.grid, chef.m, cell, k);
    if (!m) return false;
    this.leaveJob(chef);
    chef.m = m;
    chef.goal = null;
    chef.fence = k;
    return true;
  }

  interact(seat: number, stationId: string, claimed: number): boolean {
    const chef = this.chefs.get(seat);
    const station = this.map.byId.get(stationId);
    if (!chef || !station || this.over) return false;
    // 已經在這裡忙了：再點一次不要打斷
    if (chef.job === stationId) return true;
    const k = this.startTick(chef, claimed);
    const plan = planInteract(this.map.grid, chef.m, station.cell, k);
    if (!plan) return false;
    this.leaveJob(chef);
    chef.m = plan.m;
    chef.goal = { id: stationId, at: plan.arrive, had: this.kitchen.offers(station) };
    chef.fence = k;
    return true;
  }

  act(seat: number, on: boolean): boolean {
    const chef = this.chefs.get(seat);
    if (!chef) return false;
    chef.acting = on;
    if (chef.job) this.syncWork(chef.job);
    return true;
  }

  /** 走去最近的空檯面放下手上的東西 */
  drop(seat: number, claimed: number): boolean {
    const chef = this.chefs.get(seat);
    if (!chef?.hold) return false;
    const spot = this.freeCounter(chef);
    return spot !== null && this.interact(seat, spot.id, claimed);
  }

  /** 斷線：停在原地、手停下來。已經走到一半的路會走完，位置大家算得一樣 */
  halt(seat: number): void {
    const chef = this.chefs.get(seat);
    if (!chef) return;
    this.leaveJob(chef);
    const pose = poseAt(chef.m, this.tick);
    chef.m = { x: Math.round(pose.x), y: Math.round(pose.y), f: chef.m.f, w: null };
    chef.goal = null;
    chef.acting = false;
    chef.fence = this.tick;
  }

  /** 斷線夠久：手上的東西放到最近的空檯面；沒有空位就等到有 */
  dropHeld(seat: number): void {
    const chef = this.chefs.get(seat);
    if (!chef) return;
    chef.dropping = true;
    this.openDoorIfStranded();
  }

  resume(seat: number): void {
    const chef = this.chefs.get(seat);
    if (chef) chef.dropping = false;
  }

  // ───────── 每個 tick ─────────

  step(): void {
    if (this.over) return;
    this.tick++;
    this.stepTerrain();
    for (const chef of this.chefs.values()) {
      if (chef.goal && this.tick >= chef.goal.at) {
        const goal = chef.goal;
        chef.goal = null;
        chef.fence = this.tick;
        chef.m = settle(chef.m, this.tick);
        const station = this.map.byId.get(goal.id)!;
        const here = cellAt(this.map.grid, chef.m, this.tick);
        if (standCells(this.map.grid, station.cell).some((s) => s.cell === here)) {
          this.arrive(chef, this.reachOnBelt(chef, station), goal.had);
        } else this.interact(chef.seat, goal.id, this.tick); // 流理台在路上移走了：追過去
      }
      chef.m = settle(chef.m, this.tick);
      if (chef.dropping) this.dropNow(chef);
    }
    this.stepBelts();
    this.stepWork();
    this.stepHeat();
    this.stepPlates();
    this.stepOrders();
    this.stepClock();
  }

  private arrive(chef: ChefState, station: Station, had: boolean): void {
    const out = this.kitchen.use(chef, station, this.tick, had);
    const at = { seat: chef.seat, id: station.id };
    switch (out.do) {
      case 'nope':
        this.emit('nope', { why: out.why }, at);
        break;
      case 'take':
      case 'put':
        this.emit(out.do, out.p ? { p: out.p } : {}, at);
        break;
      case 'work':
        if (out.put) this.emit('put', { p: out.put }, at);
        chef.job = station.id;
        this.syncWork(station.id);
        break;
      case 'plate': {
        chef.stats.plated++;
        const item = chef.hold?.t === 'plate' ? chef.hold : this.kitchen.at(station.id).i;
        const dish = item?.t === 'plate' ? this.kitchen.menu.dishOf(item.c) : null;
        this.emit('plate', dish ? { dish } : {}, at);
        break;
      }
      case 'fill':
        if (out.full) chef.stats.cooked++;
        this.emit('put', {}, at);
        break;
      case 'trash':
        this.emit('trash', null, at);
        break;
      case 'serve':
        this.serve(chef, station, out);
        break;
    }
  }

  private serve(chef: ChefState, station: Station, out: Extract<Outcome, { do: 'serve' }>): void {
    const at = { seat: chef.seat, id: station.id };
    // 同一道菜有好幾張單：給剩餘耐心最少的
    const order = this.orders
      .filter((o) => o.r === out.dish)
      .sort((a, b) => (a.d ?? a.b + a.n) - (b.d ?? b.b + b.n) || a.id - b.id)[0];
    if (!order) {
      this.emit('nope', { why: 'order' }, at);
      return;
    }
    const left = order.d === null ? 1 : (order.d - this.tick + RULES.tipGraceTicks) / order.n;
    const pay = priceOfId(order.r);
    const { tip, mood } = tipFor(pay, left);
    this.earned += pay + tip;
    this.served++;
    chef.stats.served++;
    chef.hold = null;
    this.returning.push(this.tick + RULES.plateReturnTicks);
    this.orders = this.orders.filter((o) => o !== order);
    this.emit('serve', { r: order.r, pay, tip, mood }, at);
    if (this.start === null) this.startClock();
  }

  private startClock(): void {
    this.start = this.tick;
    for (const order of this.orders) {
      order.b = this.tick;
      order.d = this.tick + order.n;
    }
  }

  // ───────── 需要站著的工作 ─────────

  private leaveJob(chef: ChefState): void {
    const id = chef.job;
    if (!id) return;
    chef.job = null;
    this.syncWork(id);
  }

  /** 依「現在有沒有人在做」讓進度前進或停住 */
  private syncWork(id: string): void {
    const st = this.kitchen.at(id);
    if (!st.w) return;
    const busy = [...this.chefs.values()].some((c) => c.job === id && (RULES.autoWork || c.acting));
    if (busy && st.w.k === undefined) st.w.k = this.tick;
    if (!busy && st.w.k !== undefined) {
      st.w = { d: Math.min(st.w.n, st.w.d + this.tick - st.w.k), n: st.w.n };
    }
  }

  private stepWork(): void {
    for (const [id, st] of this.kitchen.state) {
      const w = st.w;
      if (!w || w.k === undefined || w.d + this.tick - w.k < w.n) continue;
      const workers = [...this.chefs.values()].filter((c) => c.job === id);
      const seat = workers[0]?.seat;
      st.w = null;
      if (st.fire) {
        st.fire = false;
        for (const c of workers) c.stats.fires++;
        this.emit('out', null, { seat, id });
      } else if (st.i?.t === 'food') {
        st.i = { t: 'food', p: `${st.i.p}+` };
        if (workers[0]) workers[0].stats.cut++;
        this.emit('cut', { p: st.i.p }, { seat, id });
      } else if (st.n > 0) {
        st.n--;
        const rack = this.kitchen.firstOf('plates');
        if (rack) rack.n++;
        if (workers[0]) workers[0].stats.washed++;
        this.emit('washed', null, { seat, id });
        if (st.n > 0) {
          st.w = { d: 0, n: RULES.washTicks, k: this.tick };
          continue;
        }
      }
      for (const c of workers) c.job = null;
    }
  }

  // ───────── 爐火 ─────────

  private stepHeat(): void {
    const done = RULES.cookTicks;
    const burnt = done + RULES.burnTicks;
    for (const station of this.map.stations) {
      if (station.kind !== 'stove') continue;
      const st = this.kitchen.at(station.id);
      if (!isWare(st.i) || st.i.k === undefined) continue;
      const heat = heatOf(st.i, this.tick);
      const at = { id: station.id };
      if (heat === done) this.emit('cooked', null, at);
      else if (heat === done + RULES.warnTicks) this.emit('warn', null, at);
      else if (heat === burnt) {
        this.emit('burnt', null, at);
        // 不會著火的關卡：燒焦後就停在那裡
        if (!this.level.fire) st.i = { t: st.i.t, c: st.i.c, b: burnt };
      } else if (heat >= burnt + RULES.fireTicks) {
        st.i = { t: st.i.t, c: st.i.c, b: burnt };
        st.fire = true;
        st.w = { d: 0, n: RULES.douseTicks };
        this.emit('fire', null, at);
      }
    }
  }

  // ───────── 會動的地形 ─────────

  private stepTerrain(): void {
    if (!this.terrain.dynamic) return;
    this.ground = this.terrain.advance(this.ground, this.tick);
    if (!this.terrain.update(this.ground, this.tick)) return;
    // 地形變了：路還通就照走，不通就重新找路，被壓到的人先移到旁邊
    const { grid } = this.map;
    for (const chef of this.chefs.values()) {
      if (chef.job) {
        const station = this.map.byId.get(chef.job)!;
        const here = cellAt(grid, chef.m, this.tick);
        if (!standCells(grid, station.cell).some((s) => s.cell === here)) this.leaveJob(chef);
      }
      if (pathClear(grid, chef.m, this.tick)) continue;
      const goal = chef.goal;
      if (goal && this.interact(chef.seat, goal.id, this.tick)) continue;
      const path = chef.m.w?.p;
      const x = path ? path[path.length - 2]! : chef.m.x;
      const y = path ? path[path.length - 1]! : chef.m.y;
      this.move(chef.seat, cellOf(grid, Math.round(x / Q), Math.round(y / Q)), this.tick);
    }
  }

  /** 小門兩側只要有一側沒有人在，就打開並保持打開，剩下的人才玩得下去 */
  private openDoorIfStranded(): void {
    if (this.ground.door || !this.map.stations.some((s) => s.kind === 'door')) return;
    const active = [...this.chefs.values()].filter((c) => !c.dropping);
    if (active.length === 0) return;
    const cells = active.map((c) => cellAt(this.map.grid, c.m, this.tick));
    const everywhere = this.map.stations.every(
      (s) =>
        s.kind === 'door' ||
        standCells(this.map.grid, s.cell).length === 0 ||
        cells.some((c) => canReach(this.map, c, s)),
    );
    if (!everywhere) this.ground = { ...this.ground, door: 1 };
  }

  // ───────── 輸送帶 ─────────

  private beltNext(station: Station): Station | null {
    const x = station.x + FACING_DX[station.dir ?? 1];
    const y = station.y + FACING_DY[station.dir ?? 1];
    if (!inGrid(this.map.grid, x, y)) return null;
    const next = this.map.byCell.get(cellOf(this.map.grid, x, y));
    return next && (next.kind === 'belt' || next.kind === 'counter') ? next : null;
  }

  private stepBelts(): void {
    if (this.tick % RULES.beltTicks !== 0) return;
    const belts = this.map.stations.filter((s) => s.kind === 'belt' && this.kitchen.at(s.id).i);
    if (belts.length === 0) return;
    // 前面空著，或前面的東西這一輪也會往前走，才能前進；繞成一圈的輸送帶會整圈一起動
    const verdict = new Map<string, boolean>();
    const claimed = new Set<string>();
    const canMove = (s: Station): boolean => {
      const known = verdict.get(s.id);
      if (known !== undefined) return known;
      verdict.set(s.id, true);
      const next = this.beltNext(s);
      const ok =
        next !== null &&
        !claimed.has(next.id) &&
        (this.kitchen.at(next.id).i === null || (next.kind === 'belt' && canMove(next)));
      if (ok) claimed.add(next.id);
      verdict.set(s.id, ok);
      return ok;
    };
    const moves = belts
      .filter(canMove)
      .map((s) => ({ to: this.beltNext(s)!, item: this.kitchen.at(s.id).i! }));
    for (const s of belts) if (verdict.get(s.id)) this.clearBelt(s);
    for (const { to, item } of moves) {
      const st = this.kitchen.at(to.id);
      st.i = item;
      st.m = this.tick;
    }
  }

  private clearBelt(station: Station): void {
    const st = this.kitchen.at(station.id);
    st.i = null;
    delete st.m;
  }

  /** 伸手時東西剛好被帶到下一格：還是讓他拿到，不要求玩家抓毫秒 */
  private reachOnBelt(chef: ChefState, station: Station): Station {
    if (station.kind !== 'belt' || chef.hold || this.kitchen.at(station.id).i) return station;
    const next = this.beltNext(station);
    const moved = next ? this.kitchen.at(next.id) : null;
    return next && moved?.i && moved.m !== undefined && this.tick - moved.m < RULES.beltTicks
      ? next
      : station;
  }

  // ───────── 盤子、訂單、計時 ─────────

  private stepPlates(): void {
    while (this.returning.length > 0 && this.tick >= this.returning[0]!) {
      this.returning.shift();
      const back = this.level.dirty ? this.kitchen.firstOf('return') : this.kitchen.firstOf('plates');
      if (back) back.n++;
    }
  }

  private stepOrders(): void {
    for (const order of [...this.orders]) {
      // 多留一點點時間，讓網路差的人在邊界上不吃虧
      if (order.d === null || this.tick <= order.d + RULES.tipGraceTicks) continue;
      this.orders = this.orders.filter((o) => o !== order);
      this.missed++;
      this.emit('miss', { r: order.r, pay: -RULES.missPenalty }, {});
    }
    this.releaseOrders();
  }

  /** 到時間就出單；滿了就延後，不跳過 */
  private releaseOrders(): void {
    const now = this.start === null ? 0 : this.tick - this.start;
    if (now > this.length - RULES.rushTicks) return;
    while (this.next < this.plan.orders.length && this.orders.length < this.plan.limit) {
      const planned = this.plan.orders[this.next]!;
      if (planned.at > now) break;
      this.orders.push({
        id: this.next++,
        r: planned.r,
        b: this.tick,
        n: planned.n,
        d: this.start === null ? null : this.tick + planned.n,
      });
      this.emit('order', { r: planned.r }, {});
    }
  }

  private stepClock(): void {
    if (this.start === null) {
      if (this.tick >= TEACH_LIMIT_TICKS) this.startClock();
      return;
    }
    const now = this.tick - this.start;
    const rush = this.length - RULES.rushTicks;
    if (now === rush) this.emit('rush', null, {});
    const nothingLeft = this.orders.length === 0 && (now > rush || this.next >= this.plan.orders.length);
    if (!nothingLeft) this.idleSince = null;
    else this.idleSince ??= this.tick;
    const wrappedUp = this.idleSince !== null && this.tick - this.idleSince >= WRAP_UP_TICKS;
    if (now >= this.length || wrappedUp) {
      this.over = true;
      this.emit('end', null, {});
    }
  }

  // ───────── 斷線時放下手上的東西 ─────────

  private freeCounter(chef: ChefState): Station | null {
    const pose = poseAt(chef.m, this.tick);
    const from = cellAt(this.map.grid, chef.m, this.tick);
    let best: Station | null = null;
    let bestDistance = Number.POSITIVE_INFINITY;
    for (const s of this.map.stations) {
      if (s.kind !== 'counter' || this.kitchen.at(s.id).i) continue;
      const dx = cellX(this.map.grid, s.cell) - pose.x / Q;
      const dy = cellY(this.map.grid, s.cell) - pose.y / Q;
      const distance = dx * dx + dy * dy;
      if (distance < bestDistance && canReach(this.map, from, s)) {
        best = s;
        bestDistance = distance;
      }
    }
    return best;
  }

  private dropNow(chef: ChefState): void {
    if (!chef.hold) return;
    const spot = this.freeCounter(chef);
    if (!spot) return;
    this.kitchen.at(spot.id).i = chef.hold;
    chef.hold = null;
    this.emit('put', {}, { seat: chef.seat, id: spot.id });
  }

  // ───────── 輸出 ─────────

  private emit<K extends keyof EventMap>(e: K, x: EventMap[K], at: { seat?: number; id?: string }): void {
    const event: GameEvent = { k: this.tick, e };
    if (at.seat !== undefined) event.seat = at.seat;
    if (at.id !== undefined) event.id = at.id;
    if (x !== null && Object.keys(x).length > 0) event.x = x as Json;
    this.events.push(event);
  }

  /** 取出累積的事件 */
  takeEvents(): GameEvent[] {
    const out = this.events;
    this.events = [];
    return out;
  }

  get score(): number {
    return Math.max(0, this.earned - RULES.missPenalty * this.missed);
  }

  entities(): Entities {
    const out: Record<string, ChefWire | StationWire | OrderWire | BoardWire | TerrainWire> = {};
    for (const chef of this.chefs.values()) {
      const wire: ChefWire = { x: chef.m.x, y: chef.m.y, f: chef.m.f };
      if (chef.m.w) wire.w = chef.m.w;
      if (chef.hold) wire.h = chef.hold;
      if (chef.goal) wire.g = chef.goal.id;
      if (chef.job) wire.j = chef.job;
      out[`c${chef.seat}`] = wire;
    }
    for (const station of this.map.stations) {
      const wire = this.kitchen.wire(station.id);
      if (wire) out[station.id] = wire;
    }
    if (this.terrain.dynamic) out.m = this.ground;
    for (const o of this.orders) out[`o${o.id}`] = { r: o.r, b: o.b, d: o.d, n: o.n };
    out.g = {
      score: this.score,
      end: this.start === null ? null : this.start + this.length,
      len: this.length,
      marks: this.plan.marks,
      served: this.served,
      missed: this.missed,
    };
    return out as unknown as Entities;
  }

  summary(): GameSummary {
    const stats: Record<string, ChefStats> = {};
    for (const c of this.chefs.values()) stats[c.seat] = c.stats;
    return {
      score: this.score,
      stars: starsFor(this.score, this.plan.marks),
      marks: this.plan.marks,
      served: this.served,
      missed: this.missed,
      stats,
    };
  }

  save(): GameSave {
    return {
      v: 1,
      level: this.level.id,
      crew: this.crew,
      tick: this.tick,
      start: this.start,
      chefs: [...this.chefs.values()],
      stations: [...this.kitchen.state],
      orders: this.orders,
      next: this.next,
      earned: this.earned,
      served: this.served,
      missed: this.missed,
      returning: this.returning,
      terrain: this.ground,
      over: this.over,
    };
  }

  static load(level: LevelDef, data: GameSave): Game {
    // 複製一份，避免和呼叫端共用物件
    const d = structuredClone(data);
    const game = new Game(level, d.crew);
    game.tick = d.tick;
    game.start = d.start;
    for (const chef of d.chefs) game.chefs.set(chef.seat, chef);
    for (const [id, st] of d.stations) game.kitchen.state.set(id, st);
    game.orders = d.orders;
    game.next = d.next;
    game.earned = d.earned;
    game.served = d.served;
    game.missed = d.missed;
    game.returning = d.returning;
    game.ground = d.terrain;
    game.terrain.update(game.ground, game.tick);
    game.over = d.over;
    return game;
  }
}
