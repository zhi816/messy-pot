import type { LevelDef, LevelMap, ScreenRect, Station } from '../../../shared/levels/types.ts';
import {
  type Around,
  type Ask,
  type Box,
  BUBBLE,
  framed,
  hudBoxes,
  orderSlots,
  orderWidth,
  type Placed,
  payWidth,
  placeBubbles,
  placeOne,
} from './bubbles.ts';
import { holdKeep } from './hold.ts';
import { maxPlateCount, seatPlateBounds } from './plates.ts';
import { guestsBelow, isStand, type Place, placesOf, shifted, wholeMap } from './seats.ts';
import {
  cellPixels,
  GUEST,
  type Insets,
  project,
  railHeight,
  TILE,
  TOP,
  type View,
  worldX,
  worldZ,
} from './view.ts';

/** 把關卡換成泡泡要避開的東西。大場地分兩個畫面時，rect 是其中一個 */
export interface Sight {
  level: LevelDef;
  map: LevelMap;
  view: View;
  u: number;
  safe: Insets;
  rect?: ScreenRect;
  /** 坐著的客人比原本的高多少公尺（新客人頭比較大），泡泡才不會蓋到頭 */
  tall?: number;
}

export const headOf = (view: View, g: { x: number; y: number; z: number }) => {
  const top = project(view, g.x, g.y + GUEST.head, g.z);
  return { x: top.x, y: top.y, chin: project(view, g.x, g.y + GUEST.chin, g.z).y };
};

/** 平放在高度 y、半寬 r（公尺）、前後 deep 的東西，在畫面上的框 */
function lying(view: View, x: number, z: number, y: number, r: number, deep: number): Box {
  const [a, b] = [project(view, x, y, z - deep), project(view, x, y, z + deep)];
  const w = (cellPixels(view) * r) / TILE;
  return { x: (a.x + b.x) / 2 - w, y: a.y, w: w * 2, h: b.y - a.y };
}

/** 這一關的訂單泡泡最多佔幾格：照最寬的留位子 */
export const mostSlots = (level: LevelDef): number =>
  Math.max(1, ...[...level.cycle, ...(level.change?.orderCycle ?? [])].map(orderSlots));

export interface Scenery {
  /** 放菜的格子和出餐口，附上是哪一個，排不下時才說得出來 */
  plates: { id: string; box: Box }[];
  door: Box | null;
  /** 自助餐檯上「還有幾份」的牌子（scene/overlay.ts 的 station） */
  stocks: Box[];
  tops: Box[];
}

/** 進度環、餐檯牌子浮在檯面上方多高（公尺） */
export const BADGE_LIFT = 0.28;

export function sceneryOf({ level, map, view, u, rect = wholeMap(map) }: Sight): Scenery {
  const [ox, oy, w, h] = rect;
  const here = map.stations.filter((s) => s.x >= ox && s.x < ox + w && s.y >= oy && s.y < oy + h);
  const at = (s: Station) => [worldX(w, s.x - ox), worldZ(h, s.y - oy)] as const;
  const top = (s: Station): Box => lying(view, ...at(s), TOP, 0.33, 0.33);
  const plates = here.flatMap((s) => {
    if (s.kind === 'serve') return [{ id: s.id, box: top(s) }];
    if (s.kind !== 'chair') return [];
    const [x, z] = at(s);
    const bounds = seatPlateBounds(level, map, s, maxPlateCount(level));
    return [{ id: s.id, box: lying(view, x + bounds.x, z + bounds.z, 0.42, bounds.rx, bounds.rz) }];
  });
  const gate = here.find((s) => s.kind === 'entrance');
  const lane = level.lane?.[0];
  let door: Box | null = null;
  if (gate) {
    const [x, z] = at(gate);
    const [t, b] = [project(view, x, 1, z), project(view, x, 0, z)];
    const half = cellPixels(view) / 2;
    door = { x: t.x - half, y: t.y, w: half * 2, h: b.y - t.y };
  } else if (lane && placesOf(level, map, rect).some((p) => isStand(p.id))) {
    const [x, z] = [worldX(w, lane[0] - ox), worldZ(h, lane[1] - oy)];
    const [t, b] = [project(view, x, GUEST.head, z), project(view, x, GUEST.chin, z)];
    door = { x: t.x - 10, y: t.y, w: 20, h: b.y - t.y };
  }
  const stocks = here
    .filter((s) => s.kind === 'buffet')
    .map((s) => {
      const [x, z] = at(s);
      const p = project(view, x, TOP + BADGE_LIFT, z);
      const half = Math.min(23 * u, cellPixels(view) / 2 - 2);
      return { x: p.x - half, y: p.y - 16 * u, w: half * 2, h: 20 * u };
    });
  const tops = here
    .filter((s) => !['serve', 'chair', 'table', 'entrance', 'belt', 'door'].includes(s.kind))
    .map(top);
  return { plates, door, stocks, tops };
}

const guestsIn = ({ level, map, rect, tall = 0 }: Sight): Place[] =>
  placesOf(level, map, rect).map((p) => (isStand(p.id) ? p : { ...p, y: p.y + tall }));

