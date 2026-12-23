import type { Json } from '../../../shared/entities.ts';
import type { LevelMap, Station } from '../../../shared/levels/types.ts';
import type { CallWire, StationWire } from '../../../shared/sim/types.ts';
import { seatOf } from '../scene/kitchen.ts';
import { callView, type OrderView, orderViews } from './hud.ts';
import { type Point, project, RAIL, type View, worldX, worldZ } from './view.ts';

/**
 * 客人頭上訂單泡泡的位置與尺寸。純計算，不碰畫布；
 * 耐心圓餅比例、櫃檯客人排隊、防重疊都在這裡，畫面只負責畫。
 */

export const uiScale = (width: number, height: number): number =>
  Math.min(1.8, Math.max(0.9, Math.min(width / 667, height / 375)));

/** 剩餘耐心對應的圓餅掃過比例，夾在 0–1 */
export const pieSweep = (left: number): number => Math.min(1, Math.max(0, left));

export interface Rect {
  x: number;
  y: number;
  w: number;
  h: number;
}

export const overlaps = (a: Rect, b: Rect, gap = 3): boolean =>
  a.x < b.x + b.w + gap && a.x + a.w + gap > b.x && a.y < b.y + b.h + gap && a.y + a.h + gap > b.y;

export const rectOf = (cx: number, cy: number, w: number, h: number): Rect => ({
  x: cx - w / 2,
  y: cy - h / 2,
  w,
  h,
});

/** 分數、計時、暫停、燈號、左側按鈕、底欄：泡泡不可蓋住 */
export function hudObstacles(width: number, height: number): Rect[] {
  const u = uiScale(width, height);
  const rem = 10 * u;
  return [
    { x: 0.4 * rem, y: 0.2 * rem, w: 9.4 * rem, h: 5.4 * rem },
    { x: width - 13.2 * rem, y: 0.1 * rem, w: 12.4 * rem, h: 4.8 * rem },
    { x: width - 5.6 * rem, y: 4.9 * rem, w: 4.2 * rem, h: 2.2 * rem },
    { x: 0.2 * rem, y: 6.2 * rem, w: 5.4 * rem, h: 10.4 * rem },
    { x: 0, y: height - RAIL * u, w: width, h: RAIL * u },
  ];
}

export type GuestKind = 'ask' | 'order' | 'plates' | 'call';

export interface GuestBubble {
  id: string;
  kind: GuestKind;
  head: Point;
  w: number;
  h: number;
  order?: OrderView;
  /** 指名結帳要顯示的名字；誰都可以時是「誰都可以」 */
  callName?: string;
  callLeft?: number;
  mood: 'green' | 'yellow' | 'red';
  left: number;
  hurry: boolean;
  named: boolean;
  plates: number;
}

export interface PlacedBubble extends GuestBubble {
  x: number;
  y: number;
  tail: number;
}

const ASK = { w: 54, h: 40 };
const PIE = 22;
const DISH = 24;
const TAIL = 12;

export function bubbleSize(kind: GuestKind, dishes: number, scale: number): { w: number; h: number } {
  if (kind === 'ask') return { w: ASK.w * scale, h: ASK.h * scale };
  if (kind === 'plates') return { w: 44 * scale, h: 40 * scale };
  if (kind === 'call') return { w: 78 * scale, h: 40 * scale };
  const n = Math.max(1, dishes);
  return { w: (12 + n * DISH + PIE + 8) * scale, h: 40 * scale };
}

/** 已開放、可以站客人的出餐口，由左到右 */
export function openServes(map: LevelMap, entities: ReadonlyMap<string, Json>): Station[] {
  return map.stations
    .filter((s) => {
      if (s.kind !== 'serve') return false;
      const wire = entities.get(s.id) as StationWire | undefined;
      return wire?.off !== 1;
    })
    .sort((a, b) => a.x - b.x || a.y - b.y);
}

export interface CounterSeat {
  order: OrderView;
  station: Station;
  depth: number;
}

/** 櫃檯單依出現順序排到出餐口；窗口不夠就在同一窗口後面排隊 */
export function assignCounterOrders(orders: readonly OrderView[], serves: readonly Station[]): CounterSeat[] {
  if (serves.length === 0) return [];
  const waiting = orders.filter((o) => o.table === null);
  return waiting.map((order, i) => ({
    order,
    station: serves[i % serves.length]!,
    depth: Math.floor(i / serves.length),
  }));
}

