import { expect, test } from '@playwright/test';
import { createScreenLayout, resolveScreen } from '../../src/client/play/model/screens.ts';
import { levelById } from '../../src/shared/levels/index.ts';
import { parseLevel } from '../../src/shared/levels/parse.ts';
import { Cook, closeAll, startLevel } from './cook.ts';
import { NodeChef } from './node-chef.ts';

test.afterEach(closeAll);

/** 只用來拍畫面：四個人照常做菜，場上食物多的時候拍 */
test('拍後期食物', async ({ browser, baseURL }) => {
  test.setTimeout(560_000);
  const id = process.env.SHOT_LEVEL!;
  const level = levelById(id)!;
  const map = parseLevel(level);
  const layout = createScreenLayout(level, map);
  const cooks: Cook[] = [];
  for (const [i, name] of ['小宇', '小芳'].entries()) {
    const context = await browser.newContext();
    // 沒有顯示卡，全速畫會卡到斷線：一秒只畫 5 次
    await context.addInitScript(() => {
      window.requestAnimationFrame = (f) => window.setTimeout(() => f(performance.now()), 200);
      window.cancelAnimationFrame = (n) => window.clearTimeout(n);
    });
    cooks.push(await Cook.open(context, name, i * 2));
  }
  const [host, friend] = cooks as [Cook, Cook];
  const origin = new URL(baseURL!).origin;
  await host.page.goto('/');
  await host.button('開房間').tap();
  await host.phase('lobby');
  const { code } = host.room!;
  await friend.page.goto(`/r/${code}`);
  await friend.phase('lobby');
  const mates = [new NodeChef(code, '阿明', 1, origin), new NodeChef(code, '大頭', 3, origin)];
  await expect.poll(() => host.room!.seats.length, { timeout: 20_000 }).toBe(4);
  await host.button(new RegExp(`^${level.name}，`)).tap();
  await expect.poll(() => host.room!.level, { timeout: 20_000 }).toBe(id);
  const shot = async (c: Cook, name: string) => {
    const data = await c.page.screenshot({ type: 'jpeg', quality: 84, timeout: 120_000 });
    const text = data.toString('base64');
    for (let at = 0; at < text.length; at += 6000)
      console.log(`IMG ${id}_${name} ${text.slice(at, at + 6000)}`);
    console.log('state', name);
  };
  if (id === '4-4') {
    await host.page.waitForTimeout(3000);
    await shot(host, '大廳');
  }
  for (const m of mates) m.net.ready(true);
  await friend.button('準備').tap();
  const menu = (async () => {
    for (let k = 0; k < 200 && host.room!.phase === 'lobby'; k++) await host.page.waitForTimeout(100);
    await host.page.waitForTimeout(1500);
    if (host.room!.phase !== 'playing') await shot(host, '今日菜單');
  })();
  await startLevel(cooks);
  await menu;
  const began = Date.now();
  const all = () => (friend as unknown as { entities: Map<string, unknown> }).entities;
  const zone = (x: number, y: number) => resolveScreen(layout, { x, y }, null);
  const screenOf = (c: Cook) => {
    const w = c.entity(`c${c.me}`) as { x: number; y: number } | undefined;
    return w ? zone(w.x / 256, w.y / 256) : 0;
  };
  /** 這一區看得到幾樣不同的食物（箱子不算） */
  const richness = (z: number) => {
    const kinds = new Set<string>();
    for (const s of map.stations) {
      if (zone(s.x, s.y) !== z) continue;
      const text = JSON.stringify(all().get(s.id) ?? '');
      for (const m of text.matchAll(/"([a-z-]+[+^&()a-z-]*)"/g))
        if (/[+^(&]|cola|cream|dough|mozz/.test(m[1]!)) kinds.add(m[1]!);
    }
    return kinds;
  };
  let done = false;
  const work = cooks.map((c) => c.cookUntil(() => done, 250));
  let last = 0;
  const best = new Map<number, number>();
  let n = 0;
  while (Date.now() - began < 185_000 && n < 9) {
    await friend.page.waitForTimeout(400);
    if (Date.now() - began < 14_000 || Date.now() - last < 11_000) continue;
    for (const c of cooks) {
      const z = screenOf(c);
      const kinds = richness(z);
      const want = Math.max(2, (best.get(z) ?? 0) - (Date.now() - last) / 12_000);
      if (kinds.size < want) continue;
      best.set(z, Math.max(best.get(z) ?? 0, kinds.size));
      last = Date.now();
      await shot(c, `${++n}區${z}`);
      console.log('state kinds', [...kinds].join(' '));
      break;
    }
  }
  done = true;
  await Promise.all(work);
  for (const m of mates) m.stop();
  console.log('errors', JSON.stringify(cooks.flatMap((c) => c.errors)).slice(0, 2000));
});
