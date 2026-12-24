import { test } from '@playwright/test';
import { Cook, closeAll, gather, startLevel } from './cook.ts';

test.afterEach(closeAll);

/** 只用來拍畫面：四個人玩 4-1，每隔幾秒拍一張 */
test('拍 4-1', async ({ browser }) => {
  const small = { deviceScaleFactor: 1 };
  const cooks: Cook[] = [];
  for (const [i, name] of ['小宇', '阿明', '小芳', '大頭'].entries())
    cooks.push(await Cook.open(await browser.newContext(i ? small : {}), name, i));
  const host = cooks[0]!;
  host.page.on('console', (m) => console.log('[page]', m.type(), m.text().slice(0, 400)));
  await gather(cooks, '4-1');
  await startLevel(cooks);
  await host.page.waitForTimeout(1500);
  await host.shot('00-start');
  const done = Promise.all(cooks.map((c) => c.cookUntil()));
  const t0 = Date.now();
  let k = 0;
  while (host.room?.phase === 'playing' && Date.now() - t0 < 5 * 60_000) {
    await host.page.waitForTimeout(2500);
    const name = `play-${String(++k).padStart(2, '0')}`;
    await host.shot(name);
    const all = [...(host as unknown as { entities: Map<string, unknown> }).entities.entries()];
    console.log(name, host.tick, JSON.stringify(all.filter(([id]) => !/^[cs]/.test(id))).slice(0, 900));
  }
  await done;
  await host.page.waitForTimeout(3000);
  await host.shot('zz-result');
  console.log('result', JSON.stringify(host.room?.result ?? null).slice(0, 600));
  console.log('errors', JSON.stringify(cooks.flatMap((c) => c.errors)).slice(0, 3000));
});
