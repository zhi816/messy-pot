/**
 * 客人頭上泡泡的排法。純計算：先排最急的。泡泡優先放在客人自己的桌上（還沒上菜，桌子本來就是空的），
 * 所以點泡泡就等於點那張桌子；放不下才換到頭的其他方向。
 * 不會互相蓋住，也不會蓋到臉、分數、時間和食譜欄。
 */
export interface Box {
  x: number;
  y: number;
  w: number;
  h: number;
}
export interface Ask {
  id: string;
  /** 客人頭頂和下巴在畫面上的位置 */
  x: number;
  y: number;
  chin: number;
  w: number;
  h: number;
  /** 桌子在客人的哪一邊：泡泡優先放在他自己的桌上 */
  toward: Placed['side'];
  /** 剩餘耐心 0–1，越少越先排 */
  left: number;
}
export interface Placed extends Box {
  id: string;
  /** 尾巴尖端在泡泡裡的水平位置（從左邊算） */
  tail: number;
  /** 泡泡在頭的上面、下面、右邊、左邊；尾巴朝反方向 */
  side: 'above' | 'below' | 'right' | 'left';
}

const GAP = 3;
const TAIL = 6;
export const cover = (a: Box, b: Box, gap = 0): number => {
  const w = Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x) + gap;
  const h = Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y) + gap;
  return w > 0 && h > 0 ? w * h : 0;
};

/** 一個泡泡可以放的所有位置和基本成本 */
function options(a: Ask): [Placed, number][] {
  const out: [Placed, number][] = [];
  const base = { id: a.id, w: a.w, h: a.h };
  const add = (t: Placed, dear: number) => out.push([t, dear + (t.side === a.toward ? 0 : 45)]);
  for (const slide of [0, -0.1, 0.1, -0.2, 0.2, -0.3, 0.3, -0.42, 0.42]) {
    const x = a.x - a.w / 2 + slide * a.w;
    const tail = a.w / 2 - slide * a.w;
    const off = Math.abs(slide) * 60;
    // 位子靠太近、或同一個窗口有人排隊時，後面的單往外疊一層
    for (const lift of [0, 6, 14, 24, a.h + 9, a.h * 2 + 18]) add({ ...base, x, y: a.y - TAIL - a.h - lift, tail, side: 'above' }, off + lift * 2);
    for (const drop of [0, 6, a.h + 9]) add({ ...base, x, y: a.chin + TAIL + drop, tail, side: 'below' }, off + drop * 2);
  }
  const mid = (a.y + a.chin) / 2 - a.h / 2;
  for (const drop of [0, 6, -6, 13, -13, 20]) {
    for (const far of [0, a.w * 0.5, a.w + 6]) {
      add({ ...base, x: a.x + 19 + far, y: mid + drop, tail: 0, side: 'right' }, Math.abs(drop) * 2 + far * 2);
      add({ ...base, x: a.x - 19 - a.w - far, y: mid + drop, tail: a.w, side: 'left' }, Math.abs(drop) * 2 + far * 2);
    }
  }
  return out;
}

/** 泡泡的大小（667×375 的 px，外框和陰影另計，見 UI_V2_SPEC「客人泡泡的尺寸」） */
export const BUBBLE = { h: 32, one: 62, more: 31, ask: 66, edge: 3 };
/** 結帳泡泡跟著名字變寬，中文字最多留四個的寬度，更長的用「…」 */
export const payWidth = (name: string): number => {
  const ems = [...name].reduce((n, c) => n + (/[\u2e80-\uffef]/.test(c) ? 1 : 0.6), 0);
  return 67 + Math.ceil(Math.min(4, ems) * 13);
};
/** 連外框一起算 */
export const whole = (b: Box, u = 1): Box => ({ x: b.x - BUBBLE.edge * u, y: b.y - BUBBLE.edge * u, w: b.w + BUBBLE.edge * 2 * u, h: b.h + BUBBLE.edge * 2 * u });

/** 尖角到自己客人之間的那一段：有別的客人在裡面，看起來就像是他的泡泡 */
function gapOf(a: Ask, t: Placed): Box {
  if (t.side === 'above') return { x: a.x - 7, y: t.y + t.h, w: 14, h: Math.max(0, a.y - t.y - t.h) };
  if (t.side === 'below') return { x: a.x - 7, y: a.chin, w: 14, h: Math.max(0, t.y - a.chin) };
  const y = (a.y + a.chin) / 2 - 7;
  if (t.side === 'right') return { x: a.x + 12, y, w: Math.max(0, t.x - a.x - 12), h: 14 };
  return { x: t.x + t.w, y, w: Math.max(0, a.x - 12 - t.x - t.w), h: 14 };
}

export function placeBubbles(asks: readonly Ask[], area: Box, hard: readonly Box[], faces: readonly Box[]): Placed[] {
  const queue = [...asks].sort((p, q) => p.left - q.left);
  const tries = new Map(
    queue.map((a) => [
      a.id,
      options(a).map(([t, dear]): [Placed, number] => {
        const out =
          Math.max(0, area.x - t.x) + Math.max(0, t.x + t.w - area.x - area.w) +
          Math.max(0, area.y - t.y) + Math.max(0, t.y + t.h - area.y - area.h);
        return [t, dear + out * 400 + hard.reduce((s, b) => s + cover(t, b, GAP) * 20, 0) + faces.reduce((s, b) => s + cover(t, b) * 1.5 + cover(gapOf(a, t), b) * 8, 0)];
      }),
    ]),
  );
  /** 照一種順序放：先放的先挑，再重放兩輪，先放的也有機會讓一點位子出來 */
  const settle = (order: readonly Ask[]): { at: Map<string, Placed>; total: number } => {
    const at = new Map<string, Placed>();
    let total = 0;
    for (let round = 0; round < 3; round++) {
      total = 0;
      for (const a of order) {
        const others = [...at.values()].filter((b) => b.id !== a.id);
        let least = Number.POSITIVE_INFINITY;
        for (const [t, dear] of tries.get(a.id)!) {
          const cost = dear + others.reduce((s, b) => s + cover(whole(t), whole(b)) * 20, 0);
          if (cost < least) {
            least = cost;
            at.set(a.id, t);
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
