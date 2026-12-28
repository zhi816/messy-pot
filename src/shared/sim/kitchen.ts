import type { LevelDef, Station } from '../levels/types.ts';
import { cookedPart, recipeById, recipeOf } from '../recipes.ts';
import { heatState, isReady, Menu } from './cooking.ts';
import { RULES } from './rules.ts';
import {
  BURNT,
  type Cooking,
  type EventMap,
  type Item,
  type Part,
  type Process,
  type StationWire,
  type Work,
} from './types.ts';

/** 一個工作站目前的內容 */
export interface StationState {
  i: Item | null;
  w: Work | null;
  cook: Cooking | null;
  fire: boolean;
  /** 水槽裡等著洗的、桌上等著收的 */
  dirty: number;
  /** 水槽裡洗好、還沒被拿走的 */
  done?: number;
  /** 輸送帶：東西移進這格的 tick */
  m?: number;
  /** 桌子：上桌的菜、吃到哪個 tick、留下的小費 */
  on?: string[];
  eat?: number;
  tip?: { pay: number; d: number };
  /** 桌子：這位客人吃完還要再點一輪 */
  again?: true;
  /** 桌子：續點客人第一張單的單號，讓重連後維持同一位外觀 */
  guest?: number;
  /** 自助餐檯：目前菜色、存量、上限、半場換菜排隊中的下一道菜 */
  buf?: { dish: string; stock: number; cap: number; next?: { dish: string; cap: number } };
}

type Why = EventMap['nope']['why'];

/** 走到工作站後發生的事，由 Game 轉成事件、計分與統計 */
export type Outcome =
  | { do: 'nope'; why: Why }
  | { do: 'take' | 'put'; p?: Part }
  /** 沾粉碗：點一下就沾好 */
  | { do: 'bread'; p: Part }
  /** 自助餐檯補菜：一次補 3 份、不超過上限（問題 60） */
  | { do: 'stock'; dish: string; n: number; cap: number }
  /** 開始（或接著）做需要站著的工作 */
  | { do: 'work'; put?: Part }
  | { do: 'plate' }
  /** 開始煮 */
  | { do: 'cook'; p: Part }
  | { do: 'trash' }
  /** 端著一道菜到出餐口，由 Game 配對訂單，再收走手上的 */
  | { do: 'serve'; dish: string };

export interface Hands {
  hold: Item | null;
}

type Plate = Extract<Item, { t: 'plate' }>;

const nope = (why: Why = 'wrong'): Outcome => ({ do: 'nope', why });
const plate = (c: Part[] = []): Plate => ({ t: 'plate', c: [...c].sort() });
const dirtyStack = (d: number): Plate => ({ t: 'plate', c: [], d });
/** n 個乾淨空容器疊在一起 */
export const cleanStack = (n: number): Plate => (n > 1 ? { t: 'plate', c: [], n } : plate());
/** 這一疊乾淨空容器有幾個 */
const countOf = (p: Plate): number => p.n ?? 1;

export class Kitchen {
  readonly state = new Map<string, StationState>();
  readonly menu: Menu;
  /** 開局放在原盤子位的乾淨容器數量。洗好的在洗的人手上，不會自己回到這裡；原位之後就是一般檯面 */
  clean: number;
  /** 半場變化發生了沒 */
  halved = false;

  constructor(
    level: LevelDef,
    readonly stations: readonly Station[],
    plates: number,
  ) {
    this.menu = new Menu(level);
    this.clean = plates;
    for (const s of stations) {
      const buf = s.kind === 'buffet' ? { dish: s.item!, stock: s.start ?? 0, cap: s.cap ?? 5 } : undefined;
      this.state.set(s.id, { i: null, w: null, cook: null, fire: false, dirty: 0, ...(buf ? { buf } : {}) });
    }
  }

  /** 半場才開放的工作站，現在還不能用 */
  closed(station: Station): boolean {
    return station.late === true && !this.halved;
  }

