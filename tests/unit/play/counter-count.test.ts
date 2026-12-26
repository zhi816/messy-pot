import { describe, expect, it } from 'vitest';
import {
  buffetDishBox,
  kitchenSide,
  planBubbles,
  type Sight,
  sceneryOf,
  stockBadgeBox,
} from '../../../src/client/play/model/bubble-plan.ts';
import { type Box, BUBBLE, cover, framed } from '../../../src/client/play/model/bubbles.ts';
import { cameraSafe } from '../../../src/client/play/model/hold.ts';
import { createScreenLayout } from '../../../src/client/play/model/screens.ts';
import { standsIn, wholeMap } from '../../../src/client/play/model/seats.ts';
import { fitScreen, railHeight, SHOP_LEVELS, worldX, worldZ } from '../../../src/client/play/model/view.ts';
import { LEVELS } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';

/**
 * 問題 45：自助餐檯「0/5」數量牌疊在菜盤上，看不清楚菜；
 * 坐在餐檯旁的客人泡泡也會蓋到盤子堆。
 * 牌子往廚房側挪（左右挪開、廚房在後挪到盤後上方、廚房在前掛前臉下方），
 * 泡泡規劃同時避開菜盤和新牌位。把牌子挪回餐檯格正上方，這支測試必須失敗。
 */
const SIZES = [
  { name: '852×393 有瀏海', width: 852, height: 393, notch: 59 },
  { name: '667×325', width: 667, height: 325, notch: 0 },
  { name: '844×390 有瀏海', width: 844, height: 390, notch: 47 },
  { name: '667×375', width: 667, height: 375, notch: 0 },
] as const;

/** 空的時候牌子會脈衝放大 6%，連放大後一起算 */
const pulsed = (b: Box): Box => ({
  x: b.x - b.w * 0.03,
  y: b.y - b.h * 0.03,
  w: b.w * 1.06,
  h: b.h * 1.06,
});
const center = (b: Box) => ({ x: b.x + b.w / 2, y: b.y + b.h / 2 });

const buffetLevels = LEVELS.filter((l) => l.service === 'buffet');

describe.each(SIZES)('$name 自助餐數量牌（問題 45）', ({ width, height, notch }) => {
  const u = Math.min(1.8, Math.max(0.9, Math.min(width / 667, height / 375)));
  const safe = { top: 0, right: notch, bottom: notch ? 21 : 0, left: notch };

  it.each(buffetLevels.map((l) => [l.id, l] as const))(
    '%s 牌子在廚房側、不蓋任何一盤菜、泡泡不蓋牌子和菜盤',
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
        checked += counters.length;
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
        const at = (s: (typeof counters)[number]) => [worldX(rw, s.x - ox), worldZ(rh, s.y - oy)] as const;
        const badges = counters.map((s) => stockBadgeBox(view, map, s, u, at(s)));
        const dishes = counters.map((s) => buffetDishBox(view, ...at(s), u));
        const wrong: string[] = [];

        counters.forEach((s, i) => {
          const side = kitchenSide(map, s);
          const badge = badges[i]!;
          const dish = dishes[i]!;
          if (side.dx === 0 && side.dy === 0) wrong.push(`${s.slot} 找不到廚房側`);
          // 牌子中心要在菜盤的廚房側：左右看 x，廚房在後要在盤子上方、在前要掛到盤子下方
          if (side.dx !== 0 && Math.sign(center(badge).x - center(dish).x) !== side.dx)
            wrong.push(`${s.slot} 牌子沒有往廚房側（${side.dx > 0 ? '右' : '左'}）挪`);
          if (side.dy < 0 && center(badge).y >= dish.y) wrong.push(`${s.slot} 牌子沒有挪到盤子後上方`);
          if (side.dy > 0 && center(badge).y <= dish.y + dish.h)
            wrong.push(`${s.slot} 牌子沒有掛到餐檯前臉下方`);
          for (const [j, other] of dishes.entries())
            if (cover(pulsed(badge), other) > 0) wrong.push(`${s.slot} 牌子蓋到 ${counters[j]!.slot} 的菜盤`);
          for (const [j, other] of badges.entries())
            if (j > i && cover(pulsed(badge), pulsed(other)) > 0)
              wrong.push(`${s.slot} 牌子疊到 ${counters[j]!.slot} 牌子`);
          if (badge.x < safe.left || badge.x + badge.w > width - safe.right) wrong.push(`${s.slot} 牌子出界`);
          if (badge.y < 0 || badge.y + badge.h > height - safe.bottom - railHeight(u))
            wrong.push(`${s.slot} 牌子進到食譜欄或出界`);
        });

        // 客人坐滿、每個人都點餐：泡泡（含結帳）不蓋數量牌，也不蓋餐檯菜盤
        const { stocks, plates } = sceneryOf(sight);
        expect(stocks).toEqual(badges);
        const dishPlates = plates.filter((p) => counters.some((s) => s.id === p.id));
        expect(dishPlates.length).toBe(counters.length);
        const plan = planBubbles(sight);
        const bubbles = new Map([...plan.orders, ...plan.pays]);
        for (const [id, b] of bubbles) {
          const box = framed(b, BUBBLE.edge * u);
          if (stocks.some((k) => cover(box, pulsed(k)) > 0)) wrong.push(`${id} 泡泡蓋到數量牌`);
          if (dishPlates.some((p) => cover(box, p.box) > 0)) wrong.push(`${id} 泡泡蓋到餐檯菜盤`);
        }
        expect(wrong).toEqual([]);
      }
      expect(checked).toBeGreaterThan(0);
    },
  );
});
