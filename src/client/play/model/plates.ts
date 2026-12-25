import type { LevelDef, LevelMap, Station, TableDef } from '../../../shared/levels/types.ts';
import { TILE } from './view.ts';

/**
 * 餐桌上的盤子、髒盤與小費位置計算。純計算，不碰 three.js。
 * 尺寸取自實際模型（assets/glb/ingredients/foods.json）與 scene/play-view.ts 的 coins()，
 * 桌面範圍對齊 scene/kitchen.ts 的 multiTableShape() / tableShape()。
 */

/** ware_plate 實測直徑（公尺，foods.json size[0]） */
export const PLATE_DIAMETER = 0.338;
/** ware_plates_dirty 實測直徑（公尺，foods.json size[0]） */
export const DIRTY_PLATE_DIAMETER = 0.392;
/** coins() 三枚半徑 0.075 硬幣排在 x = ±0.05，外緣半徑 = 0.05 + 0.075 */
export const TIP_RADIUS = 0.125;
/** 桌上盤子最小縮放（不得比原本兩道菜的 0.72 倍更小） */
export const MIN_TABLE_PLATE_SCALE = 0.72;
/** 桌上單道菜最大縮放 */
export const MAX_TABLE_PLATE_SCALE = 0.95;

const ROUND_KINDS = new Set(['round', 'banquet', 'big-round']);
/** 圓桌／矩形桌邊緣內縮與盤間最小縫隙（公尺） */
const EDGE_MARGIN = 0.002;
const PLATE_GAP = 0.004;
/** 由大到小嘗試的候選縮放（多人多菜不會低於 MIN_TABLE_PLATE_SCALE） */
const MULTI_SCALES = [0.85, 0.8, 0.76, MIN_TABLE_PLATE_SCALE] as const;
const SINGLE_SCALES = [MAX_TABLE_PLATE_SCALE, 0.9, 0.85, 0.8, 0.76, MIN_TABLE_PLATE_SCALE] as const;
const EPS = 1e-6;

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
  /** 由座位指向桌子的單位向量 */
  nx: number;
  nz: number;
  /** 沿著座位面前桌邊的切向量（左→右） */
  tx: number;
  tz: number;
}

interface DiskBody {
  seatIndex: number;
  itemIndex: number;
  /** 若 true，為小費硬幣（不參與同組左右順序彈力） */
  isTip: boolean;
  /** 當前桌面上位置（公尺） */
  x: number;
  z: number;
  /** 理想初始位置（公尺） */
  ix: number;
  iz: number;
  radius: number;
  /** 是否允許為了讓位給鄰桌盤子，沿切線稍微往遠離共角移動 */
  tangentBias: number;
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
  eps = 1e-4,
): boolean {
  const dx = wx - surface.cx;
  const dz = wz - surface.cz;
  if (surface.kind === 'rect') {
    return Math.abs(dx) + radius <= surface.rx + eps && Math.abs(dz) + radius <= surface.rz + eps;
  }
  const invRx = 1 / surface.rx;
  const invRz = 1 / surface.rz;
  for (let i = 0; i < 36; i++) {
    const a = (i / 36) * Math.PI * 2;
    const px = (dx + Math.cos(a) * radius) * invRx;
    const pz = (dz + Math.sin(a) * radius) * invRz;
    if (px * px + pz * pz > 1 + eps) return false;
  }
  return true;
}

