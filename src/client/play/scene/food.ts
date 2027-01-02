import { type Container, parsePart } from '../../../shared/recipes.ts';
import { RULES } from '../../../shared/sim/rules.ts';
import type { Item, Part } from '../../../shared/sim/types.ts';
import { centuryEggTopping, restockShape } from './fixtures.ts';
import type { Kit } from './kit.ts';
import {
  ball,
  box,
  dice,
  disc,
  EMPTY,
  fuse,
  lathe,
  pill,
  put,
  recolor,
  rgb,
  ring,
  type Shape,
  tube,
} from './shape.ts';

/**
 * 每一種食材、料理和容器的樣子。有新模型的（披薩、炸物、番茄、蛋…）從 foods-lite.glb 來，其他的在這裡畫。底部在 y=0、放在半徑約 0.12 公尺的圈裡。
 * 俯看也要分得出來：生的保留整顆的外形，切好的散成小塊，煮好的顏色變深。
 */
type Build = (kit: Kit) => Shape;

/** 在圓圈裡撒 n 個小東西 */
function scatter(n: number, seed: number, radius: number, one: (k: number, r: () => number) => Shape): Shape {
  const r = dice(seed);
  return fuse(
    ...Array.from({ length: n }, (_, k) => {
      const far = radius * Math.sqrt((k + 0.4) / n);
      const t = k * 2.4 + r() * 0.5;
      return put(one(k, r), { x: Math.cos(t) * far, z: Math.sin(t) * far, ry: r() * 6 });
    }),
  );
}
const cubes = (n: number, size: number, colors: readonly string[], seed: number, radius = 0.075): Shape =>
  scatter(n, seed, radius, (k, r) =>
    put(box(size, size * 0.8, size, size * 0.22, colors[k % colors.length]!, false), {
      y: size * 0.4 + r() * size * 0.5,
      rz: (r() - 0.5) * 0.4,
    }),
  );
const mound = (colors: readonly string[], seed: number, n = 13): Shape =>
  fuse(
    put(ball(0.075, colors[0]!, 12), { y: 0.012, s: [1.15, 0.45, 1.15] }),
    scatter(n, seed, 0.078, (k, r) =>
      put(pill(0.013, 0.05 + r() * 0.02, colors[k % colors.length]!, 6), {
        y: 0.045 - k * 0.0012,
        rz: Math.PI / 2,
        rx: (r() - 0.5) * 0.7,
      }),
    ),
  );

const slab = (w: number, h: number, d: number, hex: string, r = 0.02) =>
  put(box(w, h, d, r, hex), { y: h / 2 });

const EGG = '#fff3df';
const TOFU = '#fff6e2';

function eggHalf(white: string, yolk: string): Shape {
  return fuse(
    put(ball(0.04, white, 12), { y: 0.02, s: [1, 0.6, 1.25] }),
    put(ball(0.021, yolk, 10), { y: 0.036, s: [1, 0.55, 1] }),
  );
}

function teaCup(tea: string | null): Shape {
  const wall = fuse(
    disc(0.05, 0.15, tea ? '#d9a877' : '#e9f3f2', 0.012, 0.064, 18),
    put(ring(0.063, 0.007, '#ffffff', 18), { y: 0.15 }),
  );
  if (!tea) return fuse(wall, put(disc(0.052, 0.004, '#c4d6d4', 0.002), { y: 0.148 }));
  return fuse(
    wall,
    put(disc(0.062, 0.022, '#fff7ea', 0.01, 0.055), { y: 0.15 }),
    put(disc(0.066, 0.05, '#f2705a', 0.01, 0.068, 18), { y: 0.05, s: [1, 1, 1] }),
    put(pill(0.009, 0.12, '#ef5a45', 8), { x: 0.012, y: 0.21, rz: -0.18 }),
    scatter(6, 8, 0.03, () => put(ball(0.011, '#5b3527', 6), { y: 0.016 })),
  );
}

