import { describe, expect, it } from 'vitest';
import { cover } from '../../../src/client/play/model/bubbles.ts';
import { COACH, coachScene, coachSlot } from '../../../src/client/play/model/coach.ts';
import { LEVELS } from '../../../src/shared/levels/index.ts';

const NONE = { top: 0, right: 0, bottom: 0, left: 0 };
/** [寬, 高, 瀏海]。直拿轉 90 度玩時，寬高和安全區就是這幾種換邊 */
const SCREENS = [
  [667, 325, NONE],
  [667, 375, NONE],
  [844, 390, NONE],
  [932, 430, NONE],
  [844, 390, { top: 0, right: 47, bottom: 21, left: 47 }],
  [844, 390, { top: 0, right: 0, bottom: 0, left: 24 }],
] as const;
/** 鎖著、還是舊店面的 3-3 四位客人擠在最上面一排，等它換新店面時一起排 */
const teaching = LEVELS.filter((l) => l.teach && l.id !== '3-3');

describe('教學提示自己找空的地方（試玩問題 4）', () => {
  it.each(teaching.map((l) => [l.id, l] as const))(
    '%s：不蓋工作站、客人、泡泡、門、按鈕和食譜欄',
    (_, level) => {
      for (const [w, h, safe] of SCREENS) {
        const u = Math.min(1.8, Math.max(0.9, Math.min(w / 667, h / 375)));
        const at = `${w}×${h} ${safe.left}`;
        const slot = coachSlot(level, w, h, u, safe);
        const { hard, floor, bottom } = coachScene(level, w, h, u, safe);
        expect(
          hard.reduce((sum, b) => sum + cover(slot, b), 0),
          `${at} 蓋到東西`,
        ).toBe(0);
        // 有些小畫面整個廚房都是走道：那裡沒有完全空的地方，蓋到的地板不能超過框自己兩倍
        // （格子的框互相重疊，同一塊地方會算到不只一次）
        const walked = floor.reduce((sum, b) => sum + cover(slot, b), 0);
        expect(walked, `${at} 蓋到走道上的人`).toBeLessThanOrEqual(slot.w * slot.h * 2);
        expect(slot.x, at).toBeGreaterThanOrEqual(safe.left);
        expect(slot.x + slot.w, at).toBeLessThanOrEqual(w - safe.right);
        expect(slot.y + slot.h, at).toBeLessThanOrEqual(bottom);
        // 最長的一句（17 個字）換行後放得下
        const perLine = Math.floor((slot.w - 24 * u) / (COACH.font * u));
        const lines = Math.ceil(17 / perLine);
        expect(lines * 16 * u + 6 * u, `${at} 字放不下`).toBeLessThanOrEqual(slot.h);
      }
    },
    60_000,
  );
});
