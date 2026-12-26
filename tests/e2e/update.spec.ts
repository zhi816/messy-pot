import { mkdirSync } from 'node:fs';
import { type BrowserContext, expect, type Locator, type Page, test } from '@playwright/test';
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

/** 首頁的提醒整個在畫面裡，不碰單子、版本號和換造型，底下也沒有角色或地墊 */
async function clear(page: Page, notice: Locator) {
  const box = async (at: Locator) => (await at.boundingBox())!;
  const a = await box(notice);
  expect(a.height, '手指按得到').toBeGreaterThanOrEqual(44);
  expect(a.y + a.height, '沒有超出畫面').toBeLessThanOrEqual(page.viewportSize()!.height);
  for (const name of ['.ticket', '.version', '.corner.low .btn']) {
    const b = await box(page.locator(name));
    const apart =
      a.x >= b.x + b.width || b.x >= a.x + a.width || a.y >= b.y + b.height || b.y >= a.y + a.height;
    expect(apart, `提醒不碰 ${name}：${JSON.stringify({ a, b })}`).toBe(true);
  }
  // 只留 3D 畫面拍提醒那一塊，再把 3D 畫面也清空拍一次：看起來一樣才是底下沒有東西
  const under = (clip: string) =>
    page.screenshot({
      clip: { x: a.x, y: a.y, width: a.width, height: a.height },
      style: `.ui { visibility: hidden !important; } .ui * { visibility: hidden !important; } ${clip}`,
    });
  const [seen, empty] = [await under(''), await under('#stage { object-position: -9999px 0; }')];
  const urls = [seen, empty].map((png) => `data:image/png;base64,${png.toString('base64')}`);
  // 繪圖本身有一兩階的雜訊，差很多的點才算
  const covered = await page.evaluate(async (both) => {
    const [p, q] = await Promise.all(
      both.map(async (url) => {
        const image = new Image();
        image.src = url;
        await image.decode();
        const { width, height } = image;
        const at = Object.assign(document.createElement('canvas'), { width, height }).getContext('2d')!;
        at.drawImage(image, 0, 0);
        return at.getImageData(0, 0, width, height).data;
      }),
    );
    let count = 0;
    let most = 0;
    for (let i = 0; i < p!.length; i++) {
      const gap = Math.abs(p![i]! - q![i]!);
      most = Math.max(most, gap);
      if (gap > 12) count++;
    }
    return { count, most };
  }, urls);
  console.log('提醒底下', JSON.stringify({ a, ...covered }));
  expect(covered.count, `提醒底下沒有角色：${JSON.stringify(covered)}`).toBe(0);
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
    await page.waitForTimeout(1000);
    await shot('首頁_改後');
    await clear(page, notice);
    // 第一次來的人點朋友的邀請連結：單子多一行字，比較長，一樣要放得下；網址列吃掉一截的高度也要
    const guest = await browser.newContext({ viewport: { width, height } });
    (await online(guest)).version = '9.9.9';
    await guest.addInitScript((key) => localStorage.setItem(key, '1'), 'messy-pot.home-screen'); // 加到主畫面的教學看過了
    const invite = await guest.newPage();
    const invited = invite.getByRole('button', { name: /遊戲更新了/ });
    await invite.goto('/r/ABCD');
    await expect(invite.getByText('朋友找你一起煮')).toBeVisible();
    await expect(invited).toBeVisible({ timeout: 40_000 });
    await invite.waitForTimeout(3000);
    await invite.screenshot({ path: `${dir}/邀請頁_改後_${width}x${height}.png` });
    await clear(invite, invited);
    for (const size of width === 667 ? [{ width: 812, height: 375 }] : [{ width: 852, height: 343 }]) {
      await invite.setViewportSize(size);
      await invite.waitForTimeout(1000);
      await clear(invite, invited);
    }
    await guest.close();
    await page.goto('/');
    await expect(page.getByRole('button', { name: '換造型' })).toBeVisible();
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
    // 玩完回來大家都要重新按準備；提醒出現不會把按好的取消
    const ready = () => me.room!.seats.find((s) => s.name === '阿明')?.ready;
    expect(ready(), '玩完回來重新準備').toBe(false);
    await friend.button('準備').tap();
    await expect.poll(ready).toBe(true);
    await expect(notice).toBeVisible({ timeout: 40_000 });
    expect(ready(), '提醒出現後還是準備好').toBe(true);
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
    expect(ready(), '有人重新整理，朋友還是準備好').toBe(true);
  });
}
