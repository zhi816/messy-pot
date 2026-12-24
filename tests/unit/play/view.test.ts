import { describe, expect, it } from 'vitest';
import { standsIn, wholeMap } from '../../../src/client/play/model/seats.ts';
import {
  billSpots,
  cellPixels,
  fitChefs,
  fitKitchen,
  fitView,
  ledgePad,
  lineOrder,
  pick,
  project,
  railHeight,
  TOP,
  unproject,
  worldX,
  worldZ,
} from '../../../src/client/play/model/view.ts';
import { LEVELS } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';

const pad = { top: 44, right: 6, bottom: 6, left: 6 };
const none = { top: 0, right: 0, bottom: 0, left: 0 };
const SCREENS = [
  { name: '小手機 667×375', w: 667, h: 375, u: 1, cell: 40 },
  { name: '工具列還在 667×325', w: 667, h: 325, u: 0.9, cell: 36 },
  { name: '大手機 932×430', w: 932, h: 430, u: 1.147, cell: 46 },
] as const;

describe.each(SCREENS)('鏡頭：$name', ({ w, h, u, cell }) => {
  it.each(LEVELS.map((l) => [l.id, l] as const))('%s 整間看得到、每格夠大、點得準', (_, level) => {
    const map = parseLevel(level);
    const { grid } = map;
    const inside = (at: { x: number; y: number }) => {
      expect(at.x).toBeGreaterThan(0);
      expect(at.x).toBeLessThan(w);
      expect(at.y).toBeGreaterThan(0);
      expect(at.y).toBeLessThan(h - railHeight(u));
    };
    for (const rect of level.screens ?? [wholeMap(map)]) {
      const [ox, oy, sw, sh] = rect;
      const view = fitKitchen(w, h, u, none, [sw, sh], standsIn(level, rect));
      expect(cellPixels(view)).toBeGreaterThanOrEqual(cell);
      for (const s of map.stations) {
        if (s.x < ox || s.x >= ox + sw || s.y < oy || s.y >= oy + sh) continue;
        inside(project(view, worldX(sw, s.x - ox), TOP, worldZ(sh, s.y - oy)));
      }
    }

    // 點擊照現在的鏡頭（整張地圖一個畫面）算；分畫面做好後（W5 3b）要跟著換
    const whole = wholeMap(map);
    const view = fitKitchen(w, h, u, none, [grid.w, grid.h], standsIn(level, whole));
    for (const s of map.stations) {
      const at = project(view, worldX(grid.w, s.x), TOP, worldZ(grid.h, s.y));
      inside(at);
      if (s.kind !== 'door') expect(pick(view, map, at)).toEqual({ do: 'use', station: s });
    }
    for (let c = 0; c < grid.walk.length; c++) {
      if (!grid.walk[c]) continue;
      const [x, y] = [c % grid.w, Math.floor(c / grid.w)];
      // 前面有檯面時，後半格會被檯面擋住；點在格子靠後（看得到）的地方
      const at = project(view, worldX(grid.w, x), 0, worldZ(grid.h, y) - 0.1);
      const hit = pick(view, map, at);
      const front = map.byCell.get(c + grid.w);
      if (hit?.do === 'use') expect(hit.station).toBe(front);
      else expect(hit).toEqual({ do: 'move', cell: c });
    }
  });
});

describe('鏡頭的數學', () => {
  it('畫面 → 地面 → 畫面 會回到原點', () => {
    const view = fitView(667, 375, pad, 12, 8);
    for (const at of [
      { x: 120, y: 90 },
      { x: 333, y: 200 },
      { x: 600, y: 350 },
    ]) {
      const p = unproject(view, at, TOP);
      const back = project(view, p.x, TOP, p.z);
      expect(back.x).toBeCloseTo(at.x, 6);
      expect(back.y).toBeCloseTo(at.y, 6);
    }
  });
  it('一到四個角色都站得進左半邊', () => {
    for (const n of [1, 2, 3, 4]) {
      const view = fitChefs(667, 375, { top: 60, right: 380, bottom: 50, left: 12 }, n);
      const edge = ((n - 1) / 2) * 0.82 + 0.4;
      expect(project(view, edge, 0, 0).x).toBeLessThan(667 - 378);
      expect(project(view, -edge, 0, 0).x).toBeGreaterThan(10);
      expect(project(view, 0, 1.1, 0).y).toBeGreaterThan(56);
    }
  });
});

describe('結算：大家分站結帳單兩邊', () => {
  const notch = { top: 0, right: 59, bottom: 21, left: 59 };
  const none = { top: 0, right: 0, bottom: 0, left: 0 };
  it.each([
    [667, 375, 1, none],
    [667, 325, 0.9, none],
    [852, 393, 1.048, notch],
  ])('%i×%i：一到六個人都不會站到單子後面或瀏海裡，腳踩在檯面上', (w, h, u, safe) => {
    const [from, to] = [(w - 304 * u) / 2, (w + 304 * u) / 2];
    for (const n of [1, 2, 3, 4, 5, 6]) {
      const { at, wide, mirror } = billSpots(w, u, safe, n);
      expect(at).toHaveLength(n);
      for (const x of at) {
        expect(x < from || x > to).toBe(true);
        expect(x).toBeGreaterThan(safe.left);
        expect(x).toBeLessThan(w - safe.right);
      }
      // 左邊的人數和右邊一樣，單數時多一位
      expect(at.filter((x) => x < from)).toHaveLength(Math.ceil(n / 2));
      expect(mirror).toBeGreaterThan(to);
      const view = fitChefs(w, h, ledgePad(h, u, wide), 1);
      const feet = project(view, 0, 0, 0).y;
      expect(feet).toBeGreaterThan(h - 60 * u);
      expect(feet).toBeLessThan(h - 46 * u);
    }
  });
  it('自己站第一個，其他人照座位', () => {
    expect(lineOrder([{ i: 0 }, { i: 1 }, { i: 3 }], 1).map((s) => s.i)).toEqual([1, 0, 3]);
  });
});
