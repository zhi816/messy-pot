import foodsJson from '../../../../assets/glb/ingredients/foods.json' with { type: 'json' };
import type { LevelDef, LevelMap, Station, TableDef } from '../../../shared/levels/types.ts';
import { recipeOf } from '../../../shared/recipes.ts';
import { TILE } from './view.ts';

/**
 * 餐桌上的盤子、髒盤與小費位置計算。純計算，不碰 three.js。
 * 尺寸取自實際模型（assets/glb/ingredients/foods.json × kit.plate 1.2）與 scene/play-view.ts 的 coins()，
 * 桌面範圍對齊 scene/kitchen.ts 的 multiTableShape() / tableShape()。
 *
 * 每張桌子先依所有座位做固定分區（Voronoi 交集桌面 V_i ∩ T）：
 * 每個座位的 1 道、2 道、髒盤＋小費都只排在自己的分區內（含半徑邊距），
 * 所以不管鄰座現在是什麼狀態，同桌任意組合都不會互撞、也不會超出桌面。
 * 唯一例外是相鄰兩邊共坐 1×1 方桌（如 5-2#2），各點 2 道時排成 2×2（斜對角離兩位客人一樣遠）。
 */

/** 盤子畫到場上時的縮放倍率（與 scene/kit.ts 的 kit.plate 相同） */
export const PLATE_SCALE = 1.2;
/** ware_plate 實際畫出直徑（公尺：foods.json size[0] 0.338 × 1.2 = 0.4056） */
export const PLATE_DIAMETER = foodsJson.items.ware_plate.size[0]! * PLATE_SCALE;
/** 兩層髒盤疊放時的外緣直徑（公尺：比單盤偏移約 0.0124） */
export const DIRTY_PAIR_DIAMETER = PLATE_DIAMETER + 0.0124;
/** ware_plates_dirty 實際畫出直徑（公尺：foods.json size[0] 0.392 × 1.2 = 0.4704） */
export const DIRTY_STACK_DIAMETER = foodsJson.items.ware_plates_dirty.size[0]! * PLATE_SCALE;
/** 向後相容別名：3 個以上髒盤的直徑 */
export const DIRTY_PLATE_DIAMETER = DIRTY_STACK_DIAMETER;
/** 依髒盤數量回傳實際畫出的直徑（公尺） */
export const dirtyDiameter = (count: number): number =>
  count >= 3 ? DIRTY_STACK_DIAMETER : count === 2 ? DIRTY_PAIR_DIAMETER : PLATE_DIAMETER;
/** coins() 三枚半徑 0.075 硬幣排在 x = ±0.05，外緣半徑 = 0.05 + 0.075 */
export const TIP_RADIUS = 0.125;
/** 一般桌子盤子最小縮放（不得比原本兩道菜的 0.72 倍更小） */
export const MIN_TABLE_PLATE_SCALE = 0.72;
/** 極窄 1×1 雙人桌（1-6#0 小圓桌、5-2#2 相鄰邊方桌）允許的最小縮放 */
export const TIGHT_TABLE_PLATE_SCALE = 0.65;
/** 桌上單道菜最大縮放 */
export const MAX_TABLE_PLATE_SCALE = 0.95;

const ROUND_KINDS = new Set(['round', 'banquet', 'big-round']);
/** 圓桌／矩形桌邊緣內縮與盤間最小縫隙（公尺） */
const EDGE_MARGIN = 0.002;
const PLATE_GAP = 0.004;
/** 由大到小嘗試的候選縮放（一般桌不低於 MIN_TABLE_PLATE_SCALE；緊桌可到 TIGHT_TABLE_PLATE_SCALE） */
const MULTI_SCALES = [0.85, 0.8, 0.76, MIN_TABLE_PLATE_SCALE] as const;
const TIGHT_MULTI_SCALES = [0.85, 0.8, 0.76, MIN_TABLE_PLATE_SCALE, 0.68, TIGHT_TABLE_PLATE_SCALE] as const;
const SINGLE_SCALES = [MAX_TABLE_PLATE_SCALE, 0.9, 0.85, 0.8, 0.76, MIN_TABLE_PLATE_SCALE] as const;
const EPS = 1e-6;
const CHECK_EPS = 1e-4;

/** 這一關單張訂單最多幾道菜（含飲料，對應 TABLE_LOAD.md 的「每位最多幾道」） */
export function maxOrderDishes(level: LevelDef): number {
  let max = 1;
  for (const order of [...level.cycle, ...(level.change?.orderCycle ?? [])]) {
    if (order.length > max) max = order.length;
  }
  return max;
}

/** 這一關單張訂單在桌上實際佔幾個盤子（自助餐同位合拼 1 盤；不含飲料／冰淇淋等無容器項目） */
export function maxPlateCount(level: LevelDef): number {
  let max = 1;
  for (const order of [...level.cycle, ...(level.change?.orderCycle ?? [])]) {
    const plated = order.filter((id) => recipeOf(id).container !== null).length;
    const count = level.service === 'buffet' ? Math.min(1, plated) : plated;
    if (count > max) max = count;
  }
  return max;
}

