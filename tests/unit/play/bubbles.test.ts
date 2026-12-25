import { describe, expect, it } from 'vitest';
import { asksOf, planBubbles, type Sight, sceneryOf } from '../../../src/client/play/model/bubble-plan.ts';
import {
  type Around,
  type Ask,
  type Box,
  BUBBLE,
  coachBox,
  cover,
  faceOf,
  framed,
  freest,
  hudBoxes,
  orderWidth,
  type Placed,
  payWidth,
  placeBubbles,
  placeOne,
  within,
} from '../../../src/client/play/model/bubbles.ts';
import { guestsBelow, isStand, standsIn, wholeMap } from '../../../src/client/play/model/seats.ts';
import { cellPixels, fitKitchen, railHeight } from '../../../src/client/play/model/view.ts';
import { LEVELS } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';
import type { ScreenRect } from '../../../src/shared/levels/types.ts';

const area: Box = { x: 7, y: 7, w: 653, h: 300 };
const guest = (id: string, x: number, y: number, more: Partial<Ask> = {}): Ask => ({
  id,
  x,
  y,
  chin: y + 22,
  w: 62,
  h: 32,
  ...more,
});
const open: Around = { area, keep: [], tops: [], u: 1 };
const place = (asks: Ask[], more: Partial<Around> = {}) =>
  new Map(placeBubbles(asks, { ...open, ...more }).map((b) => [b.id, b]));
const touching = (all: Iterable<Placed>, u = 1) => {
  const boxes = [...all].map((b) => framed(b, BUBBLE.edge * u));
  return boxes.flatMap((a, i) => boxes.slice(i + 1).filter((b) => cover(a, b) > 0)).length;
};

describe('客人泡泡的大小', () => {
  it('和規格表一樣寬', () => {
    expect([1, 2, 3].map(orderWidth)).toEqual([62, 93, 124]);
    expect(payWidth('小宇')).toBe(93);
    expect(payWidth('誰都可以')).toBe(119);
  });
  it('名字再長也不會比四個字寬', () => {
    expect(payWidth('名字真的非常長的人')).toBe(payWidth('誰都可以'));
    expect(payWidth('Abcdefghijkl')).toBe(payWidth('誰都可以'));
  });
});

describe('泡泡放哪裡', () => {
  it('只有一位客人：放在頭的正上方，尖角碰得到他', () => {
    const b = place([guest('a', 300, 200)]).get('a')!;
    expect(b.side).toBe('above');
    expect(b.y + b.h).toBeLessThan(200);
    expect(b.x + b.w / 2).toBeCloseTo(300);
  });

  it('頭上是出餐口：放到下巴底下，不進食譜欄', () => {
    const window = { x: 270, y: 150, w: 60, h: 40 };
    const b = place([guest('a', 300, 200)], { keep: [window] }).get('a')!;
    expect(b.side).toBe('below');
    expect(b.y).toBeGreaterThan(faceOf(guest('a', 300, 200), 1).y + faceOf(guest('a', 300, 200), 1).h - 2);
    // 底下有空就再低一點，從後面看客人的頭是整顆的
    expect(b.y).toBeGreaterThanOrEqual(200 + 22 + 10);
    const low = place([guest('a', 300, 270)], { keep: [{ ...window, y: 220 }] }).get('a')!;
    expect(['left', 'right']).toContain(low.side);
    expect(low.y + low.h).toBeLessThanOrEqual(area.y + area.h);
  });

  it('靠得很近也不會互相蓋住', () => {
    const three = [250, 295, 340].map((x, i) => guest(`o${i}`, x, 220, { w: orderWidth(2) }));
    expect(touching(place(three).values())).toBe(0);
    const column = [100, 141, 182].map((y, i) => guest(`o${i}`, 500, y, { w: orderWidth(2) }));
    expect(touching(place(column).values())).toBe(0);
  });

  it('不蓋住角落的分數和按鈕，也不跑出畫面', () => {
    const keep = hudBoxes(667, 1, { top: 0, right: 0, bottom: 0, left: 0 });
    for (const b of place([guest('a', 60, 60), guest('b', 640, 70)], { keep }).values()) {
      expect(keep.reduce((sum, h) => sum + cover(framed(b), h), 0)).toBe(0);
      expect(b.x).toBeGreaterThanOrEqual(area.x);
      expect(b.x + b.w).toBeLessThanOrEqual(area.x + area.w);
      expect(b.y).toBeGreaterThanOrEqual(area.y);
    }
  });

  it('不蓋住隔壁客人的臉', () => {
    const [a, b] = [guest('a', 300, 210), guest('b', 300, 172)];
    const placed = place([a, b]);
    expect(cover(framed(placed.get('a')!), faceOf(b, 1))).toBe(0);
    expect(cover(framed(placed.get('b')!), faceOf(a, 1))).toBe(0);
  });

  it('真的沒有地方放時，單獨放的說放不下，一起放的還是每個人都有', () => {
    const keep = [{ x: 0, y: 0, w: 667, h: 375 }];
    expect(placeOne(guest('a', 300, 200), [], { ...open, keep })).toBeNull();
    expect(place([guest('a', 300, 200), guest('b', 340, 200)], { keep }).size).toBe(2);
  });

  it('泡泡比留的位子窄時，往自己的客人靠', () => {
    const slot: Placed = { id: 'a', x: 100, y: 0, w: 93, h: 32, side: 'below' };
    expect(within(slot, 62, 110).x).toBe(100);
    expect(within(slot, 62, 150).x).toBe(119);
    expect(within({ ...slot, side: 'left' }, 62, 220).x).toBe(131);
    expect(within({ ...slot, side: 'right' }, 62, 80).x).toBe(100);
    expect(within(slot, 120, 110)).toEqual(slot);
  });

  it('名牌挑沒被擋到的位置，差不多就不換', () => {
    const at = (x: number) => ({ x, y: 0, w: 30, h: 15 });
    expect(freest([at(0), at(100)], [])).toBe(0);
    expect(freest([at(0), at(100)], [at(0)])).toBe(1);
    expect(freest([at(0), at(100)], [], 1)).toBe(1);
  });
  it('名牌不放在離別人比離自己近的地方', () => {
    const at = (x: number): Box => ({ x, y: 0, w: 40, h: 15 });
    // 自己在中間偏右，有人站在左邊那個位置上
    const me = { x: 70, y: 0 };
    expect(freest([at(0), at(100)], [], -1, me, [{ x: 20, y: 0 }])).toBe(1);
    expect(freest([at(0), at(100)], [], -1, me)).toBe(0);
  });
});

