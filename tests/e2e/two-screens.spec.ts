import { expect, test } from '@playwright/test';
import { createScreenLayout, isStationInScreen } from '../../src/client/play/model/screens.ts';
import type { Json } from '../../src/shared/entities.ts';
import { levelById } from '../../src/shared/levels/index.ts';
import { Terrain } from '../../src/shared/levels/terrain.ts';
import type { Station } from '../../src/shared/levels/types.ts';
import { Cook, closeAll, gather, startLevel } from './cook.ts';

/**
 * 雙畫面的大店從頭玩到尾，一個人和兩個人各一次。沒過的關卡不能從 release.ts 的鎖定名單拿掉。
 * 一局 4–5 分鐘，平常不跑：E2E_SCREENS=1-5,4-6 npx playwright test tests/e2e/two-screens.spec.ts
 */
test.afterEach(closeAll);

/** 一直點、卻這麼久沒有走動也沒有做成任何事，就是卡住了 */
const STUCK_MS = 45_000;

/** 每隔一下做一次 act，直到 ok；40 秒還不行就說是哪一步 */
async function keep(step: string, ok: () => boolean, act: () => Promise<unknown>): Promise<void> {
  const end = Date.now() + 40_000;
  while (!ok()) {
    if (Date.now() > end) throw new Error(`做不到：${step}`);
    await act();
    for (let n = 0; n < 12 && !ok(); n++) await new Promise((r) => setTimeout(r, 200));
  }
}

const levels = (process.env.E2E_SCREENS ?? '').split(',').filter(Boolean);
const crews = (process.env.E2E_CREWS ?? '1,2').split(',').map(Number);

for (const [i, levelId] of levels.entries())
  for (const crew of crews)
    test(`${levelId} ${crew} 人玩到尾`, async ({ browser }) => {
      test.setTimeout(11 * 60_000);
      const level = levelById(levelId)!;
      const map = new Terrain(level).map;
      const layout = createScreenLayout(level, map);
      expect(layout.split, '這一關有兩個畫面').not.toBeNull();

      const cooks: Cook[] = [];
      for (let n = 0; n < crew; n++)
        cooks.push(await Cook.open(await browser.newContext(), ['小宇', '阿明'][n]!, (i * 2 + n) % 24));
      await gather(cooks, levelId);
      await startLevel(cooks);
      const [host, mate] = cooks as [Cook, Cook?];
      const hold = (c: Cook) => (c.entity(`c${c.me}`) as { h?: Json } | undefined)?.h;

      if (mate) {
        // 一人站一區，把一樣食材放上中間的檯面，另一區的人拿走
        const crates = map.stations.filter((s) => s.kind === 'crate');
        const inZone = (z: number, list: readonly Station[]) =>
          list.filter((s) => isStationInScreen(layout, z, s));
        const from = inZone(0, crates).length >= inZone(1, crates).length ? 0 : 1;
        const pass = map.stations.filter(
          (s) => s.kind === 'counter' && isStationInScreen(layout, 0, s) && isStationInScreen(layout, 1, s),
        );
        expect(pass.length, '中間有兩邊都碰得到的檯面').toBeGreaterThan(0);
        const settled = (z: number) => host.screenIndex() === z && mate.screenIndex() === 1 - z;
        await keep(
          '各走到一區',
          () => settled(from),
          async () => {
            await host.walkToZone(from);
            await mate.walkToZone(1 - from);
          },
        );
        const crate = inZone(from, crates)[0]!;
        const desk = pass[Math.floor(pass.length / 2)]!;
        await keep(
          '拿食材',
          () => Boolean(hold(host)),
          () => host.tap(crate.id),
        );
        await keep(
          '放上中間的檯面',
          () => !hold(host),
          () => host.tap(desk.id),
        );
        await keep(
          '另一區的人拿走',
          () => Boolean(hold(mate)),
          () => mate.tap(desk.id),
        );
        expect(mate.screenIndex(), '拿到的時候還在自己那一區').toBe(1 - from);
        console.log(`[${levelId} ${crew}人] 傳菜 ${crate.id} → ${desk.id}，第 ${host.tick} tick`);
      }

      const seen = cooks.map(() => new Set<number>());
      const still = cooks.map(() => ({ at: Date.now(), key: '', worst: 0, where: '' }));
      const watch = (c: Cook, n: number) => {
        seen[n]!.add(c.screenIndex());
        const wire = c.entity(`c${c.me}`) as { x: number; y: number; h?: Json } | undefined;
        const did = c.events.filter((e) => e.seat === c.me).length;
        const key = `${wire?.x},${wire?.y},${JSON.stringify(wire?.h)},${did}`;
        const s = still[n]!;
        const now = Date.now();
        // 暫停或開場倒數不算
        if (key !== s.key || c.room?.pause) Object.assign(s, { key, at: now });
        else if (now - s.at > s.worst) {
          s.worst = now - s.at;
          s.where = `${key} 第 ${c.tick} tick`;
        }
        return false;
      };
      const shots = [new Set<number>(), new Set<number>()];
      const began = Date.now();
      const done = Promise.all(cooks.map((c, n) => c.cookUntil(() => watch(c, n))));
      let over = false;
      void done.then(() => (over = true));
      while (!over) {
        await host.page.waitForTimeout(500);
        for (const [n, c] of cooks.entries()) {
          const z = c.screenIndex();
          if (Date.now() - began < 60_000 || over || shots[n]!.has(z)) continue;
          shots[n]!.add(z);
          await c.shot(`${levelId}-${crew}p-${n + 1}-zone${z}`);
        }
      }
      await done;

      for (const c of cooks) await expect(c.page.locator('main.result')).toBeVisible({ timeout: 30_000 });
      await host.page.waitForTimeout(6000);
      await host.shot(`${levelId}-${crew}p-result`);
      const r = host.room!.result!;
      const served = host.events.filter((e) => e.e === 'serve').length;
      console.log(
        `[${levelId} ${crew}人] ${r.score} 分 ${r.stars}★ 門檻 ${r.marks} 送出 ${r.served} 走掉 ${r.missed} ` +
          `出餐 ${served} 去過的區 ${seen.map((s) => [...s].sort().join('+')).join('／')} ` +
          `最久沒動 ${still.map((s) => `${(s.worst / 1000).toFixed(0)}s(${s.where})`).join('／')} ` +
          `點了 ${cooks.map((c) => c.taps).join('／')} 下`,
      );
      expect(r.served).toBeGreaterThan(0);
      expect(r.stars, '至少 1 顆星').toBeGreaterThanOrEqual(1);
      expect(new Set(seen.flatMap((s) => [...s])).size, '兩區都去過').toBe(2);
      for (const s of still) expect(s.worst, s.where).toBeLessThan(STUCK_MS);
      expect(cooks.flatMap((c) => c.errors)).toEqual([]);
    });