export interface TableSurface {
  kind: 'ellipse' | 'rect';
  /** 桌心座標（公尺，格座標 × TILE） */
  cx: number;
  cz: number;
  /** 橢圓半軸或矩形半寬／半深（公尺） */
  rx: number;
  rz: number;
}

export interface PlateSpot {
  /** 相對座位那一格中心的位移（公尺），與 seats.ts 的 plateOf 同慣例 */
  x: number;
  z: number;
  scale: number;
}

export interface TableExtras {
  dirty: PlateSpot;
  tip: { x: number; z: number };
}

interface SeatBasis {
  seat: Station;
  /** 座位格中心（公尺） */
  sx: number;
  sz: number;
  /** 桌邊理想錨點（公尺，從座位往桌心方向切進桌面內緣） */
  ex: number;
  ez: number;
  /** 由座位指向桌子的單位向量（正交軸） */
  nx: number;
  nz: number;
  /** 沿著座位面前桌邊的切向量（左→右） */
  tx: number;
  tz: number;
}

interface DiskBody {
  x: number;
  z: number;
  ix: number;
  iz: number;
  radius: number;
}

const colRow = (map: LevelMap, cell: number): [number, number] => [
  cell % map.grid.w,
  Math.floor(cell / map.grid.w),
];

function findTableDef(level: LevelDef, map: LevelMap, seat: Station): TableDef | undefined {
  if (seat.table !== undefined && level.tables?.[seat.table]) return level.tables[seat.table];
  if (seat.tableCell !== undefined && level.tables) {
    const [tx, ty] = colRow(map, seat.tableCell);
    return level.tables.find(
      (t) => tx >= t.at[0] && tx < t.at[0] + t.size[0] && ty >= t.at[1] && ty < t.at[1] + t.size[1],
    );
  }
  return undefined;
}

/** 取得這張座位的桌面幾何（公尺），與 kitchen.ts 的 multiTableShape() / tableShape() 一致 */
export function tableSurface(level: LevelDef, map: LevelMap, seat: Station): TableSurface {
  const def = findTableDef(level, map, seat);
  if (def) {
    const [tw, th] = def.size;
    const cx = (def.at[0] + (tw - 1) / 2) * TILE;
    const cz = (def.at[1] + (th - 1) / 2) * TILE;
    if (ROUND_KINDS.has(def.kind)) {
      return { kind: 'ellipse', cx, cz, rx: tw * TILE * 0.45, rz: th * TILE * 0.45 };
    }
    return {
      kind: 'rect',
      cx,
      cz,
      rx: (tw * TILE - 0.08) / 2,
      rz: (th * TILE - 0.08) / 2,
    };
  }
  const [tx, ty] = seat.tableCell !== undefined ? colRow(map, seat.tableCell) : [seat.x, seat.y];
  return { kind: 'ellipse', cx: tx * TILE, cz: ty * TILE, rx: 0.34, rz: 0.34 };
}

/** 檢查半徑 radius 的圓是否整個落在桌面裡面（橢圓以 36 點圓周精確檢查） */
export function circleInsideTable(
  surface: TableSurface,
  wx: number,
  wz: number,
  radius: number,
  eps = CHECK_EPS,
): boolean {
  const dx = wx - surface.cx;
  const dz = wz - surface.cz;
  if (surface.kind === 'rect') {
    return Math.abs(dx) + radius <= surface.rx + eps && Math.abs(dz) + radius <= surface.rz + eps;
  }
  const invRx = 1 / surface.rx;
  const invRz = 1 / surface.rz;
  // 圓的外接正方形整個在橢圓裡，36 點一定全部在裡面，不用逐點算
  const qx = (Math.abs(dx) + radius) * invRx;
  const qz = (Math.abs(dz) + radius) * invRz;
  if (qx * qx + qz * qz <= 1) return true;
  for (const [cos, sin] of RIM) {
    const px = (dx + cos * radius) * invRx;
    const pz = (dz + sin * radius) * invRz;
    if (px * px + pz * pz > 1 + eps) return false;
  }
  return true;
}

/** 圓周上 36 個檢查點的方向 */
const RIM: readonly (readonly [number, number])[] = Array.from({ length: 36 }, (_, i) => {
  const a = (i / 36) * Math.PI * 2;
  return [Math.cos(a), Math.sin(a)] as const;
});

