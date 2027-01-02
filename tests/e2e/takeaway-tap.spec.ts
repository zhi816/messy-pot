import { expect, type Page, test } from '@playwright/test';
import { planBubbles } from '../../src/client/play/model/bubble-plan.ts';
import { cameraSafe } from '../../src/client/play/model/hold.ts';
import { createScreenLayout } from '../../src/client/play/model/screens.ts';
import { standId, standsIn } from '../../src/client/play/model/seats.ts';
import { windowFor } from '../../src/client/play/model/takeaway.ts';
import {
  fitScreen,
  type Point,
  project,
  SHOP_LEVELS,
  worldX,
  worldZ,
} from '../../src/client/play/model/view.ts';
import { levelById } from '../../src/shared/levels/index.ts';
import { Terrain } from '../../src/shared/levels/terrain.ts';
import { Cook } from './cook.ts';
import { FakeRoom } from './fake-room.ts';

type How = '身體' | '泡泡';
const HOWS = ['身體', '泡泡'] as const;
const SIZES = [
  [667, 325],
  [844, 390],
] as const;

/** 和遊戲用同一套鏡頭和泡泡排法，算出手指該點哪裡。要點的客人都在有出餐口的那一區 */
function screen(id: string, width: number, height: number) {
  const level = levelById(id)!;
  const map = new Terrain(level).map;
  const { grid } = map;
  const layout = createScreenLayout(level, map);
  const serve = map.stations.find((s) => s.kind === 'serve')!;
  const rect =
    layout.screens.find(
      ([x, y, w, h]) => serve.x >= x && serve.x < x + w && serve.y >= y && serve.y < y + h,
    ) ?? layout.screens[0]!;
  const u = Math.min(1.8, Math.max(0.9, Math.min(width / 667, height / 375)));
  const safe = { top: 0, right: 0, bottom: 0, left: 0 };
  const { local, world } = fitScreen(
    width,
    height,
    u,
    cameraSafe(level, width, height, u, safe),
    [grid.w, grid.h],
    rect,
    standsIn(level, rect),
    SHOP_LEVELS.has(id),
  );
  const bubbles = planBubbles({ level, map, view: local, u, safe, rect }).orders;
  const middle = (b: { x: number; y: number; w: number; h: number }): Point => ({
    x: b.x + b.w / 2,
    y: b.y + b.h / 2,
  });
  return {
    level,
    map,
    /** 停在 station 那一格的機車 */
    curb(station: string, how: How): Point {
      if (how === '泡泡') return middle(bubbles.get(station)!);
      const car = map.byId.get(station)!;
      return project(world, worldX(grid.w, car.x), 0.35, worldZ(grid.h, car.y));
    },
    /** 第 stand 個外帶位置上的客人 */
    at(stand: number, how: How): Point {
      if (how === '泡泡') return middle(bubbles.get(standId(stand))!);
      const [x, y] = level.stand![stand]!;
      return project(world, worldX(grid.w, x), 0.8, worldZ(grid.h, y));
    },
  };
}

/** 點一下，確認瀏覽器送出的是「去 station」 */
async function tapTo(page: Page, room: FakeRoom, at: Point, station: string, what: string): Promise<void> {
  const before = room.taps.length;
  await page.touchscreen.tap(at.x, at.y);
  await expect
    .poll(() => room.taps.slice(before), {
      timeout: 10_000,
      message: `點${what} (${at.x.toFixed()},${at.y.toFixed()})`,
    })
    .toEqual([station]);
}

/** 客人往前走一個位置要半秒左右，走完才點 */
const walked = (page: Page) => page.waitForTimeout(1500);

/**
 * 排隊三位點什麼。2-1 只賣豆漿和三明治兩種，第三位點兩樣；
 * 同一道菜遊戲先給剩最少時間的人（既有規則），所以耐心照 第二 < 第三 < 第一 排。
 */
const ORDERS: Record<string, string[][]> = {
  '2-1': [['soy-milk'], ['sandwich'], ['soy-milk', 'sandwich']],
};
const THREE = [['soy-milk'], ['sandwich'], ['black-tea']];
const PATIENCE = [150, 90, 120];

const errorsOf = (page: Page) => {
  const errors: string[] = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  page.on('console', (m) => {
    if (m.type() === 'error') errors.push(m.text());
  });
  return errors;
};

/**
 * 問題 86：外帶排隊第一、二、三位，手指點客人本人和他的泡泡都走去出餐口、交得到。
 * 第二、三位等前面的人走了、往前移之後再交，交掉的要是他自己那張單。
 * 客人點什麼由測試指定（三位點的不一樣，才分得出交給了誰）。
 */
