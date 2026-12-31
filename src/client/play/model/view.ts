import { cellX, cellY } from '../../../shared/grid.ts';
import type { LevelMap, ScreenRect, Station } from '../../../shared/levels/types.ts';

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
export const WALL_TALL = 1.55;
const WALL_BACK = 0.29;
/** 很矮的畫面（瀏覽器工具列還在的小手機）：牆和留白都省一點，把位置讓給格子 */
const isLow = (height: number): boolean => height < 350;
/** 後牆露出多高；其餘的沉到檯面後面。有客人站在外面的關卡看 wallFor */
export const wallShown = (height: number): number => (isLow(height) ? 0.62 : 0.95);
export const FOV = 30;
/** 俯角 50°：看得到臉，一格的高度仍有寬度的 0.77 倍 */
export const PITCH = (50 * Math.PI) / 180;

/** 鏡頭的俯角（弧度）和垂直視角（度） */
export interface Look {
  pitch: number;
  fov: number;
}
export const LOOK: Look = { pitch: PITCH, fov: FOV };
/**
 * 個別關卡的鏡頭（問題 88）。2-1 客人站在下面的街上：俯角高一點，看得到更多街面；
 * 視角窄一點、退遠一點，兩側的牆才不會往外倒。其他關的泡泡和按鈕版面照 LOOK 排，不跟著換
 */
export const LEVEL_LOOK: Readonly<Record<string, Look>> = {
  '2-1': { pitch: (55 * Math.PI) / 180, fov: 16 },
};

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

/** 一個要放進畫面的點，和它外面還要留多少 px */
interface Spot {
  at: readonly [number, number, number];
  up?: number;
  down?: number;
}
const spots = (...all: Spot['at'][]): Spot[] => all.map((at) => ({ at }));

/** 讓這些點剛好放進扣掉邊距的畫面，置中 */
function frame(
  width: number,
  height: number,
  pad: Insets,
  pitch: number,
  corners: readonly Spot[],
  fov = FOV,
): View {
  const focal = height / 2 / Math.tan((fov * Math.PI) / 360);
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
    const all = corners.map((c) => ({ ...project(v, ...c.at), ...c }));
    return {
      l: Math.min(...all.map((p) => p.x)),
      r: Math.max(...all.map((p) => p.x)),
      t: Math.min(...all.map((p) => p.y - (p.up ?? 0))),
      b: Math.max(...all.map((p) => p.y + (p.down ?? 0))),
    };
  };
  let [near, far] = [Math.max(...corners.map((c) => Math.hypot(...c.at))) + 0.5, 200];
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

/** 1、2 主題重設計新店面（df565b6 接入）：下載失敗或地圖不符時退回簡單畫面，不擋遊玩 */
export const REDESIGN_SHOPS: ReadonlySet<string> = new Set([
  '1-1',
  '1-2',
  '1-3',
  '1-4',
  '1-5',
  '1-6',
  '2-1',
  '2-2',
  '2-3',
  '2-4',
  '2-5',
  '2-6',
]);

/** 有新店面的關卡。店面本身四面有牆，鏡頭可以靠近一點，前面那道矮牆藏到食譜欄後面 */
export const SHOP_LEVELS: ReadonlySet<string> = new Set([
  ...REDESIGN_SHOPS,
  '4-1',
  '4-2',
  '4-3',
  '4-4',
  '5-1',
  '5-2',
  '5-3',
  '5-4',
  '3-6',
  '4-5',
  '4-6',
  '5-5',
  '5-6',
]);
/** 讓整間 w×h 的廚房（含檯面與整面後牆）剛好放進扣掉邊距的畫面。snug：靠近一點，見 SHOP_LEVELS */
export function fitView(
  width: number,
  height: number,
  pad: Insets,
  w: number,
  h: number,
  snug = false,
): View {
  const corners = room(w, h, wallShown(height));
  // 前排只要檯面看得到，檯面以下（櫃門和前牆）可以被食譜欄蓋住
  if (snug)
    return frame(
      width,
      height,
      pad,
      PITCH,
      corners.filter(({ at: [, y, z] }) => y > 0 || z < 0),
    );
  return frame(width, height, pad, PITCH, corners);
}
const room = (w: number, h: number, wall: number): Spot[] => {
  const [hx, hz] = [(w * TILE) / 2, (h * TILE) / 2];
  return [-hx, hx].flatMap((x) => [
    ...spots([x, 0, hz], [x, TOP, hz], [x, 0, -hz], [x, TOP, -hz]),
    ...(wall > 0 ? spots([x, wall, -hz - WALL_BACK]) : []),
  ]);
};

