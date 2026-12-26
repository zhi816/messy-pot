import { randomBytes, randomUUID } from 'node:crypto';
import { mkdirSync } from 'node:fs';
import { type BrowserContext, expect, type Page, test } from '@playwright/test';
import { CAST_SIZE } from '../../src/shared/look.ts';
import { closeAll } from './cook.ts';

/**
 * 首頁：原本的功能都在、按得到、不互相蓋住，也不蓋到公仔。
 * 順便拍圖給人審：test-results/shots/home/
 */
test.afterEach(closeAll);

const DIR = 'test-results/shots/home';
const SIZES = [
  [667, 325],
  [844, 390],
  [852, 393],
] as const;

interface Box {
  name: string;
  x: number;
  y: number;
  width: number;
  height: number;
}
const apart = (a: Omit<Box, 'name'>, b: Omit<Box, 'name'>) =>
  a.x >= b.x + b.width || b.x >= a.x + a.width || a.y >= b.y + b.height || b.y >= a.y + a.height;

/** 加到主畫面的教學看過了；線上版本假裝比這一頁新，讓「遊戲更新了」也在畫面上 */
async function visitor(context: BrowserContext): Promise<Page> {
  await context.addInitScript(() => localStorage.setItem('messy-pot.home-screen', '1'));
  await context.route('**/version.json', (route) => route.fulfill({ json: { version: '9.9.9' } }));
  return context.newPage();
}

async function open(page: Page, path = '/'): Promise<void> {
  await page.goto(path);
  await expect(page.locator('.boot')).toHaveCount(0, { timeout: 30_000 });
  // 假裝從別的 App 切回來，馬上問一次線上版本
  await page.evaluate(() => document.dispatchEvent(new Event('visibilitychange')));
  await expect(page.getByRole('button', { name: /遊戲更新了/ })).toBeVisible();
}

/** 畫面上每一塊看得到的東西 */
const pieces = (page: Page) =>
  page.evaluate(() =>
    ['.corner .btn', '.logo', '.ticket', '.version', '.side > .update .btn'].flatMap((name) =>
      [...document.querySelectorAll(`main.home ${name}`)].map((el, i) => {
        const { x, y, width, height } = el.getBoundingClientRect();
        return { name: `${name} ${i}`, x, y, width, height };
      }),
    ),
  );

/** 只看 3D 畫面，兩張不一樣的地方就是公仔（背景不會動）。回傳包住公仔的框 */
async function figure(page: Page, shots: Buffer[]): Promise<Omit<Box, 'name'>> {
  const urls = shots.map((png) => `data:image/png;base64,${png.toString('base64')}`);
  return page.evaluate(async (all) => {
    const read = async (url: string) => {
      const image = new Image();
      image.src = url;
      await image.decode();
      const { width, height } = image;
      const at = Object.assign(document.createElement('canvas'), { width, height }).getContext('2d')!;
      at.drawImage(image, 0, 0);
      return at.getImageData(0, 0, width, height);
    };
    const [first, ...rest] = await Promise.all(all.map(read));
    const { width, height } = first!;
    let [l, t, r, b] = [width, height, 0, 0];
    for (const other of rest) {
      for (let i = 0; i < first!.data.length; i += 4) {
        // 影子和繪圖雜訊差得少，公仔本身差得多
        const gap = Math.max(...[0, 1, 2].map((c) => Math.abs(first!.data[i + c]! - other.data[i + c]!)));
        if (gap < 60) continue;
        const [x, y] = [(i / 4) % width, Math.floor(i / 4 / width)];
        [l, t, r, b] = [Math.min(l, x), Math.min(t, y), Math.max(r, x + 1), Math.max(b, y + 1)];
      }
    }
    return { x: l, y: t, width: r - l, height: b - t };
  }, urls);
}

