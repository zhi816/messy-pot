import type { Box } from './bubbles.ts';
import type { Insets } from './view.ts';

/** 鍵盤至少要蓋掉這麼多，才算真的有打開（網址列收放只差一點點） */
const OPEN = 0.8;

/** 鍵盤是不是打開了：seen 是看得到的高度，full 是沒有鍵盤時的高度 */
export const keyboardOpen = (seen: number, full: number): boolean => seen < full * OPEN;

/**
 * 鍵盤打開時還看得到的那一塊，換成遊戲畫面裡的位置。
 * seen 是瀏覽器說的可視區（螢幕的方向）；轉 90° 玩的時候鍵盤蓋住的是遊戲的右半邊。
 */
export function clearArea(
  seen: Box,
  { w, h, safe, turned }: { w: number; h: number; safe: Insets; turned: boolean },
): Box {
  const box = turned ? { x: seen.y, y: h - seen.x - seen.w, w: seen.h, h: seen.w } : seen;
  const left = Math.max(box.x, safe.left);
  const top = Math.max(box.y, safe.top);
  return {
    x: left,
    y: top,
    w: Math.max(0, Math.min(box.x + box.w, w - safe.right) - left),
    h: Math.max(0, Math.min(box.y + box.h, h - safe.bottom) - top),
  };
}

/** 搬過去的位置。Preact 11 不會幫數字補 px，少寫的那幾項瀏覽器會直接不理 */
export const pinned = (b: Box) => ({
  left: `${b.x}px`,
  top: `${b.y}px`,
  width: `${b.w}px`,
  height: `${b.h}px`,
});
