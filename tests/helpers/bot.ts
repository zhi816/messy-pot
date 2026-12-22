import type { Json } from '../../src/shared/entities.ts';
import { cellOf, standCells } from '../../src/shared/grid.ts';
import type { LevelDef, LevelMap, Station } from '../../src/shared/levels/types.ts';
import { parsePart, recipeById } from '../../src/shared/recipes.ts';
import { heatState, isReady, isWare, Menu, servingOf } from '../../src/shared/sim/cooking.ts';
import { RULES } from '../../src/shared/sim/rules.ts';
import type { ChefWire, Cookware, Item, OrderWire, Part, StationWire } from '../../src/shared/sim/types.ts';

/**
 * 會做菜的測試機器人。只看線上狀態（和真人看到的一樣）並回答「接下來點哪個工作站」，
 * 所以同一份程式可以驗證關卡過得了，也能接上真的伺服器跑整局。
 * 它照固定順序做事、不預測，水準大約是認真但不熟練的玩家。
 */
export interface BotView {
  level: LevelDef;
  map: LevelMap;
  tick: number;
  entities: ReadonlyMap<string, Json>;
}

type Need = { kind: 'raw' | 'cut'; part: Part; ware?: string };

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
}

class Turn {
  private readonly here: number;
  private readonly mates: ChefWire[] = [];
  private orders: OrderWire[] = [];
  private readonly trays: Station[];
  /** 別人正要去或正在用的工作站 */
  private readonly busy = new Set<string>();

