import { describe, expect, it } from 'vitest';
import {
  type Sight,
  seatedBodies,
  type TableAsk,
  tableBubbles,
} from '../../../src/client/play/model/bubble-plan.ts';
import { BUBBLE, cover, framed } from '../../../src/client/play/model/bubbles.ts';
import { cameraSafe } from '../../../src/client/play/model/hold.ts';
import { standsIn, wholeMap } from '../../../src/client/play/model/seats.ts';
import { fitScreen, SHOP_LEVELS } from '../../../src/client/play/model/view.ts';
import { LEVELS } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';

/** 問題 91：整桌一起點菜的店，客人的點餐泡泡不能蓋住坐著的客人 */
const NONE = { top: 0, right: 0, bottom: 0, left: 0 };
const SIZES = [
  [667, 325],
  [844, 390],
] as const;

/** 一關每個畫面：畫面排法、那裡的桌子、每張桌子的椅子 */
function screens(level: (typeof LEVELS)[number], width: number, height: number) {
  const map = parseLevel(level);
  const u = Math.min(1.8, Math.max(0.9, Math.min(width / 667, height / 375)));
  return (level.screens ?? [wholeMap(map)]).map((rect) => {
    const { local } = fitScreen(
      width,
      height,
      u,
      cameraSafe(level, width, height, u, NONE),
      [map.grid.w, map.grid.h],
      rect,
      standsIn(level, rect),
      SHOP_LEVELS.has(level.id),
    );
    const sight: Sight = { level, map, view: local, u, safe: NONE, rect };
    const chairsAt = new Map<number, string[]>();
    for (const s of map.stations)
      if (
        s.table !== undefined &&
        s.x >= rect[0] &&
        s.x < rect[0] + rect[2] &&
        s.y >= rect[1] &&
        s.y < rect[1] + rect[3] &&
        s.id.startsWith('s')
      )
        chairsAt.set(s.table, [...(chairsAt.get(s.table) ?? []), s.id]);
    const ask = (table: number): TableAsk => ({ id: `o${table}`, table, w: BUBBLE.ask * u });
    return { sight, chairsAt, ask, u };
  });
}

const shops = LEVELS.filter((l) => l.seating?.ordersPerTable);

describe('客人的泡泡不蓋住客人（問題 91）', () => {
  it('整桌一起點菜的店都查得到', () => {
    expect(shops.map((l) => l.id)).toContain('1-4');
  });

  it.each(SIZES)('%i×%i：一次一桌，泡泡不蓋到任何坐著的客人', (width, height) => {
    const covered: string[] = [];
    let seen = 0;
    for (const level of shops)
      for (const { sight, chairsAt, ask } of screens(level, width, height))
        for (const [table, chairs] of chairsAt) {
          const at = tableBubbles(sight, [ask(table)], new Set(chairs)).get(`o${table}`);
          seen++;
          if (!at || at.faded) covered.push(`${level.id} 桌 ${table}`);
        }
    expect(seen).toBeGreaterThan(0);
    expect(covered).toEqual([]);
  });

  it.each(SIZES)('%i×%i：全部坐滿，每桌都有泡泡；蓋到客人的一定畫成半透明', (width, height) => {
    for (const level of shops)
      for (const { sight, chairsAt, ask, u } of screens(level, width, height)) {
        const chairs = new Set([...chairsAt.values()].flat());
        const placed = tableBubbles(sight, [...chairsAt.keys()].map(ask), chairs);
        expect(placed.size).toBe(chairsAt.size);
        for (const at of placed.values()) {
          const drawn = framed(at.box, BUBBLE.edge * u);
          const hides = seatedBodies(sight, chairs).some(
            (g) => cover(drawn, g.box) > 0.1 * g.box.w * g.box.h,
          );
          expect(at.faded).toBe(hides);
        }
      }
  });

  it('不知道客人坐哪裡的話真的會蓋到人（這個測試抓得到）', () => {
    const hit = SIZES.flatMap(([width, height]) =>
      shops.flatMap((level) =>
        screens(level, width, height).flatMap(({ sight, chairsAt, ask, u }) =>
          [...chairsAt].filter(([table, chairs]) => {
            const blind = tableBubbles(sight, [ask(table)], new Set()).get(`o${table}`);
            if (!blind) return false;
            const drawn = framed(blind.box, BUBBLE.edge * u);
            return seatedBodies(sight, new Set(chairs)).some(
              (g) => cover(drawn, g.box) > 0.1 * g.box.w * g.box.h,
            );
          }),
        ),
      ),
    );
    expect(hit.length).toBeGreaterThan(0);
  });
});
