import { expect, test } from '@playwright/test';
import { levelById } from '../../src/shared/levels/index.ts';
import { Cook, closeAll, gather, startLevel } from './cook.ts';

test.afterEach(closeAll);

/**
 * 0.1.5.2 最後一步截圖：4-6、5-6 遊戲中與暫停「回選關」，
 * 667×325／844×390 各一張。暱稱「測試」，不帶房間代碼。
 */
test('4-6／5-6 遊戲中與暫停回選關截圖（兩種尺寸）', async ({ browser }) => {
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

  await gather(cooks, '4-6');
  await startLevel(cooks);
  await host.page.waitForTimeout(2600);
  await host.shot('final-4-6-667x325');
  await guest.shot('final-4-6-844x390');

  // 暫停：非房主也看得到「回選關」（問題 64）
  await guest.button('暫停').tap();
  await expect.poll(() => host.room?.pause?.why).toBe('user');
  await host.page.waitForTimeout(600);
  await host.shot('final-pause-quit-667x325');
  await guest.shot('final-pause-quit-844x390');
  await guest.button('回選關').tap();
  await expect(guest.page.getByText('結束這一關，回去選關？')).toBeVisible();
  await guest.button('回選關').tap();
  await host.phase('lobby');
  await guest.phase('lobby');
  expect(host.room?.seats).toHaveLength(2);

  // 再開 5-6
  await guest.button('準備').tap();
  const def56 = levelById('5-6')!;
  await host.button(new RegExp(`^${def56.name}，`)).tap();
  await expect.poll(() => host.room?.level).toBe('5-6');
  await startLevel(cooks);
  await host.page.waitForTimeout(2600);
  await host.shot('final-5-6-667x325');
  await guest.shot('final-5-6-844x390');
  expect([...host.errors, ...guest.errors]).toEqual([]);
});
