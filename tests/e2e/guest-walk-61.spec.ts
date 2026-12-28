import { expect, test } from '@playwright/test';
import {
  guestPathBetween,
  guestWalkTicksForDistance,
  pathDistance,
} from '../../src/shared/levels/guest-path.ts';
import { levelById } from '../../src/shared/levels/index.ts';
import { Terrain } from '../../src/shared/levels/terrain.ts';
import type { OrderWire } from '../../src/shared/sim/types.ts';
import { Cook, closeAll, gather, startLevel } from './cook.ts';

test.afterEach(closeAll);

/**
 * 問題 61：客人走太快，拿掉整段最久 2.5 秒上限。
 * 代表關 5-1 真瀏覽器：給開場客人空盤，他想好起身走去餐檯，
 * 驗走路 tick 照距離 4 格/秒換算，667×325／844×390 各截一張走路畫面。
 * 走路速度截圖看不出來，秒數以單元測試的開放 12 關最長路線表為主
 * （5-6 最長 19 格：改前 2.5 秒、改後 4.75 秒）。
 */
test('5-1：客人走去餐檯照 4 格/秒、沒有 2.5 秒上限', async ({ browser }) => {
  const level = levelById('5-1')!;
  const map = new Terrain(level).map;
  const cook = await Cook.open(
    await browser.newContext({ viewport: { width: 667, height: 325 }, deviceScaleFactor: 1 }),
    '測試',
    0,
  );
  await gather([cook], '5-1');
  await startLevel([cook]);
  // 等第一位客人入座（開場備料時間後才進門）
  await expect.poll(() => cook.orderList().length, { timeout: 60_000 }).toBeGreaterThan(0);

  // 給第一位客人空盤 → 想一下 → 起身走去餐檯
  const order = cook.orderList()[0]!;
  const plates = map.stations.find((s) => s.kind === 'plates')!.id;
  await cook.tap(plates);
  await expect
    .poll(() => (cook.entity(`c${cook.me}`) as { h?: { t: string } } | undefined)?.h?.t, {
      timeout: 20_000,
    })
    .toBe('plate');
  await cook.tap(order.at!);
  let walking: OrderWire | undefined;
  await expect
    .poll(
      () => {
        walking = cook.entity(order.key) as unknown as OrderWire | undefined;
        return walking?.buf?.s;
      },
      { timeout: 30_000 },
    )
    .toBe('walk');
  const from = map.byId.get(walking!.buf!.at0!)!;
  const to = map.byId.get(walking!.buf!.to!)!;
  const dist = pathDistance(guestPathBetween(map, from, to));
  expect(walking!.buf!.k1! - walking!.buf!.k0!).toBe(guestWalkTicksForDistance(dist));
  expect(walking!.buf!.k1! - walking!.buf!.k0!).toBe(Math.max(1, Math.round((dist / 4) * 20)));

  await cook.page.waitForTimeout(400);
  await cook.shot('guest-walk-61-5-1-667x325');
  await cook.page.setViewportSize({ width: 844, height: 390 });
  await cook.page.waitForTimeout(300);
  await cook.shot('guest-walk-61-5-1-844x390');
  expect(cook.errors).toEqual([]);
});
