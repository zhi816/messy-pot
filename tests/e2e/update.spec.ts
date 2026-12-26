import { mkdirSync } from 'node:fs';
import { type BrowserContext, expect, test } from '@playwright/test';
import { Cook, closeAll, gather, startLevel } from './cook.ts';

/**
 * 問題 28：網頁開著的時候遊戲更新了。線上的版本由測試假裝換掉，其他都是真的。
 * 順便拍圖給人審：test-results/shots/update/
 */
test.afterEach(closeAll);

/** 線上版本；null = 不攔，讀網站真的檔案 */
async function online(context: BrowserContext) {
  const site = { version: null as string | null, asked: 0 };
  await context.route('**/version.json', (route) => {
    site.asked++;
    return site.version === null ? route.continue() : route.fulfill({ json: { version: site.version } });
  });
  return site;
}

for (const [width, height] of [
  [667, 325],
  [844, 390],
] as const) {
  test(`更新提醒 ${width}×${height}：大廳看得到、玩的時候不出現、重新整理回到原座位`, async ({ browser }) => {
    const dir = 'test-results/shots/update';
    mkdirSync(dir, { recursive: true });
    const shot = (name: string) => me.page.screenshot({ path: `${dir}/${name}_${width}x${height}.png` });

    const context = await browser.newContext({ viewport: { width, height } });
    const site = await online(context);
    const me = await Cook.open(context, '小宇', width === 667 ? 0 : 2);
    const friend = await Cook.open(await browser.newContext(), '阿明', width === 667 ? 1 : 3);
    const { page } = me;
    const notice = page.getByRole('button', { name: /遊戲更新了/ });

    // 首頁：真的檔案和這一頁同一版，不提醒
    await page.goto('/');
    await expect(page.getByRole('button', { name: '換造型' })).toBeVisible();
    await expect.poll(() => site.asked, { timeout: 40_000 }).toBeGreaterThan(0);
    await page.waitForTimeout(500);
    await expect(notice).toHaveCount(0);
    await shot('首頁_改前');
    site.version = '9.9.9';
    await expect(notice).toBeVisible({ timeout: 40_000 });
    await shot('首頁_改後');
    site.version = null;
    await expect(notice).toHaveCount(0, { timeout: 40_000 });

    await gather([me, friend], '4-1');
    await page.waitForTimeout(3000);
    await shot('大廳_改前');

    // 玩的時候：線上換了版本也不問、不出現，這一局照常
    site.version = '9.9.9';
    await startLevel([me, friend]);
    const asked = site.asked;
    await page.waitForTimeout(35_000);
    expect(site.asked, '玩的時候不問').toBe(asked);
    await expect(notice).toHaveCount(0);
    await shot('遊戲中_不提醒');

    // 回到大廳：半分鐘內看得到
    await me.button('暫停').tap();
    await me.button('回選關').tap();
    await page.getByText('結束這一關，回去選關？').waitFor();
    await me.button('回選關').tap();
    await expect(page.locator('main.lobby')).toBeVisible();
    await expect(notice).toBeVisible({ timeout: 40_000 });
    await page.waitForTimeout(1500);
    await shot('大廳_改後');
    const box = (await notice.boundingBox())!;
    expect(box.height, '手指按得到').toBeGreaterThanOrEqual(44);

    // 重新整理：同一個房間、同一個座位，朋友還在
    const { me: seat, room } = me;
    site.version = null;
    await Promise.all([page.waitForEvent('load'), notice.tap()]);
    await expect(page.locator('main.lobby')).toBeVisible({ timeout: 30_000 });
    await expect.poll(() => me.room?.code).toBe(room!.code);
    expect(me.me).toBe(seat);
    await expect(page.getByText('阿明').first()).toBeVisible();
    await page.waitForTimeout(1000);
    await expect(notice).toHaveCount(0);
  });
}