  at(id: string): StationState {
    return this.state.get(id)!;
  }

  /** 用過的容器送去洗：回到第一個水槽；沒有水槽就直接當乾淨的 */
  toSink(n: number): void {
    const sink = this.stations.find((s) => s.kind === 'sink');
    if (!sink) {
      this.clean += n;
      return;
    }
    const st = this.at(sink.id);
    st.dirty += n;
    st.w ??= { d: 0, n: RULES.washTicks };
  }

  /** 點這個工作站「看起來」拿得到東西嗎：用來分辨「被別人拿走了」和「本來就不合理」 */
  offers(station: Station): boolean {
    const st = this.at(station.id);
    if (station.kind === 'plates') return this.clean > 0 || st.i !== null;
    if (station.kind === 'sink' && st.done) return true;
    if (station.kind === 'buffet') return (st.buf?.stock ?? 0) > 0;
    return st.i !== null || st.cook !== null || st.dirty > 0;
  }

  /** 手上的東西 × 工作站 → 當下唯一合理的動作（docs/design/BENCHMARK.md §2.2） */
  use(hands: Hands, station: Station, tick: number, expected: boolean): Outcome {
    if (this.closed(station)) return nope('closed');
    const st = this.at(station.id);
    if (st.fire) return { do: 'work' };
    const { hold } = hands;
    if (!hold) return this.withEmptyHands(hands, station, st, tick, expected);
    if (hold.t === 'food') return this.withFood(hands, hold.p, station, st, tick);
    return hold.d
      ? this.withDirty(hands, hold.d, station, st)
      : this.withPlate(hands, hold, station, st, tick);
  }

  private withEmptyHands(
    hands: Hands,
    station: Station,
    st: StationState,
    tick: number,
    expected: boolean,
  ): Outcome {
    const gone = nope(expected ? 'taken' : 'wrong');
    const pickUp = (): Outcome => {
      if (!st.i) return gone;
      hands.hold = st.i;
      st.i = null;
      return hands.hold.t === 'food' ? { do: 'take', p: hands.hold.p } : { do: 'take' };
    };
    switch (station.kind) {
      case 'box':
        hands.hold = { t: 'food', p: station.item! };
        return { do: 'take', p: station.item! };
      case 'dispenser': {
        const p = this.dispense(station, null);
        if (!p) return nope();
        hands.hold = { t: 'food', p };
        return { do: 'take', p };
      }
      case 'plates': {
        // 原盤子位也是一般檯面：上面放了東西就先拿那個，沒有才拿初始的乾淨盤
        const item = st.i;
        if (!item) return this.takeClean(hands);
        if (item.t !== 'plate' || !item.n) return pickUp();
        hands.hold = plate();
        st.i = cleanStack(item.n - 1);
        return { do: 'take' };
      }
      case 'sink': {
        // 還有要洗的先洗；全部洗完了，才把洗好的整疊拿起來
        if (st.dirty > 0) return { do: 'work' };
        if (!st.done) return nope('none');
        hands.hold = cleanStack(st.done);
        delete st.done;
        return { do: 'take' };
      }
      case 'counter':
      case 'belt': {
        // 一疊乾淨的一次拿一個
        const item = st.i;
        if (item?.t !== 'plate' || !item.n) return pickUp();
        hands.hold = plate();
        st.i = cleanStack(item.n - 1);
        return { do: 'take' };
      }
      case 'board':
        return st.w ? { do: 'work' } : pickUp();
      case 'stove': {
        if (!st.cook) return gone;
        const process = station.item as Process;
        const heat = heatState(process, st.cook, tick);
        if (heat === 'cooking') return nope('busy');
        const p = heat === 'burnt' ? BURNT : cookedPart(process, st.cook.p);
        if (heat === 'burnt') st.cook = null;
        else this.scoop(st);
        hands.hold = { t: 'food', p };
        return { do: 'take', p };
      }
      default:
        return nope();
    }
  }

