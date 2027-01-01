import type { Json } from '../../../shared/entities.ts';
import type { LevelDef, LevelMap, ScreenRect, Station } from '../../../shared/levels/types.ts';
import type { SeatedGroupWire } from '../../../shared/sim/types.ts';
import {
  type Around,
  type Ask,
  type Box,
  BUBBLE,
  CHIP,
  cover,
  faceOf,
  framed,
  hudBoxes,
  orderSlots,
  orderWidth,
  type Placed,
  payWidth,
  placeBubbles,
  placeCrowded,
  placeOne,
} from './bubbles.ts';
import { holdKeep } from './hold.ts';
import { maxPlateCount, seatPlateBounds } from './plates.ts';
import {
  curbsOf,
  guestsBelow,
  isStand,
  type Place,
  placesOf,
  SCOOTER_TOP,
  shifted,
  wholeMap,
} from './seats.ts';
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

/** 食材牌和箱子的關係：down 在箱子上面（尖角朝下）、up 在箱子下面（尖角朝上）、on 直接疊在箱子上 */
export type TagPoint = 'down' | 'up' | 'on';

/**
 * 補貨檯的食材牌放哪裡（問題 82、90）。不佔走道：箱子上面是牆時放在箱子正上方；
 * 上面是走道或另一個補貨檯、或正上方是分數、時間列時，直接疊在自己的箱子上；
 * 最上排、正上方已經超出畫面時放在箱子下面的墊板上（1-6 二樓）。
 */
export function restockTagBox(
  view: View,
  map: LevelMap,
  s: Station,
  u: number,
  at: readonly [number, number],
  safe: Insets,
): Box & { point: TagPoint } {
  const { w, walk } = map.grid;
  const size = RESTOCK_TAG * u;
  const box = (p: { x: number; y: number }, lift: number) => ({
    x: p.x - size / 2,
    y: p.y - lift - size / 2,
    w: size,
    h: size,
  });
  // 放正上方的要整個高過堆起來的箱子
  const above = box(project(view, at[0], TOP + 0.5, at[1] - 0.33), size / 2 + 3 * u);
  const roadAbove = s.y > 0 && Boolean(walk[(s.y - 1) * w + s.x]);
  const offTop = above.y < safe.top + 3 * u;
  // 箱子前面的墊板上：尖角朝上指著箱子
  if (offTop && !roadAbove) {
    return { ...box(project(view, at[0], TOP - 0.25, at[1] + 0.45), -4 * u), point: 'up' };
  }
  const stacked = map.stations.some((o) => o.x === s.x && Math.abs(o.y - s.y) === 1);
  const blocked = hudBoxes(view.width, u, safe).some((hud) => cover(above, hud) > 0);
  if (roadAbove || stacked || blocked || offTop) {
    return { ...box(project(view, at[0], TOP + 0.22, at[1]), 0), point: 'on' };
  }
  return { ...above, point: 'down' };
}

/** 食材牌邊長（乘上介面倍率） */
export const RESTOCK_TAG = 28;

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

/** 有外帶排隊的店（有 window 的關，問題 86） */
export const takeoutQueue = (level: LevelDef): boolean => Boolean(level.window?.length && level.stand);

/** 外帶牌子寬高（乘上介面倍率；「交這裡」那塊，scene/overlay.ts 的 drawWindows） */
export const SIGN = { w: 40, h: 15, down: 0.34 } as const;

/** 機器正中間留給手指的半徑（乘上介面倍率） */
const BUTTON = 3;

/**
 * 要讓玩家一直看得到的東西（問題 86，宇：「可以看得到那個窗口，也可以看得到客人」）：
 * 每個站位上客人的身體、路邊的機車（問題 89），和每個出餐口連同「外帶」牌子。任何泡泡都不蓋。
 */
export function takeoutSights({ level, map, view, u, rect = wholeMap(map) }: Sight): Box[] {
  const half = cellPixels(view) * 0.3;
  const scooters = curbsOf(map, rect).map((p) => {
    const top = project(view, p.x, SCOOTER_TOP, p.z);
    const foot = project(view, p.x, 0, p.z + 0.3).y;
    return { x: top.x - half, y: top.y, w: half * 2, h: foot - top.y };
  });
  if (!takeoutQueue(level)) return scooters;
  const [ox, oy, w, h] = rect;
  const guests = placesOf(level, map, rect)
    .filter((p) => isStand(p.id))
    .map((p) => {
      const head = headOf(view, p);
      const foot = project(view, p.x, p.y, p.z).y;
      return { x: head.x - half, y: head.y, w: half * 2, h: foot - head.y };
    });
  const shown = map.stations.filter((s) => s.x >= ox && s.x < ox + w && s.y >= oy && s.y < oy + h);
  // 泡泡畫在最上層、點了算客人：機器和檯面的正中間要露出來，才點得到（問題 86 補測）
  const buttons = shown
    .filter((s) => !['serve', 'chair', 'table', 'entrance', 'door', 'belt'].includes(s.kind))
    .map((s) => {
      const c = project(view, worldX(w, s.x - ox), TOP, worldZ(h, s.y - oy));
      return { x: c.x - BUTTON * u, y: c.y - BUTTON * u, w: BUTTON * 2 * u, h: BUTTON * 2 * u };
    });
  const windows = shown
    .filter((s) => s.kind === 'serve')
    .flatMap((s) => {
      const [x, z] = [worldX(w, s.x - ox), worldZ(h, s.y - oy)];
      const sign = project(view, x, TOP, z + SIGN.down);
      return [
        lying(view, x, z, TOP, 0.3, 0.3),
        { x: sign.x - (SIGN.w / 2) * u, y: sign.y - (SIGN.h / 2) * u, w: SIGN.w * u, h: SIGN.h * u },
      ];
    });
  return [...guests, ...scooters, ...windows, ...buttons];
}