/** 把圓心夾回桌面內（對矩形為精確夾取，對橢圓縮到使整顆圓周都在內） */
function clampCircleIntoTable(
  surface: TableSurface,
  wx: number,
  wz: number,
  radius: number,
  margin: number,
): { x: number; z: number } {
  const r = radius + margin;
  if (surface.kind === 'rect') {
    const maxX = Math.max(0, surface.rx - r);
    const maxZ = Math.max(0, surface.rz - r);
    return {
      x: surface.cx + Math.max(-maxX, Math.min(maxX, wx - surface.cx)),
      z: surface.cz + Math.max(-maxZ, Math.min(maxZ, wz - surface.cz)),
    };
  }
  const effMargin = margin > 0 && circleInsideTable(surface, surface.cx, surface.cz, r, 0) ? r : radius;
  if (circleInsideTable(surface, wx, wz, effMargin, 0)) return { x: wx, z: wz };
  const dx = wx - surface.cx;
  const dz = wz - surface.cz;
  let lo = 0;
  let hi = 1;
  for (let i = 0; i < 12; i++) {
    const mid = (lo + hi) * 0.5;
    if (circleInsideTable(surface, surface.cx + dx * mid, surface.cz + dz * mid, effMargin, 0)) lo = mid;
    else hi = mid;
  }
  return { x: surface.cx + dx * lo, z: surface.cz + dz * lo };
}

function tableSeats(map: LevelMap, seat: Station): Station[] {
  if (seat.kind !== 'chair') return [seat];
  if (seat.table !== undefined) {
    return map.stations
      .filter((s) => s.kind === 'chair' && s.table === seat.table)
      .sort((a, b) => a.id.localeCompare(b.id));
  }
  if (seat.tableCell !== undefined) {
    return map.stations
      .filter((s) => s.kind === 'chair' && s.tableCell === seat.tableCell)
      .sort((a, b) => a.id.localeCompare(b.id));
  }
  return [seat];
}

function seatBasis(map: LevelMap, surface: TableSurface, seat: Station): SeatBasis {
  const sx = seat.x * TILE;
  const sz = seat.y * TILE;
  const [tcx, tcz] =
    seat.tableCell !== undefined
      ? (() => {
          const [tx, ty] = colRow(map, seat.tableCell);
          return [tx * TILE, ty * TILE] as const;
        })()
      : [surface.cx, surface.cz];
  let dx = tcx - sx;
  let dz = tcz - sz;
  if (Math.hypot(dx, dz) < EPS) {
    dx = surface.cx - sx;
    dz = surface.cz - sz;
  }
  const len = Math.hypot(dx, dz) || 1;
  const nx = len > EPS ? (Math.abs(dx) >= Math.abs(dz) ? Math.sign(dx) : 0) : 0;
  const nz = len > EPS ? (Math.abs(dx) >= Math.abs(dz) ? 0 : Math.sign(dz)) : 1;
  const tx = -nz;
  const tz = nx;

  let ex: number;
  let ez: number;
  if (surface.kind === 'rect') {
    ex =
      nx !== 0
        ? surface.cx - nx * surface.rx
        : Math.max(surface.cx - surface.rx, Math.min(surface.cx + surface.rx, sx));
    ez =
      nz !== 0
        ? surface.cz - nz * surface.rz
        : Math.max(surface.cz - surface.rz, Math.min(surface.cz + surface.rz, sz));
  } else {
    const baseDx = Math.max(-surface.rx * 0.92, Math.min(surface.rx * 0.92, sx - surface.cx));
    const baseDz = Math.max(-surface.rz * 0.92, Math.min(surface.rz * 0.92, sz - surface.cz));
    if (nx !== 0) {
      const ratioZ = Math.min(0.92, Math.abs(baseDz) / surface.rz);
      ex = surface.cx - nx * surface.rx * Math.sqrt(Math.max(0.04, 1 - ratioZ * ratioZ));
      ez = surface.cz + baseDz;
    } else {
      const ratioX = Math.min(0.92, Math.abs(baseDx) / surface.rx);
      ex = surface.cx + baseDx;
      ez = surface.cz - nz * surface.rz * Math.sqrt(Math.max(0.04, 1 - ratioX * ratioX));
    }
  }
  return { seat, sx, sz, ex, ez, nx, nz, tx, tz };
}

/**
 * 檢查半徑 radius 的圓是否整個落在該座位的固定分區（V_i ∩ T）內。
 * 與鄰座的中垂線保持至少 radius 的距離，保證同桌任何狀態組合都不會跨區互撞。
 */
function circleInSeatZone(
  surface: TableSurface,
  owner: SeatBasis,
  allBases: readonly SeatBasis[],
  wx: number,
  wz: number,
  radius: number,
  eps = CHECK_EPS,
): boolean {
  if (!circleInsideTable(surface, wx, wz, radius, eps)) return false;
  for (const other of allBases) {
    if (other === owner) continue;
    const vx = other.sx - owner.sx;
    const vz = other.sz - owner.sz;
    const vLen = Math.hypot(vx, vz);
    if (vLen < EPS) continue;
    const mx = (owner.sx + other.sx) * 0.5;
    const mz = (owner.sz + other.sz) * 0.5;
    const signed = ((wx - mx) * vx + (wz - mz) * vz) / vLen;
    if (signed > -radius + eps) return false;
  }
  return true;
}

