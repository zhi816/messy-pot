import { TICK_HZ } from '../config.ts';
import type { LevelDef, PatienceVal, SeatingDef } from '../levels/types.ts';
import { priceOf, recipeOf } from '../recipes.ts';
import { type Mood, RULES } from './rules.ts';

/** 出單排程、耐心、菜價、星數門檻。公式見 docs/design/BENCHMARK.md §4–§6，和 levels.py 的 plan() 一致。 */

export interface LevelPlan {
  /** 每張單從開始計時起算的 tick。前 planned 張是預定名單，後面是做得比預定快時才用到的 */
  at: number[];
  /** 開店備料：這段時間不迎客（問題 13），場上太空也不能提早拉客人進來 */
  prepTicks: number;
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

/** 依人數查 map，超過設定鍵時夾到最大鍵 */
function byCrew<T>(map: Readonly<Record<string, T>>, crew: number): T | undefined {
  const keys = Object.keys(map).map(Number);
  if (keys.length === 0) return undefined;
  const maxKey = String(Math.max(...keys));
  const minKey = String(Math.min(...keys));
  return map[String(crew)] ?? (crew > Number(maxKey) ? map[maxKey] : map[minKey]);
}

/** 依人數取得客組大小權重（有 groupsByCrew 優先，否則退回 groups） */
export function groupsForCrew(
  seating: SeatingDef | undefined,
  crew: number,
): Readonly<Record<string, number>> | undefined {
  if (!seating) return undefined;
  if (seating.groupsByCrew) return byCrew(seating.groupsByCrew, crew) ?? seating.groups;
  return seating.groups;
}

/** 解析耐心秒數設定（支援單一數字或依人數 map） */
export function simPatience(val: PatienceVal | undefined, crew: number, fallback = 60): number {
  if (val === undefined) return fallback;
  if (typeof val === 'number') return val;
  return byCrew(val, crew) ?? fallback;
}

/** 訂單來源管道：內用桌／外帶窗口／路邊機車 */
export type OrderChannel = 'dine' | 'window' | 'curb';

/** 出單間隔秒數 = W平均 ÷ (人數效率 × 負載)；關卡有 sim.arrivalIntervalSec 時優先使用（單人減壓再 ×1.2） */
export const orderInterval = (level: LevelDef, crew: number, half: 0 | 1 = 0): number => {
  const simMap = level.sim?.arrivalIntervalSec;
  if (simMap) {
    const base = byCrew(simMap, crew) ?? simMap['2'] ?? 20;
    return base * (level.soloRelief && crew === 1 ? 1.2 : 1);
  }
  return (
    averageWork(level, half, crew) /
    (RULES.power(crew) * RULES.stage(level.index).load * (level.loadAdjust?.[String(crew)] ?? 1))
  );
};

/** 耐心秒數 = clamp(2.5 × W, 45, 150) × 這一關的耐心係數（關卡有 sim 時支援依人數與窗口／機車分開設定，單人減壓再 ×1.3） */
export function patienceSeconds(
  work: number,
  level: LevelDef,
  hurry = false,
  crew = 0,
  channel: OrderChannel = 'dine',
): number {
  if (level.sim) {
    const raw =
      channel === 'window'
        ? (level.sim.windowPatienceSec ?? level.sim.patienceSec)
        : channel === 'curb'
          ? (level.sim.curbPatienceSec ?? level.curb?.patienceSec ?? level.sim.patienceSec)
          : level.sim.patienceSec;
    const base = simPatience(raw, crew || 1, 60);
    const solo = level.soloRelief && crew === 1 ? 1.3 : 1;
    return base * solo * (hurry ? RULES.hurryFactor : 1);
  }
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

/** 披薩館、海灣自助餐、巷口小館（1-x）與早安早餐店（2-x）照 CREW_REPORT 批次時間表；阿嬤自助餐（3-x）先不動 */
export const crewTimetable = (level: LevelDef): boolean =>
  level.venue === 'corner-pizza' ||
  level.venue === 'bay-buffet' ||
  level.venue === 'alley-diner' ||
  level.venue === 'breakfast-shop';

/**
 * 開店備料秒數（問題 13，用戶 2026-12-26 確認照人數分開）：第一批客人在備料後才進門。
 * 關卡越難備料越久；人越少越需要自己先備好，所以秒數越長，人多可以分工就短一點。
 * 表（秒）：第 1–2 關 15/12/10/8、第 3–4 關 20/16/13/10、第 5–6 關與整桌關 25/20/16/12（1/2/3/4 人）。
 */
export function prepSeconds(level: LevelDef, crew = 1): number {
  if (!crewTimetable(level)) return 0;
  const tier = level.party?.length || level.index >= 5 ? 2 : level.index >= 3 ? 1 : 0;
  const table = [
    [15, 12, 10, 8],
    [20, 16, 13, 10],
    [25, 20, 16, 12],
  ] as const;
  return table[tier]![Math.min(Math.max(crew, 1), 4) - 1]!;
}

/** 一批來幾位，照順序輪（CREW_REPORT）：後面的關（第 3 關起）人多時一次多一位 */
export function batchSizes(level: LevelDef, crew: number): readonly number[] {
  const later = level.index >= 3;
  if (crew <= 1) return [1];
  if (crew === 2) return later ? [1, 2] : [1];
  if (crew === 3) return later ? [2] : [1, 2];
  return later ? [2, 3] : [2];
}

/** 同一批客人前後腳進門，隔 2 秒 */
export const DOOR_GAP_SEC = 2;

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
  const prep = level.bell ? 0 : prepSeconds(level, crew);
  const isGroupSim = Boolean(
    level.sim && level.seating && (level.seating.groups || level.seating.groupsByCrew),
  );
  const sizes = level.bell || isGroupSim ? [1] : crewTimetable(level) ? batchSizes(level, crew) : [1];
  for (let i = 0; i < (level.bell ? 1 : RULES.opening(crew)); i++)
    put(level.bell ? 2 : prep + i * (prep ? DOOR_GAP_SEC : 0));
  let last = level.bell ? 2 : prep;
  for (let t = last, batch = 0; ; batch++) {
    const n = sizes[batch % sizes.length]!;
    const rush = level.rush?.find((r) => t >= r.fromSec && r.toSec > t)?.gapFactor ?? 1;
    // 前慢後湧（問題 13）：批次間隔前半段乘 0.95（只比原間隔密 5%，相對慢慢來）、
    // 後半段乘 0.75（密 25%，一波波湧進）；備料吃掉開頭的時間，靠後半加密補回，
    // 總人數大致不變。沒有備料的關卡（台灣主題）與自訂 sim 節奏關乘 1，原樣不動。
    const pace = level.bell || level.sim ? 1 : prep && t < level.seconds / 2 ? 0.95 : prep ? 0.75 : 1;
    t += gap[halfAt(t)] * n * rush * pace;
    if (t > level.seconds - Math.max(RULES.lastOrderSec, averageWork(level, halfAt(t), crew))) break;
    for (let k = 0; k < n; k++) put(t + k * (prep ? DOOR_GAP_SEC : 0));
    last = t;
  }
  const planned = at.length;
  for (let i = 1; i <= SPARE_ORDERS; i++) at.push(last + gap[halfAt(last)] * i);
  const seated = Math.max(RULES.limit(crew), ...parties.map((p) => RULES.party.size(p.size, crew)));
  return {
    at: at.map((t) => Math.round(t * TICK_HZ)),
    planned,
    max,
    plates: level.seating?.mode === 'player' ? 10 : seated + 1,
    prepTicks: Math.round(prep * TICK_HZ),
  };
}
