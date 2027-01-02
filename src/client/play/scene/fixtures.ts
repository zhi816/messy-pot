/**
 * 看得出裡面裝什麼的器材：補貨箱／補貨檯／冷藏櫃、各種飲料機、食材箱（問題 81）。
 * 全部用 shape.ts 的幾何拼出來，和店面合併成一塊，不多一次繪製、不多下載檔案。
 * 手機上一格只有約 40 px：先靠大輪廓和顏色認，細節只放認得出來之後才看得到的東西。
 * 補貨箱（手上搬的、檯面上的、補貨檯上的、冷藏櫃上的）是同一個模型。
 */
import { stockPairColor } from '../model/seating.ts';
import { TOP } from '../model/view.ts';
import { dice, fuse, lathe, pill, put, rgb, type Shape } from './shape.ts';

// ───────── 省面的基本形狀 ─────────
/**
 * 倒角方塊（44 面）：六個面加十二條斜邊、八個角。法線沿用相鄰的面，看起來是圓角，
 * 面數只有 box() 的七分之一。中心在原點。
 */
export function slab(w: number, h: number, d: number, bevel: number, hex: string): Shape {
  const half = [w / 2, h / 2, d / 2] as const;
  const r = Math.min(bevel, ...half);
  const p: number[] = [];
  const n: number[] = [];
  // 每個角三個頂點，各屬一個面：index = 角 * 3 + 面的軸
  for (let corner = 0; corner < 8; corner++) {
    const s = [corner & 1 ? 1 : -1, corner & 2 ? 1 : -1, corner & 4 ? 1 : -1];
    for (let axis = 0; axis < 3; axis++) {
      for (let k = 0; k < 3; k++) {
        p.push(s[k]! * (k === axis ? half[k]! : half[k]! - r));
        n.push(k === axis ? s[k]! : 0);
      }
    }
  }
  const idx: number[] = [];
  // 凸形狀、中心在原點：面朝外就是叉積和重心同向
  const tri = (a: number, b: number, c: number) => {
    const at = (v: number, k: number) => p[v * 3 + k]!;
    const u = [0, 1, 2].map((k) => at(b, k) - at(a, k));
    const v = [0, 1, 2].map((k) => at(c, k) - at(a, k));
    const m = [u[1]! * v[2]! - u[2]! * v[1]!, u[2]! * v[0]! - u[0]! * v[2]!, u[0]! * v[1]! - u[1]! * v[0]!];
    const out = m.reduce((sum, x, k) => sum + x * (at(a, k) + at(b, k) + at(c, k)), 0);
    if (out > 0) idx.push(a, b, c);
    else idx.push(a, c, b);
  };
  const quad = (a: number, b: number, c: number, e: number) => {
    tri(a, b, c);
    tri(a, c, e);
  };
  for (let axis = 0; axis < 3; axis++) {
    const [u, v] = [(axis + 1) % 3, (axis + 2) % 3];
    for (const side of [0, 1]) {
      // 面
      const base = side << axis;
      const face = (bu: number, bv: number) => (base | (bu << u) | (bv << v)) * 3 + axis;
      quad(face(0, 0), face(1, 0), face(1, 1), face(0, 1));
    }
    // 和 axis 平行的四條邊
    for (const su of [0, 1]) {
      for (const sv of [0, 1]) {
        const c0 = (su << u) | (sv << v);
        const c1 = c0 | (1 << axis);
        quad(c0 * 3 + u, c1 * 3 + u, c1 * 3 + v, c0 * 3 + v);
      }
    }
  }
  for (let corner = 0; corner < 8; corner++) tri(corner * 3, corner * 3 + 1, corner * 3 + 2);
  const color = rgb(hex);
  const c = new Float32Array(p.length);
  for (let k = 0; k < c.length; k++) c[k] = color[k % 3]!;
  return { p: new Float32Array(p), n: new Float32Array(n), c, i: new Uint32Array(idx) };
}

/** 倒角圓柱：底面在 y=0，底不畫（都擺在東西上面） */
const can = (r: number, h: number, hex: string, sides = 12, top = r): Shape => {
  const q = Math.min(0.012, h / 3, r / 3, top / 3);
  return lathe(
    [
      [r, 0],
      [top, h - q],
      [top - q, h],
      [0, h],
    ],
    hex,
    sides,
  );
};

/**
 * 圓圈（桶箍、碗緣）：只做上半圈。鏡頭永遠從上面看，shape.ts 的 ring() 整圈面數是兩倍。
 */
const hoop = (R: number, q: number, hex: string, sides = 16): Shape =>
  lathe(
    [0, 45, 90, 135, 180].map((deg): [number, number] => {
      const t = (deg * Math.PI) / 180;
      return [R + q * Math.cos(t), q * Math.sin(t)];
    }),
    hex,
    sides,
  );

/** 長條（小黃瓜、木柄）：沿 x 軸，兩端收圓 */
const rod = (r: number, len: number, hex: string, sides = 8): Shape => {
  const h = len / 2;
  const s = lathe(
    [
      [0, -h],
      [r * 0.75, -h + r * 0.3],
      [r, -h + r],
      [r, h - r],
      [r * 0.75, h - r * 0.3],
      [0, h],
    ],
    hex,
    sides,
  );
  return put(s, { rz: -Math.PI / 2 });
};

/** 蛋形，底在 y=0 */
const egg = (r: number, hex: string, sides = 10): Shape =>
  lathe(
    [
      [0, 0],
      [r * 0.72, r * 0.28],
      [r, r * 1.05],
      [r * 0.8, r * 1.95],
      [r * 0.4, r * 2.45],
      [0, r * 2.6],
    ],
    hex,
    sides,
  );

/** 半球形的堆：飯、肉鬆 */
const mound = (r: number, h: number, hex: string, sides = 12): Shape =>
  lathe(
    [
      [r, 0],
      [r * 0.92, h * 0.45],
      [r * 0.65, h * 0.82],
      [r * 0.3, h * 0.97],
      [0, h],
    ],
    hex,
    sides,
  );

// ───────── 一箱貨 ─────────
const WOOD = '#d9a566';
const WOOD_DARK = '#9b6a42';
const STEEL = '#cdd6da';
const INK = '#3f3a39';
const CREAM = '#fbf4e4';
const BRASS = '#d9a93f';

/** 整條小黃瓜：深綠、背上一道淺綠、尾端淡黃 */
const cucumber = (len: number): Shape =>
  fuse(
    rod(0.036, len, '#35732f'),
    put(rod(0.012, len * 0.78, '#7db455', 5), { y: 0.031 }),
    put(can(0.02, 0.016, '#cfdc7a', 8, 0.014), { x: len / 2 - 0.006, rz: -Math.PI / 2 }),
  );