/** 把圓心交替投影回每個中垂線半空間與桌面內，使整顆圓落在 V_i ∩ T */
function clampCircleIntoSeatZone(
  surface: TableSurface,
  owner: SeatBasis,
  allBases: readonly SeatBasis[],
  wx: number,
  wz: number,
  radius: number,
  margin: number,
): { x: number; z: number } {
  let x = wx;
  let z = wz;
  const need = radius + margin;
  for (let iter = 0; iter < 6; iter++) {
    let moved = false;
    for (const other of allBases) {
      if (other === owner) continue;
      const vx = other.sx - owner.sx;
      const vz = other.sz - owner.sz;
      const vLen = Math.hypot(vx, vz);
      if (vLen < EPS) continue;
      const ux = vx / vLen;
      const uz = vz / vLen;
      const mx = (owner.sx + other.sx) * 0.5;
      const mz = (owner.sz + other.sz) * 0.5;
      const signed = (x - mx) * ux + (z - mz) * uz;
      if (signed > -need) {
        const push = signed + need;
        x -= ux * push;
        z -= uz * push;
        moved = true;
      }
    }
    const clamped = clampCircleIntoTable(surface, x, z, radius, margin);
    if (Math.abs(clamped.x - x) > 1e-5 || Math.abs(clamped.z - z) > 1e-5) moved = true;
    x = clamped.x;
    z = clamped.z;
    if (!moved) break;
  }
  return { x, z };
}

function bodiesValidInZone(
  surface: TableSurface,
  owner: SeatBasis,
  allBases: readonly SeatBasis[],
  bodies: readonly DiskBody[],
): { ok: boolean; ownHalfOk: boolean } {
  let ownHalfOk = true;
  for (const b of bodies) {
    if (!circleInSeatZone(surface, owner, allBases, b.x, b.z, b.radius, CHECK_EPS)) {
      return { ok: false, ownHalfOk: false };
    }
    const toOwner = (b.x - surface.cx) * -owner.nx + (b.z - surface.cz) * -owner.nz;
    if (toOwner < -0.01) ownHalfOk = false;
  }
  for (let i = 0; i < bodies.length; i++) {
    for (let j = i + 1; j < bodies.length; j++) {
      const a = bodies[i]!;
      const b = bodies[j]!;
      if (Math.hypot(a.x - b.x, a.z - b.z) < a.radius + b.radius - CHECK_EPS) {
        return { ok: false, ownHalfOk: false };
      }
    }
  }
  return { ok: true, ownHalfOk };
}

function relaxInSeatZone(
  surface: TableSurface,
  owner: SeatBasis,
  allBases: readonly SeatBasis[],
  bodies: DiskBody[],
  gap: number,
  margin: number,
): void {
  for (let iter = 0; iter < 80; iter++) {
    const pull = iter < 40 ? 0.08 : 0.0;
    for (const b of bodies) {
      b.x += (b.ix - b.x) * pull;
      b.z += (b.iz - b.z) * pull;
    }
    let overlapped = false;
    for (let i = 0; i < bodies.length; i++) {
      for (let j = i + 1; j < bodies.length; j++) {
        const a = bodies[i]!;
        const b = bodies[j]!;
        const minDist = a.radius + b.radius + gap;
        let dx = b.x - a.x;
        let dz = b.z - a.z;
        let dist = Math.hypot(dx, dz);
        if (dist >= minDist) continue;
        overlapped = true;
        if (dist < EPS) {
          dx = owner.tx;
          dz = owner.tz;
          dist = 1;
        }
        const push = (minDist - dist) * 0.52;
        const ux = dx / dist;
        const uz = dz / dist;
        a.x -= ux * push;
        a.z -= uz * push;
        b.x += ux * push;
        b.z += uz * push;
      }
    }
    for (const b of bodies) {
      const clamped = clampCircleIntoSeatZone(surface, owner, allBases, b.x, b.z, b.radius, margin);
      b.x = clamped.x;
      b.z = clamped.z;
    }
    if (!overlapped && iter >= 4 && bodiesValidInZone(surface, owner, allBases, bodies).ok) break;
  }
}

/** 計算同一張桌子上相鄰邊座位共角時，盤子沿切線應往哪個方向避開共角（-1 或 +1） */
function awayFromAdjacentCorner(basis: SeatBasis, all: readonly SeatBasis[]): number {
  let bias = 0;
  for (const other of all) {
    if (other === basis) continue;
    if (Math.abs(basis.nx * other.nx + basis.nz * other.nz) > 0.2) {
      const toOther = (other.sx - basis.sx) * basis.tx + (other.sz - basis.sz) * basis.tz;
      bias -= Math.sign(toOther);
    }
  }
  return Math.sign(bias);
}

/**
 * 在該座位固定分區 V_i ∩ T 內做確定性網格備援搜尋（只給兩個圓的緊空間使用）。
 * 優先挑選離主人桌邊最近、且兩圓中心盡量貼近理想切線的組合。
 */
