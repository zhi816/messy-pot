import type { Json } from '../../../shared/entities.ts';
import type { LevelDef, LevelMap, Station, TableDef } from '../../../shared/levels/types.ts';
import type { Mood } from '../../../shared/sim/rules.ts';
import type {
  CallWire,
  HostGroupWire,
  OrderWire,
  SeatedGroupWire,
  StationWire,
} from '../../../shared/sim/types.ts';
import { type Box, hudBoxes } from './bubbles.ts';
import { moodOf } from './hud.ts';
import { type Insets, type Point, project, TILE, type View, worldX, worldZ } from './view.ts';

/**
 * 帶位模式（1-4 起）的候位、選桌高亮與補貨配對顏色。
 * 純計算、不碰 DOM 或 three.js，overlay.ts、director.ts 與 kitchen.ts 共用同一份規則。
 */

export interface PairColor {
  fill: string;
  edge: string;
  light: string;
}

const PAIR_PALETTE: Readonly<Record<string, PairColor>> = {
  'cucumber-salad': { fill: '#4ea662', edge: '#2f6d3d', light: '#dff2e1' },
  'winter-melon-tea': { fill: '#c9822c', edge: '#8a5414', light: '#f8ead3' },
};

const PAIR_FALLBACK: readonly PairColor[] = [
  { fill: '#4ea662', edge: '#2f6d3d', light: '#dff2e1' },
  { fill: '#c9822c', edge: '#8a5414', light: '#f8ead3' },
  { fill: '#4f7185', edge: '#334d5c', light: '#dce6ec' },
];

export function stockPairColor(item: string | undefined, pairIdx = 0): PairColor {
  if (item && PAIR_PALETTE[item]) return PAIR_PALETTE[item]!;
  return PAIR_FALLBACK[Math.abs(pairIdx) % PAIR_FALLBACK.length]!;
}

/** 候位區的一組客人（供畫面顯示與點擊選取） */
export interface HostGroupView {
  gid: number;
  sz: number;
  slot: number;
  x: number;
  y: number;
  b: number;
  d: number;
  n: number;
  left: number;
  mood: Mood;
}

export function hostGroupsOf(
  entities: ReadonlyMap<string, Json>,
  level: LevelDef,
  tick: number,
): HostGroupView[] {
  const host = level.seating?.host;
  if (!host || host.length === 0) return [];
  const out: HostGroupView[] = [];
  for (const [key, value] of entities) {
    if (key[0] !== 'h') continue;
    const g = value as unknown as HostGroupWire;
    const pos = host[g.slot];
    if (!pos) continue;
    const left = Math.min(1, Math.max(0, (g.d - tick) / Math.max(1, g.n)));
    out.push({
      gid: g.gid,
      sz: g.sz,
      slot: g.slot,
      x: pos[0],
      y: pos[1],
      b: g.b,
      d: g.d,
      n: g.n,
      left,
      mood: moodOf(left),
    });
  }
  return out.sort((a, b) => a.slot - b.slot || a.gid - b.gid);
}

export type TableStateKind = 'free' | 'dirty' | 'busy';
export type TableHighlightKind = 'exact' | 'fit' | 'dirty' | 'dim';

export interface TableSeatInfo {
  tid: number;
  def: TableDef;
  seats: number;
  chairs: Station[];
  status: TableStateKind;
  highlight: TableHighlightKind | null;
}

