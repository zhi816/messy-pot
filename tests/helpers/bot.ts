import { Q } from '../../src/shared/config.ts';
import type { Json } from '../../src/shared/entities.ts';
import { cellOf, standCells } from '../../src/shared/grid.ts';
import type { LevelDef, LevelMap, Station } from '../../src/shared/levels/types.ts';
import { poseAt } from '../../src/shared/motion.ts';
import {
  cookedPart,
  isAssembled,
  isBreaded,
  isCut,
  parsePart,
  type RecipeDef,
  recipeOf,
  splitMix,
} from '../../src/shared/recipes.ts';
import { cookTicks, heatState, isReady, Menu } from '../../src/shared/sim/cooking.ts';
import { besideTable, nearHost, pickupCell, tableStandCell } from '../../src/shared/sim/escort.ts';
import { BOX_PREFIX, isBoxPart } from '../../src/shared/sim/kitchen.ts';
import {
  type BellWire,
  BURNT,
  type CallWire,
  type ChefWire,
  type HostGroupWire,
  type Item,
  type OrderWire,
  type Part,
  type Process,
  type StationWire,
} from '../../src/shared/sim/types.ts';

/**
 * 會做菜的測試機器人。只看線上狀態（和真人看到的一樣）並回答「接下來點哪個工作站」，
 * 所以同一份程式可以驗證關卡過得了，也能接上真的伺服器跑整局。
 * 它只做已經點的菜、不預測，水準大約是認真但不熟練的玩家。
 */
export interface BotView {
  level: LevelDef;
  map: LevelMap;
  tick: number;
  entities: ReadonlyMap<string, Json>;
}

export type HostAct =
  | { do: 'lead'; gid: number; on: boolean; cell: number | null }
  | { do: 'walk'; cell: number; tid: number }
  | { do: 'seat'; gid: number; tid: number }
  | { do: 'wait' };

export class Bot {
  private readonly menu: Menu;

  constructor(
    readonly seat: number,
    level: LevelDef,
  ) {
    this.menu = new Menu(level);
  }

  /** 回傳要點的工作站 id；null = 沒事做 */
  think(view: BotView): string | null {
    const me = view.entities.get(`c${this.seat}`) as unknown as ChefWire | undefined;
    if (!me || me.g || me.j) return null;
    return new Turn(view, this.seat, me, this.menu).decide();
  }

  /** 帶位要走一趟，真人會挑時機：手是空的、自己是最近的空手廚師、鍋子沒有等著處理 */
  private goodTimeToHost(view: BotView, me: ChefWire, [hx, hy]: readonly [number, number]): boolean {
    if (me.h) return false;
    const far = (c: ChefWire) => Math.hypot(c.x / Q - hx, c.y / Q - hy);
    for (const [key, value] of view.entities) {
      if (!/^c\d+$/.test(key) || key === `c${this.seat}`) continue;
      const mate = value as unknown as ChefWire;
      if (!mate.h && !mate.g && !mate.j && far(mate) < far(me)) return false;
    }
    return !view.map.stations.some((s) => {
      if (s.kind !== 'stove' || s.item === 'pour') return false;
      const st = view.entities.get(s.id) as unknown as StationWire | undefined;
      if (st?.fire === 1) return true;
      return st?.cook?.k !== undefined && view.tick >= st.cook.k + cookTicks(s.item as Process);
    });
  }

  /** 帶位關：挑最急的候位組與坐得下的最小乾淨空桌 */
  /** 帶位的下一步（問題 85）：去接 → 走到桌邊 → 入座。null = 這位現在不帶位 */
  thinkSeat(view: BotView): HostAct | null {
    const seating = view.level.seating;
    const tables = view.level.tables;
    if (seating?.mode !== 'player' || !tables?.length) return null;
    const queue = [...view.entities.entries()]
      .filter(([k]) => /^h\d+$/.test(k))
      .map(([, v]) => v as unknown as HostGroupWire)
      .sort((a, b) => a.d - b.d || a.gid - b.gid);
    if (queue.length === 0) return null;
    const me = view.entities.get(`c${this.seat}`) as unknown as ChefWire | undefined;
    if (!me) return null;
    const pose = poseAt({ x: me.x, y: me.y, f: me.f, w: me.w ?? null }, view.tick);
    const here = { x: pose.x / Q, y: pose.y / Q };
    const mine = queue.find((g) => g.by === this.seat);
    // 正在走過去接：等走到
    if (mine && !mine.tr) return { do: 'wait' };

    const orders = [...view.entities.entries()]
      .filter(([k]) => /^o\d+$/.test(k))
      .map(([, v]) => v as unknown as OrderWire);
    const walks = [...view.entities.entries()]
      .filter(([k]) => /^w\d+$/.test(k))
      .map(([, v]) => v as unknown as { at?: string });
    const seatedTables = new Set(
      [...view.entities.entries()]
        .filter(([k]) => /^q\d+$/.test(k))
        .map(([, v]) => (v as unknown as { tid: number }).tid),
    );
    const feastTid = view.level.feast?.table;
    const freeTables = tables
      .map((t, tid) => {
        const chairs = view.map.stations.filter((s) => s.table === tid);
        const seats = t.seats ?? chairs.length;
        const ok =
          chairs.length > 0 &&
          !seatedTables.has(tid) &&
          chairs.every((c) => {
            const st = (view.entities.get(c.id) as unknown as StationWire | undefined) ?? {};
            return (
              !st.eat &&
              !st.again &&
              (st.d ?? 0) === 0 &&
              !st.tip &&
              !orders.some((o) => o.at === c.id) &&
              !walks.some((w) => w.at === c.id)
            );
          });
        // 帶位要走過去：同樣大小的桌子挑離自己近的
        const far = Math.min(...chairs.map((c) => Math.abs(c.x - here.x) + Math.abs(c.y - here.y)));
        return { tid, seats, ok, far };
      })
      .filter((t) => t.ok)
      .sort((a, b) => a.seats - b.seats || a.far - b.far || a.tid - b.tid);
    // 已經有人在帶的先分到桌子，兩個人才不會帶去同一桌
    const taken = new Set<number>();
    const pick = (g: HostGroupWire) => {
      const fits = freeTables.filter((t) => !taken.has(t.tid));
      const tb =
        g.feast && feastTid !== undefined
          ? fits.find((t) => t.tid === feastTid)
          : fits.find((t) => t.tid !== feastTid && t.seats >= g.sz);
      if (tb) taken.add(tb.tid);
      return tb;
    };
    for (const g of queue) if (g.by !== undefined && g !== mine) pick(g);
    if (mine) {
      const tb = pick(mine);
      // 沒桌子可坐：放回候位區，先去做別的事
      if (!tb) return { do: 'lead', gid: mine.gid, on: false, cell: null };
      if (besideTable(view.map, here.x, here.y, tb.tid)) return { do: 'seat', gid: mine.gid, tid: tb.tid };
      const cell = tableStandCell(view.map, here, tb.tid);
      return cell === null ? null : { do: 'walk', cell, tid: tb.tid };
    }
    for (const g of queue) {
      if (g.by !== undefined || !pick(g)) continue;
      const host = view.level.seating!.host![g.slot]!;
      // 客人快走了就放下手邊的事去接；不急的照真人的做法挑時機
      if ((g.d - view.tick) / g.n >= 0.35 && !this.goodTimeToHost(view, me, host)) continue;
      const cell = nearHost(here.x, here.y, host[0], host[1], 1) ? null : pickupCell(view.map, here, host);
      return { do: 'lead', gid: g.gid, on: true, cell };
    }
    return null;
  }
}

