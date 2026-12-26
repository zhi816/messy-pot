import { ball, box, dice, disc, fuse, grounded, lathe, pill, put, ring, type Shape } from './shape.ts';

/**
 * 首頁和換造型後面的小場景。全部用程式捏的圓角零件拼成，不用下載，
 * 和角色吃同一套燈光、影子，看起來才是同一盒玩具（docs/art/ART_BIBLE.md §9）。
 * 角色站在原點、面向 +z；牆在 z = WALL。
 */
export interface HomeSet {
  /** 受光、有影子 */
  solid: Shape;
  /** 不受光：窗外的天空、亮著的燈 */
  flat: Shape;
}

type P2 = readonly [number, number];
const WALL = -0.95;
/** 21:9 的寬螢幕、換造型時角色站得更左邊，兩邊都還看不到盡頭 */
const [LEFT, RIGHT] = [-2.4, 4.2];
const MIDDLE = (LEFT + RIGHT) / 2;

// ───────── 兩種 shape.ts 沒有的零件 ─────────
const shapeOf = (p: number[], n: number[], i: number[], hex: string): Shape => {
  // 借用同一個上色方法，顏色才會一致
  const c = box(0.1, 0.1, 0.1, 0, hex, false).c;
  return {
    p: new Float32Array(p),
    n: new Float32Array(n),
    c: Float32Array.from(p, (_, k) => c[k % 3]!),
    i: new Uint32Array(i),
  };
};

/** 每個點往外的方向（逆時針的外形） */
function outward(line: readonly P2[], closed: boolean): P2[] {
  const n = line.length;
  return line.map((_, k) => {
    const a = line[closed ? (k + n - 1) % n : Math.max(0, k - 1)]!;
    const b = line[closed ? (k + 1) % n : Math.min(n - 1, k + 1)]!;
    const [dx, dy] = [b[0] - a[0], b[1] - a[1]];
    const len = Math.hypot(dx, dy) || 1;
    return [dy / len, -dx / len];
  });
}

/** 圓邊的板子，背面貼 z=0、正面朝 +z。外形逆時針，而且從中心看得到每個角 */
function slab(line: readonly P2[], d: number, bevel: number, hex: string): Shape {
  const out = outward(line, true);
  const mid = [0, 1].map((k) => line.reduce((s, v) => s + v[k]!, 0) / line.length) as [number, number];
  const q = Math.min(bevel, d);
  const rings: { in: number; z: number; nx: number; nz: number }[] = [{ in: 0, z: 0, nx: 1, nz: 0 }];
  for (let k = 0; k <= 3; k++) {
    const t = (k / 3) * (Math.PI / 2);
    rings.push({ in: q * (1 - Math.cos(t)), z: d - q + q * Math.sin(t), nx: Math.cos(t), nz: Math.sin(t) });
  }
  const p: number[] = [];
  const n: number[] = [];
  const i: number[] = [];
  for (const r of rings)
    line.forEach((v, k) => {
      const [ox, oy] = out[k]!;
      p.push(v[0] - ox * r.in, v[1] - oy * r.in, r.z);
      n.push(ox * r.nx, oy * r.nx, r.nz);
    });
  const m = line.length;
  for (let r = 0; r < rings.length - 1; r++)
    for (let k = 0; k < m; k++) {
      const [a, b] = [r * m + k, r * m + ((k + 1) % m)];
      i.push(a, b, a + m, b, b + m, a + m);
    }
  const base = (rings.length - 1) * m;
  p.push(mid[0], mid[1], d);
  n.push(0, 0, 1);
  for (let k = 0; k < m; k++) i.push(base + k, base + ((k + 1) % m), rings.length * m);
  return shapeOf(p, n, i, hex);
}