/** 切面朝 +y 的小黃瓜片：深綠皮、淡綠肉、籽 */
const cucumberSlice = (r: number): Shape =>
  fuse(
    can(r, 0.022, '#35732f', 10),
    put(can(r * 0.78, 0.008, '#d3e9a6', 10), { y: 0.019 }),
    put(can(r * 0.3, 0.006, '#a9ca6c', 8), { y: 0.024 }),
  );

/** 敞口木條箱（涼拌小黃瓜）：露出一整排小黃瓜 */
const cucumberCrate = (): Shape =>
  fuse(
    put(slab(0.36, 0.022, 0.26, 0.008, WOOD_DARK), { y: 0.011 }),
    ...[-1, 1].flatMap((s) => [
      put(slab(0.38, 0.042, 0.022, 0.006, WOOD), { y: 0.042, z: s * 0.13 }),
      put(slab(0.38, 0.032, 0.022, 0.006, WOOD), { y: 0.092, z: s * 0.13 }),
      put(slab(0.026, 0.13, 0.27, 0.008, WOOD_DARK), { x: s * 0.18, y: 0.066 }),
    ]),
    ...[-0.075, 0, 0.075].map((z, k) => put(cucumber(0.32), { y: 0.075, z, ry: (k - 1) * 0.05 })),
    put(cucumber(0.37), { y: 0.14, z: -0.035, ry: 0.3, rz: 0.06 }),
    put(cucumber(0.35), { x: 0.01, y: 0.15, z: 0.05, ry: -0.22, rz: -0.08 }),
    put(cucumberSlice(0.047), { x: -0.08, y: 0.175, z: 0.075, rx: 0.55 }),
    put(cucumberSlice(0.04), { x: 0.09, y: 0.182, z: 0.04, rx: 0.4, rz: -0.2 }),
  );

/** 一塊冬瓜：切面朝 +y，白肉、綠皮、中間籽 */
const winterMelon = (): Shape =>
  fuse(
    lathe(
      [
        [0, -0.075],
        [0.06, -0.066],
        [0.092, -0.035],
        [0.1, 0],
      ],
      '#4f8558',
      12,
    ),
    can(0.1, 0.012, '#4f8558', 12),
    put(can(0.086, 0.01, '#eef6df', 12), { y: 0.007 }),
    put(can(0.038, 0.008, '#d8e6b0', 10), { y: 0.013 }),
    ...[0, 1, 2, 3, 4].map((k) =>
      put(slab(0.014, 0.008, 0.008, 0.003, '#f6e7b4'), {
        x: Math.sin(k * 1.26) * 0.022,
        y: 0.022,
        z: Math.cos(k * 1.26) * 0.022,
        ry: k * 1.26,
      }),
    ),
  );

/** 茶色玻璃杯加冰塊和吸管 */
const teaCup = (liquid: string): Shape =>
  fuse(
    can(0.042, 0.11, liquid, 10, 0.052),
    put(hoop(0.052, 0.007, CREAM, 10), { y: 0.11 }),
    put(slab(0.032, 0.022, 0.032, 0.008, '#fbe7bd'), { x: -0.012, y: 0.116, ry: 0.6 }),
    put(pill(0.007, 0.09, '#f2705a', 6), { x: 0.02, y: 0.16, rz: -0.25 }),
  );

/** 冬瓜茶一箱：木托盤上一桶琥珀色的茶（有水龍頭）、切開的冬瓜、一杯茶 */
const teaCrate = (): Shape =>
  fuse(
    put(slab(0.4, 0.035, 0.28, 0.012, WOOD_DARK), { y: 0.018 }),
    put(
      fuse(
        can(0.095, 0.17, '#b86a18', 14),
        put(slab(0.022, 0.11, 0.008, 0.004, '#f0b24e'), { x: -0.04, y: 0.09, z: 0.09, ry: -0.42 }),
        put(hoop(0.096, 0.01, WOOD, 14), { y: 0.02 }),
        put(can(0.103, 0.028, CREAM, 14), { y: 0.17 }),
        put(can(0.03, 0.03, WOOD_DARK, 8), { y: 0.197 }),
        put(slab(0.03, 0.026, 0.05, 0.008, BRASS), { y: 0.05, z: 0.11 }),
        put(slab(0.016, 0.04, 0.016, 0.005, BRASS), { y: 0.077, z: 0.125 }),
      ),
      { x: -0.085, y: 0.035, z: -0.03 },
    ),
    put(winterMelon(), { x: 0.1, y: 0.1, z: -0.05, rx: 0.85, ry: -0.2 }),
    put(teaCup('#c97d22'), { x: 0.09, y: 0.035, z: 0.085 }),
  );

/** 皮蛋：深墨褐、帶一點亮斑 */
const centuryEgg = (): Shape =>
  fuse(
    egg(0.044, '#4b3a30'),
    put(slab(0.014, 0.03, 0.006, 0.003, '#8d7563'), { x: -0.014, y: 0.075, z: 0.038 }),
  );

/** 切半的皮蛋，切面朝 +y：琥珀色蛋白、墨綠溏心 */
const centuryHalf = (): Shape =>
  fuse(
    lathe(
      [
        [0, -0.04],
        [0.038, -0.03],
        [0.054, 0],
      ],
      '#4b3a30',
      10,
    ),
    put(can(0.054, 0.008, '#8f4d17', 10), { y: -0.004 }),
    put(can(0.028, 0.008, '#59662f', 8), { y: 0.002 }),
  );

/** 嫩豆腐塊 */
const tofu = (): Shape =>
  fuse(
    put(slab(0.15, 0.1, 0.17, 0.016, '#fdf8e8'), { y: 0.05 }),
    put(slab(0.006, 0.004, 0.16, 0.002, '#e3d9bc'), { x: -0.025, y: 0.1 }),
    put(slab(0.006, 0.004, 0.16, 0.002, '#e3d9bc'), { x: 0.028, y: 0.1 }),
  );

/** 皮蛋豆腐切好之後：豆腐上擺切開的皮蛋，不然成品和小圖只是一坨白的（問題 82） */
export const centuryEggTopping = (): Shape =>
  fuse(
    ...(
      [
        [-0.048, 0.022, 0.25],
        [0.05, -0.01, -0.3],
        [0.002, -0.062, 0.1],
      ] as const
    ).map(([x, z, tilt]) => put(centuryHalf(), { x, y: 0.082, z, rz: tilt, s: 0.82 })),
  );

