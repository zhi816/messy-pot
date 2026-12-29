import type { Json } from '../../../shared/entities.ts';
import type { LevelDef, LevelMap, Station, TableDef } from '../../../shared/levels/types.ts';
import type { Mood } from '../../../shared/sim/rules.ts';
import type { CallWire, HostGroupWire, OrderWire, StationWire } from '../../../shared/sim/types.ts';
import { moodOf } from './hud.ts';
import { TILE, worldX, worldZ } from './view.ts';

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
  for (const [key, value] of entities) {
    if (key[0] === 'o') {
      const o = value as unknown as OrderWire;
      if (o.at) orderChairs.add(o.at);
    } else if (key[0] === 'w') {
      const w = value as unknown as { at?: string };
      if (w.at) orderChairs.add(w.at);
    }
  }
  if (call?.at) orderChairs.add(call.at);

  return tables.map((def, tid) => {
    const chairs = map.stations
      .filter((s) => s.kind === 'chair' && s.table === tid)
      .sort((a, b) => a.cell - b.cell);
    const seats = def.seats ?? chairs.length;
    let busy = false;
    let dirty = false;
    for (const c of chairs) {
      const wire = entities.get(c.id) as StationWire | undefined;
      if (orderChairs.has(c.id) || wire?.eat !== undefined || wire?.again === 1) {
        busy = true;
        break;
      }
      if ((wire?.d ?? 0) > 0 || wire?.tip !== undefined) dirty = true;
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

/** 巷口小館帶位關卡：四種桌型由淺木到深木一眼分得出大小 */
export function seatTableWood(seats: number): { top: string; edge: string; base: string } {
  if (seats <= 1) return { top: '#ebd3ad', edge: '#c99e6b', base: '#9e754a' };
  if (seats === 2) return { top: '#cf9c66', edge: '#a87643', base: '#7d5430' };
  if (seats <= 4) return { top: '#9b6a42', edge: '#744a2a', base: '#54351e' };
  return { top: '#6f472c', edge: '#4d2f1b', base: '#362013' };
}