/** 沿著一條線的圓角長條：窗框、門框、把手。w 是線的兩側多寬，d 是前後多厚 */
function strip(line: readonly P2[], w: number, d: number, r: number, hex: string): Shape {
  const out = outward(line, false);
  const cut: { a: number; b: number; na: number; nb: number }[] = [];
  for (const [sa, sb, from] of [
    [1, 1, 0],
    [-1, 1, 1],
    [-1, -1, 2],
    [1, -1, 3],
  ] as const)
    for (let k = 0; k <= 3; k++) {
      const t = (from + k / 3) * (Math.PI / 2);
      const [na, nb] = [Math.cos(t), Math.sin(t)];
      cut.push({ a: sa * (w / 2 - r) + na * r, b: sb * (d / 2 - r) + nb * r, na, nb });
    }
  const p: number[] = [];
  const n: number[] = [];
  const i: number[] = [];
  const m = cut.length;
  line.forEach((v, k) => {
    const [ox, oy] = out[k]!;
    for (const c of cut) {
      p.push(v[0] + ox * c.a, v[1] + oy * c.a, c.b);
      n.push(ox * c.na, oy * c.na, c.nb);
    }
    if (k === 0) return;
    for (let j = 0; j < m; j++) {
      const [a, b] = [(k - 1) * m + j, (k - 1) * m + ((j + 1) % m)];
      i.push(a, a + m, b, b, a + m, b + m);
    }
  });
  return shapeOf(p, n, i, hex);
}

const roundRect = (w: number, h: number, r: number): P2[] =>
  [
    [w / 2 - r, -h / 2 + r, -90],
    [w / 2 - r, h / 2 - r, 0],
    [-w / 2 + r, h / 2 - r, 90],
    [-w / 2 + r, -h / 2 + r, 180],
  ].flatMap(([x, y, from]) =>
    [0, 1, 2, 3].map((k): P2 => {
      const t = ((from! + k * 30) * Math.PI) / 180;
      return [x! + r * Math.cos(t), y! + r * Math.sin(t)];
    }),
  );

/** 拱形：寬 2a、直的部分高 s，上面半圓。從右下角開始逆時針 */
const arch = (a: number, s: number, steps = 22): P2[] => [
  [a, 0],
  ...Array.from({ length: steps + 1 }, (_, k): P2 => {
    const t = (k / steps) * Math.PI;
    return [a * Math.cos(t), s + a * Math.sin(t)];
  }),
  [-a, 0],
];

/** 平平的一塊，不受光的背景用 */
const sheet = (w: number, h: number, hex: string): Shape => slab(roundRect(w, h, 0.01), 0.002, 0.001, hex);

/** 同一個顏色調亮或調暗一點，木板、石磚才不會一整片同色 */
function vary(hex: string, by: number): string {
  const v = Number.parseInt(hex.slice(1), 16);
  const at = (s: number) => Math.max(0, Math.min(255, Math.round(((v >> s) & 255) * (1 + by))));
  return `#${((at(16) << 16) | (at(8) << 8) | at(0)).toString(16).padStart(6, '0')}`;
}

/** 上下兩個顏色漸層：天空、牆 */
function blend(shape: Shape, low: string, high: string, from: number, to: number): Shape {
  const [a, b] = [box(0.1, 0.1, 0.1, 0, low, false).c, box(0.1, 0.1, 0.1, 0, high, false).c];
  const c = new Float32Array(shape.c.length);
  for (let k = 0; k < c.length; k++) {
    const y = shape.p[Math.floor(k / 3) * 3 + 1]!;
    const t = Math.max(0, Math.min(1, (y - from) / (to - from)));
    c[k] = a[k % 3]! * (1 - t) + b[k % 3]! * t;
  }
  return { ...shape, c };
}

// ───────── 共用的小東西 ─────────
/** 陶盆：高是半徑的 0.95 倍 */
const planter = (r: number, hex: string): Shape => {
  const h = r * 0.95;
  const line: P2[] = [
    [0, 0],
    [r * 0.5, 0],
    [r * 0.56, r * 0.06],
    [r * 0.7, h * 0.78],
    [r * 0.8, h * 0.8],
    [r * 0.82, h * 0.86],
    [r * 0.82, h],
    [r * 0.76, h * 1.04],
    [r * 0.66, h],
    [r * 0.6, h * 0.9],
    [0, h * 0.9],
  ];
  return grounded(lathe(line, hex, 36), h, 0.72);
};