  private takeClean(hands: Hands): Outcome {
    if (this.clean === 0) return nope('none');
    this.clean--;
    hands.hold = plate();
    return { do: 'take' };
  }

  /** 即時供應機：依手上東西找出符合條件的飲料（空手＝needs 省略） */
  private dispense(station: Station, held: Part | null): Part | null {
    const ids = station.items ?? (station.item ? [station.item] : []);
    for (const id of ids) {
      const r = recipeById(id);
      const d = r?.dispense;
      if ((d?.needs ?? null) !== held) continue;
      return d?.item ?? r?.parts[0] ?? id;
    }
    return null;
  }

  /** 盛走一份。盛了第一份就關火：剩下的不會再燒焦 */
  private scoop(st: StationState): void {
    const cook = st.cook!;
    st.cook = cook.s > 1 ? { p: cook.p, s: cook.s - 1 } : null;
  }

  private withFood(hands: Hands, p: Part, station: Station, st: StationState, tick: number): Outcome {
    const put = (): Outcome => {
      st.i = hands.hold;
      delete st.m;
      hands.hold = null;
      return { do: 'put', p };
    };
    switch (station.kind) {
      case 'counter':
      case 'belt':
        if (!st.i) return put();
        if (st.i.t === 'plate' && !st.i.d && this.menu.canPlate(st.i.c, [p])) {
          // 對著一疊裝菜：只用掉最上面那一個，裝好的拿在手上
          if (st.i.n) {
            hands.hold = plate([p]);
            st.i = cleanStack(st.i.n - 1);
            return { do: 'plate' };
          }
          st.i = plate([...st.i.c, p]);
          hands.hold = null;
          return { do: 'plate' };
        }
        if (st.i.t === 'food') {
          const onCounter = this.menu.canCombine(st.i.p, p);
          if (onCounter) {
            st.i = { t: 'food', p: onCounter };
            delete st.m;
            hands.hold = null;
            return { do: 'put', p: onCounter };
          }
          const inHand = this.menu.canCombine(p, st.i.p);
          if (inHand) {
            hands.hold = { t: 'food', p: inHand };
            st.i = null;
            delete st.m;
            return { do: 'take', p: inHand };
          }
        }
        return nope();
      case 'board': {
        if (!st.i) {
          if (!this.menu.canCut(p)) return nope(this.menu.canBread(p) ? 'bread' : 'wrong');
          put();
          st.w = { d: 0, n: RULES.cutTicks };
          return { do: 'work', put: p };
        }
        if (!st.w && st.i.t === 'food') {
          const inHand = this.menu.canCombine(p, st.i.p);
          if (inHand) {
            hands.hold = { t: 'food', p: inHand };
            st.i = null;
            return { do: 'take', p: inHand };
          }
        }
        return nope();
      }
      case 'stove': {
        const process = station.item as Process;
        const s = this.menu.canCook(process, p);
        if (s === 0)
          return nope(
            this.stepBefore(process, p) ?? (this.menu.isIncomplete(process, p) ? 'incomplete' : 'wrong'),
          );
        if (st.cook) return nope('busy');
        st.cook = { p, s, k: tick };
        hands.hold = null;
        return { do: 'cook', p };
      }
      case 'dispenser': {
        const next = this.dispense(station, p);
        if (!next) return nope();
        hands.hold = { t: 'food', p: next };
        return { do: 'take', p: next };
      }
      case 'breading': {
        if (!this.menu.canBread(p))
          return nope(this.menu.canCut(p) && this.menu.canBread(`${p}+`) ? 'cut' : 'wrong');
        const next = `${p}^`;
        hands.hold = { t: 'food', p: next };
        return { do: 'bread', p: next };
      }
      case 'buffet':
        return this.restockBuffet(hands, st, p, false);
      case 'plates': {
        // 盤子用完後原位就是空檯面，食材可以直接放；上面有盤疊就裝進最上面那個
        if (st.i?.t === 'plate' && !st.i.d && this.menu.canPlate(st.i.c, [p])) {
          if (st.i.n) {
            hands.hold = plate([p]);
            st.i = cleanStack(st.i.n - 1);
            return { do: 'plate' };
          }
          st.i = plate([...st.i.c, p]);
          hands.hold = null;
          return { do: 'plate' };
        }
        if (st.i) return nope();
        if (this.clean === 0) return put();
        if (!this.menu.canPlate([], [p])) return put();
        this.clean--;
        hands.hold = plate([p]);
        return { do: 'plate' };
      }
      case 'sink':
        if (!this.menu.canPlate([], [p])) return nope();
        if (!st.done) return nope('none');
        if (--st.done === 0) delete st.done;
        hands.hold = plate([p]);
        return { do: 'plate' };
      case 'box':
        if (station.item !== p) return nope();
        hands.hold = null;
        return { do: 'put', p };
      case 'trash':
        hands.hold = null;
        return { do: 'trash' };
      case 'serve': {
        const dish = this.menu.directDish(p);
        return dish ? { do: 'serve', dish } : nope('order');
      }
      default:
        return nope();
    }
  }

