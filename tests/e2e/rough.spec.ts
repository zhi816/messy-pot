import { expect, type Page, test } from '@playwright/test';
import { Cook, closeAll, cut, gather, startLevel } from './cook.ts';

test.afterEach(closeAll);

/** 不順利的時候：斷線、轉手機、瀏覽器不支援、名字很長。每一條都是實際重現過的問題 */

/** 畫面的平均亮度 0–255 */
const brightness = async (page: Page): Promise<number> => {
  const png = (await page.screenshot({ clip: { x: 20, y: 90, width: 240, height: 240 } })).toString('base64');
  return page.evaluate(async (data) => {
    const image = new Image();
    image.src = `data:image/png;base64,${data}`;
    await image.decode();
    const c = document.createElement('canvas');
    [c.width, c.height] = [48, 48];
    const ctx = c.getContext('2d')!;
    ctx.drawImage(image, 0, 0, 48, 48);
    const { data: px } = ctx.getImageData(0, 0, 48, 48);
    let sum = 0;
    for (let i = 0; i < px.length; i += 4) sum += px[i]! + px[i + 1]! + px[i + 2]!;
    return sum / (48 * 48 * 3);
  }, png);
};

test('重新整理時剛好連不上：留在房間頁，網路好了自己進去', async ({ browser }) => {
  const host = await Cook.open(await browser.newContext(), '小宇', 0);
  const context = await browser.newContext();
  let down = false;
  await context.routeWebSocket(/\/room\//, (ws) => {
    if (down) void ws.close();
    else ws.connectToServer();
  });
  const guest = await Cook.open(context, '阿明', 1);
  const code = await gather([host], '1-1');
  await guest.page.goto(`/r/${code}`);
  await expect.poll(() => host.room!.seats.length).toBe(2);
  await startLevel([host]);
  down = true;
  await guest.page.reload();
  await expect(guest.page.getByText('連不上線')).toBeVisible();
  await guest.shot('r1-offline');
  await expect(guest.page).toHaveURL(new RegExp(`/r/${code}`));
  await guest.page.waitForTimeout(4000);
  down = false;
  await expect(guest.button('暫停')).toBeVisible();
  await expect.poll(() => host.room!.seats.find((s) => s.name === '阿明')?.on).toBe(true);
  expect(host.room!.seats).toHaveLength(2);
});

test('大廳裡斷線看得到；換造型時房主開始，馬上看到廚房', async ({ browser }) => {
  const context = await browser.newContext();
  const host = await Cook.open(await browser.newContext(), '小宇', 2);
  const guest = await Cook.open(context, '阿明', 3);
  await gather([host, guest], '1-1');
  const restore = await cut(context, guest.page);
  await expect(guest.page.getByText('連線斷了，正在重新連線…')).toBeVisible();
  await guest.shot('r2-lobby-lost');
  await restore();
  await expect(guest.page.getByText('連線斷了，正在重新連線…')).toBeHidden();

  await guest.button('換造型').tap();
  await guest.page.getByRole('region', { name: '帽子', exact: true }).getByRole('button').nth(2).tap();
  await expect(guest.button('好了')).toBeVisible();
  await startLevel([host, guest]);
  await expect(guest.button('暫停')).toBeVisible();
  await expect(guest.button('好了')).toBeHidden();
  // 還沒按「好了」就被收掉，選的帽子也要送到朋友那邊
  await expect.poll(() => host.room!.seats[guest.me]!.look.hat).toBe(2);
});

test('手機直著開連結：進不去的原因要看得到', async ({ browser }) => {
  const context = await browser.newContext({ viewport: { width: 390, height: 844 } });
  const { page } = await Cook.open(context, '小宇', 4);
  const host = await Cook.open(await browser.newContext(), '阿明', 5);
  const code = await gather([host], '1-1');
  await page.goto(`/r/${code}`);
  await expect.poll(() => host.room!.seats.length).toBe(2);
  await host.button(/小宇.*請人離開/).tap();
  await host.button('確定').tap();
  const toast = page.getByText('房主請你離開了房間');
  await expect(toast).toBeVisible();
  const covered = await toast.evaluate((el) => {
    const r = el.getBoundingClientRect();
    return document.elementsFromPoint(r.left + r.width / 2, r.top + r.height / 2).indexOf(el);
  });
  await page.screenshot({ path: 'test-results/shots/r3-portrait-toast.png' });
  expect(covered).toBeLessThanOrEqual(0);
});

