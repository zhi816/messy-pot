/**
 * 客人頭上泡泡的排法。純計算：先排最急的，每個泡泡從「頭的正上方」開始找空位。
 * 坐在最上排、頭上沒有空間的客人，泡泡改放在他面前的桌上（單還沒上菜時桌子本來就是空的），
 * 所以不會互相蓋住，也不會蓋到臉、分數、時間和食譜欄。點泡泡等於點那張桌子。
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

export function placeBubbles(asks: readonly Ask[], area: Box, hard: readonly Box[], faces: readonly Box[]): Placed[] {
  const done: Placed[] = [];
  for (const a of [...asks].sort((p, q) => p.left - q.left)) {
    const tries: [Placed, number][] = [];
    const base = { id: a.id, w: a.w, h: a.h };
    for (const slide of [0, -0.15, 0.15, -0.3, 0.3]) {
      const x = a.x - a.w / 2 + slide * a.w;
      const tail = a.w / 2 - slide * a.w;
      for (const lift of [0, 6, 14, 24]) tries.push([{ ...base, x, y: a.y - TAIL - a.h - lift, tail, side: 'above' }, Math.abs(slide) * 60 + lift * 2]);
      for (const drop of [0, 6]) tries.push([{ ...base, x, y: a.chin + TAIL + drop, tail, side: 'below' }, 30 + Math.abs(slide) * 60 + drop * 2]);
    }
    const mid = (a.y + a.chin) / 2 - a.h / 2;
    for (const drop of [0, 10, -10]) {
      tries.push([{ ...base, x: a.x + 20, y: mid + drop, tail: 0, side: 'right' }, 70 + Math.abs(drop)]);
      tries.push([{ ...base, x: a.x - 20 - a.w, y: mid + drop, tail: a.w, side: 'left' }, 70 + Math.abs(drop)]);
    }
    let best = tries[0]![0];
    let least = Number.POSITIVE_INFINITY;
    for (const [t, dear] of tries) {
      const out =
        Math.max(0, area.x - t.x) + Math.max(0, t.x + t.w - area.x - area.w) +
        Math.max(0, area.y - t.y) + Math.max(0, t.y + t.h - area.y - area.h);
      const cost = dear + out * 400 + [...hard, ...done].reduce((s, b) => s + cover(t, b, GAP) * 20, 0) + faces.reduce((s, b) => s + cover(t, b), 0);
      if (cost < least) [least, best] = [cost, t];
    }
    done.push(best);
  }
  return done;
}