function findPairInZone(
  surface: TableSurface,
  owner: SeatBasis,
  allBases: readonly SeatBasis[],
  r0: number,
  r1: number,
  requireOwnHalf: boolean,
): [{ x: number; z: number }, { x: number; z: number }] | null {
  const anchor = clampCircleIntoTable(surface, owner.ex, owner.ez, Math.min(r0, r1), 0);
  const steps = 14;
  const pts0: { x: number; z: number; cost: number }[] = [];
  const pts1: { x: number; z: number; cost: number }[] = [];
  for (let ix = -steps; ix <= steps; ix++) {
    for (let iz = -steps; iz <= steps; iz++) {
      const x = surface.cx + (ix / steps) * surface.rx;
      const z = surface.cz + (iz / steps) * surface.rz;
      if (requireOwnHalf && (x - surface.cx) * -owner.nx + (z - surface.cz) * -owner.nz < -0.01) continue;
      const cost = Math.hypot(x - anchor.x, z - anchor.z);
      if (circleInSeatZone(surface, owner, allBases, x, z, r0, 0)) pts0.push({ x, z, cost });
      if (circleInSeatZone(surface, owner, allBases, x, z, r1, 0)) pts1.push({ x, z, cost });
    }
  }
  if (pts0.length === 0 || pts1.length === 0) return null;
  pts0.sort((a, b) => a.cost - b.cost);
  pts1.sort((a, b) => a.cost - b.cost);
  const minDist = r0 + r1;
  let best: { p0: { x: number; z: number }; p1: { x: number; z: number }; score: number } | null = null;
  const lim0 = Math.min(pts0.length, 100);
  const lim1 = Math.min(pts1.length, 100);
  for (let i = 0; i < lim0; i++) {
    const a = pts0[i]!;
    for (let j = 0; j < lim1; j++) {
      const b = pts1[j]!;
      if (Math.hypot(a.x - b.x, a.z - b.z) < minDist) continue;
      const score = a.cost + b.cost;
      if (!best || score < best.score) best = { p0: { x: a.x, z: a.z }, p1: { x: b.x, z: b.z }, score };
    }
  }
  return best ? [best.p0, best.p1] : null;
}

/** 1×1 小圓桌且坐兩人以上（如 1-6#0） */
export function isTightSmallRound(surface: TableSurface, seatCount: number): boolean {
  return surface.kind === 'ellipse' && Math.min(surface.rx, surface.rz) < 0.36 && seatCount >= 2;
}

/** 1×1 方桌且兩人坐在相鄰兩邊（如 5-2#2，新舊地圖皆適用） */
export function isAdjacentCornerPair(surface: TableSurface, allBases: readonly SeatBasis[]): boolean {
  if (surface.kind !== 'rect' || Math.min(surface.rx, surface.rz) >= 0.36 || allBases.length !== 2) {
    return false;
  }
  const dot = allBases[0]!.nx * allBases[1]!.nx + allBases[0]!.nz * allBases[1]!.nz;
  return Math.abs(dot) < 0.2;
}

/** 在 1×1 相鄰邊雙人方桌上把 4 個圓排成 2×2，每人拿「正對自己那角＋斜對角其中一角」 */
function cornerGridFor(
  surface: TableSurface,
  allBases: readonly SeatBasis[],
  owner: SeatBasis,
  r0: number,
  r1: number,
  margin: number,
): [{ x: number; z: number }, { x: number; z: number }] | null {
  const b0 = allBases[0]!;
  const b1 = allBases[1]!;
  const other = owner === b0 ? b1 : b0;
  const rMax = Math.max(r0, r1);
  const offX = surface.rx - rMax - margin;
  const offZ = surface.rz - rMax - margin;
  if (offX < rMax - CHECK_EPS || offZ < rMax - CHECK_EPS) return null;

  // 正對自己的那一角：遠離鄰座那條邊、靠近自己那條邊（距離自己嚴格最近）
  const ownX = owner.nx !== 0 ? -Math.sign(owner.nx) : Math.sign(other.nx);
  const ownZ = owner.nz !== 0 ? -Math.sign(owner.nz) : Math.sign(other.nz);
  // 斜對角兩格（離兩位客人距離相同）一人拿一格
  const farX = Math.sign(b0.nx + b1.nx);
  const farZ = Math.sign(b0.nz + b1.nz);
  const diagX = owner === b0 ? farX : -farX;
  const diagZ = owner === b0 ? farZ : -farZ;
  return [
    { x: surface.cx + ownX * offX, z: surface.cz + ownZ * offZ },
    { x: surface.cx + diagX * offX, z: surface.cz + diagZ * offZ },
  ];
}