test('一個人玩轉成直的會暫停，轉回來自己繼續', async ({ browser }) => {
  const me = await Cook.open(await browser.newContext(), '小宇', 6);
  await gather([me], '1-1');
  await startLevel([me]);
  await me.page.setViewportSize({ width: 375, height: 667 });
  await expect.poll(() => me.room!.pause?.why).toBe('user');
  await me.page.setViewportSize({ width: 667, height: 375 });
  await expect.poll(() => me.room!.pause, { timeout: 10_000 }).toBeNull();
  // 自己按的暫停，轉來轉去都不會被取消
  await me.button('暫停').tap();
  await expect.poll(() => me.room!.pause?.why).toBe('user');
  await me.page.setViewportSize({ width: 375, height: 667 });
  await me.page.waitForTimeout(800);
  await me.page.setViewportSize({ width: 667, height: 375 });
  await me.page.waitForTimeout(1500);
  expect(me.room!.pause).toMatchObject({ why: 'user' });
  expect(me.room!.pause!.resumeAt).toBeUndefined();
});

test('瀏覽器畫不出 3D：說明原因，不是一片空白', async ({ browser }) => {
  const context = await browser.newContext();
  await context.addInitScript(() => {
    const real = HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext = function (this: HTMLCanvasElement, type: string, ...rest: []) {
      return type.startsWith('webgl') ? null : real.call(this, type as '2d', ...rest);
    } as typeof real;
  });
  const page = await context.newPage();
  await page.goto('/');
  await expect(page.getByText('這個瀏覽器畫不出 3D 畫面')).toBeVisible();
  await page.screenshot({ path: 'test-results/shots/r5-no-webgl.png' });
});

test('顯示記憶體被系統收走再還回來：畫面不會變暗', async ({ browser }) => {
  const me = await Cook.open(await browser.newContext(), '小宇', 7);
  await me.page.goto('/');
  await expect(me.button('開房間')).toBeVisible();
  await me.page.waitForTimeout(1500);
  const before = await brightness(me.page);
  await me.page.evaluate(async () => {
    const canvas = document.getElementById('stage') as HTMLCanvasElement;
    const lose = canvas.getContext('webgl2')!.getExtension('WEBGL_lose_context')!;
    lose.loseContext();
    await new Promise((done) => setTimeout(done, 500));
    lose.restoreContext();
  });
  await me.page.waitForTimeout(1500);
  const after = await brightness(me.page);
  await me.shot('r6-restored');
  expect(Math.abs(after - before)).toBeLessThan(3);
});

test('四個人、名字都很長：玩完一關，名牌和結算都看得清楚', async ({ browser }) => {
  const names = [
    '一二三四五六七八九十甲乙',
    '最會炒高麗菜的那個人啊',
    '阿嬤的廚房小幫手本人',
    'WWWWWWWWWWWW',
  ];
  const cooks: Cook[] = [];
  for (const [i, name] of names.entries())
    cooks.push(await Cook.open(await browser.newContext(), name, 8 + i));
  await gather(cooks, '1-3');
  await cooks[0]!.page.waitForTimeout(1200);
  await cooks[1]!.shot('r7-lobby');
  await startLevel(cooks);
  const half = Date.now() + 60_000;
  await Promise.all(cooks.map((c) => c.cookUntil(() => Date.now() > half)));
  await cooks[1]!.shot('r7-play');
  await Promise.all(cooks.map((c) => c.cookUntil()));
  await cooks[0]!.page.waitForTimeout(2500);
  await cooks[0]!.shot('r7-result');
  const r = cooks[0]!.room!.result!;
  console.log(`四人 1-3 ${r.score}分 ${r.stars}★ 送出${r.served} 走掉${r.missed}`);
  const over = await cooks[0]!.page
    .locator('.result .side')
    .evaluate((el) => el.scrollHeight - el.clientHeight);
  expect(over).toBeLessThanOrEqual(1);
  expect(r.stars).toBeGreaterThanOrEqual(1);
  expect(cooks.flatMap((c) => c.errors)).toEqual([]);
});