/** 場上的一樣東西在哪裡。at = null 表示在某個人手上 */
type Found<T> = { x: T; at: Station | null; k?: 'bowl' | 'plate' };

/** 先組合再烤的單一披薩進度 */
interface Assembly {
  base: Part;
  process: Process;
  /** 檯面上或手上的生組合物（null = 還沒拿麵團） */
  built: Found<Part> | null;
  /** 還差哪些切好／生配料 */
  todo: { part: Part; ready: Station | 'box' | null; stage: Station | null; missing: boolean }[];
}

/** 一道還沒送的菜，和它還缺的每一份料 */
interface Dish {
  order: OrderWire;
  recipe: RecipeDef;
  plate: Found<Part[]> | null;
  rest: {
    part: Part;
    ready: Station | 'box' | null;
    stage: Station | null;
    missing: boolean;
    asm?: Assembly;
  }[];
}

class Turn {
  private readonly here: number;
  private readonly mates: ChefWire[] = [];
  private readonly seats = new Map<ChefWire, number>();
  private readonly orders: OrderWire[] = [];
  private readonly call: CallWire | undefined;
  private readonly bell: BellWire | undefined;
  private readonly hasBowls: boolean;
  /** 別人正要去或正在用的工作站 */
  private readonly busy = new Set<string>();
  private readonly dishes: Dish[];
  /** 沒有人需要的料（可以拿去放或丟） */
  private readonly spare = new Set<Station>();

  constructor(
    private readonly view: BotView,
    private readonly seat: number,
    private readonly me: ChefWire,
    private readonly menu: Menu,
  ) {
    const g = view.map.grid;
    const p = me.w ? me.w.p.slice(-2) : [me.x, me.y];
    this.here = cellOf(g, Math.round(p[0]! / 256), Math.round(p[1]! / 256));
    for (const [id, value] of view.entities) {
      if (/^c\d+$/.test(id) && id !== `c${seat}`) {
        const mate = value as unknown as ChefWire;
        this.mates.push(mate);
        this.seats.set(mate, Number(id.slice(1)));
        if (mate.g) this.busy.add(mate.g);
        if (mate.j) this.busy.add(mate.j);
      }
      if (/^o\d+$/.test(id)) this.orders.push(value as unknown as OrderWire);
    }
    this.orders.sort((a, b) => (a.d ?? a.b + a.n) - (b.d ?? b.b + b.n) || a.b - b.b);
    this.call = view.entities.get('n') as unknown as CallWire | undefined;
    this.bell = view.entities.get('b') as unknown as BellWire | undefined;
    this.hasBowls = menu.dishes.some((d) => d.container === 'bowl');
    this.dishes = this.allocate();
  }

  private seatOf(chef: ChefWire): number {
    return this.seats.get(chef) ?? this.seat;
  }

  private get stations(): readonly Station[] {
    return this.view.map.stations;
  }

  private isSeat(s: Station): boolean {
    return this.stations.some((x) => x.kind === 'chair') ? s.kind === 'chair' : s.kind === 'table';
  }

  private at(s: Station): StationWire {
    return (this.view.entities.get(s.id) as unknown as StationWire) ?? {};
  }

  private open(s: Station): boolean {
    return this.at(s).off !== 1;
  }

  /** 沒有人在用、離我最近的 */
  private nearest(test: (s: Station, st: StationWire) => boolean, shared = false): string | null {
    let best: string | null = null;
    let bestDistance = Number.POSITIVE_INFINITY;
    const g = this.view.map.grid;
    const hx = this.here % g.w;
    const hy = Math.floor(this.here / g.w);
    for (const s of this.stations) {
      if ((!shared && this.busy.has(s.id)) || !this.open(s) || !test(s, this.at(s))) continue;
      const d = Math.abs(s.x - hx) + Math.abs(s.y - hy);
      if (d < bestDistance && standCells(g, s.cell).length > 0) {
        best = s.id;
        bestDistance = d;
      }
    }
    return best;
  }

