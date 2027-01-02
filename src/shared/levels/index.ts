import { RULES } from '../sim/rules.ts';
import { RAW_LEVELS, toLevel, VENUES } from './data.ts';
import { isSoon, RELEASE } from './release.ts';
import { SANDBOX } from './sandbox.ts';
import type { LevelDef, VenueId } from './types.ts';

export { VENUES };

/** 所有關卡，依場地與關卡順序排列。加關卡：新增 docs/levels/data/ 的檔案，再到 data.ts 引入 */
export const LEVELS: readonly LevelDef[] = RAW_LEVELS.map(toLevel);

export const levelById = (id: string): LevelDef | undefined =>
  LEVELS.find((l) => l.id === id) ?? (id === SANDBOX.id ? SANDBOX : undefined);

export const levelsOf = (venue: VenueId): readonly LevelDef[] => LEVELS.filter((l) => l.venue === venue);

/** 同場地的下一關，跳過還沒開放的；沒有了就回傳 null */
export function nextLevel(id: string): string | null {
  const level = LEVELS.find((l) => l.id === id);
  return level
    ? (levelsOf(level.venue).find((l) => l.index > level.index && !isSoon(l.id))?.id ?? null)
    : null;
}

/** 結算「下一關」用的緊接下一關：同場地下一號。最後一關、或下一關還鎖著（即將開放）就沒有，不跳關 */
export function nextAfter(id: string): string | null {
  const level = LEVELS.find((l) => l.id === id);
  const next = level ? levelsOf(level.venue)[level.index] : undefined;
  return next && !isSoon(next.id) ? next.id : null;
}

/** 要先過哪一關：同場地的前一關；下一個場地的第 1 關要先過前一個場地的第 2 關（BENCHMARK §7.2） */
export function gateOf(level: LevelDef): LevelDef | undefined {
  if (level.index > 1) return levelsOf(level.venue)[level.index - 2];
  const venue = VENUES[VENUES.findIndex((v) => v.id === level.venue) - 1];
  return venue && levelsOf(venue.id)[1];
}

/** 正式版的解鎖規則。一位玩家解鎖了沒：前面那關拿到 1★，或失敗滿次數 */
export function isUnlocked(
  level: LevelDef,
  stars: Readonly<Record<string, number>>,
  fails: Readonly<Record<string, number>>,
): boolean {
  // 已經過關（已有星數紀錄）的關卡一律保持開著，避免調順序後鎖住老玩家（classic.md §1）
  if ((stars[level.id] ?? 0) >= 1) return true;
  const before = gateOf(level);
  return !before || (stars[before.id] ?? 0) >= 1 || (fails[before.id] ?? 0) >= RULES.failsToUnlock;
}

/** 現在能不能選這一關：還沒做完的一律不行；測試版其餘全開，正式版照 isUnlocked（release.ts） */
export const isOpen = (...[level, stars, fails]: Parameters<typeof isUnlocked>): boolean =>
  !isSoon(level.id) && (RELEASE.openAll || isUnlocked(level, stars, fails));
