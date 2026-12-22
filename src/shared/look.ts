/**
 * 角色外觀。每一項是小整數，對應 src/client/render 裡的零件與色票；
 * 增加選項只要改 LOOK_OPTIONS 的數量並補上零件，協定與存檔不用動。
 */
export const LOOK_OPTIONS = {
  /** 膚色（BENCHMARK §3.10：≥ 8） */
  skin: 8,
  /** 臉 */
  face: 6,
  /** 髮型（0 = 沒有） */
  hair: 6,
  /** 髮色 */
  hairColor: 6,
  /** 帽子造型（≥ 8，0 = 招牌大廚師帽） */
  hat: 8,
  /** 帽子顏色 */
  hatColor: 8,
  /** 圍裙顏色 */
  apron: 8,
  /** 配件（0 = 沒有） */
  extra: 5,
} as const;

export type LookKey = keyof typeof LOOK_OPTIONS;
export type Look = Record<LookKey, number>;
export const LOOK_KEYS = Object.keys(LOOK_OPTIONS) as LookKey[];

export const DEFAULT_LOOK: Look = {
  skin: 1,
  face: 0,
  hair: 1,
  hairColor: 0,
  hat: 0,
  hatColor: 0,
  apron: 0,
  extra: 0,
};

/** 不信任外部輸入：超出範圍或缺漏的欄位改回預設 */
export function parseLook(input: unknown): Look {
  const src = (typeof input === 'object' && input !== null ? input : {}) as Record<string, unknown>;
  const out = { ...DEFAULT_LOOK };
  for (const key of LOOK_KEYS) {
    const v = src[key];
    if (typeof v === 'number' && Number.isInteger(v) && v >= 0 && v < LOOK_OPTIONS[key]) out[key] = v;
  }
  return out;
}

export function randomLook(random: () => number = Math.random): Look {
  const out = { ...DEFAULT_LOOK };
  for (const key of LOOK_KEYS) out[key] = Math.floor(random() * LOOK_OPTIONS[key]);
  out.hat = 0; // 廚師帽是招牌，隨機時一律保留
  return out;
}
