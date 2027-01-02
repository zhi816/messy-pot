import type { Insets, Point } from './view.ts';

/**
 * 客人頭上泡泡的大小和排法。純計算，不碰畫布。
 * 泡泡優先放在客人自己的桌上（還沒上菜，桌子本來就是空的），放不下才換到頭的其他方向；
 * 不互相蓋住，也不蓋到別的客人的臉、分數、時間和食譜欄。尺寸見 docs/design/UI_V2_SPEC.md。
 */
export interface Box {
  x: number;
  y: number;
  w: number;
  h: number;
}
export type Side = 'above' | 'below' | 'right' | 'left';

export interface Ask {
  id: string;
  /** 客人頭頂和下巴在畫面上的位置 */
  x: number;
  y: number;
  chin: number;
  w: number;
  h: number;
  /** 桌子或出餐口在他的哪一邊：別的地方放得下就不放這邊 */
  toward?: Side;
  /** 泡泡只放頭上或旁邊：下巴底下那種貼著脖子，會蓋到一點臉 */
  clear?: boolean;
}
export interface Placed extends Box {
  id: string;
  /** 泡泡在頭的哪一邊；尖角朝反方向，指著客人 */
  side: Side;
}

/** 667×375 的 px，其他螢幕乘上介面倍率。edge：外框畫在泡泡外面多少 */
export const BUBBLE = { h: 32, ask: 66, one: 62, more: 31, edge: 3 } as const;
/** 外帶排隊的小圓泡泡（直徑，問題 86）：只放菜的圖和耐心小圓餅，才不會蓋住客人和窗口 */
export const CHIP = 32;
/** 泡泡和頭之間留給尖角的距離 */
const TAIL = 6;
/** 放在下巴底下時貼著脖子：蓋到的是他自己的身體 */
const CHIN_TAIL = -4;
/** 從鏡頭這邊俯看，後腦勺比下巴還低這麼多：泡泡再往下讓一點，客人的頭才整顆看得到。沒空位時才蓋到 */
const NAPE = 14;

/** 等菜的泡泡：耐心圓餅加上每一格（一格一道菜；一批一樣的東西合起來是圖加「×幾」，佔兩格） */
export const orderWidth = (slots: number): number => BUBBLE.one + (slots - 1) * BUBBLE.more;

/** 同樣的東西超過兩份就是一批（BENCHMARK §4.7），泡泡裡合起來畫 */
const isBatch = (count: number): boolean => count > 2;

/** 一張單在泡泡裡怎麼排：每一格是哪一道、在單子裡的第幾份。一批的放在一起 */
export function groupDishes(dishes: readonly string[]): { id: string; at: number[] }[] {
  return dishes.flatMap((id, i) => {
    const all = dishes.flatMap((other, k) => (other === id ? [k] : []));
    if (!isBatch(all.length)) return [{ id, at: [i] }];
    return all[0] === i ? [{ id, at: all }] : [];
  });
}
/** 一張單的泡泡佔幾格 */
export const orderSlots = (dishes: readonly string[]): number =>
  groupDishes(dishes).reduce((sum, g) => sum + (g.at.length > 1 ? 2 : 1), 0);
/** 名字佔幾個中文字寬，最多算四個；更長的畫的時候用「…」 */
const nameEms = (name: string): number =>
  Math.min(
    4,
    [...name].reduce((n, c) => n + (/[\u2e80-\uffef]/.test(c) ? 1 : 0.6), 0),
  );
/** 結帳的泡泡：圓餅、頭像、名字 */
export const payWidth = (name: string): number => 67 + Math.ceil(nameEms(name) * 13);

/** 重疊多少平方 px；gap：靠這麼近也算 */
export function cover(a: Box, b: Box, gap = 0): number {
  const w = Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x) + gap;
  const h = Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y) + gap;
  return w > 0 && h > 0 ? w * h : 0;
}
/** 連外框一起算 */
export const framed = (b: Box, edge: number = BUBBLE.edge): Box => ({
  x: b.x - edge,
  y: b.y - edge,
  w: b.w + edge * 2,
  h: b.h + edge * 2,
});

