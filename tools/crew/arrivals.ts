/** 客人時間表的草案：一批一批來。只在模擬裡用，沒有改遊戲本身。 */
import { TICK_HZ } from '../../src/shared/config.ts';
import type { LevelDef } from '../../src/shared/levels/types.ts';
import { Game } from '../../src/shared/sim/game.ts';
import { averageWork, orderInterval, planLevel } from '../../src/shared/sim/orders.ts';
import { RULES } from '../../src/shared/sim/rules.ts';

/** 一批和一批之間，同一批的客人前後腳進門隔幾秒 */
const DOOR_GAP_SEC = 2;
/** 預定名單用完後再準備這麼多批（做得很快才用得到） */
const SPARE = 120;

/** 一次來幾位，照順序輪。後面的關（每家店第 3 關起）4 人時到 3 位 */
export function batches(level: LevelDef, crew: number): readonly number[] {
  const later = level.index >= 3;
  if (crew <= 1) return [1];
  if (crew === 2) return later ? [1, 2] : [1];
  if (crew === 3) return later ? [2] : [1, 2];
  return later ? [2, 3] : [2];
}

export interface Timetable {
  /** 預定名單裡每位客人的秒數（開店後起算） */
  at: number[];
  /** 開場之後，一批和下一批平均隔幾秒 */
  every: number;
  sizes: readonly number[];
  opening: number;
}

/** load = 現在的忙碌程度乘幾倍（1 = 客人總數大致不變，只改成一批一批來） */
export function timetable(level: LevelDef, crew: number, load: number): Timetable {
  const changeAt = level.change?.atSec ?? Number.POSITIVE_INFINITY;
  const sizes = batches(level, crew);
  const opening = RULES.opening(crew);
  const at = Array<number>(opening).fill(0);
  const gaps: number[] = [];
  let t = 0;
  for (let i = 0; ; i++) {
    const n = sizes[i % sizes.length]!;
    const half = t >= changeAt ? 1 : 0;
    const rush = level.rush?.find((r) => t >= r.fromSec && t < r.toSec)?.gapFactor ?? 1;
    const gap = (orderInterval(level, crew, half) / load) * n * rush;
    if (t + gap > level.seconds - Math.max(RULES.lastOrderSec, averageWork(level, half, crew))) break;
    t += gap;
    gaps.push(gap);
    for (let k = 0; k < n; k++) at.push(Math.round(t) + k * DOOR_GAP_SEC);
  }
  return { at, every: gaps.reduce((a, b) => a + b, 0) / Math.max(1, gaps.length), sizes, opening };
}

/** 開一局照這個時間表來客的遊戲 */
export function createWith(load: number) {
  return (level: LevelDef, crew: number): Game => {
    const table = timetable(level, crew, load);
    const game = new Game(level, crew);
    const inner = game as unknown as {
      plan: { at: number[]; planned: number };
      orders: unknown[];
      arrivals: unknown[];
      events: unknown[];
      queue: { next: number; shift: number; lowSince: number | null; taken: [number, number] };
      releaseOrders: () => void;
    };
    const last = table.at.at(-1)!;
    const spare = orderInterval(level, crew, level.change ? 1 : 0) / load;
    const at = [...table.at, ...Array.from({ length: SPARE }, (_, i) => last + spare * (i + 1))];
    inner.plan = { ...planLevel(level, crew), at: at.map((s) => Math.round(s * TICK_HZ)), planned: table.at.length };
    // 建構時已經放了開場的客人：清掉，照新名單重新開始
    inner.orders.length = 0;
    inner.arrivals.length = 0;
    Object.assign(inner.queue, { next: 0, shift: 0, lowSince: null, taken: [0, 0] });
    inner.releaseOrders();
    inner.events.length = 0;
    return game;
  };
}
