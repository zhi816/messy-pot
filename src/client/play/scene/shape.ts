/**
 * 模型＝一堆頂點和顏色，和 three.js 無關：組裝、上色、合併都在這裡做完，
 * 最後才轉成 BufferGeometry（stage.ts）。所以每樣東西只要一次繪製，也能在測試裡直接檢查。
 * 顏色一律存成線性色彩空間的 RGB。
 */
export interface Shape {
  /** 位置與法線，每頂點 3 個數 */
  p: Float32Array;
  n: Float32Array;
  c: Float32Array;
  /** 每頂點有多亮 0–1（釉面、眼睛、磁磚）；沒有就是整塊同樣的霧面 */
  g?: Float32Array;
  i: Uint32Array;
}

export type Rgb = readonly [number, number, number];

const linear = (v: number): number => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);

/** '#rrggbb' → 線性 RGB，可順便調亮度 */
export function rgb(hex: string, shade = 1): Rgb {
  const v = Number.parseInt(hex.slice(1), 16);
  const at = (shift: number) => linear(((v >> shift) & 255) / 255) * shade;
  return [at(16), at(8), at(0)];
}

export const EMPTY: Shape = {
  p: new Float32Array(0),
  n: new Float32Array(0),
  c: new Float32Array(0),
  i: new Uint32Array(0),
};

function painted(p: number[], n: number[], i: number[], hex: string): Shape {
  const color = rgb(hex);
  const c = new Float32Array(p.length);
  for (let k = 0; k < c.length; k++) c[k] = color[k % 3]!;
  return { p: new Float32Array(p), n: new Float32Array(n), c, i: new Uint32Array(i) };
}

// ───────── 基本形狀 ─────────
/**
 * 繞 Y 軸轉一圈。profile 是 [半徑, 高度] 由下往上；相鄰兩段夾角大就保留稜線，小就磨圓。
 */
export function lathe(profile: readonly (readonly [number, number])[], hex: string, sides = 20): Shape {
  const segs = profile.slice(1).map((b, k) => {
    const a = profile[k]!;
    const [dr, dy] = [b[0] - a[0], b[1] - a[1]];
    const len = Math.hypot(dr, dy) || 1;
    return { a, b, nr: dy / len, ny: -dr / len };
  });
  const p: number[] = [];
  const n: number[] = [];
  const idx: number[] = [];
  const blend = (s: (typeof segs)[number], other: (typeof segs)[number] | undefined) => {
    if (!other || s.nr * other.nr + s.ny * other.ny < 0.6) return [s.nr, s.ny] as const;
    const [r, y] = [s.nr + other.nr, s.ny + other.ny];
    const len = Math.hypot(r, y) || 1;
    return [r / len, y / len] as const;
  };
  segs.forEach((s, k) => {
    const base = p.length / 3;
    const low = blend(s, segs[k - 1]);
    const high = blend(s, segs[k + 1]);
    for (let j = 0; j <= sides; j++) {
      const t = (j / sides) * Math.PI * 2;
      const [sin, cos] = [Math.sin(t), Math.cos(t)];
      p.push(s.a[0] * sin, s.a[1], s.a[0] * cos, s.b[0] * sin, s.b[1], s.b[0] * cos);
      n.push(low[0] * sin, low[1], low[0] * cos, high[0] * sin, high[1], high[0] * cos);
    }
    for (let j = 0; j < sides; j++) {
      const v = base + j * 2;
      if (s.a[0] > 1e-6) idx.push(v, v + 2, v + 1);
      if (s.b[0] > 1e-6) idx.push(v + 1, v + 2, v + 3);
    }
  });
  return painted(p, n, idx, hex);
}

/** 圓弧上的點，給 lathe 用：圓心 (r, y)、半徑 q，角度從 -90°（下）到 90°（上） */
const arc = (r: number, y: number, q: number, from: number, to: number, steps: number) =>
  Array.from({ length: steps + 1 }, (_, k): [number, number] => {
    const t = ((from + ((to - from) * k) / steps) * Math.PI) / 180;
    return [Math.max(0, r + q * Math.cos(t)), y + q * Math.sin(t)];
  });

