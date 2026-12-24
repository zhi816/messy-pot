import type { LevelDef, LevelMap, Station, VenueId } from '../../../shared/levels/types.ts';
import { parsePart, splitMix } from '../../../shared/recipes.ts';
import { seatFacingYaw } from '../model/guests.ts';
import { facing } from '../model/seats.ts';
import { TILE, worldX, worldZ } from '../model/view.ts';
import { type ChefModel, LIMBS, type Limb } from './chef-model.ts';
import { foodShape } from './food.ts';
import { Kit, type Palette, type Part } from './kit.ts';
import { EMPTY, fuse, keepFaces, keepNear, put, rgb, type Shape } from './shape.ts';
import { STRETCH, stretched } from './shop-stretch.ts';

/**
 * 新一套模型的上色和組裝。檔案怎麼來見 theme.ts，這裡只有計算，單元測試可以直接用。
 * 顏色都在 json 裡，模型只記「這一點是什麼」：
 * - 店面、桌椅、食物：（暗角, 色票編號 / 63, 往第二個顏色混多少）
 * - 公仔、客人：（暗角, 往第二個顏色混多少），色票寫在零件名稱旁邊
 */

type Colors = Readonly<Record<string, string>>;
type Gloss = Readonly<Record<string, number>>;
type Triple = readonly [number, number, number];

/** 店面、桌椅、食物的色票本 */
export interface Book {
  slots: readonly string[];
  palette: Colors;
  blend: Colors;
  gloss: Gloss;
  venues?: Readonly<Record<string, Colors>>;
  /** 桌椅才有：哪種桌子在哪個場地配哪張椅子 */
  seats?: Readonly<Record<string, Readonly<Record<string, string>>>>;
  /** 桌椅才有：每個場地的門 */
  doors?: Readonly<Record<string, DoorPlan>>;
}
interface DoorPlan {
  front: string;
  view: string;
  glow: string;
  leaves: readonly { node: string; hinge: Triple; open: number }[];
}
export interface DollBook {
  palettes: Readonly<Record<string, Colors>>;
  gloss: Readonly<Record<string, Gloss>>;
  stride: Readonly<Record<string, number>>;
  lift: Readonly<Record<string, number>>;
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
export interface ShopPlan {
  venue: string;
  map: readonly string[];
  cells: readonly [number, number];
  door: { cell: readonly [number, number] };
  floor: readonly (readonly [string, number, number, number])[];
}
interface Source<B> {
  parts: readonly Part[];
  book: B;
}
export interface Sources {
  shop: Source<Book>;
  /** 店面那邊做來擺著看的披薩、麵團、起司；正式的食材做好前先用 */
  fillers: Source<Book>;
  /** 第二版廚具：水龍頭和瀝水架、食材箱、砧板、盤架、垃圾桶 */
  tools: Source<Book>;
  dining: Source<Book>;
  foods: Source<Book>;
  dolls: Source<DollBook>;
  guests: Source<GuestBook>;
}

/** 照不到光的地方偏暖，不是偏灰 */
const DARK: Triple = [0.68, 0.51, 0.46];

/** 一塊零件上色。of：這個頂點的兩個顏色、兩個亮度、混多少 */
function shaded(
  part: Part,
  of: (v: number) => { a: Triple; b: Triple; ga: number; gb: number; mix: number },
): Shape {
  const n = part.p.length / 3;
  const c = new Float32Array(n * 3);
  const g = new Float32Array(n);
  for (let v = 0; v < n; v++) {
    const open = part.tag?.[v * 4] ?? 1;
    const { a, b, ga, gb, mix } = of(v);
    for (let k = 0; k < 3; k++)
      c[v * 3 + k] = (a[k]! + (b[k]! - a[k]!) * mix) * (DARK[k]! + (1 - DARK[k]!) * open);
    g[v] = ga + (gb - ga) * mix;
  }
  return { p: part.p, n: part.n, i: part.i, c, g };
}

/** 店面、桌椅、食物：上好色的零件，要用到才算 */
class Library {
  private readonly parts: ReadonlyMap<string, Part>;
  private readonly made = new Map<string, Shape>();
  private readonly table: { a: Triple; b: Triple; ga: number; gb: number }[];

