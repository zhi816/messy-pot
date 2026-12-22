import type { LevelDef, Station } from '../levels/types.ts';
import { INGREDIENTS, type IngredientId, ingredientOf, isCut } from '../recipes.ts';
import { heatOf, heatState, isReady, isWare, Menu, servingOf } from './cooking.ts';
import { RULES } from './rules.ts';
import type { Cookware, EventMap, Item, Part, StationWire, Work } from './types.ts';

/** 一個工作站目前的內容 */
export interface StationState {
  i: Item | null;
  w: Work | null;
  n: number;
  fire: boolean;
  /** 輸送帶：東西移進這格的 tick */
  m?: number;
}

/** 走到工作站後發生的事，由 Game 轉成事件、計分與統計 */
export type Outcome =
  | { do: 'nope'; why: EventMap['nope']['why'] }
  | { do: 'take' | 'put'; p?: Part }
  /** 開始（或接著）做需要站著的工作 */
  | { do: 'work'; put?: Part }
  /** 裝盤；cooked = 料來自鍋子 */
  | { do: 'plate' }
  /** 下鍋；full = 料齊了開始煮 */
  | { do: 'fill'; full: boolean }
  | { do: 'trash' }
  /** 端著菜到出餐口，由 Game 配對訂單 */
  | { do: 'serve'; dish: string };

export interface Hands {
  hold: Item | null;
}

const nope = (why: EventMap['nope']['why'] = 'wrong'): Outcome => ({ do: 'nope', why });
const plate = (c: Part[] = []): Item => ({ t: 'plate', c: [...c].sort() });
const canCut = (p: Part): boolean => !isCut(p) && INGREDIENTS[ingredientOf(p) as IngredientId]?.cut === true;

export class Kitchen {
  readonly state = new Map<string, StationState>();
  readonly menu: Menu;

  constructor(
    level: LevelDef,
    readonly stations: readonly Station[],
    plates: number,
  ) {
    this.menu = new Menu(level);
    let rackFilled = false;
    for (const s of stations) {
      const st: StationState = { i: null, w: null, n: 0, fire: false };
      if (s.kind === 'stove') st.i = { t: s.item === 'pan' ? 'pan' : 'pot', c: [], b: 0 };
      if (s.kind === 'plates' && !rackFilled) {
        st.n = plates;
        rackFilled = true;
      }
      this.state.set(s.id, st);
    }
  }

  at(id: string): StationState {
    return this.state.get(id)!;
  }

  firstOf(kind: Station['kind']): StationState | null {
    const s = this.stations.find((x) => x.kind === kind);
    return s ? this.at(s.id) : null;
  }

  /** 點這個工作站「看起來」拿得到東西嗎：用來分辨「被別人拿走了」和「本來就不合理」 */
  offers(station: Station): boolean {
    const st = this.at(station.id);
    return st.i !== null || st.n > 0;
  }

  /** 手上的東西 × 工作站 → 當下唯一合理的動作（docs/design/BENCHMARK.md §2.2） */
  use(hands: Hands, station: Station, tick: number, expected: boolean): Outcome {
    const st = this.at(station.id);
    if (st.fire) return { do: 'work' };
    const hold = hands.hold;
    if (!hold) return this.withEmptyHands(hands, station, st, tick, expected);
    if (hold.t === 'food') return this.withFood(hands, hold.p, station, st, tick);
    if (hold.t === 'plate') return this.withPlate(hands, hold, station, st, tick);
    return this.withWare(hands, hold, station, st, tick);
  }

  private withEmptyHands(
    hands: Hands,
    station: Station,
    st: StationState,
    tick: number,
    expected: boolean,
  ): Outcome {
    const gone = nope(expected ? 'taken' : 'wrong');
    switch (station.kind) {
      case 'box':
        hands.hold = { t: 'food', p: station.item! };
        return { do: 'take', p: station.item! };
      case 'plates':
      case 'return':
        if (st.n === 0) return gone;
        st.n--;
        hands.hold = station.kind === 'return' ? { t: 'plate', d: 1, c: [] } : plate();
        return { do: 'take' };
      case 'counter':
      case 'belt':
        return this.pickUp(hands, st, tick) ?? gone;
      case 'board':
        if (st.w) return { do: 'work' };
        return this.pickUp(hands, st, tick) ?? gone;
      case 'stove': {
        // 正在煮或空鍋：拿起來沒有意義，多半是誤點
        if (!isWare(st.i) || st.i.c.length === 0 || heatState(st.i, tick) === 'cooking') return nope();
        return this.pickUp(hands, st, tick) ?? gone;
      }
      case 'sink':
        return st.n > 0 ? { do: 'work' } : nope();
      default:
        return nope();
    }
  }

  private withFood(hands: Hands, p: Part, station: Station, st: StationState, tick: number): Outcome {
    switch (station.kind) {
      case 'counter':
      case 'belt':
        if (!st.i) return this.putDown(hands, st, tick);
        if (st.i.t === 'plate' && !st.i.d && this.menu.canPlate(st.i.c, [p])) {
          st.i = plate([...st.i.c, p]);
          hands.hold = null;
          return { do: 'plate' };
        }
        return isWare(st.i) ? this.fill(st.i, p, hands, null) : nope();
      case 'board':
        if (st.i || !canCut(p)) return nope();
        st.i = { t: 'food', p };
        st.w = { d: 0, n: RULES.cutTicks };
        hands.hold = null;
        return { do: 'work', put: p };
      case 'stove':
        return isWare(st.i) ? this.fill(st.i, p, hands, tick) : nope();
      case 'plates':
        if (st.n === 0 || !this.menu.canPlate([], [p])) return nope();
        st.n--;
        hands.hold = plate([p]);
        return { do: 'plate' };
      case 'box':
        if (station.item !== p) return nope();
        hands.hold = null;
        return { do: 'put', p };
      case 'trash':
        hands.hold = null;
        return { do: 'trash' };
      default:
        return nope();
    }
  }