/** 遊戲中角落的分數、按鈕、時間、暫停，泡泡和名牌要避開（和 styles.css 的 .score .hands .clock .pause 對齊）。「放下」在 hold.ts */
export function hudBoxes(width: number, u: number, safe: Insets): Box[] {
  const right = width - safe.right;
  const [x, y] = [safe.left + 6 * u, safe.top + 6 * u];
  // 暫停和時間同一排（styles.css 的 --hit、.clock）
  const hit = Math.max(44 * u, 44);
  const pause = right - 6 * u - hit;
  return [
    { x, y, w: 92 * u, h: 54 * u },
    { x, y: y + 60 * u, w: 44 * u, h: 50 * u },
    { x: pause - Math.max(8 * u, 8) - 86 * u, y, w: 86 * u, h: hit + 3 * u },
    { x: pause, y, w: hit, h: hit + 3 * u },
  ];
}

/** 中途才來的人在上緣中間看到「這一關還有 1:20」（styles.css 的 .meanwhile） */
export function waitingBox(width: number, u: number, safe: Insets): Box {
  const w = 190 * u;
  return { x: (safe.left + width - safe.right - w) / 2, y: safe.top + 6 * u, w, h: 46 * u };
}

/** 泡泡尾巴長度（px）：shortTail 為 true（只給 1-4）時上限 14u，避免跨過鄰桌 */
export function bubbleTailLength(
  side: Side,
  b: Box,
  head: { x: number; y: number; chin: number },
  u: number,
  shortTail: boolean,
): number {
  const t = 7 * u;
  const raw =
    side === 'above'
      ? head.y - b.y - b.h - 3 * u
      : side === 'below'
        ? b.y - head.chin - 3 * u
        : side === 'right'
          ? b.x - head.x - 14 * u
          : head.x - b.x - b.w - 14 * u;
  const len = Math.max(t, raw);
  return shortTail ? Math.min(14 * u, len) : len;
}

/** 尖角離泡泡兩端至少多遠，才不會畫到圓角上 */
const TIP = 14;

/** 一個泡泡可以放的所有位置，和它比頭正上方差多少：先放頭上，再左右挪、抬高，最後放旁邊和下面 */
/** 一個泡泡可以放的所有位置（問題 69：一律短尾巴、貼著客人、優先放頭上） */
function options(a: Ask, u: number): [Placed, number][] {
  const out: [Placed, number][] = [];
  const add = (x: number, y: number, side: Side, cost: number) =>
    out.push([{ id: a.id, w: a.w, h: a.h, x, y, side }, cost + (side === a.toward ? 10 : 0)]);
  const slide = a.w / 2 - TIP * u;
  for (let k = -8; k <= 8; k++) {
    const x = a.x - a.w / 2 + (k / 8) * slide;
    const off = Math.abs(k / 8) * slide;
    for (const lift of [0, 6, 14]) add(x, a.y - (TAIL + lift) * u - a.h, 'above', off + lift * 2);
    for (const drop of a.clear ? [] : [0, 5, 10, NAPE, 18])
      add(x, a.chin + (CHIN_TAIL + drop) * u, 'below', 30 + off + Math.abs(drop - NAPE) * 2);
  }
  const mid = (a.y + a.chin) / 2 - a.h / 2;
  for (const far of [0, 8, 16]) {
    for (const dy of [0, -8, 8, -16, 16, -24, 24]) {
      const cost = 40 + far + Math.abs(dy);
      add(a.x + (19 + far) * u, mid + dy * u, 'right', cost);
      add(a.x - (19 + far) * u - a.w, mid + dy * u, 'left', cost);
    }
  }
  return out;
}

/** 尖角到自己客人之間的那一段：裡面有別的客人的話，看起來會像是他的泡泡 */
function between(a: Ask, b: Placed, u: number): Box {
  if (b.side === 'above') return { x: a.x - 7 * u, y: b.y + b.h, w: 14 * u, h: Math.max(0, a.y - b.y - b.h) };
  if (b.side === 'below') return { x: a.x - 7 * u, y: a.chin, w: 14 * u, h: Math.max(0, b.y - a.chin) };
  const y = (a.y + a.chin) / 2 - 7 * u;
  if (b.side === 'right') return { x: a.x + 12 * u, y, w: Math.max(0, b.x - a.x - 12 * u), h: 14 * u };
  return { x: b.x + b.w, y, w: Math.max(0, a.x - 12 * u - b.x - b.w), h: 14 * u };
}

