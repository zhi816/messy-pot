/**
 * 角色外觀：八個做好的角色選一個。編號 1–8 對應 src/client/play/model/looks.ts 的 CHARACTERS；
 * 要加角色就把 CAST_SIZE 加大並補上模型，協定與存檔不用動。
 */
export const CAST_SIZE = 8;

export interface Look {
  /** 哪一個角色，1 到 CAST_SIZE */
  who: number;
}

/**
 * 不信任外部輸入。0.1.3 以前有一個用零件拼的小廚師（who = 0，更早的存檔沒有 who），已經拿掉：
 * 讀到它、缺漏或亂填的都回傳 null，由知道玩家是誰的那一層用 lookFor 換成新角色。
 */
export function parseLook(input: unknown): Look | null {
  const who = typeof input === 'object' && input !== null ? (input as { who?: unknown }).who : undefined;
  return typeof who === 'number' && Number.isInteger(who) && who >= 1 && who <= CAST_SIZE ? { who } : null;
}

/** 沒選過新角色的人是哪一個。只看玩家 ID，所以手機、伺服器、朋友的畫面算出來都一樣，每次也都一樣 */
export function lookFor(playerId: string): Look {
  // FNV-1a
  let hash = 0x811c9dc5;
  for (let i = 0; i < playerId.length; i++) {
    hash = Math.imul(hash ^ playerId.charCodeAt(i), 0x01000193);
  }
  return { who: 1 + ((hash >>> 0) % CAST_SIZE) };
}

const roll = (random: () => number, n: number): number => Math.min(n - 1, Math.floor(random() * n));

/** 第一次來的人：隨機一個 */
export const randomLook = (random: () => number = Math.random): Look => ({
  who: 1 + roll(random, CAST_SIZE),
});

/** 按「隨機」：換成另一個，一定看得出有變 */
export const shuffleLook = (look: Look, random: () => number = Math.random): Look => ({
  who: 1 + ((look.who + roll(random, CAST_SIZE - 1)) % CAST_SIZE),
});
