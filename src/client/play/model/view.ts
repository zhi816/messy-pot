import type { LevelMap, Station } from '../../../shared/levels/types.ts';

/**
 * 鏡頭與點擊的換算。都是純數學，不碰 three.js，所以單元測試可以直接驗證
 * 「整間廚房看得到」「每格夠大」「點哪裡就是哪一格」（docs/design/UI_LAYOUT.md）。
 *
 * 世界座標：1 格 = TILE 公尺，原點在廚房正中央，+x 向右、+z 朝鏡頭、+y 向上。
 */
export const TILE = 0.75;
/** 檯面高度：東西放在這裡 */
export const TOP = 0.52;
/** 後牆模型多高、裝在第一排格子後緣再往後多少 */
const WALL_TALL = 1.55;
const WALL_BACK = 0.29;
/** 很矮的畫面（瀏覽器工具列還在的小手機）：牆和留白都省一點，把位置讓給格子 */
const isLow = (height: number): boolean => height < 350;
/** 後牆露出多高；其餘的沉到檯面後面 */
export const wallShown = (height: number): number => (isLow(height) ? 0.62 : 0.95);
export const wallSink = (height: number): number => WALL_TALL - wallShown(height);
export const FOV = 30;
/** 俯角 50°：看得到臉，一格的高度仍有寬度的 0.77 倍 */
export const PITCH = (50 * Math.PI) / 180;

export interface Insets {
  top: number;
  right: number;
  bottom: number;
  left: number;
}

export interface Point {
  x: number;
  y: number;
}

/** 遊戲中底欄（食譜）的高度，不含 Home 條。介面縮小時也不低於 44 */
export const railHeight = (u: number): number => Math.max(48 * u, 44);
/** 遊戲中廚房四邊的留白。safe：瀏海和 Home 條 */
export function kitchenPad(height: number, u: number, safe: Insets): Insets {
  const gap = isLow(height) ? 3 : 5 * u;
  return {
    top: safe.top + gap,
    right: safe.right + 5 * u,
    bottom: safe.bottom + railHeight(u) + gap,
    left: safe.left + 5 * u,
  };
}

export const worldX = (w: number, col: number): number => (col - (w - 1) / 2) * TILE;
export const worldZ = (h: number, row: number): number => (row - (h - 1) / 2) * TILE;

/** 一台只會俯仰、不會左右轉的鏡頭。shift 是把畫面平移幾個像素，讓廚房避開瀏海和計分列 */
export interface View {
  pitch: number;
  width: number;
  height: number;
  focal: number;
  eye: { x: number; y: number; z: number };
  shift: Point;
}

export function project(v: View, x: number, y: number, z: number): Point {
  const [SIN, COS] = [Math.sin(v.pitch), Math.cos(v.pitch)];
  const [dx, dy, dz] = [x - v.eye.x, y - v.eye.y, z - v.eye.z];
  const depth = -dy * SIN - dz * COS;
  const up = dy * COS - dz * SIN;
  return {
    x: v.width / 2 + v.shift.x + (v.focal * dx) / depth,
    y: v.height / 2 + v.shift.y - (v.focal * up) / depth,
  };
}

/** 畫面上一點往下看，碰到高度 y 的水平面時在哪裡 */
export function unproject(v: View, at: Point, y: number): { x: number; z: number } {
  const [SIN, COS] = [Math.sin(v.pitch), Math.cos(v.pitch)];
  const right = (at.x - v.width / 2 - v.shift.x) / v.focal;
  const up = -(at.y - v.height / 2 - v.shift.y) / v.focal;
  const dy = up * COS - SIN;
  const dz = -up * SIN - COS;
  const t = (y - v.eye.y) / dy;
  return { x: v.eye.x + right * t, z: v.eye.z + dz * t };
}

type Spot = readonly [number, number, number];

/** 讓這些點剛好放進扣掉邊距的畫面，置中 */
function frame(width: number, height: number, pad: Insets, pitch: number, corners: readonly Spot[]): View {
  const focal = height / 2 / Math.tan((FOV * Math.PI) / 360);
  const free = {
    w: Math.max(1, width - pad.left - pad.right),
    h: Math.max(1, height - pad.top - pad.bottom),
  };
  const at = (dist: number): View => ({
    pitch,
    width,
    height,
    focal,
    eye: { x: 0, y: dist * Math.sin(pitch), z: dist * Math.cos(pitch) },
    shift: { x: 0, y: 0 },
  });
  const box = (v: View) => {
    const pts = corners.map((c) => project(v, ...c));
    const xs = pts.map((p) => p.x);
    const ys = pts.map((p) => p.y);
    return { l: Math.min(...xs), r: Math.max(...xs), t: Math.min(...ys), b: Math.max(...ys) };
  };
  let [near, far] = [Math.max(...corners.map((c) => Math.hypot(...c))) + 0.5, 200];
  for (let i = 0; i < 40; i++) {
    const mid = (near + far) / 2;
    const b = box(at(mid));
    if (b.r - b.l <= free.w && b.b - b.t <= free.h) far = mid;
    else near = mid;
  }
  const view = at(far);
  const b = box(view);
  view.shift = {
    x: pad.left + free.w / 2 - (b.l + b.r) / 2,
    y: pad.top + free.h / 2 - (b.t + b.b) / 2,
  };
  return view;
}