  private readonly go = (s: Station | null | undefined): string | null =>
    s && !this.busy.has(s.id) ? s.id : null;

  /** 依訂單先後，把場上已經有的東西分給每一道菜，看還缺什麼 */
  private allocate(): Dish[] {
    const { tick } = this.view;
    const plates: Found<Part[]>[] = [];
    const foods: Found<Part>[] = [];
    const cooks: Found<Part>[] = [];
    const hold = (i: Item | undefined, at: Station | null) => {
      if (!i) return;
      if (i.t === 'food') {
        if (!isBoxPart(i.p)) foods.push({ x: i.p, at });
      } else if (i.t === 'bundle') {
        return;
      } else if (!i.d && (i.c.length > 0 || at === null))
        plates.push({ x: i.c, at, k: i.k === 'bowl' ? 'bowl' : 'plate' });
      else if (!i.d && i.c.length === 0 && at)
        for (let n = 0; n < (i.n ?? 1); n++)
          plates.push({ x: [], at: null, k: i.k === 'bowl' ? 'bowl' : 'plate' });
    };
    // 自己和隊友照座位順序分，每個機器人才會算出同一種分法；不然兩個人會同時拿盤子又同時放回去
    for (const m of [...this.mates, this.me].sort((a, b) => this.seatOf(a) - this.seatOf(b))) {
      hold(m.h, null);
      if (m === this.me) continue;
      const goal = m.h || !m.g ? undefined : this.view.map.byId.get(m.g);
      if (goal?.kind === 'box') foods.push({ x: goal.item!, at: null });
      if (
        goal &&
        ((this.at(goal).n ?? 0) > 0 || (this.at(goal).nb ?? 0) > 0) &&
        (goal.kind === 'plates' ||
          goal.kind === 'bowls' ||
          (goal.kind === 'sink' && (this.at(goal).d ?? 0) === 0))
      ) {
        plates.push({ x: [], at: null, k: goal.kind === 'bowls' ? 'bowl' : 'plate' });
      }
    }
    for (const s of this.stations) {
      const st = this.at(s);
      hold(st.i, s);
      if (s.kind !== 'stove' || !st.cook) continue;
      const process = s.item as Process;
      if (heatState(process, st.cook, tick) === 'burnt') continue;
      for (let n = 0; n < st.cook.s; n++) cooks.push({ x: cookedPart(process, st.cook.p), at: s });
    }
    const take = <T>(pool: Found<T>[], test: (f: Found<T>) => boolean): Found<T> | null => {
      const k = pool.findIndex(test);
      return k < 0 ? null : pool.splice(k, 1)[0]!;
    };
    const sameMix = (a: Part, b: Part): boolean => {
      const pa = splitMix(a);
      const pb = splitMix(b);
      return pa[0] === pb[0] && pa.length === pb.length && pa.every((x) => pb.includes(x));
    };
    const fitsAsm = (asm: NonNullable<RecipeDef['assemble']>, p: Part): boolean => {
      if (parsePart(p).process !== null) return false;
      const pieces = splitMix(p);
      return (
        pieces[0] === asm.base &&
        pieces.length <= asm.needs.length &&
        pieces.every((x) => asm.needs.includes(x))
      );
    };
    const out: Dish[] = [];
    for (const order of this.orders) {
      if (order.ask) continue;
      if (this.view.level.service === 'buffet') {
        order.r.forEach((id, i) => {
          if (order.got & (1 << i)) return;
          // 還沒說要什麼
          if (order.buf?.s === 'plate' || order.buf?.s === 'think') return;
          const recipe = recipeOf(id);
          if (recipe.container !== null) return;
          const disp =
            this.stations.find(
              (s) =>
                s.kind === 'dispenser' &&
                this.open(s) &&
                ((s.items?.includes(recipe.id) ?? false) || s.item === recipe.id),
            ) ?? null;
          out.push({
            order,
            recipe,
            plate: null,
            rest: [{ part: recipe.parts[0]!, ready: disp, stage: null, missing: false }],
          });
        });
        continue;
      }
      order.r.forEach((id, i) => {
        if (order.got & (1 << i)) return;
        const recipe = recipeOf(id);
        const rest = [...recipe.parts];
        const wantKind: 'bowl' | 'plate' | undefined = this.hasBowls
          ? recipe.container === 'bowl'
            ? 'bowl'
            : 'plate'
          : undefined;
        plates.sort((a, b) => b.x.length - a.x.length);
        const isCoolerDish =
          (this.view.level.stock?.pairs.some((pr) => pr.item === id) ?? false) &&
          this.stations.some((s) => s.kind === 'cooler' && this.at(s).stk?.item === id);
        const rawCooler = isCoolerDish ? recipe.parts[0]!.replace(/\+$/, '') : null;
        const plate = recipe.container
          ? take(
              plates,
              (f) =>
                (!wantKind || f.k === wantKind) &&
                ((f.x.length <= rest.length && f.x.every((p) => rest.includes(p))) ||
                  (rawCooler !== null && f.x.length === 1 && f.x[0] === rawCooler)),
            )
          : null;
        if (plate && rawCooler !== null && plate.x.length === 1 && plate.x[0] === rawCooler) {
          out.push({
            order,
            recipe,
            plate,
            rest: [{ part: recipe.parts[0]!, ready: null, stage: plate.at, missing: false }],
          });
          return;
        }
        for (const p of plate?.x ?? []) rest.splice(rest.indexOf(p), 1);
        if (isCoolerDish && rest.length === 1 && (!plate || plate.x.length === 0)) {
          const cooler =
            this.stations.find((s) => s.kind === 'cooler' && this.at(s).stk?.item === id) ?? null;
          out.push({
            order,
            recipe,
            plate: null,
            rest: [{ part: rest[0]!, ready: null, stage: null, missing: true }],
          });
          void cooler;
          return;
        }
        out.push({
          order,
          recipe,
          plate,
          rest: rest.map((part) => {
            const { process, item } = parsePart(part);
            const none = { part, ready: null, stage: null, missing: false };
            const food = take(foods, (f) => f.x === part);
            // 有人正拿著：等他裝
            if (food) return { ...none, ready: food.at && !this.at(food.at).w ? food.at : null };
            const cook = process ? take(cooks, (f) => f.x === part) : null;
            if (cook) {
              const done = isReady(process!, this.at(cook.at!).cook!, tick);
              return { ...none, ready: done ? cook.at : null };
            }
            if (recipe.dispense) {
              const disp =
                this.stations.find(
                  (s) =>
                    s.kind === 'dispenser' &&
                    this.open(s) &&
                    ((s.items?.includes(recipe.id) ?? false) || s.item === recipe.id),
                ) ?? null;
              return { ...none, ready: disp };
            }
            if (recipe.assemble && process === recipe.assemble.process) {
              const asmDef = recipe.assemble;
              foods.sort((a, b) => splitMix(b.x).length - splitMix(a.x).length);
              const built = take(foods, (f) => fitsAsm(asmDef, f.x));
              const have = built ? splitMix(built.x) : [];
              const needList = [...asmDef.needs];
              for (const h of have) {
                const idx = needList.indexOf(h);
                if (idx >= 0) needList.splice(idx, 1);
              }
              const toppings = needList.filter((x, idx) => !(x === asmDef.base && idx === 0 && !built));
              const todo = toppings.map((tp) => {
                const raw = tp.replace(/\+$/, '');
                const cut = take(foods, (f) => f.x === tp);
                if (cut)
                  return {
                    part: tp,
                    ready: cut.at && !this.at(cut.at).w ? cut.at : null,
                    stage: null,
                    missing: false,
                  };
                if (!isCut(tp)) return { part: tp, ready: 'box' as const, stage: null, missing: false };
                const rawFound = take(foods, (f) => f.x === raw);
                if (rawFound) return { part: tp, ready: null, stage: rawFound.at, missing: false };
                return { part: tp, ready: null, stage: null, missing: true };
              });
              const completeRaw = built && todo.length === 0 && sameMix(built.x, item);
              return {
                ...none,
                stage: completeRaw ? built.at : null,
                asm: { base: asmDef.base, process: asmDef.process, built, todo },
              };
            }
            if (!process && !isCut(item) && !isBreaded(item) && !isAssembled(item))
              return { ...none, ready: 'box' as const };
            const pre = isBreaded(item) ? item.slice(0, -1) : item;
            const raw = pre.replace(/[~+]$/, '');
            const stage =
              (process && take(foods, (f) => f.x === item)) ||
              (isBreaded(item) && take(foods, (f) => f.x === pre)) ||
              (isAssembled(item) && take(foods, (f) => f.x === pre)) ||
              take(foods, (f) => f.x === raw);
            if (stage) return { ...none, stage: stage.at };
            return { ...none, missing: true };
          }),
        });
      });
    }
    if (this.view.level.service === 'buffet') {
      const bfSlots = this.stations.filter((s) => {
        const b = this.at(s).buf;
        return s.kind === 'buffet' && this.open(s) && b && !b.next && b.stock < b.cap;
      });
      bfSlots.sort((a, b) => {
        const wa = this.orders.some((o) => o.buf?.s === 'wait' && o.buf.to === a.id) ? 0 : 1;
        const wb = this.orders.some((o) => o.buf?.s === 'wait' && o.buf.to === b.id) ? 0 : 1;
        if (wa !== wb) return wa - wb;
        return (this.at(a).buf?.stock ?? 0) - (this.at(b).buf?.stock ?? 0);
      });
      for (const s of bfSlots) {
        const recipe = recipeOf(this.at(s).buf!.dish);
        const part = recipe.parts[0]!;
        const { process, item } = parsePart(part);
        const food = take(foods, (f) => f.x === part);
        if (food) {
          out.push({
            order: this.orders[0] ?? { r: [], got: 0, b: 0, d: null, n: 1 },
            recipe,
            plate: null,
            rest: [
              { part, ready: food.at && !this.at(food.at).w ? food.at : null, stage: null, missing: false },
            ],
          });
          continue;
        }
        const cook = process ? take(cooks, (f) => f.x === part) : null;
        if (cook) {
          out.push({
            order: this.orders[0] ?? { r: [], got: 0, b: 0, d: null, n: 1 },
            recipe,
            plate: null,
            rest: [
              {
                part,
                ready: isReady(process!, this.at(cook.at!).cook!, tick) ? cook.at : null,
                stage: null,
                missing: false,
              },
            ],
          });
          continue;
        }
        const pre = isBreaded(item) ? item.slice(0, -1) : item;
        const raw = pre.replace(/\+$/, '');
        const stage =
          (process && take(foods, (f) => f.x === item)) ||
          (isBreaded(item) && take(foods, (f) => f.x === pre)) ||
          take(foods, (f) => f.x === raw);
        out.push({
          order: this.orders[0] ?? { r: [], got: 0, b: 0, d: null, n: 1 },
          recipe,
          plate: null,
          rest: [{ part, ready: null, stage: stage ? stage.at : null, missing: !stage }],
        });
      }
    }
    for (const f of [...foods, ...cooks]) if (f.at && !this.at(f.at).w) this.spare.add(f.at);
    return out;
  }