const FOOD: Readonly<Record<string, Build>> = {
  // ── 番茄、麵、蔥、小黃瓜 ──
  'boil(tomato+)': () =>
    fuse(
      disc(0.082, 0.016, '#e5533d', 0.006),
      scatter(5, 3, 0.055, (i) =>
        put(ball(0.018, i % 2 ? '#f7a58c' : '#7dbb6f', 8), { y: 0.015, s: [1, 0.4, 0.7] }),
      ),
    ),
  noodle: (k) => put(k.item('item_noodle_raw'), { s: 1.6 }),
  'boil(noodle)': (k) => put(k.item('item_noodle_cooked'), { s: 1.1 }),
  scallion: () =>
    fuse(
      ...[-1, 0, 1].map((i) =>
        fuse(
          put(pill(0.013, 0.1, '#fdf6e4', 8), {
            x: i * 0.024,
            y: 0.018,
            z: 0.07,
            rx: Math.PI / 2,
            rz: i * 0.05,
          }),
          put(pill(0.016, 0.17, '#58a955', 8), {
            x: i * 0.03,
            y: 0.02,
            z: -0.05,
            rx: Math.PI / 2,
            ry: i * 0.14,
          }),
        ),
      ),
      put(box(0.1, 0.03, 0.026, 0.012, '#ef6a52'), { y: 0.03, z: 0.03 }),
    ),
  'scallion+': () =>
    scatter(11, 5, 0.075, (i, r) =>
      put(ring(0.017, 0.0075, i % 3 ? '#63b45c' : '#b9de9a', 9), {
        y: 0.012 + r() * 0.012,
        rx: (r() - 0.5) * 0.9,
      }),
    ),
  cucumber: () =>
    fuse(
      put(pill(0.036, 0.17, '#4f9c4c', 12), { y: 0.036, rz: Math.PI / 2, ry: 0.5 }),
      ...[-0.06, 0, 0.06].map((x) =>
        put(pill(0.006, 0.05, '#8ccb74', 6), { x, y: 0.07, z: -x * 0.55, rz: Math.PI / 2, ry: 0.5 }),
      ),
    ),
  'cucumber+': () =>
    scatter(7, 2, 0.075, (_, r) =>
      put(
        fuse(
          disc(0.036, 0.014, '#4f9c4c', 0.005, 0.036, 14),
          put(disc(0.029, 0.004, '#dcf0b8', 0.002, 0.029, 14), { y: 0.0125 }),
        ),
        {
          y: r() * 0.02,
          rx: (r() - 0.5) * 0.6,
        },
      ),
    ),

  // ── 肉 ──
  rice: (k) => put(k.item('item_rice_cooked'), { y: 0.05, s: 1.15 }),
  pork: () =>
    fuse(
      slab(0.2, 0.05, 0.14, '#f08f8a', 0.024),
      put(box(0.2, 0.026, 0.03, 0.012, '#ffe9e0'), { y: 0.045, z: -0.055 }),
      put(box(0.17, 0.012, 0.018, 0.006, '#ffd2c8'), { y: 0.05, z: 0.015 }),
    ),
  'pork+': () => cubes(8, 0.042, ['#f08f8a', '#ffd9cf', '#ea7d79'], 4),
  'boil(pork+)': () =>
    fuse(disc(0.075, 0.012, '#6b3a22', 0.005), cubes(9, 0.036, ['#8a4a2a', '#a9623a', '#c98a5c'], 6, 0.06)),
  'grill(pork)': () =>
    fuse(
      disc(0.088, 0.03, '#a4623a', 0.013),
      ...[-0.035, 0, 0.035].map((x) =>
        put(box(0.012, 0.006, 0.12, 0.003, '#6e3c22', false), { x, y: 0.03, ry: 0.35 }),
      ),
    ),
  beef: () =>
    fuse(
      slab(0.19, 0.06, 0.14, '#c84a48', 0.026),
      ...[-0.05, 0.005, 0.055].map((x, i) =>
        put(box(0.014, 0.01, 0.1 - i * 0.02, 0.005, '#ffd9cf', false), { x, y: 0.06, ry: 0.5 }),
      ),
    ),
  'beef+': () => cubes(8, 0.044, ['#c84a48', '#d9645c', '#b63f40'], 7),
  'boil(beef+)': () => cubes(7, 0.046, ['#7a4128', '#935436', '#683522'], 9, 0.06),
  'chop-pork': () =>
    fuse(
      put(ball(0.075, '#f3a097', 14), { x: 0.02, y: 0.026, s: [1.05, 0.36, 0.85] }),
      put(pill(0.014, 0.08, '#fff6ea', 8), { x: -0.08, y: 0.026, rz: Math.PI / 2 }),
      put(ball(0.034, '#ffd2c8', 10), { x: 0.045, y: 0.045, s: [1, 0.3, 1] }),
    ),
  'fry(chop-pork)': () =>
    fuse(
      put(ball(0.09, '#e2a143', 14), { y: 0.026, s: [1.1, 0.36, 0.85] }),
      scatter(12, 12, 0.085, (i) =>
        put(ball(0.016, i % 2 ? '#f0ba62' : '#c98531', 6), { y: 0.045, s: [1, 0.6, 1] }),
      ),
    ),
  fish: (k) => k.item('item_fish_raw'),
  'fish+': (k) =>
    fuse(k.item('item_fish_cut'), put(k.item('item_fish_cut'), { x: 0.01, y: 0.012, z: 0.07, ry: 0.4 })),
  'grill(fish+)': (k) => put(k.item('item_fish_cooked'), { s: 1.25 }),

  // ── 青菜 ──
  'greens+': () => mound(['#6cb65c', '#8fce78', '#e4f2c4'], 21, 12),
  'stirfry(greens+)': () => mound(['#3f8a45', '#57a653', '#b9d98a'], 22, 16),
  cabbage: () =>
    fuse(
      put(ball(0.088, '#b7dc8c', 16), { y: 0.08, s: [1.05, 0.9, 1.05] }),
      ...[0, 1, 2, 3, 4].map((i) =>
        put(ball(0.055, i % 2 ? '#cdeaa6' : '#a4cf78', 10), {
          x: Math.sin(i * 1.26) * 0.06,
          y: 0.065,
          z: Math.cos(i * 1.26) * 0.06,
          ry: i * 1.26,
          s: [1.15, 1.1, 0.55],
        }),
      ),
      put(ball(0.03, '#e9f7cf', 8), { y: 0.15, s: [1, 0.5, 1] }),
    ),
  'cabbage+': () => mound(['#cdeaa6', '#e9f7cf', '#a4cf78'], 23, 14),
  'stirfry(cabbage+)': () =>
    fuse(
      mound(['#d3dc82', '#ebe9a8', '#b2c665'], 24, 15),
      scatter(4, 25, 0.06, () => put(box(0.03, 0.008, 0.01, 0.004, '#ef6a52', false), { y: 0.055 })),
    ),
  lettuce: (k) => k.item('item_lettuce_raw'),
  'lettuce+': (k) => k.item('item_lettuce_cut'),

  // ── 早餐 ──
  toast: () =>
    fuse(
      slab(0.15, 0.034, 0.15, '#d9a062', 0.016),
      put(box(0.13, 0.012, 0.13, 0.006, '#fff2d6'), { y: 0.031 }),
    ),
  'grill(toast)': () =>
    fuse(
      slab(0.15, 0.036, 0.15, '#a8652c', 0.016),
      put(box(0.13, 0.012, 0.13, 0.006, '#e9ad57'), { y: 0.033 }),
      put(box(0.045, 0.02, 0.045, 0.008, '#ffe38a'), { x: 0.01, y: 0.046, ry: 0.5 }),
    ),
  'radish-cake': () => slab(0.17, 0.085, 0.12, '#fdf5e6', 0.016),
  'radish-cake+': () =>
    fuse(
      ...[-1, 0, 1].map((i) =>
        put(box(0.05, 0.028, 0.12, 0.01, '#fdf5e6'), { x: i * 0.058, y: 0.016, rz: i * 0.12 }),
      ),
    ),
  'grill(radish-cake+)': () =>
    fuse(
      ...[-1, 0, 1].map((i) =>
        fuse(
          put(box(0.05, 0.03, 0.12, 0.01, '#f0dcae'), { x: i * 0.058, y: 0.016 }),
          put(box(0.036, 0.008, 0.1, 0.004, '#cd8a3c', false), { x: i * 0.058, y: 0.031 }),
        ),
      ),
    ),
  wrap: () =>
    fuse(
      disc(0.115, 0.012, '#fff1cf', 0.005, 0.115, 24),
      scatter(7, 31, 0.09, () => put(disc(0.012, 0.003, '#f1d9a4', 0.001, 0.012, 8), { y: 0.0115 })),
    ),
  'grill(wrap)': () =>
    fuse(
      disc(0.112, 0.014, '#f0c274', 0.006, 0.112, 24),
      scatter(10, 32, 0.09, () => put(disc(0.014, 0.003, '#c98433', 0.001, 0.014, 8), { y: 0.0135 })),
    ),
  cup: () => teaCup(null),
  'pour(cup)': () => teaCup('#c98f5f'),
  bun: () =>
    fuse(
      put(disc(0.085, 0.035, '#e9ad57', 0.014), { x: -0.03, z: 0.03 }),
      put(ball(0.086, '#dd9540', 16), { x: 0.035, y: 0.026, z: -0.035, s: [1, 0.72, 1] }),
      scatter(7, 41, 0.05, () =>
        put(ball(0.007, '#fff2d6', 5), { x: 0.035, y: 0.082, z: -0.035, s: [1, 0.6, 1.5] }),
      ),
    ),

  // ── 自助餐 ──
  'braised-egg': () =>
    fuse(
      ...[-0.045, 0.045].map((x) =>
        put(ball(0.045, EGG, 12), { x, y: 0.045, z: x * 0.5, s: [0.95, 1.05, 0.95] }),
      ),
    ),
  'boil(braised-egg)': () =>
    fuse(
      put(eggHalf('#b5713f', '#f7b843'), { x: -0.045, z: 0.02, ry: 0.4 }),
      put(eggHalf('#b5713f', '#f7b843'), { x: 0.045, z: -0.02, ry: -0.3 }),
      put(ball(0.038, '#9c5c31', 12), { x: 0.02, y: 0.034, z: 0.065, s: [1, 0.95, 1.1] }),
    ),
  tofu: () => slab(0.14, 0.08, 0.12, TOFU, 0.012),
  'tofu+': () => cubes(6, 0.052, [TOFU, '#fbecc9'], 13),
  'stirfry(tofu+)': () =>
    fuse(disc(0.082, 0.01, '#8a4526', 0.004), cubes(6, 0.05, ['#d78a49', '#c4733a'], 14, 0.062)),

  // ── 巷口小館新菜單（1-4） ──
  wonton: () =>
    scatter(5, 51, 0.068, (i) =>
      fuse(
        put(ball(0.038, '#fff7e8', 12), { y: 0.026, s: [1.18, 0.72, 0.9] }),
        put(ball(0.022, '#f2a89c', 8), { y: 0.024, s: [1.0, 0.55, 0.78] }),
        put(box(0.048, 0.012, 0.018, 0.005, i % 2 ? '#fff0d6' : '#fffaf0', false), { y: 0.045, ry: 0.4 }),
      ),
    ),
  'boil(wonton)': () =>
    fuse(
      disc(0.086, 0.012, '#f2d996', 0.004),
      scatter(5, 52, 0.058, () =>
        fuse(
          put(ball(0.036, '#fff8eb', 12), { y: 0.026, s: [1.18, 0.68, 0.88] }),
          put(ball(0.02, '#e69386', 8), { y: 0.022, s: [1, 0.5, 0.75] }),
        ),
      ),
      scatter(5, 53, 0.062, () => put(ring(0.011, 0.004, '#5fa954', 8), { y: 0.02 })),
    ),
  'braised-pork': () =>
    fuse(
      slab(0.16, 0.048, 0.13, '#8f4d2d', 0.02),
      cubes(6, 0.036, ['#9e5936', '#7a3d22', '#b97852'], 54, 0.055),
    ),
  'boil(braised-pork)': () =>
    fuse(
      disc(0.078, 0.012, '#5c2d17', 0.004),
      cubes(10, 0.034, ['#7a3b1d', '#944d28', '#b56e3e', '#612d16'], 55, 0.062),
    ),
  'winter-melon-tea': () =>
    fuse(
      disc(0.052, 0.16, '#c87b22', 0.012, 0.066, 18),
      put(ring(0.065, 0.007, '#fff4dc', 18), { y: 0.16 }),
      put(disc(0.061, 0.016, '#f6be58', 0.006, 0.058, 18), { y: 0.155 }),
      scatter(3, 56, 0.028, () => put(box(0.022, 0.016, 0.022, 0.004, '#fff8ea', false), { y: 0.166 })),
      put(disc(0.066, 0.042, '#8a5414', 0.008, 0.067, 18), { y: 0.05 }),
      put(pill(0.0085, 0.125, '#f4b63f', 8), { x: 0.014, y: 0.215, rz: -0.18 }),
    ),
  // ── 早安早餐店新菜單（2-5） ──
  'pork-floss': () => mound(['#c88438', '#dfa24f', '#ad6b28'], 61, 14),
  'crepe-skin': () => put(disc(0.095, 0.014, '#f6eac5', 0.006, 0.095, 18), { y: 0.008 }),
  'grill(crepe-skin)': () =>
    fuse(
      put(disc(0.096, 0.016, '#e6be6c', 0.006, 0.096, 18), { y: 0.008 }),
      scatter(4, 62, 0.05, () => put(ball(0.018, '#b57b33', 8), { y: 0.016, s: [1.3, 0.25, 0.9] })),
    ),
  'rice~': () =>
    fuse(
      put(ball(0.088, '#fffdf5', 14), { y: 0.052, s: [1.05, 0.72, 0.92] }),
      put(box(0.11, 0.085, 0.082, 0.014, '#2d4531'), { y: 0.046, z: 0.015 }),
    ),
  'soy-milk': () =>
    fuse(
      disc(0.052, 0.155, '#f7f0dc', 0.012, 0.064, 18),
      put(ring(0.064, 0.008, '#d4c39e', 18), { y: 0.155 }),
      put(disc(0.058, 0.012, '#fffaf0', 0.004, 0.058, 18), { y: 0.152 }),
      put(pill(0.008, 0.11, '#5ca87a', 8), { x: 0.013, y: 0.2, rz: -0.18 }),
    ),
  'black-tea': () =>
    fuse(
      disc(0.052, 0.155, '#a84222', 0.012, 0.064, 18),
      put(ring(0.064, 0.008, '#fff1dc', 18), { y: 0.155 }),
      put(disc(0.058, 0.014, '#702711', 0.005, 0.058, 18), { y: 0.152 }),
      put(pill(0.008, 0.11, '#f4b63f', 8), { x: 0.013, y: 0.2, rz: -0.18 }),
    ),
};

