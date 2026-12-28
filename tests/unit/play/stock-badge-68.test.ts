import { describe, expect, it } from 'vitest';
import {
  asksOf,
  buffetDishBox,
  kitchenSide,
  placeStockBadges,
  planBubbles,
  type Sight,
  stockBadgeBox,
} from '../../../src/client/play/model/bubble-plan.ts';
import { type Box, BUBBLE, cover, faceOf, framed, hudBoxes } from '../../../src/client/play/model/bubbles.ts';
import { cameraSafe } from '../../../src/client/play/model/hold.ts';
import { createScreenLayout } from '../../../src/client/play/model/screens.ts';
import { standsIn, wholeMap } from '../../../src/client/play/model/seats.ts';
import { bodyBox } from '../../../src/client/play/model/tags.ts';
import { fitScreen, railHeight, SHOP_LEVELS, worldX, worldZ } from '../../../src/client/play/model/view.ts';
import { LEVELS } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';

/**
 * 問題 68：自助餐「還剩幾份」牌子不蓋住站在餐檯旁的玩家、不蓋菜盤、不跑到客人側、不互疊。
 * 涵蓋 5-1～5-6 全部餐檯旁可行走格，667×325 與 844×390 雙尺寸驗證。
 */
const SIZES = [
  { name: '667×325', width: 667, height: 325, notch: 0 },
  { name: '844×390', width: 844, height: 390, notch: 47 },
] as const;

const pulsed = (b: Box): Box => ({
  x: b.x - b.w * 0.03,
  y: b.y - b.h * 0.03,
  w: b.w * 1.06,
  h: b.h * 1.06,
});
const center = (b: Box) => ({ x: b.x + b.w / 2, y: b.y + b.h / 2 });
const buffetLevels = LEVELS.filter((l) => l.service === 'buffet');

