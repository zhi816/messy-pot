/** 格子地圖。格子編號 = y * w + x；格子中心在整數座標。 */
export type Cell = number;

export interface Grid {
  readonly w: number;
  readonly h: number;
  /** 1 = 可以走 */
  readonly walk: Uint8Array;
}

export const cellOf = (g: Grid, x: number, y: number): Cell => y * g.w + x;
export const cellX = (g: Grid, c: Cell): number => c % g.w;
export const cellY = (g: Grid, c: Cell): number => Math.floor(c / g.w);
export const inGrid = (g: Grid, x: number, y: number): boolean => x >= 0 && y >= 0 && x < g.w && y < g.h;
export const walkable = (g: Grid, x: number, y: number): boolean =>
  inGrid(g, x, y) && g.walk[y * g.w + x] === 1;

/** 面向：0 上（-y）、1 右、2 下、3 左 */
export type Facing = 0 | 1 | 2 | 3;
export const FACING_DX = [0, 1, 0, -1] as const;
export const FACING_DY = [-1, 0, 1, 0] as const;

/** 工作站旁可以站的格子（上下左右），與站在那裡要面向的方向 */
export function standCells(g: Grid, station: Cell): { cell: Cell; face: Facing }[] {
  const sx = cellX(g, station);
  const sy = cellY(g, station);
  const out: { cell: Cell; face: Facing }[] = [];
  for (let d = 0; d < 4; d++) {
    const x = sx + FACING_DX[d as Facing];
    const y = sy + FACING_DY[d as Facing];
    if (walkable(g, x, y)) out.push({ cell: cellOf(g, x, y), face: ((d + 2) % 4) as Facing });
  }
  return out;
}