const cache = new WeakMap<Kit, Map<string, Shape>>();
function memo(kit: Kit, key: string, make: () => Shape): Shape {
  let all = cache.get(kit);
  if (!all) {
    all = new Map();
    cache.set(kit, all);
  }
  let shape = all.get(key);
  if (!shape) {
    shape = make();
    all.set(key, shape);
  }
  return shape;
}

export function foodShape(kit: Kit, part: Part): Shape {
  return memo(kit, part, () => {
    // 倉庫搬出的補貨箱：和補貨檯、冷藏櫃上的是同一個模型
    if (part.startsWith('box:')) return restockShape(part.slice(4));
    const own = kit.food(part);
    // 切好的豆腐只出現在皮蛋豆腐：補上皮蛋
    if (part === 'tofu+') return fuse(own ?? FOOD[part]!(kit), centuryEggTopping());
    if (own) return own;
    const build = FOOD[part];
    if (build) return build(kit);
    // 新食材還沒有模型：先用同一種食材的生料或一顆球頂著，不讓畫面壞掉
    const { item } = parsePart(part);
    return kit.food(item) ?? FOOD[item]?.(kit) ?? put(ball(0.07, '#d9c3a5'), { y: 0.07 });
  });
}

// ───────── 容器 ─────────
export type Ware = Container;

