import { TICK_HZ } from '../../../shared/config.ts';
import type { Json } from '../../../shared/entities.ts';
import { cellOf, cellX, cellY } from '../../../shared/grid.ts';
import type { LevelDef, LevelMap, ScreenRect, Station } from '../../../shared/levels/types.ts';
import { heatState } from '../../../shared/sim/cooking.ts';
import type {
  BellWire,
  CallWire,
  GuestWalkWire,
  HostGroupWire,
  OrderWire,
  PartyWire,
  Process,
  StationWire,
} from '../../../shared/sim/types.ts';
import {
  type Point,
  pick,
  project,
  type Tap,
  TILE,
  TOP,
  unproject,
  type View,
  worldX,
  worldZ,
} from './view.ts';

/**
 * 大場地雙畫面切換與邊緣提示的純數學模型（ADR-0043、ENTRANCE.md §2.8、UI_LAYOUT.md §3.2）。
 * 不碰 DOM 或 three.js，單元測試可直接驗證切換、門墊防停、重連還原與邊緣提示。
 */

export type ScreenEdge = 'top' | 'bottom' | 'left' | 'right';
export type AlertKind = 'burn' | 'call' | 'order' | 'host' | 'party' | 'ready' | 'guest' | 'clean';

export interface ScreenSplit {
  /** 切分軸：'x' 為左右兩區（共用一欄），'y' 為上下兩區（共用一列） */
  axis: 'x' | 'y';
  /** 共用那一排／欄的格子座標 */
  seam: number;
  /** 包含 seam - 1 的畫面索引（上方或左邊） */
  lowIndex: number;
  /** 包含 seam + 1 的畫面索引（下方或右邊） */
  highIndex: number;
}

export interface ScreenLayout {
  level: LevelDef;
  map: LevelMap;
  screens: readonly ScreenRect[];
  split: ScreenSplit | null;
  /** 共用那一排上的門墊格子（可走） */
  mats: readonly number[];
  matSet: ReadonlySet<number>;
  /**
   * 點下去算點門的格子：門墊加上兩側的前一格（問題 58）。
   * 給 pick() 用：前一格前面有輸送帶／櫃台時，檯面靠後那一段要讓給門口，
   * 不然點前一格會先判到前面的檯面。櫃台中間和靠前那段照舊是櫃台。
   */
  doorTapSet: ReadonlySet<number>;
  /** 與 screens 一一對應的區名 */
  zones: readonly string[];
}

export interface OffScreenAlert {
  screen: number;
  zone: string;
  edge: ScreenEdge;
  kind: AlertKind;
  count: number;
  /** 結帳點到自己時為 true，顯示最明顯 */
  urgent: boolean;
  label: string;
}

const SEAM_HALF = 0.45;
/** 櫃檯關卡「新點餐」邊緣提示只亮入座後 3 秒（60 ticks），避免一直掛在邊緣 */
export const COUNTER_NEW_ORDER_TICKS = 60;
const ALERT_ORDER: Readonly<Record<AlertKind, number>> = {
  burn: 0,
  call: 1,
  order: 2,
  host: 3,
  party: 4,
  ready: 5,
  guest: 6,
  clean: 7,
};
const ALERT_TEXT: Readonly<Record<AlertKind, string>> = {
  burn: '快燒焦',
  call: '結帳',
  order: '新點餐',
  host: '候位',
  party: '大桌客人',
  ready: '做好了',
  guest: '有客人',
  clean: '收盤子',
};

