import { TICK_HZ } from '../config.ts';

/**
 * 玩法數值，全部來自 docs/design/BENCHMARK.md §2–§6 的【自訂】起始值。
 * 調平衡只改這個檔案與 src/shared/levels/；改了計分就把 version 加一（紀錄不混著比）。
 */
const sec = (s: number) => Math.round(s * TICK_HZ);

export const RULES = {
  /** 計分規則版本，寫進紀錄 */
  version: 1,
  /** true：走到砧板、水槽、火源旁就自動開始做；false：要按住按鈕（BENCHMARK §8 第 1 項） */
  autoWork: true,

  cutTicks: sec(3),
  washTicks: sec(3),
  douseTicks: sec(3),
  cookTicks: sec(10),
  /** 以下從「煮好」起算 */
  warnTicks: sec(6),
  burnTicks: sec(14),
  /** 從「燒焦」起算 */
  fireTicks: sec(10),
  /** 輸送帶每格多久 */
  beltTicks: sec(1),
  /** 出餐後多久盤子回來 */
  plateReturnTicks: sec(5),

  pricePerIngredient: 10,
  pricePerStep: 5,
  /** 剩餘耐心比例大於 over 時的小費率，由高到低 */
  tips: [
    { over: 0.6, rate: 0.5, mood: 'green' },
    { over: 0.3, rate: 0.25, mood: 'yellow' },
    { over: 0, rate: 0, mood: 'red' },
  ],
  /** 邊界差這麼多以內，算較好的那一級（網路差的人不吃虧） */
  tipGraceTicks: sec(0.3),
  missPenalty: 10,
  starRatios: [0.3, 0.55, 0.8],

  /** 最後這段時間不再出新訂單 */
  rushTicks: sec(30),
  patience: { factor: 2.5, min: 45, max: 110 },
  /** 依人數（1–4）：效率、開場訂單、同時訂單上限 */
  crew: [
    { power: 1.0, opening: 1, limit: 2 },
    { power: 1.8, opening: 2, limit: 3 },
    { power: 2.4, opening: 2, limit: 4 },
    { power: 2.8, opening: 3, limit: 5 },
  ],
  tiers: {
    入門: { load: 0.6, patience: 1.2 },
    進階: { load: 0.75, patience: 1.0 },
    機關: { load: 0.85, patience: 0.9 },
    挑戰: { load: 0.95, patience: 0.8 },
  },
  /** 同一關連續失敗幾次也解鎖下一關 */
  failsToUnlock: 2,
} as const;

export type Tier = keyof typeof RULES.tiers;
export type Mood = (typeof RULES.tips)[number]['mood'];