describe.each(SIZES)('$name 自助餐數量牌避讓玩家（問題 68）', ({ width, height, notch }) => {
  const u = Math.min(1.8, Math.max(0.9, Math.min(width / 667, height / 375)));
  const safe = { top: 0, right: notch, bottom: notch ? 21 : 0, left: notch };

  it.each(buffetLevels.map((l) => [l.id, l] as const))(
    '%s 玩家站在餐檯旁每個可行走格，牌子都不蓋人、不蓋菜、不互疊、不越界',
    (_id, level) => {
      const map = parseLevel(level);
      const layout = createScreenLayout(level, map);
      const rects = layout.split ? layout.screens : [wholeMap(map)];
      let checked = 0;

      for (const rect of rects) {
        const [ox, oy, rw, rh] = rect;
        const counters = map.stations.filter(
          (s) => s.kind === 'buffet' && s.x >= ox && s.x < ox + rw && s.y >= oy && s.y < oy + rh,
        );
        if (counters.length === 0) continue;
        const { local: view } = fitScreen(
          width,
          height,
          u,
          cameraSafe(level, width, height, u, safe),
          [map.grid.w, map.grid.h],
          rect,
          standsIn(level, rect),
          SHOP_LEVELS.has(level.id),
        );
        const sight: Sight = { level, map, view, u, safe, rect };
        const asks = asksOf(sight);
        const plan = planBubbles(sight);
        const staticAvoid = [
          ...[...plan.orders.values()].map((b) => framed(b, BUBBLE.edge * u)),
          ...asks.map((a) => faceOf(a, u)),
          ...hudBoxes(view.width, u, safe),
        ];
        const at = (s: (typeof counters)[number]) => [worldX(rw, s.x - ox), worldZ(rh, s.y - oy)] as const;
        const dishes = counters.map((s) => buffetDishBox(view, ...at(s), u));
        const floor = view.height - safe.bottom - railHeight(u);

        const { w, walk } = map.grid;
        const adjCells = new Set<string>();
        for (const s of counters) {
          for (const [dx, dy] of [
            [1, 0],
            [-1, 0],
            [0, 1],
            [0, -1],
            [1, 1],
            [1, -1],
            [-1, 1],
            [-1, -1],
          ] as const) {
            const cx = s.x + dx;
            const cy = s.y + dy;
            if (cx < ox || cy < oy || cx >= ox + rw || cy >= oy + rh) continue;
            if (walk[cy * w + cx]) adjCells.add(`${cx},${cy}`);
          }
        }

        const issues: string[] = [];
        for (const key of adjCells) {
          const [cx, cy] = key.split(',').map(Number);
          const body = bodyBox(view, worldX(rw, cx! - ox), worldZ(rh, cy! - oy), 1);
          const spots = new Map<string, number>();
          const placed = placeStockBadges(counters, sight, [...staticAvoid, body, body], spots);
          checked++;

          const boxes = counters.map((s) => placed.get(s.id)!);
          counters.forEach((s, i) => {
            const badge = boxes[i]!;
            const dish = dishes[i]!;
            const side = kitchenSide(map, s);
            if (cover(badge, body) > 0) issues.push(`${s.id}@(${cx},${cy}) 蓋到玩家`);
            if (dishes.some((d) => cover(pulsed(badge), d) > 0))
              issues.push(`${s.id}@(${cx},${cy}) 蓋到菜盤`);
            if (side.dx !== 0 && Math.sign(center(badge).x - center(dish).x) !== side.dx)
              issues.push(`${s.id}@(${cx},${cy}) 越過菜盤進客人側`);
            if (side.dy < 0 && center(badge).y >= dish.y)
              issues.push(`${s.id}@(${cx},${cy}) 越過菜盤進客人側`);
            if (side.dy > 0 && center(badge).y <= dish.y + dish.h)
              issues.push(`${s.id}@(${cx},${cy}) 越過菜盤進客人側`);
            if (badge.y < safe.top || badge.y + badge.h > floor)
              issues.push(`${s.id}@(${cx},${cy}) 超出可放範圍`);
            for (let j = i + 1; j < boxes.length; j++) {
              if (cover(badge, boxes[j]!) > 0)
                issues.push(`${s.id} 與 ${counters[j]!.id}@(${cx},${cy}) 牌子重疊`);
            }
          });
        }
        expect(issues).toEqual([]);
      }
      expect(checked).toBeGreaterThan(0);
    },
  );

  it('記憶上次位置防抖動，玩家離開後自動回到預設廚房側', () => {
    const level = LEVELS.find((l) => l.id === '5-1')!;
    const map = parseLevel(level);
    const rect = wholeMap(map);
    const [ox, oy, rw, rh] = rect;
    const counters = map.stations.filter((s) => s.kind === 'buffet');
    const { local: view } = fitScreen(
      width,
      height,
      u,
      cameraSafe(level, width, height, u, safe),
      [map.grid.w, map.grid.h],
      rect,
      standsIn(level, rect),
      SHOP_LEVELS.has(level.id),
    );
    const sight: Sight = { level, map, view, u, safe, rect };
    const s0 = counters[0]!;
    const ks = kitchenSide(map, s0);
    const body = bodyBox(view, worldX(rw, s0.x + ks.dx - ox), worldZ(rh, s0.y + ks.dy - oy), 1);
    const spots = new Map<string, number>();

    // 無人時在預設第 0 位
    const empty = placeStockBadges(counters, sight, [], spots);
    const def0 = stockBadgeBox(view, map, s0, u, [worldX(rw, s0.x - ox), worldZ(rh, s0.y - oy)]);
    expect(empty.get(s0.id)).toEqual(def0);
    expect(spots.get(s0.id)).toBe(0);

    // 玩家走近後換位且記住索引
    const moved = placeStockBadges(counters, sight, [body, body], spots);
    expect(cover(moved.get(s0.id)!, body)).toBe(0);
    const picked = spots.get(s0.id)!;
    expect(picked).toBeGreaterThan(0);

    // 玩家微動仍保持同一索引不抖動
    const nudged = bodyBox(view, worldX(rw, s0.x + ks.dx - ox) + 0.05, worldZ(rh, s0.y + ks.dy - oy), 1);
    placeStockBadges(counters, sight, [nudged, nudged], spots);
    expect(spots.get(s0.id)).toBe(picked);

    // 玩家離開後回到預設第 0 位
    const back = placeStockBadges(counters, sight, [], spots);
    expect(back.get(s0.id)).toEqual(def0);
    expect(spots.get(s0.id)).toBe(0);
  });
});