/** 一團圓滾滾的葉子，中心在原點 */
function leaves(r: number, hex: string, seed: number): Shape {
  const roll = dice(seed);
  const [puffs, sides] = r > 0.12 ? [26, 16] : [16, 12];
  const balls = Array.from({ length: puffs }, (_, k) => {
    // 平均散在圓球表面（黃金角）
    const up = 1 - (1.8 * (k + 0.5)) / puffs;
    const round = Math.sqrt(1 - up * up);
    const t = k * 2.39996 + roll() * 0.3;
    return put(ball(r * (0.36 + roll() * 0.08), vary(hex, up * 0.1 + roll() * 0.08 - 0.06), sides), {
      x: Math.sin(t) * round * r * 0.66,
      z: Math.cos(t) * round * r * 0.66,
      y: up * r * 0.62,
    });
  });
  return fuse(...balls, ball(r * 0.74, vary(hex, -0.12), 14));
}

/** 圓滾滾的盆栽 */
const bush = (r: number, leaf: string, clay: string, seed: number): Shape =>
  fuse(planter(r, clay), put(leaves(r, leaf, seed), { y: r * 1.62 }));

/** 修剪成圓球的小樹 */
const tree = (r: number, trunk: number, leaf: string, clay: string, seed: number): Shape =>
  fuse(
    planter(r * 0.86, clay),
    put(pill(r * 0.13, trunk + r, '#a9764a', 14), { y: r * 0.7 + trunk / 2 }),
    put(leaves(r, leaf, seed), { y: r * 1.4 + trunk }),
  );

/** 有蓋子的玻璃罐，裡面裝東西 */
const jar = (r: number, h: number, fill: string, lid: string): Shape =>
  fuse(
    disc(r, h, fill, r * 0.3, r * 0.94, 20),
    put(disc(r * 0.86, h * 0.22, lid, 0.012, r * 0.86, 20), { y: h }),
  );

/** 琺瑯湯鍋：兩耳、蓋子 */
function pot(r: number, h: number, body: string, trim: string, knob: string): Shape {
  const ear = strip(
    Array.from({ length: 9 }, (_, k): P2 => {
      const t = (-80 + k * 20) * (Math.PI / 180);
      return [Math.cos(t) * r * 0.3, Math.sin(t) * r * 0.3];
    }),
    0.026,
    0.034,
    0.012,
    trim,
  );
  return fuse(
    grounded(disc(r, h, body, r * 0.2, r, 34), h, 0.8),
    put(ring(r, 0.014, trim, 34), { y: h }),
    put(disc(r * 0.98, 0.05, body, 0.04, r * 0.55, 34), { y: h }),
    put(ball(0.034, knob, 14), { y: h + 0.075 }),
    put(ear, { x: r * 0.98, y: h * 0.72, rx: -0.2 }),
    put(ear, { x: -r * 0.98, y: h * 0.72, ry: Math.PI, rx: 0.2 }),
  );
}

const tomato = (r: number): Shape =>
  fuse(
    put(ball(r, '#d9573a', 18), { y: r * 0.84, s: [1, 0.84, 1] }),
    ...[0, 1, 2, 3, 4].map((k) =>
      put(pill(r * 0.09, r * 0.4, '#6f9455', 8), {
        y: r * 1.66,
        x: Math.sin(k * 1.257) * r * 0.24,
        z: Math.cos(k * 1.257) * r * 0.24,
        rx: 1.35,
        ry: k * 1.257,
      }),
    ),
  );

/** 木地板：一片一片往鏡頭鋪過來 */
function planks(hex: string, wide: number): Shape {
  const roll = dice(7);
  const all: Shape[] = [
    put(box(RIGHT - LEFT, 0.02, 4.4, 0.004, vary(hex, -0.34), false), { x: MIDDLE, y: -0.05, z: 1 }),
  ];
  for (let x = LEFT; x < RIGHT; x += wide) {
    const cut = -0.7 + roll() * 2.2;
    for (const [from, to] of [
      [WALL - 0.1, cut],
      [cut, 3.1],
    ] as const)
      all.push(
        put(box(wide - 0.008, 0.04, to - from - 0.008, 0.008, vary(hex, roll() * 0.12 - 0.06), false), {
          x: x + wide / 2,
          y: -0.02,
          z: (from + to) / 2,
        }),
      );
  }
  return fuse(...all);
}

