import type {
  LevelDef,
  LevelMap,
  ScreenRect,
  Station,
  TableDef,
  VenueId,
} from '../../../shared/levels/types.ts';
import { seatFacingYaw } from '../model/guests.ts';
import { drawnRect } from '../model/screens.ts';
import { facing } from '../model/seats.ts';
import { PEOPLE, TILE, TOP, worldX, worldZ } from '../model/view.ts';
import { type DollModel, type Gloss, jointed, painted } from './cast.ts';
import type { Limb } from './chef-model.ts';
import {
  assembleMat,
  binShape,
  choppingBoard,
  coolerCabinet,
  dispenserShape,
  scooterShape,
  stoveTrim,
  supplyRack,
} from './fixtures.ts';
import { breadingShape, foodShape } from './food.ts';
import { Kit, type Palette, type Part } from './kit.ts';
import {
  binOnCrate,
  drinks,
  facesCamera,
  hostMat,
  multiTableShape,
  pairPlate,
  prepTray,
  stallRack,
} from './kitchen.ts';
import { type ColorBook, type Colors, Library, type Source, type Triple } from './library.ts';
import { ball, box, EMPTY, fuse, keepFaces, put, rgb, type Shape } from './shape.ts';

/**
 * 新一套模型的上色和組裝。檔案怎麼來見 theme.ts，這裡只有計算，單元測試可以直接用。
 * 顏色都在 json 裡，模型只記「這一點是什麼」：
 * - 店面、桌椅、食物：（暗角, 色票編號 / 63, 往第二個顏色混多少）
 * - 公仔、客人：（暗角, 往第二個顏色混多少），色票寫在零件名稱旁邊
 */

/** 店面和桌椅的色票本 */
export interface Book extends ColorBook {
  /** 桌椅才有：哪種桌子在哪個場地配哪張椅子 */
  seats?: Readonly<Record<string, Readonly<Record<string, string>>>>;
  /** 大桌才有：哪種桌子（kind:wxh）在哪個場地用哪個節點 */
  tables?: Readonly<Record<string, Readonly<Record<string, string>>>>;
  /** 桌椅才有：每個場地的門 */
  doors?: Readonly<Record<string, DoorPlan>>;
  /** 桌椅才有：每個節點的尺寸（公尺，[橫, 深, 高]）、佔幾格、哪個場地的 */
  items?: Readonly<Record<string, { size: readonly number[]; tiles: readonly number[]; venue: string }>>;
}
interface DoorPlan {
  front: string;
  view: string;
  glow: string;
  leaves: readonly { node: string; hinge: Triple; open: number }[];
}
export interface GuestBook {
  guests: Readonly<Record<string, GuestPlan>>;
}
interface GuestPlan {
  palette: Colors;
  gloss: Gloss;
  sit: { lift: number; leg: Triple; arm: Triple; fwd: number };
  stride: number;
  lift: number;
  colors: Readonly<Record<string, { palette: Colors }>>;
}
export interface ShopDoorPlan {
  front?: string;
  cell: readonly [number, number];
  zone?: number;
  yaw?: number;
}
export interface ShopZonePlan {
  node: string;
  name: string;
  rect: ScreenRect;
  floor: readonly (readonly [string, number, number, number])[];
  /** 這一層自己蓋在店面色票上面的顏色 */
  palette?: Colors;
}
export interface ShopPlan {
  venue: string;
  map: readonly string[];
  cells: readonly [number, number];
  door: ShopDoorPlan | null;
  floor?: readonly (readonly [string, number, number, number])[];
  zones?: readonly ShopZonePlan[];
  /** 這間店蓋在場地預設色票上面的顏色 */
  palette?: Colors;
  /** 這一關的桌椅和地板蓋在 dining/tables 色票上面的顏色 */
  hall?: Colors;
  /** 客人站在地圖外等餐（3-6） */
  stands?: boolean;
}
export interface Sources {
  shop: Source<Book>;
  /** 第二版廚具：水龍頭和瀝水架、食材箱、砧板、盤架、垃圾桶（4-1 用；雙畫面店改用輕量版 kitchen-kit-lite） */
  tools?: Source<Book>;
  dining: Source<Book>;
  /** 雙畫面店的大桌（5×1 長桌、3×2 橢圓大桌） */
  tables?: Source<Book>;
  guests: Source<GuestBook>;
}

/** 客人的動作：坐著、坐著閉眼、站著，或走路的第幾格 */
export type GuestPose = 'sit' | 'blink' | number;
/** 走一輪分成幾格。整個人合成一塊，每格先算好，畫一次就好 */
export const WALK_FRAMES = 12;

/** 客人的身體底部離腳底多高：縮小以後照樣坐在椅面上 */
const BOTTOM = 0.05;
function posed(plan: GuestPlan, m: DollModel, pose: GuestPose, size: number): Shape {
  const seated = typeof pose === 'string';
  const s = seated ? 0 : Math.sin((pose / WALK_FRAMES) * Math.PI * 2);
  const step = s * 0.75 * plan.stride;
  const eyes = pose === 'blink' ? 'lids' : 'eyes';
  const at = (joint: Limb | 'lids', from: Triple = [0, 0, 0], up = 0, back = 0) => {
    const [x, y, z] = m[joint].pivot;
    return { x: x - from[0], y: y - from[1] + up, z: z - from[2] + back };
  };
  const head = fuse(m.head.shape, put(m[eyes].shape, at(eyes, m.head.pivot)));
  const limb = (side: 1 | -1): Shape[] => {
    const [leg, arm] = side > 0 ? (['legL', 'armL'] as const) : (['legR', 'armR'] as const);
    if (seated) {
      const { leg: l, arm: a } = plan.sit;
      return [
        put(m[leg].shape, { ...at(leg, undefined, l[1], -l[2]), rx: l[0] }),
        put(m[arm].shape, { ...at(arm), rx: a[0], ry: side * a[1], rz: side * a[2] }),
      ];
    }
    return [
      put(m[leg].shape, { ...at(leg, undefined, Math.max(0, -side * s) * 0.02), rx: side * step }),
      put(m[arm].shape, { ...at(arm), rx: -side * s * 0.6, rz: side * 0.08 }),
    ];
  };
  const whole = fuse(
    put(m.body.shape, at('body')),
    put(head, { ...at('head'), rx: -plan.lift }),
    ...limb(1),
    ...limb(-1),
  );
  return seated
    ? put(whole, { y: plan.sit.lift + BOTTOM * (1 - size), z: plan.sit.fwd, s: size })
    : put(whole, { y: Math.abs(s) * 0.035 * size, rx: 0.05, rz: s * 0.1, s: size });
}

/** 還沒有新模型的廚具（鍋、爐）換成和店面同一組顏色。舊廚具的燈光算法會壓暗，先補回來 */
const LIFT = 0.72;
/** 亮度除以 0.72（在線性光裡算），再換回色碼 */
const lit = (hex: string): string =>
  `#${rgb(hex)
    .map((v) => {
      const x = Math.min(1, v / LIFT);
      const s = x <= 0.0031308 ? x * 12.92 : 1.055 * x ** (1 / 2.4) - 0.055;
      return Math.round(s * 255)
        .toString(16)
        .padStart(2, '0');
    })
    .join('')}`;

/** 食材箱裡怎麼擺：[x, y, z, 大小] */
type Pile = readonly (readonly [number, number, number, number])[];
const PILE: Pile = [
  [-0.13, 0.025, -0.1, 1.1],
  [0.13, 0.025, -0.1, 1.1],
  [-0.13, 0.025, 0.11, 1.1],
  [0.13, 0.025, 0.11, 1.1],
  [0, 0.085, 0.01, 1.25],
];
/** 雙畫面店面的食材箱：3 份鋪滿箱面，把省下的面數留給爐子 */
const PILE_LITE: Pile = [
  [-0.12, 0.025, -0.08, 1.15],
  [0.12, 0.025, -0.08, 1.15],
  [0, 0.045, 0.09, 1.25],
];

