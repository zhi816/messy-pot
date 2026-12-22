import { NET, TICK_MS } from '../config.ts';
import type { Entities } from '../entities.ts';
import { parseLevel } from '../levels/parse.ts';
import type { LevelDef, LevelMap } from '../levels/types.ts';
import { type Motion, motionAtCell, planInteract, planMove, settle } from '../motion.ts';
import type { GameEvent } from '../protocol.ts';

/**
 * 一局遊戲的權威模擬。只依 tick 前進，不碰時間、網路、畫面，所以能在 Durable Object、
 * 測試、客戶端裡跑出同樣結果。整個狀態可以轉成 JSON 存起來再接著跑。
 */
export interface ChefState {
  seat: number;
  m: Motion;
  /** 走到後要動手的工作站 */
  goal: { id: string; at: number } | null;
  /** 正按住「切／洗」 */
  acting: boolean;
  /** 移動起點最多只能往回推到這個 tick（上次改變路線或動手的時間） */
  fence: number;
}

/** 廣播給所有人的角色狀態（實體 id = c<座位>） */
export interface ChefWire {
  /** 座標單位 1/256 格；走路時看 w */
  x: number;
  y: number;
  f: Motion['f'];
  w?: { k: number; p: number[] };
}

export interface GameSave {
  level: string;
  tick: number;
  chefs: ChefState[];
}

const BACKDATE_TICKS = Math.floor(NET.backdateMaxMs / TICK_MS);

export class Game {
  readonly map: LevelMap;
  tick = 0;
  readonly chefs = new Map<number, ChefState>();
  private events: GameEvent[] = [];

  constructor(readonly level: LevelDef) {
    this.map = parseLevel(level);
  }

  addChef(seat: number): void {
    if (this.chefs.has(seat)) return;
    const spawn = this.map.spawns[seat % this.map.spawns.length]!;
    this.chefs.set(seat, {
      seat,
      m: motionAtCell(this.map.grid, spawn),
      goal: null,
      acting: false,
      fence: this.tick,
    });
  }

  removeChef(seat: number): void {
    this.chefs.delete(seat);
  }

  /** 客戶端回報的 tick 只採信到合理範圍：不能早於上次改變，也不能晚於現在 */
  private startTick(chef: ChefState, claimed: number): number {
    return Math.max(chef.fence, this.tick - BACKDATE_TICKS, Math.min(claimed, this.tick));
  }

  move(seat: number, cell: number, claimed: number): boolean {
    const chef = this.chefs.get(seat);
    if (!chef) return false;
    const k = this.startTick(chef, claimed);
    const m = planMove(this.map.grid, chef.m, cell, k);
    if (!m) return false;
    this.stopActing(chef);
    chef.m = m;
    chef.goal = null;
    chef.fence = k;
    return true;
  }

  interact(seat: number, stationId: string, claimed: number): boolean {
    const chef = this.chefs.get(seat);
    const station = this.map.byId.get(stationId);
    if (!chef || !station) return false;
    const k = this.startTick(chef, claimed);
    const plan = planInteract(this.map.grid, chef.m, station.cell, k);
    if (!plan) return false;
    this.stopActing(chef);
    chef.m = plan.m;
    chef.goal = { id: stationId, at: plan.arrive };
    chef.fence = k;
    return true;
  }

  act(seat: number, on: boolean): boolean {
    const chef = this.chefs.get(seat);
    if (!chef) return false;
    chef.acting = on;
    return true;
  }

  /** 斷線時：角色停在原地、放開按鈕，手上的東西保留 */
  halt(seat: number): void {
    const chef = this.chefs.get(seat);
    if (chef) this.stopActing(chef);
  }

  private stopActing(chef: ChefState): void {
    chef.acting = false;
  }

  /** 前進一個 tick */
  step(): void {
    this.tick++;
    for (const chef of this.chefs.values()) {
      if (chef.goal && this.tick >= chef.goal.at) {
        const { id } = chef.goal;
        chef.goal = null;
        chef.fence = this.tick;
        this.arrive(chef, id);
      }
      chef.m = settle(chef.m, this.tick);
    }
  }

  /** 走到工作站旁：拿放邏輯在玩法階段加入 */
  private arrive(chef: ChefState, stationId: string): void {
    this.emit({ k: this.tick, e: 'reach', seat: chef.seat, id: stationId });
  }

  private emit(event: GameEvent): void {
    this.events.push(event);
  }

  /** 取出累積的事件 */
  takeEvents(): GameEvent[] {
    const out = this.events;
    this.events = [];
    return out;
  }

  entities(): Entities {
    const out: Entities = {};
    for (const chef of this.chefs.values()) {
      const wire: ChefWire = { x: chef.m.x, y: chef.m.y, f: chef.m.f };
      if (chef.m.w) wire.w = chef.m.w;
      out[`c${chef.seat}`] = wire as unknown as Entities[string];
    }
    return out;
  }

  save(): GameSave {
    return { level: this.level.id, tick: this.tick, chefs: [...this.chefs.values()] };
  }

  static load(level: LevelDef, data: GameSave): Game {
    const game = new Game(level);
    game.tick = data.tick;
    for (const chef of data.chefs) game.chefs.set(chef.seat, chef);
    return game;
  }
}