/** 每位客人的泡泡要多大、頭在哪裡 */
export function asksOf(sight: Sight, places: readonly Place[] = guestsIn(sight)): Ask[] {
  const { view, u } = sight;
  const { level } = sight;
  const w = Math.max(orderWidth(mostSlots(level)), level.service === 'counter' ? 0 : BUBBLE.ask) * u;
  return places.map((p) => ({ id: p.id, ...headOf(view, p), w, h: BUBBLE.h * u, toward: p.toward }));
}

/** 食譜欄的盤子和菜名凸出上緣多少（styles.css 的 .dome、.tray > b） */
const LIP = 7;
/** 泡泡可以放的範圍：下面到食譜欄凸出來的盤子為止 */
export function areaOf({ view, u, safe }: Sight): Box {
  const gap = (BUBBLE.edge + 1) * u;
  return {
    x: safe.left + gap,
    y: safe.top + gap,
    w: view.width - safe.left - safe.right - gap * 2,
    h: view.height - safe.top - safe.bottom - railHeight(u) - LIP * u - gap * 2,
  };
}

export function aroundOf(sight: Sight, more: readonly Box[] = []): Around {
  const { plates, door, stocks, tops } = sceneryOf(sight);
  const { view, u, safe } = sight;
  // 換菜單/斷線提示（.news）：泡泡避開，座位變多後 4-6 會蓋到
  const [one, two] = sight.level.screens ?? [];
  const stacked = one && two && one[1] !== two[1];
  const news: Box = {
    x: (view.width - 250 * u) / 2,
    y: guestsBelow(sight.level) ? 37 * u : view.height - (48 + (stacked ? 46 : 18) + 27) * u,
    w: 250 * u,
    h: 27 * u,
  };
  return {
    area: areaOf(sight),
    keep: [
      ...hudBoxes(view.width, u, safe),
      ...plates.map((p) => p.box),
      ...(door ? [door] : []),
      ...(stacked ? [news] : []),
      ...more,
    ],
    // 「放下」只在拿東西時出現，泡泡盡量讓開；真的沒位子時寧可被它蓋住，也不蓋檯面
    marks: [...stocks, holdKeep(sight.level, view, u, safe)],
    tops,
    u,
  };
}

/** 這一局每個位置的泡泡放哪裡。開關卡時算一次，轉螢幕才重算 */
export interface Plan {
  places: ReadonlyMap<string, Place>;
  /** 等點餐、等菜 */
  orders: ReadonlyMap<string, Placed>;
  /** 叫人結帳：旁邊放得下名字就寬一點，放不下就用原本的位置，只畫頭像和金幣 */
  pays: ReadonlyMap<string, Placed>;
  /** 站位滿了，等結帳的那位和新客人站在一起時用（四個人玩才會發生） */
  spares: ReadonlyMap<string, Placed>;
}

/** 結帳泡泡放得下四個字、三個字、兩個字的名字 */
const PAY_WIDTHS = ['誰都可以', '三個字', '兩字'].map(payWidth);
/** 結帳泡泡最多離原本的位置多遠，再遠就看不出是誰的 */
const NEAR = 48;

export function planBubbles(sight: Sight, more: readonly Box[] = [], only?: readonly Place[]): Plan {
  const { view, u, safe } = sight;
  const places = only ?? guestsIn(sight);
  const asks = asksOf(sight, places);
  const around = aroundOf(sight, more);
  const orders = new Map(placeBubbles(asks, around).map((b) => [b.id, b]));
  const pays = new Map<string, Placed>();
  const spares = new Map<string, Placed>();
  for (const [k, ask] of asks.entries()) {
    const own = orders.get(ask.id);
    if (!own) continue;
    const boxes = [...orders.values()].map((b) => ({ id: b.id, box: framed(b, BUBBLE.edge * u) }));
    const others = boxes.filter((b) => b.id !== ask.id).map((b) => b.box);
    const free = { ...around, keep: [...around.keep, ...(around.marks ?? []), ...others], near: own };
    const pay = PAY_WIDTHS.filter((w) => w * u > ask.w)
      .map((w) => placeOne({ ...ask, w: w * u }, asks, free))
      .find((b) => b && gapOf(b, own) <= NEAR * u);
    pays.set(ask.id, pay ?? own);
    if (!isStand(ask.id)) continue;
    const moved = { ...ask, w: BUBBLE.one * u, ...headOf(view, shifted(places[k]!)) };
    const all = boxes.map((b) => b.box);
    const spare =
      placeOne(moved, asks, { ...around, keep: [...around.keep, ...all] }) ??
      // 真的沒位子：寧可蓋到檯面，也不要兩個泡泡疊在一起
      placeOne(moved, [], { ...around, keep: [...hudBoxes(view.width, u, safe), ...all] });
    spares.set(ask.id, spare ?? own);
  }
  return { places: new Map(places.map((p) => [p.id, p])), orders, pays, spares };
}
const gapOf = (a: Box, b: Box): number => Math.hypot(a.x + a.w / 2 - b.x - b.w / 2, a.y - b.y);