/**
 * 補貨泡泡和份數牌上的小圖（問題 82）：只有食材、不帶白盤子，縮到 20 px 還認得出顏色和形狀。
 * 沒列在這裡的（冬瓜茶）用那道菜的小圖。
 */
const STOCK_ICONS: Readonly<Record<string, () => Shape>> = {
  // 斜躺的三根小黃瓜加兩片切面
  'cucumber-salad': () =>
    fuse(
      put(cucumber(0.3), { x: -0.06, y: 0.05, z: -0.045, ry: 0.7 }),
      put(cucumber(0.32), { x: 0.02, y: 0.05, z: 0.02, ry: 0.7 }),
      put(cucumber(0.28), { x: -0.02, y: 0.12, z: -0.015, ry: 0.7 }),
      put(cucumberSlice(0.062), { x: 0.07, y: 0.085, z: 0.095, rx: 0.75 }),
      put(cucumberSlice(0.054), { x: 0.13, y: 0.065, z: 0.03, rx: 0.65 }),
    ),
  // 和補貨箱一樣的藍邊盤：有蔥花的豆腐、切開的皮蛋、一顆整的。沒有藍邊的話白豆腐在白牌子上看不見
  'century-egg-tofu': () =>
    fuse(
      put(slab(0.32, 0.03, 0.22, 0.012, '#3f6d8c'), { y: 0.015 }),
      put(slab(0.27, 0.012, 0.17, 0.005, '#e8f1f5'), { y: 0.032 }),
      put(tofu(), { x: -0.07, y: 0.036, s: 0.95 }),
      ...[
        [-0.11, -0.035],
        [-0.06, 0.02],
        [-0.035, -0.045],
        [-0.095, 0.045],
      ].map(([x, z]) => put(slab(0.028, 0.012, 0.028, 0.004, '#5fa954'), { x: x!, y: 0.138, z: z! })),
      put(centuryHalf(), { x: 0.05, y: 0.085, z: 0.04, rx: 0.55, s: 1.15 }),
      put(centuryEgg(), { x: 0.07, y: 0.038, z: -0.055, s: 1.15 }),
      put(centuryEgg(), { x: 0.125, y: 0.038, z: 0.02, s: 1.15 }),
    ),
};

export const stockShape = (item: string): Shape | null => STOCK_ICONS[item]?.() ?? null;

/** 藍邊方盤：一塊嫩豆腐、兩顆皮蛋和切開的一顆 */
const tofuTray = (): Shape =>
  fuse(
    put(slab(0.4, 0.03, 0.28, 0.012, '#4f7f9e'), { y: 0.015 }),
    put(slab(0.36, 0.012, 0.24, 0.004, '#e8f2f4'), { y: 0.032 }),
    put(tofu(), { x: -0.085, y: 0.036, z: -0.01 }),
    put(centuryEgg(), { x: 0.055, y: 0.038, z: -0.065 }),
    put(centuryEgg(), { x: 0.135, y: 0.038, z: -0.045 }),
    put(centuryHalf(), { x: 0.09, y: 0.085, z: 0.065, rx: 0.5 }),
    ...[0, 1, 2, 3, 4, 5].map((k) =>
      put(slab(0.018, 0.012, 0.012, 0.004, '#5ca845'), {
        x: -0.12 + (k % 3) * 0.033,
        y: 0.14,
        z: -0.04 + Math.floor(k / 3) * 0.055,
        ry: k * 1.7,
      }),
    ),
  );

/** 認不得的補貨品：素面紙箱加配對色帶子 */
const carton = (item: string | undefined): Shape => {
  const { fill } = stockPairColor(item, 0);
  return fuse(
    put(slab(0.34, 0.2, 0.26, 0.022, '#c79458'), { y: 0.1 }),
    put(slab(0.35, 0.04, 0.07, 0.008, fill), { y: 0.195 }),
    put(slab(0.07, 0.205, 0.268, 0.008, fill), { y: 0.102 }),
  );
};

const RESTOCK: Readonly<Record<string, () => Shape>> = {
  'cucumber-salad': cucumberCrate,
  'winter-melon-tea': teaCrate,
  'century-egg-tofu': tofuTray,
};

/** 一箱要補的貨，底在 y=0、寬約 0.4、深約 0.29、高不超過 0.26 */
export const restockShape = (item: string | undefined): Shape => {
  const make = item === undefined ? undefined : RESTOCK[item];
  return make ? make() : carton(item);
};

// ───────── 補貨檯和冷藏櫃 ─────────
/** 倉庫補貨檯（U）：配對色的棧板，前低後高擺兩箱（和手上搬的同一個模型） */
export function supplyRack(item: string | undefined, pairIdx = 0): Shape {
  const pair = stockPairColor(item, pairIdx);
  const one = restockShape(item);
  return fuse(
    put(slab(0.71, 0.04, 0.66, 0.012, pair.edge), { y: TOP + 0.02 }),
    put(slab(0.66, 0.018, 0.61, 0.006, pair.fill), { y: TOP + 0.046 }),
    // 後排墊高的木階
    put(slab(0.5, 0.13, 0.27, 0.014, WOOD_DARK), { y: TOP + 0.12, z: -0.175 }),
    put(one, { y: TOP + 0.184, z: -0.165 }),
    put(one, { y: TOP + 0.054, z: 0.14 }),
  );
}

/** 冷藏櫃（R）：淡藍白的矮櫃、玻璃門、配對色框，櫃頂的展示盤放著同一箱貨 */
export function coolerCabinet(item: string | undefined, pairIdx = 0): Shape {
  const pair = stockPairColor(item, pairIdx);
  return fuse(
    put(slab(0.68, 0.06, 0.54, 0.014, INK), { y: 0.03, z: -0.04 }),
    put(slab(0.7, 0.52, 0.58, 0.04, '#d8ecf2'), { y: 0.32, z: -0.04 }),
    // 玻璃門：框、玻璃、斜的反光、把手
    put(slab(0.58, 0.38, 0.03, 0.01, pair.fill), { y: 0.31, z: 0.255 }),
    put(slab(0.5, 0.3, 0.02, 0.006, '#9cd0e0'), { y: 0.31, z: 0.268 }),
    put(slab(0.035, 0.24, 0.006, 0.002, '#e8f7fb'), { x: -0.14, y: 0.31, z: 0.279, rz: -0.6 }),
    put(slab(0.018, 0.2, 0.006, 0.002, '#e8f7fb'), { x: -0.08, y: 0.31, z: 0.279, rz: -0.6 }),
    put(slab(0.04, 0.2, 0.045, 0.012, STEEL), { x: 0.21, y: 0.31, z: 0.29 }),
    // 櫃頂：配對色的圍邊
    put(slab(0.72, 0.035, 0.6, 0.012, '#b9d6df'), { y: 0.59, z: -0.04 }),
    ...[-1, 1].flatMap((s) => [
      put(slab(0.72, 0.075, 0.035, 0.012, pair.fill), { y: 0.63, z: -0.04 + s * 0.283 }),
      put(slab(0.035, 0.075, 0.54, 0.012, pair.fill), { x: s * 0.343, y: 0.63, z: -0.04 }),
    ]),
    put(restockShape(item), { y: 0.6, z: -0.03, s: 1.3 }),
  );
}

