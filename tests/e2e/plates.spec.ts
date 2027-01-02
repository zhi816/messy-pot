import { mkdirSync } from 'node:fs';
import { expect, test } from '@playwright/test';
import { levelById } from '../../src/shared/levels/index.ts';
import { parseLevel } from '../../src/shared/levels/parse.ts';
import type { ChefWire, StationWire } from '../../src/shared/sim/types.ts';
import { Cook, closeAll, gather, startLevel } from './cook.ts';

/**
 * 問題 41 在真的瀏覽器裡：洗好的一疊盤子拿在手上、放到檯面、拿一個、分開放、放回原盤子位檯面。
 * 要拍給人看的畫面：`PLATE_SHOTS=1 npx playwright test tests/e2e/plates.spec.ts`
 */
test.afterEach(closeAll);
test.skip(!process.env.PLATE_SHOTS, '要玩一整段才洗得到兩個盤子，只有拍畫面時跑');

const level = levelById('4-1')!;
const stations = parseLevel(level).stations;

for (const [width, height] of [
  [667, 325],
  [852, 393],
] as const) {
  test(`洗好的盤子拿在手上 ${width}x${height}`, async ({ browser }) => {
    const context = await browser.newContext({ viewport: { width, height } });
    const me = await Cook.open(context, '小宇', 9);
    const dir = 'test-results/shots/plates';
    mkdirSync(dir, { recursive: true });
    const shot = async (name: string) => {
      await me.page.waitForTimeout(600);
      await me.page.screenshot({ path: `${dir}/${width}x${height}_${name}.png` });
    };
    await gather([me], level.id);
    await startLevel([me]);

    const held = () => (me.entity(`c${me.me}`) as unknown as ChefWire | undefined)?.h;
    const station = (id: string) => (me.entity(id) ?? {}) as unknown as StationWire;
    const stack = () => {
      const h = held();
      return h?.t === 'plate' && !h.d && h.c.length === 0 ? (h.n ?? 1) : 0;
    };
    const sink = stations.find((s) => s.kind === 'sink')!.id;

    // 水槽裡不到兩個髒盤就先不洗，等第二個
    const until = Date.now() + 170_000;
    while (stack() < 2 && me.room?.phase === 'playing' && Date.now() < until) {
      await me.cook((id) => id === sink && !held() && (station(sink).d ?? 0) < 2);
      await me.page.waitForTimeout(350);
    }
    const n = stack();
    expect(n, '洗到兩個以上').toBeGreaterThanOrEqual(2);
    // 「乾淨盤子」四個字要在同一行
    const lines = await me.page.locator('.holding b').evaluate((b) => {
      const range = document.createRange();
      range.setStart(b.firstChild!, 0);
      range.setEnd(b.firstChild!, 4);
      return range.getClientRects().length;
    });
    expect(lines).toBe(1);
    await shot('1-手上一疊');

    const free = stations.filter((s) => s.kind === 'counter' && !station(s.id).i).map((s) => s.id);
    const [a, b] = [free[0]!, free[1]!];
    await me.tap(a);
    await expect.poll(() => station(a).i).toEqual({ t: 'plate', c: [], n });
    await shot('2-放到檯面');
    await me.tap(a);
    await expect.poll(stack).toBe(1);
    await me.tap(b);
    await expect.poll(() => station(b).i).toEqual({ t: 'plate', c: [] });
    await shot('3-分開放');
    await me.tap(b);
    await expect.poll(stack).toBe(1);
    const rack = stations.find((s) => s.kind === 'plates')!.id;
    const before = station(rack).n ?? 0;
    await me.tap(rack);
    await expect.poll(() => station(rack).i).toEqual({ t: 'plate', c: [] });
    expect(station(rack).n ?? 0).toBe(before);
    await shot('4-原盤子位當檯面');
    expect(me.errors).toEqual([]);
  });
}