function computeSplit(screens: readonly ScreenRect[]): ScreenSplit | null {
  if (screens.length < 2) return null;
  const [a, b] = [screens[0]!, screens[1]!];
  const [ax, ay, aw, ah] = a;
  const [bx, by, bw, bh] = b;

  // 垂直切（上下兩區，共用一列）
  const oy0 = Math.max(ay, by);
  const oy1 = Math.min(ay + ah - 1, by + bh - 1);
  if (oy0 === oy1 && Math.max(ax, bx) <= Math.min(ax + aw - 1, bx + bw - 1)) {
    const lowIndex = ay < by ? 0 : 1;
    return { axis: 'y', seam: oy0, lowIndex, highIndex: 1 - lowIndex };
  }

  // 水平切（左右兩區，共用一欄）
  const ox0 = Math.max(ax, bx);
  const ox1 = Math.min(ax + aw - 1, bx + bw - 1);
  if (ox0 === ox1 && Math.max(ay, by) <= Math.min(ay + ah - 1, by + bh - 1)) {
    const lowIndex = ax < bx ? 0 : 1;
    return { axis: 'x', seam: ox0, lowIndex, highIndex: 1 - lowIndex };
  }

  return null;
}

function findMats(level: LevelDef, map: LevelMap, split: ScreenSplit | null): number[] {
  if (!split) return [];
  const { grid } = map;
  const isOnSeam = (x: number, y: number) => (split.axis === 'y' ? y === split.seam : x === split.seam);
  const isWalkable = (x: number, y: number) =>
    x >= 0 && y >= 0 && x < grid.w && y < grid.h && grid.walk[cellOf(grid, x, y)] === 1;

  // 若 level.doors 有列出在共用排上的可走格，優先採用
  const fromDoors: number[] = [];
  if (level.doors) {
    for (const [x, y] of level.doors) {
      if (isOnSeam(x, y) && isWalkable(x, y)) {
        const c = cellOf(grid, x, y);
        if (!fromDoors.includes(c)) fromDoors.push(c);
      }
    }
  }
  if (fromDoors.length > 0) return fromDoors;

  const fallback: number[] = [];
  if (split.axis === 'y') {
    for (let x = 0; x < grid.w; x++) {
      if (isWalkable(x, split.seam)) fallback.push(cellOf(grid, x, split.seam));
    }
  } else {
    for (let y = 0; y < grid.h; y++) {
      if (isWalkable(split.seam, y)) fallback.push(cellOf(grid, split.seam, y));
    }
  }
  return fallback;
}

function resolveZoneNames(
  level: LevelDef,
  screens: readonly ScreenRect[],
  split: ScreenSplit | null,
): string[] {
  if (!split) return [level.zones?.[0]?.name ?? level.name];
  const fallback = split.axis === 'y' ? ['上方', '下方'] : ['左邊', '右邊'];
  return screens.map((_, idx) => {
    const match = level.zones?.find((z) => {
      const [zx, zy] = z.cell;
      const coord = split.axis === 'y' ? zy : zx;
      if (idx === split.lowIndex) return coord < split.seam;
      return coord > split.seam;
    });
    return match?.name ?? (idx === split.lowIndex ? fallback[0]! : fallback[1]!);
  });
}

/**
 * 門墊靠某一區那側的前一格（問題 58 的兩格判定）。
 * 這一格必須是可走的地板；上面有櫃台之類的工作站就不算，櫃台照舊點櫃台。
 */
function approachOf(split: ScreenSplit, map: LevelMap, matCell: number, screen: number): number | null {
  const { grid } = map;
  const toward = screen === split.lowIndex ? -1 : 1;
  const x = cellX(grid, matCell) + (split.axis === 'x' ? toward : 0);
  const y = cellY(grid, matCell) + (split.axis === 'y' ? toward : 0);
  if (x < 0 || y < 0 || x >= grid.w || y >= grid.h) return null;
  const cell = cellOf(grid, x, y);
  if (grid.walk[cell] !== 1 || map.byCell.has(cell)) return null;
  return cell;
}