for (const [width, height] of SIZES) {
  test(`首頁 ${width}×${height}：按得到、不互相蓋住，八個角色都沒被擋到`, async ({ browser }) => {
    mkdirSync(DIR, { recursive: true });
    const alone: Buffer[] = [];
    let page!: Page;
    for (let who = 1; who <= CAST_SIZE; who++) {
      const context = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: 1 });
      // 每次都是全新的訪客，不和別的測試共用玩家
      const key = randomBytes(32).toString('base64url');
      const profile = { id: randomUUID(), key, name: '小宇', look: { who } };
      await context.addInitScript(
        (text) => localStorage.setItem('messy-pot.profile', text),
        JSON.stringify({ profile, named: true, dirty: true }),
      );
      page = await visitor(context);
      await open(page);
      await page.waitForTimeout(1500);
      await page.screenshot({ path: `${DIR}/home_${who}_${width}x${height}.png` });
      alone.push(await page.screenshot({ style: '.ui, .ui * { visibility: hidden !important; }' }));
      if (who < CAST_SIZE) await context.close();
    }
    const doll = await figure(page, alone);
    expect(doll.height, `公仔是主角，至少佔畫面高度的七成：${JSON.stringify(doll)}`).toBeGreaterThan(
      height * 0.7,
    );
    for (const [at, path] of [
      ['首頁', '/'],
      ['邀請', '/r/ABCD'],
    ] as const) {
      // 取過名字的人點邀請連結會直接進房，第一次來的人才會看到邀請頁
      if (path !== '/') page = await visitor(await browser.newContext({ viewport: { width, height } }));
      await open(page, path);
      await page.waitForTimeout(500);
      await page.screenshot({ path: `${DIR}/${path === '/' ? 'update' : 'invite'}_${width}x${height}.png` });
      const all = await pieces(page);
      expect(all, at).toHaveLength(8);
      for (const [i, a] of all.entries()) {
        expect(apart(a, doll), `${at}：${a.name} 不蓋公仔 ${JSON.stringify({ a, doll })}`).toBe(true);
        expect(
          a.x >= 0 && a.y >= -1 && a.x + a.width <= width && a.y + a.height <= height + 1,
          `${at}：${a.name} 在畫面裡`,
        ).toBe(true);
        for (const b of all.slice(i + 1)) {
          // 店名本來就疊在單子的上緣
          if (a.name.startsWith('.logo') && b.name.startsWith('.ticket')) continue;
          expect(apart(a, b), `${at}：${a.name} 不碰 ${b.name} ${JSON.stringify({ a, b })}`).toBe(true);
        }
      }
      // 手指按得到：每個按鈕和輸入框至少 44 px
      for (const el of await page.locator('main.home button, main.home input').all()) {
        const box = (await el.boundingBox())!;
        const name = await el.evaluate((e) => e.getAttribute('aria-label') ?? e.textContent);
        expect(
          Math.min(box.width, box.height),
          `${at}：${name} ${JSON.stringify(box)}`,
        ).toBeGreaterThanOrEqual(43.9);
      }
    }
  });
}

test('首頁原本的功能都在：ID、音樂、聲音、換造型、版本、暱稱、開房間、房號、邀請', async ({ browser }) => {
  const context = await browser.newContext({ viewport: { width: 667, height: 325 } });
  const page = await visitor(context);
  await open(page);
  const button = (name: string | RegExp) => page.getByRole('button', { name });

  await expect(button(/音樂/)).toBeVisible();
  for (const name of [/取個 ID/, '聲音', /看更新內容/]) {
    await button(name).tap();
    await expect(page.locator('.dialog')).toBeVisible();
    await page.locator('.dialog button').first().press('Escape');
    await expect(page.locator('.dialog')).toHaveCount(0);
  }
  await button('換造型').tap();
  await expect(page.getByRole('group', { name: '角色' }).getByRole('button')).toHaveCount(CAST_SIZE);
  await button('好了').tap();

  // 房號：打一碼亮一格，打滿才能按
  const code = page.getByLabel('房間代碼');
  await code.fill('k7');
  await expect(page.locator('.cells i')).toHaveText(['K', '7', '房', '號']);
  await expect(button('加入')).toBeDisabled();

  await page.getByLabel('暱稱').fill('小宇');
  await page.getByLabel('暱稱').press('Enter');
  await button('開房間').tap();
  await expect(page.locator('main.lobby')).toBeVisible({ timeout: 30_000 });
  const room = new URL(page.url()).pathname.split('/').pop()!;

  // 朋友：打房號按 Enter 進同一間
  const friend = await visitor(await browser.newContext({ viewport: { width: 667, height: 325 } }));
  await open(friend);
  await friend.getByLabel('房間代碼').fill(room.toLowerCase());
  await friend.getByLabel('房間代碼').press('Enter');
  await expect(friend.locator('main.lobby')).toBeVisible({ timeout: 30_000 });
  expect(new URL(friend.url()).pathname).toBe(`/r/${room}`);

  // 邀請連結：可以加入，也可以回首頁
  const guest = await visitor(await browser.newContext({ viewport: { width: 667, height: 325 } }));
  await open(guest, `/r/${room}`);
  await expect(guest.getByText('朋友找你一起煮')).toBeVisible();
  await expect(guest.getByRole('button', { name: `加入房間 ${room}` })).toBeVisible();
  await guest.getByRole('button', { name: '不進這間，回首頁' }).tap();
  await expect(guest.getByRole('button', { name: '開房間' })).toBeVisible();
  expect(new URL(guest.url()).pathname).toBe('/');
});

