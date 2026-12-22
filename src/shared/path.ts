import { Q } from './config.ts';
import { type Cell, cellOf, cellX, cellY, type Grid, walkable } from './grid.ts';

/**
 * A* 尋路。客戶端（預測）與伺服器（權威）執行同一份程式，必須完全可重現：
 * 成本用整數、同分時用固定規則決定先後，不依賴物件順序或亂數。
 */
const STRAIGHT = Q; // 256
const DIAGONAL = 362; // ≈ 256 × √2

export interface PathStart {
  cell: Cell;
  /** 從目前位置走到這格中心的成本（1/256 格） */
  cost: number;
}

const octile = (dx: number, dy: number): number => {
  const a = Math.abs(dx);
  const b = Math.abs(dy);
  return a > b ? a * STRAIGHT + b * (DIAGONAL - STRAIGHT) : b * STRAIGHT + a * (DIAGONAL - STRAIGHT);
};

/**
 * 從任一起點走到任一目標。回傳經過的格子（含起點格）。
 * nearest = true 時，走不到就改走到最靠近目標的可達格子；否則回傳 null。
 */
export function findPath(g: Grid, starts: PathStart[], goals: Cell[], nearest = false): Cell[] | null {
  if (goals.length === 0) return null;
  const size = g.w * g.h;
  const cost = new Float64Array(size).fill(Number.POSITIVE_INFINITY);
  const from = new Int32Array(size).fill(-1);
  const closed = new Uint8Array(size);
  const open: Cell[] = [];

  const guess = (c: Cell): number => {
    const x = cellX(g, c);
    const y = cellY(g, c);
    let best = Number.POSITIVE_INFINITY;
    for (const goal of goals) best = Math.min(best, octile(cellX(g, goal) - x, cellY(g, goal) - y));
    return best;
  };

  for (const s of starts) {
    if (g.walk[s.cell] !== 1) continue;
    if (s.cost < cost[s.cell]!) {
      cost[s.cell] = s.cost;
      if (!open.includes(s.cell)) open.push(s.cell);
    }
  }

  let bestCell = -1;
  let bestGuess = Number.POSITIVE_INFINITY;
  let bestCost = Number.POSITIVE_INFINITY;

  while (open.length > 0) {
    // 廚房最多兩三百格，線性掃描比堆積簡單，也更容易保證同分時的順序
    let at = 0;
    let atF = Number.POSITIVE_INFINITY;
    let atH = Number.POSITIVE_INFINITY;
    for (let i = 0; i < open.length; i++) {
      const c = open[i]!;
      const h = guess(c);
      const f = cost[c]! + h;
      if (f < atF || (f === atF && (h < atH || (h === atH && c < open[at]!)))) {
        at = i;
        atF = f;
        atH = h;
      }
    }
    const cur = open.splice(at, 1)[0]!;
    closed[cur] = 1;

    if (atH < bestGuess || (atH === bestGuess && cost[cur]! < bestCost)) {
      bestCell = cur;
      bestGuess = atH;
      bestCost = cost[cur]!;
    }
    if (atH === 0) break;

    const x = cellX(g, cur);
    const y = cellY(g, cur);
    for (let dy = -1; dy <= 1; dy++) {
      for (let dx = -1; dx <= 1; dx++) {
        if (dx === 0 && dy === 0) continue;
        if (!walkable(g, x + dx, y + dy)) continue;
        // 斜走不能切過桌角
        if (dx !== 0 && dy !== 0 && !(walkable(g, x + dx, y) && walkable(g, x, y + dy))) continue;
        const next = cellOf(g, x + dx, y + dy);
        if (closed[next]) continue;
        const total = cost[cur]! + (dx !== 0 && dy !== 0 ? DIAGONAL : STRAIGHT);
        if (total < cost[next]!) {
          if (cost[next] === Number.POSITIVE_INFINITY) open.push(next);
          cost[next] = total;
          from[next] = cur;
        }
      }
    }
  }

  if (bestCell < 0 || (bestGuess > 0 && !nearest)) return null;
  const path: Cell[] = [];
  for (let c = bestCell; c >= 0; c = from[c]!) path.push(c);
  return path.reverse();
}

/** 從 (x0,y0) 直線走到 (x1,y1)，半徑 r 的角色會不會碰到擋住的格子（座標單位：格） */
export function lineClear(g: Grid, x0: number, y0: number, x1: number, y1: number, r: number): boolean {
  const half = 0.5 + r;
  const minX = Math.floor(Math.min(x0, x1) - half);
  const maxX = Math.ceil(Math.max(x0, x1) + half);
  const minY = Math.floor(Math.min(y0, y1) - half);
  const maxY = Math.ceil(Math.max(y0, y1) + half);
  for (let y = minY; y <= maxY; y++) {
    for (let x = minX; x <= maxX; x++) {
      if (!walkable(g, x, y) && segmentHitsBox(x0, y0, x1, y1, x, y, half)) return false;
    }
  }
  return true;
}

function segmentHitsBox(
  x0: number,
  y0: number,
  x1: number,
  y1: number,
  cx: number,
  cy: number,
  half: number,
): boolean {
  let near = 0;
  let far = 1;
  for (const [p, d, c] of [
    [x0, x1 - x0, cx],
    [y0, y1 - y0, cy],
  ] as const) {
    const lo = c - half - p;
    const hi = c + half - p;
    if (d === 0) {
      if (lo >= 0 || hi <= 0) return false;
      continue;
    }
    const a = lo / d;
    const b = hi / d;
    near = Math.max(near, Math.min(a, b));
    far = Math.min(far, Math.max(a, b));
    if (near >= far) return false;
  }
  return true;
}
