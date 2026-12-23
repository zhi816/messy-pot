import { describe, expect, it } from 'vitest';
import { stepAside } from '../../../src/client/play/model/crowd.ts';
import type { Grid } from '../../../src/shared/grid.ts';

const room = (rows: string[]): Grid => ({
  w: rows[0]!.length,
  h: rows.length,
  walk: Uint8Array.from([...rows.join('')].map((c) => (c === '.' ? 1 : 0))),
});
const open = room(['.....', '.....', '.....']);
const at = (seat: number, x: number, y: number, moving = false) => ({ seat, x, y, moving });

/** 畫面上每個人實際站的位置 */
const seen = (chefs: ReturnType<typeof at>[], me: number, grid = open) => {
  const aside = stepAside(chefs, me, grid);
  return chefs.map((c) => ({ x: c.x + (aside.get(c.seat)?.x ?? 0), y: c.y + (aside.get(c.seat)?.y ?? 0) }));
};

describe('站在同一格的人在畫面上錯開', () => {
  it('四個人站同一格：自己不動，每兩個人都看得到彼此', () => {
    const chefs = [0, 1, 2, 3].map((s) => at(s, 2, 1));
    const spots = seen(chefs, 2);
    expect(spots[2]).toEqual({ x: 2, y: 1 });
    for (let a = 0; a < 4; a++) {
      for (let b = a + 1; b < 4; b++) {
        expect(Math.hypot(spots[a]!.x - spots[b]!.x, spots[a]!.y - spots[b]!.y)).toBeGreaterThan(0.45);
      }
    }
  });

  it('隔一格就不動；走路中的人不讓，也不會讓別人閃開', () => {
    expect(stepAside([at(0, 1, 1), at(1, 2, 1)], 0, open).size).toBe(0);
    expect(stepAside([at(0, 1, 1), at(1, 1, 1, true)], 0, open).size).toBe(0);
  });

  it('旁邊是檯子就往有地板的那邊讓', () => {
    const narrow = room(['###', '#.#', '#.#']);
    expect(stepAside([at(0, 1, 1), at(1, 1, 1)], 0, narrow).get(1)!.y).toBeCloseTo(0.46);
    // 四面都是檯子也要錯開，不能疊在一起
    expect(stepAside([at(0, 1, 1), at(1, 1, 1)], 0, room(['###', '#.#', '###'])).get(1)!.x).toBeCloseTo(0.46);
  });
});