/** 排隊客人往旁邊錯開，避免疊在同一個窗口上 */
export const queueShift = (depth: number): number =>
  depth === 0 ? 0 : (depth % 2 === 1 ? 1 : -1) * Math.ceil(depth / 2) * 0.4;

export function guestHead(
  view: View,
  map: LevelMap,
  station: Station,
  depth = 0,
): Point {
  const { w, h } = map.grid;
  const seat = seatOf(map, station);
  const raise = station.kind === 'serve' ? 0.2 : 0;
  return project(
    view,
    worldX(w, station.x) + seat.x + queueShift(depth),
    1.08 + seat.y + raise,
    worldZ(h, station.y) + seat.z,
  );
}

const tableBusy = (entities: ReadonlyMap<string, Json>, id: string): boolean => {
  for (const [key, value] of entities) {
    if (key[0] !== 'o') continue;
    if ((value as { at?: string }).at === id) return true;
  }
  const call = entities.get('n') as CallWire | undefined;
  return call?.at === id;
};

/** 這一格要畫在客人頭上的內容：點餐、上菜、收盤、指名結帳 */
export function guestBubbles(
  view: View,
  map: LevelMap,
  entities: ReadonlyMap<string, Json>,
  tick: number,
  nameOf: (seat: number) => string,
): GuestBubble[] {
  const scale = uiScale(view.width, view.height);
  const orders = orderViews(entities, tick);
  const call = callView(entities, tick);
  const out: GuestBubble[] = [];

  for (const o of orders) {
    if (!o.table) continue;
    const station = map.byId.get(o.table);
    if (!station) continue;
    const kind: GuestKind = o.asking ? 'ask' : 'order';
    const size = bubbleSize(kind, o.dishes.length, scale);
    out.push({
      id: o.key,
      kind,
      head: guestHead(view, map, station),
      ...size,
      order: o,
      mood: o.mood,
      left: o.left,
      hurry: o.hurry,
      named: o.named,
      plates: 0,
    });
  }

  const serves = openServes(map, entities);
  for (const seat of assignCounterOrders(orders, serves)) {
    const size = bubbleSize('order', seat.order.dishes.length, scale);
    out.push({
      id: seat.order.key,
      kind: 'order',
      head: guestHead(view, map, seat.station, seat.depth),
      ...size,
      order: seat.order,
      mood: seat.order.mood,
      left: seat.order.left,
      hurry: seat.order.hurry,
      named: seat.order.named,
      plates: 0,
    });
  }

  if (call) {
    const station = map.byId.get(call.at);
    if (station) {
      const size = bubbleSize('call', 0, scale);
      const named = call.seat === null ? '誰都可以' : nameOf(call.seat);
      out.push({
        id: 'call',
        kind: 'call',
        head: guestHead(view, map, station),
        ...size,
        callName: named,
        callLeft: call.left,
        mood: call.left > 0.6 ? 'green' : call.left > 0.3 ? 'yellow' : 'red',
        left: call.left,
        hurry: false,
        named: true,
        plates: 0,
      });
    }
  }

  for (const station of map.stations) {
    if (station.kind !== 'table' || tableBusy(entities, station.id)) continue;
    const wire = entities.get(station.id) as StationWire | undefined;
    if (!wire || wire.eat !== undefined) continue;
    const plates = wire.d ?? 0;
    if (plates <= 0) continue;
    const size = bubbleSize('plates', 0, scale);
    out.push({
      id: `plates:${station.id}`,
      kind: 'plates',
      head: guestHead(view, map, station),
      ...size,
      mood: 'yellow',
      left: 1,
      hurry: false,
      named: false,
      plates,
    });
  }

  return out;
}

const clamp = (v: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, v));

const boxOf = (b: PlacedBubble): Rect => rectOf(b.x, b.y, b.w, b.h);

