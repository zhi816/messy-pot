import { describe, expect, it } from 'vitest';
import { planBubbles } from '../../../src/client/play/model/bubble-plan.ts';
import { BUBBLE, framed } from '../../../src/client/play/model/bubbles.ts';
import { cameraSafe } from '../../../src/client/play/model/hold.ts';
import { standsIn, wholeMap } from '../../../src/client/play/model/seats.ts';
import {
  billSpots,
  cellPixels,
  fitChefs,
  fitKitchen,
  fitScreen,
  fitView,
  kitchenPad,
  LOOK,
  ledgePad,
  lineOrder,
  pick,
  project,
  railHeight,
  SHOP_LEVELS,
  TILE,
  TOP,
  unproject,
  wallShown,
  worldX,
  worldZ,
} from '../../../src/client/play/model/view.ts';
import { LEVELS, levelById } from '../../../src/shared/levels/index.ts';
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
      const { local, world } = fitScreen(
        w,
        h,
        u,
        none,
        [grid.w, grid.h],
        rect,
        standsIn(level, rect),
        SHOP_LEVELS.has(level.id),
      );
      // 1-4／1-5／1-6／2-3／2-4／2-6 為定案 16×8 畫面（2-3／2-4／2-6 1F 另含店外站位），透視中心格物理上限低於一般 13×8 關卡
      const minCell =
        ['1-4', '1-5', '1-6'].includes(level.id) && w <= 667
          ? 35
          : ['2-3', '2-4'].includes(level.id)
            ? w <= 667
              ? h < 350
                ? 33.3
                : 35.6
              : 44.3
            : level.id === '2-6'
              ? w <= 667
                ? sw >= 16 && standsIn(level, rect).length > 0
                  ? 30.2
                  : 35
                : standsIn(level, rect).length > 0
                  ? 43.6
                  : cell
              : level.id === '2-2' && w <= 667
                ? 36.9
                : cell;
      expect(cellPixels(local)).toBeGreaterThanOrEqual(minCell);
      for (const s of map.stations) {
        if (s.x < ox || s.x >= ox + sw || s.y < oy || s.y >= oy + sh) continue;
        inside(project(local, worldX(sw, s.x - ox), TOP, worldZ(sh, s.y - oy)));
        const at = project(world, worldX(grid.w, s.x), TOP, worldZ(grid.h, s.y));
        inside(at);
        if (s.kind !== 'door') expect(pick(world, map, at)).toEqual({ do: 'use', station: s });
      }
      for (let c = 0; c < grid.walk.length; c++) {
        if (!grid.walk[c]) continue;
        const [x, y] = [c % grid.w, Math.floor(c / grid.w)];
        if (x < ox || x >= ox + sw || y < oy || y >= oy + sh) continue;
        // 前面有檯面時，後半格會被檯面擋住；點在格子靠後（看得到）的地方
        const at = project(world, worldX(grid.w, x), 0, worldZ(grid.h, y) - 0.1);
        const hit = pick(world, map, at);
        const front = map.byCell.get(c + grid.w);
        if (hit?.do === 'use') expect(hit.station).toBe(front);
        else expect(hit).toEqual({ do: 'move', cell: c });
      }
    }
  });
});

describe('2-1 自己的鏡頭（問題 88）', () => {
  const level = levelById('2-1')!;
  const map = parseLevel(level);
  const stands = standsIn(level, wholeMap(map));
  const size = [map.grid.w, map.grid.h] as const;

  it('只有 2-1 換鏡頭，其他關照舊', () => {
    expect(LEVELS.filter((l) => l.ui?.camera).map((l) => l.id)).toEqual(['2-1']);
    for (const other of LEVELS) {
      if (other.id === '2-1') continue;
      const m = parseLevel(other);
      for (const rect of other.screens ?? [wholeMap(m)])
        for (const s of standsIn(other, rect)) expect(s.look, other.id).toBeUndefined();
    }
  });

  it.each([
    [667, 325, 0.9],
    [844, 390, 1.04],
  ])('%d×%d 俯角高一點，兩側的牆比較直、每一排比較高，格子寬度縮不到 5%%', (w, h, u) => {
    const fit = (seats: typeof stands) => fitKitchen(w, h, u, none, size, seats, true);
    const before = fit(stands.map(({ x, y, k }) => ({ x, y, k })));
    const after = fit(stands);
    expect(before.pitch).toBe(LOOK.pitch);
    expect(after.pitch).toBeGreaterThan(LOOK.pitch);
    // 廚房最右邊一根直立的邊，在畫面上歪幾度
    const lean = (v: typeof after) => {
      const x = (size[0] / 2) * TILE;
      const [low, high] = [project(v, x, 0, 0), project(v, x, wallShown(h), 0)];
      return (Math.atan(Math.abs(high.x - low.x) / Math.abs(low.y - high.y)) * 180) / Math.PI;
    };
    expect(lean(after)).toBeLessThan(lean(before) * 0.7);
    const rows = (v: typeof after) =>
      project(v, 0, 0, worldZ(size[1], 0) + TILE / 2).y - project(v, 0, 0, worldZ(size[1], 0) - TILE / 2).y;
    expect(rows(after)).toBeGreaterThan(rows(before) * 1.1);
    expect(cellPixels(after)).toBeGreaterThan(cellPixels(before) * 0.95);
  });

  it.each([
    [667, 325, 0.9],
    [844, 390, 1.04],
  ])('%d×%d 客人同時點餐時，訂單泡泡不蓋住任何客人的臉和上半身', (w, h, u) => {
    // 和遊戲一樣：上面的牌子會蓋到工作站時，鏡頭往下讓
    const view = fitKitchen(w, h, u, cameraSafe(level, w, h, u, none), size, stands, true);
    const plan = planBubbles({ level, map, view, u, safe: none, rect: wholeMap(map) });
    const bubbles = [...plan.orders.values()].map((b) => framed(b, BUBBLE.edge * u));
    expect(bubbles.length).toBeGreaterThanOrEqual(stands.length);
    const covered = stands.flatMap(({ k, x, y }) =>
      [0.3, 0.46, 0.64, 0.82].flatMap((up) => {
        const at = project(view, worldX(size[0], x), up, worldZ(size[1], y));
        const on = bubbles.some((b) => at.x >= b.x && at.x <= b.x + b.w && at.y >= b.y && at.y <= b.y + b.h);
        return on ? [`站位 ${k} 高 ${up}`] : [];
      }),
    );
    expect(covered).toEqual([]);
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
  it('有新店面的關卡靠近一點：前排檯面仍在食譜欄上面，後牆還看得到', () => {
    const level = levelById('4-1')!;
    const seats = standsIn(level, wholeMap(parseLevel(level)));
    const pad = kitchenPad(375, 1, none);
    for (const [w, h] of [
      [11, 8],
      [11, 9],
    ] as const) {
      const near = fitKitchen(667, 375, 1, none, [w, h], seats, true);
      const far = fitKitchen(667, 375, 1, none, [w, h], seats);
      // 9 排深的廚房一律靠近，不管有沒有新店面
      if (h > 8) expect(cellPixels(far)).toBe(cellPixels(near));
      else expect(cellPixels(near)).toBeGreaterThan(cellPixels(far));
      expect(cellPixels(near)).toBeGreaterThanOrEqual(40);
      expect(project(near, 0, TOP, (h / 2) * TILE).y).toBeLessThanOrEqual(375 - pad.bottom + 0.5);
      expect(project(near, 0, wallShown(375), (-h / 2) * TILE).y).toBeGreaterThanOrEqual(0);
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
