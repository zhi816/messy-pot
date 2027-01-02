import { expect, test } from '@playwright/test';
import { levelById } from '../../src/shared/levels/index.ts';
import { Cook, closeAll, gather, startLevel } from './cook.ts';

test.afterEach(closeAll);

test('第一次來的人：開房、朋友從邀請連結進來、玩完一關、看星星、回選關、再開一局', async ({ browser }) => {
  const [a, b] = [await browser.newContext(), await browser.newContext()];
  const host = await Cook.open(a, '小宇');
  const guest = await Cook.open(b, '阿明');

  await host.page.goto('/');
  await expect(host.button('開房間')).toBeVisible();
  await expect(host.page.locator('.boot')).toHaveCount(0);
  await host.page.getByLabel('暱稱').fill('小宇');
  await host.shot('01-home');
  await host.button('開房間').tap();
  await host.phase('lobby');
  const { code } = host.room!;
  expect(code).toMatch(/^[2-9A-HJ-NP-Z]{4}$/);
  await expect(host.page).toHaveURL(new RegExp(`/r/${code}(#|$)`));

  await guest.page.goto(`/r/${code}`);
  await guest.page.getByLabel('暱稱').fill('阿明');
  await guest.shot('02-invited');
  await guest.button(`加入房間 ${code}`).tap();
  await guest.phase('lobby');
  await expect.poll(() => host.room!.seats.map((s) => s.name)).toEqual(['小宇', '阿明']);

  await guest.button('換造型').tap();
  await guest.shot('03-look');
  await guest
    .button(/好了|完成|回/)
    .first()
    .tap();
  await guest.button('準備').tap();
  await expect.poll(() => host.room!.seats[1]!.ready).toBe(true);
  await host.page.waitForTimeout(1200);
  await host.shot('04-lobby');

  await host.button(/^開始/).tap();
  // 今日菜單：朋友先看好了，房主還沒按就不會開始
  await guest.button(/^看好了/).tap();
  await expect(host.page.getByRole('heading', { name: '今日菜單' })).toBeVisible();
  await host.page.waitForTimeout(8000);
  expect(host.room!.phase).toBe('loading');
  await host.shot('05-menu');
  await host.button(/^看好了/).tap();
  for (const c of [host, guest]) await c.phase('playing', 40_000);
  await host.shot('05-start');
  const cooking = Promise.all([host.cookUntil(), guest.cookUntil()]);
  await host.page.waitForTimeout(45_000);
  await host.shot('06-playing');
  await cooking;

  await host.phase('result');
  await host.page.waitForTimeout(2500);
  await host.shot('07-result');
  await guest.shot('08-result-guest');
  const result = host.room!.result!;
  console.log('1-1', result.score, result.marks, result.stars, host.taps, guest.taps);
  expect(result.stars).toBeGreaterThanOrEqual(1);
  await expect(host.page.getByRole('img', { name: `${result.stars} 顆星` })).toBeVisible();
  await expect.poll(() => host.room!.result!.save).toBe('saved');

  await host.button('回選關').tap();
  await host.phase('lobby');
  await guest.phase('lobby');
  await expect.poll(() => host.room!.unlocked).toContain('1-2');
  await host.shot('09-back');
  await host.button(/^麵攤開張/).tap();
  await expect.poll(() => guest.room!.level).toBe('1-2');
  await startLevel([host, guest]);
  await host.cookUntil(() => host.events.some((e) => e.e === 'serve'));

  expect([...host.errors, ...guest.errors]).toEqual([]);
});

test.describe('每一關', () => {
  const levels = (process.env.E2E_LEVELS ?? '').split(',').filter(Boolean);
  for (const [i, level] of levels.entries()) {
    test(`兩人玩完 ${level}`, async ({ browser }) => {
      // 一局多長看關卡資料，另外留時間給開房、載入和看結果
      test.setTimeout((levelById(level)!.seconds + 5 * 60) * 1000);
      const cooks = [
        await Cook.open(await browser.newContext(), '小宇', (i * 2) % 24),
        await Cook.open(await browser.newContext(), '阿明', (i * 2 + 1) % 24),
      ];
      await gather(cooks, level);
      await startLevel(cooks);
      const done = Promise.all(cooks.map((c) => c.cookUntil()));
      await cooks[0]!.page.waitForTimeout(50_000);
      await cooks[0]!.shot(`level-${level}-mid`);
      await done;
      await cooks[0]!.page.waitForTimeout(2500);
      await cooks[0]!.shot(`level-${level}-result`);
      const r = cooks[0]!.room!.result!;
      console.log(level, `${r.score}分 ${r.stars}★ 門檻${r.marks} 送出${r.served} 走掉${r.missed}`);
      expect(r.stars).toBeGreaterThanOrEqual(1);
      expect(cooks.flatMap((c) => c.errors)).toEqual([]);
    });
  }
});
