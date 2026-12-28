import { describe, expect, it } from 'vitest';
import { asksOf, planBubbles, type Sight } from '../../../src/client/play/model/bubble-plan.ts';
import {
  type Ask,
  type Box,
  BUBBLE,
  cover,
  faceOf,
  framed,
  hudBoxes,
} from '../../../src/client/play/model/bubbles.ts';
import { cameraSafe } from '../../../src/client/play/model/hold.ts';
import { createScreenLayout } from '../../../src/client/play/model/screens.ts';
import { standsIn, wholeMap } from '../../../src/client/play/model/seats.ts';
import { fitScreen, SHOP_LEVELS } from '../../../src/client/play/model/view.ts';
import { LEVELS } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';

/**
 * 問題 69（短尾巴規則）：所有關卡、所有客人位置，泡泡必須緊貼自己客人，
 * 泡泡邊緣到自己客人頭部／下巴框（x ± 12u, y..chin）的距離 <= 24px × 介面倍率 u；
 * 同時不可蓋住 HUD（分數、時間、暫停、喊話）與其他客人的臉。
 */
const SIZES = [
  { name: '667×325', width: 667, height: 325, notch: 0 },
  { name: '844×390', width: 844, height: 390, notch: 47 },
] as const;

const MAX_DIST_AT_1X = 24;

/** 泡泡邊緣到客人頭／下巴框的最短歐氏距離（px） */
function edgeToHeadDist(b: Box, a: Ask, u: number): number {
  const headLeft = a.x - 12 * u;
  const headRight = a.x + 12 * u;
  const dx = Math.max(b.x - headRight, headLeft - (b.x + b.w), 0);
  const dy = Math.max(b.y - a.chin, a.y - (b.y + b.h), 0);
  return Math.hypot(dx, dy);
}

describe.each(SIZES)('$name 客人泡泡短尾巴與歸屬（問題 69）', ({ width, height, notch }) => {
  const u = Math.min(1.8, Math.max(0.9, Math.min(width / 667, height / 375)));
  const safe = { top: 0, right: notch, bottom: notch ? 21 : 0, left: notch };
  const limit = MAX_DIST_AT_1X * u;

  it.each(LEVELS.map((l) => [l.id, l] as const))(
    '%s 全部客人泡泡邊緣到自己頭／下巴 <= 24×u，且不蓋 HUD 與別人臉',
    (_id, level) => {
      const map = parseLevel(level);
      const layout = createScreenLayout(level, map);
      const rects = layout.split ? layout.screens : [wholeMap(map)];
      const hud = hudBoxes(width, u, safe);
      let checked = 0;

      for (const rect of rects) {
        const { local: view } = fitScreen(
          width,
          height,
          u,
          cameraSafe(level, width, height, u, safe),
          [map.grid.w, map.grid.h],
          rect,
          standsIn(level, rect),
          SHOP_LEVELS.has(level.id),
        );
        const sight: Sight = { level, map, view, u, safe, rect };
        const asks = asksOf(sight);
        if (asks.length === 0) continue;
        const plan = planBubbles(sight);
        const bad: string[] = [];

        for (const a of asks) {
          for (const [kind, b] of [
            ['order', plan.orders.get(a.id)],
            ['pay', plan.pays.get(a.id)],
          ] as const) {
            if (!b) continue;
            checked++;
            const dist = edgeToHeadDist(b, a, u);
            if (dist > limit + 1e-6) {
              bad.push(`${a.id}(${kind}) dist=${dist.toFixed(1)} > ${limit.toFixed(1)} side=${b.side}`);
            }
            const box = framed(b, BUBBLE.edge * u);
            if (hud.some((h) => cover(box, h) > 0)) bad.push(`${a.id}(${kind}) 蓋到 HUD`);
            for (const o of asks) {
              if (o.id !== a.id && cover(box, faceOf(o, u)) > 0) {
                bad.push(`${a.id}(${kind}) 蓋到 ${o.id} 的臉`);
              }
            }
          }
        }
        expect(bad).toEqual([]);
      }
      expect(checked).toBeGreaterThan(0);
    },
  );
});
