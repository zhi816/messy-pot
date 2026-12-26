import { TICK_HZ } from '../config.ts';
import type { LevelDef } from '../levels/types.ts';
import { priceOf, recipeOf } from '../recipes.ts';
import { type Mood, RULES } from './rules.ts';

/** 出單排程、耐心、菜價、星數門檻。公式見 docs/design/BENCHMARK.md §4–§6，和 levels.py 的 plan() 一致。 */

export interface LevelPlan {
  /** 每張單從開始計時起算的 tick。前 planned 張是預定名單，後面是做得比預定快時才用到的 */
  at: number[];
  planned: number;
  /** M：預定名單全部以綠色送達的總分 */
  max: number;
  /** 容器總數 */
  plates: number;
}

/** 四捨五入到最接近的 5 */
export const round5 = (x: number): number => Math.floor(x / RULES.roundTo + 0.5 + 1e-9) * RULES.roundTo;

/** 半場前（0）或後（1）、crew 個人玩時客人點的東西。一批一樣的東西，人少時份數會減少 */
export function cycleOf(level: LevelDef, half: 0 | 1, crew: number): readonly (readonly string[])[] {
  const cycle = (half === 1 && level.change?.orderCycle) || level.cycle;
  const most = RULES.batch(crew);
  return cycle.map((order) => {
    // 平常一張單同樣的東西最多兩份，不用減
    if (order.length <= most) return order;
    const count = new Map<string, number>();
    return order.filter((dish) => {
      const n = (count.get(dish) ?? 0) + 1;
      count.set(dish, n);
      return n <= most;
    });
  });
}

/** 一張單的 W：每一樣加起來（秒） */
export function orderWork(level: LevelDef, dishes: readonly string[]): number {
  return dishes.reduce((sum, r) => {
    const w = level.work[r];
    if (w === undefined) throw new Error(`關卡 ${level.id} 沒有 ${r} 的估計時間`);
    return sum + w;
  }, 0);
}

export function averageWork(level: LevelDef, half: 0 | 1, crew: number): number {
  const cycle = cycleOf(level, half, crew);
  return cycle.reduce((sum, o) => sum + orderWork(level, o), 0) / cycle.length;
}

/** 出單間隔秒數 = W平均 ÷ (人數效率 × 負載) */
export const orderInterval = (level: LevelDef, crew: number, half: 0 | 1 = 0): number =>
  averageWork(level, half, crew) /
  (RULES.power(crew) * RULES.stage(level.index).load * (level.loadAdjust?.[String(crew)] ?? 1));

/** 耐心秒數 = clamp(2.5 × W, 45, 150) × 這一關的耐心係數（趕時間的客人再乘一次；這關有寫 patienceAdjust 就再乘那個人數的倍數） */
export function patienceSeconds(work: number, level: LevelDef, hurry = false, crew = 0): number {
  const { timesWork, minSec, maxSec } = RULES.patience;
  const base = Math.min(Math.max(timesWork * work, minSec), maxSec);
  const adjust = level.patienceAdjust?.[String(crew)] ?? 1;
  return base * RULES.stage(level.index).patienceFactor * (hurry ? RULES.hurryFactor : 1) * adjust;
}

/** 每隔幾位輪到一次特別的客人：第 every、2×every… 位 */
export const isEvery = (order: number, every: number | undefined): boolean =>
  every !== undefined && order % every === every - 1;

export const priceOfOrder = (dishes: readonly string[]): number =>
  dishes.reduce((sum, r) => sum + priceOf(recipeOf(r)), 0);

export function tipFor(price: number, patienceLeft: number): { tip: number; mood: Mood } {
  const level = RULES.tips.find((t) => patienceLeft > t.patienceAbove) ?? RULES.tips[RULES.tips.length - 1]!;
  return { tip: round5(price * level.rate), mood: level.color };
}

/** 一開始就是 crew 個人的三條星線；max = 那個人數的 M */
export function marksFor(level: LevelDef, crew: number, max: number): [number, number, number] {
  // 人數超過設定表時用最後一格
  const own = level.stars?.[String(Math.min(crew, Object.keys(level.stars).length))];
  const lines = own ?? RULES.starRatio(crew).map((r) => r * max);
  return lines.map((x) => round5(x)) as [number, number, number];
}

export const starsFor = (score: number, marks: readonly number[]): number =>
  marks.filter((m) => score >= m).length;

/** 剩下不到這麼久（tick）就不收新單 */
export const lastCallTicks = (level: LevelDef, half: 0 | 1, crew: number): number =>
  Math.round(Math.max(RULES.lastOrderSec, averageWork(level, half, crew)) * TICK_HZ);

/** 整桌客人點的菜：從現在輪到的那張單往後找幾種不同的，大家輪流點 */
export function partyMenu(
  cycle: readonly (readonly string[])[],
  from: number,
): readonly (readonly string[])[] {
  const kinds: (readonly string[])[] = [];
  for (let i = 0; i < cycle.length && kinds.length < RULES.party.dishKinds; i++) {
    const order = cycle[(from + i) % cycle.length]!;
    if (!kinds.some((k) => k.join() === order.join())) kinds.push(order);
  }
  return kinds;
}

/** 名單用完後再準備這麼多張；做得再快也用不完 */
const SPARE_ORDERS = 120;

export function planLevel(level: LevelDef, crew: number): LevelPlan {
  const changeAt = level.change?.atSec ?? Number.POSITIVE_INFINITY;
  const halfAt = (t: number): 0 | 1 => (t >= changeAt ? 1 : 0);
  const gap = [orderInterval(level, crew, 0), orderInterval(level, crew, 1)] as const;
  const at: number[] = [];
  const taken: [number, number] = [0, 0];
  let max = 0;
  // 整桌客人用掉接下來的名額，總人數和時間表不變，只有點的菜不同
  const parties = level.party ?? [];
  let visit = 0;
  let group: (readonly string[])[] = [];
  const put = (t: number) => {
    const half = halfAt(t);
    const cycle = cycleOf(level, half, crew);
    const party = parties[visit];
    if (group.length === 0 && party && t >= party.atSec) {
      visit++;
      const kinds = partyMenu(cycle, taken[half]);
      const size = RULES.party.size(party.size, crew);
      group = Array.from({ length: size }, (_, k) => kinds[k % kinds.length]!);
      taken[half] += kinds.length;
    }
    const price = priceOfOrder(group.shift() ?? cycle[taken[half]++ % cycle.length]!);
    max += price + tipFor(price, 1).tip;
    at.push(t);
  };
  for (let i = 0; i < RULES.opening(crew); i++) put(0);
  let last = 0;
  for (let t = 0; ; ) {
    const rush = level.rush?.find((r) => t >= r.fromSec && t < r.toSec)?.gapFactor ?? 1;
    t += gap[halfAt(t)] * rush;
    if (t > level.seconds - Math.max(RULES.lastOrderSec, averageWork(level, halfAt(t), crew))) break;
    put(t);
    last = t;
  }
  const planned = at.length;
  for (let i = 1; i <= SPARE_ORDERS; i++) at.push(last + gap[halfAt(last)] * i);
  const seated = Math.max(RULES.limit(crew), ...parties.map((p) => RULES.party.size(p.size, crew)));
  return { at: at.map((t) => Math.round(t * TICK_HZ)), planned, max, plates: seated + 1 };
}
