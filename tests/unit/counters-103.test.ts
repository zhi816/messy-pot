import { describe, expect, it } from 'vitest';
import { cellOf, standCells } from '../../src/shared/grid.ts';
import { LEVELS } from '../../src/shared/levels/index.ts';
import { parseLevel } from '../../src/shared/levels/parse.ts';

// 問題 103：1、2 章有些關放東西的檯面不太夠。數量和位置是宇 2027-01-02 同意的。
// 2-4 的檯面由外帶窗 PR #174 放在前排 (9,7)（問題 100）。
const AGREED: Record<string, { total: number; added: [number, number][] }> = {
  '1-3': {
    total: 5,
    added: [
      [5, 7],
      [7, 7],
    ],
  },
  '1-4': { total: 6, added: [[7, 7]] },
  '1-6': {
    total: 6,
    added: [
      [1, 12],
      [0, 6],
    ],
  },
  '2-3': {
    total: 4,
    added: [
      [14, 7],
      [12, 4],
    ],
  },
  '2-4': { total: 5, added: [[9, 7]] },
  '2-5': {
    total: 6,
    added: [
      [6, 3],
      [6, 2],
      [2, 2],
    ],
  },
};

describe('空檯面夠放（問題 103）', () => {
  it.each(Object.entries(AGREED))('%s：數量不能少，新增的每一格都站得到', (id, { total, added }) => {
    const level = LEVELS.find((l) => l.id === id)!;
    const map = parseLevel(level);
    const counters = map.stations.filter((s) => s.kind === 'counter');
    expect(counters.length).toBeGreaterThanOrEqual(total);
    for (const [x, y] of added) {
      const cell = cellOf(map.grid, x, y);
      expect(map.byCell.get(cell)?.kind, `${x},${y}`).toBe('counter');
      expect(standCells(map.grid, cell).length, `${x},${y}`).toBeGreaterThan(0);
    }
  });

  it('2-5 新增的檯面離兩個換區門口至少 3 格，才不會點成換區', () => {
    const level = LEVELS.find((l) => l.id === '2-5')!;
    for (const [x, y] of AGREED['2-5']!.added) {
      for (const [dx, dy] of level.doors!) {
        expect(Math.abs(x - dx) + Math.abs(y - dy), `${x},${y} 和門口 ${dx},${dy}`).toBeGreaterThanOrEqual(3);
      }
    }
  });
});
