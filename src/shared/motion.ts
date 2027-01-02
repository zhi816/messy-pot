import { MOTION, Q, TICK_HZ } from './config.ts';
import { type Cell, cellOf, cellX, cellY, type Facing, type Grid, standCells, walkable } from './grid.ts';
import { findPath, lineClear } from './path.ts';

/**
 * 角色移動＝「從哪個 tick 開始、沿哪些點走」。只要這兩樣一致，任何人在任何 tick 都能算出
 * 同一個位置，所以移動途中不必傳座標（docs/tech/NETWORK.md §2）。
 */
export interface Walk {
  /** 起點 tick */
  k: number;
  /** 路徑點 [x0,y0,x1,y1,…]，單位 1/256 格 */
  p: number[];
}

export interface Motion {
  /** 靜止時的位置；走路時是路徑起點。單位 1/256 格 */
  x: number;
  y: number;
  /** 靜止時的面向；null = 維持最後走路的方向 */
  f: Facing | null;
  w: Walk | null;
}

export interface Pose {
  x: number;
  y: number;
  moving: boolean;
  /** 前進方向（未正規化）；靜止且沒有面向時為 0,0 */
  dx: number;
  dy: number;
}

const STEP = (MOTION.speed * Q) / TICK_HZ; // 每 tick 走幾個單位
/** 起點是量化過的座標，容許比正常半徑少一點，避免剛好卡在邊界 */
const START_RADIUS = MOTION.radius - 0.02;

export const motionAtCell = (g: Grid, c: Cell, f: Facing | null = 2): Motion => ({
  x: cellX(g, c) * Q,
  y: cellY(g, c) * Q,
  f,
  w: null,
});

/** 用 sqrt 而不是 hypot：hypot 的精度各引擎不同，會讓客戶端和伺服器算出不同的抵達 tick */
const distance = (dx: number, dy: number) => Math.sqrt(dx * dx + dy * dy);
const segment = (p: number[], i: number) => distance(p[i + 2]! - p[i]!, p[i + 3]! - p[i + 1]!);

export function walkLength(w: Walk): number {
  let sum = 0;
  for (let i = 0; i + 3 < w.p.length; i += 2) sum += segment(w.p, i);
  return sum;
}

/** 走完的 tick（整數，抵達後的第一個 tick） */
export const arrivalTick = (w: Walk): number => w.k + Math.ceil(walkLength(w) / STEP);

/** tick 可以是小數（畫面用）；座標單位 1/256 格 */
export function poseAt(m: Motion, tick: number): Pose {
  const w = m.w;
  if (!w) {
    const dx = m.f === 1 ? 1 : m.f === 3 ? -1 : 0;
    const dy = m.f === 2 ? 1 : m.f === 0 ? -1 : 0;
    return { x: m.x, y: m.y, moving: false, dx, dy };
  }
  let left = Math.max(0, tick - w.k) * STEP;
  let dx = 0;
  let dy = 0;
  for (let i = 0; i + 3 < w.p.length; i += 2) {
    const len = segment(w.p, i);
    if (len === 0) continue;
    dx = w.p[i + 2]! - w.p[i]!;
    dy = w.p[i + 3]! - w.p[i + 1]!;
    if (left < len) {
      const t = left / len;
      return { x: w.p[i]! + dx * t, y: w.p[i + 1]! + dy * t, moving: true, dx, dy };
    }
    left -= len;
  }
  const n = w.p.length;
  return { x: w.p[n - 2]!, y: w.p[n - 1]!, moving: false, dx, dy };
}

/** 走到了就收掉路徑，變回靜止 */
export function settle(m: Motion, tick: number): Motion {
  if (!m.w || tick < arrivalTick(m.w)) return m;
  const n = m.w.p.length;
  return { x: m.w.p[n - 2]!, y: m.w.p[n - 1]!, f: m.f, w: null };
}

/** 平常就是所在的格子；被移動的流理台壓到時，改從最近的空地出發 */
function startCell(g: Grid, x: number, y: number): Cell | null {
  const cx = Math.round(x / Q);
  const cy = Math.round(y / Q);
  if (walkable(g, cx, cy)) return cellOf(g, cx, cy);
  let best: Cell | null = null;
  let bestDistance = Number.POSITIVE_INFINITY;
  for (let c = 0; c < g.walk.length; c++) {
    if (g.walk[c] !== 1) continue;
    const d = distance(cellX(g, c) * Q - x, cellY(g, c) * Q - y);
    if (d < bestDistance) {
      best = c;
      bestDistance = d;
    }
  }
  return best;
}