// ───────── 飲料機 ─────────
/** 前面的滴水盤和接飲料的杯子 */
const dripTray = (cup: Shape): Shape =>
  fuse(
    put(slab(0.38, 0.026, 0.2, 0.008, STEEL), { y: 0.533, z: 0.2 }),
    put(slab(0.32, 0.006, 0.14, 0.002, '#8d989c'), { y: 0.548, z: 0.2 }),
    put(cup, { y: 0.55, z: 0.2 }),
  );

/** 朝前的出水龍頭，口在杯子正上方 */
const spigot = (y: number, z: number, hex: string, handle: string): Shape =>
  fuse(
    put(slab(0.06, 0.055, 0.13, 0.015, hex), { y, z: z + 0.05 }),
    put(can(0.022, 0.05, hex, 8), { y: y - 0.06, z: z + 0.1 }),
    put(slab(0.03, 0.08, 0.03, 0.01, handle), { y: y + 0.06, z: z + 0.09, rx: 0.25 }),
  );

/** 正面的招牌在背面和兩側各掛一塊：機器朝拿的人轉過去以後，鏡頭這邊一樣認得出是哪一種（問題 109） */
const aroundSigns = (sign: Shape, r: number, y: number, z: number): Shape =>
  fuse(...[Math.PI / 2, Math.PI, -Math.PI / 2].map((ry) => put(put(sign, { z: r }), { y, z, ry })));

/** 冬瓜片招牌（扁的，面數少），牌面朝 +z */
const melonSign = (): Shape =>
  put(
    fuse(
      can(0.085, 0.016, '#4f8558', 10),
      put(can(0.07, 0.006, '#eef6df', 10), { y: 0.016 }),
      put(can(0.03, 0.004, '#d8e6b0', 8), { y: 0.022 }),
    ),
    { rx: Math.PI / 2 },
  );

/** 冬瓜茶：圓的琥珀色大茶桶、木蓋、蓋上一塊冬瓜 */
const winterMelonMachine = (): Shape =>
  fuse(
    // 桶身往前收 3 公分，後緣不超出那一格
    put(
      fuse(
        put(can(0.25, 0.09, WOOD_DARK, 18), { y: 0.52, z: -0.13 }),
        put(
          lathe(
            [
              [0.21, 0],
              [0.262, 0.09],
              [0.265, 0.24],
              [0.225, 0.33],
            ],
            '#c4761a',
            18,
          ),
          { y: 0.61, z: -0.13 },
        ),
        put(slab(0.045, 0.22, 0.012, 0.005, '#f3b95a'), { x: -0.13, y: 0.77, z: 0.097, ry: -0.52 }),
        put(hoop(0.262, 0.016, WOOD, 18), { y: 0.7, z: -0.13 }),
        put(hoop(0.262, 0.016, WOOD, 18), { y: 0.86, z: -0.13 }),
        put(can(0.245, 0.045, WOOD, 18), { y: 0.93, z: -0.13 }),
        // 平放：切面朝上，機器轉到哪一邊都看得出是冬瓜（斜著放，背面只看到綠皮，像一只碗）
        put(winterMelon(), { y: 1.055, z: -0.14, s: 1.2 }),
        // 正面的冬瓜招牌和出水龍頭
        put(winterMelon(), { y: 0.83, z: 0.13, rx: Math.PI / 2, s: [0.85, 0.3, 0.85] }),
        spigot(0.67, 0.11, INK, BRASS),
        aroundSigns(melonSign(), 0.262, 0.79, -0.13),
      ),
      { z: 0.03 },
    ),
    dripTray(teaCup('#c97d22')),
  );

/** 豆漿：不鏽鋼保溫桶，開著口看得到乳白的豆漿，正面一顆黃豆莢 */
/** 黃豆莢招牌，牌面朝 +z */
const soySign = (): Shape =>
  fuse(
    put(slab(0.24, 0.19, 0.02, 0.008, CREAM), {}),
    put(rod(0.042, 0.19, '#8fbf4d'), { y: 0.015, z: 0.015, rz: 0.35 }),
    ...[-0.05, 0, 0.05].map((x) => put(egg(0.02, '#e9cf7f', 6), { x, y: -0.005 + x * 0.36, z: 0.043 })),
  );

const soyMilkMachine = (): Shape =>
  fuse(
    // 桶身往前收 3 公分，後緣不超出那一格
    put(
      fuse(
        put(can(0.26, 0.07, '#8d989c', 18), { y: 0.52, z: -0.13 }),
        put(can(0.255, 0.36, STEEL, 18), { y: 0.59, z: -0.13 }),
        put(hoop(0.255, 0.024, '#eef3f4', 18), { y: 0.95, z: -0.13 }),
        put(can(0.232, 0.008, '#f6ebcd', 18), { y: 0.95, z: -0.13 }),
        put(hoop(0.1, 0.012, '#fffaf0', 14), { x: 0.02, y: 0.958, z: -0.12 }),
        ...[
          [-0.12, -0.09],
          [-0.07, -0.02],
          [-0.13, -0.19],
        ].map(([x, z]) => put(egg(0.026, '#e6c566', 8), { x: x!, y: 0.962, z: z!, rz: 1.5 })),
        // 長柄勺
        put(pill(0.018, 0.24, WOOD_DARK, 7), { x: 0.14, y: 1.05, z: -0.2, rz: -0.55 }),
        // 黃豆莢招牌
        put(soySign(), { y: 0.8, z: 0.125 }),
        aroundSigns(soySign(), 0.255, 0.8, -0.13),
        spigot(0.66, 0.1, '#8d989c', INK),
      ),
      { z: 0.03 },
    ),
    dripTray(teaCup('#f6ecd2')),
  );

/** 一片茶葉（扁的、中間一道葉脈），葉面朝 +z */
const teaLeaf = (): Shape =>
  put(
    fuse(
      put(egg(0.04, '#3f8a3a', 8), { y: -0.052 }),
      put(slab(0.006, 0.09, 0.006, 0.002, '#a9d477'), { z: 0.04 }),
    ),
    { s: [1, 1, 0.45] },
  );

