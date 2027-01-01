import { expect, type Page, test } from '@playwright/test';
import { cameraSafe, RAIL_LIP } from '../../src/client/play/model/hold.ts';
import { createScreenLayout } from '../../src/client/play/model/screens.ts';
import { standsIn } from '../../src/client/play/model/seats.ts';
import {
  fitScreen,
  type Point,
  project,
  railHeight,
  SHOP_LEVELS,
  TILE,
  worldX,
} from '../../src/client/play/model/view.ts';
import { cellX } from '../../src/shared/grid.ts';
import { levelById } from '../../src/shared/levels/index.ts';
import { Terrain } from '../../src/shared/levels/terrain.ts';
import { meshTriangles } from '../helpers/glb.ts';
import { Cook, closeAll, gather, startLevel } from './cook.ts';

test.afterEach(closeAll);

const SIZES = [
  [667, 325],
  [844, 390],
] as const;

/** 手指有寬度：四周都是畫面（不是按鈕）才挑 */
const free = (page: Page, p: Point): Promise<boolean> =>
  page.evaluate(({ x, y }) => {
    const around = [
      [0, 0],
      [14, 0],
      [-14, 0],
      [0, 14],
      [0, -14],
    ] as const;
    return around.every(([dx, dy]) => document.elementFromPoint(x + dx, y + dy)?.className === 'touch');
  }, p);

/**
 * 問題 84：樓梯整座和「點樓梯去2F」那行字都要能上下樓（那行字只在出生的一樓顯示）。
 * 手指點的位置取自店面模型裡樓梯的三角面（最高、最左、最右），不用遊戲自己的判定框。1-5 是兩個人連線。
 */
for (const [id, players] of [
  ['1-5', 2],
  ['1-6', 1],
  ['2-6', 1],
] as const)
  for (const [width, height] of SIZES)
    test(`${id}：點樓梯和提示上下樓 ${width}x${height}（${players} 人）`, async ({ browser }) => {
      const level = levelById(id)!;
      const map = new Terrain(level).map;
      const { grid } = map;
      const layout = createScreenLayout(level, map);
      const cooks: Cook[] = [];
      for (let n = 0; n < players; n++)
        cooks.push(
          await Cook.open(
            await browser.newContext({ viewport: { width, height }, deviceScaleFactor: 1, hasTouch: true }),
            ['測試甲', '測試乙'][n]!,
            n,
          ),
        );
      await gather(cooks, id);
      await startLevel(cooks);
      await cooks[0]!.page.waitForTimeout(2600);

      const up = layout.split!.highIndex; // 一樓
      const u = Math.min(1.8, Math.max(0.9, Math.min(width / 667, height / 375)));
      const safe = cameraSafe(level, width, height, u, { top: 0, right: 0, bottom: 0, left: 0 });
      const cols = layout.mats.map((m) => cellX(grid, m));
      const x0 = worldX(grid.w, Math.min(...cols)) - TILE / 2 - 0.21;
      const x1 = worldX(grid.w, Math.max(...cols)) + TILE / 2 + 0.21;

      const stairPoints = async (cook: Cook, screen: number): Promise<Point[]> => {
        const group = `shop_${id}_${screen === up ? 'a' : 'b'}`;
        const tris = await meshTriangles(`assets/glb/shops/${id}-lite.glb`, [group, `${group}_walls`]);
        const [back, front] = screen === up ? [-1.9, 1.2] : [-0.6, 1.7];
        const rect = layout.screens[screen]!;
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
        const centres = tris
          .filter(
            (t) =>
              t.every(([x, , z]) => x >= x0 && x <= x1 && z >= back && z <= front) &&
              t.some(([, y]) => Math.abs(y) > 0.05),
          )
          .map((t) => {
            const [a, b, c] = t.map(([x, y, z]) => project(world, x, y, z)) as [Point, Point, Point];
            return { x: (a.x + b.x + c.x) / 3, y: (a.y + b.y + c.y) / 3 };
          })
          .filter((p) => p.x > 0 && p.x < width && p.y > 0 && p.y < height - railHeight(u) - RAIL_LIP * u);
        const picks: Point[] = [];
        for (const order of [
          (a: Point, b: Point) => a.y - b.y,
          (a: Point, b: Point) => a.x - b.x,
          (a: Point, b: Point) => b.x - a.x,
        ])
          for (const p of [...centres].sort(order))
            if (await free(cook.page, p)) {
              picks.push(p);
              break;
            }
        return picks;
      };

      const arrives = async (cook: Cook, screen: number, what: string) => {
        await expect.poll(() => cook.screenIndex(), { timeout: 30_000, message: what }).toBe(screen);
        await cook.page.waitForTimeout(1200);
      };

      for (const [n, cook] of cooks.entries()) {
        // 那行字只在出生那一層顯示：按它上樓
        const hint = cook.page.locator('.coach.tap:not(.off)');
        await expect(hint, `${n} 號看到提示`).toHaveText('點樓梯去2F', { timeout: 15_000 });
        // 提示整個在畫面裡，沒有被大按鈕的樣式撐寬
        const shown = (await hint.boundingBox())!;
        const asked = await hint.evaluate((el) => Number.parseFloat((el as HTMLElement).style.width));
        expect(shown.width, `${n} 號提示的寬度`).toBeLessThanOrEqual(asked + 1);
        expect(shown.x + shown.width, `${n} 號提示的右緣`).toBeLessThanOrEqual(width);
        await hint.tap();
        await arrives(cook, 1 - up, `${n} 號按「點樓梯去2F」`);
        // 樓梯本身：最高、最左、最右各一次上樓一次下樓
        for (let i = 0; i < 3; i++)
          for (const screen of [1 - up, up]) {
            const points = await stairPoints(cook, screen);
            expect(points.length, `第 ${screen} 區樓梯上點得到的位置`).toBe(3);
            const at = points[i]!;
            await cook.page.touchscreen.tap(at.x, at.y);
            await arrives(
              cook,
              1 - screen,
              `${n} 號在第 ${screen} 區點樓梯 (${at.x.toFixed()},${at.y.toFixed()})`,
            );
          }
        await cook.shot(`stairs-${id}-${width}x${height}-${n}`);
        expect(cook.errors).toEqual([]);
      }
    });