function solveSeatPlates(
  surface: TableSurface,
  owner: SeatBasis,
  allBases: readonly SeatBasis[],
  count: number,
): { spots: { x: number; z: number }[]; scale: number } {
  solves++;
  const adjacent = isAdjacentCornerPair(surface, allBases);
  const tight = isTightSmallRound(surface, allBases.length) || adjacent;
  const candidates =
    count <= 1
      ? adjacent
        ? [0.85, 0.8, 0.76, MIN_TABLE_PLATE_SCALE]
        : SINGLE_SCALES
      : tight
        ? TIGHT_MULTI_SCALES
        : MULTI_SCALES;
  const bias = awayFromAdjacentCorner(owner, allBases);
  let relaxedHalf: { spots: { x: number; z: number }[]; scale: number } | null = null;
  let fallback: { spots: { x: number; z: number }[]; scale: number } | null = null;

  if (adjacent) {
    for (const scale of candidates) {
      const r = (PLATE_DIAMETER * scale) / 2;
      const grid =
        cornerGridFor(surface, allBases, owner, r, r, EDGE_MARGIN) ??
        cornerGridFor(surface, allBases, owner, r, r, 0);
      if (grid) return { spots: count <= 1 ? [grid[0]] : grid, scale };
    }
  }

  for (const scale of candidates) {
    const radius = (PLATE_DIAMETER * scale) / 2;
    for (const [gap, margin] of [
      [PLATE_GAP, EDGE_MARGIN],
      [0, 0],
    ] as const) {
      const step = radius * 2 + Math.max(gap, 0.01);
      const anchor = clampCircleIntoSeatZone(
        surface,
        owner,
        allBases,
        owner.ex + owner.nx * (radius + margin),
        owner.ez + owner.nz * (radius + margin),
        radius,
        margin,
      );
      const shiftCorner = count > 1 ? bias * Math.min(0.06, radius * 0.6) : 0;
      const bodies: DiskBody[] = [];
      for (let i = 0; i < count; i++) {
        const along = (i - (count - 1) / 2) * step + shiftCorner;
        const target = clampCircleIntoSeatZone(
          surface,
          owner,
          allBases,
          anchor.x + owner.tx * along,
          anchor.z + owner.tz * along,
          radius,
          margin,
        );
        bodies.push({ x: target.x, z: target.z, ix: target.x, iz: target.z, radius });
      }
      relaxInSeatZone(surface, owner, allBases, bodies, gap, margin);
      const check = bodiesValidInZone(surface, owner, allBases, bodies);
      if (check.ok && check.ownHalfOk) {
        return { spots: bodies.map((b) => ({ x: b.x, z: b.z })), scale };
      }
      if (check.ok && !relaxedHalf) {
        relaxedHalf = { spots: bodies.map((b) => ({ x: b.x, z: b.z })), scale };
      }
      if (!fallback) fallback = { spots: bodies.map((b) => ({ x: b.x, z: b.z })), scale };
    }

    // 緊空間備援：直接在該座位分區 V_i ∩ T 裡找不重疊且最靠桌邊的兩個位置
    if (count === 2) {
      const pairOwnHalf = findPairInZone(surface, owner, allBases, radius, radius, true);
      if (pairOwnHalf) {
        return { spots: pairOwnHalf, scale };
      }
      if (!relaxedHalf) {
        const pairAny = findPairInZone(surface, owner, allBases, radius, radius, false);
        if (pairAny) relaxedHalf = { spots: pairAny, scale };
      }
    }
  }
  return relaxedHalf ?? fallback ?? { spots: [], scale: MIN_TABLE_PLATE_SCALE };
}