export const ball = (r: number, hex: string, sides = 16): Shape =>
  lathe(arc(0, 0, r, -90, 90, Math.max(5, sides >> 1)), hex, sides);

/** 邊緣磨圓的圓柱，底面在 y=0；top 是頂面半徑（預設和底面一樣） */
export function disc(r: number, h: number, hex: string, bevel = 0.012, top = r, sides = 20): Shape {
  const q = Math.min(bevel, h / 2, r, top);
  return lathe(
    [[0, 0], ...arc(r - q, q, q, -90, 0, 2), ...arc(top - q, h - q, q, 0, 90, 2), [0, h]],
    hex,
    sides,
  );
}

/** 鼓鼓的五角星，正面朝 +z。r 外角半徑、h 中間多厚 */
export function star(r: number, h: number, hex: string): Shape {
  const [turns, rings] = [100, 10];
  // 尖角磨圓：每個方向取附近幾個方向的平均
  const sharp = (t: number) => {
    const a = Math.abs((((t / Math.PI) * 5) % 2) - 1);
    return r * (0.56 + 0.44 * a);
  };
  const edge = (t: number) => {
    let sum = 0;
    for (let k = -3; k <= 3; k++) sum += sharp(t + 10 * Math.PI + k * 0.045);
    return sum / 7;
  };
  const at = (j: number, k: number): [number, number, number] => {
    const t = (j / turns) * Math.PI * 2;
    const q = k / rings;
    const d = edge(t) * q;
    return [Math.sin(t) * d, Math.cos(t) * d, h * Math.sqrt(1 - q ** 3)];
  };
  const p: number[] = [];
  const n: number[] = [];
  const idx: number[] = [];
  for (let k = 0; k <= rings; k++) {
    for (let j = 0; j <= turns; j++) {
      p.push(...at(j, k));
      const [a, b] = [at(j - 0.5, Math.max(0.5, k)), at(j + 0.5, Math.max(0.5, k))];
      const [c, d] = [at(j, Math.max(0, k - 0.5)), at(j, Math.min(rings, k + 0.5))];
      const [ux, uy, uz] = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
      const [vx, vy, vz] = [d[0] - c[0], d[1] - c[1], d[2] - c[2]];
      const m = [uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx];
      const len = Math.hypot(...m) || 1;
      n.push(m[0]! / len, m[1]! / len, m[2]! / len);
      if (k === rings || j === turns) continue;
      const v = k * (turns + 1) + j;
      idx.push(v, v + 1, v + turns + 1, v + 1, v + turns + 2, v + turns + 1);
    }
  }
  return painted(p, n, idx, hex);
}

/**
 * 沿著一串點走的細管（麵條）。r 粗細；flat < 1 壓扁成寬麵。兩端收尖，看不到洞。
 */
export function tube(
  points: readonly (readonly [number, number, number])[],
  r: number,
  hex: string,
  sides = 5,
  flat = 1,
): Shape {
  const p: number[] = [];
  const n: number[] = [];
  const idx: number[] = [];
  const last = points.length - 1;
  points.forEach((at, k) => {
    const [a, b] = [points[Math.max(0, k - 1)]!, points[Math.min(last, k + 1)]!];
    const [tx, ty, tz] = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
    // 側向 = 走向 × 向上；上 = 側向 × 走向
    const len = Math.hypot(tx, tz) || 1;
    const [sx, sz] = [-tz / len, tx / len];
    const [ux, uy, uz] = [-sz * ty, sz * tx - sx * tz, sx * ty];
    const up = Math.hypot(ux, uy, uz) || 1;
    const thin = k === 0 || k === last ? 0.3 : 1;
    for (let j = 0; j <= sides; j++) {
      const t = (j / sides) * Math.PI * 2;
      const [cos, sin] = [Math.cos(t), Math.sin(t) / up];
      const out = [sx * cos + ux * sin, uy * sin, sz * cos + uz * sin];
      p.push(at[0] + out[0]! * r * thin, at[1] + out[1]! * r * thin * flat, at[2] + out[2]! * r * thin);
      const m = [out[0]!, out[1]! / flat, out[2]!];
      const size = Math.hypot(...m) || 1;
      n.push(m[0]! / size, m[1]! / size, m[2]! / size);
      if (k === last || j === sides) continue;
      const v = k * (sides + 1) + j;
      idx.push(v, v + sides + 1, v + 1, v + 1, v + sides + 1, v + sides + 2);
    }
  });
  return painted(p, n, idx, hex);
}

