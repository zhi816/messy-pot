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
import { type Point, pick, type Tap, TILE, unproject, type View } from './view.ts';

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

/** 處理玩家點擊地板：點門墊或門墊前一格就走到對面第一格；點另一區不能直接走過去 */
export function resolveTapCell(
  layout: ScreenLayout,
  tappedCell: number,
  currentScreen: number,
): number | null {
  const mat = matForTapCell(layout, tappedCell, currentScreen);
  if (mat !== null) return stepAcrossMat(layout, mat, currentScreen);
  if (!isCellInScreen(layout, currentScreen, tappedCell)) return null;
  return tappedCell;
}

/** 點下去要做的事，只算目前這一區的；點到牆、店外或另一區回 null */
export function tapInScreen(v: View, layout: ScreenLayout, screen: number, at: Point): Tap {
  const hit = pick(v, layout.map, at, layout.doorTapSet);
  if (!hit) return null;
  if (hit.do === 'use') return isStationInScreen(layout, screen, hit.station) ? hit : null;
  const cell = resolveTapCell(layout, hit.cell, screen);
  return cell === null ? null : { do: 'move', cell };
}

/**
 * 點在不能站的地方：走到目前這一區裡離手指最近的可站格（問題 79）。
 * 門墊不算，手指點歪才不會換區。
 */
export function nearestStand(v: View, layout: ScreenLayout, screen: number, at: Point): number | null {
  const { grid } = layout.map;
  const floor = unproject(v, at, 0);
  const col = floor.x / TILE + (grid.w - 1) / 2;
  const row = floor.z / TILE + (grid.h - 1) / 2;
  let best: number | null = null;
  let nearest = Number.POSITIVE_INFINITY;
  for (let c = 0; c < grid.walk.length; c++) {
    if (grid.walk[c] !== 1 || layout.matSet.has(c) || !isCellInScreen(layout, screen, c)) continue;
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