/** 建立關卡的畫面分區模型（單畫面關卡也有單一區） */
export function createScreenLayout(level: LevelDef, map: LevelMap): ScreenLayout {
  const screens: readonly ScreenRect[] =
    level.screens && level.screens.length >= 2 ? level.screens : [[0, 0, map.grid.w, map.grid.h]];
  const split = computeSplit(screens);
  const mats = findMats(level, map, split);
  const doorTapSet = new Set(mats);
  if (split)
    for (const mat of mats)
      for (const screen of [split.lowIndex, split.highIndex]) {
        const approach = approachOf(split, map, mat, screen);
        if (approach !== null) doorTapSet.add(approach);
      }
  return {
    level,
    map,
    screens,
    split,
    mats,
    matSet: new Set(mats),
    doorTapSet,
    zones: resolveZoneNames(level, screens, split),
  };
}

/** 判斷浮點座標屬於哪一區；落在共用排上回傳 'seam' */
export function screenOfPoint(layout: ScreenLayout, x: number, y: number): number | 'seam' {
  const { split } = layout;
  if (!split) return 0;
  const coord = split.axis === 'y' ? y : x;
  if (coord < split.seam - SEAM_HALF) return split.lowIndex;
  if (coord > split.seam + SEAM_HALF) return split.highIndex;
  return 'seam';
}

/**
 * 依廚師目前位置決定自己該看哪一區。
 * 正常走過共用排（門墊）時保留 prevScreen 避免閃動；
 * prevScreen 未提供（開局或斷線重連）時直接依腳下座標決定。
 */
export function resolveScreen(
  layout: ScreenLayout,
  pos: { x: number; y: number },
  prevScreen?: number | null,
): number {
  const { split } = layout;
  if (!split) return 0;
  const hit = screenOfPoint(layout, pos.x, pos.y);
  if (hit !== 'seam') return hit;
  if (prevScreen === split.lowIndex || prevScreen === split.highIndex) return prevScreen;
  const coord = split.axis === 'y' ? pos.y : pos.x;
  return coord <= split.seam ? split.lowIndex : split.highIndex;
}

export function screenForCell(layout: ScreenLayout, cell: number, prevScreen?: number | null): number {
  return resolveScreen(
    layout,
    { x: cellX(layout.map.grid, cell), y: cellY(layout.map.grid, cell) },
    prevScreen,
  );
}

/** 斷線重連回來時直接依廚師腳下位置還原畫面 */
export function screenAfterReconnect(layout: ScreenLayout, pos: { x: number; y: number }): number {
  return resolveScreen(layout, pos, null);
}

export const isDoorMat = (layout: ScreenLayout, cell: number): boolean => layout.matSet.has(cell);

/** 判斷某一格在指定畫面是否看得到、點得到（共用排兩邊都可以） */
export function isCellInScreen(layout: ScreenLayout, screenIndex: number, cell: number): boolean {
  const { split, map } = layout;
  if (!split) return true;
  const hit = screenOfPoint(layout, cellX(map.grid, cell), cellY(map.grid, cell));
  return hit === 'seam' || hit === screenIndex;
}

export const isStationInScreen = (layout: ScreenLayout, screenIndex: number, station: Station): boolean =>
  isCellInScreen(layout, screenIndex, station.cell);

/**
 * 分區建模的店面，某一區實際畫出哪一塊：第一區多畫 3 格進另一區，才看得到欄杆或出餐口後面的設備與桌椅。
 * 樓梯是兩層樓，只畫自己那層。
 */
export function drawnRect(
  rect: ScreenRect,
  index: number,
  w: number,
  h: number,
  stairs: boolean,
): ScreenRect {
  if (stairs || index > 0) return rect;
  const [ox, oy, rw, rh] = rect;
  if (rh < h) return [ox, oy, rw, Math.min(h - oy, rh + 3)];
  if (rw < w) return [ox, oy, Math.min(w - ox, rw + 3), rh];
  return rect;
}

/**
 * 看著某一區時，畫面上畫得出來的範圍，這裡面的東西都點得到（問題 84）。
 * zoned：店面是分區建模的。整間一個模型的店（和簡單畫面）另一區也畫出來，整張地圖都算。
 */