/** 會點單的位置：座位、外帶站位，加上路邊停靠格 */
const guestsIn = ({ level, map, rect, tall = 0 }: Sight): Place[] => [
  ...placesOf(level, map, rect).map((p) => (isStand(p.id) ? p : { ...p, y: p.y + tall })),
  ...curbsOf(map, rect),
];

/**
 * 外帶窗口的客人臉要完全露出來：泡泡放頭上或旁邊（站位間隔兩、三格，旁邊放得下）。
 * 2-1 換了鏡頭後，放下巴底下的泡泡會把整個客人蓋掉（問題 88）
 */
const WINDOW_LEVELS: ReadonlySet<string> = new Set(['2-1', '4-4']);

/** 每位客人的泡泡要多大、頭在哪裡 */
export function asksOf(sight: Sight, places: readonly Place[] = guestsIn(sight)): Ask[] {
  const { view, u } = sight;
  const { level } = sight;
  const w = Math.max(orderWidth(mostSlots(level)), level.service === 'counter' ? 0 : BUBBLE.ask) * u;
  const window = WINDOW_LEVELS.has(level.id);
  const queue = takeoutQueue(level);
  // 機車一次點的樣數和內用不同（2-3 最多兩樣），照它自己的留位子
  const curbs = new Set(curbsOf(sight.map, sight.rect).map((p) => p.id));
  const curbWidth = Math.max(w, orderWidth(level.curb?.items[1] ?? 1) * u);
  return places.map((p) => ({
    id: p.id,
    ...headOf(view, p),
    w: curbs.has(p.id) ? curbWidth : queue && isStand(p.id) ? CHIP * u : w,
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
      ...(door ? [door] : []),
      ...(stacked ? [news] : []),
      ...takeoutSights(sight),
      ...more,
    ],
    // 「放下」與自助餐數量牌盡量讓開；菜盤／出餐口墊子放進 tops（有空位就讓，寧可蓋到也不拉長尾巴，問題 69）
    marks: [...stocks, holdKeep(sight.level, view, u, safe)],
    tops: [...tops, ...plates.map((p) => p.box)],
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
    if (takeoutQueue(sight.level)) {
      spares.set(ask.id, besideOwn(sight, ask, asks, orders, headOf(view, shifted(places[k]!))));
      continue;
    }
    const moved = { ...ask, w: BUBBLE.one * u, ...headOf(view, shifted(places[k]!)) };
    const all = boxes.map((b) => b.box);
    const spare =
      placeOne(moved, asks, { ...around, keep: [...around.keep, ...all] }) ??
      // 短尾巴又不能疊訂單時，仍不蓋別人的臉；排不下就挑重疊最少、且盡量不蓋臉的短尾巴位置
      placeCrowded(moved, asks, { ...around, keep: [...around.keep] }, all) ??
      placeCrowded(moved, asks, { ...around, keep: [...hudBoxes(view.width, u, safe)] }, all);
    spares.set(ask.id, spare ?? own);
  }
  return { places: new Map(places.map((p) => [p.id, p])), orders, pays, spares };
}
/**
 * 外帶排隊站滿、兩位站同一格時（問題 86）：小圓泡泡四周只剩客人和窗口，多一顆一定會壓到一點東西。
 * 在自己訂單泡泡附近一格一格試：不蓋按鈕和別人的臉、尾巴短、和哪一顆訂單泡泡都不超過一半多，
 * 其中蓋到客人、窗口和別顆泡泡最少的那個位置
 */
function besideOwn(
  sight: Sight,
  ask: Ask,
  asks: readonly Ask[],
  orders: ReadonlyMap<string, Placed>,
  moved: { x: number; y: number; chin: number },
): Placed {
  const { view, u, safe } = sight;
  const own = orders.get(ask.id)!;
  const hud = hudBoxes(view.width, u, safe);
  const faces = asks.filter((o) => o.id !== ask.id).map((o) => faceOf(o, u));
  const sights = takeoutSights(sight);
  const chips = [...orders.values()].map((b) => framed(b, BUBBLE.edge * u));
  const area = areaOf(sight);
  let [best, least] = [own, Number.POSITIVE_INFINITY];
  for (let dx = -32; dx <= 32; dx += 2) {
    for (let dy = -32; dy <= 32; dy += 2) {
      const b = { ...own, x: own.x + dx * u, y: own.y + dy * u };
      if (b.x < area.x || b.y < area.y || b.x + b.w > area.x + area.w || b.y + b.h > area.y + area.h)
        continue;
      // 泡泡邊緣到自己頭和下巴框的距離（問題 69 的短尾巴）
      const away = Math.hypot(
        Math.max(b.x - moved.x - 12 * u, moved.x - 12 * u - b.x - b.w, 0),
        Math.max(b.y - moved.chin, moved.y - b.y - b.h, 0),
      );
      if (away > NEAR_HEAD * u) continue;
      const box = framed(b, BUBBLE.edge * u);
      if ([...hud, ...faces].some((k) => cover(box, k) > 0)) continue;
      const worst = Math.max(...chips.map((c) => cover(box, c))) / (box.w * box.h);
      const under = [...sights, ...chips].reduce((sum, k) => sum + cover(box, k), 0);
      const cost = (worst > 0.55 ? 1e6 * worst : 0) + under + away;
      if (cost < least) [best, least] = [b, cost];
    }
  }
  return best;
}
/** 短尾巴：泡泡離頭最多多遠（問題 69） */
const NEAR_HEAD = 24;

const gapOf = (a: Box, b: Box): number => Math.hypot(a.x + a.w / 2 - b.x - b.w / 2, a.y - b.y);

/** 一桌一顆的點餐泡泡要排的那一桌：w 是泡泡寬（畫面像素） */
export interface TableAsk {
  id: string;
  table: number;
  w: number;
}
export interface TableBubble {
  head: { x: number; y: number; chin: number };
  box: Placed;
  /** 怎麼排都會蓋到客人：底色畫成半透明（問題 91） */
  faded: boolean;
}
/** 蓋到一位客人超過這個比例才算擋住 */
const HIDDEN = 0.1;

/** 有客人坐著的椅子：有單的那張，加上同一組的（整桌合點時其他人沒有自己的單） */
export function seatedChairs(
  entities: ReadonlyMap<string, Json>,
  orders: readonly { table: string | null }[],
): Set<string> {
  const out = new Set<string>();
  for (const o of orders) if (o.table) out.add(o.table);
  for (const [key, value] of entities)
    if (key[0] === 'q') for (const id of (value as unknown as SeatedGroupWire).chairs) out.add(id);
  return out;
}

/** 坐著的客人在畫面上的身體（chairs：有人坐的椅子） */
export function seatedBodies(sight: Sight, chairs: ReadonlySet<string>): { id: string; box: Box }[] {
  const { level, map, view, rect, tall = 0 } = sight;
  const half = cellPixels(view) * 0.3;
  return placesOf(level, map, rect)
    .filter((p) => !isStand(p.id) && chairs.has(p.id))
    .map((p) => {
      const head = headOf(view, { ...p, y: p.y + tall });
      const seat = project(view, p.x, p.y + tall, p.z).y;
      return { id: p.id, box: { x: head.x - half, y: head.y, w: half * 2, h: seat - head.y } };
    });
}

/**
 * 整桌一起點菜的店（1-4～1-6）：每桌一顆，放在自己那一桌客人頭上或旁邊，不蓋任何坐著的客人（問題 91）。
 * more：另外要避開的東西（上緣提示、候位人數牌）
 */
export function tableBubbles(
  sight: Sight,
  asks: readonly TableAsk[],
  chairs: ReadonlySet<string>,
  more: readonly Box[] = [],
): Map<string, TableBubble> {
  const { level, map, view, u, rect = wholeMap(map) } = sight;
  const [ox, oy, rw, rh] = rect;
  const guests = seatedBodies(sight, chairs);
  const heads = asks.flatMap((ask) => {
    const def = level.tables?.[ask.table];
    if (!def) return [];
    const [tw, th] = def.size;
    const cx = worldX(rw, def.at[0] + (tw - 1) / 2 - ox);
    const cz = worldZ(rh, def.at[1] + (th - 1) / 2 - oy);
    const top = project(view, cx, 0.72, cz);
    // 自己這桌有人坐在後排時，從他們頭上起算
    const own = guests.filter((g) => map.byId.get(g.id)?.table === ask.table).map((g) => g.box.y);
    const head = { x: top.x, y: Math.min(top.y, ...own), chin: project(view, cx, 0.42, cz).y };
    return [{ id: ask.id, w: ask.w, h: BUBBLE.h * u, ...head }];
  });
  const around = aroundOf(sight, [...more, ...guests.map((g) => g.box)]);
  const placed = new Map(placeBubbles(heads, around).map((b) => [b.id, b]));
  const out = new Map<string, TableBubble>();
  for (const a of heads) {
    const box = placed.get(a.id);
    if (!box) continue;
    const drawn = framed(box, BUBBLE.edge * u);
    const faded = guests.some((g) => cover(drawn, g.box) > HIDDEN * g.box.w * g.box.h);
    out.set(a.id, { head: { x: a.x, y: a.y, chin: a.chin }, box, faded });
  }
  return out;
}