/**
 * 4-4 地板上那圈紅線框拿掉（宇 2026-12-26 20:14，問題 50）：
 * 模型裡 cloth 色、貼在地板高度（y<0.01）的細框改成地板勾縫色；
 * 高一點的 cloth（桌布、簾子等紅色裝飾）不動。其他關不套用。
 */
export function withoutRedFloorFrame(parts: readonly Part[], book: Book): Part[] {
  const cloth = book.slots.indexOf('cloth');
  const grout = book.slots.indexOf('grout');
  if (cloth < 0 || grout < 0) return [...parts];
  return parts.map((part) => {
    if (!part.tag) return part;
    let tag: Float32Array | undefined;
    for (let v = 0; v < part.p.length / 3; v++) {
      if (part.p[v * 3 + 1]! >= 0.01) continue;
      if (Math.round(part.tag[v * 4 + 1]! * 63) !== cloth) continue;
      tag ??= Float32Array.from(part.tag);
      tag[v * 4 + 1] = grout / 63;
      tag[v * 4 + 2] = 0;
    }
    return tag ? { ...part, tag } : part;
  });
}

/**
 * Antigravity 重建店面（cea7a29 接入 4-2/4-5/4-6）帶回來的三個舊問題，載入時先修；
 * 等 Antigravity 重建 GLB 還原後整段拿掉。修法都只在問題還在時才動，GLB 修好就自動失效：
 * - 窯底（問題 34）：新 GLB 的窯底圓片是 mortar 淺色，看起來像已放生餅，改 kick 深色（和 4-1/4-3/4-4 一樣）。
 * - 食材箱擺設：木箱裡紅色內容物看起來像拿得到的番茄箱，改 cloth 色（摺好的布）。
 * - 4-2 飲料機（問題 36）：新 GLB 是另一台低面數的，少右邊出水口；
 *   金色面板與鐵件改紅色機身、左出水口鏡射補右邊、接水盤改深色金屬，
 *   機身與飾邊的面細分（表面不變）到和 4-4 同一台的面數。
 */
const KILN_FLOOR_SHOPS = new Set(['4-2', '4-5', '4-6']);
/** 木箱內容物的範圍 [x, y, z] 各自的 [低, 高]，只框箱子裡面那堆紅的 */
type Span = readonly [readonly [number, number], readonly [number, number], readonly [number, number]];
const CRATE_CONTENTS: Readonly<Record<string, readonly Span[]>> = {
  '4-2': [
    [
      [-3.75, -3.45],
      [0.2, 0.31],
      [2.0, 2.32],
    ],
  ],
  '4-6': [
    [
      [4.33, 4.64],
      [0.21, 0.32],
      [0.43, 0.65],
    ],
    [
      [1.32, 1.65],
      [0.22, 0.33],
      [5.37, 5.62],
    ],
  ],
};

/** 把符合條件的頂點改色票（混色歸零）；原零件不動，沒改到的原樣回傳 */
function recolorVertices(
  parts: readonly Part[],
  book: Book,
  pick: (slot: string, x: number, y: number, z: number) => string | null,
): Part[] {
  const target = new Map<string, number>();
  return parts.map((part) => {
    if (!part.tag) return part;
    let tag: Float32Array | undefined;
    for (let v = 0; v < part.p.length / 3; v++) {
      const slot = book.slots[Math.round(part.tag[v * 4 + 1]! * 63)];
      if (!slot) continue;
      const to = pick(slot, part.p[v * 3]!, part.p[v * 3 + 1]!, part.p[v * 3 + 2]!);
      if (!to || to === slot) continue;
      if (!target.has(to)) target.set(to, book.slots.indexOf(to));
      const index = target.get(to)!;
      if (index < 0) continue;
      tag ??= Float32Array.from(part.tag);
      tag[v * 4 + 1] = index / 63;
      tag[v * 4 + 2] = 0;
    }
    return tag ? { ...part, tag } : part;
  });
}

/** 4-2 飲料機在模型裡的位置（檯面那一格的中心）和 4-4 那台的面數 */
const MACHINE = { cx: -3, cz: -3, faces: { red: 154, trim: 106, metal: 88 } } as const;

