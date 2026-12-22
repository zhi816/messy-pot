import { BISTRO } from './bistro.ts';
import { BUFFET } from './buffet.ts';
import { DINER } from './diner.ts';
import { HOME } from './home.ts';
import type { LevelDef } from './types.ts';

/**
 * 所有做好的關卡。同一個場地裡的順序就是解鎖順序，每關只新增一個主要機制
 * （docs/design/COMPARISON.md §2、docs/levels/README.md）。
 * 菜單的 w 是單人從頭做到出餐的估計秒數，用測試機器人量過後取整。
 */
export const CAMPAIGN: readonly LevelDef[] = [...BISTRO, ...BUFFET, ...DINER, ...HOME];