  constructor(
    private readonly view: BotView,
    seat: number,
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
        if (mate.g) this.busy.add(mate.g);
        if (mate.j) this.busy.add(mate.j);
      }
      if (/^o\d+$/.test(id)) this.orders.push(value as unknown as OrderWire);
    }
    this.orders.sort((a, b) => (a.d ?? a.b + a.n) - (b.d ?? b.b + b.n) || a.b - b.b);
    this.trays = view.map.stations.filter((s) => s.kind === 'serve' && s.item);
    if (this.trays.length > 0) this.orders = this.refills();
  }

  /** 餐檯維持幾份存貨 */
  private static readonly STOCK = 3;

  /** 自助餐：不看客人，看哪一格快空了。一筆＝要做一次（熱菜一鍋好幾份） */
  private refills(): OrderWire[] {
    const waiting = (r: string) => this.orders.filter((o) => o.r === r).length;
    return this.trays
      .map((s) => ({ r: this.dishAt(s)!, n: this.at(s).n ?? 0 }))
      .map(({ r, n }) => ({ r, short: Turn.STOCK + waiting(r) - n }))
      .filter((t) => t.short > 0)
      .sort((a, b) => b.short - a.short)
      .flatMap(({ r, short }) => {
        const { ware } = parsePart(recipeById(r)!.parts[0]!);
        const times = Math.ceil(short / (ware ? (this.view.level.batch ?? 1) : 1));
        return Array.from({ length: times }, () => ({ r, b: 0, n: 0, d: 0 }));
      });
  }

  private dishAt(tray: Station): string | undefined {
    return this.at(tray).r ?? tray.item;
  }

  /** 這份料可以直接補上哪個餐檯 */
  private trayFor(p: Part): string | null {
    const dish = this.menu.dishOf([p]);
    return dish
      ? this.nearest(
          (s, st) => s.kind === 'serve' && this.dishAt(s) === dish && (st.n ?? 0) < RULES.traySize,
          true,
        )
      : null;
  }

  /** 桌邊：該去點餐或收小費的桌子 */
  private tableToVisit(): string | null {
    return this.nearest((s, st) => {
      if (s.kind !== 'table') return false;
      const done = st.eat === undefined || this.view.tick >= st.eat;
      return this.orders.some((o) => o.at === s.id && o.ask) || (st.tip !== undefined && done);
    });
  }

  /** 裝好的這盤要送去哪：出餐口，或點了這道菜的那張桌子 */
  private readonly deliverTo =
    (c: Part[]) =>
    (s: Station): boolean => {
      if (s.item || (s.kind !== 'serve' && s.kind !== 'table')) return false;
      if (s.kind === 'serve' && !s.tag) return true;
      return this.orders.some((o) => o.at === s.id && this.menu.dishOf(c) === o.r);
    };

  private at(s: Station): StationWire {
    return (this.view.entities.get(s.id) as unknown as StationWire) ?? {};
  }

  /** 每格屬於哪一塊走得通的區域（隔間、門會把廚房分成幾塊） */
  private readonly zones = new Map<number, number>();

  private zoneOf(cell: number): number {
    const known = this.zones.get(cell);
    if (known !== undefined) return known;
    const g = this.view.map.grid;
    const todo = [cell];
    this.zones.set(cell, cell);
    while (todo.length > 0) {
      const c = todo.pop()!;
      const x = c % g.w;
      const y = Math.floor(c / g.w);
      for (const [dx, dy] of [
        [1, 0],
        [-1, 0],
        [0, 1],
        [0, -1],
      ] as const) {
        if (x + dx < 0 || y + dy < 0 || x + dx >= g.w || y + dy >= g.h) continue;
        const next = cellOf(g, x + dx, y + dy);
        if (g.walk[next] !== 1 || this.zones.has(next)) continue;
        this.zones.set(next, cell);
        todo.push(next);
      }
    }
    return cell;
  }

  /** 站在哪幾塊區域可以碰到這個工作站 */
  private sides(s: Station): number[] {
    return standCells(this.view.map.grid, s.cell).map((c) => this.zoneOf(c.cell));
  }

  private reach(s: Station): boolean {
    return this.sides(s).includes(this.zoneOf(this.here));
  }

  /** 走得到、沒有人在用、離我最近的 */
  private nearest(test: (s: Station, st: StationWire) => boolean, shared = false): string | null {
    let best: string | null = null;
    let bestDistance = Number.POSITIVE_INFINITY;
    const g = this.view.map.grid;
    const hx = this.here % g.w;
    const hy = Math.floor(this.here / g.w);
    for (const s of this.view.map.stations) {
      if ((!shared && this.busy.has(s.id)) || !test(s, this.at(s))) continue;
      const d = Math.abs(s.x - hx) + Math.abs(s.y - hy);
      if (d < bestDistance && this.reach(s)) {
        best = s.id;
        bestDistance = d;
      }
    }
    return best;
  }

  private items(): Item[] {
    const out: Item[] = [];
    for (const s of this.view.map.stations) {
      const i = this.at(s).i;
      if (i) out.push(i);
    }
    for (const m of this.mates) {
      if (m.h) out.push(m.h);
      // 隊友空手走向食材箱：當作已經拿到了，不要兩個人拿一樣的
      const goal = !m.h && m.g ? this.view.map.stations.find((s) => s.id === m.g) : null;
      if (goal?.kind === 'box') out.push({ t: 'food', p: goal.item! });
    }
    if (this.me.h) out.push(this.me.h);
    return out;
  }

  /** 依訂單先後，扣掉場上已經有的，列出還缺什麼 */
  private needs(): Need[] {
    const pool = this.items().map((i) => (isWare(i) ? { ...i, c: [...i.c] } : i));
    const take = (test: (i: Item) => boolean): Item | null => {
      const k = pool.findIndex(test);
      return k >= 0 ? pool.splice(k, 1)[0]! : null;
    };
    const wares = pool.filter(isWare).filter((w) => heatState(w, this.view.tick) !== 'burnt');
    const out: Need[] = [];
    for (const order of this.orders) {
      const parts = [...recipeById(order.r)!.parts];
      const plate = pool
        .filter((i): i is Extract<Item, { t: 'plate' }> => i.t === 'plate' && !i.d && i.c.length > 0)
        .filter((p) => p.c.every((c) => parts.includes(c)))
        .sort((a, b) => b.c.length - a.c.length)[0];
      if (plate) {
        pool.splice(pool.indexOf(plate), 1);
        for (const c of plate.c) parts.splice(parts.indexOf(c), 1);
      }
      for (const part of parts) {
        const { ware, items } = parsePart(part);
        if (!ware) {
          // 不用切的料（麵包、飲料）最後端著盤子去箱子拿就好
          if (part.endsWith('+') || this.cuttable(part)) this.want(part, take, out);
          continue;
        }
        const pot = wares
          .filter((w) => w.t === ware && w.c.every((c) => items.includes(c)))
          .sort((a, b) => b.c.length - a.c.length)[0];
        if (!pot) continue;
        wares.splice(wares.indexOf(pot), 1);
        const rest = [...items];
        for (const c of pot.c) rest.splice(rest.indexOf(c), 1);
        for (const item of rest) this.want(item, take, out, ware);
      }
    }
    return out;
  }

  private want(part: Part, take: (t: (i: Item) => boolean) => Item | null, out: Need[], ware?: string) {
    if (take((i) => i.t === 'food' && i.p === part)) return;
    const raw = part.replace(/\+$/, '');
    if (raw !== part && take((i) => i.t === 'food' && i.p === raw)) return;
    const need: Need = { kind: raw === part ? 'raw' : 'cut', part: raw };
    if (ware) need.ware = ware;
    out.push(need);
  }

  /** 放在這裡的東西最後會停在哪（輸送帶會一路送到底） */
  private endOf(s: Station): Station {
    const g = this.view.map.grid;
    let end = s;
    for (let n = 0; end.kind === 'belt' && n < 20; n++) {
      const dir = end.dir ?? 1;
      const next = this.view.map.byCell.get(
        cellOf(g, end.x + [0, 1, 0, -1][dir]!, end.y + [-1, 0, 1, 0][dir]!),
      );
      if (next?.kind !== 'belt' && next?.kind !== 'counter') break;
      end = next;
    }
    return end;
  }

  /** 自己走不到目的地：放到兩邊都碰得到的檯面，或會送過去的輸送帶。from 已經在那種地方就不用再搬 */
  private handOver(goal: (s: Station, st: StationWire) => boolean, from?: Station): string | null {
    const targets = this.view.map.stations.filter((s) => goal(s, this.at(s)));
    if (targets.length === 0 || targets.some((s) => this.reach(s))) return null;
    const wanted = new Set(targets.flatMap((s) => this.sides(s)));
    const passes = (s: Station) => this.sides(this.endOf(s)).some((z) => wanted.has(z));
    if (from && (from.kind === 'counter' || from.kind === 'belt') && passes(from)) return null;
    return this.nearest((s, st) => !st.i && (s.kind === 'counter' || s.kind === 'belt') && passes(s));
  }

  private counter(): string | null {
    return this.nearest((s, st) => s.kind === 'counter' && !st.i);
  }

  private goOrPass(goal: (s: Station, st: StationWire) => boolean, from?: Station): string | null {
    return this.nearest(goal) ?? this.handOver(goal, from);
  }

  decide(): string | null {
    const h = this.me.h;
    const fire = this.nearest((_, st) => st.fire === 1);
    if (fire) return fire;
    if (!h) return this.emptyHanded();
    if (h.t === 'food') return this.withFood(h.p);
    if (h.t === 'plate') return this.withPlate(h);
    return this.withWare(h);
  }

  /** 盤子在另一邊：直接裝盤的料也要送過去 */
  private toRack(p: Part, from?: Station): string | null {
    const wanted = this.orders.some((o) => (recipeById(o.r)!.parts as Part[]).includes(p));
    return wanted ? this.handOver((s) => s.kind === 'plates', from) : null;
  }

  private withFood(p: Part): string | null {
    const plate = (s: Station, st: StationWire) =>
      s.kind === 'counter' &&
      st.i?.t === 'plate' &&
      !st.i.d &&
      st.i.c.length > 0 &&
      this.menu.canPlate(st.i.c, [p]);
    const pot = (_: Station, st: StationWire) => isWare(st.i) && this.menu.canCook(st.i, p);
    const tray = this.trayFor(p);
    if (tray) return tray;
    const usable = p.endsWith('+') || !this.cuttable(p);
    if (usable) {
      const go = this.nearest(plate) ?? this.goOrPass(pot) ?? this.toRack(p);
      if (go) return go;
    } else {
      const go = this.goOrPass((s, st) => s.kind === 'board' && !st.i);
      if (go) return go;
    }
    // 現在用不上：先放著；檯面全滿就丟掉
    return this.counter() ?? this.nearest((s) => s.kind === 'trash');
  }

  private cuttable(p: Part): boolean {
    return [...this.view.level.menu].some((m) =>
      recipeById(m.r)!.parts.some((x) => parsePart(x).items.includes(`${p}+`)),
    );
  }

  /** 這盤最適合補成哪張單，回傳還缺的料；先挑料已經到齊的單 */
  private targetFor(c: Part[]): Part[] | null {
    let first: Part[] | null = null;
    for (const o of this.orders) {
      const rest = [...recipeById(o.r)!.parts] as Part[];
      if (!c.every((x) => rest.includes(x) && rest.splice(rest.indexOf(x), 1))) continue;
      if (this.assembled(rest)) return rest;
      first ??= rest;
    }
    return first;
  }

  /** 不用加工、箱子裡就有的料 */
  private boxed(part: Part): boolean {
    return this.view.map.stations.some((s) => s.kind === 'box' && s.item === part);
  }

  private hasPart(s: Station, st: StationWire, part: Part): boolean {
    if (s.kind === 'box') return s.item === part;
    if (!st.i || st.w) return false;
    if (st.i.t === 'food') return st.i.p === part;
    if (!isWare(st.i)) return false;
    const state = heatState(st.i, this.view.tick);
    return (state === 'done' || state === 'warn') && servingOf(st.i) === part;
  }

  private withPlate(h: Extract<Item, { t: 'plate' }>): string | null {
    if (h.d) return this.goOrPass((s) => s.kind === 'sink') ?? this.counter();
    const rest = this.targetFor(h.c);
    if (rest?.length === 0) return this.goOrPass(this.deliverTo(h.c)) ?? this.counter();
    if (rest) {
      for (const part of rest) {
        const go = this.nearest((s, st) => this.hasPart(s, st, part), true);
        if (go) return go;
      }
      // 只剩箱子裡的料，而且箱子在另一邊：把盤子傳過去
      if (h.c.length > 0 && rest.every((p) => this.boxed(p))) {
        const pass = this.handOver((s) => s.kind === 'box' && rest.includes(s.item!));
        if (pass) return pass;
      }
    }
    if (h.c.length === 0) {
      // 換個空盤回架上，手才空得出來
      return this.nearest((s) => s.kind === 'plates') ?? this.counter();
    }
    return this.counter();
  }

  private withWare(h: Cookware): string | null {
    const state = heatState(h, this.view.tick);
    if (state === 'burnt') return this.nearest((s) => s.kind === 'trash') ?? this.counter();
    const tray = isReady(h, this.view.tick) ? this.trayFor(servingOf(h)) : null;
    if (tray) return tray;
    return this.nearest((s, st) => s.kind === 'stove' && !st.i, true) ?? this.counter();
  }

  private emptyHanded(): string | null {
    const { tick } = this.view;
    // 1. 燒焦的鍋子
    const burnt = this.nearest((_, st) => isWare(st.i) && heatState(st.i, tick) === 'burnt');
    if (burnt) return burnt;
    const table = this.tableToVisit();
    if (table) return table;
    // 餐檯缺的菜已經煮好：整鍋端走
    const ready = this.nearest(
      (_, st) => isWare(st.i) && isReady(st.i, tick) && this.trayFor(servingOf(st.i)) !== null,
    );
    if (ready) return ready;
    // 2. 裝好的菜、裝到一半且料到齊的盤子
    const served = this.nearest(
      (s, st) =>
        (s.kind === 'counter' || s.kind === 'belt') &&
        st.i?.t === 'plate' &&
        !st.i.d &&
        st.i.c.length > 0 &&
        this.platable(st.i.c, s),
    );
    if (served) return served;
    // 3. 有一道菜的料全部好了：拿盤子
    if (this.orders.some((o) => this.assembled([...recipeById(o.r)!.parts]))) {
      const rack = this.nearest(
        (s, st) =>
          (s.kind === 'plates' && (st.n ?? 0) > 0) ||
          (s.kind === 'counter' && st.i?.t === 'plate' && !st.i.d && st.i.c.length === 0),
        true,
      );
      if (rack) return rack;
    }
    // 4. 洗盤子（盤子快用完時優先）
    const rackEmpty = this.view.map.stations.every((s) => s.kind !== 'plates' || !this.at(s).n);
    const wash = () =>
      this.nearest((s, st) => s.kind === 'sink' && (st.n ?? 0) > 0) ??
      this.nearest(
        (s, st) =>
          (s.kind === 'return' && (st.n ?? 0) > 0) ||
          (s.kind === 'table' && st.i?.t === 'plate' && st.eat === undefined) ||
          ((s.kind === 'counter' || s.kind === 'belt') &&
            st.i?.t === 'plate' &&
            st.i.d === 1 &&
            this.goOrPass((x) => x.kind === 'sink', s) !== null),
      );
    if (rackEmpty) {
      const go = wash();
      if (go) return go;
    }
    // 5. 切到一半、切好或放在檯面上、等著下一步的食材
    const half = this.nearest((s, st) => s.kind === 'board' && st.w !== undefined && st.w.k === undefined);
    if (half) return half;
    const next = this.nearest((s, st) => {
      if (st.i?.t !== 'food' || st.w || s.kind === 'stove') return false;
      return this.usefulFood(st.i.p, s);
    });
    if (next) return next;
    // 輸送帶末端堵住了，後面還有東西：先拿下來放檯面
    const jam = this.nearest((s, st) => s.kind === 'belt' && st.i != null && this.jammed(s));
    if (jam && this.counter()) return jam;
    // 6. 去拿還缺的食材
    for (const need of this.needs()) {
      if (need.kind === 'cut' && !this.freeBoard()) continue;
      const box = this.nearest((s) => s.kind === 'box' && s.item === need.part, true);
      if (box) return box;
    }
    return wash();
  }

  private jammed(end: Station): boolean {
    return (
      this.endOf(end) === end &&
      this.view.map.stations.some(
        (s) => s !== end && s.kind === 'belt' && this.at(s).i && this.endOf(s) === end,
      )
    );
  }

  /** 砧板有空，而且還沒有人拿著要切的東西過去佔滿 */
  private freeBoard(): boolean {
    const free = this.view.map.stations.filter((s) => s.kind === 'board' && !this.at(s).i).length;
    const coming = this.mates.filter((m) => m.h?.t === 'food' && this.cuttable(m.h.p)).length;
    return free > coming;
  }

  private platable(c: Part[], from: Station): boolean {
    const rest = this.targetFor(c);
    if (rest?.length === 0) return this.goOrPass(this.deliverTo(c), from) !== null;
    return rest !== null && this.assembled(rest);
  }

  /** 這些料現在都拿得到（已切好或煮好，或箱子裡就有）；至少有一樣在我這邊，才輪得到我動手 */
  private assembled(rest: Part[]): boolean {
    const here = (part: Part) => this.nearest((s, st) => this.hasPart(s, st, part), true) !== null;
    return rest.some(here) && rest.every((part) => this.boxed(part) || here(part));
  }

  /** 檯面上的這份食材現在拿起來有地方去嗎 */
  private usefulFood(p: Part, from: Station): boolean {
    if (this.trayFor(p)) return true;
    const usable = p.endsWith('+') || !this.cuttable(p);
    if (!usable)
      return this.freeBoard() && this.goOrPass((s, st) => s.kind === 'board' && !st.i, from) !== null;
    const pot = (_: Station, st: StationWire) => isWare(st.i) && this.menu.canCook(st.i, p);
    if (this.goOrPass(pot, from)) return true;
    if (this.toRack(p, from)) return true;
    // 切好的東西佔著砧板，而且還有別的要切：先移到檯面
    const boards = this.view.map.stations.filter((s) => s.kind === 'board' && this.reach(s));
    return from.kind === 'board' && boards.every((s) => this.at(s).i) && this.counter() !== null;
  }
}
