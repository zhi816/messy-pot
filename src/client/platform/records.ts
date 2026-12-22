import type { LevelRecord } from '../contract.ts';

const isCount = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v) && v >= 0;

/** 伺服器回應或本機快取都可能是舊格式，逐筆檢查，看不懂的略過 */
export function parseRecords(input: unknown): LevelRecord[] {
  if (!Array.isArray(input)) return [];
  const out: LevelRecord[] = [];
  for (const row of input as Record<string, unknown>[]) {
    if (typeof row !== 'object' || row === null) continue;
    const { level, stars, score, crew, mates } = row;
    if (typeof level !== 'string' || !isCount(stars) || !isCount(score)) continue;
    out.push({
      level,
      stars,
      score,
      crew: isCount(crew) ? crew : 1,
      mates: Array.isArray(mates) ? mates.filter((m): m is string => typeof m === 'string') : [],
    });
  }
  return out;
}

/** 先比星數，再比分數；一樣好就保留舊的（ADR-0009） */
const isBetter = (a: LevelRecord, b: LevelRecord): boolean =>
  a.stars > b.stars || (a.stars === b.stars && a.score > b.score);

/** 併入新的紀錄，只會變好不會變差。沒有變化時回傳原本的 Map，畫面不用重畫 */
export function mergeRecords(
  old: ReadonlyMap<string, LevelRecord>,
  more: readonly LevelRecord[],
): ReadonlyMap<string, LevelRecord> {
  const next = new Map(old);
  let changed = false;
  for (const r of more) {
    const mine = next.get(r.level);
    if (mine && !isBetter(r, mine)) continue;
    next.set(r.level, r);
    changed = true;
  }
  return changed ? next : old;
}
