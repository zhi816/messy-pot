import { expect, test } from '@playwright/test';
import { createScreenLayout, nearestDoorMat, resolveScreen } from '../../src/client/play/model/screens.ts';
import { cellOf } from '../../src/shared/grid.ts';
import { levelById } from '../../src/shared/levels/index.ts';
import { parseLevel } from '../../src/shared/levels/parse.ts';
import type { OrderWire, PartyWire } from '../../src/shared/sim/types.ts';
import { Cook, closeAll, startLevel } from './cook.ts';
import { NodeChef } from './node-chef.ts';

test.afterEach(closeAll);

/** 只用來拍畫面：四個人玩一關後期關卡。第一位留在有客人的那區點餐，另外三位照常做菜 */
test('拍後期關卡', async ({ browser, baseURL }) => {
  test.setTimeout(560_000);
  const id = process.env.SHOT_LEVEL!;
  const level = levelById(id)!;
  const map = parseLevel(level);
  const { grid } = map;
  const layout = createScreenLayout(level, map);
  // 有客人的那一區：3-6 是右邊，1-5 是樓下
  const chairs = map.stations.filter((t) => t.kind === 'chair');
  const seen = [0, 1].map((z) => chairs.filter((t) => resolveScreen(layout, { x: t.x, y: t.y }, null) === z).length);
  const front = level.service === 'counter' ? 1 : seen[1]! > seen[0]! ? 1 : 0;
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
  const [waiter, chefView] = cooks as [Cook, Cook];
  const origin = new URL(baseURL!).origin;
  await waiter.page.goto('/');
  await waiter.button('開房間').tap();
  await waiter.phase('lobby');
  const { code } = waiter.room!;
  await chefView.page.goto(`/r/${code}`);
  await chefView.phase('lobby');
  const mates = [new NodeChef(code, '阿明', 1, origin), new NodeChef(code, '大頭', 3, origin)];
  await expect.poll(() => waiter.room!.seats.length, { timeout: 20_000 }).toBe(4);
  await waiter.button(new RegExp(`^${level.name}，`)).tap();
  await expect.poll(() => waiter.room!.level, { timeout: 20_000 }).toBe(id);
  for (const m of mates) m.net.ready(true);
  await chefView.button('準備').tap();
  await startLevel(cooks);
  const began = Date.now();
  const all = () => (waiter as unknown as { entities: Map<string, unknown> }).entities;
  const orders = () => [...all()].filter(([k]) => /^o\d/.test(k)).map(([, v]) => v as OrderWire);
  const party = () => [...all()].find(([k]) => /^t\d/.test(k))?.[1] as PartyWire | undefined;
  const spot = (c: Cook, of = c.me) => {
    const w = c.entity(`c${of}`) as { x: number; y: number } | undefined;
    return w && { x: w.x / 256, y: w.y / 256 };
  };
  const zoneOf = (seat: number) => {
    const at = spot(waiter, seat);
    return at ? resolveScreen(layout, at, null) : front;
  };
  const screens = new Map<Cook, number>();
  const screenOf = (c: Cook) => {
    const at = spot(c);
    if (at) screens.set(c, resolveScreen(layout, at, screens.get(c)));
    return screens.get(c) ?? 0;
  };
  const shot = async (c: Cook, name: string) => {
    const data = await c.page.screenshot({ type: 'jpeg', quality: 82, timeout: 120_000 });
    const text = data.toString('base64');
    for (let at = 0; at < text.length; at += 6000)
      console.log(`IMG ${id}_${name} ${text.slice(at, at + 6000)}`);
    const on = waiter.room!.seats.filter((x) => x.on).length;
    const o = orders().map((w) => `${w.party ?? '-'}:${w.ask ? '!' : JSON.stringify(w.r ?? '')}`);
    console.log(
      'state',
      name,
      Math.round((Date.now() - began) / 1000),
      o.join(' '),
      JSON.stringify(party() ?? null),
      `在線${on}`,
    );
  };
  const goto = async (c: Cook, x: number, y: number) => {
    await c.tapCell(y * grid.w + x);
    for (let t = 0; t < 5000; t += 150) {
      const p = spot(c);
      if (p && Math.abs(p.x - x) + Math.abs(p.y - y) < 0.2) return;
      await c.page.waitForTimeout(150);
    }
  };
  const home = level.zones![front]!.cell;
  const toFront = async () => {
    for (let k = 0; k < 6 && screenOf(waiter) !== front; k++) {
      const p = spot(waiter)!;
      const mat = nearestDoorMat(layout, cellOf(grid, Math.round(p.x), Math.round(p.y)));
      if (mat !== null) await waiter.tapCell(mat);
      await waiter.page.waitForTimeout(1200);
    }
    await goto(waiter, home[0], home[1]);
  };
  await waiter.page.waitForTimeout(1500);
  await toFront();

  let done = false;
  const work = [chefView].map((c) => c.cookUntil(() => done, 250));
  // 廚房那區：四個人都散開做事的時候拍，最多三張
  const kitchen = (async () => {
    for (let n = 0; n < 3 && !done; ) {
      await chefView.page.waitForTimeout(700);
      if (Date.now() - began < 25_000 * (n + 1) || screenOf(chefView) === front) continue;
      const near = waiter.room!.seats.filter((x) => zoneOf(x.i) !== front).length;
      if (near < 2 && Date.now() - began < 25_000 * (n + 1) + 12_000) continue;
      await shot(chefView, `廚房${++n}`);
    }
  })();
  const took = new Set<string>();
  const once = async (name: string, ok: boolean) => {
    if (!ok || took.has(name)) return;
    took.add(name);
    await shot(waiter, name);
  };
  // 自助餐的客人拿到菜就走，整桌同時在的時間很短：另外盯著，最後一位進門就連拍
  const crowd = (async () => {
    if (level.service !== 'buffet' || !level.party) return;
    while (!done && !party()?.in) await waiter.page.waitForTimeout(60);
    for (let n = 1; n <= 6 && !done; n++) {
      if (n === 1) while (orders().filter((o) => o.party !== undefined).length < level.party[0]!.size - 1 && !done) await waiter.page.waitForTimeout(60);
      await shot(waiter, `整桌${n}`);
    }
  })();
  const limit = ((level.party?.[0]?.atSec ?? 60) + 150) * 1000;
  let said = 0;
  let tapped = 0;
  let full = 0;
  while (Date.now() - began < limit) {
    const list = orders();
    const p = party();
    const mine = list.filter((o) => o.party !== undefined);
    if (Date.now() - said > 5000) {
      said = Date.now();
      console.log('tick', Math.round((said - began) / 1000), JSON.stringify(p ?? null), list.length, mine.length, mine.filter((o) => o.ask).length);
    }
    if (level.party) {
      const size = level.party[0]!.size;
      await once('預告', !!p && p.in === 0);
      await once('進門', !!p && p.in >= Math.ceil(size / 2));
      await once('坐滿還沒點', mine.length >= size && mine.every((o) => o.ask));
      if (mine.length >= size && mine.every((o) => !o.ask)) {
        full++;
        if (full === 1) await shot(waiter, '坐滿1');
        if (full === 1) await waiter.page.waitForTimeout(500);
        if (full === 2) await shot(waiter, '坐滿2');
      }
      if (full > 2 && mine.length < size) break;
    } else {
      const batch = list.some((o) => new Set(o.r).size === 1 && o.r.length >= 4);
      await once('一批1', batch && list.length >= 2);
      await once('一批2', batch && list.length >= 4);
      await once('排滿', list.length >= 5);
      if (took.size >= 3) break;
    }
    const wait = list.find((o) => o.ask && o.at);
    // 整桌都坐下前先不點他們，才拍得到整桌的「!」
    const seated = mine.length >= (level.party?.[0]?.size ?? 0);
    if (wait && (wait.party === undefined || seated) && Date.now() - tapped > 1300) {
      tapped = Date.now();
      await waiter.tap(wait.at!);
    }
    if (screenOf(waiter) !== front) await toFront();
    await waiter.page.waitForTimeout(120);
  }
  await shot(waiter, '最後');
  done = true;
  await Promise.all([...work, kitchen, crowd]);
  for (const m of mates) m.stop();
  console.log('errors', JSON.stringify(cooks.flatMap((c) => c.errors)).slice(0, 2000));
});
