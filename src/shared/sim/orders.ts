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
}

export interface LevelPlan {
  orders: PlannedOrder[];
  /** 全部以綠色送達的總分 */
  max: number;
  marks: [number, number, number];
  /** 同時訂單上限 */
  limit: number;
  /** 盤子總數 */
  plates: number;
}

export const round5 = (x: number): number => Math.round(x / 5) * 5;

export const crewRule = (crew: number) => RULES.crew[Math.min(Math.max(crew, 1), RULES.crew.length) - 1]!;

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
  averageWork(level) / (crewRule(crew).power * RULES.tiers[level.tier].load);

/** 耐心秒數 = clamp(2.5 × W, 45, 110) × 難度耐心係數 */
export function patienceSeconds(work: number, level: LevelDef): number {
  const { factor, min, max } = RULES.patience;
  return Math.min(Math.max(factor * work, min), max) * RULES.tiers[level.tier].patience;
}

export function priceOfId(recipe: string): number {
  const def = recipeById(recipe);
  if (!def) throw new Error(`沒有這道食譜：${recipe}`);
  return priceOf(def);
}

export function tipFor(price: number, ratio: number): { tip: number; mood: Mood } {
  const level = RULES.tips.find((t) => ratio > t.over) ?? RULES.tips[RULES.tips.length - 1]!;
  return { tip: round5(price * level.rate), mood: level.mood };
}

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

/** 依比重抽籤，但不讓同一道菜連續超過兩次，也不讓任何菜落後太多 */
function dishSequence(level: LevelDef, crew: number, count: number): string[] {
  const random = seeded(`${level.id}/${crew}`);
  const total = level.menu.reduce((sum, m) => sum + (m.share ?? 1), 0);
  const owed = level.menu.map(() => 0);
  const out: string[] = [];
  for (let i = 0; i < count; i++) {
    let best = 0;
    let bestScore = Number.NEGATIVE_INFINITY;
    level.menu.forEach((m, j) => {
      owed[j]! += (m.share ?? 1) / total;
      const repeat = out[i - 1] === m.r && out[i - 2] === m.r && level.menu.length > 1;
      const score = owed[j]! + random() * 0.9 - (repeat ? 10 : 0);
      // 第一張單固定是菜單第一道，讓新關卡的開場可以預期
      if (i === 0 ? j === 0 : score > bestScore) {
        best = j;
        bestScore = score;
      }
    });
    owed[best]! -= 1;
    out.push(level.menu[best]!.r);
  }
  return out;
}

export function planLevel(level: LevelDef, crew: number): LevelPlan {
  const rule = crewRule(crew);
  const interval = orderInterval(level, crew);
  const later = Math.floor((level.seconds - RULES.rushTicks / TICK_HZ) / interval);
  const dishes = dishSequence(level, crew, rule.opening + later);
  const work = new Map(level.menu.map((m) => [m.r, m.w]));

  const orders = dishes.map((r, i) => ({
    r,
    at: i < rule.opening ? 0 : Math.round((i - rule.opening + 1) * interval * TICK_HZ),
    n: Math.round(patienceSeconds(work.get(r)!, level) * TICK_HZ),
  }));
  const max = orders.reduce((sum, o) => {
    const price = priceOfId(o.r);
    return sum + price + tipFor(price, 1).tip;
  }, 0);
  const [a, b, c] = RULES.starRatios;
  return {
    orders,
    max,
    marks: [round5(a * max), round5(b * max), round5(c * max)],
    limit: rule.limit,
    plates: rule.limit + 1,
  };
}

export const starsFor = (score: number, marks: readonly number[]): number =>
  marks.filter((m) => score >= m).length;