/** 全遊戲只有一款盤子：扁平、一圈比舊版稍寬的咖啡色盤邊，和藍邊深口的碗分得出來（問題 101） */
const PLATE_RIM = '#93633e';
const plateModel = (body: string, rim: string, under: string): Shape =>
  fuse(
    lathe(
      [
        [0, 0.011],
        [0.108, 0.011],
        [0.163, 0.029],
      ],
      under,
    ),
    lathe(
      [
        [0.163, 0.029],
        [0.169, 0.034],
        [0.163, 0.038],
        [0.149, 0.033],
      ],
      rim,
    ),
    lathe(
      [
        [0.149, 0.033],
        [0.118, 0.0165],
        [0.11, 0.0145],
        [0, 0.0145],
      ],
      body,
    ),
  );
const plainPlate = (kit: Kit): Shape => put(plateModel('#fff4e2', PLATE_RIM, '#ecdcc0'), { s: kit.plate });

/** 空碗內側壓深一點，俯看看得出是凹下去的深口（問題 101） */
function hollow(bowl: Shape): Shape {
  const c = bowl.c.slice();
  const shade = rgb('#b9cbdc');
  for (let at = 0; at < c.length; at += 3) {
    const [x, y, z] = [bowl.p[at]!, bowl.p[at + 1]!, bowl.p[at + 2]!];
    const inward = bowl.n[at]! * x + bowl.n[at + 2]! * z < -0.2 * Math.hypot(x, z);
    const floor = bowl.n[at + 1]! > 0.8 && y < 0.06;
    if ((inward || floor) && c[at + 1]! > 0.6) c.set(shade, at);
  }
  return { ...bowl, c };
}

/** 用過的容器整個變灰褐，只有藍邊（碗）換成灰藍，看得出原本是什麼 */
function soiled(ware: Shape, body: string, blue: string): Shape {
  const c = ware.c.slice();
  const [dull, rim] = [rgb(body), rgb(blue)];
  for (let at = 0; at < c.length; at += 3) {
    const bluish = c[at + 2]! > c[at]! * 2;
    c.set(bluish ? rim : dull, at);
  }
  return { ...ware, c };
}
/** 鋪在最底下的料 */
const BASE = ['boil(tomato+)', 'boil(noodle)', 'rice', 'grill(wrap)'];