export interface Around {
  /** 泡泡要留在這個範圍裡 */
  area: Box;
  /** 不能蓋：分數、按鈕、時間、門、放菜的格子、出餐口 */
  keep: readonly Box[];
  /** 有別的地方就不蓋：餐檯上還剩幾份的牌子 */
  marks?: readonly Box[];
  /** 盡量不蓋：其他工作站 */
  tops: readonly Box[];
  u: number;
  /** 差不多好的話，放在離這裡近的位置 */
  near?: Box;
}

/** 蓋到不能蓋的東西就貴到不會被選，除非真的沒有別的地方 */
const NEVER = 1e4;
/** 蓋到數字的代價：寧可放遠一點，但不能因此蓋到臉或門 */
const MARKED = 600;
/** 最多試幾種擺法 */
const TRIES = 40_000;

/** 客人的臉（到嘴巴底下）。別人的泡泡不能蓋 */
export const faceOf = (a: Pick<Ask, 'x' | 'y' | 'chin'>, u: number): Box => ({
  x: a.x - 12 * u,
  y: a.y,
  w: 24 * u,
  h: a.chin - a.y - 3 * u,
});

type Priced = readonly [at: Placed, box: Box, cost: number];

/** 這位客人所有放得進畫面的位置，便宜的在前 */
function price(a: Ask, all: readonly Ask[], { area, keep, marks = [], tops, u, near }: Around): Priced[] {
  const faces = all.filter((b) => b.id !== a.id).map((b) => faceOf(b, u));
  return options(a, u)
    .flatMap(([b, base]): Priced[] => {
      const inside =
        b.x >= area.x && b.y >= area.y && b.x + b.w <= area.x + area.w && b.y + b.h <= area.y + area.h;
      if (!inside) return [];
      const box = framed(b, BUBBLE.edge * u);
      const line = between(a, b, u);
      let cost = base;
      for (const k of keep) {
        if (cover(box, k) > 0) cost += NEVER + cover(box, k);
        // 尖角跨過出餐口或別人的菜，看起來像是在說那個東西
        else if (cover(line, k) > 0) cost += 80;
      }
      for (const f of faces) if (cover(box, f) + cover(line, f) > 0) cost += NEVER + cover(box, f);
      for (const m of marks) if (cover(box, m) > 0) cost += MARKED + cover(box, m);
      for (const t of tops) cost += (45 * cover(box, t)) / (t.w * t.h);
      if (near) cost += Math.hypot(b.x + b.w / 2 - near.x - near.w / 2, b.y - near.y) * 0.6;
      return [[b, box, cost]];
    })
    .sort((p, q) => p[2] - q[2]);
}

/** 只放一個，一定不蓋到不能蓋的東西；放不下是 null */
export function placeOne(a: Ask, all: readonly Ask[], around: Around): Placed | null {
  const [best] = price(a, all, around);
  return best && best[2] < NEVER ? best[0] : null;
}

/**
 * 備用結帳泡泡排不下、又不能和訂單泡泡完全錯開時：
 * 仍只從短尾巴候選裡挑，優先不蓋別人的臉，再挑和 blockers（已放的訂單泡泡）重疊最少的。
 * 不退回原本那顆訂單泡泡，避免整顆重疊。
 */