export function shownRect(layout: ScreenLayout, screen: number, zoned: boolean): ScreenRect {
  const { w, h } = layout.map.grid;
  if (!layout.split || !zoned) return [0, 0, w, h];
  const stairs = layout.level.map.some((row) => row.includes('X'));
  return drawnRect(layout.screens[screen]!, screen, w, h, stairs);
}

export function isCellShown(layout: ScreenLayout, [x, y, w, h]: ScreenRect, cell: number): boolean {
  const cx = cellX(layout.map.grid, cell);
  const cy = cellY(layout.map.grid, cell);
  return cx >= x && cy >= y && cx < x + w && cy < y + h;
}

/** 從門墊直接跨到另一區的第一格（門墊上不能停） */
export function stepAcrossMat(layout: ScreenLayout, matCell: number, currentScreen: number): number {
  const { split, map } = layout;
  if (!split) return matCell;
  const { grid } = map;
  const mx = cellX(grid, matCell);
  const my = cellY(grid, matCell);
  const dir = currentScreen === split.lowIndex ? 1 : -1;
  const tx = split.axis === 'x' ? mx + dir : mx;
  const ty = split.axis === 'y' ? my + dir : my;
  if (tx >= 0 && ty >= 0 && tx < grid.w && ty < grid.h) {
    const target = cellOf(grid, tx, ty);
    if (grid.walk[target] === 1) return target;
  }

  // 若正對面被擋住，退而在另一區找最近的可走格
  const targetScreen = 1 - currentScreen;
  let best = matCell;
  let bestDist = Number.POSITIVE_INFINITY;
  for (let c = 0; c < grid.walk.length; c++) {
    if (grid.walk[c] !== 1) continue;
    const cx = cellX(grid, c);
    const cy = cellY(grid, c);
    if (screenOfPoint(layout, cx, cy) !== targetScreen) continue;
    const d = Math.hypot(cx - mx, cy - my);
    if (d < bestDist) {
      bestDist = d;
      best = c;
    }
  }
  return best;
}

/**
 * 問題 58：門墊靠玩家這側的前一格。門口只有共用排一格深太難點，
 * 所以判定做兩格深：門墊本格加上這一格，點到都算點門。
 */
export function doorApproachCell(
  layout: ScreenLayout,
  matCell: number,
  currentScreen: number,
): number | null {
  if (!layout.split) return null;
  return approachOf(layout.split, layout.map, matCell, currentScreen);
}

/** 點到的格子算哪一扇門：門墊本格，或它靠玩家這側的前一格；都不是回 null */
export function matForTapCell(
  layout: ScreenLayout,
  tappedCell: number,
  currentScreen: number,
): number | null {
  if (isDoorMat(layout, tappedCell)) return tappedCell;
  for (const mat of layout.mats) if (doorApproachCell(layout, mat, currentScreen) === tappedCell) return mat;
  return null;
}

/** 處理玩家點擊地板：點門墊或門墊前一格就走到對面第一格；其他看得到的地板，哪一區都直接走過去 */
export function resolveTapCell(
  layout: ScreenLayout,
  tappedCell: number,
  currentScreen: number,
  shown: ScreenRect,
): number | null {
  const mat = matForTapCell(layout, tappedCell, currentScreen);
  if (mat !== null) return stepAcrossMat(layout, mat, currentScreen);
  return isCellShown(layout, shown, tappedCell) ? tappedCell : null;
}

/**
 * 樓梯（1-5、1-6、2-6）連扶手的立體外形，照店面模型量的：[z, y]，z 以樓梯那一排格子的中心為 0、往鏡頭為正。
 * 樓下看到往後上的一段，樓上看到往前下的一段；扶手比樓梯那幾格左右各寬 STAIR_RAIL。
 * tests/unit/play/stairs.test.ts 拿模型的三角面對照。
 */
