import { TICK_HZ } from '../config.ts';
import type { LevelDef } from '../levels/types.ts';
import { priceOf, recipeById } from '../recipes.ts';
import { type Mood, RULES } from './rules.ts';

/** 出單排程、耐心、菜價、星數門檻。公式見 docs/design/BENCHMARK.md §4–§6。 */

export interface PlannedOrder {
  /** 食譜 id */
  r: string;
  /** 從關卡開始計時起算的 tick */
  at: number;
  /** 耐心總長（tick） */
  n: number;
  /** 做這道菜要的時間 W（tick）；剩餘時間不夠就不出這張單 */
  w: number;
  /** 半場之後才出的話，改成這道 */
  late?: Pick<PlannedOrder, 'r' | 'n' | 'w'>;
}

export interface LevelPlan {
  /** 前 planned 張是預定名單，後面是做得比預定快時才用到的 */
  orders: PlannedOrder[];
  planned: number;
  /** M：預定名單全部以綠色送達的總分 */
  max: number;
  /** 盤子總數 */
  plates: number;
}

/** 四捨五入到最接近的 5 */
export const round5 = (x: number): number => Math.floor(x / RULES.roundTo + 0.5 + 1e-9) * RULES.roundTo;

export function averageWork(level: LevelDef): number {
  let sum = 0;
  let shares = 0;
  for (const m of level.menu) {
    sum += m.w * (m.share ?? 1);
    shares += m.share ?? 1;
  }
  return sum / shares;
}

/** 出單間隔秒數 = W平均 ÷ (人數效率 × 負載) */
export const orderInterval = (level: LevelDef, crew: number): number =>
  averageWork(level) / (RULES.power(crew) * RULES.tiers[level.tier].load);

/** 耐心秒數 = clamp(2.5 × W, 45, 110) × 難度耐心係數 */
export function patienceSeconds(work: number, level: LevelDef): number {
  const { timesWork, minSec, maxSec } = RULES.patience;
  return Math.min(Math.max(timesWork * work, minSec), maxSec) * RULES.tiers[level.tier].patienceFactor;
}

export function priceOfId(recipe: string): number {
  const def = recipeById(recipe);
  if (!def) throw new Error(`沒有這道食譜：${recipe}`);
  return priceOf(def);
}

export function tipFor(price: number, patienceLeft: number): { tip: number; mood: Mood } {
  const level = RULES.tips.find((t) => patienceLeft > t.patienceAbove) ?? RULES.tips[RULES.tips.length - 1]!;
  return { tip: round5(price * level.rate), mood: level.color };
}

export function marksFor(max: number, level: LevelDef, crew: number): [number, number, number] {
  const [a, b, c] = RULES.starRatio(level.tier, crew) as [number, number, number];
  return [round5(a * max), round5(b * max), round5(c * max)];
}

export const starsFor = (score: number, marks: readonly number[]): number =>
  marks.filter((m) => score >= m).length;

/** 字串 → 固定的亂數序列，讓同一關、同人數每次出單順序都一樣 */
function seeded(text: string): () => number {
  let h = 2166136261;
  for (let i = 0; i < text.length; i++) h = Math.imul(h ^ text.charCodeAt(i), 16777619);
  return () => {
    h = (h + 0x6d2b79f5) | 0;
    let t = Math.imul(h ^ (h >>> 15), 1 | h);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** 依比重出菜，但不讓同一道菜連續超過兩次，也不讓任何菜落後太多 */
function* dishSequence(level: LevelDef, crew: number): Generator<string> {
  const random = seeded(`${level.id}/${crew}`);
  const menu = level.menu.filter((m) => m.share !== 0);
  const total = menu.reduce((sum, m) => sum + (m.share ?? 1), 0);
  const owed = menu.map(() => 0);
  let last = '';
  let run = 0;
  for (let i = 0; ; i++) {
    let best = 0;
    let bestScore = Number.NEGATIVE_INFINITY;
    menu.forEach((m, j) => {
      owed[j]! += (m.share ?? 1) / total;
      const tired = run >= 2 && last === m.r && menu.length > 1;
      const score = owed[j]! + random() * 0.9 - (tired ? 10 : 0);
      // 第一張單固定是菜單第一道，讓新關卡的開場可以預期
      if (i === 0 ? j === 0 : score > bestScore) {
        best = j;
        bestScore = score;
      }
    });
    owed[best]! -= 1;
    const dish = menu[best]!.r;
    run = dish === last ? run + 1 : 1;
    last = dish;
    yield dish;
  }
}

/** 做得再快也用不完的備用單數量（每 1.5 秒就要一張才會用完） */
const SPARE_ORDERS = 160;

export function planLevel(level: LevelDef, crew: number): LevelPlan {
  const interval = orderInterval(level, crew);
  const opening = RULES.opening(crew);
  const burst = level.burst ?? 1;
  const work = new Map(level.menu.map((m) => [m.r, m.w]));
  const ticks = (r: string) => {
    const w = work.get(r)!;
    return { r, n: Math.round(patienceSeconds(w, level) * TICK_HZ), w: Math.round(w * TICK_HZ) };
  };
  const dishes = dishSequence(level, crew);
  const orders: PlannedOrder[] = [];
  let planned = 0;
  let max = 0;
  for (let i = 0; i < SPARE_ORDERS; i++) {
    const r = dishes.next().value as string;
    // 一批一批來：同一批都在這批第一位的時間到，平均間隔不變
    const slot = Math.floor(Math.max(0, i - opening) / burst) * burst + 1;
    const at = i < opening ? 0 : slot * interval;
    const order: PlannedOrder = { ...ticks(r), at: Math.round(at * TICK_HZ) };
    const swap = level.half?.swap?.[r];
    if (swap) order.late = ticks(swap);
    orders.push(order);
    const dish = swap && at >= level.seconds / 2 ? swap : r;
    if (at <= level.seconds - Math.max(RULES.lastOrderTicks / TICK_HZ, work.get(dish)!)) {
      planned++;
      const price = priceOfId(dish);
      max += price + tipFor(price, 1).tip;
    }
  }
  // 桌邊的盤子要等客人吃完、有人去收才回得來，多給兩個
  const tables = level.map.some((row) => [...row].some((ch) => level.legend[ch]?.kind === 'table'));
  return { orders, planned, max, plates: RULES.limit(crew) + (tables ? 3 : 1) };
}
