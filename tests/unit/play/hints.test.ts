import { describe, expect, it } from 'vitest';
import { cover, hudBoxes } from '../../../src/client/play/model/bubbles.ts';
import { alertPlaces, clearOfHud } from '../../../src/client/play/model/hints.ts';
import { railHeight } from '../../../src/client/play/model/view.ts';

const safe = { top: 0, right: 0, bottom: 0, left: 0 };
const scene = { view: { width: 667, height: 375 }, u: 1, safe };
const hud = hudBoxes(667, 1, safe);

describe('另一區的邊緣提示', () => {
  it('左右兩邊不躲在「放下」「喊話」「暫停」底下，也不超出畫面', () => {
    for (const edge of ['left', 'right'] as const)
      for (const n of [1, 2, 3]) {
        const boxes = alertPlaces(Array(n).fill(130), edge, scene, null);
        expect(boxes).toHaveLength(n);
        for (const b of boxes) {
          for (const h of hud) expect(cover(b, h), `${edge} ${n}`).toBe(0);
          expect(b.x).toBeGreaterThanOrEqual(0);
          expect(b.x + b.w).toBeLessThanOrEqual(667);
        }
      }
  });

  it('上下兩邊讓開「客人叫你收錢」，也不蓋到食譜欄', () => {
    for (const edge of ['top', 'bottom'] as const) {
      const [free] = alertPlaces([130], edge, scene, null);
      const strip = { x: 266, y: free!.y, w: 134, h: 27 };
      const [moved] = alertPlaces([130], edge, scene, strip);
      expect(cover(moved!, strip)).toBe(0);
      expect(moved!.y).toBeGreaterThanOrEqual(0);
      expect(moved!.y + moved!.h).toBeLessThanOrEqual(375 - railHeight(1));
      // 沒碰到就不用讓
      expect(alertPlaces([130], edge, scene, { ...strip, x: 20 })).toEqual([free]);
    }
  });
});

describe('火候和進度', () => {
  it('左上、右上的爐子在分數和時間底下時，往最近的那一邊讓開', () => {
    const ring = (p: { x: number; y: number }) => ({ x: p.x - 17, y: p.y - 17, w: 34, h: 34 });
    for (const at of [
      { x: 88, y: 50 },
      { x: 60, y: 58 },
      { x: 600, y: 30 },
    ]) {
      const to = clearOfHud(at, scene);
      expect(Math.hypot(to.x - at.x, to.y - at.y)).toBeLessThan(45);
      for (const h of [hud[0]!, hud[2]!]) expect(cover(ring(to), h)).toBe(0);
    }
    const away = { x: 300, y: 120 };
    expect(clearOfHud(away, scene)).toBe(away);
  });
});