const STAIR_UP = [
  [1.1, 0],
  [1.1, 0.42],
  [0.45, 0.72],
  [0.24, 2.34],
  [-1.8, 2.34],
  [-1.8, 0],
] as const;
const STAIR_DOWN = [
  [-0.6, 0],
  [-0.6, 0.62],
  [1.62, 0.62],
  [1.62, -1.14],
] as const;
const STAIR_RAIL = 0.2;
/**
 * 樓上那兩排扶手（照模型量的）：每側一根立柱、一根往下樓那頭伸的橫扶手。
 * left、right 是桿子中心離樓梯口左右緣多遠，thick 是桿子半徑。
 * 它們擋在後面地板和桌椅的前面，手指點在桿子上就是點樓梯。
 */
const RAIL = { left: -0.06, right: 0.02, thick: 0.1, height: 0.56, back: -0.5, front: 1.58 } as const;

/** 凸包（逆時針或順時針都行，給 inside 用） */
function hull(points: readonly Point[]): Point[] {
  const sorted = [...points].sort((a, b) => a.x - b.x || a.y - b.y);
  const cross = (o: Point, a: Point, b: Point) => (a.x - o.x) * (b.y - o.y) - (a.y - o.y) * (b.x - o.x);
  const half = (list: readonly Point[]) => {
    const out: Point[] = [];
    for (const p of list) {
      while (out.length > 1 && cross(out.at(-2)!, out.at(-1)!, p) <= 0) out.pop();
      out.push(p);
    }
    return out.slice(0, -1);
  };
  return [...half(sorted), ...half(sorted.reverse())];
}

/** 這一層的樓梯在畫面上占的多邊形；沒有樓梯回 null */
export function stairOutline(v: View, layout: ScreenLayout, screen: number): Point[] | null {
  const { split, map, mats, level } = layout;
  if (!split || mats.length === 0 || !level.map.some((row) => row.includes('X'))) return null;
  const { grid } = map;
  const cols = mats.map((m) => cellX(grid, m));
  const half = TILE / 2 + STAIR_RAIL;
  const sides = [worldX(grid.w, Math.min(...cols)) - half, worldX(grid.w, Math.max(...cols)) + half];
  const z = worldZ(grid.h, split.seam);
  const profile = screen === split.highIndex ? STAIR_UP : STAIR_DOWN;
  return hull(sides.flatMap((x) => profile.map(([dz, y]) => project(v, x, y, z + dz))));
}

const inside = (poly: readonly Point[], { x, y }: Point): boolean => {
  let hit = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [a, b] = [poly[i]!, poly[j]!];
    if (a.y > y !== b.y > y && x < ((b.x - a.x) * (y - a.y)) / (b.y - a.y) + a.x) hit = !hit;
  }
  return hit;
};

/** 點到線段的距離（畫面像素） */
function toSegment(at: Point, a: Point, b: Point): number {
  const [dx, dy] = [b.x - a.x, b.y - a.y];
  const t = Math.max(0, Math.min(1, ((at.x - a.x) * dx + (at.y - a.y) * dy) / (dx * dx + dy * dy || 1)));
  return Math.hypot(at.x - a.x - t * dx, at.y - a.y - t * dy);
}

/** 手指是不是正點在樓上的扶手或立柱上（樓下那側扶手後面沒有要讓的東西） */
function onStairRail(v: View, layout: ScreenLayout, screen: number, at: Point): boolean {
  const { split, map, mats } = layout;
  if (!split || screen === split.highIndex) return false;
  const { grid } = map;
  const cols = mats.map((m) => cellX(grid, m));
  const z = worldZ(grid.h, split.seam);
  return [
    worldX(grid.w, Math.min(...cols)) - TILE / 2 + RAIL.left,
    worldX(grid.w, Math.max(...cols)) + TILE / 2 + RAIL.right,
  ].some((x) => {
    const foot = project(v, x, 0, z + RAIL.back);
    const top = project(v, x, RAIL.height, z + RAIL.back);
    const end = project(v, x, RAIL.height, z + RAIL.front);
    const reach = project(v, x + RAIL.thick, RAIL.height, z + RAIL.back).x - top.x;
    return Math.min(toSegment(at, foot, top), toSegment(at, top, end)) <= reach;
  });
}

