import { TILE } from '../model/view.ts';
import type { Part } from './kit.ts';

/**
 * 把做好的店面加長一排（廚房走道多一格深），不改模型檔。
 * 在 cut 這個深度切開：跨過去的長東西（牆、檯面、地板陰影）拉長，
 * 小東西（窗、架子、櫃門、瓷磚）整個留在原地或整個往前移，不會變形；
 * 拉長後空出來的那一段，補上旁邊同樣的瓷磚、櫃門和人行道。
 */
export interface Stretch {
  /** 地圖上第幾排後面多一排 */
  after: number;
  /** 在哪裡切開（公尺，店面正中間是 0） */
  cut: number;
}
export const STRETCH: Readonly<Record<string, Stretch>> = { '4-1': { after: 5, cut: 0.895 } };

/** 關卡的地圖是不是店面的地圖只多了那一排 */
export function isLonger(plan: readonly string[], map: readonly string[], { after }: Stretch): boolean {
  return (
    map.length === plan.length + 1 && map.filter((_, y) => y !== after + 1).join('\n') === plan.join('\n')
  );
}

/** 比這個短的是小東西，不拉長 */
const LONG = 1;
/** 空出來的那一段補什麼：往前移的那幾塊原地留一份，或把後面那幾塊往前抄一份 */
const STAY: ReadonlySet<string> = new Set(['cabDoor', 'pave', 'paveB']);
const COPY: ReadonlySet<string> = new Set(['tile', 'tileB']);

export function stretched(part: Part, slots: readonly string[], cut: number): Part {
  const group = pieces(part);
  const n = part.p.length / 3;
  const range = new Map<number, [number, number]>();
  for (let v = 0; v < n; v++) {
    const z = part.p[v * 3 + 2]!;
    const r = range.get(group[v]!);
    if (r) [r[0], r[1]] = [Math.min(r[0], z), Math.max(r[1], z)];
    else range.set(group[v]!, [z, z]);
  }
  const p = part.p.slice();
  /** 要多抄一份的頂點，和抄的那份移多少 */
  const extra = new Map<number, number>();
  for (let v = 0; v < n; v++) {
    const z = part.p[v * 3 + 2]!;
    const [low, high] = range.get(group[v]!)!;
    const small = high - low < LONG;
    const at = small ? (low + high) / 2 : z;
    if (at > cut) p[v * 3 + 2] = z + TILE;
    if (!small) continue;
    const slot = slots[Math.round((part.tag?.[v * 4 + 1] ?? 0) * 63)] ?? '';
    if (STAY.has(slot) && at > cut && at < cut + TILE) extra.set(v, 0);
    if (COPY.has(slot) && at < cut && at > cut - TILE) extra.set(v, TILE);
  }
  if (extra.size > 0) return withCopies({ ...part, p }, part.p, extra);
  return { ...part, p };
}

function withCopies(part: Part, from: Float32Array, extra: ReadonlyMap<number, number>): Part {
  const n = part.p.length / 3;
  const total = n + extra.size;
  const p = new Float32Array(total * 3);
  const normals = new Float32Array(total * 3);
  const tag = new Float32Array(total * 4);
  p.set(part.p);
  normals.set(part.n);
  if (part.tag) tag.set(part.tag);
  const index = new Map<number, number>();
  let next = n;
  for (const [v, by] of extra) {
    index.set(v, next);
    p.set([from[v * 3]!, from[v * 3 + 1]!, from[v * 3 + 2]! + by], next * 3);
    normals.set(part.n.subarray(v * 3, v * 3 + 3), next * 3);
    if (part.tag) tag.set(part.tag.subarray(v * 4, v * 4 + 4), next * 4);
    next++;
  }
  const more: number[] = [];
  for (let t = 0; t < part.i.length; t += 3) {
    const tri = [0, 1, 2].map((k) => index.get(part.i[t + k]!));
    if (tri.every((v) => v !== undefined)) more.push(...tri);
  }
  const i = new Uint32Array(part.i.length + more.length);
  i.set(part.i);
  i.set(more, part.i.length);
  return { ...part, p, n: normals, i, ...(part.tag && { tag }) };
}

/** 每個頂點屬於哪一塊：三角形連在一起，或位置幾乎一樣的，算同一塊 */
function pieces(part: Part): Uint32Array {
  const n = part.p.length / 3;
  const up = Uint32Array.from({ length: n }, (_, v) => v);
  const root = (v: number): number => {
    let r = v;
    while (up[r] !== r) {
      up[r] = up[up[r]!]!;
      r = up[r]!;
    }
    return r;
  };
  const join = (a: number, b: number) => {
    up[root(a)] = root(b);
  };
  const seen = new Map<string, number>();
  for (let v = 0; v < n; v++) {
    const key = [0, 1, 2].map((k) => Math.round(part.p[v * 3 + k]! * 500)).join();
    const old = seen.get(key);
    if (old === undefined) seen.set(key, v);
    else join(v, old);
  }
  for (let t = 0; t < part.i.length; t += 3) {
    join(part.i[t]!, part.i[t + 1]!);
    join(part.i[t + 1]!, part.i[t + 2]!);
  }
  return Uint32Array.from({ length: n }, (_, v) => root(v));
}