/** 茶葉招牌：奶油色圓牌上兩片葉子，牌面朝 +z */
const teaSign = (): Shape =>
  fuse(
    put(can(0.11, 0.025, CREAM, 16), { rx: Math.PI / 2 }),
    ...[-1, 1].map((s) => put(teaLeaf(), { x: s * 0.038, z: 0.015, rz: -s * 0.65 })),
  );

/** 紅茶：高的方形茶桶，深紅褐色、黑框黑蓋、正面茶葉招牌 */
const blackTeaMachine = (): Shape =>
  fuse(
    put(slab(0.46, 0.08, 0.34, 0.02, INK), { y: 0.56, z: -0.14 }),
    put(slab(0.42, 0.42, 0.3, 0.035, '#8e2f1c'), { y: 0.81, z: -0.14 }),
    ...[-1, 1].map((s) => put(slab(0.035, 0.44, 0.035, 0.01, INK), { x: s * 0.205, y: 0.81, z: 0.008 })),
    put(slab(0.47, 0.06, 0.35, 0.018, INK), { y: 1.045, z: -0.14 }),
    put(can(0.135, 0.02, CREAM, 16), { y: 1.072, z: -0.14 }),
    ...[-1, 1].map((s) =>
      put(teaLeaf(), { x: s * 0.048, y: 1.098, z: -0.14, rx: -Math.PI / 2, rz: -s * 0.65, s: 1.25 }),
    ),
    // 茶葉招牌
    put(teaSign(), { y: 0.87, z: 0.005 }),
    put(teaSign(), { y: 0.87, z: -0.295, ry: Math.PI }),
    ...[-1, 1].map((s) => put(teaSign(), { x: s * 0.215, y: 0.87, z: -0.14, ry: (s * Math.PI) / 2 })),
    spigot(0.69, 0.02, BRASS, INK),
    dripTray(teaCup('#8a2a14')),
  );

/** 冰淇淋機（沒有店面模型的關卡用） */
const iceCreamMachine = (): Shape =>
  fuse(
    put(slab(0.5, 0.48, 0.34, 0.06, '#f4e9d4'), { y: 0.76, z: -0.14 }),
    put(slab(0.52, 0.05, 0.36, 0.018, '#e88a9c'), { y: 1.02, z: -0.14 }),
    put(slab(0.14, 0.1, 0.1, 0.025, STEEL), { y: 0.82, z: 0.07 }),
    put(slab(0.04, 0.09, 0.03, 0.01, '#e88a9c'), { y: 0.92, z: 0.1 }),
    put(can(0.012, 0.11, '#d9a54f', 10, 0.055), { y: 0.56, z: 0.15 }),
    ...[0, 1, 2].map((k) =>
      put(mound(0.066 - k * 0.017, 0.055, '#fff6e6', 10), { y: 0.665 + k * 0.038, z: 0.15 }),
    ),
    put(slab(0.38, 0.026, 0.2, 0.008, STEEL), { y: 0.533, z: 0.16 }),
  );

const DISPENSERS: Readonly<Record<string, () => Shape>> = {
  'winter-melon-tea': winterMelonMachine,
  'soy-milk': soyMilkMachine,
  'black-tea': blackTeaMachine,
  'ice-cream': iceCreamMachine,
};

/**
 * 這種飲料的機器，擺在檯面上（底在 y=TOP）、出水口朝 +z。
 * 可樂機和店面裡那台同樣子，寫在 kitchen.ts；這裡沒有的回傳 null。
 */
export const dispenserShape = (item: string | undefined): Shape | null => DISPENSERS[item ?? '']?.() ?? null;

// ───────── 食材箱的內容 ─────────
/** 小碎粒：肉鬆、蔥花 */
const crumbs = (roll: () => number, n: number, r: number, y: number, hex: string): Shape[] =>
  Array.from({ length: n }, () => {
    const a = roll() * Math.PI * 2;
    const d = Math.sqrt(roll()) * r;
    return put(slab(0.036, 0.01, 0.01, 0.003, hex), {
      x: Math.cos(a) * d,
      y: y + (1 - (d / r) ** 2) * 0.07,
      z: Math.sin(a) * d,
      ry: roll() * 3,
      rz: roll() - 0.5,
    });
  });

/** 竹盤上一顆顆尖尖的餛飩 */
const wontons = (): Shape => {
  const one = fuse(
    put(slab(0.11, 0.045, 0.095, 0.02, '#f6dfa6'), { y: 0.022 }),
    put(slab(0.06, 0.05, 0.05, 0.02, '#eebd7a'), { y: 0.052 }),
    put(slab(0.075, 0.018, 0.035, 0.008, '#fbeabc'), { x: -0.03, y: 0.07, z: -0.012, rz: -0.6, ry: -0.3 }),
    put(slab(0.075, 0.018, 0.035, 0.008, '#fbeabc'), { x: 0.03, y: 0.07, z: -0.012, rz: 0.6, ry: 0.3 }),
  );
  const spots = [
    [-0.15, -0.11],
    [0, -0.13],
    [0.15, -0.11],
    [-0.08, 0.005],
    [0.08, 0.005],
    [-0.15, 0.12],
    [0, 0.125],
    [0.15, 0.12],
  ];
  return fuse(
    put(slab(0.54, 0.02, 0.46, 0.008, '#c99b52'), { y: 0.01 }),
    ...[-0.16, -0.05, 0.06, 0.17].map((z) => put(slab(0.52, 0.006, 0.02, 0.002, '#a9772f'), { y: 0.022, z })),
    ...spots.map(([x, z], k) => put(one, { x: x!, y: 0.022, z: z!, ry: (k % 3) * 0.35 - 0.35 })),
  );
};

/** 木飯桶裡堆高的白飯，插一支飯匙 */
const riceTub = (): Shape => {
  const roll = dice(2);
  return fuse(
    can(0.21, 0.17, '#a9682f', 18, 0.245),
    put(hoop(0.224, 0.013, INK, 18), { y: 0.05 }),
    put(hoop(0.242, 0.013, INK, 18), { y: 0.13 }),
    put(hoop(0.222, 0.028, '#c98a4b', 18), { y: 0.175 }),
    put(mound(0.188, 0.085, '#e9e2c9', 16), { y: 0.165 }),
    // 一粒一粒的飯：偏白的顆粒浮在偏黃的底上，遠看有顆粒感
    ...Array.from({ length: 24 }, (_, k) => {
      const a = k * 2.4;
      const d = Math.sqrt((k + 0.5) / 24) * 0.165;
      return put(egg(0.019, '#ffffff', 5), {
        x: Math.sin(a) * d,
        y: 0.18 + (1 - (d / 0.188) ** 2) * 0.062,
        z: Math.cos(a) * d,
        rz: 1.4,
        ry: roll() * 3,
      });
    }),
    put(fuse(rod(0.018, 0.24, WOOD_DARK, 7), put(slab(0.11, 0.028, 0.095, 0.014, WOOD), { x: -0.15 })), {
      x: 0.12,
      y: 0.31,
      z: 0.06,
      rz: 0.6,
      ry: -0.5,
    }),
  );
};

