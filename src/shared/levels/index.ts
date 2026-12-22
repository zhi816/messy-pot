import { CAMPAIGN } from './campaign.ts';
import { SANDBOX } from './sandbox.ts';
import type { LevelDef } from './types.ts';

/** 所有正式關卡，順序就是選關畫面與解鎖的順序 */
export const LEVELS: readonly LevelDef[] = CAMPAIGN;

export const levelById = (id: string): LevelDef | undefined =>
  LEVELS.find((l) => l.id === id) ?? (id === SANDBOX.id ? SANDBOX : undefined);

/** 下一關的 id；最後一關回傳 null */
export function nextLevel(id: string): string | null {
  const i = LEVELS.findIndex((l) => l.id === id);
  return i >= 0 ? (LEVELS[i + 1]?.id ?? null) : null;
}
