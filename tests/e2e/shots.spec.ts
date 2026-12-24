import { test } from '@playwright/test';
import type { Item, StationWire } from '../../src/shared/sim/types.ts';
import { parseLevel } from '../../src/shared/levels/parse.ts';
import { levelById } from '../../src/shared/levels/index.ts';
import { Cook, closeAll, gather, startLevel } from './cook.ts';

test.afterEach(closeAll);

/** 只用來拍畫面：四個人玩 4-1，客人坐滿、有人端著披薩時停下來擺兩種站法 */
test('拍 4-1', async ({ browser }) => {
  const small = { deviceScaleFactor: 0.3 };
  const cooks: Cook[] = [];
  for (const [i, name] of ['小宇', '阿明', '小芳', '大頭'].entries())
    cooks.push(await Cook.open(await browser.newContext(i ? small : {}), name, i));
  const host = cooks[0]!;
  host.page.on('console', (m) => console.log('[page]', m.type(), m.text().slice(0, 400)));
  await gather(cooks, '4-1');
  await startLevel(cooks);
  const shot = async (name: string) => {
    const data = await host.page.screenshot({ type: 'jpeg', quality: 84 });
    const text = data.toString('base64');
    for (let at = 0; at < text.length; at += 6000) console.log(`IMG ${name} ${text.slice(at, at + 6000)}`);
  };
  const map = parseLevel(levelById('4-1')!);
  const { grid } = map;
  const at = (x: number, y: number) => y * grid.w + x;
  const chef = (c: Cook) => c.entity(`c${c.me}`) as { x: number; y: number; h?: Item; j?: string } | undefined;
  const orders = () =>
    [...(host as unknown as { entities: Map<string, unknown> }).entities.keys()].filter((id) => /^o\d/.test(id))
      .length;
  const pizza = (c: Cook) => {
    const h = chef(c)?.h;
    return h?.t === 'plate' && h.c.length > 0 && !h.d;
  };
  const began = Date.now();
  await host.page.waitForTimeout(3000);
  await shot('0-start');
  const stop = () =>
    (cooks.some(pizza) && orders() >= 5 && Date.now() - began > 70_000) || Date.now() - began > 170_000;
  let playing = true;
  let taken = 0;
  const watch = async () => {
    while (playing && taken < 8) {
      if (orders() >= 4) await shot(`play-${taken++}-${orders()}`);
      await host.page.waitForTimeout(5000);
    }
  };
  const watching = watch();
  await Promise.all(cooks.map((c) => c.cookUntil(stop, 200)));
  playing = false;
  await watching;
  await shot('1-stop');
  let carrier = cooks.find(pizza);
  const wire = (id: string) => host.entity(id) as unknown as StationWire | undefined;
  const boards = map.stations.filter((s) => s.kind === 'board').map((s) => s.id);
  const free = (c: Cook) =>
    map.stations.find((s, i) => s.kind === 'counter' && !wire(s.id)?.i && (i + c.me) % 2 === 0)?.id;
  const wait = async (ok: () => boolean, ms = 7000) => {
    for (let t = 0; t < ms && !ok(); t += 120) await host.page.waitForTimeout(120);
  };
  const empty = async (c: Cook) => {
    for (let k = 0; k < 4 && chef(c)?.h; k++) {
      const id = free(c);
      if (id) await c.tap(id);
      await wait(() => !chef(c)?.h, 4000);
    }
  };
  const goto = async (c: Cook, x: number, y: number) => {
    await c.tapCell(at(x, y));
    await wait(() => Math.abs((chef(c)?.x ?? 0) / 256 - x) + Math.abs((chef(c)?.y ?? 0) / 256 - y) < 0.1);
  };
  const others = cooks.filter((c) => c !== carrier);
  for (const c of others) await empty(c);
  if (!carrier) {
    carrier = others.pop()!;
    await carrier.tap(map.stations.find((s) => s.kind === 'plates')!.id);
    await wait(() => !!chef(carrier!)?.h);
  }
  // 小宇（畫面上看得到自己的那位）不一定是切菜的
  const cutter = others.shift()!;
  const tomato = map.stations.find((s) => s.kind === 'box' && s.item === 'tomato')!.id;
  const low = grid.h - 2;
  const chop = async (name: string) => {
    for (let k = 0; k < 3; k++) {
      await empty(cutter);
      if (boards.every((id) => wire(id)?.i)) {
        await cutter.tap(boards[0]!);
        await wait(() => !!chef(cutter)?.h);
        await empty(cutter);
      }
      await cutter.tap(tomato);
      await wait(() => !!chef(cutter)?.h);
      const board = boards.find((id) => !wire(id)?.i) ?? boards[0]!;
      await cutter.tap(board);
      await wait(() => !!chef(cutter)?.j);
      if (!chef(cutter)?.j) continue;
      await host.page.waitForTimeout(900);
      await shot(`${name}-${k}a`);
      await host.page.waitForTimeout(500);
      await shot(`${name}-${k}b`);
      return;
    }
  };
  // 散開：一人端菜到外場，一人切菜，其他兩人在走道兩邊
  await Promise.all([goto(carrier, 6, 2), goto(others[0]!, 8, low - 1), goto(others[1] ?? carrier, 5, low - 2)]);
  await chop('2-spread');
  // 擠在砧板旁
  await Promise.all([goto(carrier, 5, low), goto(others[0]!, 3, low), goto(others[1] ?? carrier, 6, low)]);
  await chop('3-crowd');
  console.log('result', orders(), JSON.stringify(cooks.map(chef)));
  console.log('errors', JSON.stringify(cooks.flatMap((c) => c.errors)).slice(0, 3000));
});