/** 把圓心夾回桌面內（對矩形為精確夾取，對橢圓縮到使整顆圓周都在內） */
function clampCircleIntoTable(
  surface: TableSurface,
  wx: number,
  wz: number,
  radius: number,
  margin = EDGE_MARGIN,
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
  // 橢圓：若已在內部則不動；否則沿指向桌心的方向二分縮放至圓周剛好落在橢圓內
  const effMargin = margin > 0 && circleInsideTable(surface, surface.cx, surface.cz, r, 0) ? r : radius;
  if (circleInsideTable(surface, wx, wz, effMargin, 0)) return { x: wx, z: wz };
  const dx = wx - surface.cx;
  const dz = wz - surface.cz;
  let lo = 0;
  let hi = 1;
  for (let i = 0; i < 18; i++) {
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
  // 椅子的桌面格方向為正交軸（上／下／左／右）
  const len = Math.hypot(dx, dz) || 1;
  const nx = Math.abs(dx) >= Math.abs(dz) ? Math.sign(dx) : 0;
  const nz = Math.abs(dx) >= Math.abs(dz) ? 0 : Math.sign(dz);
  const ux = len > EPS ? nx : 0;
  const uz = len > EPS ? nz : 1;
  // 切向量（從客人面向桌子往左→右）
  const tx = -uz;
  const tz = ux;

  // 從座位桌格往外緣推到桌面邊界（rect 直接用 rx/rz，ellipse 算射線交點）
  let ex: number;
  let ez: number;
  if (surface.kind === 'rect') {
    ex =
      ux !== 0
        ? surface.cx - ux * surface.rx
        : Math.max(surface.cx - surface.rx, Math.min(surface.cx + surface.rx, sx));
    ez =
      uz !== 0
        ? surface.cz - uz * surface.rz
        : Math.max(surface.cz - surface.rz, Math.min(surface.cz + surface.rz, sz));
  } else {
    // 沿座位座標投影到橢圓上距離座位最近那一側的邊界
    const baseDx = Math.max(-surface.rx * 0.92, Math.min(surface.rx * 0.92, sx - surface.cx));
    const baseDz = Math.max(-surface.rz * 0.92, Math.min(surface.rz * 0.92, sz - surface.cz));
    if (ux !== 0) {
      const ratioZ = Math.min(0.92, Math.abs(baseDz) / surface.rz);
      ex = surface.cx - ux * surface.rx * Math.sqrt(Math.max(0.04, 1 - ratioZ * ratioZ));
      ez = surface.cz + baseDz;
    } else {
      const ratioX = Math.min(0.92, Math.abs(baseDx) / surface.rx);
      ex = surface.cx + baseDx;
      ez = surface.cz - uz * surface.rz * Math.sqrt(Math.max(0.04, 1 - ratioX * ratioX));
    }
  }
  return { seat, sx, sz, ex, ez, nx: ux, nz: uz, tx, tz };
}

/** 投影到「離主人比離其他座位更近」的半空間內（只對相異桌邊的座位） */
function keepCloserToOwner(body: DiskBody, bases: readonly SeatBasis[], margin = 0.002): void {
  const owner = bases[body.seatIndex]!;
  for (let j = 0; j < bases.length; j++) {
    if (j === body.seatIndex) continue;
    const other = bases[j]!;
    const vx = other.sx - owner.sx;
    const vz = other.sz - owner.sz;
    const vLen = Math.hypot(vx, vz);
    if (vLen < EPS) continue;
    const mx = (owner.sx + other.sx) * 0.5;
    const mz = (owner.sz + other.sz) * 0.5;
    // (p - m)·(other - owner) 必須 <= -margin * vLen，代表 p 嚴格比較靠近 owner
    const dot = (body.x - mx) * (vx / vLen) + (body.z - mz) * (vz / vLen);
    if (dot > -margin) {
      const push = dot + margin;
      body.x -= (vx / vLen) * push;
      body.z -= (vz / vLen) * push;
    }
  }
}

function checkLayoutValid(
  surface: TableSurface,
  bases: readonly SeatBasis[],
  bodies: readonly DiskBody[],
  requireStrictOwner: boolean,
): { inside: boolean; noOverlap: boolean; ownerOk: boolean; ownHalfOk: boolean; worstOverlap: number } {
  let inside = true;
  let ownerOk = true;
  let ownHalfOk = true;
  let worstOverlap = 0;
  for (const b of bodies) {
    if (!circleInsideTable(surface, b.x, b.z, b.radius, 1e-4)) inside = false;
    const owner = bases[b.seatIndex]!;
    // 讓盤子尽量待在主人那一側的半張桌內，不要漂到對面（沿主人面向桌心反方向 >= 0）
    const toOwner = (b.x - surface.cx) * -owner.nx + (b.z - surface.cz) * -owner.nz;
    if (toOwner < -0.01) ownHalfOk = false;
    if (requireStrictOwner) {
      const od = Math.hypot(b.x - owner.sx, b.z - owner.sz);
      for (let j = 0; j < bases.length; j++) {
        if (j === b.seatIndex) continue;
        const other = bases[j]!;
        if (Math.hypot(b.x - other.sx, b.z - other.sz) < od - 1e-4) ownerOk = false;
      }
    }
  }
  for (let i = 0; i < bodies.length; i++) {
    for (let j = i + 1; j < bodies.length; j++) {
      const a = bodies[i]!;
      const b = bodies[j]!;
      const need = a.radius + b.radius;
      const dist = Math.hypot(a.x - b.x, a.z - b.z);
      if (dist < need - 1e-4) worstOverlap = Math.max(worstOverlap, need - dist);
    }
  }
  return { inside, noOverlap: worstOverlap === 0, ownerOk, ownHalfOk, worstOverlap };
}

function relaxBodies(
  surface: TableSurface,
  bases: readonly SeatBasis[],
  bodies: DiskBody[],
  gap: number,
  enforceOwner: boolean,
): void {
  const iters = 90;
  for (let iter = 0; iter < iters; iter++) {
    const pull = iter < 50 ? 0.08 : 0.0;
    // 1. 輕拉回自己桌邊的理想位置，維持左右排與靠邊感
    for (const b of bodies) {
      b.x += (b.ix - b.x) * pull;
      b.z += (b.iz - b.z) * pull;
    }
    // 2. 推開重疊的盤子（若相鄰邊共角，加上輕微切線讓位）
    for (let i = 0; i < bodies.length; i++) {
      for (let j = i + 1; j < bodies.length; j++) {
        const a = bodies[i]!;
        const b = bodies[j]!;
        const minDist = a.radius + b.radius + gap;
        let dx = b.x - a.x;
        let dz = b.z - a.z;
        let dist = Math.hypot(dx, dz);
        if (dist >= minDist) continue;
        if (dist < EPS) {
          const ba = bases[a.seatIndex]!;
          dx = ba.tx;
          dz = ba.tz;
          dist = 1;
        }
        const push = (minDist - dist) * 0.52;
        const ux = dx / dist;
        const uz = dz / dist;
        a.x -= ux * push;
        a.z -= uz * push;
        b.x += ux * push;
        b.z += uz * push;
        if (a.seatIndex !== b.seatIndex && iter < 40) {
          const ba = bases[a.seatIndex]!;
          const bb = bases[b.seatIndex]!;
          if (Math.abs(ba.nx * bb.nx + ba.nz * bb.nz) < 0.2) {
            a.x += ba.tx * a.tangentBias * 0.008;
            a.z += ba.tz * a.tangentBias * 0.008;
            b.x += bb.tx * b.tangentBias * 0.008;
            b.z += bb.tz * b.tangentBias * 0.008;
          }
        }
      }
    }
    // 3. 限制在主人那一側，並夾回桌面內
    for (const b of bodies) {
      if (enforceOwner && bases.length > 1) keepCloserToOwner(b, bases, 0.002);
      const clamped = clampCircleIntoTable(surface, b.x, b.z, b.radius, gap > 0 ? EDGE_MARGIN : 0);
      b.x = clamped.x;
      b.z = clamped.z;
    }
  }
}

/** 計算同一張桌子上相鄰邊座位共角時，盤子沿切線應往哪個方向避開共角（-1 或 +1） */
function awayFromAdjacentCorner(basis: SeatBasis, all: readonly SeatBasis[]): number {
  let bias = 0;
  for (const other of all) {
    if (other === basis) continue;
    // 正交（相鄰兩邊）
    if (Math.abs(basis.nx * other.nx + basis.nz * other.nz) > 0.2) {
      const toOther = (other.sx - basis.sx) * basis.tx + (other.sz - basis.sz) * basis.tz;
      bias -= Math.sign(toOther);
    }
  }
  return Math.sign(bias);
}

function buildPlateBodies(
  surface: TableSurface,
  bases: readonly SeatBasis[],
  counts: readonly number[],
  scale: number,
  spreadExtra: number,
): DiskBody[] {
  const radius = (PLATE_DIAMETER * scale) / 2;
  const step = radius * 2 + spreadExtra;
  const bodies: DiskBody[] = [];
  for (let si = 0; si < bases.length; si++) {
    const b = bases[si]!;
    const n = counts[si] ?? 0;
    if (n <= 0) continue;
    const bias = awayFromAdjacentCorner(b, bases);
    // 沿桌邊向桌心內縮一個半徑 + 邊距
    const anchor = clampCircleIntoTable(
      surface,
      b.ex + b.nx * (radius + EDGE_MARGIN),
      b.ez + b.nz * (radius + EDGE_MARGIN),
      radius,
      EDGE_MARGIN,
    );
    // 平行於桌邊的左右偏移：n=2 為 [-step/2, +step/2]；有相鄰共角時整體往遠離共角側預偏一點
    const shiftCorner = bias * Math.min(0.06, radius * 0.6);
    for (let i = 0; i < n; i++) {
      const along = (i - (n - 1) / 2) * step + shiftCorner;
      const target = clampCircleIntoTable(
        surface,
        anchor.x + b.tx * along,
        anchor.z + b.tz * along,
        radius,
        EDGE_MARGIN,
      );
      bodies.push({
        seatIndex: si,
        itemIndex: i,
        isTip: false,
        x: target.x,
        z: target.z,
        ix: target.x,
        iz: target.z,
        radius,
        tangentBias: bias,
      });
    }
  }
  return bodies;
}

/**
 * 針對這張桌子與每位座位的菜數，求解一個不會重疊、在桌內且離主人最近的擺法。
 * 若該縮放排得下，回傳 { bodies, scale }；都排不下則回傳最小縮放（0.72）下的最佳放鬆結果。
 */
function solveTablePlates(
  surface: TableSurface,
  bases: readonly SeatBasis[],
  counts: readonly number[],
): { bodies: DiskBody[]; scale: number } {
  const maxCount = Math.max(0, ...counts);
  const candidates = maxCount <= 1 ? SINGLE_SCALES : MULTI_SCALES;
  let fallback: { bodies: DiskBody[]; scale: number; score: number } | null = null;
  let relaxedOwnerHalf: { bodies: DiskBody[]; scale: number } | null = null;

  for (const scale of candidates) {
    for (const [gap, owner] of [
      [PLATE_GAP, true],
      [0, true],
      [0, false],
    ] as const) {
      const bodies = buildPlateBodies(surface, bases, counts, scale, Math.max(gap, 0.01));
      relaxBodies(surface, bases, bodies, gap, owner);
      const check = checkLayoutValid(surface, bases, bodies, true);
      if (check.inside && check.noOverlap && check.ownerOk && check.ownHalfOk) {
        return { bodies, scale };
      }
      if (!relaxedOwnerHalf && check.inside && check.noOverlap && check.ownerOk) {
        relaxedOwnerHalf = { bodies, scale };
      }
      const score =
        (check.inside ? 0 : 10) +
        check.worstOverlap * 100 +
        (check.ownerOk ? 0 : 2) +
        (check.ownHalfOk ? 0 : 0.5);
      if (!fallback || score < fallback.score) {
        fallback = { bodies, scale, score };
      }
    }
  }
  return (
    relaxedOwnerHalf ?? { bodies: fallback?.bodies ?? [], scale: fallback?.scale ?? MIN_TABLE_PLATE_SCALE }
  );
}

/**
 * 計算這張座位上 `count` 道菜的擺放位置與縮放。
 * 會同時考量同一張桌上所有座位，避免對坐或相鄰兩邊的盤子撞在一起，也不會超出真實桌面。
 * 單張訂單只有 1 道菜時，仍以整桌最多菜的鄰座基準保證混搭時不會互撞。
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
  // 若同桌有人點 1 道、有人點最多道，全部用同桌最大需求量一起檢查最保險
  const counts = seats.map((_, i) => (i === seatIndex ? count : Math.max(count, 1)));
  const solved = solveTablePlates(surface, bases, counts);
  const sx = seat.x * TILE;
  const sz = seat.y * TILE;
  return solved.bodies
    .filter((b) => b.seatIndex === seatIndex)
    .sort((a, b) => a.itemIndex - b.itemIndex)
    .map((b) => ({ x: b.x - sx, z: b.z - sz, scale: solved.scale }));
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
  const counts = seats.map(() => countPerSeat);
  const solved = solveTablePlates(surface, bases, counts);
  for (let si = 0; si < seats.length; si++) {
    const s = seats[si]!;
    const sx = s.x * TILE;
    const sz = s.y * TILE;
    result.set(
      s.id,
      solved.bodies
        .filter((b) => b.seatIndex === si)
        .sort((a, b) => a.itemIndex - b.itemIndex)
        .map((b) => ({ x: b.x - sx, z: b.z - sz, scale: solved.scale })),
    );
  }
  return result;
}

/**
 * 計算同一張桌子上每位座位的髒盤與小費位置（並排、互不重疊、不與鄰座重疊、都在桌內）。
 * 髒盤最小縮放一樣不低於 MIN_TABLE_PLATE_SCALE (0.72)。
 */
export function layoutFullTableExtras(
  level: LevelDef,
  map: LevelMap,
  seat: Station,
): Map<string, TableExtras> {
  const surface = tableSurface(level, map, seat);
  const seats = tableSeats(map, seat);
  const bases = seats.map((s) => seatBasis(map, surface, s));

  let fallback: { bodies: DiskBody[]; scale: number; score: number } | null = null;
  let chosen: { bodies: DiskBody[]; scale: number } | null = null;

  for (const scale of MULTI_SCALES) {
    const dirtyR = (DIRTY_PLATE_DIAMETER * scale) / 2;
    const makeBodies = (flipSide: boolean, offsetAngle: number): DiskBody[] => {
      const bodies: DiskBody[] = [];
      for (let si = 0; si < bases.length; si++) {
        const b = bases[si]!;
        const bias = awayFromAdjacentCorner(b, bases);
        const side = flipSide ? -1 : 1;
        const anchor = clampCircleIntoTable(
          surface,
          b.ex + b.nx * (dirtyR + EDGE_MARGIN),
          b.ez + b.nz * (dirtyR + EDGE_MARGIN),
          dirtyR,
          EDGE_MARGIN,
        );
        const gap = dirtyR + TIP_RADIUS + PLATE_GAP;
        const dirtyPos = clampCircleIntoTable(
          surface,
          anchor.x - b.tx * (side * gap * 0.42) + b.tx * bias * 0.04,
          anchor.z - b.tz * (side * gap * 0.42) + b.tz * bias * 0.04,
          dirtyR,
          EDGE_MARGIN,
        );
        const tipX =
          dirtyPos.x + b.tx * (side * Math.cos(offsetAngle) * gap) + b.nx * (Math.sin(offsetAngle) * gap);
        const tipZ =
          dirtyPos.z + b.tz * (side * Math.cos(offsetAngle) * gap) + b.nz * (Math.sin(offsetAngle) * gap);
        const tipPos = clampCircleIntoTable(surface, tipX, tipZ, TIP_RADIUS, EDGE_MARGIN);
        bodies.push({
          seatIndex: si,
          itemIndex: 0,
          isTip: false,
          x: dirtyPos.x,
          z: dirtyPos.z,
          ix: dirtyPos.x,
          iz: dirtyPos.z,
          radius: dirtyR,
          tangentBias: bias,
        });
        bodies.push({
          seatIndex: si,
          itemIndex: 1,
          isTip: true,
          x: tipPos.x,
          z: tipPos.z,
          ix: tipPos.x,
          iz: tipPos.z,
          radius: TIP_RADIUS,
          tangentBias: -bias,
        });
      }
      return bodies;
    };

    for (const [gap, owner, flip, angle] of [
      [PLATE_GAP, true, false, 0],
      [0, true, false, 0],
      [0, true, true, 0],
      [0, true, false, 0.5],
      [0, false, false, 0],
      [0, false, false, 0.8],
      [0, false, false, -0.8],
    ] as const) {
      const bodies = makeBodies(flip, angle);
      relaxBodies(surface, bases, bodies, gap, owner);
      const check = checkLayoutValid(surface, bases, bodies, false);
      if (check.inside && check.noOverlap) {
        chosen = { bodies, scale };
        break;
      }
      const score = (check.inside ? 0 : 10) + check.worstOverlap * 100;
      if (!fallback || score < fallback.score) fallback = { bodies, scale, score };
    }
    if (chosen) break;
  }

  const final = chosen ?? { bodies: fallback?.bodies ?? [], scale: fallback?.scale ?? MIN_TABLE_PLATE_SCALE };
  const result = new Map<string, TableExtras>();
  for (let si = 0; si < seats.length; si++) {
    const s = seats[si]!;
    const sx = s.x * TILE;
    const sz = s.y * TILE;
    const dirty = final.bodies.find((b) => b.seatIndex === si && !b.isTip)!;
    const tip = final.bodies.find((b) => b.seatIndex === si && b.isTip)!;
    result.set(s.id, {
      dirty: { x: dirty.x - sx, z: dirty.z - sz, scale: final.scale },
      tip: { x: tip.x - sx, z: tip.z - sz },
    });
  }
  return result;
}

/** 單一座位版本的髒盤與小費位置（與 layoutFullTableExtras 同一組結果） */
export function layoutTableExtras(level: LevelDef, map: LevelMap, seat: Station): TableExtras {
  return layoutFullTableExtras(level, map, seat).get(seat.id)!;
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