/** 玩家和客人整體縮成幾倍，每一關都一樣：走道看起來不擠，兩邊還是差不多大。桌椅和檯面不縮 */
export const PEOPLE = 0.9;
/** 站在地圖外的客人：頭頂和下巴多高、左右各留多寬（公尺） */
export const GUEST = { head: 0.9, chin: 0.42, half: 0.32 } as const;
/**
 * 客人站在地圖外時，那一側多留多少給他的泡泡（ENTRANCE.md §2.6）。
 * under：站在下緣時頭上就是出餐口，泡泡放在下巴底下，有空就再低一點，不蓋到頭；寬的場地上下有空，多留一層。
 * beside：左右至少留 56，有空位時留多一點，泡泡才不會被左邊的按鈕擠進廚房。
 * 後面的數字只在格子幾乎不會變小時才用
 */
const ROOM = { over: 40, under: [34, 48, 72], beside: [56, 80, 104, 132] } as const;

/** 後牆露出多高。客人站在上面時不放牆，不然會被擋住；下面多站一排客人的大場地矮一點，很矮的畫面就不放 */
export function wallFor(height: number, rows: number, stands: readonly { y: number }[]): number {
  if (stands.some((s) => s.y < 0)) return 0;
  if (stands.length === 0) return wallShown(height);
  if (isLow(height)) return rows > 6 ? 0 : wallShown(height);
  return rows > 7 ? 0.42 : wallShown(height);
}

/** 整間廚房連同站在外面的客人一起放進畫面。stands：站位，以畫面左上角那一格為 0,0 */
export function fitKitchen(
  width: number,
  height: number,
  u: number,
  safe: Insets,
  [w, h]: readonly [number, number],
  stands: readonly { x: number; y: number; look?: Look }[] = [],
  snug = false,
): View {
  const look = stands.find((s) => s.look)?.look ?? LOOK;
  const pad = kitchenPad(height, u, safe);
  // 9 排深的廚房也要靠近一點，不然小手機上一格不到 40 px
  if (stands.length === 0) return fitView(width, height, pad, w, h, snug || h > 8);
  const left = stands.some((s) => s.x < 0);
  const right = stands.some((s) => s.x > w - 1 && s.y < 3);
  const view = (under: number, beside: number): View => {
    const corners = room(w, h, wallFor(height, h, stands));
    for (const { x, y } of stands) {
      const [cx, z] = [worldX(w, x), worldZ(h, y)];
      const down = y > h - 1 ? under * u + (isLow(height) ? 1.5 : 0) : 0;
      for (const s of [-GUEST.half, GUEST.half]) {
        corners.push({ at: [cx + s, GUEST.head, z], up: y < 0 ? ROOM.over * u : 0 });
        corners.push({ at: [cx + s, GUEST.chin, z], down });
      }
    }
    const sides = {
      left: left ? safe.left + beside * u : pad.left,
      right: right ? safe.right + beside * u : pad.right,
    };
    return frame(width, height, { ...pad, ...sides }, look.pitch, corners, look.fov);
  };
  let best = view(ROOM.under[0], ROOM.beside[0]);
  // 格子本來就大的關卡，縮一點點沒關係
  const cell = Math.min(cellPixels(best), Math.max(48, cellPixels(best) * 0.96));
  for (const under of ROOM.under)
    for (const beside of ROOM.beside) {
      const next = view(under, beside);
      if (cellPixels(next) > cell - 0.01) best = next;
    }
  return best;
}