/**
 * 點在樓梯上（哪一階、哪邊扶手都算）：回傳那一道樓梯的格子，不是回 null。
 * hit 是照平常算法點到的東西：手指同時正正按在這一層的工作檯或地板那一格上時以它們為準，
 * 不讓樓梯搶走；只是靠得近（pick 給手指的寬容範圍）的不算。
 */
function stairAt(v: View, layout: ScreenLayout, screen: number, at: Point, hit: Tap): number | null {
  const poly = stairOutline(v, layout, screen);
  const rail = onStairRail(v, layout, screen, at);
  if (!poly || !(rail || inside(poly, at))) return null;
  const { grid } = layout.map;
  if (hit && !rail) {
    const cell = hit.do === 'use' ? hit.station.cell : hit.cell;
    const floor = grid.walk[cell] === 1 && !layout.doorTapSet.has(cell);
    const here = screenOfPoint(layout, cellX(grid, cell), cellY(grid, cell)) === screen;
    const under = (height: number) => {
      const p = unproject(v, at, height);
      return (
        Math.round(p.x / TILE + (grid.w - 1) / 2) === cellX(grid, cell) &&
        Math.round(p.z / TILE + (grid.h - 1) / 2) === cellY(grid, cell)
      );
    };
    if (here && (hit.do === 'use' || floor) && (under(0) || under(TOP))) return null;
  }
  // 四道樓梯裡挑畫面上離手指最近的那一道
  const off = (m: number) =>
    Math.abs(project(v, worldX(grid.w, cellX(grid, m)), 0, worldZ(grid.h, cellY(grid, m))).x - at.x);
  return layout.mats.reduce((best, m) => (off(m) < off(best) ? m : best));
}

/** 點下去要做的事：畫面上畫出來的都算，另一區也是（問題 84）；點到牆、店外或沒畫出來的地方回 null */
export function tapInScreen(
  v: View,
  layout: ScreenLayout,
  screen: number,
  at: Point,
  shown: ScreenRect,
): Tap {
  const hit = pick(v, layout.map, at, layout.doorTapSet);
  const stair = stairAt(v, layout, screen, at, hit);
  if (stair !== null) return { do: 'move', cell: stepAcrossMat(layout, stair, screen) };
  if (!hit) return null;
  if (hit.do === 'use') return isCellShown(layout, shown, hit.station.cell) ? hit : null;
  const cell = resolveTapCell(layout, hit.cell, screen, shown);
  return cell === null ? null : { do: 'move', cell };
}

/**
 * 點在不能站的地方：走到看得到的格子裡離手指最近的可站格（問題 79、84），手指在哪一區就去哪一區。
 * 門墊不算，手指點歪才不會停在門口。
 */
export function nearestStand(v: View, layout: ScreenLayout, at: Point, shown: ScreenRect): number | null {
  const { grid } = layout.map;
  const floor = unproject(v, at, 0);
  const col = floor.x / TILE + (grid.w - 1) / 2;
  const row = floor.z / TILE + (grid.h - 1) / 2;
  let best: number | null = null;
  let nearest = Number.POSITIVE_INFINITY;
  for (let c = 0; c < grid.walk.length; c++) {
    if (grid.walk[c] !== 1 || layout.matSet.has(c) || !isCellShown(layout, shown, c)) continue;
    const d = Math.hypot(cellX(grid, c) - col, cellY(grid, c) - row);
    if (d < nearest) {
      nearest = d;
      best = c;
    }
  }
  return best;
}

/** 離指定格子最近的門墊（曼哈頓距離） */
export function nearestDoorMat(layout: ScreenLayout, fromCell: number): number | null {
  if (layout.mats.length === 0) return null;
  const { grid } = layout.map;
  const fx = cellX(grid, fromCell);
  const fy = cellY(grid, fromCell);
  let best = layout.mats[0]!;
  let bestDist = Number.POSITIVE_INFINITY;
  for (const m of layout.mats) {
    const d = Math.abs(cellX(grid, m) - fx) + Math.abs(cellY(grid, m) - fy);
    if (d < bestDist) {
      bestDist = d;
      best = m;
    }
  }
  return best;
}

