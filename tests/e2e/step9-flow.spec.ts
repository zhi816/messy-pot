import { expect, test } from '@playwright/test';
import { levelById } from '../../src/shared/levels/index.ts';
import { Terrain } from '../../src/shared/levels/terrain.ts';
import { cookTicks } from '../../src/shared/sim/cooking.ts';
import { Cook, closeAll, gather, startLevel } from './cook.ts';

test.afterEach(closeAll);

/**
 * 0.1.5.2 第 9 步準備：完整流程真瀏覽器走一遍。
 * 兩個人加入同一房 → 開始 5-1 → 房主走路拿馬鈴薯切好炸好、空手直接點餐檯補 3 份 →
 * 兩人一起做完這一局 → 結算按下一關進 5-2 → 暫停回選關（座位保留）→
 * 再開 5-6 看雙畫面鏡頭（上方讓 12px、右邊多留推離時間牌）667×325／844×390 截圖。
 * 暱稱一律「測試」，截圖不帶房間代碼。
 */
test('兩人：加入→開始→走路補菜→下一關→回選關→5-6 鏡頭', async ({ browser }) => {
  const host = await Cook.open(
    await browser.newContext({ viewport: { width: 667, height: 325 }, deviceScaleFactor: 1 }),
    '測試',
    0,
  );
  const guest = await Cook.open(
    await browser.newContext({ viewport: { width: 844, height: 390 }, deviceScaleFactor: 1 }),
    '測試',
    1,
  );
  const cooks = [host, guest];
  const level = levelById('5-1')!;
  const map = new Terrain(level).map;
  const find = (kind: string, item?: string, slot?: string) =>
    map.stations.find((s) => s.kind === kind && (!item || s.item === item) && (!slot || s.slot === slot))!.id;
  const hold = () => (host.entity(`c${host.me}`) as { h?: { t: string; p?: string } } | undefined)?.h;
  const pos = () => {
    const e = host.entity(`c${host.me}`) as { x?: number; y?: number } | undefined;
    return e?.x !== undefined && e?.y !== undefined ? `${e.x},${e.y}` : '';
  };

  // 加入＋開始
  await gather(cooks, '5-1');
  await startLevel(cooks);
  await host.page.waitForTimeout(1200);
  await host.shot('step9-flow-5-1-start-667x325');
  await guest.shot('step9-flow-5-1-start-844x390');

  // 走路：點馬鈴薯箱，位置真的變了、手上拿到馬鈴薯
  const before = pos();
  await host.tap(find('box', 'potato'));
  await expect.poll(() => hold()?.p, { timeout: 20_000 }).toBe('potato');
  expect(pos()).not.toBe(before);

  // 補菜：切 → 炸 → 空手直接點餐檯補 3 份（問題 60 的路徑再走一次）
  const board = find('board');
  await host.tap(board);
  await expect.poll(() => hold(), { timeout: 20_000 }).toBeUndefined();
  await expect
    .poll(
      () => {
        const st = host.entity(board) as { i?: { p?: string }; w?: unknown } | undefined;
        return st?.i?.p === 'potato+' && !st.w;
      },
      { timeout: 30_000 },
    )
    .toBe(true);
  await host.tap(board);
  await expect.poll(() => hold()?.p, { timeout: 20_000 }).toBe('potato+');
  const fryer = find('stove', 'fry');
  await host.tap(fryer);
  await expect.poll(() => hold(), { timeout: 20_000 }).toBeUndefined();
  await expect
    .poll(
      () => {
        const st = host.entity(fryer) as { cook?: { k?: number } } | undefined;
        return st?.cook?.k !== undefined && host.tick - st.cook.k >= cookTicks('fry');
      },
      { timeout: 60_000 },
    )
    .toBe(true);
  await host.tap(fryer);
  await expect.poll(() => hold()?.t, { timeout: 20_000 }).toBe('food');
  const slotA = find('buffet', undefined, 'a');
  const stockBefore = host.buffetStocks().find((b) => b.id === slotA)?.stock ?? 0;
  await host.tap(slotA);
  await expect
    .poll(() => host.buffetStocks().find((b) => b.id === slotA)?.stock, { timeout: 20_000 })
    .toBe(Math.min(5, stockBefore + 3));
  await expect.poll(() => hold(), { timeout: 20_000 }).toBeUndefined();
  await host.page.waitForTimeout(600);
  await host.shot('step9-flow-5-1-refill-667x325');

  // 兩人一起做完這一局 → 結算 → 下一關 5-2
  await Promise.all(cooks.map((c) => c.cookUntil()));
  await host.phase('result');
  await guest.phase('result');
  await host.page.waitForTimeout(2000);
  await host.shot('step9-flow-5-1-result-667x325');
  await guest.shot('step9-flow-5-1-result-844x390');
  await host.button('下一關').tap();
  await expect.poll(() => host.room?.level).toBe('5-2');
  await expect.poll(() => guest.room?.level).toBe('5-2');
  for (const c of cooks) await c.button(/^看好了/).tap({ timeout: 40_000 });
  for (const c of cooks) await c.phase('playing', 40_000);
  await host.page.waitForTimeout(1000);
  await host.shot('step9-flow-5-2-next-667x325');
  await guest.shot('step9-flow-5-2-next-844x390');

  // 暫停回選關：座位保留
  await guest.button('暫停').tap();
  await expect.poll(() => host.room?.pause?.why).toBe('user');
  await guest.button('回選關').tap();
  await expect(guest.page.getByText('結束這一關，回去選關？')).toBeVisible();
  await guest.button('回選關').tap();
  await host.phase('lobby');
  await guest.phase('lobby');
  expect(host.room?.seats).toHaveLength(2);

  // 再開 5-6：雙畫面鏡頭上方讓 12px、右邊多留，工作站不被時間牌蓋、門墊不被食譜欄蓋
  await guest.button('準備').tap();
  const def56 = levelById('5-6')!;
  await host.button(new RegExp(`^${def56.name}，`)).tap();
  await expect.poll(() => host.room?.level).toBe('5-6');
  await startLevel(cooks);
  await host.page.waitForTimeout(1500);
  await host.shot('step9-flow-5-6-camera-667x325');
  await guest.shot('step9-flow-5-6-camera-844x390');
  expect([...host.errors, ...guest.errors]).toEqual([]);
});