/** 大廳裡角色之間的距離 */
export const LINE_UP = 0.82;
/** 平視角色時，鏡頭往下看多少（弧度） */
export const FRONT_PITCH = 0.2;
/** 平視一排角色：首頁、大廳、換造型用 */
export function fitChefs(width: number, height: number, pad: Insets, count: number): View {
  const half = ((count - 1) * LINE_UP) / 2 + 0.42;
  return frame(
    width,
    height,
    pad,
    FRONT_PITCH,
    [-half, half].flatMap((x) => spots([x, 0, 0.3], [x, 1.12, 0])),
  );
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
const NO_MATS: ReadonlySet<number> = new Set();
/** 檯面中心往後超過這麼多格的那一段讓給門墊：兩邊都還有六成以上點得到 */
const MAT_SHARE = 0.16;
/**
 * 椅子、桌子、垃圾桶比一格小，後面那格地板的正中央在檯面高度上卻落在它們身上。
 * 檯面中心往後超過這麼多格的那一段讓給地板，坐著的客人身體還是點得到（問題 79）
 */
const LOW_SHARE = 0.24;
const LOW_KINDS: ReadonlySet<Station['kind']> = new Set(['chair', 'table', 'trash']);
export type Tap = { do: 'move'; cell: number } | { do: 'use'; station: Station } | null;

/**
 * 點在畫面上的一點 → 要走過去的地板，或要使用的工作站。
 * 視線先穿過檯面的高度、再碰到地板，所以先看檯面那格；都不是就找最近的可用格子，
 * 讓點在牆上或邊界外一點點也算數（手指比游標粗）。
 *
 * mats 是大場地換區用的門墊和它兩側的前一格（問題 58）。門口前面有檯面時會被擋住大半，
 * 所以檯面靠後那一段讓給門口，不然只剩幾個像素點得到，會過不去另一區；檯面中間和靠前那段照舊。
 */
export function pick(v: View, map: LevelMap, at: Point, mats: ReadonlySet<number> = NO_MATS): Tap {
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
  const ground = cell(floor);
  const walk = ground >= 0 && grid.walk[ground] === 1;
  const share = mats.has(ground)
    ? MAT_SHARE
    : station && walk && LOW_KINDS.has(station.kind)
      ? LOW_SHARE
      : null;
  if (station && !(share !== null && station.y - top.row > share)) return { do: 'use', station };
  if (walk) return { do: 'move', cell: ground };

  let best: Tap = null;
  let nearest = 0.95;
  for (const m of mats) {
    const d = Math.max(Math.abs(cellX(grid, m) - floor.col), Math.abs(cellY(grid, m) - floor.row));
    if (d < nearest) {
      nearest = d;
      best = { do: 'move', cell: m };
    }
  }
  if (best) return best;
  for (const s of map.stations) {
    const d = Math.max(Math.abs(s.x - top.col), Math.abs(s.y - top.row));
    if (s.kind !== 'door' && d < nearest) {
      nearest = d;
      best = { do: 'use', station: s };
    }
  }
  return best;
}

/** 把局部畫面的鏡頭平移到整張地圖的世界座標，3D 模型與點擊共用同一套偏移 */
export function shiftView(
  view: View,
  [mapW, mapH]: readonly [number, number],
  [ox, oy, rw, rh]: ScreenRect,
): View {
  const dx = (ox + (rw - 1) / 2 - (mapW - 1) / 2) * TILE;
  const dz = (oy + (rh - 1) / 2 - (mapH - 1) / 2) * TILE;
  if (dx === 0 && dz === 0) return view;
  return { ...view, eye: { x: view.eye.x + dx, y: view.eye.y, z: view.eye.z + dz } };
}

/** 計算分畫面所需的局部鏡頭（泡泡佈局用）與世界鏡頭（3D 繪製與點擊用） */
export function fitScreen(
  width: number,
  height: number,
  u: number,
  safe: Insets,
  mapSize: readonly [number, number],
  rect: ScreenRect,
  stands: readonly { x: number; y: number; look?: Look }[] = [],
  snug = false,
): { local: View; world: View } {
  const local = fitKitchen(width, height, u, safe, [rect[2], rect[3]], stands, snug);
  return { local, world: shiftView(local, mapSize, rect) };
}
