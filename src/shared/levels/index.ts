import { SANDBOX } from './sandbox.ts';
import type { LevelDef } from './types.ts';

/** 所有關卡，順序就是選關畫面的順序 */
export const LEVELS: readonly LevelDef[] = [SANDBOX];

export const levelById = (id: string): LevelDef | undefined => LEVELS.find((l) => l.id === id);
