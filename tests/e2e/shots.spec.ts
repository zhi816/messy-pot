import { test } from '@playwright/test';
import { Cook, closeAll, gather, startLevel } from './cook.ts';

test.afterEach(closeAll);

/** 只用來拍畫面：四個人玩 4-1，每隔幾秒拍一張 */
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
  await host.page.waitForTimeout(1200);
  await shot('00-start');
  const done = Promise.all(cooks.map((c) => c.cookUntil()));
  const has = (test: RegExp) =>
    [...(host as unknown as { entities: Map<string, unknown> }).entities.keys()].filter((id) => test.test(id))
      .length;
  const counts = { full: 0, pay: 0, door: 0, busy: 0 };
  let guests = 0;
  let paid = 0;
  let last = Date.now();
  while (host.room?.phase === 'playing') {
    await host.page.waitForTimeout(150);
    const came = host.events.filter((e) => e.e === 'guest').length;
    const pays = host.events.filter((e) => e.e === 'serve').length;
    const kind =
      pays > paid && counts.pay < 6
        ? 'pay'
        : has(/^o\d/) >= 5 && counts.full < 2
          ? 'full'
          : came > guests && counts.door < 5
            ? 'door'
            : Date.now() - last > 20_000
              ? 'busy'
              : null;
    if (!kind) continue;
    guests = came;
    paid = pays;
    last = Date.now();
    counts[kind]++;
    await shot(`${kind}-${counts[kind]}`);
  }
  await done;
  await host.page.waitForTimeout(3500);
  await shot('zz-result');
  console.log('result', JSON.stringify(host.room?.result ?? null).slice(0, 600));
  console.log('errors', JSON.stringify(cooks.flatMap((c) => c.errors)).slice(0, 3000));
});
