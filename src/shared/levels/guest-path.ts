import { TICK_HZ } from '../config.ts';
import { cellOf, cellX, cellY } from '../grid.ts';
import type { LevelMap, Station } from './types.ts';

/**
 * 客人進出門的路線與位置計算（純函式，伺服器與客戶端共用）。
 * 規則見 docs/design/ENTRANCE.md §2.1、§2.6、§3。
 */

/**
 * 客人走路速度：每秒 4 格（玩家 4.2 格/秒，體感差不多）。
 * 問題 61：拿掉舊的「整段最久 2.5 秒」上限，路多長就走多久，不再長路衝刺。
 * 進門、去餐檯、回座位、離開四段都用同一個換算。
 */
export const GUEST_WALK_SPEED = 4;
/**
 * 去餐檯那段耐心最多扣這麼久（舊上限 2.5 秒）：走超過的部分不扣耐心，
 * 出發時把耐心截止往後延超過的長度（game.ts advanceBuffetGuest）。
 * 這不是走路時間上限，只是耐心不被長路偷吃的那條線。
 */
export const GUEST_WALK_PATIENCE_TICKS = Math.round(2.5 * TICK_HZ);

/** 同樣距離時的固定尋路順序：右、左、下、上 */
const DIRS: readonly (readonly [number, number])[] = [
  [1, 0],
  [-1, 0],
  [0, 1],
  [0, -1],
];

export type Point2 = readonly [number, number];

/** 距離（格）→ 走路所需 tick（至少 1，沒有上限：照 4 格/秒走完） */
export function guestWalkTicksForDistance(cells: number): number {
  return Math.max(1, Math.round((cells / GUEST_WALK_SPEED) * TICK_HZ));
}

/** 折線總長度（格） */
export function pathDistance(path: readonly Point2[]): number {
  let sum = 0;
  for (let i = 1; i < path.length; i++) {
    sum += Math.hypot(path[i]![0] - path[i - 1]![0], path[i]![1] - path[i - 1]![1]);
  }
  return sum;
}

/** 桌邊／自助餐：從門 E 只走外場地板（,）到指定椅子的最短路線，同長固定右→左→下→上 */
export function guestPathToChair(map: LevelMap, chair: Station): readonly Point2[] {
  if (map.entrance === undefined) return [[chair.x, chair.y]];
  const { grid, floor, entrance } = map;
  const start = entrance.cell;
  const seen = new Uint8Array(grid.w * grid.h);
  const parent = new Int32Array(grid.w * grid.h).fill(-1);
  const queue: number[] = [start];
  seen[start] = 1;
  let head = 0;
  let hit = -1;
  while (head < queue.length) {
    const cur = queue[head++]!;
    const cx = cellX(grid, cur);
    const cy = cellY(grid, cur);
    if (Math.abs(cx - chair.x) + Math.abs(cy - chair.y) === 1) {
      hit = cur;
      break;
    }
    for (const [dx, dy] of DIRS) {
      const nx = cx + dx;
      const ny = cy + dy;
      if (nx < 0 || ny < 0 || nx >= grid.w || ny >= grid.h) continue;
      const nc = cellOf(grid, nx, ny);
      if (seen[nc]) continue;
      if (floor[nc] !== 1 || grid.walk[nc] !== 1) continue;
      seen[nc] = 1;
      parent[nc] = cur;
      queue.push(nc);
    }
  }
  if (hit < 0)
    return [
      [cellX(grid, start), cellY(grid, start)],
      [chair.x, chair.y],
    ];
  const cells: Point2[] = [];
  for (let c = hit; c !== -1; c = parent[c]!) {
    cells.push([cellX(grid, c), cellY(grid, c)]);
  }
  cells.reverse();
  cells.push([chair.x, chair.y]);
  return cells;
}

/** 客人站在這個工作站旁邊可以用的外場地板格（餐檯前、椅子旁） */
export function diningBeside(map: LevelMap, station: Station): number[] {
  const { grid, floor } = map;
  return DIRS.flatMap(([dx, dy]) => {
    const x = station.x + dx;
    const y = station.y + dy;
    if (x < 0 || y < 0 || x >= grid.w || y >= grid.h) return [];
    const cell = cellOf(grid, x, y);
    return floor[cell] === 1 && grid.walk[cell] === 1 ? [cell] : [];
  });
}

/**
 * 只走外場地板的最短折線，從 from 走到 goals 裡最近的一格。走不到是 null。
 */