/** 編織圓地毯：一圈一圈 */
const rug = (r: number, colors: readonly string[]): Shape =>
  fuse(
    put(disc(r, 0.018, colors[0]!, 0.008, r, 48), { y: 0 }),
    ...colors.map((hex, k) =>
      put(ring(r * (1 - k * 0.17) - 0.03, 0.019, hex, 48), { y: 0.012, s: [1, 0.62, 1] }),
    ),
    put(disc(r * 0.82, 0.02, colors[1] ?? colors[0]!, 0.006, r * 0.82, 48), { y: 0.002 }),
    put(ring(r * 0.62, 0.012, colors[0]!, 48), { y: 0.02, s: [1, 0.5, 1] }),
  );

// ───────── A：晨光廚房 ─────────
export function kitchenSet(): HomeSet {
  const wood = '#d9a873';
  const woodDeep = '#b98352';
  const cream = '#fbf3e2';
  const sage = '#b4c5a9';
  const at = { x: 0.02, y: 0.5 };
  const [a, s] = [0.7, 0.42];
  const frame = arch(a, s);
  const solid: Shape[] = [planks('#ddb07c', 0.3)];

  // 牆：上面奶油色灰泥，中間挖空的地方是窗外（窗外疊在牆前面一點點，不用真的挖洞）
  solid.push(
    put(blend(box(RIGHT - LEFT, 3.2, 0.1, 0.01, '#f3e4c8', false), '#ecd9b8', '#f8edd8', -1.4, 0.2), {
      x: MIDDLE,
      y: 1.6,
      z: WALL - 0.05,
    }),
  );
  // 牆裙：一條一條的木板、上緣橫木、踢腳板
  for (let x = LEFT; x < RIGHT; x += 0.17)
    solid.push(put(box(0.166, 0.44, 0.03, 0.012, sage, false), { x, y: 0.22, z: WALL + 0.012 }));
  solid.push(
    put(box(RIGHT - LEFT, 0.045, 0.075, 0.018, cream), { x: MIDDLE, y: 0.455, z: WALL + 0.03 }),
    put(box(RIGHT - LEFT, 0.085, 0.05, 0.014, cream), { x: MIDDLE, y: 0.042, z: WALL + 0.03 }),
  );

  // 拱窗
  const flat: Shape[] = [
    put(blend(slab(frame, 0.002, 0.001, '#cfe2e6'), '#f6efd9', '#b9d5de', 0.05, 1.05), {
      ...at,
      z: WALL + 0.004,
    }),
  ];
  const hill = (x: number, y: number, w: number, h: number, hex: string, z: number) => {
    const edge = (v: number) => Math.max(-a, Math.min(a, v));
    const [from, to] = [edge(x - w), edge(x + w)];
    const line = Array.from({ length: 29 }, (_, k): P2 => {
      const px = to + ((from - to) * k) / 28;
      return [px, h * Math.sqrt(Math.max(0, 1 - ((px - x) / w) ** 2))];
    });
    flat.push(
      put(slab([...line, [from, -0.01], [to, -0.01]], 0.002, 0.001, hex), {
        x: at.x,
        y: at.y + y,
        z: WALL + z,
      }),
    );
  };
  hill(-0.5, 0, 0.75, 0.36, '#c6d9c0', 0.008);
  hill(0.55, 0, 0.7, 0.28, '#b5cdae', 0.01);
  hill(-0.1, 0, 0.95, 0.16, '#a3c096', 0.012);
  for (const [x, y, r, hex] of [
    [-0.5, 0.25, 0.1, '#93b486'],
    [-0.38, 0.2, 0.075, '#a0bd92'],
    [0.5, 0.22, 0.095, '#8fb184'],
    [0.4, 0.16, 0.06, '#9dbb90'],
  ] as const)
    flat.push(
      put(disc(r, 0.004, hex, 0.001, r, 24), { x: at.x + x, y: at.y + y, z: WALL + 0.014, rx: Math.PI / 2 }),
    );
  for (const [x, y, k] of [
    [-0.36, 0.78, 1],
    [0.34, 0.92, 0.72],
  ] as const)
    for (const [dx, dy, r] of [
      [-0.09, 0, 0.05],
      [0, 0.03, 0.075],
      [0.09, 0, 0.055],
      [0.02, -0.012, 0.06],
    ] as const)
      flat.push(
        put(disc(r * k, 0.004, '#fffdf6', 0.001, r * k, 22), {
          x: at.x + x + dx * k,
          y: at.y + y + dy * k,
          z: WALL + 0.016,
          rx: Math.PI / 2,
        }),
      );
  solid.push(
    put(strip(frame, 0.085, 0.09, 0.028, cream), { ...at, z: WALL + 0.045 }),
    put(box(0.035, a + s, 0.04, 0.012, cream), { x: at.x, y: at.y + (a + s) / 2, z: WALL + 0.035 }),
    put(box(a * 2, 0.035, 0.04, 0.012, cream), { x: at.x, y: at.y + s, z: WALL + 0.035 }),
    put(box(a * 2 + 0.26, 0.05, 0.2, 0.02, wood), { x: at.x, y: at.y - 0.012, z: WALL + 0.1 }),
  );
  // 窗台上：小盆栽、香草
  solid.push(
    put(bush(0.085, '#86a874', '#d58f6a', 3), { x: at.x - 0.62, y: at.y + 0.012, z: WALL + 0.13 }),
    put(bush(0.07, '#9ab884', '#f0e2c8', 5), { x: at.x + 0.62, y: at.y + 0.012, z: WALL + 0.13 }),
  );

  // 右邊：櫥櫃檯面和一鍋湯
  const [cx, cz] = [2.42, WALL + 0.27];
  solid.push(
    put(grounded(box(3.1, 0.5, 0.46, 0.03, '#f3e7cf'), 0.5, 0.8), { x: cx, y: 0.27, z: cz }),
    put(box(3.2, 0.055, 0.54, 0.024, wood), { x: cx, y: 0.545, z: cz + 0.01 }),
  );
  for (let k = 0; k < 6; k++) {
    const x = 1.13 + k * 0.5;
    solid.push(
      put(slab(roundRect(0.43, 0.36, 0.05), 0.022, 0.012, '#fbf3e2'), { x, y: 0.27, z: cz + 0.225 }),
      put(ball(0.022, woodDeep, 12), { x: x - 0.15, y: 0.36, z: cz + 0.262 }),
    );
  }
  solid.push(
    put(pot(0.19, 0.2, '#fdf8ec', '#7f9c78', woodDeep), { x: 1.12, y: 0.572, z: cz + 0.02, ry: 0.3 }),
    put(jar(0.07, 0.15, '#e6b75a', wood), { x: 1.52, y: 0.572, z: cz - 0.06 }),
    put(jar(0.065, 0.12, '#c98f6a', wood), { x: 1.7, y: 0.572, z: cz - 0.04 }),
  );

  // 左邊牆上：掛桿、湯杓、平底鍋
  const hang = { x: -1.0, y: 0.94 };
  solid.push(put(pill(0.013, 0.52, woodDeep, 10), { ...hang, z: WALL + 0.06, rz: Math.PI / 2 }));
  const pan = (x: number, r: number, hex: string) =>
    fuse(
      put(pill(0.014, 0.13, woodDeep, 10), { x, y: hang.y - 0.09, z: WALL + 0.055 }),
      put(disc(r, 0.035, hex, 0.014, r * 0.92, 28), {
        x,
        y: hang.y - 0.16 - r,
        z: WALL + 0.02,
        rx: Math.PI / 2,
      }),
      put(ring(r * 0.95, 0.01, vary(hex, -0.14), 28), {
        x,
        y: hang.y - 0.16 - r,
        z: WALL + 0.055,
        rx: Math.PI / 2,
      }),
    );
  solid.push(pan(-1.13, 0.105, '#e09a72'), pan(-0.88, 0.08, '#8ea98a'));

  // 左邊地上：一箱番茄
  const crate = fuse(
    ...[0.05, 0.13, 0.21].flatMap((y) => [
      put(box(0.44, 0.065, 0.024, 0.01, wood), { y, z: 0.15 }),
      put(box(0.44, 0.065, 0.024, 0.01, wood), { y, z: -0.15 }),
      put(box(0.024, 0.065, 0.3, 0.01, wood), { y, x: 0.21 }),
      put(box(0.024, 0.065, 0.3, 0.01, wood), { y, x: -0.21 }),
    ]),
    ...[-0.19, 0.19].map((x) => put(box(0.04, 0.25, 0.035, 0.012, woodDeep), { x, y: 0.125, z: 0.152 })),
    put(box(0.4, 0.1, 0.27, 0.02, '#a87a4e'), { y: 0.1 }),
    put(tomato(0.075), { x: -0.11, y: 0.17, z: 0.05 }),
    put(tomato(0.08), { x: 0.05, y: 0.18, z: 0.07, ry: 1 }),
    put(tomato(0.07), { x: 0.13, y: 0.17, z: -0.05, ry: 2 }),
    put(tomato(0.075), { x: -0.03, y: 0.18, z: -0.07, ry: 0.5 }),
  );
  solid.push(put(crate, { x: -0.86, z: -0.6, ry: 0.32 }));

  solid.push(put(rug(0.66, ['#a9bca4', '#fbf3e2', '#c9d6c1', '#fbf3e2', '#a9bca4']), { z: 0.06 }));

  return { solid: fuse(...solid), flat: fuse(...flat) };
}