  decide(): string | null {
    const h = this.me.h;
    const fire = this.nearest((_, st) => st.fire === 1);
    if (fire) return fire;
    if (this.call && (this.call.seat === this.seat || this.call.seat === null)) return this.call.at;
    if (!h) return this.emptyHanded();
    if (h.t === 'food') return this.withFood(h.p);
    if (h.t === 'bundle')
      return (
        (this.bell && this.bell.stall.length < this.bell.cap
          ? this.nearest((s) => s.kind === 'stall', true)
          : null) ?? this.nearest((s) => s.kind === 'prep', true)
      );
    if (h.d) return this.nearest((s) => s.kind === 'sink', true) ?? this.counter();
    // 端著一疊洗好的：放回碗架或盤架，沒有就找空檯面
    if (h.n) {
      const wantRack = h.k === 'bowl' ? 'bowls' : 'plates';
      return (
        this.nearest(
          (s, st) =>
            s.kind === wantRack &&
            (!st.i || (st.i.t === 'plate' && !st.i.d && st.i.c.length === 0 && st.i.k === h.k)),
          true,
        ) ?? this.counter()
      );
    }
    return this.withPlate(h.c, h.k === 'bowl' ? 'bowl' : 'plate');
  }

  private counter(): string | null {
    return this.nearest((s, st) => (s.kind === 'counter' || s.kind === 'dumbwaiter') && !st.i);
  }

