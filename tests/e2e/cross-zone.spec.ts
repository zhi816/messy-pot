import { expect, test } from '@playwright/test';
import { alertPlaces } from '../../src/client/play/model/hints.ts';
import { cameraSafe, RAIL_LIP } from '../../src/client/play/model/hold.ts';
import {
  createScreenLayout,
  edgeToOtherScreen,
  screenOfPoint,
  shownRect,
  tapInScreen,
} from '../../src/client/play/model/screens.ts';
import { standsIn } from '../../src/client/play/model/seats.ts';
import {
  fitScreen,
  type Point,
  project,
  railHeight,
  SHOP_LEVELS,
  worldX,
  worldZ,
} from '../../src/client/play/model/view.ts';
import { cellOf, cellX, cellY } from '../../src/shared/grid.ts';
import { levelById } from '../../src/shared/levels/index.ts';
import { Terrain } from '../../src/shared/levels/terrain.ts';
import { Cook, closeAll, gather, startLevel } from './cook.ts';

test.afterEach(closeAll);

const SIZES = [
  [667, 325],
  [844, 390],
] as const;

/**
 * 問題 84：整間一個模型的雙畫面店（1-4、2-5）另一區露出一大片，
 * 手指點那裡的地板，角色要穿過門走到點的那一格。兩個方向各三次，挑離門最遠的格子。
 */
for (const id of ['1-4', '2-5'])
  for (const [width, height] of SIZES)
    test(`${id}：點另一區看得到的地板就走過去 ${width}x${height}`, async ({ browser }) => {
      const level = levelById(id)!;
      const map = new Terrain(level).map;
      const { grid } = map;
      const layout = createScreenLayout(level, map);
      const cook = await Cook.open(
        await browser.newContext({ viewport: { width, height }, deviceScaleFactor: 1 }),
        '測試',
        0,
      );
      await gather([cook], id);
      await startLevel([cook]);
      await cook.page.waitForTimeout(2600);

      const at = (): number => {
        const c = cook.entity(`c${cook.me}`) as { x: number; y: number };
        return cellOf(grid, Math.round(c.x / 256), Math.round(c.y / 256));
      };
      const u = Math.min(1.8, Math.max(0.9, Math.min(width / 667, height / 375)));
      const safe = cameraSafe(level, width, height, u, { top: 0, right: 0, bottom: 0, left: 0 });

      for (let hop = 0; hop < 6; hop++) {
        const zone = cook.screenIndex();
        const rect = layout.screens[zone]!;
        const { world } = fitScreen(
          width,
          height,
          u,
          safe,
          [grid.w, grid.h],
          rect,
          standsIn(level, rect),
          SHOP_LEVELS.has(id),
        );
        const shown = shownRect(layout, zone, false);
        // 通往另一區那一邊的提示牌本身是按鈕（點了走到門口對面），挑點時讓開
        const chips = alertPlaces(
          [110 * u],
          edgeToOtherScreen(layout, zone)!,
          { view: { width, height }, u, safe: { top: 0, right: 0, bottom: 0, left: 0 } },
          null,
        );
        const onChip = (p: Point) =>
          chips.some((b) => p.x > b.x - 8 && p.x < b.x + b.w + 8 && p.y > b.y - 8 && p.y < b.y + b.h + 8);
        // 另一區露出來、手指點得到的地板，離門越遠越先挑
        const reach: { cell: number; point: Point; far: number }[] = [];
        for (let c = 0; c < grid.walk.length; c++) {
          if (grid.walk[c] !== 1 || layout.doorTapSet.has(c)) continue;
          if (screenOfPoint(layout, cellX(grid, c), cellY(grid, c)) !== 1 - zone) continue;
          const point = project(world, worldX(grid.w, cellX(grid, c)), 0, worldZ(grid.h, cellY(grid, c)));
          if (point.x <= 0 || point.x >= width || point.y <= 0) continue;
          if (point.y >= height - railHeight(u) - RAIL_LIP * u) continue;
          const hit = tapInScreen(world, layout, zone, point, shown);
          if (hit?.do !== 'move' || hit.cell !== c || onChip(point)) continue;
          const far = Math.min(...layout.mats.map((m) => Math.abs(cellX(grid, m) - cellX(grid, c))));
          reach.push({ cell: c, point, far });
        }
        reach.sort((a, b) => b.far - a.far || a.cell - b.cell);
        // 手指有寬度：離按鈕太近的點會被手機瀏覽器吸到按鈕上，只挑四周都是畫面的
        const clear: typeof reach = [];
        for (const r of reach) {
          const free = await cook.page.evaluate(({ x, y }) => {
            const around = [
              [0, 0],
              [16, 0],
              [-16, 0],
              [0, 16],
              [0, -16],
            ] as const;
            return around.every(
              ([dx, dy]) => document.elementFromPoint(x + dx, y + dy)?.className === 'touch',
            );
          }, r.point);
          if (free) clear.push(r);
        }
        const target = clear[hop % 3]!;
        expect(target, `第 ${hop} 次：另一區有點得到的地板`).toBeTruthy();
        await cook.page.touchscreen.tap(target.point.x, target.point.y);
        await expect.poll(at, { timeout: 30_000, message: `區${zone} 點 ${target.cell}` }).toBe(target.cell);
        await expect.poll(() => cook.screenIndex()).toBe(1 - zone);
        await cook.page.waitForTimeout(800);
        if (hop < 2) await cook.shot(`cross-zone-${id}-${1 - zone}-${width}x${height}`);
      }
      expect(cook.errors).toEqual([]);
    });
