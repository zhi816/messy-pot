import { type Cell, cellOf, cellX, cellY, walkable } from '../grid.ts';
import type { LevelMap } from '../levels/types.ts';

/**
 * 帶位（問題 85）：廚師接到候位客人，客人跟在後面，走到桌邊才能讓他們坐下。
 * 距離和位置一律用「格」。伺服器判定和畫面提示共用這裡，兩邊才不會各說各話。
 */

/** 廚師離候位格多近算接到人 */
export const PICKUP_REACH = 1.5;
/** 離桌子或椅子多近（含斜角）才出現「帶到這裡」 */
export const TABLE_REACH = 1.25;
/** 伺服器多容許的距離：客戶端的廚師是預測的，會比伺服器早一點走到 */
export const REACH_SLACK = 0.5;
/** 記住廚師最近走過幾格，客人照著走 */
export const TRAIL_MAX = 10;
/** 客人彼此（和廚師）隔多遠 */
export const FOLLOW_GAP = 0.6;
/** 任兩個人的直線距離至少這麼遠：轉彎、走回頭路時，沿路量夠了也可能還疊在一起 */
export const FOLLOW_APART = 0.5;
/** 太近時再往後找位置，一次退多少 */
const FOLLOW_SCAN = 0.05;

export interface Spot {
  x: number;
  y: number;
}

const diningCell = (map: LevelMap, x: number, y: number): boolean => {
  const [cx, cy] = [Math.round(x), Math.round(y)];
  return walkable(map.grid, cx, cy) && map.floor[cellOf(map.grid, cx, cy)] === 1;
};

/** 站在 (x, y) 的廚師能不能讓客人坐這張桌子：人要在外場地板上，而且夠近 */
export function besideTable(map: LevelMap, x: number, y: number, tid: number, reach = TABLE_REACH): boolean {
  if (!diningCell(map, x, y)) return false;
  return map.stations.some((s) => s.table === tid && Math.max(Math.abs(s.x - x), Math.abs(s.y - y)) <= reach);
}

export const nearHost = (x: number, y: number, hx: number, hy: number, reach = PICKUP_REACH): boolean =>
  Math.hypot(x - hx, y - hy) <= reach;

const nearestCell = (map: LevelMap, cells: readonly Cell[], from: Spot): Cell | null => {
  let best: Cell | null = null;
  let score = Number.POSITIVE_INFINITY;
  for (const c of cells) {
    const d = Math.hypot(cellX(map.grid, c) - from.x, cellY(map.grid, c) - from.y);
    if (d < score) [best, score] = [c, d];
  }
  return best;
};

const around = (map: LevelMap, x: number, y: number): Cell[] =>
  [
    [1, 0],
    [-1, 0],
    [0, 1],
    [0, -1],
  ].flatMap(([dx, dy]) => (diningCell(map, x + dx!, y + dy!) ? [cellOf(map.grid, x + dx!, y + dy!)] : []));

/** 接客人時廚師要走去的格子：客人旁邊、不是別的候位格 */
export function pickupCell(map: LevelMap, from: Spot, host: readonly [number, number]): Cell {
  const free = around(map, host[0], host[1]).filter((c) => !map.hostCells?.includes(c));
  return nearestCell(map, free, from) ?? cellOf(map.grid, host[0], host[1]);
}

/** 要帶客人去這張桌子時，廚師可以站的格子裡離自己最近的 */
export function tableStandCell(map: LevelMap, from: Spot, tid: number): Cell | null {
  const cells = map.stations.filter((s) => s.table === tid).flatMap((s) => around(map, s.x, s.y));
  return nearestCell(map, cells, from);
}

/**
 * 跟在廚師後面的客人各站在哪裡：從廚師現在的位置沿走過的格子往回量。
 * trail 由舊到新，最後一格是廚師目前所在的格子。
 * 走過的路還排不下的人不回傳（畫面讓他們留在原地），所以結果可能比 count 短。
 */
export function followerSpots(map: LevelMap, chef: Spot, trail: readonly Cell[], count: number): Spot[] {
  const points: Spot[] = [
    chef,
    ...trail
      .slice(0, -1)
      .reverse()
      .map((c) => ({ x: cellX(map.grid, c), y: cellY(map.grid, c) })),
  ];
  const along = (distance: number): Spot | null => {
    let left = distance;
    for (let n = 1; n < points.length; n++) {
      const [a, b] = [points[n - 1]!, points[n]!];
      const len = Math.hypot(b.x - a.x, b.y - a.y);
      if (left <= len + 1e-9 && len > 0) {
        return { x: a.x + ((b.x - a.x) * left) / len, y: a.y + ((b.y - a.y) * left) / len };
      }
      left -= len;
    }
    return null;
  };
  const out: Spot[] = [];
  let distance = FOLLOW_GAP;
  while (out.length < count) {
    const spot = along(distance);
    if (!spot) break;
    if ([chef, ...out].every((o) => Math.hypot(o.x - spot.x, o.y - spot.y) >= FOLLOW_APART)) {
      out.push(spot);
      distance += FOLLOW_GAP;
    } else distance += FOLLOW_SCAN;
  }
  return out;
}