  private get freeCounters(): number {
    return this.stations.filter((s) => (s.kind === 'counter' || s.kind === 'dumbwaiter') && !this.at(s).i)
      .length;
  }

  /** 廚房裡還沒被隊友預訂走的乾淨容器數（盤架／碗架共用同一疊，取最大值不重複加總；水槽洗好的另外算） */
  private freeClean(kind: 'plate' | 'bowl' = 'plate'): number {
    const rackKind = kind === 'bowl' ? 'bowls' : 'plates';
    let rack = 0;
    let washed = 0;
    for (const s of this.stations) {
      if (s.kind === rackKind) rack = Math.max(rack, this.at(s).n ?? 0);
      if (s.kind === 'sink') washed += (kind === 'bowl' ? this.at(s).nb : this.at(s).n) ?? 0;
      const i = this.at(s).i;
      if (
        (s.kind === 'counter' || s.kind === rackKind) &&
        i?.t === 'plate' &&
        !i.d &&
        i.c.length === 0 &&
        (i.k === 'bowl' ? 'bowl' : 'plate') === kind
      )
        washed += i.n ?? 1;
    }
    const total = rack + washed;
    let claimed = 0;
    for (const m of this.mates) {
      if (!m.g) continue;
      const goal = this.view.map.byId.get(m.g);
      if (!goal) continue;
      const st = this.at(goal);
      const stackThere =
        st.i?.t === 'plate' &&
        !st.i.d &&
        st.i.c.length === 0 &&
        (st.i.k === 'bowl' ? 'bowl' : 'plate') === kind &&
        (goal.kind === 'counter' || goal.kind === rackKind);
      const cnt = goal.kind === 'sink' ? ((kind === 'bowl' ? st.nb : st.n) ?? 0) : (st.n ?? 0);
      if (cnt <= 0 && !stackThere) continue;
      if (!m.h) {
        if (goal.kind === rackKind || goal.kind === 'counter' || (goal.kind === 'sink' && (st.d ?? 0) === 0))
          claimed++;
      } else if (
        m.h.t === 'food' &&
        (goal.kind === rackKind || goal.kind === 'counter' || goal.kind === 'sink')
      ) {
        claimed++;
      }
    }
    return Math.max(0, total - claimed);
  }

  /** 最近的乾淨盤子或碗來源 */
  private nearestClean(allowDirtySink: boolean, kind: 'plate' | 'bowl' = 'plate'): string | null {
    if (this.freeClean(kind) <= 0) return null;
    const rackKind = kind === 'bowl' ? 'bowls' : 'plates';
    return this.nearest(
      (s, st) =>
        (s.kind === rackKind && (st.n ?? 0) > 0) ||
        (s.kind === 'sink' &&
          (allowDirtySink || (st.d ?? 0) === 0) &&
          ((kind === 'bowl' ? st.nb : st.n) ?? 0) > 0) ||
        ((s.kind === 'counter' || s.kind === rackKind) &&
          st.i?.t === 'plate' &&
          !st.i.d &&
          st.i.c.length === 0 &&
          (st.i.k === 'bowl' ? 'bowl' : 'plate') === kind),
      true,
    );
  }

  /** 最近的空盤／空碗歸還點 */
  private nearestPlateReturn(kind: 'plate' | 'bowl' = 'plate'): string | null {
    const rackKind = kind === 'bowl' ? 'bowls' : 'plates';
    return this.nearest(
      (s, st) =>
        s.kind === 'sink' ||
        (s.kind === 'counter' && !st.i) ||
        (s.kind === rackKind &&
          (!st.i ||
            (st.i.t === 'plate' &&
              !st.i.d &&
              st.i.c.length === 0 &&
              (st.i.k === 'bowl' ? 'bowl' : 'plate') === kind))),
      true,
    );
  }

  private putAway(): string | null {
    return (this.freeCounters > 2 ? this.counter() : null) ?? this.nearest((s) => s.kind === 'trash', true);
  }

