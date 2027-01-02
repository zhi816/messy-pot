import { expect, test } from '@playwright/test';
import { createScreenLayout } from '../../src/client/play/model/screens.ts';
import { cellOf } from '../../src/shared/grid.ts';
import { levelById } from '../../src/shared/levels/index.ts';
import { Terrain } from '../../src/shared/levels/terrain.ts';
import { Cook, closeAll, gather, startLevel } from './cook.ts';

test.afterEach(closeAll);

/** 問題 58：點門墊靠自己這側的前一格，也算點門、跨到另一區（代表關 4-5，兩種手機尺寸） */
test('4-5：點門口前一格跨區，來回各一次', async ({ browser }) => {
  const level = levelById('4-5')!;
  const map = new Terrain(level).map;
  const layout = createScreenLayout(level, map);
  expect(layout.split).toEqual({ axis: 'y', seam: 7, lowIndex: 0, highIndex: 1 });
  const cook = await Cook.open(
    await browser.newContext({ viewport: { width: 667, height: 325 }, deviceScaleFactor: 1 }),
    '測試',
    0,
  );
  await gather([cook], '4-5');
  await startLevel([cook]);
  // 出生在露台（畫面 0），門墊 (1,7) 的前一格是 (1,6)
  await expect.poll(() => cook.screenIndex()).toBe(0);
  await cook.page.waitForTimeout(2600);
  await cook.shot('door-approach-4-5-667x325');
  await cook.tapCell(cellOf(map.grid, 1, 6));
  await expect.poll(() => cook.screenIndex(), { timeout: 20_000 }).toBe(1);
  const inKitchen = cook.entity(`c${cook.me}`) as { x: number; y: number };
  expect(inKitchen.y / 256).toBeGreaterThan(7);

  // 換大一點的手機尺寸，在廚房點另一扇門的前一格 (10,8) 跨回露台
  await cook.page.setViewportSize({ width: 844, height: 390 });
  await cook.page.waitForTimeout(800);
  await cook.shot('door-approach-4-5-844x390');
  await cook.tapCell(cellOf(map.grid, 10, 8));
  await expect.poll(() => cook.screenIndex(), { timeout: 20_000 }).toBe(0);
  const inHall = cook.entity(`c${cook.me}`) as { x: number; y: number };
  expect(inHall.y / 256).toBeLessThan(7);
  expect(cook.errors).toEqual([]);
});