function repairDrinkMachine(parts: readonly Part[], book: Book): Part[] {
  const slotIndex = (name: string) => book.slots.indexOf(name);
  // 飲料機的面散在 shop 和 walls 兩個零件裡，面數要一起算
  interface Face {
    part: number;
    index: number;
    tri: number[];
    slot: string;
    midY: number;
    area: number;
  }
  const perPart = parts.map((part) => {
    const slotOf = (v: number) =>
      part.tag ? (book.slots[Math.round(part.tag![v * 4 + 1]! * 63)] ?? '') : '';
    const at = (v: number) => [part.p[v * 3]!, part.p[v * 3 + 1]!, part.p[v * 3 + 2]!] as const;
    const faces: number[][] = [];
    for (let t = 0; t < part.i.length; t += 3) faces.push([part.i[t]!, part.i[t + 1]!, part.i[t + 2]!]);
    return { part, slotOf, at, faces };
  });
  const machine: Face[] = [];
  perPart.forEach(({ slotOf, at, faces }, partIndex) => {
    faces.forEach((tri, index) => {
      if (new Set(tri).size < 3) return;
      const inside = tri.every((v) => {
        const [x, y, z] = at(v);
        return (
          Math.abs(x - MACHINE.cx) < 0.33 &&
          z > MACHINE.cz - 0.27 &&
          z < MACHINE.cz + 0.36 &&
          y > 0.515 &&
          y < 1.05
        );
      });
      if (!inside) return;
      const [a, b, c] = tri.map(at) as unknown as [readonly number[], readonly number[], readonly number[]];
      const u = b.map((v, k) => v - a[k]!);
      const w = c.map((v, k) => v - a[k]!);
      machine.push({
        part: partIndex,
        index,
        tri,
        slot: slotOf(tri[0]!),
        midY: tri.reduce((sum, v) => sum + at(v)[1], 0),
        area:
          Math.hypot(
            u[1]! * w[2]! - u[2]! * w[1]!,
            u[2]! * w[0]! - u[0]! * w[2]!,
            u[0]! * w[1]! - u[1]! * w[0]!,
          ) / 2,
      });
    });
  });
  const spouts = machine.filter((f) => f.slot === 'woodDark');
  // 右邊出水口還在就是原來那台（GLB 已還原），不動
  const hasRightSpout = spouts.some((f) => f.tri.every((v) => perPart[f.part]!.at(v)[0] > MACHINE.cx + 0.05));
  if (spouts.length === 0 || hasRightSpout) return [...parts];

  // 改色：金色面板與鐵件變紅色機身；接水盤（最低的 metal 面）變深色金屬
  const recolor = new Map<Face, string>();
  for (const f of machine) if (f.slot === 'gold' || f.slot === 'iron') recolor.set(f, 'red');
  const metal = machine.filter((f) => f.slot === 'metal').sort((a, b) => a.midY - b.midY);
  for (const f of metal.slice(0, Math.max(0, metal.length - MACHINE.faces.metal)))
    recolor.set(f, 'metalDark');

  // 細分：最大的面先切，表面和顏色都不變，只把面數補到和 4-4 同一台
  const split = new Set<Face>();
  for (const slot of ['red', 'trim'] as const) {
    const mine = machine.filter((f) => (recolor.get(f) ?? f.slot) === slot);
    const need = MACHINE.faces[slot] - mine.length;
    for (const f of mine.sort((a, b) => b.area - a.area).slice(0, Math.max(0, need))) split.add(f);
  }
  const byPartFace = new Map<string, Face>(machine.map((f) => [`${f.part}:${f.index}`, f]));

  return perPart.map(({ part, at, faces }, partIndex) => {
    if (!part.tag || !machine.some((f) => f.part === partIndex)) return part;
    const p = [...part.p];
    const n = [...part.n];
    const tag = [...part.tag];
    const addVertex = (pos: readonly number[], nor: readonly number[], tg: readonly number[]): number => {
      p.push(pos[0]!, pos[1]!, pos[2]!);
      n.push(nor[0]!, nor[1]!, nor[2]!);
      tag.push(tg[0]!, tg[1]!, tg[2]!, tg[3]!);
      return p.length / 3 - 1;
    };
    const copyVertex = (v: number, slot: string): number =>
      addVertex(
        at(v),
        [part.n[v * 3]!, part.n[v * 3 + 1]!, part.n[v * 3 + 2]!],
        [part.tag![v * 4]!, slotIndex(slot) / 63, 0, part.tag![v * 4 + 3]!],
      );

    const index: number[] = [];
    faces.forEach((tri, faceIndex) => {
      const face = byPartFace.get(`${partIndex}:${faceIndex}`);
      const to = face ? recolor.get(face) : undefined;
      const verts = to ? tri.map((v) => copyVertex(v, to)) : tri;
      if (!face || !split.has(face)) {
        index.push(...verts);
        return;
      }
      // 最長邊的中點切成兩面，位置、法線、色票都取平均
      let edge = 0;
      let longest = -1;
      for (let e = 0; e < 3; e++) {
        const a = at(tri[e]!);
        const b = at(tri[(e + 1) % 3]!);
        const d = (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2;
        if (d > longest) {
          longest = d;
          edge = e;
        }
      }
      const [va, vb, vc] = [verts[edge]!, verts[(edge + 1) % 3]!, verts[(edge + 2) % 3]!];
      const [oa, ob] = [tri[edge]!, tri[(edge + 1) % 3]!];
      const mid = (get: (v: number) => readonly number[]) => get(oa).map((v, k) => (v + get(ob)[k]!) / 2);
      const nor = mid((v) => [part.n[v * 3]!, part.n[v * 3 + 1]!, part.n[v * 3 + 2]!]);
      const len = Math.hypot(nor[0]!, nor[1]!, nor[2]!) || 1;
      const m = addVertex(
        mid(at),
        nor.map((v) => v / len),
        [
          (part.tag![oa * 4]! + part.tag![ob * 4]!) / 2,
          to ? slotIndex(to) / 63 : (part.tag![oa * 4 + 1]! + part.tag![ob * 4 + 1]!) / 2,
          to ? 0 : (part.tag![oa * 4 + 2]! + part.tag![ob * 4 + 2]!) / 2,
          (part.tag![oa * 4 + 3]! + part.tag![ob * 4 + 3]!) / 2,
        ],
      );
      index.push(va, m, vc, m, vb, vc);
    });
    // 左出水口鏡射到右邊（繞序反過來，法線 x 反向）
    for (const f of spouts.filter((s) => s.part === partIndex)) {
      const mirrored = f.tri.map((v) => {
        const [x, y, z] = at(v);
        return addVertex(
          [2 * MACHINE.cx - x, y, z],
          [-part.n[v * 3]!, part.n[v * 3 + 1]!, part.n[v * 3 + 2]!],
          [part.tag![v * 4]!, part.tag![v * 4 + 1]!, part.tag![v * 4 + 2]!, part.tag![v * 4 + 3]!],
        );
      });
      index.push(mirrored[0]!, mirrored[2]!, mirrored[1]!);
    }
    return {
      ...part,
      p: Float32Array.from(p),
      n: Float32Array.from(n),
      i: Uint32Array.from(index),
      tag: Float32Array.from(tag),
    };
  });
}

/** 店面載入時的修正（見上）；其他關原樣。theme.ts 和 shop-props 測試走同一條 */
export function withShopPropRepairs(id: string, parts: readonly Part[], book: Book): Part[] {
  if (id === '4-4') return withoutRedFloorFrame(parts, book);
  let out = [...parts];
  if (KILN_FLOOR_SHOPS.has(id)) {
    // 窯底圓片貼在檯面高度（y≈0.522）的平面 mortar；窯拱的 mortar 在別的高度，不動
    out = recolorVertices(out, book, (slot, _x, y) =>
      slot === 'mortar' && y > 0.5215 && y < 0.527 ? 'kick' : null,
    );
  }
  const crates = CRATE_CONTENTS[id];
  if (crates) {
    out = recolorVertices(out, book, (slot, x, y, z) =>
      slot === 'red' &&
      crates.some(
        (span) =>
          x > span[0][0] &&
          x < span[0][1] &&
          y > span[1][0] &&
          y < span[1][1] &&
          z > span[2][0] &&
          z < span[2][1],
      )
        ? 'cloth'
        : null,
    );
  }
  if (id === '4-2') out = repairDrinkMachine(out, book);
  return out;
}

/** 雙畫面之間的門墊（和 kitchen.ts 的門墊一樣）：沿換區方向拉長成門檻（問題 58） */
const doorMat = (axis: 'x' | 'y'): Shape =>
  put(box(axis === 'x' ? 1.62 : 0.62, 0.018, axis === 'y' ? 1.62 : 0.62, 0.008, '#d9a877'), {
    y: 0.01,
  });

/** 雙畫面店面套到輕量版設備上的色票欄位，讓爐子、水槽、木箱和櫃子同色 */
const KIT_MATCH_KEYS = ['cab', 'cabDoor', 'top', 'knob', 'wood', 'woodDark'] as const;

/** 這一關用的素材：還沒有新模型的廚具換成和店面同一組顏色 */
class ThemeKit extends Kit {
  constructor(
    base: Kit,
    private readonly overrides: Colors,
    private readonly bg?: string,
  ) {
    super(base.made);
  }
  override palette(venue: VenueId): Palette {
    const base = super.palette(venue);
    const overrides = Object.fromEntries(Object.entries(this.overrides).map(([k, hex]) => [k, lit(hex)]));
    return { pal: { ...base.pal, ...overrides }, bg: this.bg ?? base.bg, light: base.light };
  }
}

export interface ShopDoorModel {
  x: number;
  z: number;
  yaw: number;
  view: Shape;
  glow: Shape;
  leaves: readonly { shape: Shape; hinge: Triple; open: number }[];
}
export interface ShopZoneModel {
  /** 櫃子、地板、桌椅、設備 */
  still: Shape;
  /** 四面的牆：不投影，不然半間店都是暗的 */
  walls: Shape;
  glass: Shape;
  shade: Shape;
  door: ShopDoorModel | null;
}
export interface ShopModel {
  zones: readonly ShopZoneModel[];
}

/** 輸送帶方向（0=上, 1=右, 2=下, 3=左）；kitchen-kit-lite 的 belt 預設朝 +Z（下） */
const BELT_DIR = [Math.PI, Math.PI / 2, 0, -Math.PI / 2] as const;

const inRect = ([rx, ry, rw, rh]: ScreenRect, x: number, y: number): boolean =>
  x >= rx && x < rx + rw && y >= ry && y < ry + rh;

/** 廚房盤架／檯面上盤子的放大倍率（不動 kit.plate 1.2 與客人桌基準 1.0） */
export const KITCHEN_PLATE_SCALE = 1.3;
/** 工作檯上先備飲料／冰淇淋的放大倍率：1.8x 讓手機畫面一眼看得出檯面已備好，端回客人桌自動恢復原大小 */
export const KITCHEN_DRINK_SCALE = 1.8;
/** 新店面水槽內盤子的縮放上限，避免穿過水龍頭、水面與瀝水架邊框 */
export const SINK_CLEAN_SCALE = 0.59;
export const SINK_DIRTY_SCALE = 0.68;

/**
 * 面向鏡頭的缺角牆（1-2、1-6、2-4）和 2-3 的店內外隔牆做成和後牆一樣高，
 * 鏡頭由上往下看，後面的地板、角色和工作檯整個看不到（問題 77）。
 * 不重做模型：載入時把這一塊壓成和牆裙一樣的 0.6 公尺，上面的窗和遮棚拿掉。
 * cols／rows 是地圖格座標的範圍，tall 是原本牆頂裝飾條的下緣高度。
 */
export interface LowWall {
  cols: readonly [number, number];
  rows: readonly [number, number];
  tall: number;
}
export const LOW_WALL = 0.6;
/** 外帶窗台高度：比矮牆低，窗外客人的臉才露得出來 */
export const SERVE_SILL = 0.3;
export const LOW_WALLS: Readonly<Record<string, LowWall>> = {
  '1-2': { cols: [-1.5, 3], rows: [2.1, 7.5], tall: 2.25 },
  '1-6': { cols: [-1.5, 2], rows: [10.1, 15.5], tall: 2.25 },
  '2-3': { cols: [1.7, 2.8], rows: [-0.9, 8.6], tall: 2.05 },
  '2-4': { cols: [-1.5, 3], rows: [3.9, 8.5], tall: 2.25 },
};

/**
 * 地圖上兩邊走得過、模型卻有隔牆的地方，人會直接穿過去（問題 78）。
 * 這幾段地面以上整個裁掉，地板保留。rows 是要開的每一段。
 */
export interface Opening {
  cols: readonly [number, number];
  rows: readonly (readonly [number, number])[];
}
export const OPENINGS: Readonly<Record<string, Opening>> = {
  '2-3': {
    cols: [1.7, 2.9],
    rows: [
      [1.5, 2.5],
      [4.5, 5.5],
    ],
  },
  '2-4': { cols: [8.2, 8.8], rows: [[0.5, 3.5]] },
};

/** 牆上的一塊：沿牆（格）、離地（公尺）、垂直牆面（格）。零件的中心落在裡面就算這一塊的 */
export interface Block {
  at: readonly [number, number];
  y: readonly [number, number];
  deep: readonly [number, number];
}

/**
 * 外帶窗口：模型的牆是整面高牆、舊的小窗太高太小，窗外排隊的客人看不到（問題 86）。
 * 載入時在牆上開一個大窗（窗台到窗楣），窗楣以上的牆和裝飾照舊，切口用和牆同色的窗框收邊（問題 93）。
 * cols／rows 是窗洞在地圖格上的範圍；along 是牆的走向（x：後牆，z：側牆）。
 */
export interface ServeCut {
  cols: readonly [number, number];
  rows: readonly [number, number];
  along: 'x' | 'z';
  /** 窗楣高度（公尺） */
  lintel: number;
  /** 窗框要不要在起點、終點立柱子（旁邊是門就不用） */
  ends: readonly [boolean, boolean];
  /** 整件拿掉：被大窗取代的舊小窗、擋住客人的擺設 */
  remove: readonly Block[];
  /** 整件往上移到窗楣上面：菜單板、鍋架、燈 */
  lift: readonly Block[];
  /** 牆的一部分但不是長牆（柱子、飾條）：和長牆一樣照窗洞切 */
  split: readonly Block[];
}
export const SERVE_CUTS: Readonly<Record<string, ServeCut>> = {
  '2-2': {
    cols: [-1.45, -0.38],
    rows: [1, 7.8],
    along: 'z',
    // 側牆的視線從比較高的地方穿過，窗楣再低就切到客人的頭
    lintel: 1.9,
    ends: [true, true],
    // 原本的格子窗併進大窗；壁燈和層架往店內凸，會擋到客人
    remove: [
      { at: [1, 3], y: [0.5, 1.7], deep: [-0.8, -0.35] },
      { at: [3.4, 3.8], y: [1.25, 1.55], deep: [-0.6, 0] },
      { at: [3.9, 5.7], y: [0.9, 1.6], deep: [-0.6, -0.15] },
    ],
    lift: [],
    // 牆尾的柱子擋到最靠邊那位
    split: [{ at: [7.35, 7.95], y: [0.5, 1.5], deep: [-0.8, -0.4] }],
  },
  '2-3': {
    cols: [2.2, 7.66],
    rows: [-1.45, -0.3],
    along: 'x',
    lintel: 1.5,
    // 右邊緊鄰大門
    ends: [true, false],
    remove: [
      // 原本的兩扇小窗（含窗台和雨棚）
      { at: [3.1, 6.25], y: [-0.1, 1.45], deep: [-0.8, -0.1] },
      // 騎樓那桶盆栽擋住第五位客人
      { at: [0.2, 1.2], y: [0.02, 0.8], deep: [-1.45, -0.5] },
      // 左邊那盞燈籠垂在第三位客人前面
      { at: [2.8, 3.2], y: [1.2, 2.3], deep: [-0.3, 0.2] },
    ],
    lift: [
      { at: [2.8, 3.16], y: [1, 1.42], deep: [-0.6, -0.4] },
      { at: [6.4, 7.6], y: [0.95, 1.56], deep: [-0.6, -0.35] },
    ],
    split: [{ at: [2.2, 2.6], y: [0.6, 0.75], deep: [-0.8, 0.5] }],
  },
  '2-4': {
    cols: [7.3, 14.15],
    rows: [-1.45, -0.38],
    along: 'x',
    lintel: 1.6,
    ends: [true, true],
    remove: [],
    lift: [
      // 菜單板、鍋架、吊燈
      { at: [6.8, 8.1], y: [0.9, 1.6], deep: [-0.6, -0.3] },
      { at: [10.4, 13.75], y: [0.95, 1.55], deep: [-0.6, -0.2] },
      { at: [9.8, 10.2], y: [1.38, 1.75], deep: [-0.6, 0.2] },
    ],
    // 牆腳的磁磚飾條
    split: [{ at: [12.4, 14.6], y: [0.5, 0.75], deep: [-0.5, -0.38] }],
  },
  '2-6': {
    // 從大門右邊開始，門整個留著
    cols: [-1.45, -0.38],
    rows: [10.65, 14.8],
    along: 'z',
    lintel: 1.9,
    // 左邊就是大門的門框，右邊開到牆尾
    ends: [false, false],
    remove: [
      // 原本的取餐小窗、雨棚、窗外的長花盆
      { at: [11.3, 13.7], y: [0.2, 1.5], deep: [-0.8, -0.44] },
      { at: [11.2, 13.8], y: [1.3, 1.8], deep: [-0.5, 0.1] },
      { at: [11.5, 13.6], y: [-0.1, 0.6], deep: [-1.5, -0.75] },
      // 門簾會蓋到站在門口那位的臉
      { at: [9.4, 10.7], y: [1.1, 1.42], deep: [-0.55, -0.4] },
    ],
    lift: [
      // 壁燈、菜單紙條
      { at: [11, 11.45], y: [1.3, 1.55], deep: [-0.6, 0] },
      { at: [13.6, 14.15], y: [1, 1.45], deep: [-0.6, -0.4] },
    ],
    // 牆尾的柱子擋到最靠邊那位
    split: [{ at: [14.3, 14.9], y: [0.5, 1.5], deep: [-0.8, -0.4] }],
  },
};

/** 一個頂點：位置、法線、顏色、亮度 */
type Vertex = number[];
const vertexOf = (s: Shape, v: number): Vertex => [
  s.p[v * 3]!,
  s.p[v * 3 + 1]!,
  s.p[v * 3 + 2]!,
  s.n[v * 3]!,
  s.n[v * 3 + 1]!,
  s.n[v * 3 + 2]!,
  s.c[v * 3]!,
  s.c[v * 3 + 1]!,
  s.c[v * 3 + 2]!,
  s.g?.[v] ?? 0,
];

/** 只留多邊形在某一軸（0＝x、1＝y、2＝z，預設 z）= at 某一側的部分 */
function clip(poly: readonly Vertex[], at: number, side: 1 | -1, axis: 0 | 1 | 2 = 2): Vertex[] {
  const out: Vertex[] = [];
  for (let k = 0; k < poly.length; k++) {
    const a = poly[k]!;
    const b = poly[(k + 1) % poly.length]!;
    const da = (a[axis]! - at) * side;
    const db = (b[axis]! - at) * side;
    if (da >= 0) out.push(a);
    if (da >= 0 !== db >= 0) {
      const t = da / (da - db);
      out.push(a.map((v, i) => v + (b[i]! - v) * t));
    }
  }
  return out;
}

/** 重建形狀：每個三角形交給 each，回傳要畫哪些三角形（用原頂點編號或新頂點） */
function rebuilt(shape: Shape, each: (tri: number[]) => (number | Vertex)[][]): Shape {
  const p = Array.from(shape.p);
  const n = Array.from(shape.n);
  const c = Array.from(shape.c);
  const g = shape.g ? Array.from(shape.g) : null;
  const i: number[] = [];
  const add = (v: Vertex): number => {
    const at = p.length / 3;
    p.push(v[0]!, v[1]!, v[2]!);
    n.push(v[3]!, v[4]!, v[5]!);
    c.push(v[6]!, v[7]!, v[8]!);
    g?.push(v[9]!);
    return at;
  };
  for (let k = 0; k < shape.i.length; k += 3) {
    for (const tri of each([shape.i[k]!, shape.i[k + 1]!, shape.i[k + 2]!])) {
      i.push(...tri.map((v) => (typeof v === 'number' ? v : add(v))));
    }
  }
  return {
    p: new Float32Array(p),
    n: new Float32Array(n),
    c: new Float32Array(c),
    ...(g ? { g: new Float32Array(g) } : {}),
    i: new Uint32Array(i),
  };
}

/** 整個在範圍裡的三角形才壓低；跨出範圍的（長牆的其他段）原樣保留 */
function lowered(shape: Shape, wall: LowWall, w: number, h: number): Shape {
  const inside = (v: number): boolean => {
    const x = shape.p[v * 3]!;
    const z = shape.p[v * 3 + 2]!;
    const [c0, c1] = wall.cols;
    const [r0, r1] = wall.rows;
    return x >= worldX(w, c0) && x <= worldX(w, c1) && z >= worldZ(h, r0) && z <= worldZ(h, r1);
  };
  return rebuilt(shape, (tri) => {
    if (!tri.every(inside)) return [tri];
    const ys = tri.map((v) => shape.p[v * 3 + 1]!);
    // 整片都在矮牆上面、又不是牆頂的：高牆的上半截、窗、遮棚，拿掉
    if (ys.every((y) => y >= LOW_WALL - 0.001 && y < wall.tall)) return [];
    return [
      tri.map((v) => {
        const to = vertexOf(shape, v);
        to[1] = to[1]! >= wall.tall ? to[1]! - wall.tall + LOW_WALL : Math.min(to[1]!, LOW_WALL);
        return to;
      }),
    ];
  });
}

/** 範圍裡地面以上的幾何裁掉；跨在邊界上的切開，外面那段留著 */
function opened(shape: Shape, opening: Opening, w: number, h: number): Shape {
  const [x0, x1] = opening.cols.map((c) => worldX(w, c));
  return rebuilt(shape, (tri) => {
    const thin = tri.every((v) => shape.p[v * 3]! >= x0! && shape.p[v * 3]! <= x1!);
    if (!thin || tri.every((v) => shape.p[v * 3 + 1]! <= 0.04)) return [tri];
    let polys = [tri.map((v) => vertexOf(shape, v))];
    for (const [r0, r1] of opening.rows) {
      const [z0, z1] = [worldZ(h, r0), worldZ(h, r1)];
      polys = polys.flatMap((poly) => [clip(poly, z0, -1), clip(poly, z1, 1)]).filter((q) => q.length >= 3);
    }
    return polys.flatMap((poly) => poly.slice(2).map((v, k) => [poly[0]!, poly[k + 1]!, v]));
  });
}

/** 沿牆不超過這麼多格的是一件東西（窗、門、招牌、盆栽），不是牆 */
const PIECE = 2.5;

interface Extent {
  x: [number, number];
  z: [number, number];
  y: [number, number];
}

/** 每個三角形屬於哪一件（頂點位置相同的算連在一起），和那一件的範圍 */
function pieces(shape: Shape): (vertex: number) => Extent {
  const parent = Array.from({ length: shape.p.length / 3 }, (_, i) => i);
  const find = (i: number): number => {
    while (parent[i] !== i) i = parent[i] = parent[parent[i]!]!;
    return i;
  };
  const at = new Map<string, number>();
  for (let v = 0; v < parent.length; v++) {
    const key = `${shape.p[v * 3]!.toFixed(3)},${shape.p[v * 3 + 1]!.toFixed(3)},${shape.p[v * 3 + 2]!.toFixed(3)}`;
    const same = at.get(key);
    if (same === undefined) at.set(key, v);
    else parent[find(v)] = find(same);
  }
  for (let k = 0; k < shape.i.length; k += 3) {
    parent[find(shape.i[k + 1]!)] = find(shape.i[k]!);
    parent[find(shape.i[k + 2]!)] = find(shape.i[k]!);
  }
  const boxes = new Map<number, Extent>();
  for (const v of shape.i) {
    const [x, y, z] = [shape.p[v * 3]!, shape.p[v * 3 + 1]!, shape.p[v * 3 + 2]!];
    const box = boxes.get(find(v));
    if (!box) boxes.set(find(v), { x: [x, x], y: [y, y], z: [z, z] });
    else {
      box.y = [Math.min(box.y[0], y), Math.max(box.y[1], y)];
      box.x = [Math.min(box.x[0], x), Math.max(box.x[1], x)];
      box.z = [Math.min(box.z[0], z), Math.max(box.z[1], z)];
    }
  }
  return (vertex) => boxes.get(find(vertex))!;
}

/**
 * 在牆上開外帶窗口。長牆（和貼地的牆裙直板）把窗洞那一塊切掉，窗台以下、窗楣以上留著；
 * 其他一件一件的東西不切：在 remove 裡的整件拿掉，在 lift 裡的整件往上移，其餘照舊（問題 93）。
 */
export function carved(shape: Shape, cut: ServeCut, w: number, h: number): Shape {
  const alongX = cut.along === 'x';
  const of = pieces(shape);
  /** 世界座標換回地圖格 */
  const col = (x: number) => x / TILE + (w - 1) / 2;
  const row = (z: number) => z / TILE + (h - 1) / 2;
  const far = alongX ? cut.rows[1] : cut.cols[1];
  /** 'cut' 照窗洞切；'keep' 不動；'drop' 整件拿掉；數字＝整件往上移幾公尺 */
  const fate = (vertex: number): 'cut' | 'keep' | 'drop' | number => {
    const box = of(vertex);
    const xs: [number, number] = [col(box.x[0]), col(box.x[1])];
    const zs: [number, number] = [row(box.z[0]), row(box.z[1])];
    const [along, deep] = alongX ? [xs, zs] : [zs, xs];
    if (along[1] - along[0] > PIECE) return 'cut';
    const center = [(along[0] + along[1]) / 2, (box.y[0] + box.y[1]) / 2, (deep[0] + deep[1]) / 2] as const;
    const inside = (b: Block) =>
      [b.at, b.y, b.deep].every(([lo, hi], k) => center[k]! >= lo && center[k]! <= hi);
    if (cut.remove.some(inside)) return 'drop';
    if (cut.split.some(inside)) return 'cut';
    const up = cut.lift.find(inside);
    if (up) return cut.lintel + 0.05 - up.y[0];
    // 牆裙的一片片直板也是牆
    return along[1] - along[0] < 0.3 && box.y[0] < 0.1 && deep[1] <= far ? 'cut' : 'keep';
  };
  const walls = boxCut(shape, cut.cols, cut.rows, SERVE_SILL, cut.lintel, w, h, (v) => fate(v) === 'cut');
  // 整件處理的。rebuilt 保留原本的頂點編號
  return rebuilt(walls, (tri) => {
    const what = tri[0]! < shape.p.length / 3 ? fate(tri[0]!) : 'cut';
    if (what === 'cut' || what === 'keep') return [tri];
    if (what === 'drop') return [];
    return [
      tri.map((v) => {
        const to = vertexOf(walls, v);
        to[1] = to[1]! + what;
        return to;
      }),
    ];
  });
}

/** 把 cols × rows 範圍裡高度在 floor 到 ceil 之間的部分切掉 */
function boxCut(
  shape: Shape,
  cols: readonly [number, number],
  rows: readonly [number, number],
  floor: number,
  ceil: number,
  w: number,
  h: number,
  only: (vertex: number) => boolean,
): Shape {
  const [x0, x1] = [worldX(w, cols[0]), worldX(w, cols[1])];
  const [z0, z1] = [worldZ(h, rows[0]), worldZ(h, rows[1])];
  return rebuilt(shape, (tri) => {
    const out = (axis: 0 | 1 | 2, lo: number, hi: number) =>
      tri.every((v) => shape.p[v * 3 + axis]! <= lo + 0.001) ||
      tri.every((v) => shape.p[v * 3 + axis]! >= hi - 0.001);
    const clear =
      tri.every((v) => shape.p[v * 3 + 1]! <= floor + 0.001) ||
      tri.every((v) => shape.p[v * 3 + 1]! >= ceil - 0.001);
    if (!only(tri[0]!) || clear || out(0, x0, x1) || out(2, z0, z1)) return [tri];
    let rest = tri.map((v) => vertexOf(shape, v));
    const keep: Vertex[][] = [];
    const take = (at: number, side: 1 | -1, axis: 0 | 1 | 2) => {
      keep.push(clip(rest, at, side === 1 ? -1 : 1, axis));
      rest = clip(rest, at, side, axis);
    };
    take(x0, 1, 0);
    take(x1, -1, 0);
    take(z0, 1, 2);
    take(z1, -1, 2);
    keep.push(clip(rest, floor, -1, 1), clip(rest, ceil, 1, 1));
    return keep
      .filter((q) => q.length >= 3)
      .flatMap((poly) => poly.slice(2).map((v, k) => [poly[0]!, poly[k + 1]!, v]));
  });
}

/** 後牆、側牆的中線在地圖外多遠（格），和牆多厚（公尺） */
const WALL_AT = -0.62;
const WALL_THICK = 0.24;

/**
 * 外帶大窗的窗框：木窗台、和牆同樣配色的兩側柱子、木窗楣和下面一排短短的條紋布（問題 93）。
 * paint：這間店的色票
 */
export function serveFrame(cut: ServeCut, w: number, h: number, paint: Readonly<Colors>): Shape {
  const color = (key: string, other: string) => paint[key] ?? other;
  const wood = color('wood', '#b9793f');
  const trim = color('trim', '#f4e3bd');
  const red = color('red', '#c4563d');
  const wain = color('wain', wood);
  const wall = color('wall', trim);
  const cap = color('cap', wood);
  const along = cut.along === 'x' ? cut.cols : cut.rows;
  const [a0, a1] = along.map((c) => (cut.along === 'x' ? worldX(w, c) : worldZ(h, c))) as [number, number];
  // 側牆只有地圖左邊（col 0 外面），後牆只有上面（row 0 外面）
  const mid = cut.along === 'x' ? worldZ(h, WALL_AT) : worldX(w, WALL_AT);
  /** 沿牆 a、離地 y、往店內 d 公尺的一塊 */
  const slab = (a: number, y: number, d: number, long: number, tall: number, deep: number, hex: string) =>
    put(
      cut.along === 'x' ? box(long, tall, deep, 0.015, hex) : box(deep, tall, long, 0.015, hex),
      cut.along === 'x' ? { x: a, y, z: mid + d } : { x: mid + d, y, z: a },
    );
  /** 窗洞某一端往外立一根柱子 */
  const jamb = (edge: number, side: 1 | -1): Shape[] => {
    const a = edge + side * 0.06;
    const band = (lo: number, hi: number, hex: string, more = 0) =>
      slab(a, (lo + hi) / 2, 0, 0.12 + more, hi - lo, WALL_THICK + more, hex);
    return [
      band(0, 0.12, cap, 0.03),
      band(0.12, 0.6, wain),
      band(0.6, 0.66, red, 0.012),
      band(0.66, cut.lintel, wall),
    ];
  };
  const [long, center] = [a1 - a0, (a0 + a1) / 2];
  const strips = Math.max(2, Math.round(long / 0.18));
  const inner = WALL_THICK / 2;
  return fuse(
    slab(center, SERVE_SILL, 0.1, long, 0.05, WALL_THICK + 0.04, wood),
    // 窗楣
    slab(center, cut.lintel + 0.04, 0.02, long + 0.24, 0.08, WALL_THICK + 0.06, cap),
    ...Array.from({ length: strips }, (_, k) =>
      slab(
        a0 + ((k + 0.5) * long) / strips,
        cut.lintel - 0.04,
        inner + 0.01,
        long / strips,
        0.08,
        0.025,
        k % 2 ? trim : red,
      ),
    ),
    ...(cut.ends[0] ? jamb(a0, -1) : []),
    ...(cut.ends[1] ? jamb(a1, 1) : []),
  );
}

/**
 * 靠鏡頭那一排的門口：整面牆會擋住店內，店面前緣本來就是一道矮牆。
 * 門直接開在這道矮牆上：矮牆在門口斷開，兩根矮門柱接住兩端，中間是半高的推門。
 * 顏色用各店自己的色票。原點在門口那一格左右置中、前緣矮牆的中線上；
 * 門片的座標以門軸為原點，往店內開。
 */
export function cutawayDoor(colors: Colors): {
  front: Shape;
  leaf: ShopDoorModel['leaves'][number];
} {
  const { wain = '#82634b', cap = '#b57148', red = '#c4563a', lamp = '#cc9636' } = colors;
  const post = (x: number) =>
    fuse(
      put(box(0.14, GATE_HIGH, 0.3, 0.025, wain), { x, y: GATE_HIGH / 2 }),
      put(box(0.2, 0.07, 0.36, 0.025, cap), { x, y: GATE_HIGH + 0.035 }),
      put(ball(0.07, lamp), { x, y: GATE_HIGH + 0.12 }),
    );
  const wide = GATE_POST * 2 - 0.14;
  return {
    front: fuse(
      // 門檻蓋住矮牆斷開的地方，門內一塊腳踏墊
      put(box(GATE_POST * 2, 0.03, 0.34, 0.01, cap), { y: 0.015 }),
      put(box(0.74, 0.02, 0.4, 0.008, cap), { y: 0.01, z: -0.4 }),
      put(box(0.62, 0.028, 0.28, 0.008, red), { y: 0.014, z: -0.4 }),
      post(-GATE_POST),
      post(GATE_POST),
    ),
    leaf: {
      shape: fuse(
        put(box(wide, 0.16, 0.06, 0.015, wain), { x: wide / 2, y: 0.12 }),
        put(box(0.08, 0.3, 0.06, 0.015, wain), { x: 0.04, y: 0.34 }),
        put(box(0.08, 0.3, 0.06, 0.015, wain), { x: wide - 0.04, y: 0.34 }),
        put(box(wide - 0.14, 0.28, 0.03, 0.01, '#bfe0e6'), { x: wide / 2, y: 0.33 }),
        put(box(wide, 0.07, 0.08, 0.02, cap), { x: wide / 2, y: 0.49 }),
        put(box(0.05, 0.05, 0.1, 0.02, lamp), { x: wide - 0.13, y: 0.34 }),
      ),
      hinge: [-GATE_POST + 0.07, 0, 0],
      open: Math.PI / 2,
    },
  };
}
/** 前緣矮牆的中線比門口那一格的中心靠鏡頭多少 */
const RAIL_OFFSET = 0.48;
/** 門柱中心離門口中線多遠 */
const GATE_POST = 0.47;
/** 門柱高度（不含帽和燈），只比前緣矮牆高一點，不擋後面的候位格 */
const GATE_HIGH = 0.52;

/** 把前緣矮牆在門口那一段切掉，地面留著 */
export function gateway(shape: Shape, cell: readonly [number, number], w: number, h: number): Shape {
  const [cx, cy] = cell;
  const half = GATE_POST / TILE;
  const rail = cy + RAIL_OFFSET / TILE;
  return boxCut(
    shape,
    [cx - half, cx + half],
    [rail - 0.23, rail + 0.19],
    0.04,
    Number.POSITIVE_INFINITY,
    w,
    h,
    () => true,
  );
}

export class Theme {
  readonly kit: Kit;
  readonly people = PEOPLE;
  /** 豆豆客人坐著時頭頂 0.98 公尺，和舊客人一樣 */
  readonly tall = 0;
  private readonly shop: Library;
  private readonly hall: Library;
  private readonly tables: Library | null;
  private readonly tools: Library | null;
  private readonly colors: string[];
  private readonly crowd = new Map<string, DollModel>();
  private readonly bean: GuestPlan;

  constructor(
    base: Kit,
    private readonly id: string,
    private readonly plan: ShopPlan,
    private readonly from: Sources,
  ) {
    if (from.tools) {
      const overrides: Record<string, string> = { ...from.tools.book.palette };
      for (const k of KIT_MATCH_KEYS) {
        const hex = plan.palette?.[k];
        if (hex) overrides[k] = hex;
      }
      this.kit = new ThemeKit(base, overrides, '#8f9f76');
    } else {
      const shopOverrides: Record<string, string> = {};
      for (const k of KIT_MATCH_KEYS) {
        const hex = plan.palette?.[k];
        if (hex) shopOverrides[k] = hex;
      }
      this.kit = Object.keys(shopOverrides).length > 0 ? new ThemeKit(base, shopOverrides) : base;
    }
    const hallVenue = from.dining.book.venues?.[plan.venue] ? plan.venue : 'alley-diner';
    this.tools = from.tools ? new Library(from.tools) : null;
    this.shop = new Library(from.shop, plan.venue, plan.palette);
    this.hall = new Library(from.dining, hallVenue, plan.hall);
    this.tables = from.tables ? new Library(from.tables, hallVenue, plan.hall) : null;
    this.bean = from.guests.book.guests.bean!;
    this.colors = Object.keys(this.bean.colors);
  }

  /** 客人的顏色跟著單號走；單號是伺服器給的，每個人看到的顏色都一樣 */
  colorOf(seed: number): string {
    return this.colors[Math.abs(Math.trunc(seed)) % this.colors.length]!;
  }
  guest(color: string, pose: GuestPose): Shape {
    let model = this.crowd.get(color);
    if (!model) {
      const pal = { ...this.bean.palette, ...this.bean.colors[color]?.palette };
      const mine = this.from.guests.parts.filter((p) => p.extras.var === 'bean');
      model = jointed(mine, (p) => painted(p, pal, this.bean.gloss));
      this.crowd.set(color, model);
    }
    return posed(this.bean, model, pose, this.people);
  }

  /** 疊著的盤子：水槽受水龍頭和瀝水架限制；盤架與其他廚房檯面放大，手機畫面才一眼找得到 */
  stack(s: Station, dirty: boolean): number {
    if (s.kind === 'sink') return dirty ? SINK_DIRTY_SCALE : SINK_CLEAN_SCALE;
    return KITCHEN_PLATE_SCALE;
  }

  /** 櫃子本來就在店面裡，這裡只補上面的東西；水槽、垃圾桶、輸送帶和未烘焙的爐子是整座 */
  private equipment(s: Station, venue: VenueId): Shape {
    const piece = (name: string) => (this.tools ? this.tools.get(name) : this.kit.piece(name, venue));
    const onTop = (name: string) => keepFaces(piece(name), (low, high) => low >= 0.5185 && high > 0.525);
    switch (s.kind) {
      case 'board':
        return choppingBoard();
      case 'box': {
        // 白白一團、顏色相近的那幾種換成專屬擺法，其他照舊堆食材（問題 81）
        const bin = binShape(s.item!);
        if (bin) return fuse(onTop('crate'), binOnCrate(bin));
        const food = foodShape(this.kit, s.item!);
        const pile = this.tools ? PILE : PILE_LITE;
        return fuse(
          onTop('crate'),
          ...pile.map(([x, y, z, size], k) => put(food, { x, y: 0.565 + y, z, ry: k * 1.3, s: size })),
        );
      }
      case 'plates':
        // 原盤子位不放托盤／盤架，就是一般檯面
        return EMPTY;
      case 'bowls':
        return put(box(0.56, 0.026, 0.56, 0.015, '#c9dde6'), { y: 0.525 });
      case 'dispenser': {
        // 可樂機和冰淇淋機在店面模型裡已經擺好，再疊一台就穿模；其他飲料每種一台自己的樣子
        const item = s.stock?.item ?? s.item;
        const baked = item === 'cola' || item === 'ice-cream';
        return fuse((!baked && dispenserShape(item)) || EMPTY, pairPlate(s));
      }
      case 'cooler':
        return coolerCabinet(s.stock?.item ?? s.item, s.stock?.pairIdx ?? 0);
      case 'supply':
        return supplyRack(s.stock?.item, s.stock?.pairIdx ?? 1);
      case 'assemble':
        return assembleMat();
      case 'prep':
        return prepTray();
      case 'stall':
        return stallRack();
      case 'curb':
        return scooterShape();
      case 'dumbwaiter':
        // 1-5／1-6 送菜梯井道已烘焙在店面 GLB 裡
        return EMPTY;
      case 'breading':
        return put(breadingShape(this.kit), { y: TOP });
      case 'serve':
        // 出餐檯原本只是空檯面：放上和基本廚房同一組單架、鈴鐺和墊子
        return keepFaces(this.kit.piece('pass_bell', venue), (low, high) => low >= 0.5185 && high > 0.525);
      case 'sink':
        return piece('sink');
      case 'trash':
        return piece('bin');
      case 'belt':
        return this.tools ? EMPTY : this.kit.piece('belt', venue);
      case 'stove': {
        if (s.item === 'pour') return drinks();
        const stove = {
          boil: 'stove_pot',
          stirfry: 'stove_wok',
          grill: 'stove_grill',
          fry: 'stove_fry',
        }[s.item ?? ''];
        return stove ? fuse(this.kit.piece(stove, venue), stoveTrim(s.item!)) : EMPTY;
      }
      default:
        return EMPTY;
    }
  }

  private doorOf(
    door: ShopDoorPlan,
    w: number,
    h: number,
    colors: Colors,
  ): { front: Shape; model: ShopDoorModel } | null {
    if (door.front === 'cutaway') {
      const built = cutawayDoor(colors);
      const [x, z] = [worldX(w, door.cell[0]), worldZ(h, door.cell[1]) + RAIL_OFFSET];
      return {
        front: put(built.front, { x, z }),
        model: { x, z, yaw: 0, view: EMPTY, glow: EMPTY, leaves: [built.leaf] },
      };
    }
    const doors = this.from.dining.book.doors;
    const plan = doors?.[this.plan.venue] ?? Object.values(doors ?? {}).find((d) => d.front === door.front);
    if (!plan) return null;
    const [dx, dy] = door.cell;
    const yaw = ((door.yaw ?? 0) * Math.PI) / 180;
    return {
      front: put(this.hall.get(plan.front), { x: worldX(w, dx), z: worldZ(h, dy), ry: yaw }),
      model: {
        x: worldX(w, dx),
        z: worldZ(h, dy),
        yaw,
        view: this.hall.get(plan.view),
        glow: this.hall.get(plan.glow),
        leaves: plan.leaves.map((l) => ({
          shape: this.hall.get(l.node),
          hinge: l.hinge,
          open: (l.open * Math.PI) / 180,
        })),
      },
    };
  }

  /**
   * 一張桌子的模型，擺在地圖上它佔的那幾格。模型都是橫的，直的桌子要轉 90 度（問題 44）；
   * 轉成正面朝西：直的長桌靠右邊的窗，客人坐在左邊。
   */
  table(level: LevelDef, t: TableDef, tid = -1): Shape {
    const [tw, th] = t.size;
    const isFeast = Boolean(level.feast && tid === level.feast.table);
    const bigNode = this.from.tables?.book.tables?.[`${t.kind}:${tw}x${th}`]?.[this.plan.venue];
    const playerSeating = level.seating?.mode === 'player';
    // 這種桌子剛好有同場地、同大小的模型就用它（4-3 吧檯、4-5 長桌；問題 44）
    const node = this.from.dining.book.items?.[`table_${t.kind}`];
    const fits =
      node?.venue === this.plan.venue &&
      node.tiles[0] === Math.max(tw, th) &&
      node.tiles[1] === Math.min(tw, th);
    const needsCustom =
      !bigNode && (isFeast || playerSeating || t.kind === 'solo' || ((tw > 1 || th > 1) && !fits));
    const cloth = this.kit.palette(level.venue).pal.awning ?? '#ef6a52';
    const shape = needsCustom
      ? multiTableShape(t, isFeast ? '#b8252a' : cloth, playerSeating && !isFeast)
      : bigNode && this.tables
        ? this.tables.get(bigNode)
        : this.hall.get(`table_${t.kind}`);
    return put(shape, {
      x: worldX(level.map[0]!.length, t.at[0] + (tw - 1) / 2),
      z: worldZ(level.map.length, t.at[1] + (th - 1) / 2),
      ry: !bigNode && !needsCustom && th > tw ? -Math.PI / 2 : 0,
      // 模型比盤子擺放用的桌面窄（吧檯 0.60，桌面 0.67）就加寬到一樣，盤子不會超出桌緣
      s: [1, 1, fits && !needsCustom ? Math.max(1, (Math.min(tw, th) * TILE - 0.08) / node.size[1]!) : 1],
    });
  }

  build(level: LevelDef, map: LevelMap): ShopModel {
    const { w, h } = map.grid;
    const { hall, plan, id, shop } = this;
    const hallVenue = this.from.dining.book.venues?.[plan.venue] ? plan.venue : 'alley-diner';
    const place = (shape: Shape, x: number, y: number, ry = 0) =>
      put(shape, { x: worldX(w, x), z: worldZ(h, y), ry });
    const tableAt = new Map<number, { kind: string; sizeKey: string }>();
    const tableList = (level.tables ?? []).map((t, tid) => {
      const [tx, ty] = t.at;
      const sizeKey = `${t.kind}:${t.size[0]}x${t.size[1]}`;
      for (let dy = 0; dy < t.size[1]; dy++)
        for (let dx = 0; dx < t.size[0]; dx++)
          tableAt.set((ty + dy) * w + tx + dx, { kind: t.kind, sizeKey });
      return { t, shape: this.table(level, t, tid) };
    });

    const rawZones: readonly ShopZonePlan[] = plan.zones ?? [
      { node: `shop_${id}`, name: id, rect: [0, 0, w, h], floor: plan.floor ?? [] },
    ];
    // 1-5／1-6／2-6 模型 json 的 zones 順序是 [1F, 2F]，但遊戲 screens 順序是 [2F, 1F]；
    // 依 rect 對齊 screens 順序，確保 PlayView.showZone(screenIndex) 不會上下顛倒
    const zonePlans =
      rawZones.length > 1 && level.screens && level.screens.length === rawZones.length
        ? level.screens.map((sr) => rawZones.find((z) => z.rect.every((v, i) => v === sr[i])) ?? rawZones[0]!)
        : rawZones;
    const stairs = level.map.some((row) => row.includes('X'));
    const multi = zonePlans.length > 1;
    const zones = zonePlans.map((z, k): ShopZoneModel => {
      const own = multi ? drawnRect(z.rect, k, w, h, stairs) : ([0, 0, w, h] as const);
      const still = [shop.get(z.node), shop.get(`${z.node}_out`)];
      for (const [name, x, zz, yaw] of z.floor ?? [])
        still.push(put(hall.get(name), { x, z: zz, ry: (yaw * Math.PI) / 180 }));
      for (const hc of map.hostCells ?? []) {
        const hx = hc % w;
        const hy = Math.floor(hc / w);
        if (!multi || inRect(own, hx, hy)) still.push(place(hostMat(), hx, hy));
      }
      if (multi && level.doors) {
        const axis = level.screens && level.screens[1]![0] !== level.screens[0]![0] ? 'x' : 'y';
        for (const [mx, my] of level.doors) {
          // 1-5／1-6／2-6 樓梯已烘焙在店面 GLB 裡，不要蓋上門墊
          if (level.map[my]?.[mx] === 'X') continue;
          if (inRect(own, mx, my)) still.push(place(doorMat(axis), mx, my));
        }
      }
      for (const { t, shape } of tableList) {
        const [tx, ty] = t.at;
        let visible = !multi;
        for (let dy = 0; dy < t.size[1] && !visible; dy++)
          for (let dx = 0; dx < t.size[0] && !visible; dx++)
            if (inRect(own, tx + dx, ty + dy)) visible = true;
        if (visible) still.push(shape);
      }
      for (const s of map.stations) {
        if (multi && !inRect(own, s.x, s.y)) continue;
        if (s.kind === 'chair') {
          const info = tableAt.get(s.tableCell ?? -1) ?? { kind: 'square', sizeKey: 'square:1x1' };
          const seat =
            this.from.tables?.book.seats?.[info.sizeKey]?.[plan.venue] ??
            this.from.dining.book.seats?.[info.kind]?.[hallVenue] ??
            'seat_round';
          still.push(place(hall.get(seat), s.x, s.y, seatFacingYaw(map, s)));
        } else {
          const eq = this.equipment(s, level.venue);
          if (eq.i.length === 0) continue;
          const ry =
            s.kind === 'belt'
              ? BELT_DIR[s.dir ?? 2]!
              : s.kind === 'curb' || facesCamera(s)
                ? 0
                : facing(map, s.x, s.y);
          still.push(place(eq, s.x, s.y, ry));
        }
      }
      let doorModel: ShopDoorModel | null = null;
      let body = fuse(...still);
      if (plan.door && (plan.door.zone ?? 0) === k) {
        const builtDoor = this.doorOf(plan.door, w, h, { ...plan.palette, ...z.palette });
        if (builtDoor) {
          if (plan.door.front === 'cutaway') body = gateway(body, plan.door.cell, w, h);
          body = fuse(body, builtDoor.front);
          doorModel = builtDoor.model;
        }
      }
      const fade = shop.raw(`${z.node}_shade`);
      const low = LOW_WALLS[id];
      const gap = OPENINGS[id];
      const open = (part: Shape): Shape => (gap ? opened(part, gap, w, h) : part);
      const cut = (part: Shape): Shape => (low ? lowered(open(part), low, w, h) : open(part));
      const hatch = SERVE_CUTS[id];
      // 外帶窗口（問題 93）：檯面和機器在店內，不在窗洞那一塊裡
      const serve = (part: Shape): Shape => (hatch ? carved(part, hatch, w, h) : part);
      const fixed = serve(open(body));
      const walls = serve(cut(shop.get(`${z.node}_walls`)));
      // 窗台只放在畫得到那一段牆的區
      const [ox, oy, rw, rh] = own;
      const framed =
        hatch &&
        hatch.cols[1] > ox - 0.5 &&
        hatch.cols[0] < ox + rw - 0.5 &&
        hatch.rows[1] > oy - 0.5 &&
        hatch.rows[0] < oy + rh - 0.5;
      return {
        still: framed
          ? fuse(fixed, serveFrame(hatch, w, h, { ...this.from.shop.book.palette, ...plan.palette }))
          : fixed,
        walls,
        glass: serve(cut(shop.get(`${z.node}_glass`))),
        shade: fade
          ? {
              p: fade.p,
              n: fade.n,
              i: fade.i,
              c: fade.p.map((_, j) => fade.tag?.[Math.floor(j / 3) * 4] ?? 1),
            }
          : EMPTY,
        door: doorModel,
      };
    });
    return { zones };
  }
}
