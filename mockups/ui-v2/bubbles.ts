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

export function placeBubbles(asks: readonly Ask[], area: Box, hard: readonly Box[], faces: readonly Box[]): Placed[] {
  const done: Placed[] = [];
  for (const a of [...asks].sort((p, q) => p.left - q.left)) {
    const tries: [Placed, number][] = [];
    const base = { id: a.id, w: a.w, h: a.h };
    const add = (t: Placed, dear: number) => tries.push([t, dear + (t.side === a.toward ? 0 : 45)]);
    for (const slide of [0, -0.15, 0.15, -0.3, 0.3, -0.42, 0.42]) {
      const x = a.x - a.w / 2 + slide * a.w;
      const tail = a.w / 2 - slide * a.w;
      const off = Math.abs(slide) * 60;
      // 同一個窗口有人排隊時，後面的單疊到上一層
      for (const lift of [0, 6, 14, 24, a.h + 8, a.h + 16]) add({ ...base, x, y: a.y - TAIL - a.h - lift, tail, side: 'above' }, off + lift * 2);
      for (const drop of [0, 6]) add({ ...base, x, y: a.chin + TAIL + drop, tail, side: 'below' }, off + drop * 2);
    }
    const mid = (a.y + a.chin) / 2 - a.h / 2;
    for (const drop of [0, 6, -6, 13, -13]) {
      add({ ...base, x: a.x + 19, y: mid + drop, tail: 0, side: 'right' }, Math.abs(drop) * 2);
      add({ ...base, x: a.x - 19 - a.w, y: mid + drop, tail: a.w, side: 'left' }, Math.abs(drop) * 2);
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