  constructor({ parts, book }: Source<Book>, venue?: string) {
    this.parts = new Map(parts.map((p) => [p.name, p]));
    const pal = { ...book.palette, ...(venue && book.venues?.[venue]) };
    this.table = book.slots.map((slot) => {
      const second = book.blend[slot];
      const ga = book.gloss[slot] ?? 0;
      return {
        a: rgb(pal[slot] ?? '#ff00ff'),
        b: rgb(pal[second ?? slot] ?? '#ff00ff'),
        ga,
        gb: second ? (book.gloss[second] ?? ga) : ga,
      };
    });
  }
  has(name: string): boolean {
    return this.parts.has(name);
  }
  raw(name: string): Part | undefined {
    return this.parts.get(name);
  }
  get(name: string): Shape {
    let shape = this.made.get(name);
    if (!shape) {
      const part = this.parts.get(name);
      shape = part
        ? shaded(part, (v) => ({
            ...this.table[Math.round((part.tag?.[v * 4 + 1] ?? 0) * 63)]!,
            mix: part.tag?.[v * 4 + 2] ?? 0,
          }))
        : EMPTY;
      this.made.set(name, shape);
    }
    return shape;
  }
}

/** 公仔和客人的一塊零件：整塊兩個顏色 */
function painted(part: Part, pal: Colors, gloss: Gloss): Shape {
  const { slot = '', slot2 = slot } = part.extras;
  const pair = {
    a: rgb(pal[slot] ?? '#ff00ff'),
    b: rgb(pal[slot2] ?? '#ff00ff'),
    ga: gloss[slot] ?? 0,
    gb: gloss[slot] ?? 0,
  };
  return shaded(part, (v) => ({ ...pair, mix: part.tag?.[v * 4 + 1] ?? 0 }));
}

/** 會各自轉動的幾塊，多一塊閉著的眼睛 */
export type DollModel = ChefModel & Record<'lids', ChefModel[Limb]>;
const JOINTS = [...LIMBS, 'lids'] as const;
export interface Doll {
  model: DollModel;
  /** 腳擺多大、頭往上抬多少（弧度） */
  stride: number;
  lift: number;
}

function jointed(parts: readonly Part[], paint: (p: Part) => Shape): DollModel {
  const out = {} as DollModel;
  for (const joint of JOINTS) {
    const mine = parts.filter((p) => p.extras.group === joint);
    out[joint] = {
      shape: mine.length > 0 ? fuse(...mine.map(paint)) : EMPTY,
      pivot: mine[0]?.pivot ?? [0, 0, 0],
    };
  }
  return out;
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

/** 麵團是烤前的麥色、起司是亮白色，箱子裡和食譜欄都要一眼分得出來 */
const DOUGH: Colors = { petalB: '#dcae6c', gold: '#c48a45' };
const CHEESE: Colors = { trim: '#ffffff', trimDeep: '#dfe6e6' };
/** 食材箱裡怎麼擺：[x, y, z, 大小]。麵團是幾塊扁的大餅，起司是一堆小圓球 */
type Pile = readonly (readonly [number, number, number, number])[];
const PILES: Readonly<Record<string, Pile>> = {
  dough: [
    [-0.13, 0, -0.1, 1.15],
    [0.13, 0, -0.1, 1.15],
    [-0.13, 0, 0.11, 1.15],
    [0.13, 0, 0.11, 1.15],
    [0, 0.06, 0.01, 1.25],
  ],
  mozzarella: [
    ...[-0.19, 0, 0.19].flatMap((x) => [-0.13, 0.13].map((z) => [x, 0.01, z, 0.98] as const)),
    [-0.095, 0.05, 0, 0.98],
    [0.095, 0.05, 0, 0.98],
  ],
};
const PILE: Pile = [
  [-0.13, 0.025, -0.1, 1.1],
  [0.13, 0.025, -0.1, 1.1],
  [-0.13, 0.025, 0.11, 1.1],
  [0.13, 0.025, 0.11, 1.1],
  [0, 0.085, 0.01, 1.25],
];

/** 披薩的半徑本來是 0.2 公尺，縮到盤子和窯都放得下 */
const PIZZA = 0.85;
/** 三片排成一圈的第 k 片 */
const spot = (k: number, far: number, y: number) => {
  const t = (k / 3) * Math.PI * 2 + 0.5;
  return { x: Math.cos(t) * far, y, z: Math.sin(t) * far };
};

/** 這一關用的素材：有新模型的用新的，其他照舊 */
class ThemeKit extends Kit {
  constructor(
    base: Kit,
    private readonly foods: Library,
    private readonly fillers: Library,
    private readonly tools: Colors,
  ) {
    super(base.made);
  }
  /** 端在手上和桌上的盤子：半徑 0.2 公尺，剛好放得下披薩 */
  override readonly plate = 1.2;
  override palette(venue: VenueId): Palette {
    const { pal, light } = super.palette(venue);
    const tools = Object.fromEntries(Object.entries(this.tools).map(([k, hex]) => [k, lit(hex)]));
    return { pal: { ...pal, ...tools }, bg: '#8f9f76', light };
  }
  /** 披薩相關的料。整箱那幾塊裡挑一塊出來當單顆 */
  override food(part: string): Shape | null {
    const { process, item } = parsePart(part);
    const [base, ...toppings] = splitMix(item);
    if (base === 'mozzarella') return this.one('fill_cheese', 0.95);
    if (base === 'mozzarella+') {
      const slice = put(this.one('fill_cheese', 0.95), { s: [0.72, 0.3, 0.72] });
      return fuse(...[0, 1, 2].map((k) => put(slice, spot(k, 0.052, k * 0.008))));
    }
    if (base !== 'dough') return null;
    if (toppings.length > 1 || process)
      return put(this.fillers.get(process ? 'fill_pizza' : 'fill_pizza_raw'), { s: PIZZA });
    const dough = this.one('fill_dough', 1);
    if (toppings.length === 0) return put(dough, { s: [1.3, 0.72, 1.3] });
    // 還沒放齊：壓平的麵團，上面是放好的那樣料
    return fuse(put(dough, { s: [2.1, 0.3, 2.1] }), put(foodShape(this, toppings[0]!), { y: 0.028 }));
  }
  /** 那一箱左前方的那一塊，移到正中間 */
  private one(name: string, spread: number): Shape {
    const [x, z] = [-0.1 * spread, 0.09 * spread];
    const near = keepNear(this.fillers.get(name), x, z, 0.0745);
    return put(near, { x: -x, z: -z });
  }
  override item(name: string): Shape {
    return this.foods.has(name) ? this.foods.get(name) : super.item(name);
  }
}

export interface ShopModel {
  /** 櫃子、地板、桌椅、設備 */
  still: Shape;
  /** 四面的牆：不投影，不然半間店都是暗的 */
  walls: Shape;
  glass: Shape;
  shade: Shape;
  door: {
    x: number;
    z: number;
    view: Shape;
    glow: Shape;
    leaves: readonly { shape: Shape; hinge: Triple; open: number }[];
  };
}

/** 座位 → 公仔。玩家目前的造型裡沒有這幾個角色可以選，先照座位排，同一桌的人不會一樣 */
const CAST = ['egg', 'mushroom', 'tomato', 'sprout', 'icecream'] as const;

export class Theme {
  readonly kit: Kit;
  /** 玩家和客人整體縮成幾倍：走道看起來不擠，兩邊還是差不多大。桌椅和檯面不縮 */
  readonly people = 0.9;
  /** 豆豆客人坐著時頭頂 0.98 公尺，和舊客人一樣 */
  readonly tall = 0;
  private readonly shop: Library;
  private readonly hall: Library;
  private readonly tools: Library;
  private readonly cast = new Map<string, Doll>();
  private readonly colors: string[];
  private readonly crowd = new Map<string, DollModel>();
  private readonly bean: GuestPlan;

  constructor(
    base: Kit,
    private readonly id: string,
    private readonly plan: ShopPlan,
    private readonly from: Sources,
  ) {
    const { parts, book } = from.fillers;
    const fillers = { ...book, palette: { ...book.palette, ...DOUGH, ...CHEESE } };
    this.kit = new ThemeKit(
      base,
      new Library(from.foods),
      new Library({ parts, book: fillers }, plan.venue),
      from.tools.book.palette,
    );
    this.tools = new Library(from.tools);
    this.shop = new Library(from.shop, plan.venue);
    this.hall = new Library(from.dining, plan.venue);
    this.bean = from.guests.book.guests.bean!;
    this.colors = Object.keys(this.bean.colors);
  }

  doll(seat: number): Doll {
    const who = CAST[((seat % CAST.length) + CAST.length) % CAST.length]!;
    let doll = this.cast.get(who);
    if (!doll) {
      const { parts, book } = this.from.dolls;
      const pal = book.palettes[who] ?? {};
      const mine = parts.filter(({ extras: { cat, var: part } }) => {
        if (cat === 'base') return true;
        // 戴著帽子：用壓在帽子下的那一頂頭髮
        return part === who && cat !== 'hairbare' && cat !== 'hairtop';
      });
      doll = {
        model: jointed(mine, (p) => painted(p, pal, book.gloss[p.extras.var ?? ''] ?? {})),
        stride: book.stride[who] ?? 1,
        lift: book.lift[who] ?? 0.12,
      };
      this.cast.set(who, doll);
    }
    return doll;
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

  /** 疊著的盤子比端在手上的小，水龍頭、水面和瀝水架才露得出來 */
  stack(s: Station, dirty: boolean): number {
    if (s.kind === 'sink') return dirty ? 0.62 : 0.57;
    return s.kind === 'plates' ? 0.68 : 1;
  }

  /** 櫃子本來就在店面裡，這裡只補上面的東西；水槽和垃圾桶是整座 */
  private equipment(s: Station): Shape {
    const { tools } = this;
    const onTop = (name: string) => keepFaces(tools.get(name), (low, high) => low >= 0.5185 && high > 0.525);
    switch (s.kind) {
      case 'board':
        return onTop('board');
      case 'box': {
        const food = foodShape(this.kit, s.item!);
        const pile = PILES[s.item!] ?? PILE;
        return fuse(
          onTop('crate'),
          ...pile.map(([x, y, z, size], k) => put(food, { x, y: 0.565 + y, z, ry: k * 1.3, s: size })),
        );
      }
      case 'plates':
        return onTop('plate_rack');
      case 'sink':
        return tools.get('sink');
      case 'trash':
        return tools.get('bin');
      default:
        return EMPTY;
    }
  }

  /** 店面的牆和櫃子。地圖比店面多一排時（見 shop-stretch.ts）加長，back：整間往後移多少才置中 */
  private shell(rows: number): { shop: Library; floor: ShopPlan['floor']; back: number } {
    const { plan, id, from } = this;
    const longer = STRETCH[id];
    if (rows === plan.map.length || !longer) return { shop: this.shop, floor: plan.floor, back: 0 };
    const { cut, after } = longer;
    const { parts, book } = from.shop;
    const mine = parts.filter((p) => p.name.startsWith(`shop_${id}`));
    const long = mine.map((p) => stretched(p, book.slots, cut));
    const row = worldZ(plan.map.length, after);
    const floor = plan.floor.flatMap(([name, x, z, yaw]) => {
      const moved = [name, x, z > cut ? z + TILE : z, yaw] as const;
      return Math.abs(z - row) < 0.01 ? [moved, [name, x, z, yaw] as const] : [moved];
    });
    return { shop: new Library({ parts: long, book }, plan.venue), floor, back: -TILE / 2 };
  }

  build(level: LevelDef, map: LevelMap): ShopModel {
    const { w, h } = map.grid;
    const { hall, plan, id } = this;
    const { shop, floor, back } = this.shell(h);
    const place = (shape: Shape, x: number, y: number, ry = 0) =>
      put(shape, { x: worldX(w, x), z: worldZ(h, y), ry });
    const wall = (name: string) => put(shop.get(`shop_${id}${name}`), { z: back });
    const still = [wall(''), wall('_out')];
    for (const [name, x, z, yaw] of floor)
      still.push(put(hall.get(name), { x, z: z + back, ry: (yaw * Math.PI) / 180 }));
    const kindAt = new Map<number, string>();
    for (const t of level.tables ?? []) {
      const [tx, ty] = t.at;
      for (let dy = 0; dy < t.size[1]; dy++)
        for (let dx = 0; dx < t.size[0]; dx++) kindAt.set((ty + dy) * w + tx + dx, t.kind);
      still.push(place(hall.get(`table_${t.kind}`), tx + (t.size[0] - 1) / 2, ty + (t.size[1] - 1) / 2));
    }
    for (const s of map.stations) {
      if (s.kind === 'chair') {
        const kind = kindAt.get(s.tableCell ?? -1) ?? 'square';
        const seat = this.from.dining.book.seats?.[kind]?.[plan.venue];
        if (seat) still.push(place(hall.get(seat), s.x, s.y, seatFacingYaw(map, s)));
      } else still.push(place(this.equipment(s), s.x, s.y, facing(map, s.x, s.y)));
    }
    const door = this.from.dining.book.doors![plan.venue]!;
    const [dx, dy] = plan.door.cell;
    still.push(place(hall.get(door.front), dx, dy));
    const fade = shop.raw(`shop_${id}_shade`);
    return {
      still: fuse(...still),
      walls: wall('_walls'),
      glass: wall('_glass'),
      shade: fade
        ? {
            p: fade.p.map((v, k) => (k % 3 === 2 ? v + back : v)),
            n: fade.n,
            i: fade.i,
            c: fade.p.map((_, k) => fade.tag?.[Math.floor(k / 3) * 4] ?? 1),
          }
        : EMPTY,
      door: {
        x: worldX(w, dx),
        z: worldZ(h, dy),
        view: hall.get(door.view),
        glow: hall.get(door.glow),
        leaves: door.leaves.map((l) => ({
          shape: hall.get(l.node),
          hinge: l.hinge,
          open: (l.open * Math.PI) / 180,
        })),
      },
    };
  }
}
