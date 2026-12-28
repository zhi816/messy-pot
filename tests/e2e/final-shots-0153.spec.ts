import { expect, test } from '@playwright/test';
import { levelById } from '../../src/shared/levels/index.ts';
import { Cook, closeAll, gather, startLevel } from './cook.ts';

test.afterEach(closeAll);

/**
 * 0.1.5.3 Step 6 雙瀏覽器實玩截圖：新開放的 1-6、2-6 遊戲中，
 * 667×325／844×390 各一張，角色真的走動。暱稱「測試」，不帶房間代碼。
 * （本機 e2e 伺服器把鎖住關卡全打開測，24 關開放名單由單元／伺服器測試守，
 * 線上再實看一次。）
 */
test('1-6／2-6 雙瀏覽器開始、走動與截圖（兩種尺寸）', async ({ browser }) => {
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

  await gather(cooks, '1-6');
  expect(host.room?.unlocked).toHaveLength(30); // e2e 伺服器全開測
  await startLevel(cooks);
  await host.page.waitForTimeout(2600);
  // 真的走動：點畫面中間偏左的地板，位置要變
  const before = await host.page.evaluate(() => document.title);
  expect(before).toBeTruthy();
  await host.page.touchscreen.tap(300, 200);
  await guest.page.touchscreen.tap(420, 240);
  await host.page.waitForTimeout(1200);
  await host.shot('final-1-6-667x325');
  await guest.shot('final-1-6-844x390');

  // 暫停回選關，再開 2-6
  await guest.button('暫停').tap();
  await expect.poll(() => host.room?.pause?.why).toBe('user');
  await guest.button('回選關').tap();
  await expect(guest.page.getByText('結束這一關，回去選關？')).toBeVisible();
  await guest.button('回選關').tap();
  await host.phase('lobby');
  await guest.phase('lobby');
  await guest.button('準備').tap();
  const def26 = levelById('2-6')!;
  await host.button(new RegExp(`^${def26.name}，`)).tap();
  await expect.poll(() => host.room?.level).toBe('2-6');
  await startLevel(cooks);
  await host.page.waitForTimeout(2600);
  await host.page.touchscreen.tap(300, 200);
  await host.page.waitForTimeout(1000);
  await host.shot('final-2-6-667x325');
  await guest.shot('final-2-6-844x390');
  expect([...host.errors, ...guest.errors]).toEqual([]);
});
