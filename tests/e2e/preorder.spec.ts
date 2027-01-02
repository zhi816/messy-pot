import { expect, test } from '@playwright/test';
import { bellBarBox } from '../../src/client/play/model/hold.ts';
import { Cook, closeAll, gather, startLevel } from './cook.ts';

test.afterEach(closeAll);

// 問題 104：學生走進來前 40 秒才公布；版面計算（泡泡、提示、鏡頭讓開的框）要裝得下實際畫出來的預訂單
for (const [width, height] of [
  [667, 325],
  [844, 390],
] as const)
  test(`2-5 公布前看不到學生預訂單，公布後看得到且沒超出版面留的框 ${width}x${height}`, async ({
    browser,
  }) => {
    test.setTimeout(120_000);
    const cook = await Cook.open(
      await browser.newContext({ viewport: { width, height }, deviceScaleFactor: 2 }),
      '測試',
      0,
    );
    await gather([cook], '2-5');
    await startLevel([cook]);

    const order = cook.page.getByRole('list', { name: '學生預訂單' });
    await expect(cook.page.locator('.bell-bar')).toBeVisible();
    await expect(order).toHaveCount(0);
    await expect(order.getByRole('listitem').first()).toHaveAccessibleName(/份，還差 \d 份/, {
      // 第 1 波 60 秒公布（140 秒打鐘，問題 105）
      timeout: 75_000,
    });
    const u = Math.min(1.8, Math.max(0.9, Math.min(width / 667, height / 375)));
    const room = bellBarBox(width, u, { top: 0, right: 0, bottom: 0, left: 0 });
    const bar = (await cook.page.locator('.bell-bar').boundingBox())!;
    expect(bar.x).toBeGreaterThanOrEqual(room.x - 1);
    expect(bar.y).toBeGreaterThanOrEqual(room.y - 1);
    expect(bar.x + bar.width).toBeLessThanOrEqual(room.x + room.w + 1);
    expect(bar.y + bar.height).toBeLessThanOrEqual(room.y + room.h + 1);
    expect(cook.errors).toEqual([]);
  });
