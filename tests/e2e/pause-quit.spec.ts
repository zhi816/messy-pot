import { expect, test } from '@playwright/test';
import { Cook, closeAll, gather, startLevel } from './cook.ts';

test.afterEach(closeAll);

/** 問題 64：暫停時場上每個人都看得到「回選關」，先確認才帶大家回去 */
test('兩人玩 4-1：非房主、房主各暫停回選關一次，房間座位保留', async ({ browser }) => {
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

  // 非房主按暫停：兩個人都看得到「回選關」
  await guest.button('暫停').tap();
  await expect.poll(() => host.room?.pause?.why).toBe('user');
  await expect(host.button('回選關')).toBeVisible();
  await expect(guest.button('回選關')).toBeVisible();
  await host.page.waitForTimeout(500);
  await host.shot('pause-quit-pause-667x325');
  await guest.shot('pause-quit-pause-844x390');

  // 非房主按下先問，取消就還在暫停、沒有回去
  await guest.button('回選關').tap();
  await expect(guest.page.getByText('結束這一關，回去選關？')).toBeVisible();
  await guest.shot('pause-quit-confirm-844x390');
  await guest.page.setViewportSize({ width: 667, height: 325 });
  await guest.page.waitForTimeout(500);
  await expect(guest.page.getByText('結束這一關，回去選關？')).toBeVisible();
  const box = await guest.button('回選關').boundingBox();
  expect(box).not.toBeNull();
  expect(box!.x).toBeGreaterThanOrEqual(0);
  expect(box!.y).toBeGreaterThanOrEqual(0);
  expect(box!.x + box!.width).toBeLessThanOrEqual(667);
  expect(box!.y + box!.height).toBeLessThanOrEqual(325);
  await guest.shot('pause-quit-confirm-667x325');
  await guest.page.setViewportSize({ width: 844, height: 390 });
  await guest.button('繼續玩').tap();
  await expect(guest.button('回選關')).toBeVisible();
  expect(guest.room?.phase).toBe('playing');
  expect(host.room?.phase).toBe('playing');

  // 確定後全部人一起回選關，房間和座位保留
  await guest.button('回選關').tap();
  await expect(guest.page.getByText('結束這一關，回去選關？')).toBeVisible();
  await guest.button('回選關').tap();
  await host.phase('lobby');
  await guest.phase('lobby');
  expect(host.room?.seats).toHaveLength(2);
  expect(guest.room?.seats).toHaveLength(2);
  expect(host.room?.level).toBe('4-1');

  // 再開同一關，換房主暫停回選關，照常可用
  await guest.button('準備').tap();
  await startLevel(cooks);
  await host.button('暫停').tap();
  await expect.poll(() => guest.room?.pause?.why).toBe('user');
  await expect(host.button('回選關')).toBeVisible();
  await expect(guest.button('回選關')).toBeVisible();
  await host.button('回選關').tap();
  await expect(host.page.getByText('結束這一關，回去選關？')).toBeVisible();
  await host.button('回選關').tap();
  await host.phase('lobby');
  await guest.phase('lobby');
  expect(host.room?.seats).toHaveLength(2);
  expect([...host.errors, ...guest.errors]).toEqual([]);
});