  /** 要這道菜的地方：出餐口，或點了它的那張桌子。別人還沒結帳的窗口不能用 */
  private deliverTo(dish: string): string | null {
    const wanted = this.dishes.filter((d) => d.recipe.id === dish);
    if (wanted.length === 0) return null;
    return this.nearest((s) => {
      if (this.call?.at === s.id) return false;
      return (
        (s.kind === 'serve' && wanted.some((d) => !d.order.at)) ||
        ((this.isSeat(s) || s.kind === 'curb') && wanted.some((d) => d.order.at === s.id))
      );
    }, true);
  }

  private withFood(p: Part): string | null {
    if (p === BURNT) return this.nearest((s) => s.kind === 'trash', true);
    if (isBoxPart(p)) {
      const want = p.slice(BOX_PREFIX.length);
      const target = this.nearest(
        (s, st) =>
          (s.kind === 'cooler' || s.kind === 'dispenser') && st.stk?.item === want && st.stk.n < st.stk.cap,
        true,
      );
      return (
        target ??
        this.nearest((s) => s.kind === 'supply' && s.stock?.item === want, true) ??
        this.nearest((s) => s.kind === 'trash', true)
      );
    }
    const direct = this.menu.directDish(p);
    if (direct) {
      const wanted = this.deliverTo(direct);
      if (wanted) return wanted;
      if (this.bell && this.view.level.bell?.stallItems.includes(direct)) {
        const space = this.bell.stall.length < this.bell.cap;
        const onStall = this.bell.stall.filter((x) => x === direct).length;
        const onPrep = this.bell.prep.filter((x) => x === direct).length;
        const maxWant = this.bell.active
          ? this.bell.students.filter((st) => st.r === direct).length
          : Math.max(1, Math.floor(this.bell.cap / this.view.level.bell.stallItems.length));
        if (onStall + onPrep < maxWant) {
          if (this.bell.active && space && onStall < maxWant) {
            const stall = this.nearest((s) => s.kind === 'stall', true);
            if (stall) return stall;
          }
          if (this.bell.prep.length < 6) {
            const prep = this.nearest((s) => s.kind === 'prep', true);
            if (prep) return prep;
          }
          if (space && onStall < maxWant) {
            const stall = this.nearest((s) => s.kind === 'stall', true);
            if (stall) return stall;
          }
        }
      }
      return this.putAway();
    }
    if (this.view.level.service === 'buffet') {
      const slot = this.nearest((s, st) => {
        if (s.kind !== 'buffet' || !st.buf || st.buf.next || st.buf.stock >= st.buf.cap) return false;
        return recipeOf(st.buf.dish).parts[0] === p;
      });
      if (slot) return slot;
    }
    if (this.menu.canBread(p)) {
      const bowl = this.nearest((s) => s.kind === 'breading');
      if (bowl) return bowl;
    }
    if (this.menu.canAssemble(p)) {
      const asm = this.nearest((s, st) => s.kind === 'assemble' && !st.i);
      if (asm) return asm;
    }
    const needed = this.dishes.filter((d) => d.recipe.parts.includes(p));
    const plate = needed.find((d) => d.plate?.at && d.recipe.container && !d.plate.x.includes(p));
    if (plate && this.go(plate.plate!.at)) return plate.plate!.at!.id;
    if (needed.length > 0) {
      const needKind: 'bowl' | 'plate' =
        this.hasBowls &&
        needed.some((d) => d.recipe.container === 'bowl') &&
        !needed.some((d) => d.recipe.container === 'plate')
          ? 'bowl'
          : this.hasBowls && needed.every((d) => d.recipe.container === 'bowl')
            ? 'bowl'
            : 'plate';
      const rack = this.nearestClean(true, needKind);
      if (rack) return rack;
    }
    for (const { recipe, rest } of this.dishes) {
      for (const r of rest) {
        if (r.asm) {
          const { process, built, todo } = r.asm;
          if (this.menu.canCook(process, p) > 0) {
            const oven = this.nearest(
              (s, st) => s.kind === 'stove' && s.item === process && !st.cook && !st.fire,
            );
            if (oven) return oven;
          }
          if (built?.at && this.menu.canCombine(built.x, p)) {
            if (this.go(built.at)) return built.at.id;
          }
          if (p === r.asm.base && !built) return this.counter();
          if (todo.some((t) => t.part === `${p}+`)) {
            const board = this.nearest((s, st) => s.kind === 'board' && !st.i);
            if (board) return board;
          }
          if (todo.some((t) => t.part === p)) return this.counter();
          continue;
        }
        const { process, item } = parsePart(r.part);
        if (process && item === p) {
          const stove = this.nearest((s, st) => s.kind === 'stove' && s.item === process && !st.cook);
          if (stove) return stove;
        } else if (item === `${p}+` || (isBreaded(item) && item.slice(0, -1) === `${p}+`)) {
          const board = this.nearest((s, st) => s.kind === 'board' && !st.i);
          if (board) return board;
        } else if (item === `${p}~`) {
          const asm = this.nearest((s, st) => s.kind === 'assemble' && !st.i);
          if (asm) return asm;
        }
      }
      void recipe;
    }
    if (
      this.dishes.some((d) => d.rest.some((r) => r.asm?.built?.at && this.menu.canCombine(p, r.asm.built.x)))
    ) {
      return this.counter();
    }
    return needed.length > 0 || this.dishes.some((d) => d.recipe.parts.some((x) => x.includes(p)))
      ? (this.counter() ?? this.nearest((s) => s.kind === 'trash', true))
      : this.putAway();
  }