/**
 * 每一關客人坐滿、站滿，每個人都點最多道菜：泡泡要排得下（ENTRANCE.md §2.4）。
 * 大場地分兩個畫面，各查一次
 */
const SCREENS = [
  { name: '667×375', width: 667, height: 375, notch: 0, cell: 40 },
  { name: '667×325', width: 667, height: 325, notch: 0, cell: 36 },
  { name: '852×393 有瀏海', width: 852, height: 393, notch: 59, cell: 40 },
] as const;
const cases = LEVELS.flatMap((level) => {
  const map = parseLevel(level);
  const parts: readonly ScreenRect[] = level.screens ?? [wholeMap(map)];
  return parts.map((rect, i) => {
    const name = level.screens ? `畫面 ${i + 1}` : '整張';
    return [`${level.id} ${name}`, { level, map, rect }] as const;
  });
});

describe.each(SCREENS)('$name 客人坐滿', ({ width, height, notch, cell }) => {
  const u = Math.min(1.8, Math.max(0.9, Math.min(width / 667, height / 375)));
  const safe = { top: 0, right: notch, bottom: notch ? 21 : 0, left: notch };
  it.each(cases)('%s 泡泡不重疊，不蓋放菜的格子、出餐口、別人的臉、門和按鈕', (_id, c) => {
    const { level, map, rect } = c;
    const view = fitKitchen(width, height, u, safe, [rect[2], rect[3]], standsIn(level, rect));
    // 4-1 的豆豆客人坐著時高 8 公分
    const tall = level.id === '4-1' ? 0.08 : 0;
    const sight: Sight = { level, map, view, u, safe, rect, tall };
    expect(cellPixels(view)).toBeGreaterThanOrEqual(cell);

    const asks = asksOf(sight);
    const plan = planBubbles(sight);
    const { plates, door, stocks } = sceneryOf(sight);
    const hud = hudBoxes(width, u, safe);
    expect(plan.orders.size).toBe(asks.length);
    for (const a of asks) {
      const face = faceOf(a, u);
      expect(hud.reduce((sum, k) => sum + cover(k, face), 0)).toBe(0);
      expect(face.x).toBeGreaterThanOrEqual(safe.left);
      expect(face.x + face.w).toBeLessThanOrEqual(width - safe.right);
      expect(face.y).toBeGreaterThanOrEqual(0);
    }

    const wrong: string[] = [];
    const check = (b: Placed, mine: string) => {
      const box = framed(b, BUBBLE.edge * u);
      for (const p of plates) if (cover(box, p.box) > 0) wrong.push(`${mine} 蓋到 ${p.id} 放菜的地方`);
      for (const a of asks)
        if (a.id !== b.id && cover(box, faceOf(a, u)) > 0) wrong.push(`${mine} 蓋到 ${a.id} 的臉`);
      if (door && cover(box, door) > 0) wrong.push(`${mine} 蓋到門`);
      // 最常見的手機大小一定看得到；更窄的畫面排不下時，先保住臉和門
      if (cell === 40 && !notch && stocks.some((k) => cover(box, k) > 0))
        wrong.push(`${mine} 蓋到餐檯還剩幾份`);
      if (hud.some((k) => cover(box, k) > 0)) wrong.push(`${mine} 蓋到按鈕`);
      if (box.x < safe.left || box.x + box.w > width - safe.right || box.y < 0) wrong.push(`${mine} 出界`);
      if (box.y + box.h > height - safe.bottom - railHeight(u)) wrong.push(`${mine} 進食譜欄`);
    };
    for (const b of plan.orders.values()) check(b, b.id);
    expect(wrong).toEqual([]);
    expect(touching(plan.orders.values(), u)).toBe(0);

    // 其中一位改成叫人結帳：一樣不能蓋到別人的泡泡
    for (const [at, pay] of plan.pays) {
      if (pay !== plan.orders.get(at)) check(pay, `${at} 結帳`);
      const others = [...plan.orders].filter(([k]) => k !== at).map(([, b]) => b);
      expect(touching([pay, ...others], u)).toBe(0);
    }
    // 站位滿了，等結帳的和新客人站在同一處
    for (const [at, spare] of plan.spares) {
      expect(isStand(at)).toBe(true);
      expect(touching([spare, ...plan.orders.values()], u)).toBe(0);
    }
    expect(wrong).toEqual([]);
  });
});

