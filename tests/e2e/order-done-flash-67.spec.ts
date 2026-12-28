import { mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { expect, test } from '@playwright/test';
import { levelById } from '../../src/shared/levels/index.ts';
import { Terrain } from '../../src/shared/levels/terrain.ts';
import type { OrderWire, StationWire } from '../../src/shared/sim/types.ts';
import { Cook, closeAll, gather, startLevel } from './cook.ts';

test.afterEach(closeAll);

const holding = (c: Cook) => (c.entity(`c${c.me}`) as { h?: { t: string; p?: string } } | undefined)?.h;

async function brewMilkTea(c: Cook, cupCrate: string, stoveId: string) {
  await c.tap(cupCrate);
  await expect.poll(() => holding(c)?.p, { timeout: 20_000 }).toBe('cup');
  await c.tap(stoveId);
  await expect
    .poll(() => (c.entity(stoveId) as StationWire | undefined)?.cook?.s, { timeout: 15_000 })
    .toBeGreaterThanOrEqual(1);
  await c.page.waitForTimeout(4_300);
  await c.tap(stoveId);
  await expect.poll(() => holding(c)?.p, { timeout: 15_000 }).toBe('pour(cup)');
}

async function snapBoth(cookA: Cook, cookB: Cook, shotDir: string, name: string) {
  mkdirSync(shotDir, { recursive: true });
  await Promise.all([
    cookA.page.screenshot({
      path: join(shotDir, `fix-67-2-6-${name}-667x325.jpg`),
      type: 'jpeg',
      quality: 88,
      timeout: 60_000,
    }),
    cookB.page.screenshot({
      path: join(shotDir, `fix-67-2-6-${name}-844x390.jpg`),
      type: 'jpeg',
      quality: 88,
      timeout: 60_000,
    }),
  ]);
}

/**
 * 問題 67：送到的菜先閃 ~0.6s 綠勾，再移出點餐泡泡並讓泡泡變窄。
 * 在 2-6 週末早午餐同步以 667×325 與 844×390（deviceScaleFactor: 1）拍攝：
 * ① 送之前、② 剛送到（綠勾）、③ 消失變窄之後、④ 同時很多客人的畫面。
 */
test('2-6：三樣單①送前→②綠勾→③消失變窄雙尺寸截圖', async ({ browser }) => {
  test.setTimeout(120_000);
  const level = levelById('2-6')!;
  const map = new Terrain(level).map;
  const cupCrate = map.stations.find((s) => s.kind === 'box' && s.item === 'cup')!.id;
  const pourId = map.stations.find((s) => s.kind === 'stove' && s.item === 'pour')!.id;
  const passId = map.stations.find((s) => s.kind === 'serve')!.id;
  const shotDir = process.env.FIX67_SHOT_DIR ?? 'docs/review-screenshots/fix-67';

  const cookA = await Cook.open(
    await browser.newContext({ viewport: { width: 667, height: 325 }, deviceScaleFactor: 1 }),
    '測試A',
    0,
  );
  const cookB = await Cook.open(
    await browser.newContext({ viewport: { width: 844, height: 390 }, deviceScaleFactor: 1 }),
    '測試B',
    1,
  );
  await gather([cookA, cookB], '2-6');
  await startLevel([cookA, cookB]);

  // 先送掉第 1 單的奶茶，避免後面第 3 單送奶茶被第 1 單吃掉
  await expect.poll(() => cookA.orderList().length, { timeout: 30_000 }).toBeGreaterThanOrEqual(1);
  await brewMilkTea(cookA, cupCrate, pourId);
  await cookA.tap(passId);
  await expect.poll(() => holding(cookA), { timeout: 15_000 }).toBeUndefined();

  // 泡好第 2 杯奶茶，等第 3 單（3 樣：egg-pancake, radish-cake, milk-tea）就位
  await brewMilkTea(cookA, cupCrate, pourId);

  let targetKey = '';
  await expect
    .poll(
      () => {
        const hit = cookA.orderList().find((o) => {
          const w = cookA.entity(o.key) as unknown as OrderWire | undefined;
          return w && w.r.length === 3 && w.got === 0;
        });
        if (hit) targetKey = hit.key;
        return Boolean(hit);
      },
      { timeout: 55_000 },
    )
    .toBe(true);
  await cookA.page.waitForTimeout(1_800);

  // ① 送之前（3 樣都在泡泡裡）
  await snapBoth(cookA, cookB, shotDir, '1-before');

  // 送出奶茶給第 3 單，立刻於 0.6s 綠勾期間搶拍 ②
  await cookA.tap(passId);
  await expect
    .poll(() => ((cookA.entity(targetKey) as unknown as OrderWire | undefined)?.got ?? 0) !== 0, {
      timeout: 15_000,
      intervals: [30, 50],
    })
    .toBe(true);
  await cookA.page.waitForTimeout(80);
  await snapBoth(cookA, cookB, shotDir, '2-flash');

  // 無頭軟體 WebGL 幀率較低，多等幾秒讓畫布 dt 累積超過 0.6s 再拍 ③ 消失變窄之後
  await cookA.page.waitForTimeout(5_500);
  await snapBoth(cookA, cookB, shotDir, '3-after');

  expect(cookA.errors).toEqual([]);
  expect(cookB.errors).toEqual([]);
});

test('2-6：④ 同時很多客人雙尺寸截圖', async ({ browser }) => {
  test.setTimeout(120_000);
  const level = levelById('2-6')!;
  const map = new Terrain(level).map;
  const cupCrate = map.stations.find((s) => s.kind === 'box' && s.item === 'cup')!.id;
  const pourId = map.stations.find((s) => s.kind === 'stove' && s.item === 'pour')!.id;
  const passId = map.stations.find((s) => s.kind === 'serve')!.id;
  const shotDir = process.env.FIX67_SHOT_DIR ?? 'docs/review-screenshots/fix-67';

  const cookA = await Cook.open(
    await browser.newContext({ viewport: { width: 667, height: 325 }, deviceScaleFactor: 1 }),
    '測試A',
    0,
  );
  const cookB = await Cook.open(
    await browser.newContext({ viewport: { width: 844, height: 390 }, deviceScaleFactor: 1 }),
    '測試B',
    1,
  );
  const cookC = await Cook.open(
    await browser.newContext({ viewport: { width: 844, height: 390 }, deviceScaleFactor: 1 }),
    '測試C',
    2,
  );
  await gather([cookA, cookB, cookC], '2-6');
  await startLevel([cookA, cookB, cookC]);

  // 先送第 1 單的奶茶讓第 1 單變窄，再等到 4 位以上客人同時在場
  await expect.poll(() => cookA.orderList().length, { timeout: 30_000 }).toBeGreaterThanOrEqual(1);
  await brewMilkTea(cookA, cupCrate, pourId);
  await cookA.tap(passId);
  await expect.poll(() => holding(cookA), { timeout: 15_000 }).toBeUndefined();

  await expect.poll(() => cookA.orderList().length, { timeout: 60_000 }).toBeGreaterThanOrEqual(4);
  await cookA.page.waitForTimeout(2_500);
  await snapBoth(cookA, cookB, shotDir, '4-crowd');

  expect(cookA.errors).toEqual([]);
  expect(cookB.errors).toEqual([]);
});