// ───────── B：街角小店門口 ─────────
export function streetSet(): HomeSet {
  const wood = '#c9905c';
  const cream = '#fbf3e2';
  const sage = '#8fab8a';
  const solid: Shape[] = [];
  const flat: Shape[] = [];
  const roll = dice(11);

  // 石磚地
  solid.push(put(box(RIGHT - LEFT, 0.02, 4.4, 0.004, '#cdb796', false), { x: MIDDLE, y: -0.045, z: 1 }));
  let row = 0;
  for (let z = WALL + 0.1; z < 2; z += 0.3, row++)
    for (let x = LEFT - (row % 2) * 0.22; x < RIGHT; x += 0.44)
      solid.push(
        put(box(0.425, 0.05, 0.285, 0.035, vary('#eadcc1', roll() * 0.1 - 0.06), false), {
          x,
          y: -0.025,
          z: z + 0.15,
        }),
      );

  // 牆和下面的木裙
  solid.push(
    put(blend(box(RIGHT - LEFT, 3.2, 0.1, 0.01, '#f6e9d0', false), '#efdcbb', '#f9efdb', -1.4, 0.2), {
      x: MIDDLE,
      y: 1.6,
      z: WALL - 0.05,
    }),
    put(box(RIGHT - LEFT, 0.24, 0.07, 0.02, '#d7b083'), { x: MIDDLE, y: 0.12, z: WALL + 0.02 }),
    put(box(RIGHT - LEFT, 0.04, 0.1, 0.016, cream), { x: MIDDLE, y: 0.255, z: WALL + 0.03 }),
  );

  // 拱門：兩扇，上面有玻璃，裡面亮著燈
  const [a, s] = [0.6, 0.66];
  const door = arch(a, s);
  solid.push(
    put(slab(door, 0.03, 0.01, sage), { z: WALL }),
    put(strip(door, 0.11, 0.13, 0.035, wood), { z: WALL + 0.055 }),
    put(box(0.03, s + a, 0.05, 0.01, vary(sage, -0.16)), { y: (s + a) / 2, z: WALL + 0.025 }),
  );
  for (const side of [-1, 1]) {
    const pane =
      side > 0
        ? arch(a - 0.13, 0.3).filter(([x]) => x >= 0.02)
        : arch(a - 0.13, 0.3).filter(([x]) => x <= -0.02);
    const line: P2[] =
      side > 0
        ? [...pane, [0.05, 0.3 + a - 0.13], [0.05, 0]]
        : [[-0.05, 0], [-0.05, 0.3 + a - 0.13], ...pane];
    flat.push(
      put(blend(slab(line, 0.002, 0.001, '#ffe6ae'), '#ffd88f', '#fff1cf', 0, 0.75), {
        y: s - 0.3,
        z: WALL + 0.034,
      }),
    );
    solid.push(
      put(slab(roundRect(0.36, 0.24, 0.04), 0.02, 0.012, vary(sage, 0.1)), {
        x: side * 0.29,
        y: 0.2,
        z: WALL + 0.028,
      }),
      put(ball(0.028, '#e9bd5c', 14), { x: side * 0.07, y: 0.5, z: WALL + 0.075 }),
      put(box(0.42, 0.028, 0.03, 0.01, sage), { x: side * 0.27, y: s + 0.02, z: WALL + 0.04 }),
    );
  }

  // 兩邊的櫥窗
  for (const x of [-1.42, 1.5, 2.9]) {
    flat.push(
      put(blend(sheet(0.86, 0.6, '#ffe6ae'), '#f7cf8a', '#fff0cd', -0.3, 0.3), {
        x,
        y: 0.82,
        z: WALL + 0.004,
      }),
    );
    solid.push(
      put(box(0.98, 0.07, 0.09, 0.024, wood), { x, y: 1.14, z: WALL + 0.04 }),
      put(box(0.07, 0.66, 0.09, 0.024, wood), { x: x - 0.45, y: 0.82, z: WALL + 0.04 }),
      put(box(0.07, 0.66, 0.09, 0.024, wood), { x: x + 0.45, y: 0.82, z: WALL + 0.04 }),
      put(box(0.03, 0.6, 0.04, 0.01, wood), { x, y: 0.82, z: WALL + 0.03 }),
      put(grounded(box(1.0, 0.15, 0.2, 0.03, '#d9a06a'), 0.15, 0.8), { x, y: 0.46, z: WALL + 0.12 }),
    );
    for (let k = 0; k < 11; k++)
      solid.push(
        put(ball(0.058 + roll() * 0.014, vary('#8bab78', roll() * 0.2 - 0.1), 12), {
          x: x - 0.43 + k * 0.086,
          y: 0.535 + roll() * 0.025,
          z: WALL + 0.1 + (k % 2) * 0.07,
        }),
      );
    for (let k = 0; k < 8; k++) {
      const hex = ['#fff8e8', '#f0b49a', '#f5d488'][k % 3]!;
      const at = { x: x - 0.4 + k * 0.115, y: 0.575 + roll() * 0.03, z: WALL + 0.17 + roll() * 0.02 };
      for (let j = 0; j < 5; j++)
        solid.push(
          put(ball(0.0135, hex, 5), {
            ...at,
            x: at.x + Math.sin(j * 1.257) * 0.0145,
            y: at.y + Math.cos(j * 1.257) * 0.0145,
          }),
        );
      solid.push(put(ball(0.01, '#e2a53c', 5), { ...at, z: at.z + 0.008 }));
    }
  }

  // 布簾：一條一條的布，前緣是圓弧
  const [top, drop] = [1.56, 1.27];
  const [back, front] = [WALL + 0.02, WALL + 0.46];
  let k = 0;
  for (let x = LEFT; x < RIGHT; x += 0.24, k++) {
    const hex = k % 2 ? cream : sage;
    const slope = Math.atan2(top - drop, front - back);
    const len = Math.hypot(top - drop, front - back);
    solid.push(
      put(box(0.24, 0.026, len, 0.008, hex), { x, y: (top + drop) / 2, z: (back + front) / 2, rx: slope }),
      put(
        slab(
          [
            [0.12, 0],
            [-0.12, 0],
            ...Array.from({ length: 11 }, (_, j): P2 => {
              const t = Math.PI + (j / 10) * Math.PI;
              return [Math.cos(t) * 0.12, -0.05 + Math.sin(t) * 0.07];
            }),
          ],
          0.024,
          0.01,
          hex,
        ),
        { x, y: drop + 0.012, z: front - 0.014 },
      ),
    );
  }

  // 門前的石階和踏墊
  solid.push(
    put(box(1.62, 0.07, 0.62, 0.035, '#e2d2b4'), { y: 0.0, z: WALL + 0.34 }),
    put(rug(0.6, ['#a9bca4', '#f4ead2', '#c9d6c1', '#f4ead2', '#a9bca4']), { z: 0.08 }),
  );

  // 門邊：修剪過的小圓樹、小盆栽
  solid.push(
    put(tree(0.17, 0.3, '#8bab78', '#d59a72', 21), { x: -0.8, z: -0.5 }),
    put(bush(0.1, '#9dba86', '#f0e2c8', 4), { x: -1.06, z: -0.32 }),
    put(tree(0.17, 0.3, '#8bab78', '#d59a72', 9), { x: 0.84, z: -0.5 }),
  );
  return { solid: fuse(...solid), flat: fuse(...flat) };
}
