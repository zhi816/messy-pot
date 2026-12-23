import { describe, expect, it } from 'vitest';
import { cellOf, cellX, cellY, type Grid, standCells, walkable } from '../../src/shared/grid.ts';
import { findPath, lineClear } from '../../src/shared/path.ts';

const grid = (rows: string[]): Grid => ({
  w: rows[0]!.length,
  h: rows.length,
  walk: Uint8Array.from(rows.join('').split(''), (c) => (c === '.' ? 1 : 0)),
});

/** 固定種子的亂數，讓隨機測試可重現 */
const rng = (seed: number) => () => {
  seed = (seed * 1664525 + 1013904223) >>> 0;
  return seed / 2 ** 32;
};

describe('findPath', () => {
  it('繞過障礙，不切過桌角', () => {
    const g = grid(['...', '.#.', '...']);
    const path = findPath(g, [{ cell: 0, cost: 0 }], [8])!;
    expect(path[0]).toBe(0);
    expect(path.at(-1)).toBe(8);
    for (let i = 1; i < path.length; i++) {
      const dx = cellX(g, path[i]!) - cellX(g, path[i - 1]!);
      const dy = cellY(g, path[i]!) - cellY(g, path[i - 1]!);
      if (dx !== 0 && dy !== 0) {
        expect(walkable(g, cellX(g, path[i - 1]!) + dx, cellY(g, path[i - 1]!))).toBe(true);
        expect(walkable(g, cellX(g, path[i - 1]!), cellY(g, path[i - 1]!) + dy)).toBe(true);
      }
    }
  });

  it('走不到時：預設回傳 null，nearest 改走到最近的格子', () => {
    const g = grid(['..#..', '..#..']);
    expect(findPath(g, [{ cell: 0, cost: 0 }], [4])).toBeNull();
    const path = findPath(g, [{ cell: 0, cost: 0 }], [4], true)!;
    expect(cellX(g, path.at(-1)!)).toBe(1);
  });

  it('隨機地圖上的路徑長度等於窮舉的最短距離', () => {
    const random = rng(7);
    for (let round = 0; round < 60; round++) {
      const w = 9;
      const h = 7;
      const rows = Array.from({ length: h }, () =>
        Array.from({ length: w }, () => (random() < 0.28 ? '#' : '.')).join(''),
      );
      const g = grid(rows);
      const from = 0;
      const to = w * h - 1;
      g.walk[from] = 1;
      g.walk[to] = 1;
      // Bellman-Ford 當作對照答案
      const dist = new Array<number>(w * h).fill(Number.POSITIVE_INFINITY);
      dist[from] = 0;
      for (let pass = 0; pass < w * h; pass++) {
        for (let y = 0; y < h; y++)
          for (let x = 0; x < w; x++) {
            if (!walkable(g, x, y)) continue;
            for (let dy = -1; dy <= 1; dy++)
              for (let dx = -1; dx <= 1; dx++) {
                if ((dx === 0 && dy === 0) || !walkable(g, x + dx, y + dy)) continue;
                if (dx && dy && !(walkable(g, x + dx, y) && walkable(g, x, y + dy))) continue;
                const a = cellOf(g, x, y);
                const b = cellOf(g, x + dx, y + dy);
                dist[b] = Math.min(dist[b]!, dist[a]! + (dx && dy ? 362 : 256));
              }
          }
      }
      const path = findPath(g, [{ cell: from, cost: 0 }], [to]);
      if (dist[to] === Number.POSITIVE_INFINITY) {
        expect(path).toBeNull();
        continue;
      }
      let len = 0;
      for (let i = 1; i < path!.length; i++) {
        const diagonal =
          cellX(g, path![i]!) !== cellX(g, path![i - 1]!) && cellY(g, path![i]!) !== cellY(g, path![i - 1]!);
        len += diagonal ? 362 : 256;
      }
      expect(len).toBe(dist[to]);
    }
  });
});

describe('lineClear', () => {
  const g = grid(['.....', '..#..', '.....']);
  it('空曠處直線可走，穿過桌子不行，擦過桌角也不行', () => {
    expect(lineClear(g, 0, 0, 4, 0, 0.3)).toBe(true);
    expect(lineClear(g, 0, 1, 4, 1, 0.3)).toBe(false);
    expect(lineClear(g, 1, 0, 3, 2, 0.3)).toBe(false);
    expect(lineClear(g, 0, 0, 2, 1, 0.3)).toBe(false);
  });
});

describe('standCells', () => {
  it('只列出能站的鄰格，面向工作站', () => {
    const g = grid(['#.#', '.#.', '###']);
    const stands = standCells(g, cellOf(g, 1, 1));
    expect(stands).toEqual([
      { cell: 1, face: 2 },
      { cell: 5, face: 3 },
      { cell: 3, face: 1 },
    ]);
  });
});