  /** 拿著容器：補齊最急的那道菜 */
  private withPlate(c: Part[], kind: 'plate' | 'bowl' = 'plate'): string | null {
    if (this.view.level.service === 'buffet' && c.length === 0) {
      const table = this.nearest(
        (s) => this.isSeat(s) && this.orders.some((o) => o.at === s.id && o.buf?.s === 'plate' && !o.buf.p),
      );
      if (table) return table;
      return this.nearestPlateReturn(kind) ?? this.counter();
    }
    if (c.length === 1 && this.menu.canCut(c[0]!)) {
      const board = this.nearest((s, st) => s.kind === 'board' && !st.i);
      if (board) return board;
      return this.counter();
    }
    if (c.length === 1 && this.menu.canAssemble(c[0]!)) {
      const asm = this.nearest((s, st) => s.kind === 'assemble' && !st.i);
      if (asm) return asm;
      return this.counter();
    }
    const dish = c.length > 0 ? this.menu.dishOf(c, this.hasBowls ? kind : undefined) : null;
    if (dish) return this.deliverTo(dish) ?? this.counter() ?? this.nearest((s) => s.kind === 'trash', true);
    for (const d of this.dishes) {
      const wantKind: 'bowl' | 'plate' = d.recipe.container === 'bowl' ? 'bowl' : 'plate';
      if (
        !d.recipe.container ||
        (this.hasBowls && wantKind !== kind) ||
        !c.every((p) => d.recipe.parts.includes(p))
      )
        continue;
      if (d.plate && (d.plate.at || d.plate.x !== c)) continue;
      for (const { part, ready } of d.rest) {
        const spot =
          ready === 'box' ? this.nearest((s) => s.kind === 'box' && s.item === part, true) : this.go(ready);
        if (spot) return spot;
      }
    }
    if (c.length === 0) return this.nearestPlateReturn(kind) ?? this.counter();
    return this.counter();
  }

  /** 要切的東西現在有沒有空砧板（扣掉隊友正要拿去切的） */
  private freeBoard(): boolean {
    const free = this.stations.filter((s) => s.kind === 'board' && !this.at(s).i).length;
    const coming = this.mates.filter((m) => m.h?.t === 'food' && this.menu.canCut(m.h.p)).length;
    return free > coming;
  }

  private freeStove(process: Process, item: Part): boolean {
    const free = this.stations.filter(
      (s) => s.kind === 'stove' && s.item === process && !this.at(s).cook && !this.at(s).fire,
    ).length;
    const coming = this.mates.filter((m) => m.h?.t === 'food' && m.h.p === item).length;
    return free > coming;
  }

