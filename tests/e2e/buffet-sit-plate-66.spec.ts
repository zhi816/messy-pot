import { mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { expect, test } from '@playwright/test';
import { levelById } from '../../src/shared/levels/index.ts';
import { Terrain } from '../../src/shared/levels/terrain.ts';
import type { OrderWire } from '../../src/shared/sim/types.ts';
import { Cook, closeAll, gather, startLevel } from './cook.ts';

test.afterEach(closeAll);

/**
 * 問題 66：5-6 坐著等飲料的客人，盤子不要拿在身體前面，應該放在桌上。
 * 實機驗證流程：5-6 開場給第一位點薯條＋可樂的客人空盤 → 等客人夾完薯條走回座位坐下等可樂（buf.s === 'sit'）
 * → 667×325 與 844×390（deviceScaleFactor: 1）各截一張。
 */
test('5-6：客人坐下等飲料（sit）時雙尺寸截圖與狀態驗證', async ({ browser }) => {
  const level = levelById('5-6')!;
  const map = new Terrain(level).map;
  const cook = await Cook.open(
    await browser.newContext({ viewport: { width: 667, height: 325 }, deviceScaleFactor: 1 }),
    '測試A',
    0,
  );
  await gather([cook], '5-6');
  await startLevel([cook]);

  // 等第一位客人入座（5-6 第一張單是 fries + cola，薯條餐檯開店就有 1 份，且 plates D 就在外場）
  await expect.poll(() => cook.orderList().length, { timeout: 60_000 }).toBeGreaterThan(0);
  const order = cook.orderList()[0]!;
  const firstWire = cook.entity(order.key) as unknown as OrderWire | undefined;
  expect(firstWire?.buf?.s).toBe('plate');

  // 在外場拿空盤並交給第一位客人
  const plates = map.stations.find((s) => s.kind === 'plates')!.id;
  await cook.tap(plates);
  await expect
    .poll(() => (cook.entity(`c${cook.me}`) as { h?: { t: string } } | undefined)?.h?.t, {
      timeout: 20_000,
    })
    .toBe('plate');
  await cook.tap(order.at!);

  // 等客人走去夾薯條再走回座位坐下等飲料（buf.s === 'sit'）
  let seated: OrderWire | undefined;
  await expect
    .poll(
      () => {
        seated = cook.entity(order.key) as unknown as OrderWire | undefined;
        return seated?.buf?.s;
      },
      { timeout: 45_000 },
    )
    .toBe('sit');

  expect(seated?.buf?.p).toBe(1);
  await cook.page.waitForTimeout(500);

  const shotDir = process.env.FIX66_SHOT_DIR;
  const tag = process.env.FIX66_TAG ?? 'after';
  if (shotDir) {
    mkdirSync(shotDir, { recursive: true });
    await cook.page.screenshot({
      path: join(shotDir, `fix-66-5-6-${tag}-667x325.jpg`),
      type: 'jpeg',
      quality: 88,
      animations: 'disabled',
      timeout: 60_000,
    });
    await cook.page.setViewportSize({ width: 844, height: 390 });
    await cook.page.waitForTimeout(400);
    await cook.page.screenshot({
      path: join(shotDir, `fix-66-5-6-${tag}-844x390.jpg`),
      type: 'jpeg',
      quality: 88,
      animations: 'disabled',
      timeout: 60_000,
    });
  } else {
    await cook.shot('buffet-sit-plate-66-5-6-667x325');
    await cook.page.setViewportSize({ width: 844, height: 390 });
    await cook.page.waitForTimeout(300);
    await cook.shot('buffet-sit-plate-66-5-6-844x390');
  }
  expect(cook.errors).toEqual([]);
});