function burger(kit: Kit, parts: readonly Part[]): Shape {
  const layers: Shape[] = [disc(0.092, 0.035, '#e9ad57', 0.014)];
  let y = 0.035;
  for (const p of ['grill(pork)', 'lettuce+']) {
    if (!parts.includes(p)) continue;
    const s = p === 'lettuce+' ? 1.05 : 1;
    layers.push(put(foodShape(kit, p), { y, s }));
    y += p === 'lettuce+' ? 0.022 : 0.032;
  }
  layers.push(
    put(ball(0.094, '#dd9540', 16), { y: y + 0.005, s: [1, 0.68, 1] }),
    scatter(8, 41, 0.055, () => put(ball(0.008, '#fff2d6', 5), { y: y + 0.062, s: [1, 0.6, 1.5] })),
  );
  return fuse(...layers);
}

/** 把料排在底座上：一份放中間，多份分開放 */
function spread(kit: Kit, parts: readonly Part[], y: number, far: number, size: number): Shape {
  const base = parts.filter((p) => BASE.includes(p));
  const rest = parts.filter((p) => !BASE.includes(p));
  const low = base.map((p) => put(foodShape(kit, p), { y, s: 1.05 }));
  const lift = y + (base.length > 0 ? 0.014 : 0);
  return fuse(
    ...low,
    ...rest.map((p, k) => {
      if (rest.length === 1) return put(foodShape(kit, p), { y: lift });
      const t = (k / rest.length) * Math.PI * 2 - Math.PI / 2;
      return put(foodShape(kit, p), { x: Math.cos(t) * far, y: lift, z: Math.sin(t) * far, s: size });
    }),
  );
}

/** 盤子的平底離桌面多高：一份料放在平底上，幾份分開放會靠近盤邊，墊高一點才不會陷進去 */
const PLATE = 0.0165;
const onPlate = (kit: Kit, parts: readonly Part[]): number =>
  parts.length > 1 ? 0.02 : (kit.foodLift(parts[0] ?? '') ?? PLATE);

/** 乾麵：麵條彎曲交錯、鋪成一個扁扁的小丘，沒有湯；拌上蔥就變醬色。不能像一塊蛋糕（問題 101） */
function dryNoodles(parts: readonly Part[], y: number): Shape {
  const r = dice(71);
  const dressed = parts.includes('scallion+');
  const colors = dressed
    ? ['#c98d48', '#dfae66', '#ad7034', '#e9c27c']
    : ['#f1d288', '#f8e1a0', '#e8c26e', '#f4d995'];
  /** 小丘的高度：中間高、往邊上塌 */
  const dome = (x: number, z: number) => Math.max(0, 1 - (x * x + z * z) / 0.16 ** 2);
  /** 邊緣不是正圓 */
  const edge = (x: number, z: number) => {
    const t = Math.atan2(z, x);
    return 0.142 * (1 + 0.1 * Math.sin(3 * t + 1) + 0.07 * Math.sin(5 * t));
  };
  const strands = Array.from({ length: 27 }, (_, k) => {
    const from = r() * Math.PI * 2;
    let x = Math.cos(from) * Math.sqrt(r()) * 0.11;
    let z = Math.sin(from) * Math.sqrt(r()) * 0.11;
    let heading = r() * Math.PI * 2;
    const bend = (r() < 0.5 ? -1 : 1) * (0.16 + r() * 0.24);
    const points = Array.from({ length: 14 }, (_, i): [number, number, number] => {
      heading += bend + Math.sin(i * 0.9 + k) * 0.22;
      x += Math.cos(heading) * 0.0205;
      z += Math.sin(heading) * 0.0205;
      const far = Math.hypot(x, z) / edge(x, z);
      if (far > 1) {
        heading = Math.atan2(-z, -x) + (r() - 0.5);
        x /= far;
        z /= far;
      }
      return [x, 0.009 + (k / 27) * 0.06 * dome(x, z) + Math.sin(i * 0.8 + k * 2) * 0.004, z];
    });
    return tube(points, 0.0085, colors[k % colors.length]!, 4);
  });
  // 幾根鬆開、垂到盤子上
  const loose = [0.4, 2.3, 3.9, 5.4].map((t, k) =>
    tube(
      Array.from({ length: 10 }, (_, i): [number, number, number] => {
        const far = 0.095 + i * 0.0065;
        const turn = t + Math.sin(i * 0.7 + k) * 0.28;
        return [Math.cos(turn) * far, 0.007 + Math.max(0, 4 - i) * 0.005, Math.sin(turn) * far];
      }),
      0.0085,
      colors[(k + 1) % colors.length]!,
      4,
    ),
  );
  const seasoning = dressed
    ? [
        // 麵上沾的醬渣，小、不規則
        scatter(7, 74, 0.1, (k) =>
          put(box(0.018, 0.009, 0.012 + (k % 3) * 0.004, 0.004, '#6d3212', false), {
            y: 0.018 + 0.056 * (1 - (k + 0.4) / 7),
          }),
        ),
        // 蔥花切小、撒開
        scatter(11, 72, 0.115, (k) =>
          put(ring(0.0085, 0.0042, k % 3 ? '#4f9f43' : '#a9d97e', 5), {
            y: 0.03 + 0.056 * (1 - (k + 0.4) / 11),
            rx: (r() - 0.5) * 1.2,
          }),
        ),
      ]
    : [];
  // 牛肉麵的食譜也是盤裝：麵上擺幾塊牛肉
  const beef = parts.includes('boil(beef+)')
    ? scatter(6, 75, 0.085, () =>
        put(box(0.066, 0.038, 0.048, 0.012, '#8a3f24', false), { y: 0.085, rz: (r() - 0.5) * 0.4 }),
      )
    : EMPTY;
  return put(fuse(...strands, ...loose, ...seasoning, beef), { y });
}