for (const id of ['2-1', '2-3', '2-5', '2-6'])
  for (const [width, height] of SIZES)
    test(`${id}：排隊第一到第三位點得到、交得到 ${width}x${height}`, async ({ browser }) => {
      const view = screen(id, width, height);
      const window = (stand: number) => windowFor(view.level, view.map, stand)!.id;
      const context = await browser.newContext({
        viewport: { width, height },
        deviceScaleFactor: 1,
        hasTouch: true,
      });
      const { page } = await Cook.open(context, '甲', 0);
      const errors = errorsOf(page);
      const room = new FakeRoom(id);
      const orders = ORDERS[id] ?? THREE;
      const queue = (dishes: string[][]) =>
        dishes.map((list, stand) => room.guest({ stand }, list, PATIENCE[stand]));
      const standOf = (guest: number) => room.order(guest)?.stand;

      /** 手上拿著他要的菜，點第 stand 位：交掉的是他，其他人的單沒有動 */
      const deliver = async (guest: number, stand: number, how: How, others: number[]) => {
        expect(standOf(guest), '他現在排第幾').toBe(stand);
        const dishes = [...room.order(guest)!.r];
        for (const [i, dish] of dishes.entries()) {
          await expect.poll(() => room.idle, { timeout: 30_000 }).toBe(true);
          room.hold(dish);
          await walked(page);
          await tapTo(page, room, view.at(stand, how), window(stand), `第 ${stand + 1} 位的${how}`);
          await expect.poll(() => room.holding, { timeout: 30_000, message: `交 ${dish}` }).toBe(false);
          if (i < dishes.length - 1) expect(room.order(guest)?.got, '交給了他').toBe((2 << i) - 1);
        }
        await expect.poll(() => room.order(guest), { message: '他那張單結掉了' }).toBeUndefined();
        for (const other of others) expect(room.order(other)?.got, '別人的單沒有動').toBe(0);
      };

      try {
        const [a, b, c] = queue(orders) as [number, number, number];
        await room.open(page);
        await walked(page);
        await page.screenshot({ path: `test-results/takeaway-tap-${id}-${width}x${height}.png` });
        // 空手：三位的身體和泡泡都走去出餐口
        for (const stand of [0, 1, 2])
          for (const how of HOWS)
            await tapTo(page, room, view.at(stand, how), window(stand), `第 ${stand + 1} 位的${how}`);

        // 第二位先拿到，走了；第三位往前一格，交到的是他自己點的
        const [first, second]: [How, How] = width === 667 ? ['身體', '泡泡'] : ['泡泡', '身體'];
        await deliver(b, 1, first, [a, c]);
        await expect.poll(() => standOf(c), { message: '第三位往前' }).toBe(1);
        await deliver(c, 1, second, [a]);
        await deliver(a, 0, first, []);

        // 第一位等不到走了：第二、三位各往前一格，照樣點得到、交得到
        const [d, e, f] = queue([['sandwich'], ['soy-milk'], ['sandwich']]) as [number, number, number];
        await walked(page);
        room.giveUp(d);
        await expect.poll(() => [standOf(e), standOf(f)], { message: '隊伍往前' }).toEqual([0, 1]);
        await walked(page);
        for (const stand of [0, 1])
          for (const how of HOWS)
            await tapTo(page, room, view.at(stand, how), window(stand), `往前之後第 ${stand + 1} 位的${how}`);
        await deliver(f, 1, second, [e]);
        await deliver(e, 0, first, []);

        expect(errors).toEqual([]);
      } finally {
        room.close();
        await context.close();
      }
    });

/** 問題 89：2-3 機車停在路邊，頭上要有泡泡寫要送什麼；點泡泡和點車都走過去、交得到。 */
for (const [width, height] of SIZES)
  test(`2-3：路邊機車的泡泡看得到、點得到、交得到 ${width}x${height}`, async ({ browser }) => {
    const view = screen('2-3', width, height);
    const [far, near] = view.map.stations.filter((s) => s.kind === 'curb').map((s) => s.id) as [
      string,
      string,
    ];
    const context = await browser.newContext({
      viewport: { width, height },
      deviceScaleFactor: 2,
      hasTouch: true,
    });
    const { page } = await Cook.open(context, '甲', 0);
    const errors = errorsOf(page);
    const room = new FakeRoom('2-3');
    const first = room.guest({ curb: far }, ['black-tea'], 150);
    const second = room.guest({ curb: near }, ['sandwich', 'soy-milk'], 90);
    const takeout = room.guest({ stand: 0 }, ['soy-milk'], 120);

    const deliver = async (station: string, dish: string, how: How) => {
      await expect.poll(() => room.idle, { timeout: 30_000 }).toBe(true);
      room.hold(dish);
      await walked(page);
      await tapTo(page, room, view.curb(station, how), station, `機車的${how === '身體' ? '車' : '泡泡'}`);
      await expect.poll(() => room.holding, { timeout: 30_000, message: `交 ${dish}` }).toBe(false);
    };

    try {
      await room.open(page);
      await walked(page);
      await page.screenshot({ path: `test-results/scooter-89-${width}x${height}.png` });
      await expect(page.getByText('機車要三明治和豆漿，看車上泡泡')).toBeVisible();
      for (const station of [far, near])
        for (const how of HOWS) await tapTo(page, room, view.curb(station, how), station, `機車的${how}`);

      await deliver(far, 'black-tea', '泡泡');
      await expect.poll(() => room.order(first), { message: '第一台收到走了' }).toBeUndefined();
      await deliver(near, 'sandwich', '身體');
      await expect.poll(() => room.order(second)?.got, { message: '兩樣收到第一樣' }).toBe(1);
      await deliver(near, 'soy-milk', '泡泡');
      await expect.poll(() => room.order(second), { message: '第二台收到走了' }).toBeUndefined();
      expect(room.order(takeout)?.got, '窗口客人的單沒有動').toBe(0);
      expect(errors).toEqual([]);
    } finally {
      room.close();
      await context.close();
    }
  });
