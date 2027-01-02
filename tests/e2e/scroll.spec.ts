import { type Browser, expect, type Locator, type Page, test } from '@playwright/test';
import { levelById } from '../../src/shared/levels/index.ts';
import { Cook, closeAll, startLevel } from './cook.ts';

/**
 * 能捲的清單用真的觸控手勢滑得動，橫拿和「直拿＋直接橫著玩」都要（試玩問題 40）。
 * 這是 Chrome 的手勢模擬；iPhone Safari 的捲動手感、慣性和停住要用真手機確認。
 */
test.afterEach(closeAll);

/** 手指往清單的反方向滑：直的清單往下捲、橫的往右捲。turned：遊戲轉了 90°，手指也跟著轉 */
async function swipe(page: Page, list: Locator, along: 'y' | 'x', turned: boolean): Promise<number> {
  const box = (await list.boundingBox())!;
  const far = 120;
  const move = {
    y: turned ? { xDistance: far, yDistance: 0 } : { xDistance: 0, yDistance: -far },
    x: turned ? { xDistance: 0, yDistance: -far } : { xDistance: -far, yDistance: 0 },
  }[along];
  const cdp = await page.context().newCDPSession(page);
  await cdp.send('Input.synthesizeScrollGesture', {
    x: box.x + box.width / 2,
    y: box.y + box.height / 2,
    gestureSourceType: 'touch',
    speed: 600,
    ...move,
  });
  await cdp.detach();
  // 有慣性：等它停了再量
  await page.waitForTimeout(600);
  return list.evaluate((el, a) => (a === 'y' ? el.scrollTop : el.scrollLeft), along);
}

const overflows = (list: Locator, along: 'y' | 'x') =>
  list.evaluate(
    (el, a) => (a === 'y' ? el.scrollHeight - el.clientHeight : el.scrollWidth - el.clientWidth),
    along,
  );

/** 開一支最小手機的廚師；turned：直著拿、按了「直接橫著玩」 */
async function phone(browser: Browser, turned: boolean, tall = 320): Promise<Cook> {
  const viewport = turned ? { width: tall, height: 568 } : { width: 568, height: tall };
  const context = await browser.newContext({ viewport });
  const cook = await Cook.open(context, '滑清單', 0);
  await cook.page.goto('/');
  if (turned) {
    await cook.page.getByRole('button', { name: '直接橫著玩' }).tap();
    cook.turned = true;
  }
  return cook;
}

/** 清單超出去，手指滑了真的跟著走 */
async function scrolls(page: Page, selector: string, along: 'y' | 'x', turned: boolean): Promise<void> {
  const list = page.locator(selector);
  const more = await overflows(list, along);
  expect(more, `${selector} 沒有超出畫面`).toBeGreaterThan(8);
  await list.evaluate((el) => {
    el.scrollTop = 0;
    el.scrollLeft = 0;
  });
  expect(await swipe(page, list, along, turned), `${selector} 滑不動`).toBeGreaterThan(
    Math.min(more - 2, 50),
  );
}

for (const turned of [false, true]) {
  const how = turned ? '直拿、直接橫著玩' : '橫拿';

  test(`${how}：版本紀錄、選關、說明、底欄的菜都滑得動`, async ({ browser }) => {
    const cook = await phone(browser, turned);
    const { page } = cook;
    await page.locator('.version').tap();
    await scrolls(page, '.notes > ol', 'y', turned);
    await page.goto('/');
    if (turned) await page.getByRole('button', { name: '直接橫著玩' }).tap();

    await cook.button('開房間').tap();
    await cook.phase('lobby');
    const before = cook.room!.level;
    await scrolls(page, '.shelf', 'y', turned);
    // 滑清單不會順手把關卡點下去
    expect(cook.room!.level).toBe(before);

    // 菜最多的那一間
    await page.getByRole('button', { name: '海灣自助餐怎麼玩' }).tap();
    await scrolls(page, '.dialog .recipes', 'y', turned);
    await page.locator('.dialog .shut').tap();

    // 4-6 有六道菜，最小手機整卡縮到最小還是放不下，底欄左右滑（一般尺寸全看得到，問題 52）
    const level = levelById('4-6')!;
    await cook.button(new RegExp(`^${level.name}，`)).tap();
    await expect.poll(() => cook.room!.level).toBe(level.id);
    await startLevel([cook]);
    // 食譜欄自適應後幾乎放得下（溢出約 5px）：放得下就驗全看得到，放不下才驗滑得動
    if ((await overflows(page.locator('.rail-cards'), 'x')) > 8)
      await scrolls(page, '.rail-cards', 'x', turned);
    else await expect(page.locator('.rail-cards > *')).toHaveCount(6);
  });

  test(`${how}：打完一局的結帳單滑得動`, async ({ browser }) => {
    // 一個人打空局的結帳單很短，視窗再矮一點才超出（舊小手機開著 Safari 的網址列就這麼矮）
    const cook = await phone(browser, turned, 240);
    await cook.button('開房間').tap();
    await cook.phase('lobby');
    await startLevel([cook]);
    // 什麼都不做，等時間到
    await cook.phase('result', 6 * 60_000);
    await scrolls(cook.page, '.sheet.scroll', 'y', turned);
    // 左右沒有多出來的東西：結帳單只會上下動
    expect(await overflows(cook.page.locator('.sheet.scroll'), 'x')).toBeLessThanOrEqual(1);
  });
}