/** 碗裡的餛飩湯：三顆大的浮在湯面上，中間看得到湯，幾粒蔥花（問題 101） */
function wontonBowl(parts: readonly Part[], y: number): Shape {
  const pieces = [0, 1, 2].map((k) => {
    const t = (k / 3) * Math.PI * 2 + 0.5;
    return put(
      fuse(
        put(ball(0.043, '#fffaf0', 14), { s: [1.1, 0.82, 1] }),
        put(ball(0.022, '#eea394', 10), { y: 0.026, s: [1, 0.5, 0.9] }),
        ...[-1, 1].map((side) =>
          put(box(0.05, 0.012, 0.052, 0.005, '#fbe9c4', false), {
            x: side * 0.046,
            y: 0.004,
            rz: side * 0.5,
          }),
        ),
      ),
      { x: Math.cos(t) * 0.058, y: y + 0.012, z: Math.sin(t) * 0.058, ry: -t + Math.PI / 2 },
    );
  });
  const scallion = parts.includes('scallion+')
    ? [scatter(6, 73, 0.04, () => put(ring(0.012, 0.005, '#4f9f43', 8), { y: y + 0.01 }))]
    : [];
  return fuse(...pieces, ...scallion);
}

/** 客人正在吃飯時，食物縮放的下限（不能縮到像一塊污漬） */
export const MIN_EAT_FOOD_SCALE = 0.45;

/**
 * 客人正在吃飯時，食物要縮成原本的幾倍（盤子不縮）。
 * 最小停在 0.45 倍；時間到（eat <= tick）直接回 0 換成髒盤。
 * 依伺服器絕對 tick 計算，重連後會看到完全一樣的大小。
 */
export function eatFoodScale(
  eat: number | undefined,
  tick: number,
  totalTicks: number = RULES.eatTicks,
): number {
  if (eat === undefined) return 1;
  const left = Math.max(0, Math.min(1, (eat - tick) / Math.max(1, totalTicks)));
  return left <= 0 ? 0 : MIN_EAT_FOOD_SCALE + (1 - MIN_EAT_FOOD_SCALE) * left;
}

function bowlParts(kit: Kit, parts: readonly Part[]): { base: Shape; food: Shape } {
  const base = parts.filter((p) => BASE.includes(p));
  const top = parts.filter((p) => !BASE.includes(p));
  // 碗寬度約為盤子 (0.406m) 的 0.80 倍（0.267 × 1.22 = 0.326m，符合規格 0.75–0.85）
  const cup = hollow(put(kit.item('ware_ricebowl'), { s: 1.22 }));
  const beef = parts.includes('boil(beef+)');
  const hasSoup = parts.includes('boil(noodle)') || parts.includes('boil(wonton)');
  const lift = parts.includes('rice') ? 0.148 : 0.105;
  const soupY = 0.102;
  const soupR = 0.128;
  const wonton = parts.includes('boil(wonton)');
  const broth = beef ? '#a8552f' : wonton ? '#dd9f45' : '#f3d08f';
  const soup = hasSoup ? put(disc(soupR, 0.01, broth, 0.004), { y: soupY }) : EMPTY;
  if (wonton) return { base: cup, food: fuse(soup, wontonBowl(parts, soupY + 0.008)) };
  const food = fuse(
    soup,
    ...base.map((p) =>
      put(foodShape(kit, p), p === 'rice' ? { y: 0.032, s: 0.9 } : { y: soupY + 0.008, s: 1.35 }),
    ),
    ...top.map((p, k) => {
      const t = (k / Math.max(1, top.length)) * Math.PI * 2 + 0.6;
      const isBraised = p === 'boil(braised-pork)';
      const far = isBraised ? 0 : top.length === 1 && !beef ? 0.015 : 0.042;
      return put(foodShape(kit, p), {
        x: Math.cos(t) * far,
        y: lift,
        z: Math.sin(t) * far,
        s: isBraised ? 1.15 : 0.78,
      });
    }),
  );
  return { base: cup, food };
}

/** 外帶防油紙／紙盒放大倍率：對齊盤子寬度（0.4056m 的 ~0.96 倍），避免紙盒與食材在俯看時顯得太小（問題 72 補充） */
export const BAG_BOX_SCALE = 1.22;
/** 自助餐鐵盤放大倍率：對齊盤子寬度（0.4056m 的 ~0.99 倍），食材同步放大 */
export const PAN_SCALE = 1.08;

