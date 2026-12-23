import { describe, expect, it } from 'vitest';
import {
  assignCounterOrders,
  bubbleSize,
  guestBubbles,
  hudObstacles,
  layoutBubbles,
  openServes,
  overlaps,
  pieSweep,
  placedRect,
  uiScale,
} from '../../../src/client/play/model/bubbles.ts';
import { moodOf, orderViews } from '../../../src/client/play/model/hud.ts';
import { fitView, RAIL, STRIP } from '../../../src/client/play/model/view.ts';
import type { Json } from '../../../src/shared/entities.ts';
import { levelById } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';

const world = (o: Record<string, unknown>) =>
  new Map(Object.entries(o)) as unknown as ReadonlyMap<string, Json>;

const kitchenPad = (w: number, h: number) => {
  const u = uiScale(w, h);
  return { top: STRIP * u, right: 6 * u, bottom: RAIL * u, left: 6 * u };
};

describe('耐心圓餅', () => {
  it('比例夾在 0–1，顏色跟剩餘耐心走綠黃紅', () => {
    expect(pieSweep(1.4)).toBe(1);
    expect(pieSweep(-0.2)).toBe(0);
    expect(pieSweep(0.42)).toBe(0.42);
    expect(moodOf(0.9)).toBe('green');
    expect(moodOf(0.45)).toBe('yellow');
    expect(moodOf(0.1)).toBe('red');
    expect(pieSweep(0.45) * 360).toBeCloseTo(162);
  });
});

describe('櫃檯訂單', () => {
  it('沒有桌子的單排到已開放的出餐口，窗口不夠就排隊', () => {
    const map = parseLevel(levelById('2-6')!);
    const serves = openServes(
      map,
      world({
        s100: { off: 1 },
        s101: { off: 1 },
      }),
    );
    expect(serves.length).toBe(2);
    const orders = orderViews(
      world({
        o1: { r: ['egg-pancake', 'milk-tea'], got: 0, b: 0, d: 900, n: 900 },
        o2: { r: ['radish-cake'], got: 0, b: 1, d: 800, n: 800 },
        o3: { r: ['egg-pancake'], got: 0, b: 2, d: 700, n: 700, hurry: 1 },
      }),
      10,
    );
    expect(orders.every((o) => o.table === null)).toBe(true);
    const seats = assignCounterOrders(orders, serves);
    expect(seats).toHaveLength(3);
    expect(seats.map((s) => s.depth)).toEqual([0, 0, 1]);
    expect(new Set(seats.map((s) => s.station.id)).size).toBe(2);
  });

  it('半場打開右側窗口後，三張單可以各站一個窗口', () => {
    const map = parseLevel(levelById('2-6')!);
    const serves = openServes(map, world({}));
    expect(serves.length).toBe(4);
    const orders = orderViews(
      world({
        o1: { r: ['pork-burger'], got: 0, b: 0, d: 900, n: 900 },
        o2: { r: ['milk-tea'], got: 0, b: 1, d: 900, n: 900 },
        o3: { r: ['egg-pancake'], got: 0, b: 2, d: 900, n: 900 },
      }),
      0,
    );
    expect(assignCounterOrders(orders, serves).every((s) => s.depth === 0)).toBe(true);
  });
});

describe('泡泡防重疊', () => {
  const screens = [
    { w: 667, h: 325 },
    { w: 667, h: 375 },
    { w: 852, h: 393 },
    { w: 932, h: 430 },
  ] as const;

  it.each(screens)('$w×$h 的 1-4 三位客人泡泡不互疊、不蓋臉、不壓 HUD', ({ w, h }) => {
    const map = parseLevel(levelById('1-4')!);
    const tables = map.stations.filter((s) => s.kind === 'table').slice(0, 3);
    const entities = world({
      o1: { r: ['tomato-soup'], got: 0, b: 0, d: 900, n: 900, at: tables[0]!.id, ask: 1 },
      o2: { r: ['braised-pork-rice'], got: 0, b: 1, d: 800, n: 800, at: tables[1]!.id, ask: 1 },
      o3: { r: ['stir-fried-greens'], got: 0, b: 2, d: 700, n: 700, at: tables[2]!.id },
    });
    const view = fitView(w, h, kitchenPad(w, h), map.grid.w, map.grid.h);
    const placed = layoutBubbles(guestBubbles(view, map, entities, 20, () => '小宇'), view);
    expect(placed.length).toBe(3);
    const hud = hudObstacles(w, h);
    for (const [i, a] of placed.entries()) {
      const box = placedRect(a);
      expect(box.y + box.h).toBeLessThanOrEqual(a.head.y - 4);
      expect(a.tail).toBeGreaterThanOrEqual(8);
      expect(Math.abs(a.head.x - a.x)).toBeLessThanOrEqual(a.w / 2);
      for (const block of hud) expect(overlaps(box, block, 1), `${a.id} hits hud`).toBe(false);
      for (const b of placed.slice(i + 1)) expect(overlaps(box, placedRect(b), 2)).toBe(false);
    }
  });

  it.each(screens)('$w×$h 的 2-6 三張櫃檯單出現在客人頭上', ({ w, h }) => {
    const map = parseLevel(levelById('2-6')!);
    const entities = world({
      o1: { r: ['egg-pancake', 'milk-tea'], got: 0, b: 0, d: 900, n: 900 },
      o2: { r: ['radish-cake'], got: 1, b: 1, d: 800, n: 800 },
      o3: { r: ['egg-pancake'], got: 0, b: 2, d: 400, n: 800, hurry: 1 },
      s100: { off: 1 },
      s101: { off: 1 },
    });
    const view = fitView(w, h, kitchenPad(w, h), map.grid.w, map.grid.h);
    const bubbles = guestBubbles(view, map, entities, 30, () => '小宇');
    expect(bubbles).toHaveLength(3);
    expect(bubbles.every((b) => b.kind === 'order')).toBe(true);
    expect(bubbles[2]!.mood).toBe('yellow');
    const placed = layoutBubbles(bubbles, view);
    for (const [i, a] of placed.entries()) {
      expect(placedRect(a).y + a.h).toBeLessThanOrEqual(a.head.y - 4);
      for (const b of placed.slice(i + 1)) expect(overlaps(placedRect(a), placedRect(b), 2)).toBe(false);
    }
    const order = bubbleSize('order', 2, uiScale(w, h));
    expect(order.w).toBeGreaterThan(bubbleSize('ask', 1, uiScale(w, h)).w);
  });
});

describe('收盤與指名', () => {
  it('桌上有髒盤且沒有訂單時顯示收盤；指名結帳顯示名字', () => {
    const map = parseLevel(levelById('1-4')!);
    const table = map.stations.find((s) => s.kind === 'table')!;
    const view = fitView(667, 375, kitchenPad(667, 375), map.grid.w, map.grid.h);
    const dirty = guestBubbles(view, map, world({ [table.id]: { d: 2 } }), 0, () => '小宇');
    expect(dirty).toMatchObject([{ kind: 'plates', plates: 2 }]);
    const call = guestBubbles(
      view,
      map,
      world({ n: { at: table.id, seat: 1, k: 10, g: 100, pay: 40, tip: 5 } }),
      40,
      (seat) => (seat === 1 ? '阿明' : '小宇'),
    );
    expect(call[0]).toMatchObject({ kind: 'call', callName: '阿明' });
  });
});