function solveSeatExtras(
  surface: TableSurface,
  owner: SeatBasis,
  allBases: readonly SeatBasis[],
  dirtyCount = 1,
): { dirty: { x: number; z: number }; tip: { x: number; z: number }; scale: number } {
  solves++;
  const adjacent = isAdjacentCornerPair(surface, allBases);
  const tight =
    isTightSmallRound(surface, allBases.length) ||
    adjacent ||
    (dirtyCount >= 3 && Math.min(surface.rx, surface.rz) < 0.36 && allBases.length >= 2);
  const candidates = tight ? TIGHT_MULTI_SCALES : MULTI_SCALES;
  const diam = dirtyDiameter(dirtyCount);
  const bias = awayFromAdjacentCorner(owner, allBases);
  let fallback: { dirty: { x: number; z: number }; tip: { x: number; z: number }; scale: number } | null =
    null;

  if (adjacent) {
    for (const scale of candidates) {
      const dirtyR = (diam * scale) / 2;
      const grid =
        cornerGridFor(surface, allBases, owner, dirtyR, TIP_RADIUS, EDGE_MARGIN) ??
        cornerGridFor(surface, allBases, owner, dirtyR, TIP_RADIUS, 0);
      if (grid) {
        return { dirty: grid[0], tip: grid[1], scale };
      }
    }
  }

  for (const scale of candidates) {
    const dirtyR = (diam * scale) / 2;
    const minDist = dirtyR + TIP_RADIUS;
    for (const [gap, margin, side, angle] of [
      [PLATE_GAP, EDGE_MARGIN, 1, 0],
      [0, 0, 1, 0],
      [0, 0, -1, 0],
      [0, 0, 1, 0.5],
      [0, 0, -1, 0.5],
      [0, 0, 1, -0.5],
    ] as const) {
      const anchor = clampCircleIntoSeatZone(
        surface,
        owner,
        allBases,
        owner.ex + owner.nx * (dirtyR + margin),
        owner.ez + owner.nz * (dirtyR + margin),
        dirtyR,
        margin,
      );
      const sep = minDist + gap;
      const dirtyTarget = clampCircleIntoSeatZone(
        surface,
        owner,
        allBases,
        anchor.x - owner.tx * (side * sep * 0.42) + owner.tx * bias * 0.04,
        anchor.z - owner.tz * (side * sep * 0.42) + owner.tz * bias * 0.04,
        dirtyR,
        margin,
      );
      const tipTarget = clampCircleIntoSeatZone(
        surface,
        owner,
        allBases,
        dirtyTarget.x + owner.tx * (side * Math.cos(angle) * sep) + owner.nx * (Math.sin(angle) * sep),
        dirtyTarget.z + owner.tz * (side * Math.cos(angle) * sep) + owner.nz * (Math.sin(angle) * sep),
        TIP_RADIUS,
        margin,
      );
      const bodies: DiskBody[] = [
        { x: dirtyTarget.x, z: dirtyTarget.z, ix: dirtyTarget.x, iz: dirtyTarget.z, radius: dirtyR },
        { x: tipTarget.x, z: tipTarget.z, ix: tipTarget.x, iz: tipTarget.z, radius: TIP_RADIUS },
      ];
      relaxInSeatZone(surface, owner, allBases, bodies, gap, margin);
      if (bodiesValidInZone(surface, owner, allBases, bodies).ok) {
        return {
          dirty: { x: bodies[0]!.x, z: bodies[0]!.z },
          tip: { x: bodies[1]!.x, z: bodies[1]!.z },
          scale,
        };
      }
      if (!fallback) {
        fallback = {
          dirty: { x: bodies[0]!.x, z: bodies[0]!.z },
          tip: { x: bodies[1]!.x, z: bodies[1]!.z },
          scale,
        };
      }
    }

    // 緊空間備援：在固定分區 V_i ∩ T 內搜尋髒盤與小費位置
    const pairOwn = findPairInZone(surface, owner, allBases, dirtyR, TIP_RADIUS, true);
    if (pairOwn) {
      return { dirty: pairOwn[0], tip: pairOwn[1], scale };
    }
    const pairAny = findPairInZone(surface, owner, allBases, dirtyR, TIP_RADIUS, false);
    if (pairAny) {
      return { dirty: pairAny[0], tip: pairAny[1], scale };
    }
  }
  return (
    fallback ?? {
      dirty: { x: owner.ex, z: owner.ez },
      tip: { x: owner.ex, z: owner.ez },
      scale: MIN_TABLE_PLATE_SCALE,
    }
  );
}

/**
 * 求解結果只看「桌形＋整桌座位的相對位置＋誰＋幾道」，和桌子在地圖哪裡無關，所以算一次記起來。
 * 泡泡避讓每一格畫面都要問每張椅子，不記的話手機上一格要算好幾百毫秒（問題 76）。
 */
const solutions = new Map<string, unknown>();
let solves = 0;

/** 求解器真的跑了幾次（測試用：同樣的桌位再問不可以重算） */
export const plateSolves = (): number => solves;

function solveOnce<T>(
  kind: string,
  surface: TableSurface,
  owner: SeatBasis,
  allBases: readonly SeatBasis[],
  count: number,
  solve: () => T,
): T {
  const rel = (v: number) => v.toFixed(5);
  const seats = allBases
    .map(
      (b) =>
        [b.sx - surface.cx, b.sz - surface.cz, b.ex - surface.cx, b.ez - surface.cz].map(rel).join(',') +
        `,${b.nx},${b.nz}`,
    )
    .join(';');
  const shape = `${surface.kind},${rel(surface.rx)},${rel(surface.rz)}`;
  const key = `${kind}|${shape}|${seats}|${allBases.indexOf(owner)}|${count}`;
  let found = solutions.get(key) as T | undefined;
  if (found === undefined) {
    found = solve();
    solutions.set(key, found);
  }
  return found;
}

/** 解出來的盤子位置，記成相對桌子中心 */
function platesOf(surface: TableSurface, owner: SeatBasis, allBases: readonly SeatBasis[], count: number) {
  return solveOnce('plates', surface, owner, allBases, count, () => {
    const solved = solveSeatPlates(surface, owner, allBases, count);
    return {
      scale: solved.scale,
      spots: solved.spots.map((p) => ({ x: p.x - surface.cx, z: p.z - surface.cz })),
    };
  });
}

/**
 * 計算這張座位上 `count` 道菜的擺放位置與縮放。
 * 只在該座位的固定分區（V_i ∩ T）內計算，不依賴鄰座現在點了幾道或是否在吃／吃完。
 */
export function layoutTablePlates(level: LevelDef, map: LevelMap, seat: Station, count: number): PlateSpot[] {
  if (count <= 0) return [];
  const surface = tableSurface(level, map, seat);
  const seats = tableSeats(map, seat);
  const bases = seats.map((s) => seatBasis(map, surface, s));
  const seatIndex = Math.max(
    0,
    seats.findIndex((s) => s.id === seat.id),
  );
  const solved = platesOf(surface, bases[seatIndex]!, bases, count);
  const ox = surface.cx - seat.x * TILE;
  const oz = surface.cz - seat.y * TILE;
  return solved.spots.map((p) => ({ x: p.x + ox, z: p.z + oz, scale: solved.scale }));
}