describe('換菜單、有人斷線的提示（styles.css 的 .news）', () => {
  it.each(cases)('%s 不蓋到客人的訂單', (_id, { level, map, rect }) => {
    const safe = { top: 0, right: 0, bottom: 0, left: 0 };
    const view = fitKitchen(667, 375, 1, safe, [rect[2], rect[3]], standsIn(level, rect));
    const [one, two] = level.screens ?? [];
    const stacked = one && two && one[1] !== two[1];
    const y = guestsBelow(level) ? 37 : 375 - 48 - (stacked ? 46 : 18) - 27;
    const news = { x: 208, y, w: 250, h: 27 };
    const { orders } = planBubbles({ level, map, view, u: 1, safe, rect });
    expect([...orders.values()].filter((b) => cover(b, news) > 0).map((b) => b.id)).toEqual([]);
  });
});

describe.each(SCREENS)('$name 教學提示在上緣正中間', ({ width, height, notch }) => {
  const u = Math.min(1.8, Math.max(0.9, Math.min(width / 667, height / 375)));
  const safe = { top: 0, right: notch, bottom: notch ? 21 : 0, left: notch };
  const coach = coachBox(width, u, safe);
  it('不蓋到分數、時間和按鈕', () => {
    expect(hudBoxes(width, u, safe).filter((b) => cover(b, coach) > 0)).toEqual([]);
  });
  // 3-3 還鎖著：四位客人站在最上面一排，泡泡沒有別的地方放。等它換新店面時一起排
  const teaching = cases.filter(([, c]) => c.level.teach && c.level.id !== '3-3');
  it.each(teaching)('%s 客人的泡泡會讓開，也不蓋到菜和餐檯', (_id, c) => {
    const { level, map, rect } = c;
    const view = fitKitchen(width, height, u, safe, [rect[2], rect[3]], standsIn(level, rect));
    const tall = level.id === '4-1' ? 0.08 : 0;
    const sight: Sight = { level, map, view, u, safe, rect, tall };
    const { orders, pays } = planBubbles(sight, [coach]);
    for (const b of [...orders.values(), ...pays.values()]) expect(cover(b, coach), b.id).toBe(0);
    const { plates, stocks } = sceneryOf(sight);
    expect([...plates.map((p) => p.box), ...stocks].filter((b) => cover(b, coach) > 0)).toEqual([]);
  });
});