/** 與伺服器 Game.tableStatus / seatGroup 一致的桌子狀態與高亮判定 */
export function tableSeatInfos(
  level: LevelDef,
  map: LevelMap,
  entities: ReadonlyMap<string, Json>,
  selectedSz: number | null,
): TableSeatInfo[] {
  const tables = level.tables;
  if (!tables || tables.length === 0) return [];
  const call = entities.get('n') as unknown as CallWire | undefined;
  const orderChairs = new Set<string>();
  const busyTables = new Set<number>();
  for (const [key, value] of entities) {
    if (key[0] === 'o') {
      const o = value as unknown as OrderWire;
      if (o.at) orderChairs.add(o.at);
    } else if (key[0] === 'w') {
      const w = value as unknown as { at?: string };
      if (w.at) orderChairs.add(w.at);
    } else if (key[0] === 'q') {
      const q = value as unknown as SeatedGroupWire;
      busyTables.add(q.tid);
    }
  }
  if (call?.at) orderChairs.add(call.at);

  return tables.map((def, tid) => {
    const chairs = map.stations
      .filter((s) => s.kind === 'chair' && s.table === tid)
      .sort((a, b) => a.cell - b.cell);
    const seats = def.seats ?? chairs.length;
    let busy = busyTables.has(tid);
    let dirty = false;
    if (!busy) {
      for (const c of chairs) {
        const wire = entities.get(c.id) as StationWire | undefined;
        if (orderChairs.has(c.id) || wire?.eat !== undefined || wire?.again === 1) {
          busy = true;
          break;
        }
        if ((wire?.d ?? 0) > 0 || wire?.tip !== undefined) dirty = true;
      }
    }
    const status: TableStateKind = busy ? 'busy' : dirty ? 'dirty' : 'free';
    let highlight: TableHighlightKind | null = null;
    if (selectedSz !== null) {
      if (status === 'free' && seats === selectedSz) highlight = 'exact';
      else if (status === 'free' && seats > selectedSz) highlight = 'fit';
      else if (status === 'dirty' && seats >= selectedSz) highlight = 'dirty';
      else highlight = 'dim';
    }
    return { tid, def, seats, chairs, status, highlight };
  });
}

/** 桌子在世界座標上的桌面範圍（公尺），給 2D overlay 投影邊框與暗遮罩 */
export function tableWorldRect(
  map: LevelMap,
  def: TableDef,
): { minX: number; maxX: number; minZ: number; maxZ: number } {
  const { w, h } = map.grid;
  const [tw, th] = def.size;
  const cx = worldX(w, def.at[0] + (tw - 1) / 2);
  const cz = worldZ(h, def.at[1] + (th - 1) / 2);
  const hw = (tw * TILE - 0.04) / 2;
  const hd = (th * TILE - 0.04) / 2;
  return { minX: cx - hw, maxX: cx + hw, minZ: cz - hd, maxZ: cz + hd };
}

/** 桌心在世界座標上的位置（公尺） */
export function tableCenterWorld(map: LevelMap, def: TableDef): { x: number; z: number } {
  const { w, h } = map.grid;
  const [tw, th] = def.size;
  return {
    x: worldX(w, def.at[0] + (tw - 1) / 2),
    z: worldZ(h, def.at[1] + (th - 1) / 2),
  };
}

/** 候位客人人數牌與互不重疊的點擊區 */
export interface HostBadgeLayout {
  gid: number;
  sz: number;
  slot: number;
  left: number;
  mood: Mood;
  selected: boolean;
  scale: number;
  worldX: number;
  worldZ: number;
  head: Point;
  bodyCenter: Point;
  foot: Point;
  badgeBox: Box;
  /** 只涵蓋客人本體、依相鄰身體中心中點切分的互不重疊熱區 */
  hitBox: Box;
}

/**
 * 計算候位組人數牌與點擊熱區：
 * 1. 每張牌子避開右上角時間／暫停且彼此上下不重疊；
 * 2. 每個客人點擊區依相鄰槽位身體中心的中點切分，確保點頭／身體／腳都選到自己那組。
 */