/** 躺在 y=0 平面上的圓環：R 大半徑、q 粗細 */
export const ring = (R: number, q: number, hex: string, sides = 18): Shape =>
  lathe(arc(R, 0, q, -180, 180, 8), hex, sides);

/** 膠囊，沿 Y 軸，中心在原點；len 不含兩端的半球 */
export const pill = (r: number, len: number, hex: string, sides = 12): Shape =>
  lathe([...arc(0, -len / 2, r, -90, 0, 4), ...arc(0, len / 2, r, 0, 90, 4)], hex, sides);

/** 圓角方塊，中心在原點 */
export function box(w: number, h: number, d: number, radius: number, hex: string, soft = true): Shape {
  const r = Math.min(radius, w / 2, h / 2, d / 2);
  const p: number[] = [];
  const n: number[] = [];
  const idx: number[] = [];
  const half = [w / 2, h / 2, d / 2] as const;
  const marks = half.map((s) => {
    const bend = soft ? [s - r, s - r + r * 0.4142, s] : [s - r, s];
    return [...bend.map((v) => -v).reverse(), ...bend];
  });
  for (let axis = 0; axis < 3; axis++) {
    const [u, v] = [(axis + 1) % 3, (axis + 2) % 3];
    const [us, vs] = [marks[u]!, marks[v]!];
    for (const side of [-1, 1]) {
      const base = p.length / 3;
      for (const b of vs) {
        for (const a of us) {
          const at = [0, 0, 0];
          at[axis] = side * half[axis]!;
          at[u] = a;
          at[v] = b;
          const inner = at.map((x, k) => Math.max(-half[k]! + r, Math.min(half[k]! - r, x)));
          const dir = at.map((x, k) => x - inner[k]!);
          const len = Math.hypot(...dir) || 1;
          for (let k = 0; k < 3; k++) {
            n.push(dir[k]! / len);
            p.push(inner[k]! + (dir[k]! / len) * r);
          }
        }
      }
      const cols = us.length;
      for (let y = 0; y < vs.length - 1; y++) {
        for (let x = 0; x < cols - 1; x++) {
          const a = base + y * cols + x;
          const [b, c, e] = [a + 1, a + cols, a + cols + 1];
          if (side > 0) idx.push(a, b, e, a, e, c);
          else idx.push(a, e, b, a, c, e);
        }
      }
    }
  }
  return painted(p, n, idx, hex);
}

// ───────── 擺放與合併 ─────────
export interface Pose {
  x?: number;
  y?: number;
  z?: number;
  /** 旋轉（弧度），先 z 再 x 最後 y */
  rx?: number;
  ry?: number;
  rz?: number;
  s?: number | readonly [number, number, number];
}

export function put(shape: Shape, o: Pose): Shape {
  const [x, y, z] = [o.x ?? 0, o.y ?? 0, o.z ?? 0];
  const [sx, sy, sz] = typeof o.s === 'object' ? o.s : [o.s ?? 1, o.s ?? 1, o.s ?? 1];
  const [cx, nx] = [Math.cos(o.rx ?? 0), Math.sin(o.rx ?? 0)];
  const [cy, ny] = [Math.cos(o.ry ?? 0), Math.sin(o.ry ?? 0)];
  const [cz, nz] = [Math.cos(o.rz ?? 0), Math.sin(o.rz ?? 0)];
  const turn = (a: number, b: number, c: number): [number, number, number] => {
    const [a1, b1] = [a * cz - b * nz, a * nz + b * cz];
    const [b2, c2] = [b1 * cx - c * nx, b1 * nx + c * cx];
    return [a1 * cy + c2 * ny, b2, -a1 * ny + c2 * cy];
  };
  const p = new Float32Array(shape.p.length);
  const n = new Float32Array(shape.n.length);
  for (let k = 0; k < p.length; k += 3) {
    const at = turn(shape.p[k]! * sx, shape.p[k + 1]! * sy, shape.p[k + 2]! * sz);
    p[k] = at[0] + x;
    p[k + 1] = at[1] + y;
    p[k + 2] = at[2] + z;
    const d = turn(shape.n[k]! / sx, shape.n[k + 1]! / sy, shape.n[k + 2]! / sz);
    const len = Math.hypot(d[0], d[1], d[2]) || 1;
    n[k] = d[0] / len;
    n[k + 1] = d[1] / len;
    n[k + 2] = d[2] / len;
  }
  return { ...shape, p, n };
}