export function placeCrowded(
  a: Ask,
  all: readonly Ask[],
  around: Around,
  blockers: readonly Box[],
): Placed | null {
  const faces = all.filter((other) => other.id !== a.id).map((other) => faceOf(other, around.u));
  let best: Placed | null = null;
  let bestFace = Number.POSITIVE_INFINITY;
  let bestOverlap = Number.POSITIVE_INFINITY;
  let bestCost = Number.POSITIVE_INFINITY;
  for (const [placed, base] of options(a, around.u)) {
    const inside =
      placed.x >= around.area.x &&
      placed.y >= around.area.y &&
      placed.x + placed.w <= around.area.x + around.area.w &&
      placed.y + placed.h <= around.area.y + around.area.h;
    if (!inside) continue;
    const box = framed(placed, BUBBLE.edge * around.u);
    if (around.keep.some((k) => cover(box, k) > 0)) continue;
    const face = faces.reduce((sum, f) => sum + cover(box, f), 0);
    const overlap = blockers.reduce((sum, k) => sum + cover(box, k), 0);
    const better =
      face < bestFace - 1e-6 ||
      (Math.abs(face - bestFace) <= 1e-6 &&
        (overlap < bestOverlap - 1e-6 || (Math.abs(overlap - bestOverlap) <= 1e-6 && base < bestCost)));
    if (!better) continue;
    best = placed;
    bestFace = face;
    bestOverlap = overlap;
    bestCost = base;
  }
  return best;
}

/**
 * 全部客人同時有泡泡時，每個人的固定位置。整局只算一次，誰來誰走都不搬。
 * 互不重疊；真的排不下時才會蓋到別的東西，tests/unit/play/bubbles.test.ts 會抓出是哪一關哪一位
 */
export function placeBubbles(asks: readonly Ask[], around: Around): Placed[] {
  const priced = asks.map((a) => price(a, asks, around));
  const order = asks.map((_, i) => i).sort((i, j) => roomy(priced[i]!) - roomy(priced[j]!));
  // 後面的人最少還要花多少，用來早點放棄比較差的擺法
  const rest = order.map((_, k) => order.slice(k).reduce((sum, i) => sum + (priced[i]![0]?.[2] ?? 0), 0));
  let [tries, least] = [0, Number.POSITIVE_INFINITY];
  let best: Placed[] = [];
  const now: { at: Placed; box: Box }[] = [];
  const go = (k: number, cost: number): void => {
    if (k === order.length) {
      least = cost;
      best = now.map((n) => n.at);
      return;
    }
    for (const [at, box, price] of priced[order[k]!]!) {
      if (tries > TRIES || cost + price + (rest[k + 1] ?? 0) >= least) return;
      tries++;
      if (now.some((n) => cover(n.box, box) > 0)) continue;
      now.push({ at, box });
      go(k + 1, cost + price);
      now.pop();
    }
  };
  go(0, 0);
  // 畫面小到一定會疊在一起：各自放在自己最好的位置
  return best.length > 0 ? best : priced.flatMap((all) => (all[0] ? [all[0][0]] : []));
}
const roomy = (all: readonly Priced[]): number => all.filter((o) => o[2] < NEVER).length;

/** 泡泡比留的位子窄時：靠近自己的客人，尖角才短 */
export function within(slot: Placed, w: number, headX: number): Placed {
  if (w >= slot.w) return slot;
  const free = slot.w - w;
  const x = {
    above: Math.min(free, Math.max(0, headX - w / 2 - slot.x)),
    below: Math.min(free, Math.max(0, headX - w / 2 - slot.x)),
    left: free,
    right: 0,
  }[slot.side];
  return { ...slot, x: slot.x + x, w };
}

/** 名牌跑到別人旁邊，等於蓋住這麼多面積（平方像素） */
const STRAY = 260;
/**
 * 幾個備選位置裡最空的一個。was：上次選第幾個，差不多就不換，名牌才不會跳來跳去。
 * mine、others：自己和別人的身體中心；靠別人比靠自己近的位置盡量不選，名牌才不會看起來是別人的
 */
export function freest(
  spots: readonly Box[],
  avoid: readonly Box[],
  was = -1,
  mine?: Point,
  others: readonly Point[] = [],
): number {
  const strays = (s: Box): number => {
    if (!mine) return 0;
    const far = (p: Point) => Math.hypot(s.x + s.w / 2 - p.x, s.y + s.h / 2 - p.y);
    return others.some((o) => far(o) < far(mine)) ? STRAY : 0;
  };
  let [best, least] = [0, Number.POSITIVE_INFINITY];
  spots.forEach((s, k) => {
    const cost = avoid.reduce((sum, b) => sum + cover(s, b), 0) + strays(s) + k * 4 - (k === was ? 60 : 0);
    if (cost < least) [best, least] = [k, cost];
  });
  return best;
}