/** 點邊緣提示用：找最近的門墊，並回傳它對面那一區的第一格 */
export function crossViaNearestMat(
  layout: ScreenLayout,
  fromCell: number,
  currentScreen: number,
): number | null {
  const mat = nearestDoorMat(layout, fromCell);
  if (mat === null) return null;
  return stepAcrossMat(layout, mat, currentScreen);
}

/** 另一區位於目前畫面的哪一條邊 */
export function edgeToOtherScreen(layout: ScreenLayout, currentScreen: number): ScreenEdge | null {
  const { split } = layout;
  if (!split) return null;
  if (split.axis === 'y') return currentScreen === split.lowIndex ? 'bottom' : 'top';
  return currentScreen === split.lowIndex ? 'right' : 'left';
}

/** 算出嚴格在另一區的提示（快燒焦、結帳、新點餐、大桌、做好了、有客人等餐、收盤子），同類合併。問題 53：已點餐等上菜的客人、做好待拿的菜、桌上髒盤也算另一區有工作 */
export function offScreenAlerts(
  layout: ScreenLayout,
  entities: ReadonlyMap<string, Json>,
  tick: number,
  me: number,
  currentScreen: number,
): OffScreenAlert[] {
  const { split, map, level } = layout;
  if (!split) return [];
  const otherScreen = currentScreen === split.lowIndex ? split.highIndex : split.lowIndex;
  const edge = edgeToOtherScreen(layout, currentScreen)!;
  const zone = layout.zones[otherScreen] ?? '';

  const isStrictlyOther = (x: number, y: number): boolean => screenOfPoint(layout, x, y) === otherScreen;

  const counts: Record<AlertKind, number> = {
    burn: 0,
    call: 0,
    order: 0,
    host: 0,
    party: 0,
    ready: 0,
    guest: 0,
    clean: 0,
  };
  let callUrgent = false;
  const partyAlerts: Array<{ urgent: boolean; label: string }> = [];

  const call = entities.get('n') as unknown as CallWire | undefined;
  if (call) {
    const st = map.byId.get(call.at);
    if (st && isStrictlyOther(st.x, st.y)) {
      counts.call = 1;
      if (call.seat === me) callUrgent = true;
    }
  }

  for (const [key, value] of entities) {
    const tag = key[0];
    if (tag === 's') {
      const st = map.byId.get(key);
      if (!st || !isStrictlyOther(st.x, st.y)) continue;
      const wire = value as unknown as StationWire;
      const burning = wire.fire === 1;
      const heat =
        st.kind === 'stove' && st.item !== undefined && wire.cook !== undefined
          ? heatState(st.item as Process, wire.cook, tick)
          : null;
      if (burning || heat === 'warn' || heat === 'burnt') counts.burn++;
      else if (heat === 'done') counts.ready++;
      // 桌上的髒盤等著收（水槽裡的是等著洗，不算收盤子）
      if ((st.kind === 'chair' || st.kind === 'table') && wire.d) counts.clean += wire.d;
    } else if (tag === 'o') {
      const o = value as unknown as OrderWire;
      // 還沒送齊就是在等：桌邊等上菜、自助餐等空盤或在餐檯前等菜、櫃檯等取餐
      const waiting = o.buf
        ? (o.buf.s === 'plate' && !o.buf.p) || o.buf.s === 'wait'
        : o.r.some((_, i) => ((o.got >> i) & 1) === 0);
      if (o.at) {
        const st = map.byId.get(o.at);
        if (st && isStrictlyOther(st.x, st.y)) {
          if (o.ask === 1) counts.order++;
          else if (waiting) counts.guest++;
        }
      } else if (o.stand !== undefined && level.stand?.[o.stand]) {
        const [sx, sy] = level.stand[o.stand]!;
        if (isStrictlyOther(sx, sy)) {
          if (tick - o.b >= 0 && tick - o.b < COUNTER_NEW_ORDER_TICKS) counts.order++;
          else if (waiting) counts.guest++;
        }
      }
    } else if (tag === 'h') {
      const g = value as unknown as HostGroupWire;
      const pos = level.seating?.host?.[g.slot];
      if (pos && g.by === undefined && isStrictlyOther(pos[0], pos[1])) counts.host++;
    } else if (tag === 't') {
      const p = value as unknown as PartyWire;
      if (p.in > 0) continue;
      const tbl = level.tables?.[p.table];
      if (!tbl) continue;
      const cx = tbl.at[0] + (tbl.size[0] - 1) / 2;
      const cy = tbl.at[1] + (tbl.size[1] - 1) / 2;
      if (isStrictlyOther(cx, cy)) {
        if (p.gone === 1) {
          partyAlerts.push({ urgent: false, label: `${zone}　不來了` });
        } else if (tick >= p.k1) {
          const clean = p.wait === 'clean';
          partyAlerts.push({ urgent: clean, label: `${zone}　${clean ? '先收桌' : '等位中'}` });
        } else {
          const seconds = Math.max(0, Math.ceil((p.k1 - tick) / TICK_HZ));
          partyAlerts.push({ urgent: false, label: `${zone}　${p.size} 位 ${seconds}` });
        }
        counts.party++;
      }
    } else if (tag === 'w') {
      const w = value as unknown as GuestWalkWire;
      let target: readonly [number, number] | null = null;
      if (w.at) {
        const st = map.byId.get(w.at);
        if (st) target = [st.x, st.y];
      } else if (w.stand !== undefined && level.stand?.[w.stand]) {
        target = level.stand[w.stand]!;
      } else if (map.entrance) {
        target = [map.entrance.x, map.entrance.y];
      }
      if (target && isStrictlyOther(target[0], target[1])) counts.guest++;
    }
  }

  const out: OffScreenAlert[] = [];
  for (const kind of ['burn', 'call', 'order', 'host', 'party', 'ready', 'guest', 'clean'] as const) {
    const count = counts[kind];
    if (count === 0) continue;
    if (kind === 'party') {
      const first = partyAlerts.find((a) => a.urgent) ?? partyAlerts[0]!;
      out.push({
        screen: otherScreen,
        zone,
        edge,
        kind,
        count,
        urgent: first.urgent,
        label: first.label,
      });
      continue;
    }
    const base = `${zone}　${ALERT_TEXT[kind]}`;
    out.push({
      screen: otherScreen,
      zone,
      edge,
      kind,
      count,
      urgent: kind === 'call' && callUrgent,
      label: count > 1 ? `${base} ×${count}` : base,
    });
  }

  const b = entities.get('b') as unknown as BellWire | undefined;
  if (b && level.bell) {
    const [px, py] = level.bell.prep[0]!;
    const [sx, sy] = level.bell.stall[0]!;
    if (b.students.length > 0 && isStrictlyOther(sx, sy)) {
      const urgent = b.active && b.at - tick <= 10 * TICK_HZ;
      out.push({
        screen: otherScreen,
        zone,
        edge,
        kind: 'guest',
        count: b.students.length,
        urgent,
        label: `${zone}　學生來了 ×${b.students.length}`,
      });
    }
    if (b.prep.length > 0 && isStrictlyOther(px, py)) {
      out.push({
        screen: otherScreen,
        zone,
        edge,
        kind: 'ready',
        count: b.prep.length,
        urgent: false,
        label: `${zone}　備餐 ×${b.prep.length}`,
      });
    }
  }
  return out.sort((a, b) => Number(b.urgent) - Number(a.urgent) || ALERT_ORDER[a.kind] - ALERT_ORDER[b.kind]);
}