function wareParts(kit: Kit, ware: Ware, parts: readonly Part[]): { base: Shape; food: Shape } {
  // 食譜寫什麼容器就畫什麼容器：不因為裝了某些料就把盤子換成碗（問題 101）
  if (ware === 'bowl') return bowlParts(kit, parts);
  if (ware === 'plate') {
    const base = plainPlate(kit);
    if (parts.length === 0) return { base, food: EMPTY };
    const food = parts.includes('boil(noodle)')
      ? dryNoodles(parts, PLATE)
      : spread(kit, parts, onPlate(kit, parts), 0.062, 0.75);
    return { base, food };
  }
  if (ware === 'bag' || ware === 'box') {
    // 攤開的防油紙，俯看才看得到裡面包了什麼；box 深化 Z 包住 0.33m 披薩，bag 保持俐落不超出圓桌
    const depth = ware === 'box' ? 0.275 : 0.24;
    const innerDepth = ware === 'box' ? 0.235 : 0.2;
    const paper = put(
      fuse(
        put(box(0.295, 0.014, depth, 0.006, '#e6c793'), { y: 0.008 }),
        put(box(0.255, 0.008, innerDepth, 0.004, '#fff4dc'), { y: 0.016 }),
        ...[-1, 1].map((side) =>
          put(box(0.022, 0.05, depth, 0.009, '#d8b278'), { x: side * 0.146, y: 0.028, rz: side * -0.35 }),
        ),
      ),
      { s: BAG_BOX_SCALE },
    );
    const hasPizza = parts.some((p) => p.startsWith('bake('));
    const rawFood =
      parts.length === 0
        ? EMPTY
        : parts.includes('bun')
          ? put(burger(kit, parts), { y: 0.02 })
          : spread(kit, parts, 0.021, 0.062, 0.8);
    // 披薩直徑已 0.33m、蛋餅與飯糰等雙料包盤約 0.27m，各縮放到不突出紙盒／防油紙
    const food = rawFood === EMPTY ? EMPTY : put(rawFood, { s: hasPizza ? 1 : 1.06 });
    return { base: paper, food };
  }
  const steel = '#c9d3d6';
  const tray = put(
    fuse(
      put(box(0.36, 0.016, 0.26, 0.007, '#aebbc0'), { y: 0.01 }),
      ...[-1, 1].map((s) => put(box(0.36, 0.05, 0.02, 0.009, steel), { y: 0.03, z: s * 0.125 })),
      ...[-1, 1].map((s) => put(box(0.02, 0.05, 0.26, 0.009, steel), { x: s * 0.175, y: 0.03 })),
    ),
    { s: PAN_SCALE },
  );
  // 自助餐是一整盤同一道菜，左右各鋪一堆才有份量
  const food =
    parts.length === 0
      ? EMPTY
      : put(
          fuse(
            ...[-0.08, 0.08].map((x, k) =>
              put(spread(kit, parts, 0, 0.05, 0.8), { x, y: 0.018, ry: k * 2.4, s: 0.98 }),
            ),
          ),
          { s: PAN_SCALE },
        );
  return { base: tray, food };
}

/** 只有容器（盤子、碗、紙盒、餐盤），給「在吃」狀態保持容器原大小 */
export function dishBaseShape(kit: Kit, ware: Ware | null, parts: readonly Part[]): Shape {
  if (!ware) return EMPTY;
  const tag = ware === 'bowl' ? 'food-bowl' : ware;
  return memo(kit, `base:${tag}`, () => wareParts(kit, ware, parts).base);
}

/** 只有食物部分（不含容器），給「在吃」狀態隨時間縮小 */
export function dishFoodShape(kit: Kit, ware: Ware | null, parts: readonly Part[]): Shape {
  if (!ware) return parts[0] ? foodShape(kit, parts[0]) : EMPTY;
  if (parts.length === 0) return EMPTY;
  return memo(kit, `food:${ware}[${parts.join()}]`, () => wareParts(kit, ware, parts).food);
}

export function wareShape(kit: Kit, ware: Ware, parts: readonly Part[]): Shape {
  return memo(kit, `${ware}[${parts.join()}]`, () => {
    const { base, food } = wareParts(kit, ware, parts);
    return food === EMPTY ? base : fuse(base, food);
  });
}

/** 用過的容器，疊 n 個。盤子 3 個以上改用 foods-lite.glb 做好的 ware_plates_dirty */
export function dirtyShape(kit: Kit, ware: Ware, n: number): Shape {
  const count = Math.min(6, Math.max(1, n));
  if (ware === 'plate' && count >= 3) {
    return memo(kit, 'plate:dirty3+', () => put(kit.item('ware_plates_dirty'), { s: kit.plate }));
  }
  const y = ware === 'plate' ? PLATE : 0.034;
  return memo(kit, `${ware}:dirty${count}`, () => {
    if (ware === 'bowl') {
      // 髒碗留著藍邊，髒盤留著咖啡邊：髒了也分得出是哪一種（問題 101）
      const soiledBowl = soiled(wareShape(kit, 'bowl', []), '#8c7a66', '#4d6884');
      const stain = fuse(
        put(disc(0.11, 0.012, '#693c22', 0.004, 0.11, 16), { y: 0.095 }),
        put(ball(0.02, '#4f7e38', 8), { x: 0.04, y: 0.106, z: -0.025, s: [1.3, 0.45, 0.8] }),
        put(ball(0.018, '#c6934d', 8), { x: -0.045, y: 0.106, z: 0.032, s: [1.1, 0.45, 1.0] }),
      );
      const one = fuse(soiledBowl, stain);
      return fuse(
        ...Array.from({ length: count }, (_, k) =>
          put(one, { x: k * 0.018, y: k * 0.048, z: k * -0.012, ry: k * 0.8 }),
        ),
      );
    }
    // 1、2 個髒盤：盤身改灰褐色、醬汁抹開蓋住約六成盤面、再加明顯碎屑，與乾淨白盤一眼分得出來
    if (ware === 'plate') {
      const soiledPlate = put(plateModel('#a6927a', PLATE_RIM, '#8a7862'), { s: kit.plate });
      const stain = fuse(
        // 醬汁分成幾灘、抹在不同地方，中間露得出扁平的盤面（才不像一個碗）
        put(ball(0.072, '#5a3018', 12), { x: 0.05, y: y + 0.002, z: 0.034, s: [1.25, 0.09, 0.9] }),
        put(ball(0.052, '#7c3d1e', 10), { x: -0.068, y: y + 0.003, z: 0.046, s: [1.1, 0.09, 0.9] }),
        put(ball(0.044, '#9e4124', 10), { x: 0.054, y: y + 0.004, z: -0.064, s: [1.2, 0.09, 0.8] }),
        put(ball(0.036, '#3f2111', 8), { x: -0.052, y: y + 0.004, z: -0.05, s: [1.3, 0.09, 0.7] }),
        // 碎屑（金黃炸屑、菜葉碎片、深色殘渣）
        put(ball(0.021, '#c6934d', 8), { x: -0.088, y: y + 0.011, z: -0.042, s: [1.2, 0.52, 0.9] }),
        put(ball(0.017, '#4f7e38', 8), { x: 0.086, y: y + 0.011, z: 0.048, s: [1.3, 0.45, 0.85] }),
        put(ball(0.018, '#3d2314', 8), { x: -0.012, y: y + 0.012, z: 0.086, s: [1.15, 0.5, 1.0] }),
        put(ball(0.015, '#d6c49e', 8), { x: 0.072, y: y + 0.012, z: -0.082, s: [1.1, 0.55, 0.95] }),
        put(ball(0.016, '#b47b3a', 8), { x: -0.056, y: y + 0.012, z: 0.068, s: [1.05, 0.5, 1.15] }),
        put(ball(0.014, '#689949', 8), { x: 0.024, y: y + 0.013, z: -0.068, s: [1.25, 0.45, 0.8] }),
      );
      const one = fuse(soiledPlate, stain);
      return fuse(
        ...Array.from({ length: count }, (_, k) =>
          put(one, { x: k * 0.02, y: k * 0.036, z: k * -0.012, ry: k * 0.85 }),
        ),
      );
    }
    const stain = fuse(
      put(ball(0.05, '#9c6238', 10), { x: 0.02, y, z: 0.01, s: [1.1, 0.12, 0.8] }),
      put(ball(0.022, '#7dbb6f', 8), { x: -0.05, y: y + 0.002, z: -0.03, s: [1, 0.25, 1] }),
    );
    const one = fuse(wareShape(kit, ware, []), stain);
    return fuse(
      ...Array.from({ length: count }, (_, k) => put(one, { x: (k % 2) * 0.012, y: k * 0.03, ry: k * 0.7 })),
    );
  });
}

