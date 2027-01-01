import { expect, type Page, test } from '@playwright/test';

/**
 * 問題 99：第一次打開不能是空白畫面。主程式和樣式表還沒到，就要看得到店名和會動的進度；
 * 下載失敗或等太久，要有說明和「再試一次」；首頁出來後載入畫面要收掉。
 */
const APP = /\/assets\/play-.*\.(js|css)$/;

async function centred(page: Page): Promise<void> {
  const box = (await page.locator('#boot .box').boundingBox())!;
  const view = page.viewportSize()!;
  expect(box.y).toBeGreaterThanOrEqual(0);
  expect(box.y + box.height).toBeLessThanOrEqual(view.height);
  expect(Math.abs(box.y + box.height / 2 - view.height / 2)).toBeLessThan(8);
  expect(Math.abs(box.x + box.width / 2 - view.width / 2)).toBeLessThan(8);
}

for (const [width, height, path] of [
  [667, 325, '/'],
  [844, 390, '/r/ABCD'],
  [390, 844, '/'],
] as const)
  test(`主程式還沒到就看得到載入畫面，到了收掉 ${width}x${height} ${path}`, async ({ page }) => {
    await page.setViewportSize({ width, height });
    let arrive = () => {};
    const held = new Promise<void>((done) => {
      arrive = done;
    });
    await page.route(APP, async (route) => {
      await held;
      await route.continue();
    });
    await page.goto(path, { waitUntil: 'commit' });
    await expect(page.getByRole('heading', { name: '一鍋亂' })).toBeVisible();
    await expect(page.getByText('廚房準備中…')).toBeVisible();
    await expect(page.getByRole('button', { name: '再試一次' })).toBeHidden();
    await expect(page.locator('#boot')).toHaveCSS('background-color', 'rgb(243, 232, 209)');
    await centred(page);
    arrive();
    await expect(page.locator('#boot')).toHaveCount(0);
    await expect(page.locator('#ui button').first()).toBeVisible();
  });

for (const kind of ['js', 'css'] as const)
  test(`${kind} 下載失敗：說明和「再試一次」，按了重新載入就好`, async ({ page }) => {
    await page.setViewportSize({ width: 667, height: 325 });
    let broken = true;
    await page.route(APP, (route) =>
      broken && route.request().url().endsWith(kind) ? route.abort() : route.continue(),
    );
    await page.goto('/');
    await expect(page.getByText('沒有載完')).toBeVisible();
    await expect(page.getByText('改用 Safari 或 Chrome')).toBeVisible();
    await expect(page.getByText('廚房準備中…')).toBeHidden();
    await centred(page);
    broken = false;
    await page.getByRole('button', { name: '再試一次' }).click();
    await expect(page.locator('#boot')).toHaveCount(0);
  });

test('等太久：進度還在動，另外給說明和「再試一次」', async ({ page }) => {
  await page.setViewportSize({ width: 667, height: 325 });
  await page.clock.install();
  await page.route(APP, () => {});
  await page.goto('/', { waitUntil: 'commit' });
  await expect(page.getByText('廚房準備中…')).toBeVisible();
  await page.clock.fastForward(15_000);
  await expect(page.getByText('載入比平常久')).toBeVisible();
  await expect(page.getByText('廚房準備中…')).toBeVisible();
  await centred(page);
});
