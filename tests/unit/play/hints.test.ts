import { describe, expect, it } from 'vitest';
import { sceneryOf } from '../../../src/client/play/model/bubble-plan.ts';
import { cover, hudBoxes } from '../../../src/client/play/model/bubbles.ts';
import { alertPlaces, clearOfHud, payStripPlace } from '../../../src/client/play/model/hints.ts';
import { cameraSafe } from '../../../src/client/play/model/hold.ts';
import { createScreenLayout } from '../../../src/client/play/model/screens.ts';
import { standsIn, wholeMap } from '../../../src/client/play/model/seats.ts';
import { fitScreen, railHeight, SHOP_LEVELS } from '../../../src/client/play/model/view.ts';
import { LEVELS } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';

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

  it('問題 71：667×325 三枚跨區膠囊＋收錢提示同時出現，不貼右上計時卡', () => {
    const u = 0.9;
    const view = { width: 667, height: 325 };
    const hud667 = hudBoxes(667, u, safe);
    const clock = hud667[2]!;
    const score = hud667[0]!;
    // 5-6 實拍三枚膠囊的約略寬度（船艙客席 6 位 14／有客人／收盤子 ×2）
    const widths = [144, 115, 137];
    for (const strip of [null, { x: 266, y: 5 * u, w: 134 * u, h: 27 * u }]) {
      const boxes = alertPlaces(widths, 'top', { view, u, safe }, strip);
      expect(boxes).toHaveLength(3);
      for (const b of boxes) {
        expect(cover(b, clock), '不蓋計時卡').toBe(0);
        expect(cover(b, score), '不蓋分數卡').toBe(0);
        if (strip) expect(cover(b, strip), '不蓋收錢提示').toBe(0);
        expect(b.x).toBeGreaterThanOrEqual(0);
        expect(b.x + b.w).toBeLessThanOrEqual(667);
      }
      // 最右一枚離計時卡至少留一小段間距，不是貼著
      const right = Math.max(...boxes.map((b) => b.x + b.w));
      if (boxes[0]!.y < clock.y + clock.h) expect(clock.x - right).toBeGreaterThanOrEqual(4);
    }
    // 844×390 本來就正常，修完也不能貼
    const u2 = Math.min(844 / 667, 390 / 375);
    const clock2 = hudBoxes(844, u2, safe)[2]!;
    const boxes2 = alertPlaces(
      widths.map((w) => (w * u2) / u),
      'top',
      { view: { width: 844, height: 390 }, u: u2, safe },
      null,
    );
    for (const b of boxes2) expect(cover(b, clock2)).toBe(0);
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

describe('「客人叫你收錢」那一條（問題 49）', () => {
  it('上排都是工作檯時，提示條不蓋工作檯和食材箱', () => {
    const tops = Array.from({ length: 8 }, (_, i) => ({
      box: { x: 90 + i * 62, y: 0, w: 56, h: 64 },
      weight: 10,
    }));
    const strip = payStripPlace(scene, tops);
    for (const t of tops) expect(cover(strip, t.box)).toBe(0);
  });

  it.each(LEVELS.map((l) => [l.id, l] as const))(
    '%s：每一區、每種尺寸，提示條蓋到工作檯和食材箱的面積在上限以內',
    (_, level) => {
      const map = parseLevel(level);
      const layout = createScreenLayout(level, map);
      const rects = layout.split ? layout.screens : [wholeMap(map)];
      for (const [w, h] of [
        [667, 325],
        [667, 375],
        [852, 393],
      ] as const) {
        const u = Math.min(1.8, Math.max(0.9, Math.min(w / 667, h / 375)));
        for (const rect of rects) {
          const { world: view } = fitScreen(
            w,
            h,
            u,
            cameraSafe(level, w, h, u, safe),
            [map.grid.w, map.grid.h],
            rect,
            standsIn(level, rect),
            SHOP_LEVELS.has(level.id),
          );
          const scenery = sceneryOf({ level, map, view, u, safe, rect });
          const hard = [...scenery.tops, ...scenery.plates.map(({ box }) => box)];
          const strip = payStripPlace(
            { view: { width: w, height: h }, u, safe },
            hard.map((box) => ({ box, weight: 10 })),
          );
          const covered = hard.reduce((sum, box) => sum + cover(strip, box), 0);
          expect(covered, `${level.id} ${w}×${h}`).toBeLessThanOrEqual(strip.w * strip.h * 0.05);
        }
      }
    },
    60_000,
  );
});