/** 紙蛋盒兩排三顆蛋 */
const eggCarton = (): Shape =>
  fuse(
    put(slab(0.54, 0.06, 0.4, 0.022, '#a9a49a'), { y: 0.03 }),
    ...[-0.17, 0, 0.17].flatMap((x, i) =>
      [-0.095, 0.095].flatMap((z, j) => [
        put(can(0.082, 0.02, '#8b867c', 10), { x, y: 0.05, z }),
        put(egg(0.062, (i + j) % 2 ? '#e7a869' : '#d98f52', 12), { x, y: 0.055, z }),
      ]),
    ),
  );

/** 蛋餅皮：兩疊薄薄的圓皮，上面有煎斑 */
const crepeStack = (): Shape => {
  const roll = dice(3);
  const pile = (n: number) =>
    fuse(
      ...Array.from({ length: n }, (_, k) =>
        put(can(0.16, 0.014, k % 2 ? '#f2d488' : '#e6bd6a', 18), {
          x: (roll() - 0.5) * 0.012,
          y: k * 0.018,
          z: (roll() - 0.5) * 0.012,
        }),
      ),
      ...Array.from({ length: 6 }, (_, k) =>
        put(can(0.018 + roll() * 0.014, 0.004, '#c08a3a', 8), {
          x: Math.cos(k * 1.1) * (0.04 + roll() * 0.08),
          y: n * 0.018 - 0.004,
          z: Math.sin(k * 1.1) * (0.04 + roll() * 0.08),
        }),
      ),
    );
  return fuse(
    put(slab(0.56, 0.018, 0.46, 0.006, '#6f8f9e'), { y: 0.009 }),
    put(pile(7), { x: -0.11, y: 0.018, z: 0.03 }),
    put(pile(4), { x: 0.13, y: 0.018, z: -0.07 }),
  );
};

/** 吐司：一條切片的白吐司，褐色的邊和圓頂 */
const toastLoaf = (): Shape => {
  const slice = fuse(
    put(slab(0.03, 0.17, 0.24, 0.012, '#b9752f'), { y: 0.085 }),
    put(can(0.125, 0.03, '#b9752f', 14), { y: 0.155, x: 0.015, rz: Math.PI / 2 }),
    put(slab(0.036, 0.145, 0.205, 0.01, '#fbeec6'), { y: 0.085 }),
    put(can(0.102, 0.036, '#fbeec6', 14), { y: 0.155, x: 0.018, rz: Math.PI / 2 }),
  );
  return fuse(
    put(slab(0.56, 0.025, 0.42, 0.01, WOOD), { y: 0.012 }),
    ...[-0.19, -0.13, -0.07, -0.01, 0.05].map((x) => put(slice, { x, y: 0.025, z: -0.02 })),
    put(slice, { x: 0.15, y: 0.035, z: 0.01, rz: -0.5 }),
  );
};

/** 蘿蔔糕：一整塊加切下的幾片，煎面金黃、裡面有料 */
const radishCake = (): Shape => {
  const roll = dice(5);
  const bits = (w: number, y: number) =>
    Array.from({ length: 7 }, () =>
      put(slab(0.026, 0.008, 0.016, 0.003, roll() < 0.5 ? '#d9653f' : '#5c8f4a'), {
        x: (roll() - 0.5) * w,
        y,
        z: (roll() - 0.5) * 0.18,
        ry: roll() * 3,
      }),
    );
  const slice = fuse(
    put(slab(0.075, 0.035, 0.23, 0.01, '#f3e6bd'), { y: 0.018 }),
    put(slab(0.06, 0.008, 0.21, 0.003, '#dfa54a'), { y: 0.036 }),
    ...bits(0.04, 0.042),
  );
  return fuse(
    put(slab(0.56, 0.025, 0.42, 0.01, WOOD), { y: 0.012 }),
    put(slab(0.24, 0.12, 0.23, 0.022, '#f3e6bd'), { x: -0.13, y: 0.085 }),
    put(slab(0.21, 0.014, 0.2, 0.006, '#dfa54a'), { x: -0.13, y: 0.148 }),
    put(fuse(...bits(0.16, 0.157)), { x: -0.13 }),
    put(slice, { x: 0.06, y: 0.025, rz: 0.12 }),
    put(slice, { x: 0.16, y: 0.028, rz: 0.2, ry: 0.12 }),
  );
};

/** 藍邊水盆裡泡著白色起司球 */
const mozzarella = (): Shape =>
  fuse(
    can(0.19, 0.11, '#4f86a8', 18, 0.245),
    put(hoop(0.232, 0.022, '#e8f2f4', 18), { y: 0.11 }),
    put(can(0.222, 0.008, '#a9d9e6', 18), { y: 0.092 }),
    ...[
      [-0.09, -0.06, 0.082],
      [0.09, -0.05, 0.076],
      [0, 0.09, 0.086],
    ].map(([x, z, r]) => put(mound(r!, r! * 1.1, '#fffdf6', 12), { x: x!, y: 0.095, z: z! })),
    put(egg(0.02, '#4f9a45', 8), { x: 0.01, y: 0.19, z: 0.075, rz: 1.3, s: [1, 1, 0.5] }),
  );

/** 灑了麵粉的麵團和擀麵棍 */
const doughBoard = (): Shape => {
  const ballOf = (r: number) =>
    fuse(mound(r, r * 1.15, '#f3d7a0', 14), put(mound(r * 0.45, 0.012, '#fff8e8', 10), { y: r * 1.12 }));
  return fuse(
    put(slab(0.56, 0.025, 0.48, 0.01, WOOD_DARK), { y: 0.012 }),
    put(can(0.19, 0.004, '#f7eedb', 16), { x: -0.04, y: 0.024, z: 0.01 }),
    put(ballOf(0.105), { x: -0.13, y: 0.025, z: -0.07 }),
    put(ballOf(0.1), { x: 0.09, y: 0.025, z: -0.11 }),
    put(ballOf(0.095), { x: -0.02, y: 0.025, z: 0.09 }),
    put(
      fuse(
        rod(0.036, 0.26, WOOD, 10),
        ...[-1, 1].map((s) => put(rod(0.016, 0.07, '#8e5f36', 7), { x: s * 0.16 })),
      ),
      { x: 0.17, y: 0.062, z: 0.06, ry: 1.25 },
    ),
  );
};