export function layoutHostBadges(
  groups: readonly HostGroupView[],
  view: View,
  map: LevelMap,
  u: number,
  safe: Insets,
  selectedGroupId: number | null,
): HostBadgeLayout[] {
  if (groups.length === 0) return [];
  const { w, h } = map.grid;
  const huds = hudBoxes(view.width, u, safe);
  const raw = groups.map((g) => {
    const wx = worldX(w, g.x);
    const wz = worldZ(h, g.y);
    const head = project(view, wx, 0.96, wz);
    const bodyCenter = project(view, wx, 0.45, wz);
    const foot = project(view, wx, 0.0, wz);
    const selected = selectedGroupId === g.gid;
    const scale = selected ? 1.12 : 1;
    const bw = 42 * u * scale;
    const bh = 20 * u * scale;
    const bx = Math.min(
      view.width - safe.right - bw / 2 - 4,
      Math.max(safe.left + bw / 2 + 4, head.x - 10 * u - bw / 2),
    );
    let by = Math.max(safe.top + bh / 2 + 4, bodyCenter.y - 2 * u);
    // 若水平重疊到右上角時間或暫停鈕，將牌子下移到按鈕底部之下
    const bLeft = bx - bw / 2;
    const bRight = bx + bw / 2;
    for (const hud of huds) {
      if (bLeft < hud.x + hud.w + 2 && bRight > hud.x - 2 && by - bh / 2 < hud.y + hud.h + 2) {
        by = Math.max(by, hud.y + hud.h + 4 + bh / 2);
      }
    }
    return {
      gid: g.gid,
      sz: g.sz,
      slot: g.slot,
      left: g.left,
      mood: g.mood,
      selected,
      scale,
      worldX: wx,
      worldZ: wz,
      head,
      bodyCenter,
      foot,
      bx,
      by,
      bw,
      bh,
    };
  });

  // 依螢幕上下順序排好，保證 4 張人數牌彼此不重疊（由上往下推開，超出下緣再往回擠）
  raw.sort((a, b) => a.bodyCenter.y - b.bodyCenter.y || a.slot - b.slot);
  const gap = 2 * u;
  for (let i = 1; i < raw.length; i++) {
    const prev = raw[i - 1]!;
    const curr = raw[i]!;
    const minY = prev.by + prev.bh / 2 + gap + curr.bh / 2;
    if (curr.by < minY) curr.by = minY;
  }
  const maxBottom = view.height - safe.bottom - 48 * u;
  for (let i = raw.length - 1; i >= 0; i--) {
    const curr = raw[i]!;
    if (curr.by + curr.bh / 2 > maxBottom) curr.by = maxBottom - curr.bh / 2;
    if (i > 0) {
      const prev = raw[i - 1]!;
      const maxPrevY = curr.by - curr.bh / 2 - gap - prev.bh / 2;
      if (prev.by > maxPrevY) prev.by = maxPrevY;
    }
  }

  // 身體熱區垂直切線：配合 2.5D 遮擋順序（前面的頭會蓋住後面的腳），以前一組與下一組的頭頂 y 切分，確保互不重疊且點頭／身體都選對
  return raw.map((item, i) => {
    const prev = i > 0 ? raw[i - 1]! : null;
    const next = i < raw.length - 1 ? raw[i + 1]! : null;
    const bodyTop = Math.min(item.head.y - 4 * u, item.bodyCenter.y - 22);
    const bodyBottom = Math.max(item.foot.y + 4 * u, item.bodyCenter.y + 22);
    const top = prev
      ? Math.max(bodyTop, Math.min(item.head.y - 1, (prev.bodyCenter.y + item.bodyCenter.y) / 2))
      : bodyTop;
    const bottom = next
      ? Math.min(bodyBottom, Math.min(next.head.y - 1, (item.bodyCenter.y + next.bodyCenter.y) / 2))
      : bodyBottom;
    const hitLeft = Math.min(item.bodyCenter.x - 22, item.head.x - 12 * u, item.foot.x - 12 * u);
    const hitRight = Math.max(item.bodyCenter.x + 22, item.head.x + 12 * u, item.foot.x + 12 * u);
    return {
      gid: item.gid,
      sz: item.sz,
      slot: item.slot,
      left: item.left,
      mood: item.mood,
      selected: item.selected,
      scale: item.scale,
      worldX: item.worldX,
      worldZ: item.worldZ,
      head: item.head,
      bodyCenter: item.bodyCenter,
      foot: item.foot,
      badgeBox: { x: item.bx - item.bw / 2, y: item.by - item.bh / 2, w: item.bw, h: item.bh },
      hitBox: { x: hitLeft, y: top, w: hitRight - hitLeft, h: Math.max(1, bottom - top) },
    };
  });
}

const inBox = (p: Point, b: Box): boolean => p.x >= b.x && p.x <= b.x + b.w && p.y >= b.y && p.y <= b.y + b.h;

/** 點擊是否命中候位組人數牌或身體熱區（先比對互不重疊的人數牌，再比對身體切分熱區） */
export function hitHostGroupBox(laid: readonly HostBadgeLayout[], at: Point): number | null {
  for (const item of laid) {
    if (inBox(at, item.badgeBox)) return item.gid;
  }
  for (const item of laid) {
    if (inBox(at, item.hitBox)) return item.gid;
  }
  return null;
}

/** 巷口小館帶位關卡：四種桌型由淺木到深木一眼分得出大小 */
export function seatTableWood(seats: number): { top: string; edge: string; base: string } {
  if (seats <= 1) return { top: '#ebd3ad', edge: '#c99e6b', base: '#9e754a' };
  if (seats === 2) return { top: '#cf9c66', edge: '#a87643', base: '#7d5430' };
  if (seats <= 4) return { top: '#9b6a42', edge: '#744a2a', base: '#54351e' };
  return { top: '#6f472c', edge: '#4d2f1b', base: '#362013' };
}