/** 疊好的乾淨容器 */
export function stackShape(kit: Kit, ware: Ware, n: number): Shape {
  const count = Math.min(8, n);
  if (count <= 0) return EMPTY;
  // 間距要露得出每一個的邊：碗露出藍邊和碗身，盤子一層紅邊一層盤底
  const step = ware === 'bowl' ? 0.058 : ware === 'pan' ? 0.03 : ware === 'plate' ? 0.034 : 0.026;
  return memo(kit, `${ware}:stack${count}`, () =>
    fuse(...Array.from({ length: count }, (_, k) => put(wareShape(kit, ware, []), { y: k * step }))),
  );
}

/** 一次搬運的托盤餐點（2-5 備餐檯 N → 攤位架 J，最多 3 份） */
function bundleShape(kit: Kit, items: readonly string[]): Shape {
  const tray = put(box(0.42, 0.035, 0.34, 0.02, '#b97b3f'), { y: 0.018 });
  const rim = put(box(0.38, 0.015, 0.3, 0.01, '#f3d49b'), { y: 0.032 });
  const shown = items.slice(0, 3);
  const pos: readonly [number, number][] =
    shown.length === 1
      ? [[0, 0]]
      : shown.length === 2
        ? [
            [-0.1, 0],
            [0.1, 0],
          ]
        : [
            [-0.11, -0.04],
            [0.11, -0.04],
            [0, 0.07],
          ];
  const mini = shown.map((id, i) => {
    const [x, z] = pos[i]!;
    const shape =
      id === 'soy-milk'
        ? foodShape(kit, 'soy-milk')
        : put(box(0.14, 0.13, 0.11, 0.018, id === 'rice-ball' ? '#f6e7c8' : '#e3c08f'), { y: 0.065 });
    return put(shape, { x, y: 0.04, z, s: 0.85 });
  });
  return fuse(tray, rim, ...mini);
}

export function itemShape(kit: Kit, ware: Ware, item: Item): Shape {
  if (item.t === 'food') return foodShape(kit, item.p);
  if (item.t === 'bundle') return bundleShape(kit, item.r);
  const actual: Ware =
    item.k === 'bowl' || (item.d !== undefined && item.db === item.d && item.d > 0) ? 'bowl' : ware;
  if (item.d) return dirtyShape(kit, actual, item.d);
  return item.n ? stackShape(kit, actual, Math.min(item.n, 5)) : wareShape(kit, actual, item.c);
}

/** 完成的一道菜，給訂單圖示用 */
export function dishShape(kit: Kit, ware: Ware | null, parts: readonly Part[]): Shape {
  if (ware) return wareShape(kit, ware, parts);
  return parts[0] ? foodShape(kit, parts[0]) : EMPTY;
}

/**
 * 沾粉盆（問題 23）：寬口盆裝麵包粉，上面擱著沾好的雞腿和蝦。
 * 全是現有模型組的；廚房裡、食譜列的「沾粉」小圖、關卡縮圖都用這一個。
 */
export function breadingShape(kit: Kit): Shape {
  return fuse(
    put(recolor(kit.item('ware_bowl'), '#5f93ad'), { s: [2.9, 2.3, 2.9] }),
    put(recolor(kit.item('ware_soupfill'), '#f4d690'), { y: 0.19, s: [2.85, 3, 2.85] }),
    put(kit.item('item_drumstick_breaded'), { x: -0.06, y: 0.205, z: -0.06, ry: 0.6, s: 1.15 }),
    put(kit.item('item_shrimp_breaded'), { x: 0.07, y: 0.215, z: 0.07, ry: -0.5, s: 1.15 }),
  );
}