  /** 要沾粉的料還差哪一步才能下鍋（問題 23）：切或沾粉，講出來，不要只說放不進去 */
  private stepBefore(process: Process, p: Part): 'cut' | 'bread' | null {
    const fries = (x: Part) => this.menu.canBread(x) && this.menu.canCook(process, `${x}^`) > 0;
    if (fries(p)) return 'bread';
    return this.menu.canCut(p) && fries(`${p}+`) ? 'cut' : null;
  }

  private withDirty(hands: Hands, d: number, station: Station, st: StationState): Outcome {
    switch (station.kind) {
      case 'sink':
        st.dirty += d;
        st.w ??= { d: 0, n: RULES.washTicks };
        hands.hold = null;
        return { do: 'work' };
      case 'counter':
      case 'belt':
      case 'plates': {
        const under = st.i?.t === 'plate' ? (st.i.d ?? 0) : 0;
        if (st.i && under === 0) return nope();
        st.i = dirtyStack(under + d);
        delete st.m;
        hands.hold = null;
        return { do: 'put' };
      }
      default:
        return nope();
    }
  }

  private withPlate(hands: Hands, held: Plate, station: Station, st: StationState, tick: number): Outcome {
    if (held.c.length === 0) {
      const stacked = this.stackClean(hands, held, station, st);
      if (stacked) return stacked;
    }
    const add = (parts: Part[]): boolean => {
      if (parts.length === 0 || !this.menu.canPlate(held.c, parts)) return false;
      hands.hold = plate([...held.c, ...parts]);
      return true;
    };
    switch (station.kind) {
      case 'counter':
      case 'belt':
      case 'plates':
      case 'board': {
        const item = st.i;
        if (!item) {
          if (station.kind === 'board') return nope();
          st.i = held;
          delete st.m;
          hands.hold = null;
          return { do: 'put' };
        }
        if (item.t === 'food') {
          if (st.w || !add([item.p])) return nope();
          st.i = null;
          return { do: 'plate' };
        }
        // 兩個容器各裝一半：併到手上這個
        if (item.d || !add(item.c)) return nope();
        st.i = plate();
        return { do: 'plate' };
      }
      case 'stove': {
        const process = station.item as Process;
        if (!st.cook) return nope();
        if (!isReady(process, st.cook, tick)) {
          return nope(heatState(process, st.cook, tick) === 'cooking' ? 'busy' : 'wrong');
        }
        if (!add([cookedPart(process, st.cook.p)])) return nope();
        this.scoop(st);
        return { do: 'plate' };
      }
      case 'box':
        return add([station.item!]) ? { do: 'plate' } : nope();
      case 'buffet': {
        const buf = st.buf;
        if (!buf || held.c.length !== 1 || this.menu.dishOf(held.c) !== buf.dish) return nope();
        return this.restockBuffet(hands, st, held.c[0]!, true);
      }
      case 'sink':
        if (held.c.length > 0) return nope();
        st.done = (st.done ?? 0) + countOf(held);
        hands.hold = null;
        return { do: 'put' };
      case 'serve': {
        const dish = this.menu.dishOf(held.c);
        return dish ? { do: 'serve', dish } : nope('order');
      }
      case 'trash':
        if (held.c.length === 0) return nope();
        hands.hold = plate();
        return { do: 'trash' };
      default:
        return nope();
    }
  }

