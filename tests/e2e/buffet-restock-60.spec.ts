import { expect, test } from '@playwright/test';
import { levelById } from '../../src/shared/levels/index.ts';
import { Terrain } from '../../src/shared/levels/terrain.ts';
import { cookTicks } from '../../src/shared/sim/cooking.ts';
import { Cook, closeAll, gather, startLevel } from './cook.ts';

test.afterEach(closeAll);

/**
 * 問題 60：自助餐補菜不用盤子、一次補 3 份。
 * 代表關 5-1 真瀏覽器實際操作：空手拿煮好的薯條，直接點餐檯那格補進去（0→3），
 * 667×325 與 844×390 各截一張補完的畫面。
 */
test('5-1：空手拿薯條直接點餐檯補 3 份', async ({ browser }) => {
  const level = levelById('5-1')!;
  const map = new Terrain(level).map;
  const find = (kind: string, item?: string, slot?: string) =>
    map.stations.find((s) => s.kind === kind && (!item || s.item === item) && (!slot || s.slot === slot))!.id;
  const cook = await Cook.open(
    await browser.newContext({ viewport: { width: 667, height: 325 }, deviceScaleFactor: 1 }),
    '測試',
    0,
  );
  await gather([cook], '5-1');
  await startLevel([cook]);
  await cook.page.waitForTimeout(1500);

  const hold = () => (cook.entity(`c${cook.me}`) as { h?: { t: string; p?: string } } | undefined)?.h;

  // 拿馬鈴薯 → 砧板切 → 炸鍋
  await cook.tap(find('box', 'potato'));
  await expect.poll(() => hold()?.p, { timeout: 20_000 }).toBe('potato');
  const board = find('board');
  await cook.tap(board);
  await expect.poll(() => hold(), { timeout: 20_000 }).toBeUndefined();
  // 等切好（砧板上是切好的馬鈴薯、沒有在工作）
  await expect
    .poll(
      () => {
        const st = cook.entity(board) as { i?: { p?: string }; w?: unknown } | undefined;
        return st?.i?.p === 'potato+' && !st.w;
      },
      { timeout: 30_000 },
    )
    .toBe(true);
  await cook.tap(board);
  await expect.poll(() => hold()?.p, { timeout: 20_000 }).toBe('potato+');
  const fryer = find('stove', 'fry');
  await cook.tap(fryer);
  await expect.poll(() => hold(), { timeout: 20_000 }).toBeUndefined();
  // 等炸好（tick − cook.k 達到炸的時間）
  await expect
    .poll(
      () => {
        const st = cook.entity(fryer) as { cook?: { k?: number } } | undefined;
        return st?.cook?.k !== undefined && cook.tick - st.cook.k >= cookTicks('fry');
      },
      { timeout: 60_000 },
    )
    .toBe(true);
  // 空手點炸鍋拿起薯條（手上是菜、不是盤子）
  await cook.tap(fryer);
  await expect.poll(() => hold()?.t, { timeout: 20_000 }).toBe('food');
  const heldPart = hold()?.p;
  expect(heldPart).toContain('potato');
  await cook.shot('buffet-restock-60-5-1-667x325-holding');

  // 直接點薯條餐檯那格補：0 → 3 份，手變空
  const slotA = find('buffet', undefined, 'a');
  expect(cook.buffetStocks().find((b) => b.id === slotA)?.stock).toBe(0);
  await cook.tap(slotA);
  await expect
    .poll(() => cook.buffetStocks().find((b) => b.id === slotA)?.stock, { timeout: 20_000 })
    .toBe(3);
  await expect.poll(() => hold(), { timeout: 20_000 }).toBeUndefined();
  await cook.page.waitForTimeout(600);
  await cook.shot('buffet-restock-60-5-1-667x325');

  await cook.page.setViewportSize({ width: 844, height: 390 });
  await cook.page.waitForTimeout(800);
  await cook.shot('buffet-restock-60-5-1-844x390');
  expect(cook.errors).toEqual([]);
});