  private emptyHanded(): string | null {
    const { tick } = this.view;
    const heat = (s: Station, st: StationWire) =>
      s.kind === 'stove' && st.cook ? heatState(s.item as Process, st.cook, tick) : null;
    const burnt = this.nearest((s, st) => heat(s, st) === 'burnt');
    if (burnt) return burnt;
    // 桌邊：去點餐、收小費
    const table = this.nearest((s, st) => {
      if (!this.isSeat(s)) return false;
      return (
        this.orders.some((o) => o.at === s.id && o.ask) || (st.tip !== undefined && st.eat === undefined)
      );
    });
    if (table) return table;

    // 料都好了的菜：拿容器去裝；已經裝到一半的就去拿那個
    const clean = this.nearestClean(false, 'plate');
    if (this.view.level.service === 'buffet') {
      const needsPlate = this.orders.some((o) => o.buf?.s === 'plate' && !o.buf.p);
      if (needsPlate && clean) return clean;
      for (const d of this.dishes) {
        if (!d.rest.every((r) => r.ready)) continue;
        const spot = this.go(d.rest[0]!.ready as Station);
        if (spot) return spot;
      }
    } else {
      for (const d of this.dishes) {
        if (!d.rest.every((r) => r.ready)) continue;
        if (!d.recipe.container) {
          const disp = d.rest[0]!.ready as Station;
          const st = this.at(disp);
          if (st.stk && st.stk.n <= 0) {
            const sup = this.nearest((s) => s.kind === 'supply' && s.stock?.item === d.recipe.id, true);
            if (sup) return sup;
            continue;
          }
          const cup = this.go(disp);
          if (cup) return cup;
        } else if (d.plate) {
          const spot = this.go(d.plate.at);
          if (spot && (d.rest.length > 0 || this.deliverTo(d.recipe.id))) return spot;
        } else {
          const needKind = this.hasBowls && d.recipe.container === 'bowl' ? 'bowl' : 'plate';
          const ware = this.nearestClean(false, needKind);
          if (ware) return ware;
        }
      }
    }
    const dirty = this.nearest((s, st) => s.kind === 'sink' && (st.d ?? 0) > 0);
    if (!clean && dirty) return dirty;
    // 有髒桌且帶位區在等 → 優先收桌
    const hasQueue = [...this.view.entities.keys()].some((k) => /^h\d+$/.test(k));
    if (hasQueue) {
      const dirtyTable = this.nearest((s, st) => this.isSeat(s) && (st.d ?? 0) > 0);
      if (dirtyTable) return dirtyTable;
    }
    // 快燒焦了：先盛起來
    const hot = this.nearest((s, st) => heat(s, st) === 'warn');
    if (hot) return hot;
    const half = this.nearest(
      (s, st) => (s.kind === 'board' || s.kind === 'assemble') && st.w !== undefined && st.w.k === undefined,
    );
    if (half) return half;
    // 做到一半的料拿去下一站
    for (const { rest } of this.dishes) {
      for (const r of rest) {
        if (r.asm) {
          const { base, process, built, todo } = r.asm;
          if (built && todo.length === 0 && built.at && !this.at(built.at).w && this.go(built.at)) {
            if (this.freeStove(process, built.x)) return built.at.id;
          }
          if (!built && this.freeCounters > 0) {
            const box = this.nearest((s) => s.kind === 'box' && s.item === base, true);
            if (box) return box;
          }
          if (built?.at) {
            for (const tp of todo) {
              if (tp.ready && tp.ready !== 'box' && this.go(tp.ready)) return tp.ready.id;
            }
            for (const tp of todo) {
              if (tp.stage && !this.at(tp.stage).w && this.go(tp.stage) && this.freeBoard())
                return tp.stage.id;
            }
            for (const tp of todo) {
              if (tp.missing && this.freeBoard()) {
                const raw = tp.part.replace(/\+$/, '');
                const box = this.nearest((s) => s.kind === 'box' && s.item === raw, true);
                if (box) return box;
              }
            }
          }
          continue;
        }
        const { part, stage } = r;
        if (!stage || this.at(stage).w || !this.go(stage)) continue;
        const { process, item } = parsePart(part);
        const p = (this.at(stage).i as Extract<Item, { t: 'food' }>).p;
        if (p === item) {
          if (process && this.freeStove(process, item)) return stage.id;
        } else if (this.menu.canBread(p)) {
          return stage.id;
        } else if (this.menu.canAssemble(p)) {
          if (this.stations.some((s) => s.kind === 'assemble' && !this.at(s).i)) return stage.id;
        } else if (this.freeBoard()) return stage.id;
      }
    }
    // 去拿還缺的食材（冷藏櫃小菜優先從 R 拿，沒貨去 U 補）
    let blocked = false;
    for (const { recipe, rest } of this.dishes) {
      for (const { part, missing, asm } of rest) {
        if (asm || !missing) continue;
        const cooler = this.stations.find((s) => s.kind === 'cooler' && this.at(s).stk?.item === recipe.id);
        if (cooler) {
          const st = this.at(cooler);
          if ((st.stk?.n ?? 0) > 0) {
            if (this.freeBoard() && this.go(cooler)) return cooler.id;
            blocked = true;
            continue;
          }
          const sup = this.nearest((s) => s.kind === 'supply' && s.stock?.item === recipe.id, true);
          if (sup) return sup;
          continue;
        }
        const { process, item } = parsePart(part);
        const pre = isBreaded(item) ? item.slice(0, -1) : item;
        const needAsm = item.endsWith('~');
        const needBoard = isCut(item) || isCut(pre);
        if (
          needAsm
            ? !this.stations.some((s) => s.kind === 'assemble' && !this.at(s).i)
            : needBoard
              ? !this.freeBoard()
              : isBreaded(item)
                ? false
                : !this.freeStove(process!, item)
        ) {
          blocked = true;
          continue;
        }
        const raw = pre.replace(/[~+]$/, '');
        const box = this.nearest((s) => s.kind === 'box' && s.item === raw, true);
        if (box) return box;
      }
    }
    // 設備被用不到的東西佔著：清掉
    if (blocked) {
      for (const s of this.spare) {
        if ((s.kind === 'board' || (s.kind === 'stove' && heat(s, this.at(s)) !== 'cooking')) && this.go(s)) {
          return s.id;
        }
      }
      const done = this.nearest((s, st) => s.kind === 'board' && st.i !== undefined && !st.w);
      if (done && this.counter()) return done;
    }
    if (dirty) return dirty;
    const dirtyTbl = this.nearest(
      (s, st) =>
        (this.isSeat(s) && (st.d ?? 0) > 0) || (s.kind === 'counter' && st.i?.t === 'plate' && !!st.i.d),
    );
    if (dirtyTbl) return dirtyTbl;
    // 沒事做就順手補存量歸零或偏低的冷藏櫃／飲料機
    const lowStock = this.stations.find(
      (s) => (s.kind === 'cooler' || s.kind === 'dispenser') && this.at(s).stk && this.at(s).stk!.n === 0,
    );
    if (lowStock) {
      const sup = this.nearest((s) => s.kind === 'supply' && s.stock?.item === lowStock.stock?.item, true);
      if (sup) return sup;
    }
    // 上課鐘關卡（2-5）：備餐搬上攤位或提前準備豆漿
    if (this.bell && this.view.level.bell) {
      const space = this.bell.cap - this.bell.stall.length;
      const waveSoon =
        this.bell.active ||
        (this.bell.wave < this.view.level.bell.atSec.length && this.bell.warn - tick <= 35 * 20);
      if (waveSoon && space > 0 && this.bell.prep.length > 0) {
        const prep = this.nearest((s) => s.kind === 'prep');
        if (prep) return prep;
      }
      if (this.bell.active && space > 0) {
        const wantDrink = this.bell.students.find((st) => {
          if (
            this.bell!.stall.filter((x) => x === st.r).length >=
            this.bell!.students.filter((z) => z.r === st.r).length
          )
            return false;
          const r = recipeOf(st.r);
          return r.dispense && this.view.level.bell!.stallItems.includes(st.r);
        });
        if (wantDrink) {
          const disp = this.nearest(
            (s) =>
              s.kind === 'dispenser' && ((s.items?.includes(wantDrink.r) ?? false) || s.item === wantDrink.r),
            true,
          );
          if (disp) return disp;
        }
      }
      if (waveSoon && this.bell.stall.length + this.bell.prep.length < Math.min(2, this.bell.cap)) {
        const disp = this.nearest(
          (s) =>
            s.kind === 'dispenser' &&
            this.view.level.bell!.stallItems.some((d) => s.item === d || (s.items?.includes(d) ?? false)),
          true,
        );
        if (disp) return disp;
      }
    }
    return null;
  }
}
