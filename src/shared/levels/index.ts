import { RULES } from '../sim/rules.ts';
import { CAMPAIGN } from './campaign.ts';
import { SANDBOX } from './sandbox.ts';
import type { LevelDef, VenueDef, VenueId } from './types.ts';

/** 場地，順序就是選關畫面的順序。加場地：在這裡加一列，關卡的 venue 寫同一個 id */
export const VENUES: readonly VenueDef[] = [
  { id: 'bistro', name: '番茄小館', blurb: '客人坐下來吃：點餐、上菜、收盤子', slots: 6 },
  { id: 'buffet', name: '吃到飽大廳', blurb: '餐檯不能空，整鍋端過去補', slots: 6 },
  { id: 'diner', name: '趕時間快餐', blurb: '主餐、薯條、飲料，湊齊才能出', slots: 6 },
  { id: 'home', name: '家常廚房', blurb: '什麼機關都有的老廚房', slots: 10 },
];

/** 所有做好的關卡，依場地排列 */
export const LEVELS: readonly LevelDef[] = VENUES.flatMap((v) => CAMPAIGN.filter((l) => l.venue === v.id));

export const levelById = (id: string): LevelDef | undefined =>
  LEVELS.find((l) => l.id === id) ?? (id === SANDBOX.id ? SANDBOX : undefined);

export const levelsOf = (venue: VenueId): readonly LevelDef[] => LEVELS.filter((l) => l.venue === venue);

/** 在自己場地裡是第幾關（1 起算） */
export const levelNumber = (level: LevelDef): number =>
  levelsOf(level.venue).findIndex((l) => l.id === level.id) + 1;

/** 同場地的下一關；最後一關回傳 null */
export function nextLevel(id: string): string | null {
  const level = LEVELS.find((l) => l.id === id);
  return level ? (levelsOf(level.venue)[levelNumber(level)]?.id ?? null) : null;
}

/** 一位玩家解鎖了沒：每個場地的第 1 關都開著；之後要前一關拿到 1★，或失敗滿次數 */
export function isUnlocked(
  level: LevelDef,
  stars: Readonly<Record<string, number>>,
  fails: Readonly<Record<string, number>>,
): boolean {
  const before = levelsOf(level.venue)[levelNumber(level) - 2];
  return !before || (stars[before.id] ?? 0) >= 1 || (fails[before.id] ?? 0) >= RULES.failsToUnlock;
}