export function diningPath(
  map: LevelMap,
  from: readonly number[],
  goals: ReadonlySet<number>,
): Point2[] | null {
  const { grid, floor } = map;
  const parent = new Int32Array(grid.w * grid.h).fill(-1);
  const seen = new Uint8Array(grid.w * grid.h);
  const queue = [...from];
  for (const c of queue) seen[c] = 1;
  for (let head = 0; head < queue.length; head++) {
    const cur = queue[head]!;
    if (goals.has(cur)) {
      const out: Point2[] = [];
      for (let c = cur; c !== -1; c = parent[c]!) out.push([cellX(grid, c), cellY(grid, c)]);
      return out.reverse();
    }
    for (const [dx, dy] of DIRS) {
      const x = cellX(grid, cur) + dx;
      const y = cellY(grid, cur) + dy;
      if (x < 0 || y < 0 || x >= grid.w || y >= grid.h) continue;
      const next = cellOf(grid, x, y);
      if (seen[next] || floor[next] !== 1 || grid.walk[next] !== 1) continue;
      seen[next] = 1;
      parent[next] = cur;
      queue.push(next);
    }
  }
  return null;
}

/** 座位（客人坐在上面）以外的工作站，客人站在旁邊 */
const sits = (s: Station): boolean => s.kind === 'chair' || s.kind === 'table';

/** 自己夾菜的客人：座位、餐檯之間怎麼走。座位的端點是椅子本身，餐檯的端點是它前面那一格 */
export function guestPathBetween(map: LevelMap, from: Station, to: Station): readonly Point2[] {
  const found = diningPath(map, diningBeside(map, from), new Set(diningBeside(map, to)));
  if (!found)
    return [
      [from.x, from.y],
      [to.x, to.y],
    ];
  if (sits(from)) found.unshift([from.x, from.y]);
  if (sits(to)) found.push([to.x, to.y]);
  return found;
}

const EPS = 1e-6;

/** 判斷點 p 是否落在線段 (a, b) 上（lane 皆為水平或垂直直線） */
function onSegment(p: Point2, a: Point2, b: Point2): boolean {
  if (Math.abs(a[0] - b[0]) < EPS && Math.abs(p[0] - a[0]) < EPS) {
    return p[1] >= Math.min(a[1], b[1]) - EPS && p[1] <= Math.max(a[1], b[1]) + EPS;
  }
  if (Math.abs(a[1] - b[1]) < EPS && Math.abs(p[1] - a[1]) < EPS) {
    return p[0] >= Math.min(a[0], b[0]) - EPS && p[0] <= Math.max(a[0], b[0]) + EPS;
  }
  return false;
}

/** 櫃檯關：沿 lane 從門走到 standPoint 的折線 */
export function guestPathToStand(lane: readonly Point2[], standPoint: Point2): readonly Point2[] {
  if (lane.length === 0) return [standPoint];
  const out: Point2[] = [lane[0]!];
  for (let i = 0; i + 1 < lane.length; i++) {
    const a = lane[i]!;
    const b = lane[i + 1]!;
    if (onSegment(standPoint, a, b)) {
      if (
        Math.hypot(standPoint[0] - out[out.length - 1]![0], standPoint[1] - out[out.length - 1]![1]) > EPS
      ) {
        out.push(standPoint);
      }
      return out;
    }
    out.push(b);
  }
  out.push(standPoint);
  return out;
}

/** 櫃檯關：挑出離門最遠的空站位索引（同距取索引較大者） */
export function farthestFreeStand(
  lane: readonly Point2[],
  stands: readonly Point2[],
  used: ReadonlySet<number>,
): number | undefined {
  let best: number | undefined;
  let bestDist = -1;
  for (let i = 0; i < stands.length; i++) {
    if (used.has(i)) continue;
    const d = pathDistance(guestPathToStand(lane, stands[i]!));
    if (d >= bestDist) {
      bestDist = d;
      best = i;
    }
  }
  return best;
}

/** 依目前 tick（可為小數）沿路線等速插值客人位置 */
export function guestPosAt(
  path: readonly Point2[],
  openTick: number,
  seatTick: number,
  tick: number,
): { x: number; y: number } {
  if (path.length === 0) return { x: 0, y: 0 };
  if (path.length === 1 || tick <= openTick) return { x: path[0]![0], y: path[0]![1] };
  const total = pathDistance(path);
  const progress = Math.min(1, Math.max(0, (tick - openTick) / Math.max(1, seatTick - openTick)));
  if (progress >= 1 || total <= EPS) {
    const last = path[path.length - 1]!;
    return { x: last[0], y: last[1] };
  }
  let left = progress * total;
  for (let i = 1; i < path.length; i++) {
    const a = path[i - 1]!;
    const b = path[i]!;
    const len = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (left <= len || i === path.length - 1) {
      const r = len > EPS ? Math.min(1, left / len) : 1;
      return { x: a[0] + (b[0] - a[0]) * r, y: a[1] + (b[1] - a[1]) * r };
    }
    left -= len;
  }
  const last = path[path.length - 1]!;
  return { x: last[0], y: last[1] };
}