/** 讓整間 w×h 的廚房（含檯面與整面後牆）剛好放進扣掉邊距的畫面 */
export function fitView(width: number, height: number, pad: Insets, w: number, h: number): View {
  const [hx, hz] = [(w * TILE) / 2, (h * TILE) / 2];
  const corners = [-hx, hx].flatMap((x): Spot[] => [
    [x, 0, hz],
    [x, TOP, hz],
    [x, 0, -hz],
    [x, wallShown(height), -hz - WALL_BACK],
  ]);
  return frame(width, height, pad, PITCH, corners);
}

/** 大廳裡角色之間的距離 */
export const LINE_UP = 0.82;
/** 平視一排角色：首頁、大廳、換造型用 */
export function fitChefs(width: number, height: number, pad: Insets, count: number): View {
  const half = ((count - 1) * LINE_UP) / 2 + 0.42;
  const corners = [-half, half].flatMap((x): Spot[] => [
    [x, 0, 0.3],
    [x, 1.12, 0],
  ]);
  return frame(width, height, pad, 0.2, corners);
}

/** 結帳單的寬度、和旁邊的人隔多遠（rem 的十倍，和 styles.css 的 .bill 對齊） */
const BILL = { width: 304, gap: 6 } as const;
/** 結算時的出餐檯多高、站在上面的人最高多高（同上） */
const LEDGE = 54;
const TALL = 128;

export interface Spots {
  /** 每個人站的位置：畫面上的 x */
  at: number[];
  /** 每個人分到多寬 */
  wide: number;
  /** 第一個人對面的位置 */
  mirror: number;
}
/** 結帳單在正中間，大家分站兩邊；單數時左邊多一位 */
export function billSpots(width: number, u: number, safe: Insets, n: number): Spots {
  const side = (width - safe.left - safe.right - BILL.width * u) / 2 - BILL.gap * u;
  const left = Math.ceil(n / 2);
  const wide = side / Math.max(1, left);
  const at = Array.from({ length: n }, (_, i) =>
    i < left
      ? safe.left + wide * (i + 0.5)
      : width - safe.right - side + (side / (n - left)) * (i - left + 0.5),
  );
  return { at, wide, mirror: width - safe.right - side / 2 };
}
/** 結算時一個人站在出餐檯上，鏡頭要留的邊 */
export function ledgePad(height: number, u: number, wide: number): Insets {
  const tall = Math.min(TALL * u, wide * 1.5);
  const bottom = (LEDGE - 5) * u;
  return { top: height - bottom - tall, bottom, left: 0, right: 0 };
}
/** 自己站第一個，其他人照座位 */
export const lineOrder = <T extends { i: number }>(seats: readonly T[], me: number): T[] => [
  ...seats.filter((s) => s.i === me),
  ...seats.filter((s) => s.i !== me),
];

/** 廚房中央一格在畫面上有多寬 */
export const cellPixels = (v: View): number =>
  project(v, TILE / 2, TOP, 0).x - project(v, -TILE / 2, TOP, 0).x;

// ───────── 點擊 ─────────
export type Tap = { do: 'move'; cell: number } | { do: 'use'; station: Station } | null;

/**
 * 點在畫面上的一點 → 要走過去的地板，或要使用的工作站。
 * 視線先穿過檯面的高度、再碰到地板，所以先看檯面那格；都不是就找最近的可用格子，
 * 讓點在牆上或邊界外一點點也算數（手指比游標粗）。
 */
export function pick(v: View, map: LevelMap, at: Point): Tap {
  const { grid } = map;
  const spot = (y: number) => {
    const p = unproject(v, at, y);
    return { col: p.x / TILE + (grid.w - 1) / 2, row: p.z / TILE + (grid.h - 1) / 2 };
  };
  const cell = (s: { col: number; row: number }) => {
    const [x, y] = [Math.round(s.col), Math.round(s.row)];
    return x >= 0 && y >= 0 && x < grid.w && y < grid.h ? y * grid.w + x : -1;
  };
  const top = spot(TOP);
  const floor = spot(0);
  const station = map.byCell.get(cell(top)) ?? map.byCell.get(cell(floor));
  if (station) return { do: 'use', station };
  const ground = cell(floor);
  if (ground >= 0 && grid.walk[ground]) return { do: 'move', cell: ground };

  let best: Tap = null;
  let nearest = 0.95;
  for (const s of map.stations) {
    const d = Math.max(Math.abs(s.x - top.col), Math.abs(s.y - top.row));
    if (s.kind !== 'door' && d < nearest) {
      nearest = d;
      best = { do: 'use', station: s };
    }
  }
  return best;
}