  private withPlate(
    hands: Hands,
    held: Extract<Item, { t: 'plate' }>,
    station: Station,
    st: StationState,
    tick: number,
  ): Outcome {
    if (held.d) {
      if (station.kind === 'sink') {
        st.n++;
        st.w ??= { d: 0, n: RULES.washTicks };
        hands.hold = null;
        return { do: 'work' };
      }
      if (station.kind === 'return') {
        st.n++;
        hands.hold = null;
        return { do: 'put' };
      }
      return (station.kind === 'counter' || station.kind === 'belt') && !st.i
        ? this.putDown(hands, st, tick)
        : nope();
    }
    const add = (parts: Part[]): boolean => {
      if (parts.length === 0 || !this.menu.canPlate(held.c, parts)) return false;
      hands.hold = plate([...held.c, ...parts]);
      return true;
    };
    switch (station.kind) {
      case 'counter':
      case 'belt':
      case 'board':
      case 'stove': {
        const item = st.i;
        if (!item) return station.kind === 'board' ? nope() : this.putDown(hands, st, tick);
        if (item.t === 'food') {
          if (st.w || !add([item.p])) return nope();
          st.i = null;
          return { do: 'plate' };
        }
        if (item.t === 'plate') {
          // 兩個盤子各裝一半：併到手上這盤
          if (item.d || !add(item.c)) return nope();
          st.i = plate();
          return { do: 'plate' };
        }
        if (!isReady(item, tick) || !add([servingOf(item)])) return nope();
        st.i = { t: item.t, c: [], b: 0 };
        return { do: 'plate' };
      }
      case 'box':
        return add([station.item!]) ? { do: 'plate' } : nope();
      case 'plates':
        if (held.c.length > 0) return nope();
        st.n++;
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

  private withWare(hands: Hands, held: Cookware, station: Station, st: StationState, tick: number): Outcome {
    switch (station.kind) {
      case 'stove':
        return st.i ? nope() : this.putDown(hands, st, tick, true);
      case 'counter':
      case 'belt':
      case 'board': {
        const item = st.i;
        if (!item) return station.kind === 'board' ? nope() : this.putDown(hands, st, tick);
        if (item.t === 'plate' && !item.d && isReady(held, tick)) {
          const serving = servingOf(held);
          if (!this.menu.canPlate(item.c, [serving])) return nope();
          st.i = plate([...item.c, serving]);
          hands.hold = { t: held.t, c: [], b: 0 };
          return { do: 'plate' };
        }
        if (item.t === 'food' && !st.w && this.menu.canCook(held, item.p)) {
          held.c = [...held.c, item.p].sort();
          st.i = null;
          return { do: 'fill', full: this.menu.isComplete(held) };
        }
        return nope();
      }
      case 'box':
        if (!this.menu.canCook(held, station.item!)) return nope();
        held.c = [...held.c, station.item!].sort();
        return { do: 'fill', full: this.menu.isComplete(held) };
      case 'trash':
        if (held.c.length === 0) return nope();
        hands.hold = { t: held.t, c: [], b: 0 };
        return { do: 'trash' };
      default:
        return nope();
    }
  }

  private pickUp(hands: Hands, st: StationState, tick: number): Outcome | null {
    if (!st.i) return null;
    hands.hold = isWare(st.i) ? { t: st.i.t, c: st.i.c, b: heatOf(st.i, tick) } : st.i;
    st.i = null;
    return hands.hold.t === 'food' ? { do: 'take', p: hands.hold.p } : { do: 'take' };
  }

  private putDown(hands: Hands, st: StationState, tick: number, onHeat = false): Outcome {
    const item = hands.hold!;
    st.i = item;
    delete st.m;
    hands.hold = null;
    if (onHeat && isWare(item)) this.heatUp(item, tick);
    return item.t === 'food' ? { do: 'put', p: item.p } : { do: 'put' };
  }

  /** tick = null 表示鍋子不在爐上，料齊了也先不加熱 */
  private fill(ware: Cookware, p: Part, hands: Hands, tick: number | null): Outcome {
    if (!this.menu.canCook(ware, p)) return nope();
    ware.c = [...ware.c, p].sort();
    hands.hold = null;
    const full = this.menu.isComplete(ware);
    if (tick !== null) this.heatUp(ware, tick);
    return { do: 'fill', full };
  }

  /** 料齊了才會開始受熱；燒焦的鍋子要先清掉 */
  private heatUp(ware: Cookware, tick: number): void {
    if (this.menu.isComplete(ware) && heatState(ware, tick) !== 'burnt') ware.k = tick;
  }

  wire(id: string): StationWire | null {
    const st = this.at(id);
    const out: StationWire = {};
    if (st.i) out.i = st.i;
    if (st.w) out.w = st.w;
    if (st.n > 0) out.n = st.n;
    if (st.fire) out.fire = 1;
    if (st.i && st.m !== undefined) out.m = st.m;
    return Object.keys(out).length > 0 ? out : null;
  }
}
