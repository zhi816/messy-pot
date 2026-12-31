/** 問題 76：泡泡避讓每一格畫面都問每張椅子的盤子範圍，求解器不可以跟著每格重跑 */
import { describe, expect, it } from 'vitest';
import { sceneryOf } from '../../../src/client/play/model/bubble-plan.ts';
import { maxPlateCount, plateSolves, seatPlateBounds } from '../../../src/client/play/model/plates.ts';
import { wholeMap } from '../../../src/client/play/model/seats.ts';
import { fitScreen, SHOP_LEVELS } from '../../../src/client/play/model/view.ts';
import { levelById } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';

/** 整桌一起點菜的關卡：畫面每一格都會走到盤子避讓 */
const LEVELS = ['1-4', '1-5', '1-6'] as const;

describe('盤子擺放算過就記住（問題 76）', () => {
  for (const id of LEVELS) {
    it(`${id}：同一批椅子再畫一次，求解器一次都不重跑`, () => {
      const level = levelById(id)!;
      expect(level.seating?.ordersPerTable).toBeDefined();
      const map = parseLevel(level);
      const safe = { top: 0, right: 0, bottom: 0, left: 0 };
      const size = [map.grid.w, map.grid.h] as const;
      const view = fitScreen(667, 325, 1, safe, size, wholeMap(map), [], SHOP_LEVELS.has(level.id)).local;
      const sight = { level, map, view, u: 1, safe };
      const first = sceneryOf(sight);
      const solved = plateSolves();
      for (let frame = 0; frame < 120; frame++) expect(sceneryOf(sight).plates).toEqual(first.plates);
      expect(plateSolves()).toBe(solved);
    }, 60_000);
  }

  it('一樣的桌位只算一次：整關的求解次數遠少於椅子數', () => {
    const level = levelById('1-5')!;
    const map = parseLevel(level);
    const chairs = map.stations.filter((s) => s.kind === 'chair');
    const before = plateSolves();
    for (const s of chairs) seatPlateBounds(level, map, s, maxPlateCount(level));
    expect(plateSolves() - before).toBeLessThan(chairs.length);
  }, 60_000);
});
