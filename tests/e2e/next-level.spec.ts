import { expect, test } from '@playwright/test';
import { Cook, closeAll, gather, startLevel } from './cook.ts';

test.afterEach(closeAll);

/** 問題 63：結算按「下一關」，伺服器一次換關＋開始，兩個人真的進到下一關 */
test('兩人玩完 4-1，結算按下一關（連點兩下）只進 4-2', async ({ browser }) => {
  const host = await Cook.open(
    await browser.newContext({ viewport: { width: 667, height: 325 }, deviceScaleFactor: 1 }),
    '測試',
    0,
  );
  const guest = await Cook.open(
    await browser.newContext({ viewport: { width: 844, height: 390 }, deviceScaleFactor: 1 }),
    '測試',
    1,
  );
  const cooks = [host, guest];

  await gather(cooks, '4-1');
  await startLevel(cooks);
  await Promise.all(cooks.map((c) => c.cookUntil()));
  await host.phase('result');
  await guest.phase('result');
  await host.page.waitForTimeout(2500);

  // 房主看得到「下一關」，另一位等房主決定、沒有這顆按鈕
  await expect(host.button('下一關')).toBeVisible();
  await expect(host.button('再來一次')).toBeVisible();
  await expect(host.button('回選關')).toBeVisible();
  await expect(guest.button('下一關')).toHaveCount(0);

  // 兩種手機尺寸：按鈕都在畫面內，截圖留證
  for (const size of [
    { width: 667, height: 325 },
    { width: 844, height: 390 },
  ]) {
    await host.page.setViewportSize(size);
    await host.page.waitForTimeout(800);
    const box = await host.button('下一關').boundingBox();
    expect(box, `${size.width}x${size.height}`).not.toBeNull();
    expect(box!.x).toBeGreaterThanOrEqual(0);
    expect(box!.y).toBeGreaterThanOrEqual(0);
    expect(box!.x + box!.width).toBeLessThanOrEqual(size.width);
    expect(box!.y + box!.height).toBeLessThanOrEqual(size.height);
    await host.shot(`next-level-result-${size.width}x${size.height}`);
  }

  // 連點兩下：只能前進一關
  await host.button('下一關').evaluate((el) => {
    (el as HTMLButtonElement).click();
    (el as HTMLButtonElement).click();
  });
  await expect.poll(() => host.room?.level).toBe('4-2');
  await expect.poll(() => guest.room?.level).toBe('4-2');
  await host.phase('loading');
  await guest.phase('loading');

  for (const c of cooks) await c.button(/^看好了/).tap({ timeout: 40_000 });
  for (const c of cooks) await c.phase('playing', 40_000);
  expect(host.room?.level).toBe('4-2');
  expect(guest.room?.level).toBe('4-2');
  expect([...host.errors, ...guest.errors]).toEqual([]);
});