/** 一鍋深色滷汁裡的滷蛋 */
const braisedEggs = (): Shape =>
  fuse(
    can(0.21, 0.13, '#3f3430', 18, 0.235),
    put(hoop(0.226, 0.022, '#6d5a50', 18), { y: 0.13 }),
    put(can(0.21, 0.008, '#6a3315', 18), { y: 0.108 }),
    ...[
      [-0.1, -0.07],
      [0.06, -0.11],
      [0.12, 0.05],
      [-0.01, 0.01],
      [-0.09, 0.1],
    ].map(([x, z], k) => put(egg(0.052, k % 2 ? '#a85a1f' : '#8f4715', 10), { x: x!, y: 0.075, z: z! })),
    ...[-1, 1].map((s) => put(slab(0.055, 0.03, 0.1, 0.012, '#6d5a50'), { x: s * 0.255, y: 0.1 })),
  );

/** 紅蓋玻璃罐和一盤蓬鬆的金黃肉鬆 */
const porkFloss = (): Shape => {
  const roll = dice(7);
  return fuse(
    put(can(0.135, 0.19, '#d99436', 16), { x: -0.11, z: -0.07 }),
    put(slab(0.02, 0.12, 0.008, 0.003, '#f6cf7c'), { x: -0.18, y: 0.1, z: 0.047, ry: -0.55 }),
    put(can(0.11, 0.05, '#c23a2c', 16), { x: -0.11, y: 0.19, z: -0.07 }),
    put(
      fuse(
        can(0.14, 0.03, '#e8f2f4', 16, 0.17),
        put(mound(0.135, 0.095, '#dd9c3c', 14), { y: 0.025 }),
        ...crumbs(roll, 20, 0.125, 0.05, '#f2bd58'),
        ...crumbs(roll, 8, 0.1, 0.064, '#b97621'),
      ),
      { x: 0.1, z: 0.08 },
    ),
  );
};

/** 萵苣：攤開的波浪葉，和一顆顆包緊的高麗菜分得出來 */
const lettuce = (): Shape => {
  const head = fuse(
    ...Array.from({ length: 7 }, (_, k) =>
      put(
        lathe(
          [
            [0, 0],
            [0.05, 0.008],
            [0.072, 0.03],
            [0.06, 0.042],
          ],
          k % 2 ? '#7fc04a' : '#9ed35c',
          7,
        ),
        {
          x: Math.sin(k * 0.9) * 0.055,
          y: 0.02 + (k % 3) * 0.012,
          z: Math.cos(k * 0.9) * 0.055,
          rx: Math.cos(k * 0.9) * 0.75,
          rz: -Math.sin(k * 0.9) * 0.75,
          s: [1, 1.5, 1],
        },
      ),
    ),
    put(mound(0.055, 0.085, '#d6ee9a', 10), { y: 0.025 }),
  );
  return fuse(
    put(slab(0.54, 0.02, 0.46, 0.008, WOOD_DARK), { y: 0.01 }),
    put(head, { x: -0.13, y: 0.02, z: -0.07, s: 1.15 }),
    put(head, { x: 0.13, y: 0.02, z: -0.05, ry: 1.1, s: 1.15 }),
    put(head, { x: 0, y: 0.04, z: 0.1, ry: 2.3, s: 1.2 }),
  );
};

/** 滷肉：陶鍋裡一塊塊油亮的五花，看得到一層白 */
const braisedPork = (): Shape => {
  const cube = fuse(
    put(slab(0.105, 0.045, 0.1, 0.016, '#7a3514'), { y: 0.022 }),
    put(slab(0.102, 0.022, 0.097, 0.008, '#f0c68c'), { y: 0.054 }),
    put(slab(0.105, 0.026, 0.1, 0.012, '#9b4a1c'), { y: 0.076 }),
  );
  return fuse(
    can(0.21, 0.11, '#8d5c45', 18, 0.24),
    put(hoop(0.232, 0.022, '#b07a5c', 18), { y: 0.11 }),
    put(can(0.215, 0.008, '#5a260f', 18), { y: 0.085 }),
    ...[
      [-0.1, -0.08, 0.2],
      [0.07, -0.1, -0.35],
      [0.11, 0.06, 0.15],
      [-0.07, 0.08, -0.2],
    ].map(([x, z, ry]) => put(cube, { x: x!, y: 0.07, z: z!, ry: ry! })),
  );
};

const BINS: Readonly<Record<string, () => Shape>> = {
  wonton: wontons,
  rice: riceTub,
  egg: eggCarton,
  'crepe-skin': crepeStack,
  toast: toastLoaf,
  'radish-cake': radishCake,
  mozzarella,
  dough: doughBoard,
  'braised-egg': braisedEggs,
  'pork-floss': porkFloss,
  lettuce,
  'braised-pork': braisedPork,
};

/**
 * 食材箱裡只靠「放幾顆食材」認不出來的那些（白白一團、顏色相近）：
 * 換成看得懂的容器和擺法。底在 y=0、寬不超過 0.56。沒有的回傳 null，照原本堆食材。
 */
export const binShape = (item: string): Shape | null => BINS[item]?.() ?? null;

// ───────── 檯面上的機器和工具 ─────────
/** 砧板和菜刀：深色木邊、淺色板面，刀靠後緣（板面 0.575，食材放在中間） */
export const choppingBoard = (): Shape =>
  fuse(
    put(slab(0.58, 0.05, 0.44, 0.016, '#8e5a30'), { y: TOP + 0.025 }),
    put(slab(0.51, 0.012, 0.37, 0.004, '#e8bd7e'), { y: TOP + 0.049 }),
    // 前緣的握把孔
    put(slab(0.16, 0.004, 0.024, 0.001, '#6b4122'), { y: TOP + 0.054, z: 0.155 }),
    // 菜刀：寬刀身、亮刃口、黑柄兩顆鉚釘
    put(
      fuse(
        put(slab(0.24, 0.018, 0.13, 0.006, '#b9c6cc'), {}),
        put(slab(0.235, 0.02, 0.028, 0.006, '#f2f7f8'), { z: 0.055 }),
        put(can(0.014, 0.004, INK, 8), { x: -0.085, y: 0.009, z: -0.035 }),
        put(slab(0.17, 0.038, 0.048, 0.014, INK), { x: 0.2, z: -0.036 }),
        ...[0.17, 0.235].map((x) => put(can(0.01, 0.006, STEEL, 8), { x, y: 0.017, z: -0.036 })),
      ),
      { x: -0.07, y: TOP + 0.068, z: -0.12, ry: -0.14, s: [1.12, 1, 1.15] },
    ),
  );

