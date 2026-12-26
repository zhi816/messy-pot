import { expect, type Page, test } from '@playwright/test';
import { levelById } from '../../src/shared/levels/index.ts';
import { createScreenLayout } from '../../src/client/play/model/screens.ts';
import type { Terrain } from "../../src/shared/levels/terrain.ts";
import { Cook, closeAll } from './cook.ts';
import { NodeChef } from './node-chef.ts';

/** 只用來拍照給人看，不合進工作分支 */
test.afterEach(closeAll);
const [id, w, h] = (process.env.SHOT ?? '5-1 667 325').split(' ') as [string, string, string];
const [width, height] = [Number(w), Number(h)];
const level = levelById(id)!;

async function shoot(page: Page, name: string): Promise<void> {
  const data = await page.screenshot({ type: 'jpeg', quality: 82, timeout: 120_000 });
  const text = data.toString('base64');
  for (let at = 0; at < text.length; at += 6000) console.log(`IMG ${name} ${text.slice(at, at + 6000)}`);
}

test(`拍 ${id} ${w}x${h}`, async ({ browser, baseURL }) => {
  test.setTimeout(900_000);
  const context = await browser.newContext({ viewport: { width, height } });
  // 沒有顯示卡：一秒只畫 5 次
  await context.addInitScript(() => {
    window.requestAnimationFrame = (f) => window.setTimeout(() => f(performance.now()), 200);
    window.cancelAnimationFrame = (n) => window.clearTimeout(n);
    localStorage.setItem('messy-pot.home-screen', '1');
  });
  const me = await Cook.open(context, '小宇', 5);
  const { page } = me;
  await page.goto('/');
  await me.button('開房間').tap();
  await me.phase('lobby');
  const origin = new URL(baseURL!).origin;
  const mates = ['小芳', '阿明', '大頭'].map((n, i) => new NodeChef(me.room!.code, n, 10 + i, origin, [7, 8, 2][i]!));
  await expect.poll(() => me.room!.seats.length, { timeout: 20_000 }).toBe(4);
  await me.button(new RegExp(`^${level.name}，`)).tap();
  await expect.poll(() => me.room!.level, { timeout: 20_000 }).toBe(id);
  for (const m of mates) m.net.ready(true);
  await me.button(/^開始/).tap({ timeout: 90_000 });
  await me.button(/^看好了/).tap({ timeout: 90_000 });
  await me.phase('playing', 90_000);
  const stage = page.locator('#stage');
  await expect(stage).not.toHaveClass(/dressing/, { timeout: 60_000 });
  console.log('CHECK', id, 'shop', await stage.getAttribute('data-shop'));
  await page.waitForTimeout(1500);
  await shoot(page, '1-start');
  const began = Date.now();
  let done = false;
  const work = me.cookUntil(() => done, 400);
  const at = (s: number) => Date.now() - began > s * 1000;
  const coach = () =>
    page.evaluate(() => {
      const e = document.querySelector<HTMLElement>('.coach');
      return e && Number(getComputedStyle(e).opacity) > 0.9 ? (e.textContent ?? '') : '';
    });
  let said = '';
  let n = 0;
  const seen = new Set<number>();
  try {
    while (!at(110) && me.room!.phase === 'playing') {
      const text = level.teach ? await coach() : '';
      if (text && text !== said && n < 5 && !at(100)) {
        said = text;
        n++;
        console.log('CHECK', id, `提示${n}`, text);
        await shoot(page, `2-hint${n}`);
      }
      for (const s of [30, 60, 95])
        if (at(s) && !seen.has(s)) {
          seen.add(s);
          await shoot(page, `3-t${s}`);
        }
      await page.waitForTimeout(400);
    }
  } finally {
    done = true;
  }
  await work;
  // 兩個畫面的大店：兩邊各拍一張
  const layoutTwo = async (k: number) => {
    const close = page.getByRole('button', { name: /關閉|關掉|✕|×/ });
    if (await close.first().isVisible().catch(() => false)) await close.first().tap().catch(() => {});
    if (id === '4-6' && k === 1) {
      const layout = createScreenLayout(level, (me as unknown as { terrain: Terrain }).terrain.map);
      await me.tapCell(layout.mats.at(-1)!); // 左邊的門墊會點到食譜，走右邊
    } else for (let t = 0; t < 12 && !(await me.walkToZone(k)); t++) await page.waitForTimeout(600);
    await page.waitForTimeout(6000);
    await shoot(page, `4-screen${k + 1}`);
  };
  if (/^(4-[456])$/.test(id)) for (const k of [0, 1]) await layoutTwo(k);
  console.log('CHECK', id, 'errors', JSON.stringify(me.errors), 'score', me.score());
  for (const m of mates) m.stop();
  expect(me.errors).toEqual([]);
});
