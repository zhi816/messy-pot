import type { Insets } from './view.ts';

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
  /** 桌子或窗口在客人的哪一邊 */
  toward: Side;
  /** 剩餘耐心 0–1，越少越先排 */
  left: number;
}
export interface Placed extends Box {
  id: string;
  /** 泡泡在頭的哪一邊；尖角朝反方向，指著客人 */
  side: Side;
}

/** 667×375 的 px，其他螢幕乘上介面倍率。edge：外框畫在泡泡外面多少 */
export const BUBBLE = { h: 32, ask: 66, one: 62, more: 31, edge: 3 } as const;
/** 泡泡和頭之間留給尖角的距離 */
const TAIL = 6;
const GAP = 3;

/** 等菜的泡泡：耐心圓餅加上每道菜 */
export const orderWidth = (dishes: number): number => BUBBLE.one + (dishes - 1) * BUBBLE.more;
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

/** 遊戲中角落的分數、按鈕、時間、暫停，泡泡和名牌要避開（和 styles.css 的 .score .hands .clock .pause 對齊） */
export function hudBoxes(width: number, u: number, safe: Insets): Box[] {
  const right = width - safe.right;
  const [x, y] = [safe.left + 6 * u, safe.top + 6 * u];
  return [
    { x, y, w: 92 * u, h: 54 * u },
    { x, y: y + 60 * u, w: 44 * u, h: 100 * u },
    { x: right - 92 * u, y, w: 86 * u, h: 38 * u },
    { x: right - 50 * u, y: y + 46 * u, w: 44 * u, h: 50 * u },
  ];
}

/** 中途才來的人在上緣中間看到「這一關還有 1:20」（styles.css 的 .meanwhile） */
export function waitingBox(width: number, u: number, safe: Insets): Box {
  const w = 190 * u;
  return { x: (safe.left + width - safe.right - w) / 2, y: safe.top + 6 * u, w, h: 46 * u };
}

/** 一個泡泡可以放的所有位置，和它離最好的位置差多少 */
function options(a: Ask): [Placed, number][] {
  const out: [Placed, number][] = [];
  const add = (x: number, y: number, side: Side, cost: number) =>
    out.push([{ id: a.id, w: a.w, h: a.h, x, y, side }, cost + (side === a.toward ? 0 : 45)]);
  for (const slide of [0, -0.1, 0.1, -0.2, 0.2, -0.3, 0.3, -0.42, 0.42]) {
    const x = a.x - a.w / 2 + slide * a.w;
    const off = Math.abs(slide) * 60;
    // 位子靠太近時，後面的單往外疊一層
    for (const lift of [0, 6, 14, 24, a.h + 9, a.h * 2 + 18])
      add(x, a.y - TAIL - a.h - lift, 'above', off + lift * 2);
    for (const drop of [0, 6, a.h + 9]) add(x, a.chin + TAIL + drop, 'below', off + drop * 2);
  }
  const mid = (a.y + a.chin) / 2 - a.h / 2;
  for (const drop of [0, 6, -6, 13, -13, 20]) {
    for (const far of [0, a.w * 0.5, a.w + 6]) {
      const cost = Math.abs(drop) * 2 + far * 2;
      add(a.x + 19 + far, mid + drop, 'right', cost);
      add(a.x - 19 - a.w - far, mid + drop, 'left', cost);
    }
  }
  return out;
}

/** 尖角到自己客人之間的那一段：裡面有別的客人的話，看起來會像是他的泡泡 */
function between(a: Ask, b: Placed): Box {
  if (b.side === 'above') return { x: a.x - 7, y: b.y + b.h, w: 14, h: Math.max(0, a.y - b.y - b.h) };
  if (b.side === 'below') return { x: a.x - 7, y: a.chin, w: 14, h: Math.max(0, b.y - a.chin) };
  const y = (a.y + a.chin) / 2 - 7;
  if (b.side === 'right') return { x: a.x + 12, y, w: Math.max(0, b.x - a.x - 12), h: 14 };
  return { x: b.x + b.w, y, w: Math.max(0, a.x - 12 - b.x - b.w), h: 14 };
}

export interface Around {
  /** 泡泡要留在這個範圍裡 */
  area: Box;
  /** 不能蓋住的介面 */
  hud: readonly Box[];
  /** 盡量不要蓋住的臉 */
  faces: readonly Box[];
  /** 剛才放在哪裡：差不多好的話就不要搬 */
  before?: ReadonlyMap<string, Placed>;
}

export function placeBubbles(asks: readonly Ask[], { area, hud, faces, before }: Around): Placed[] {
  const queue = [...asks].sort((p, q) => p.left - q.left);
  const tries = new Map(
    queue.map((a) => {
      const old = before?.get(a.id);
      const priced = options(a).map(([b, base]): [Placed, number] => {
        const out =
          Math.max(0, area.x - b.x) +
          Math.max(0, b.x + b.w - area.x - area.w) +
          Math.max(0, area.y - b.y) +
          Math.max(0, b.y + b.h - area.y - area.h);
        let cost = base + out * 400;
        for (const h of hud) cost += cover(b, h, GAP) * 20;
        for (const f of faces) cost += cover(b, f) * 1.5 + cover(between(a, b), f) * 8;
        if (old && Math.abs(old.x - b.x) < 1 && Math.abs(old.y - b.y) < 1) cost -= 60;
        return [b, cost];
      });
      return [a.id, priced];
    }),
  );
  /** 照一種順序放：先放的先挑，再重放兩輪，先放的也有機會讓一點位子出來 */
  const settle = (order: readonly Ask[]) => {
    const at = new Map<string, Placed>();
    let total = 0;
    for (let round = 0; round < 3; round++) {
      total = 0;
      for (const a of order) {
        const others = [...at.values()].filter((b) => b.id !== a.id).map((b) => framed(b));
        let least = Number.POSITIVE_INFINITY;
        for (const [b, price] of tries.get(a.id)!) {
          if (price >= least) continue;
          const box = framed(b);
          const cost = others.reduce((sum, o) => sum + cover(box, o) * 20, price);
          if (cost < least) {
            least = cost;
            at.set(a.id, b);
          }
        }
        total += least;
      }
    }
    return { at, total };
  };
  // 最急的先挑；換別人先挑明顯比較不擠時才換
  let best = settle(queue);
  for (let k = 1; k < queue.length; k++) {
    const other = settle([...queue.slice(k), ...queue.slice(0, k)]);
    if (other.total < best.total - 60) best = other;
  }
  return [...best.at.values()];
}

/** 幾個備選位置裡最空的一個。was：上次選第幾個，差不多就不換，名牌才不會跳來跳去 */
export function freest(spots: readonly Box[], avoid: readonly Box[], was = -1): number {
  let [best, least] = [0, Number.POSITIVE_INFINITY];
  spots.forEach((s, k) => {
    const cost = avoid.reduce((sum, b) => sum + cover(s, b), 0) + k * 4 - (k === was ? 60 : 0);
    if (cost < least) [best, least] = [k, cost];
  });
  return best;
}