function plan(
  g: Grid,
  m: Motion,
  goals: Cell[],
  tick: number,
  nearest: boolean,
): { m: Motion; end: Cell } | null {
  const pose = poseAt(m, tick);
  const x = Math.round(pose.x);
  const y = Math.round(pose.y);
  const from = startCell(g, x, y);
  if (from === null) return null;
  const cost = Math.round(distance(x - cellX(g, from) * Q, y - cellY(g, from) * Q));
  const cells = findPath(g, [{ cell: from, cost }], goals, nearest);
  if (!cells) return null;

  // 拉直：能直線走到更後面的點就略過中間的格子
  const px = [x, ...cells.map((c) => cellX(g, c) * Q)];
  const py = [y, ...cells.map((c) => cellY(g, c) * Q)];
  const p = [x, y];
  let at = 0;
  while (at < px.length - 1) {
    let next = at + 1;
    for (let j = px.length - 1; j > at + 1; j--) {
      const r = at === 0 ? START_RADIUS : MOTION.radius;
      if (lineClear(g, px[at]! / Q, py[at]! / Q, px[j]! / Q, py[j]! / Q, r)) {
        next = j;
        break;
      }
    }
    if (px[next] !== p[p.length - 2] || py[next] !== p[p.length - 1]) p.push(px[next]!, py[next]!);
    at = next;
  }
  const end = cells[cells.length - 1]!;
  return { m: { x, y, f: m.f, w: p.length > 2 ? { k: tick, p } : null }, end };
}

/** 點地板：走到該格；走不到就走到最近的可達格 */
export function planMove(g: Grid, m: Motion, target: Cell, tick: number): Motion | null {
  if (target < 0 || target >= g.w * g.h) return null;
  const r = plan(g, m, [target], tick, true);
  if (!r) return null;
  return { ...r.m, f: r.m.w ? null : m.f };
}

/** 點工作站：走到旁邊並面向它。arrive = 可以動手的 tick。走不到回傳 null。 */
export function planInteract(
  g: Grid,
  m: Motion,
  station: Cell,
  tick: number,
): { m: Motion; arrive: number } | null {
  return planInteractCells(g, m, [station], tick);
}

/** 點可從多格互動的工作站（如椅子與其相鄰桌面）：走到最近的鄰格並面向它 */
export function planInteractCells(
  g: Grid,
  m: Motion,
  stations: readonly Cell[],
  tick: number,
): { m: Motion; arrive: number } | null {
  const byCell = new Map<Cell, { cell: Cell; face: 0 | 1 | 2 | 3 }>();
  for (const station of stations) {
    for (const s of standCells(g, station)) if (!byCell.has(s.cell)) byCell.set(s.cell, s);
  }
  const stands = [...byCell.values()];
  if (stands.length === 0) return null;
  const r = plan(
    g,
    m,
    stands.map((s) => s.cell),
    tick,
    false,
  );
  if (!r) return null;
  const face = byCell.get(r.end)!.face;
  const next: Motion = { ...r.m, f: face };
  return { m: next, arrive: next.w ? arrivalTick(next.w) : tick };
}

/** 剩下的路是否還走得通（地形改變後檢查） */
export function pathClear(g: Grid, m: Motion, tick: number): boolean {
  const pose = poseAt(m, tick);
  const here = { x: pose.x / Q, y: pose.y / Q };
  if (!walkable(g, Math.round(here.x), Math.round(here.y))) return false;
  if (!m.w || !pose.moving) return true;
  const p = m.w.p;
  // 找出目前在第幾段：從那一段的終點往後都要檢查
  let left = Math.max(0, tick - m.w.k) * STEP;
  let i = 0;
  while (i + 3 < p.length && left >= segment(p, i)) {
    left -= segment(p, i);
    i += 2;
  }
  let { x, y } = here;
  for (let j = i + 2; j + 1 < p.length; j += 2) {
    const nx = p[j]! / Q;
    const ny = p[j + 1]! / Q;
    if (!lineClear(g, x, y, nx, ny, START_RADIUS)) return false;
    x = nx;
    y = ny;
  }
  return true;
}

/** 目前所在的格子（四捨五入） */
export function cellAt(g: Grid, m: Motion, tick: number): Cell {
  const pose = poseAt(m, tick);
  return cellOf(g, Math.round(pose.x / Q), Math.round(pose.y / Q));
}

export const sameMotion = (a: Motion, b: Motion): boolean => {
  if (a.f !== b.f) return false;
  if (!a.w || !b.w) return !a.w && !b.w && a.x === b.x && a.y === b.y;
  if (a.w.k !== b.w.k || a.w.p.length !== b.w.p.length) return false;
  return a.w.p.every((v, i) => v === b.w!.p[i]);
};
