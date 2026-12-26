import { expect, test } from '@playwright/test';
import { lookFor } from '../../src/shared/look.ts';
import { Cook, closeAll } from './cook.ts';
import { PLAYERS } from './players.mjs';

test.afterEach(closeAll);

/** 0.1.3 存在手機裡的樣子：自己搭配的小廚師（who = 0），更早的沒有角色這一欄 */
const OLD = { skin: 2, face: 1, hair: 3, hairColor: 0, hat: 4, hatColor: 1, apron: 5, extra: 1 };

const sizes = [
  { width: 844, height: 390 },
  { width: 667, height: 325 },
] as const;

test('舊存檔從首頁、房間連結（邀請的也是這個網址）進來，整局都是同一個新角色（問題 29）', async ({
  browser,
}) => {
  const players = [
    { ...PLAYERS[20]!, name: '甲', look: { ...OLD, who: 0 } },
    { ...PLAYERS[21]!, name: '乙', look: OLD },
  ];
  const cooks: Cook[] = [];
  for (const [i, profile] of players.entries()) {
    const context = await browser.newContext({ viewport: sizes[i]! });
    await context.addInitScript(
      (text) => {
        if (!localStorage.getItem('messy-pot.profile')) localStorage.setItem('messy-pot.profile', text);
      },
      JSON.stringify({ profile, named: true, dirty: true }),
    );
    cooks.push(await Cook.open(context, profile.name));
  }
  const [host, guest] = cooks as [Cook, Cook];
  const want = players.map((p) => lookFor(p.id));
  const saved = (c: Cook) =>
    c.page.evaluate(() => JSON.parse(localStorage.getItem('messy-pot.profile')!).profile.look);
  const seats = () => host.room!.seats.map((s) => s.look);
  const shot = async (name: string) => {
    for (const [i, c] of cooks.entries()) await c.shot(`old-look-${name}-${sizes[i]!.width}`);
  };

  await host.page.goto('/');
  await expect(host.page.locator('.boot')).toHaveCount(0, { timeout: 30_000 });
  expect(await saved(host)).toEqual(want[0]);
  await host.page.waitForTimeout(2500);
  await host.shot('old-look-home-844');

  await host.button('開房間').tap();
  await host.phase('lobby');
  // 邀請連結和自己留著的舊房間連結都是 /r/房號
  await guest.page.goto(`/r/${host.room!.code}`);
  await guest.phase('lobby');
  expect(await saved(guest)).toEqual(want[1]);
  await expect.poll(seats).toEqual(want);
  await host.page.waitForTimeout(3500);
  await shot('lobby');

  await guest.button('準備').tap();
  await host.button(/^開始/).tap();
  for (const c of cooks) await expect(c.button(/^看好了/)).toBeVisible({ timeout: 40_000 });
  await host.page.waitForTimeout(2500);
  await shot('menu');
  for (const c of cooks) await c.button(/^看好了/).tap();
  for (const c of cooks) await c.phase('playing', 40_000);
  await host.page.waitForTimeout(6000);
  await shot('play');

  await Promise.all(cooks.map((c) => c.cookUntil()));
  await host.phase('result', 60_000);
  await host.page.waitForTimeout(3500);
  await shot('result');
  expect(seats()).toEqual(want);
  for (const [i, c] of cooks.entries()) expect(await saved(c)).toEqual(want[i]);
  expect([...host.errors, ...guest.errors]).toEqual([]);
});
