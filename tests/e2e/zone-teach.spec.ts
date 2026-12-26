import { mkdirSync } from 'node:fs';
import { expect, test } from '@playwright/test';
import { Cook, closeAll, gather } from './cook.ts';

/**
 * 試玩問題 53：雙畫面關 4-5、4-6 開局要教換區。
 * 今日菜單先講「點門墊換區」，開工後提示「點門墊去廚房，兩區換著做」。
 * 畫面在 test-results/shots/zone-teach/，檔名帶 53、關卡和尺寸。
 */
test.afterEach(closeAll);

for (const level of ['4-5', '4-6'] as const) {
  for (const [width, height] of [
    [852, 393],
    [667, 325],
  ] as const) {
    test(`問題 53：${level} 開局提示點門墊換區 ${width}x${height}`, async ({ browser }) => {
      const context = await browser.newContext({ viewport: { width, height } });
      const me = await Cook.open(context, '甲', 11);
      const dir = 'test-results/shots/zone-teach';
      mkdirSync(dir, { recursive: true });
      await gather([me], level);
      await me.button(/^開始/).tap();
      // 今日菜單：還沒按「看好了」之前就要講換區
      await expect(me.button(/^看好了/)).toBeVisible({ timeout: 40_000 });
      await expect(me.page.locator('.today footer')).toContainText('點門墊換區');
      await me.page.screenshot({ path: `${dir}/53-${level}-menu-${width}x${height}.png` });
      await me.button(/^看好了/).tap();
      await me.phase('playing', 40_000);
      const coach = me.page.locator('.coach');
      await expect(coach).toBeVisible({ timeout: 15_000 });
      await expect(coach).toContainText('點門墊去廚房');
      await expect(coach).toContainText('兩區換著做');
      await me.page.waitForTimeout(800);
      await me.page.screenshot({ path: `${dir}/53-${level}-opening-${width}x${height}.png` });
      expect(me.errors).toEqual([]);
    });
  }
}