export function fuse(...shapes: readonly Shape[]): Shape {
  const size = shapes.reduce((sum, s) => sum + s.p.length, 0);
  const out: Shape = {
    p: new Float32Array(size),
    n: new Float32Array(size),
    c: new Float32Array(size),
    i: new Uint32Array(shapes.reduce((sum, s) => sum + s.i.length, 0)),
  };
  if (shapes.some((s) => s.g)) out.g = new Float32Array(size / 3);
  let v = 0;
  let k = 0;
  for (const s of shapes) {
    out.p.set(s.p, v);
    out.n.set(s.n, v);
    out.c.set(s.c, v);
    if (s.g) out.g!.set(s.g, v / 3);
    for (const index of s.i) out.i[k++] = index + v / 3;
    v += s.p.length;
  }
  return out;
}

/** 改變明暗：依高度漸層（底部較暗），代替環境光遮蔽，讓東西站得住 */
export function grounded(shape: Shape, height: number, dark = 0.6): Shape {
  const c = new Float32Array(shape.c.length);
  for (let k = 0; k < c.length; k += 3) {
    const t = Math.min(1, Math.max(0, shape.p[k + 1]! / height));
    const f = dark + (1 - dark) * Math.sqrt(t);
    c[k] = shape.c[k]! * f;
    c[k + 1] = shape.c[k + 1]! * f;
    c[k + 2] = shape.c[k + 2]! * f;
  }
  return { ...shape, c };
}

/** 只留符合條件的三角形，用不到的頂點一起拿掉。test 收到三個角的高度 */
export const keepFaces = (s: Shape, test: (low: number, high: number) => boolean): Shape =>
  pickFaces(s, (tri) => {
    const ys = tri.map((v) => s.p[v * 3 + 1]!);
    return test(Math.min(...ys), Math.max(...ys));
  });

function pickFaces(s: Shape, test: (tri: readonly number[]) => boolean): Shape {
  const at = new Map<number, number>();
  const i: number[] = [];
  for (let k = 0; k < s.i.length; k += 3) {
    const tri = [s.i[k]!, s.i[k + 1]!, s.i[k + 2]!];
    if (!test(tri)) continue;
    for (const v of tri) {
      if (!at.has(v)) at.set(v, at.size);
      i.push(at.get(v)!);
    }
  }
  const from = [...at.keys()];
  const pick = (a: Float32Array) =>
    Float32Array.from(from.flatMap((v) => [a[v * 3]!, a[v * 3 + 1]!, a[v * 3 + 2]!]));
  return {
    p: pick(s.p),
    n: pick(s.n),
    c: pick(s.c),
    ...(s.g && { g: Float32Array.from(from, (v) => s.g![v]!) }),
    i: Uint32Array.from(i),
  };
}

export function recolor(shape: Shape, hex: string, shade = 1): Shape {
  const color = rgb(hex, shade);
  return { ...shape, c: shape.c.map((_, k) => color[k % 3]!) };
}

/** 頂部最高點，用來決定疊在上面的東西放哪裡 */
export function topOf(shape: Shape): number {
  let top = 0;
  for (let k = 1; k < shape.p.length; k += 3) top = Math.max(top, shape.p[k]!);
  return top;
}

/** 可重現的亂數：撒料的位置每次都一樣 */
export function dice(seed: number): () => number {
  let s = (seed * 2654435761) >>> 0 || 1;
  return () => {
    s ^= s << 13;
    s >>>= 0;
    s ^= s >>> 17;
    s ^= s << 5;
    s >>>= 0;
    return s / 4294967296;
  };
}
