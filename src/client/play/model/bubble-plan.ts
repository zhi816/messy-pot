import type { LevelDef, LevelMap, ScreenRect, Station } from '../../../shared/levels/types.ts';
import {
  type Around,
  type Ask,
  type Box,
  BUBBLE,
  cover,
  framed,
  freest,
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

/**
 * 自助餐檯的廚房側是哪一邊（問題 45）：相鄰能走、又不是客人地板（floor 0）的那格。
 * 每一關的餐檯都只有一邊是廚房、另一邊是客人；找不到就回 {0,0}，牌子留在原位。
 */
export function kitchenSide(map: LevelMap, s: Station): { dx: number; dy: number } {
  const { w, h, walk } = map.grid;
  for (const [dx, dy] of [
    [1, 0],
    [-1, 0],
    [0, 1],
    [0, -1],
  ] as const) {
    const [x, y] = [s.x + dx, s.y + dy];
    if (x < 0 || y < 0 || x >= w || y >= h) continue;
    const cell = y * w + x;
    if (walk[cell] && !map.floor[cell]) return { dx, dy };
  }
  return { dx: 0, dy: 0 };
}

/** 餐檯上那盤菜在畫面上的框：盤子半徑約 0.24 公尺，食物再往上凸一點 */
export function buffetDishBox(view: View, x: number, z: number, u: number): Box {
  const box = lying(view, x, z, TOP, 0.24, 0.24);
  return { ...box, y: box.y - 4 * u, h: box.h + 4 * u };
}

/**
 * 「還剩幾份」的牌子放哪裡（問題 45）：往廚房側挪，不蓋菜盤，也不進客人泡泡那一側。
 * 左右是餐檯的關卡挪 0.66 公尺（約 0.88 格），牌子邊緣離開盤子；
 * 廚房在後面（北）挪 0.34 公尺就夠，牌子在盤子後上方；
 * 廚房在前面（南、朝鏡頭）不能只往前挪，會擋在盤子前面，改掛在餐檯前臉下方。
 * at 是餐檯格中心在 view 座標系的世界座標（局部畫面和整張地圖各算各的，畫面位置一樣）。
 */
export function stockBadgeBox(
  view: View,
  map: LevelMap,
  s: Station,
  u: number,
  at: readonly [number, number],
): Box {
  const { dx, dy } = kitchenSide(map, s);
  const [off, height] =
    dx !== 0
      ? [0.66, TOP + BADGE_LIFT]
      : dy < 0
        ? [0.34, TOP + BADGE_LIFT]
        : dy > 0
          ? [0.42, TOP - 0.34]
          : [0, TOP + BADGE_LIFT];
  const p = project(view, at[0] + dx * off, height, at[1] + dy * off);
  const w = Math.min(46 * u, cellPixels(view) - 4);
  const h = 20 * u;
  return { x: p.x - w / 2, y: p.y - 6 * u - h / 2, w, h };
}

/** 空的時候牌子會脈衝放大 6%，過濾候選位時連放大後一起算 */
const pulsed = (b: Box): Box => ({
  x: b.x - b.w * 0.03,
  y: b.y - b.h * 0.03,
  w: b.w * 1.06,
  h: b.h * 1.06,
});

/**
 * 自助餐數量牌的備選位置（問題 68）：
 * ① 原預設廚房側（與 stockBadgeBox 完全一致）
 * ② 更往廚房側挪開一格（避開站在餐檯旁的玩家身體）
 * ③ 廚房側沿餐檯錯開（避開相鄰玩家或名牌）
 * ④ 菜盤後上方（僅不越過菜盤進客人側時保留）
 * ⑤ 菜盤前臉下方（僅不越過菜盤進客人側時保留）
 * 先濾掉超出安全區／食譜欄，以及脈衝放大後蓋到任何菜盤或越過菜盤進客人側的候選。
 */
export function stockBadgeSpots(
  view: View,
  map: LevelMap,
  s: Station,
  u: number,
  at: readonly [number, number],
  dishes: readonly Box[] = [],
  safe: Insets = { top: 0, right: 0, bottom: 0, left: 0 },
): Box[] {
  const base = stockBadgeBox(view, map, s, u, at);
  const { dx, dy } = kitchenSide(map, s);
  const w = base.w;
  const h = base.h;
  const boxAt = (wx: number, wy: number, wz: number): Box => {
    const p = project(view, wx, wy, wz);
    return { x: p.x - w / 2, y: p.y - 6 * u - h / 2, w, h };
  };
  const raw: Box[] = [base];
  if (dx !== 0) {
    // ② 更往廚房側挪開一格
    raw.push(boxAt(at[0] + dx * 1.48, TOP + BADGE_LIFT, at[1]));
    raw.push(boxAt(at[0] + dx * 1.48, TOP + BADGE_LIFT, at[1] - 0.55));
    raw.push(boxAt(at[0] + dx * 1.48, TOP + BADGE_LIFT, at[1] + 0.55));
    // ③ 廚房側沿餐檯垂直錯開
    raw.push(boxAt(at[0] + dx * 0.66, TOP + BADGE_LIFT + 0.55, at[1] - 0.45));
    raw.push(boxAt(at[0] + dx * 0.66, TOP - 0.42, at[1] + 0.55));
    // ④ 菜盤後上方、⑤ 菜盤下方（略偏廚房側）
    raw.push(boxAt(at[0] + dx * 0.12, TOP + BADGE_LIFT + 0.35, at[1] - 0.45));
    raw.push(boxAt(at[0] + dx * 0.12, TOP - 0.42, at[1] + 0.45));
  } else if (dy < 0) {
    // ② 更往廚房側（北）挪開一格避開玩家頭頂
    raw.push(boxAt(at[0], TOP + BADGE_LIFT + 0.38, at[1] + dy * 1.25));
    raw.push(boxAt(at[0], TOP + BADGE_LIFT + 0.58, at[1] + dy * 1.55));
    // ③ 廚房側沿餐檯水平錯開
    raw.push(boxAt(at[0] - 0.72, TOP + BADGE_LIFT, at[1] + dy * 0.34));
    raw.push(boxAt(at[0] + 0.72, TOP + BADGE_LIFT, at[1] + dy * 0.34));
    raw.push(boxAt(at[0] - 0.72, TOP + BADGE_LIFT + 0.38, at[1] + dy * 1.25));
    raw.push(boxAt(at[0] + 0.72, TOP + BADGE_LIFT + 0.38, at[1] + dy * 1.25));
    // ④ 菜盤後上方
    raw.push(boxAt(at[0], TOP + BADGE_LIFT + 0.25, at[1] - 0.62));
  } else if (dy > 0) {
    // ② 更往廚房側（南）挪開避開站立玩家
    raw.push(boxAt(at[0], TOP - 0.58, at[1] + dy * 1.38));
    raw.push(boxAt(at[0], TOP - 0.68, at[1] + dy * 1.65));
    // ③ 廚房側沿餐檯水平錯開
    raw.push(boxAt(at[0] - 0.72, TOP - 0.34, at[1] + dy * 0.42));
    raw.push(boxAt(at[0] + 0.72, TOP - 0.34, at[1] + dy * 0.42));
    raw.push(boxAt(at[0] - 0.72, TOP - 0.58, at[1] + dy * 1.38));
    raw.push(boxAt(at[0] + 0.72, TOP - 0.58, at[1] + dy * 1.38));
    // ⑤ 菜盤前臉下方
    raw.push(boxAt(at[0], TOP - 0.52, at[1] + dy * 0.68));
  }

  const floor = view.height - safe.bottom - railHeight(u) - 2;
  const ownDish = buffetDishBox(view, at[0], at[1], u);
  const dishCx = ownDish.x + ownDish.w / 2;
  const valid = raw.filter((b) => {
    if (
      b.x < safe.left + 2 ||
      b.x + b.w > view.width - safe.right - 2 ||
      b.y < safe.top + 2 ||
      b.y + b.h > floor
    ) {
      return false;
    }
    const pb = pulsed(b);
    if (dishes.some((d) => cover(pb, d) > 0)) return false;
    const cx = b.x + b.w / 2;
    const cy = b.y + b.h / 2;
    if (dx !== 0 && Math.sign(cx - dishCx) !== dx) return false;
    if (dy < 0 && cy >= ownDish.y) return false;
    if (dy > 0 && cy <= ownDish.y + ownDish.h) return false;
    return true;
  });
  return valid.length > 0 ? valid : [base];
}

/**
 * 替畫面上每個自助餐檯挑最空的數量牌位置，記住上次選的索引防抖動（問題 68）。
 * avoid 應包含玩家身體（建議加權）、玩家名牌、客人泡泡與臉、HUD 與提示列；
 * 本函式內部會自動把所有菜盤加權 3 倍並避開已擺放的其他牌子。
 */
export function placeStockBadges(
  counters: readonly Station[],
  sight: Sight,
  avoid: readonly Box[],
  spots: Map<string, number>,
): Map<string, Box> {
  const { map, view, u, safe, rect = wholeMap(map) } = sight;
  const [ox, oy, rw, rh] = rect;
  const at = (s: Station) => [worldX(rw, s.x - ox), worldZ(rh, s.y - oy)] as const;
  const dishes = counters.map((s) => buffetDishBox(view, ...at(s), u));
  const baseAvoid = [...avoid, ...dishes, ...dishes, ...dishes];
  const placed: Box[] = [];
  const out = new Map<string, Box>();
  for (const s of counters) {
    const candidates = stockBadgeSpots(view, map, s, u, at(s), dishes, safe);
    const allAvoid = [...baseAvoid, ...placed];
    const prev = spots.get(s.id) ?? -1;
    // 若預設第 0 位已完全清空，讓牌子自然回到原位；否則保留上次索引防抖動
    const firstBlocked = allAvoid.some((b) => cover(candidates[0]!, b) > 0);
    const was = prev >= 0 && prev < candidates.length && (prev === 0 || firstBlocked) ? prev : -1;
    const pick = freest(candidates, allAvoid, was);
    spots.set(s.id, pick);
    const box = candidates[pick] ?? candidates[0]!;
    placed.push(framed(box, 2));
    out.set(s.id, box);
  }
  return out;
}

export function sceneryOf({ level, map, view, u, rect = wholeMap(map) }: Sight): Scenery {
  const [ox, oy, w, h] = rect;
  const here = map.stations.filter((s) => s.x >= ox && s.x < ox + w && s.y >= oy && s.y < oy + h);
  const at = (s: Station) => [worldX(w, s.x - ox), worldZ(h, s.y - oy)] as const;
  const top = (s: Station): Box => lying(view, ...at(s), TOP, 0.33, 0.33);
  const plates = here.flatMap((s) => {
    if (s.kind === 'serve') return [{ id: s.id, box: top(s) }];
    // 自助餐檯上的菜盤也算放菜的地方：坐在餐檯旁的客人泡泡不要蓋到它（問題 45 補充）
    if (s.kind === 'buffet') return [{ id: s.id, box: buffetDishBox(view, ...at(s), u) }];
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
  const stocks = here.filter((s) => s.kind === 'buffet').map((s) => stockBadgeBox(view, map, s, u, at(s)));
  const tops = here
    .filter((s) => !['serve', 'chair', 'table', 'entrance', 'belt', 'door'].includes(s.kind))
    .map(top);
  return { plates, door, stocks, tops };
}

const guestsIn = ({ level, map, rect, tall = 0 }: Sight): Place[] =>
  placesOf(level, map, rect).map((p) => (isStand(p.id) ? p : { ...p, y: p.y + tall }));

/** 外帶窗口的客人臉要完全露出來：泡泡放頭上或旁邊（站位間隔三格，旁邊放得下） */
const WINDOW_LEVELS: ReadonlySet<string> = new Set(['4-4']);

/** 每位客人的泡泡要多大、頭在哪裡 */
export function asksOf(sight: Sight, places: readonly Place[] = guestsIn(sight)): Ask[] {
  const { view, u } = sight;
  const { level } = sight;
  const w = Math.max(orderWidth(mostSlots(level)), level.service === 'counter' ? 0 : BUBBLE.ask) * u;
  const window = WINDOW_LEVELS.has(level.id);
  return places.map((p) => ({
    id: p.id,
    ...headOf(view, p),
    w,
    h: BUBBLE.h * u,
    toward: p.toward,
    clear: window && isStand(p.id),
  }));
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
