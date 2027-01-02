import { Q } from '../../../shared/config.ts';
import type { Json } from '../../../shared/entities.ts';
import type { LevelDef, LevelMap, Station, TableDef } from '../../../shared/levels/types.ts';
import { poseAt } from '../../../shared/motion.ts';
import { followerSpots, type Spot } from '../../../shared/sim/escort.ts';
import type { Mood } from '../../../shared/sim/rules.ts';
import type {
  CallWire,
  ChefWire,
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
  /** 正在帶這一組的廚師座位（問題 85） */
  by?: number;
  /** 客人已經跟著走時，已經跟上的人各站在哪（格，離廚師近到遠）；x、y 是最後一位 */
  spots?: Spot[];
  /** 客人跟著走時，帶路廚師的位置（格）；人數牌要避開他 */
  lead?: Spot;
  feast?: boolean;
}

/** 候位時每個人在那一格裡的位置（公尺，離格子中心）；幾人組就畫幾個人（問題 111） */
const WAITING: readonly (readonly (readonly [number, number])[])[] = [
  [[0, 0]],
  [
    [-0.08, -0.14],
    [0.08, 0.14],
  ],
  [
    [-0.14, -0.16],
    [0.12, 0],
    [-0.1, 0.18],
  ],
  [
    [-0.2, -0.14],
    [0.08, -0.18],
    [-0.1, 0.18],
    [0.18, 0.14],
  ],
];
/** 5 人以上排兩列、前後錯開 */
const WAITING_CROWD: readonly (readonly [number, number])[] = [
  [-0.28, -0.17],
  [-0.04, -0.17],
  [0.2, -0.17],
  [-0.18, 0.17],
  [0.06, 0.17],
  [0.3, 0.17],
];
export const waitingOffsets = (sz: number): readonly (readonly [number, number])[] =>
  WAITING[Math.max(1, sz) - 1] ?? WAITING_CROWD.slice(0, sz);

/** 廚師在這個 tick 的位置（格） */
export function chefSpot(entities: ReadonlyMap<string, Json>, seat: number, tick: number): Spot | null {
  const wire = entities.get(`c${seat}`) as unknown as ChefWire | undefined;
  if (!wire) return null;
  const pose = poseAt({ x: wire.x, y: wire.y, f: wire.f, w: wire.w ?? null }, tick);
  return { x: pose.x / Q, y: pose.y / Q };
}

/**
 * 候位中的客組。跟著廚師走的那幾組要給 map 才算得出位置；
 * chefs 給畫面上的廚師位置（自己的是預測的），沒給就用伺服器的。
 */
export function hostGroupsOf(
  entities: ReadonlyMap<string, Json>,
  level: LevelDef,
  tick: number,
  map?: LevelMap,
  chefs?: readonly { seat: number; x: number; y: number }[],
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
    let spots: Spot[] | undefined;
    let lead: Spot | undefined;
    if (g.tr && g.by !== undefined && map) {
      const chef = chefs?.find((c) => c.seat === g.by) ?? chefSpot(entities, g.by, tick);
      if (chef) {
        spots = followerSpots(map, chef, g.tr, g.sz);
        lead = { x: chef.x, y: chef.y };
      }
    }
    const at = spots?.[spots.length - 1];
    out.push({
      gid: g.gid,
      sz: g.sz,
      slot: g.slot,
      x: at?.x ?? pos[0],
      y: at?.y ?? pos[1],
      ...(g.by !== undefined ? { by: g.by } : {}),
      ...(spots ? { spots, lead } : {}),
      ...(g.feast ? { feast: true } : {}),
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
  /** 帶這一組的廚師座位 */
  leader?: number;
  /** 客人已經跟著走：只有人數牌點得到，身體不擋地板和工作台 */
  following: boolean;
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
    const bw = (g.by === undefined ? 42 : 62) * u * scale;
    const bh = 20 * u * scale;
    // 候位中：牌子在客人左邊指著他。跟著走：放到不蓋住人的地方——廚師在下面就放客人頭上；
    // 廚師在上面放客人腳下，腳下是底部菜單列就改放廚師頭上
    // 人多時那一格站得比較寬，牌子再往左讓，才數得出幾個人（問題 111）
    let wantX = head.x - (g.sz >= 4 ? 24 : 10) * u - bw / 2;
    let wantY = bodyCenter.y - 2 * u;
    if (g.lead) {
      const at = (height: number) => project(view, worldX(w, g.lead!.x), height, worldZ(h, g.lead!.y));
      const under = foot.y + bh / 2 + 3 * u;
      wantX = head.x;
      wantY = head.y - bh / 2 - 3 * u;
      if (at(0.45).y < bodyCenter.y - 4 * u) {
        if (under + bh / 2 <= view.height - safe.bottom - 62 * u) wantY = under;
        else {
          const top = at(1.35);
          wantX = top.x;
          wantY = top.y - bh / 2;
        }
      }
    }
    const bx = Math.min(view.width - safe.right - bw / 2 - 4, Math.max(safe.left + bw / 2 + 4, wantX));
    let by = Math.max(safe.top + bh / 2 + 4, wantY);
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
      leader: g.by,
      following: g.spots !== undefined,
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
  const waiting = raw.filter((item) => !item.following);
  return raw.map((item) => {
    const i = waiting.indexOf(item);
    const prev = i > 0 ? waiting[i - 1]! : null;
    const next = i >= 0 && i < waiting.length - 1 ? waiting[i + 1]! : null;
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
      ...(item.leader === undefined ? {} : { leader: item.leader }),
      following: item.following,
      worldX: item.worldX,
      worldZ: item.worldZ,
      head: item.head,
      bodyCenter: item.bodyCenter,
      foot: item.foot,
      badgeBox: { x: item.bx - item.bw / 2, y: item.by - item.bh / 2, w: item.bw, h: item.bh },
      hitBox: item.following
        ? { x: item.bx - item.bw / 2, y: item.by - item.bh / 2, w: item.bw, h: item.bh }
        : { x: hitLeft, y: top, w: hitRight - hitLeft, h: Math.max(1, bottom - top) },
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