  /**
   * 手上是乾淨空容器：放到空檯面或另一疊乾淨的上面。
   * 手上是一疊（兩個以上）時只能放下，不能拿去裝菜或丟掉。回傳 null 表示照單一容器的規則走。
   */
  private stackClean(hands: Hands, held: Plate, station: Station, st: StationState): Outcome | null {
    const many = countOf(held) > 1;
    if (station.kind === 'counter' || station.kind === 'belt' || station.kind === 'plates') {
      const under = st.i;
      if (under?.t === 'plate' && under.c.length === 0 && !under.d) {
        st.i = cleanStack(countOf(under) + countOf(held));
        delete st.m;
        hands.hold = null;
        return { do: 'put' };
      }
      return many && under ? nope('stack') : null;
    }
    return many && station.kind !== 'sink' ? nope('stack') : null;
  }

  /**
   * 自助餐檯補菜（問題 60）：煮好的菜拿手上直接點餐檯就能補，不需要盤子；
   * 裝在盤子上也照樣能補（空盤留手上）。補一次加 3 份、不超過上限；
   * 滿了／菜不對拒絕、菜留手上。半場換菜等待舊菜清空期間不再收舊菜。
   */
  private restockBuffet(hands: Hands, st: StationState, part: Part, fromPlate: boolean): Outcome {
    const buf = st.buf;
    if (!buf) return nope();
    const rec = recipeOf(buf.dish);
    const matches = rec.parts.length === 1 && rec.parts[0] === part;
    if (buf.next) return nope(matches ? 'wrong' : 'busy');
    if (!matches) return nope();
    if (buf.stock >= buf.cap) return nope('full');
    buf.stock = Math.min(buf.cap, buf.stock + 3);
    hands.hold = fromPlate ? plate() : null;
    return { do: 'stock', dish: buf.dish, n: buf.stock, cap: buf.cap };
  }

  /** 手上這樣東西是哪一道菜 */
  dishIn(item: Item | null): string | null {
    if (!item) return null;
    if (item.t === 'food') return this.menu.directDish(item.p);
    return item.d ? null : this.menu.dishOf(item.c);
  }

  wire(station: Station): StationWire | null {
    const st = this.at(station.id);
    const out: StationWire = {};
    if (this.closed(station)) out.off = 1;
    if (st.i) out.i = st.i;
    if (st.w) out.w = st.w;
    if (st.cook) out.cook = st.cook;
    if (st.dirty > 0) out.d = st.dirty;
    if (station.kind === 'plates' && this.clean > 0) out.n = this.clean;
    if (station.kind === 'sink' && st.done) out.n = st.done;
    if (st.fire) out.fire = 1;
    if (st.i && st.m !== undefined) out.m = st.m;
    if (st.on && st.on.length > 0) out.on = st.on;
    if (st.eat !== undefined) out.eat = st.eat;
    if (st.again) out.again = 1;
    if ((st.eat !== undefined || st.again) && st.guest !== undefined) out.guest = st.guest;
    if (st.tip) out.tip = st.tip;
    if (st.buf) {
      out.buf = {
        dish: st.buf.dish,
        stock: st.buf.stock,
        cap: st.buf.cap,
        ...(st.buf.next ? { next: st.buf.next.dish } : {}),
      };
    }
    return Object.keys(out).length > 0 ? out : null;
  }
}