function pushOut(b: PlacedBubble, block: Rect, width: number): void {
  const box = boxOf(b);
  if (!overlaps(box, block, 2)) return;
  const left = block.x - b.w / 2 - 4;
  const right = block.x + block.w + b.w / 2 + 4;
  const up = block.y - b.h / 2 - 4;
  const goLeft = Math.abs(b.x - left) <= Math.abs(b.x - right);
  if (block.y + block.h > b.head.y - 8 && up + b.h / 2 < b.head.y - 6) {
    b.y = Math.min(b.y, up);
    return;
  }
  b.x = goLeft ? left : right;
  b.x = clamp(b.x, b.w / 2 + 4, width - b.w / 2 - 4);
}

/** 把泡泡放在客人頭上：不蓋臉、不互疊、不壓 HUD 與底欄 */
export function layoutBubbles(
  bubbles: readonly GuestBubble[],
  view: View,
  obstacles: readonly Rect[] = hudObstacles(view.width, view.height),
): PlacedBubble[] {
  const placed: PlacedBubble[] = bubbles.map((b) => {
    const y = b.head.y - TAIL - b.h / 2;
    return { ...b, x: b.head.x, y, tail: TAIL };
  });

  const top = 4;
  const floor = view.height - RAIL * uiScale(view.width, view.height) - 4;

  for (let n = 0; n < 14; n++) {
    for (const b of placed) {
      b.x = clamp(b.x, b.w / 2 + 4, view.width - b.w / 2 - 4);
      const maxBottom = b.head.y - 5;
      if (b.y + b.h / 2 > maxBottom) b.y = maxBottom - b.h / 2;
      if (b.y - b.h / 2 < top) b.y = top + b.h / 2;
      if (b.y + b.h / 2 > floor) b.y = floor - b.h / 2;
      if (b.y + b.h / 2 > maxBottom) {
        // 頭頂上方不夠：改往旁邊讓，箭頭仍垂直對準頭頂
        const side = b.head.x < view.width / 2 ? 1 : -1;
        b.x = clamp(b.head.x + side * (b.w * 0.55), b.w / 2 + 4, view.width - b.w / 2 - 4);
        b.y = Math.min(b.head.y - TAIL - b.h / 2, maxBottom - b.h / 2);
        if (b.y - b.h / 2 < top) b.y = top + b.h / 2;
      }
      for (const block of obstacles) pushOut(b, block, view.width);
      b.tail = Math.max(8, b.head.y - (b.y + b.h / 2));
    }

    placed.sort((a, b) => a.head.y - b.head.y || a.head.x - b.head.x);
    for (let i = 0; i < placed.length; i++) {
      for (let j = i + 1; j < placed.length; j++) {
        const a = placed[i]!;
        const b = placed[j]!;
        if (!overlaps(boxOf(a), boxOf(b), 4)) continue;
        const dx = b.x - a.x;
        const dy = b.y - a.y;
        if (Math.abs(dx) >= Math.abs(dy) - 2) {
          const push = (a.w + b.w) / 2 + 5 - Math.abs(dx);
          const dir = dx === 0 ? (a.head.x <= b.head.x ? -1 : 1) : Math.sign(dx) || 1;
          a.x -= (dir * push) / 2;
          b.x += (dir * push) / 2;
        } else {
          const push = (a.h + b.h) / 2 + 5 - Math.abs(dy);
          if (a.head.y <= b.head.y) a.y -= push;
          else b.y -= push;
        }
      }
    }
  }

  for (const b of placed) {
    b.x = clamp(b.x, b.w / 2 + 4, view.width - b.w / 2 - 4);
    const maxBottom = b.head.y - 5;
    if (b.y + b.h / 2 > maxBottom) b.y = maxBottom - b.h / 2;
    if (b.y - b.h / 2 < top) b.y = top + b.h / 2;
    // 箭頭落點必須還在泡泡寬度內，才能垂直往下指
    const half = b.w / 2 - 8;
    if (b.head.x < b.x - half) b.x = b.head.x + half;
    if (b.head.x > b.x + half) b.x = b.head.x - half;
    b.x = clamp(b.x, b.w / 2 + 4, view.width - b.w / 2 - 4);
    b.tail = Math.max(8, b.head.y - (b.y + b.h / 2));
  }
  return placed;
}

export const placedRect = (b: PlacedBubble): Rect => boxOf(b);