/** 爐口的瓦斯火：一圈藍色小火舌。不用橘紅色，才不會看成起火（起火是遊戲狀態） */
const burner = (r: number, y: number): Shape => {
  const one = lathe(
    [
      [0.02, 0],
      [0.022, 0.022],
      [0, 0.058],
    ],
    '#4f9fe8',
    6,
  );
  return fuse(
    put(hoop(r - 0.01, 0.014, INK, 18), { y }),
    ...Array.from({ length: 10 }, (_, k) => {
      const a = (k / 10) * Math.PI * 2 + 0.3;
      return put(one, { x: Math.sin(a) * r, y, z: Math.cos(a) * r, ry: a });
    }),
  );
};

/** 炸籃：架在油槽上的鐵網框加黑色長柄 */
const fryBasket = (): Shape =>
  fuse(
    ...[-1, 1].flatMap((s) => [
      put(slab(0.4, 0.024, 0.02, 0.006, STEEL), { x: -0.02, y: 0.64, z: s * 0.15 }),
      put(slab(0.02, 0.024, 0.3, 0.006, STEEL), { x: -0.02 + s * 0.2, y: 0.64 }),
    ]),
    ...[-0.13, -0.02, 0.09].map((x) => put(slab(0.012, 0.008, 0.29, 0.002, '#8d989c'), { x, y: 0.615 })),
    put(slab(0.04, 0.03, 0.09, 0.01, STEEL), { x: 0.13, y: 0.65, z: 0.18 }),
    put(rod(0.028, 0.2, INK, 8), { x: 0.16, y: 0.69, z: 0.29, ry: -1.25, rz: 0.16 }),
  );

/** 煎台：後面擋油板、兩側把手、右邊一支煎鏟 */
const grillParts = (): Shape =>
  fuse(
    put(slab(0.66, 0.13, 0.035, 0.012, STEEL), { y: 0.63, z: -0.315 }),
    put(slab(0.68, 0.028, 0.05, 0.012, '#eef3f4'), { y: 0.705, z: -0.315 }),
    ...[-1, 1].map((s) => put(slab(0.05, 0.04, 0.2, 0.016, INK), { x: s * 0.355, y: 0.575 })),
    put(
      fuse(
        put(slab(0.09, 0.012, 0.11, 0.004, '#eef3f4'), {}),
        put(slab(0.022, 0.014, 0.07, 0.004, STEEL), { z: 0.08 }),
        put(slab(0.04, 0.032, 0.12, 0.014, WOOD_DARK), { y: 0.008, z: 0.17 }),
      ),
      { x: 0.26, y: 0.605, z: 0.02, ry: 0.2 },
    ),
  );

/** 店面爐子上面再加的東西（爐子和旋鈕本來就在店面模型裡）：火口、擋板、炸籃 */
export const stoveTrim = (item: string): Shape => {
  if (item === 'boil') return burner(0.235, 0.548);
  if (item === 'stirfry') return burner(0.3, 0.53);
  if (item === 'grill') return grillParts();
  return item === 'fry' ? fryBasket() : fuse();
};

/** 組裝檯：一條條竹片的捲簾、兩道紅綁線、後面捲起一段 */
export const assembleMat = (): Shape =>
  fuse(
    ...Array.from({ length: 9 }, (_, k) =>
      put(slab(0.62, 0.026, 0.052, 0.01, k % 2 ? '#c99f55' : '#e2bd77'), {
        y: TOP + 0.013,
        z: -0.19 + k * 0.055,
      }),
    ),
    ...[-0.2, 0.2].map((x) =>
      put(slab(0.022, 0.008, 0.49, 0.002, '#c8503e'), { x, y: TOP + 0.028, z: 0.03 }),
    ),
    put(rod(0.048, 0.62, '#d4ab63', 10), { y: TOP + 0.048, z: -0.255 }),
    ...[-0.2, 0.2].map((x) =>
      put(hoop(0.05, 0.008, '#c8503e', 10), { x, y: TOP + 0.048, z: -0.255, rz: Math.PI / 2 }),
    ),
  );

/** 路邊的小機車：兩個輪子、踏板、前盾、龍頭後照鏡、座墊和後面的外送箱 */
export const scooterShape = (): Shape => {
  const red = '#e85f4b';
  const wheel = fuse(
    put(can(0.1, 0.09, '#2a2c30', 14), { x: 0.045, y: 0, rz: Math.PI / 2 }),
    put(can(0.045, 0.104, STEEL, 10), { x: 0.052, rz: Math.PI / 2 }),
  );
  return fuse(
    ...[-0.24, 0.24].map((z) => put(wheel, { x: -0.04, y: 0.1, z })),
    put(slab(0.2, 0.05, 0.3, 0.02, INK), { x: -0.04, y: 0.13 }),
    // 前擋泥板、前盾、龍頭
    put(slab(0.13, 0.04, 0.2, 0.018, red), { x: -0.04, y: 0.215, z: 0.25 }),
    put(slab(0.24, 0.26, 0.06, 0.025, red), { x: -0.04, y: 0.29, z: 0.17, rx: -0.28 }),
    put(slab(0.17, 0.07, 0.1, 0.028, red), { x: -0.04, y: 0.44, z: 0.14 }),
    put(rod(0.018, 0.34, INK, 8), { x: -0.04, y: 0.47, z: 0.13 }),
    put(can(0.036, 0.02, '#ffe9a8', 10), { x: -0.04, y: 0.44, z: 0.19, rx: Math.PI / 2 }),
    ...[-1, 1].map((s) =>
      put(can(0.03, 0.014, STEEL, 8), { x: -0.04 + s * 0.14, y: 0.53, z: 0.12, rx: Math.PI / 2 }),
    ),
    // 車身和座墊
    put(slab(0.22, 0.15, 0.31, 0.055, red), { x: -0.04, y: 0.245, z: -0.15 }),
    put(slab(0.17, 0.06, 0.25, 0.028, INK), { x: -0.04, y: 0.35, z: -0.09 }),
    // 外送箱
    put(slab(0.27, 0.18, 0.19, 0.025, '#2f8f83'), { x: -0.04, y: 0.42, z: -0.28 }),
    put(slab(0.28, 0.035, 0.2, 0.012, CREAM), { x: -0.04, y: 0.5, z: -0.28 }),
  );
};
