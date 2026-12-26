import { mkdirSync } from 'node:fs';
import { expect, type Page, test } from '@playwright/test';
import { levelById } from '../../src/shared/levels/index.ts';
import { Cook, closeAll } from './cook.ts';

/**
 * 進關只能看到載入畫面或新店面，不能閃舊店面（問題 32）。
 * 把店面檔案故意拖慢、故意弄壞，每一個畫格記下廚房畫的是哪間店。
 */
const SHOP_FILES = /\/(4-1-lite|1-5-lite|tables-lite|dining-lite|guests-lite|tools)-[\w-]+\.glb/;
const SHOTS = 'test-results/shop-load';

/** 露出來的廚房畫格畫的是哪間店；蓋著的畫格另外數 */
const watch = (page: Page) =>
  page.addInitScript(() => {
    const seen = { shown: [] as string[], covered: 0 };
    (window as unknown as { seen: typeof seen }).seen = seen;
    const tick = () => {
      const stage = document.getElementById('stage');
      if (stage?.dataset.scene === 'kitchen') {
        if (stage.classList.contains('dressing')) seen.covered++;
        else seen.shown.push(stage.dataset.shop ?? '?');
      }
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  });

/** 讀出目前記到的畫格並清掉 */
const take = (page: Page) =>
  page.evaluate(() => {
    const { seen } = window as unknown as { seen: { shown: string[]; covered: number } };
    const out = { shown: [...new Set(seen.shown)], covered: seen.covered };
    seen.shown.length = 0;
    seen.covered = 0;
    return out;
  });

const delay = (page: Page, ms: number) =>
  page.route(SHOP_FILES, async (route) => {
    await new Promise((done) => setTimeout(done, ms));
    await route.continue().catch(() => {});
  });

const shoot = async (page: Page, name: string) => {
  mkdirSync(SHOTS, { recursive: true });
  const size = page.viewportSize()!;
  for (const [width, height] of [
    [667, 325],
    [844, 390],
  ] as const) {
    await page.setViewportSize({ width, height });
    await page.waitForTimeout(400);
    await page.screenshot({ path: `${SHOTS}/${name}-${width}.png` });
  }
  await page.setViewportSize(size);
};

const pickLevel = async (host: Cook, id: string) => {
  await host.button(new RegExp(`^${levelById(id)!.name}，`)).tap();
  await expect.poll(() => host.room!.level).toBe(id);
};

/** 一個房間、兩個人，還沒選關 */
async function room(browser: import('@playwright/test').Browser, count = 2): Promise<Cook[]> {
  const cooks: Cook[] = [];
  for (let n = 0; n < count; n++) {
    cooks.push(await Cook.open(await browser.newContext(), `廚師${n}`, n));
    await watch(cooks[n]!.page);
  }
  const [host, ...guests] = cooks as [Cook, ...Cook[]];
  await host.page.goto('/');
  await host.button('開房間').tap();
  await host.phase('lobby');
  for (const g of guests) {
    await g.page.goto(`/r/${host.room!.code}`);
    await g.phase('lobby');
  }
  return cooks;
}

const covered = (page: Page) => expect(page.locator('#stage')).toHaveClass(/dressing/);
const uncovered = (page: Page) => expect(page.locator('#stage')).not.toHaveClass(/dressing/);

test.afterEach(closeAll);

test('店面下載很慢：只看到載入畫面，載好才露出新店面；中途重整也一樣', async ({ browser }) => {
  const [host, guest] = (await room(browser)) as [Cook, Cook];
  await delay(guest.page, 6000);
  await pickLevel(host, '4-1');
  // 自己還沒載好不能按
  await expect(guest.button('準備中')).toBeDisabled();
  await host.button(/^開始/).tap();
  await host.phase('loading');
  await expect(guest.page.locator('main.tip')).toBeVisible();
  await covered(guest.page);
  await shoot(guest.page, '1-slow-loading');
  await host.button(/^看好了/).tap();
  // 慢的人載好才看得到菜單；大家都按了才開工
  await guest.button(/^看好了/).tap({ timeout: 40_000 });
  for (const c of [host, guest]) await c.phase('playing', 40_000);
  for (const c of [host, guest]) {
    await uncovered(c.page);
    const seen = await take(c.page);
    expect(seen.shown).toEqual(['4-1']);
  }
  await shoot(guest.page, '2-slow-ready');

  await guest.page.reload();
  await expect(guest.page.locator('main.tip')).toBeVisible();
  await covered(guest.page);
  const before = host.tick;
  await uncovered(guest.page);
  await guest.page.waitForTimeout(500);
  const seen = await take(guest.page);
  expect(seen.shown).toEqual(['4-1']);
  expect(seen.covered).toBeGreaterThan(0);
  // 房間的時間沒有因為他在載入而停
  expect(host.tick).toBeGreaterThan(before);
  expect([...host.errors, ...guest.errors.filter((e) => !/Failed to load|net::/.test(e))]).toEqual([]);
});

test('店面下載失敗：停在「再試一次」，不退回舊店面', async ({ browser }) => {
  const [host, guest] = (await room(browser)) as [Cook, Cook];
  await guest.page.route(SHOP_FILES, (route) => route.abort());
  await pickLevel(host, '4-1');
  // 自動重試兩次以後才給按鈕
  await expect(guest.button(/再試一次/)).toBeVisible({ timeout: 20_000 });
  await host.button(/^開始/).tap();
  await host.phase('loading');
  await expect(guest.page.getByText('畫面沒載完')).toBeVisible();
  await guest.page.waitForTimeout(1500);
  await covered(guest.page);
  expect((await take(guest.page)).shown).toEqual([]);
  await shoot(guest.page, '3-failed');

  await guest.page.unroute(SHOP_FILES);
  await guest.button('再試一次').tap();
  await expect(guest.button(/^看好了/)).toBeVisible({ timeout: 30_000 });
  await uncovered(guest.page);
  await guest.page.waitForTimeout(500);
  expect((await take(guest.page)).shown).toEqual(['4-1']);
});

test('換關再回來：每一次露出來的都是這一關的店', async ({ browser }) => {
  const [host] = (await room(browser, 1)) as [Cook];
  await delay(host.page, 800);
  // 4-1、1-5 有新店面；1-1 還是舊畫法；最後回到第一間
  for (const [id, shop] of [
    ['4-1', '4-1'],
    ['1-5', '1-5'],
    ['1-1', ''],
    ['4-1', '4-1'],
  ] as const) {
    await pickLevel(host, id);
    // 清掉上一關菜單上記到的畫格
    await take(host.page);
    await host.button(/^開始/).tap();
    await expect(host.button(/^看好了/)).toBeVisible({ timeout: 30_000 });
    await uncovered(host.page);
    await host.page.waitForTimeout(500);
    expect((await take(host.page)).shown, id).toEqual([shop]);
    await host.page.screenshot({ path: `${SHOTS}/4-menu-${id}.png` });
    await host.button('回選關').tap();
    await host.phase('lobby');
  }
  expect(host.errors).toEqual([]);
});