test('房號：最多四個字，看到什麼就加入什麼；貼上房號、邀請網址都能用', async ({ browser }) => {
  const context = await browser.newContext({ viewport: { width: 667, height: 325 } });
  const page = await visitor(context);
  await open(page);
  const code = page.getByLabel('房間代碼');
  const cells = page.locator('.cells i');
  const join = page.getByRole('button', { name: '加入', exact: true });

  // 多打一個字：還是四碼、按得下去；倒退一次就少一碼，沒有藏起來的字
  await code.pressSequentially('k7m4x');
  await expect(cells).toHaveText(['K', '7', 'M', '4']);
  await expect(join).toBeEnabled();
  await code.press('Backspace');
  await expect(cells).toHaveText(['K', '7', 'M', '號']);
  await expect(join).toBeDisabled();

  // 貼上（insertText 和貼上一樣，會受輸入框的字數上限影響）
  const { origin } = new URL(page.url());
  for (const pasted of ['K7M4', 'K7-M4', ' k7 m4 ', 'k 7 - m 4\n', `來玩一鍋亂 ${origin}/r/K7M4?x=1`]) {
    await code.fill('');
    await page.keyboard.insertText(pasted);
    await expect(cells, pasted).toHaveText(['K', '7', 'M', '4']);
    await expect(join, pasted).toBeEnabled();
  }
  // 別的網址不能剩下 HTTP 四個字，變成一間不存在的房
  await code.fill('');
  await page.keyboard.insertText('https://example.com/');
  await expect(join).toBeDisabled();

  // 手機的中文鍵盤會先組字：組到一半和選好字，都是四碼、按得下去
  await code.fill('');
  const cdp = await context.newCDPSession(page);
  await cdp.send('Input.imeSetComposition', { text: 'k7m4x', selectionStart: 5, selectionEnd: 5 });
  await expect(cells).toHaveText(['K', '7', 'M', '4']);
  await expect(join).toBeEnabled();
  await cdp.send('Input.insertText', { text: 'k7m4x' });
  await expect(code).toHaveValue('K7M4');
  await expect(join).toBeEnabled();
});

test('進房中：看得到房號和「回首頁」，按了真的回首頁', async ({ browser }) => {
  const page = await visitor(await browser.newContext({ viewport: { width: 667, height: 325 } }));
  // 伺服器一直不回，停在進房中
  await page.routeWebSocket(/.*/, () => {});
  await open(page, '/r/ABCD');
  await page.getByRole('button', { name: '加入房間 ABCD' }).tap();
  await expect(page.getByText('進入房間')).toBeVisible();
  const back = page.getByRole('button', { name: '回首頁' });
  // 黑板上的字是奶油色；白底按鈕的字要是深色
  const light = await back.evaluate((el) =>
    Math.max(...getComputedStyle(el).color.match(/\d+/g)!.slice(0, 3).map(Number)),
  );
  expect(light, '白底按鈕的字夠深').toBeLessThan(128);
  await page.screenshot({ path: `${DIR}/enter_667x325.png` });
  await back.tap();
  await expect(page.getByRole('button', { name: '開房間' })).toBeVisible();
});