/**
 * 同時計算整張桌子坐滿、每位都有 `countPerSeat` 道菜的擺法（供測試與整桌核對）。
 * 回傳 map: seatId -> PlateSpot[]
 */
export function layoutFullTablePlates(
  level: LevelDef,
  map: LevelMap,
  seat: Station,
  countPerSeat: number,
): Map<string, PlateSpot[]> {
  const result = new Map<string, PlateSpot[]>();
  const seats = tableSeats(map, seat);
  if (countPerSeat <= 0) {
    for (const s of seats) result.set(s.id, []);
    return result;
  }
  const surface = tableSurface(level, map, seat);
  const bases = seats.map((s) => seatBasis(map, surface, s));
  for (let si = 0; si < seats.length; si++) {
    const s = seats[si]!;
    const solved = platesOf(surface, bases[si]!, bases, countPerSeat);
    const ox = surface.cx - s.x * TILE;
    const oz = surface.cz - s.y * TILE;
    result.set(
      s.id,
      solved.spots.map((p) => ({ x: p.x + ox, z: p.z + oz, scale: solved.scale })),
    );
  }
  return result;
}

/**
 * 計算同一張桌子上每位座位的髒盤與小費位置（各自在固定分區 V_i ∩ T 內並排、互不重疊）。
 * 髒盤最小縮放一樣不低於 MIN_TABLE_PLATE_SCALE (0.72)；極窄桌／3 個以上髒盤可縮到 0.65。
 */
export function layoutFullTableExtras(
  level: LevelDef,
  map: LevelMap,
  seat: Station,
  dirtyCount = 1,
): Map<string, TableExtras> {
  const surface = tableSurface(level, map, seat);
  const seats = tableSeats(map, seat);
  const bases = seats.map((s) => seatBasis(map, surface, s));
  const result = new Map<string, TableExtras>();
  for (let si = 0; si < seats.length; si++) {
    const s = seats[si]!;
    const solved = solveSeatExtras(surface, bases[si]!, bases, dirtyCount);
    const sx = s.x * TILE;
    const sz = s.y * TILE;
    result.set(s.id, {
      dirty: { x: solved.dirty.x - sx, z: solved.dirty.z - sz, scale: solved.scale },
      tip: { x: solved.tip.x - sx, z: solved.tip.z - sz },
    });
  }
  return result;
}

/** 單一座位版本的髒盤與小費位置（與 layoutFullTableExtras 同一組結果） */
export function layoutTableExtras(
  level: LevelDef,
  map: LevelMap,
  seat: Station,
  dirtyCount = 1,
): TableExtras {
  const surface = tableSurface(level, map, seat);
  const seats = tableSeats(map, seat);
  const bases = seats.map((s) => seatBasis(map, surface, s));
  const seatIndex = Math.max(
    0,
    seats.findIndex((s) => s.id === seat.id),
  );
  const owner = bases[seatIndex]!;
  const solved = solveOnce('extras', surface, owner, bases, dirtyCount, () => {
    const raw = solveSeatExtras(surface, owner, bases, dirtyCount);
    return {
      scale: raw.scale,
      dirty: { x: raw.dirty.x - surface.cx, z: raw.dirty.z - surface.cz },
      tip: { x: raw.tip.x - surface.cx, z: raw.tip.z - surface.cz },
    };
  });
  const ox = surface.cx - seat.x * TILE;
  const oz = surface.cz - seat.y * TILE;
  return {
    dirty: { x: solved.dirty.x + ox, z: solved.dirty.z + oz, scale: solved.scale },
    tip: { x: solved.tip.x + ox, z: solved.tip.z + oz },
  };
}

/** 給 bubble-plan.ts 避讓用：回傳該座位整組盤子外框半寬／半深與中心位移（相對座位格中心，公尺） */
export function seatPlateBounds(
  level: LevelDef,
  map: LevelMap,
  seat: Station,
  count: number,
): { x: number; z: number; rx: number; rz: number } {
  const spots = layoutTablePlates(level, map, seat, Math.max(1, count));
  let minX = Infinity;
  let maxX = -Infinity;
  let minZ = Infinity;
  let maxZ = -Infinity;
  for (const p of spots) {
    const r = (PLATE_DIAMETER * p.scale) / 2;
    minX = Math.min(minX, p.x - r);
    maxX = Math.max(maxX, p.x + r);
    minZ = Math.min(minZ, p.z - r);
    maxZ = Math.max(maxZ, p.z + r);
  }
  return {
    x: (minX + maxX) * 0.5,
    z: (minZ + maxZ) * 0.5,
    rx: (maxX - minX) * 0.5,
    rz: (maxZ - minZ) * 0.5,
  };
}
