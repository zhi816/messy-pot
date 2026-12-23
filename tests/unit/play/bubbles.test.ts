import { describe, expect, it } from 'vitest';
import {
  type Ask,
  type Box,
  BUBBLE,
  cover,
  framed,
  freest,
  hudBoxes,
  orderWidth,
  type Placed,
  payWidth,
  placeBubbles,
} from '../../../src/client/play/model/bubbles.ts';
import {
  fitView,
  kitchenPad,
  project,
  railHeight,
  worldX,
  worldZ,
} from '../../../src/client/play/model/view.ts';
import { seatOf } from '../../../src/client/play/scene/kitchen.ts';
import { LEVELS } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';
import { RULES } from '../../../src/shared/sim/rules.ts';

const area: Box = { x: 7, y: 7, w: 653, h: 300 };
const guest = (id: string, x: number, y: number, more: Partial<Ask> = {}): Ask => ({
  id,
  x,
  y,
  chin: y + 22,
  w: 62,
  h: 32,
  toward: 'above',
  left: 0.5,
  ...more,
});
const place = (asks: Ask[], more: { hud?: Box[]; faces?: Box[]; before?: Map<string, Placed> } = {}) =>
  new Map(placeBubbles(asks, { area, hud: [], faces: [], ...more }).map((b) => [b.id, b]));
const touching = (all: Iterable<Placed>) => {
  const boxes = [...all].map((b) => framed(b));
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
  it('只有一位客人：放在他自己的桌子那一側，尖角碰得到他', () => {
    const above = place([guest('o1', 300, 200)]).get('o1')!;
    expect(above.side).toBe('above');
    expect(above.y + above.h).toBeLessThan(200);
    expect(above.x + above.w / 2).toBeCloseTo(300);
    const left = place([guest('o1', 500, 150, { toward: 'left' })]).get('o1')!;
    expect(left.side).toBe('left');
    expect(left.x + left.w).toBeLessThan(500);
  });

  it('頭左右差 102 或上下差 41 以上，兩道菜的泡泡也不會碰在一起', () => {
    const wide = { w: orderWidth(2) };
    expect(touching(place([guest('a', 250, 200, wide), guest('b', 352, 200, wide)]).values())).toBe(0);
    const side = { ...wide, toward: 'left' as const };
    expect(touching(place([guest('a', 500, 100, side), guest('b', 500, 141, side)]).values())).toBe(0);
  });

  it('太近的時候往外疊一層，不會互相蓋住', () => {
    const three = [250, 295, 340].map((x, i) => guest(`o${i}`, x, 220));
    expect(touching(place(three).values())).toBe(0);
  });

  it('不蓋住角落的分數和按鈕，也不跑出畫面', () => {
    const hud = hudBoxes(667, 1, { top: 0, right: 0, bottom: 0, left: 0 });
    for (const b of place([guest('a', 60, 60), guest('b', 640, 70)], { hud }).values()) {
      expect(hud.reduce((sum, h) => sum + cover(b, h), 0)).toBe(0);
      expect(b.x).toBeGreaterThanOrEqual(area.x);
      expect(b.x + b.w).toBeLessThanOrEqual(area.x + area.w);
      expect(b.y).toBeGreaterThanOrEqual(area.y);
    }
  });

  it('不蓋住隔壁客人的臉', () => {
    const face = { x: 288, y: 168, w: 24, h: 22 };
    expect(cover(place([guest('a', 300, 210)], { faces: [face] }).get('a')!, face)).toBe(0);
  });

  it('又來一位客人時，放得下的話原本的泡泡不搬家', () => {
    const [a, b] = [guest('a', 250, 220, { left: 0.4 }), guest('b', 320, 220, { left: 0.6 })];
    const before = place([a, b]);
    const after = place([a, b, guest('c', 470, 220, { left: 1 })], { before });
    expect(after.get('a')).toEqual(before.get('a'));
    expect(after.get('b')).toEqual(before.get('b'));
  });

  it('名牌挑沒被擋到的位置，差不多就不換', () => {
    const at = (x: number) => ({ x, y: 0, w: 30, h: 15 });
    expect(freest([at(0), at(100)], [])).toBe(0);
    expect(freest([at(0), at(100)], [at(0)])).toBe(1);
    expect(freest([at(0), at(100)], [], 1)).toBe(1);
  });
});

/** 每一關坐滿的時候：最多的單、每張兩道菜 */
describe.each([
  [667, 375, 0],
  [852, 393, 59],
  [667, 325, 0],
])('%i×%i 每一關坐滿', (width, height, notch) => {
  const u = Math.min(1.8, Math.max(0.9, Math.min(width / 667, height / 375)));
  const safe = { top: 0, right: notch, bottom: notch ? 21 : 0, left: notch };
  it.each(LEVELS.map((l) => [l.id, l] as const))('%s 泡泡不蓋住介面、不超出畫面', (_, level) => {
    const map = parseLevel(level);
    const { w, h } = map.grid;
    const view = fitView(width, height, kitchenPad(height, u, safe), w, h);
    const seats = map.stations.filter((s) => s.kind === 'table' || s.kind === 'serve');
    const asks = seats.slice(0, RULES.limit(4)).map((s, i): Ask => {
      const seat = seatOf(map, s);
      const up = seat.y + (s.kind === 'serve' ? 0.2 : 0);
      const at = (y: number) => project(view, worldX(w, s.x) + seat.x, up + y, worldZ(h, s.y) + seat.z);
      const [dx, dz] = [Math.sin(seat.ry), Math.cos(seat.ry)];
      const toward = Math.abs(dx) > Math.abs(dz) ? (dx > 0 ? 'right' : 'left') : dz > 0 ? 'below' : 'above';
      return {
        id: `o${i}`,
        x: at(0.9).x,
        y: at(0.9).y,
        chin: at(0.42).y,
        w: orderWidth(2) * u,
        h: BUBBLE.h * u,
        toward,
        left: i / 5,
      };
    });
    const inside = {
      x: safe.left + 7,
      y: 7,
      w: width - safe.left - safe.right - 14,
      h: height - safe.bottom - railHeight(u) - 25 * u,
    };
    const hud = hudBoxes(width, u, safe);
    const faces = asks.map((a) => ({ x: a.x - 12 * u, y: a.y, w: 24 * u, h: a.chin - a.y }));
    const placed = placeBubbles(asks, { area: inside, hud, faces });
    expect(placed).toHaveLength(asks.length);
    for (const b of placed) {
      expect(hud.reduce((sum, x) => sum + cover(b, x), 0)).toBe(0);
      expect(b.x).toBeGreaterThanOrEqual(inside.x - 0.01);
      expect(b.x + b.w).toBeLessThanOrEqual(inside.x + inside.w + 0.01);
      expect(b.y).toBeGreaterThanOrEqual(inside.y - 0.01);
    }
    expect(touching(placed)).toBe(0);
  });
});
