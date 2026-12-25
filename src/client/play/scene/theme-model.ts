import type { LevelDef, LevelMap, ScreenRect, Station, VenueId } from '../../../shared/levels/types.ts';
import { seatFacingYaw } from '../model/guests.ts';
import { facing } from '../model/seats.ts';
import { PEOPLE, worldX, worldZ } from '../model/view.ts';
import { type ChefModel, LIMBS, type Limb } from './chef-model.ts';
import { foodShape } from './food.ts';
import { Kit, type Palette, type Part } from './kit.ts';
import { type ColorBook, type Colors, Library, type Source, shaded, type Triple } from './library.ts';
import { box, EMPTY, fuse, keepFaces, put, rgb, type Shape } from './shape.ts';

/**
 * 新一套模型的上色和組裝。檔案怎麼來見 theme.ts，這裡只有計算，單元測試可以直接用。
 * 顏色都在 json 裡，模型只記「這一點是什麼」：
 * - 店面、桌椅、食物：（暗角, 色票編號 / 63, 往第二個顏色混多少）
 * - 公仔、客人：（暗角, 往第二個顏色混多少），色票寫在零件名稱旁邊
 */

type Gloss = Readonly<Record<string, number>>;

/** 店面和桌椅的色票本 */
export interface Book extends ColorBook {
  /** 桌椅才有：哪種桌子在哪個場地配哪張椅子 */
  seats?: Readonly<Record<string, Readonly<Record<string, string>>>>;
  /** 大桌才有：哪種桌子（kind:wxh）在哪個場地用哪個節點 */
  tables?: Readonly<Record<string, Readonly<Record<string, string>>>>;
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
  dolls: Source<DollBook>;
  guests: Source<GuestBook>;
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

/** 雙畫面之間的門墊（和 kitchen.ts 的門墊一樣） */
const doorMat = (): Shape => put(box(0.62, 0.018, 0.62, 0.008, '#d9a877'), { y: 0.01 });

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

/** 第一區多畫 3 格進另一區，才看得到欄杆或出餐口後面的設備與桌椅 */
function ownRectOf(rect: ScreenRect, index: number, w: number, h: number): ScreenRect {
  if (index > 0) return rect;
  const [ox, oy, rw, rh] = rect;
  if (rh < h) return [ox, oy, rw, Math.min(h - oy, rh + 3)];
  if (rw < w) return [ox, oy, Math.min(w - ox, rw + 3), rh];
  return rect;
}

/** 廚房盤架／檯面上盤子的放大倍率（不動 kit.plate 1.2 與客人桌基準 1.0） */
export const KITCHEN_PLATE_SCALE = 1.3;
/** 新店面水槽內盤子的縮放上限，避免穿過水龍頭、水面與瀝水架邊框 */
export const SINK_CLEAN_SCALE = 0.59;
export const SINK_DIRTY_SCALE = 0.68;

/** 座位 → 公仔。玩家目前的造型裡沒有這幾個角色可以選，先照座位排，同一桌的人不會一樣 */
const CAST = ['egg', 'mushroom', 'tomato', 'sprout', 'icecream'] as const;

export class Theme {
  readonly kit: Kit;
  readonly people = PEOPLE;
  /** 豆豆客人坐著時頭頂 0.98 公尺，和舊客人一樣 */
  readonly tall = 0;
  private readonly shop: Library;
  private readonly hall: Library;
  private readonly tables: Library | null;
  private readonly tools: Library | null;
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
    this.tools = from.tools ? new Library(from.tools) : null;
    this.shop = new Library(from.shop, plan.venue, plan.palette);
    this.hall = new Library(from.dining, plan.venue, plan.hall);
    this.tables = from.tables ? new Library(from.tables, plan.venue, plan.hall) : null;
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
        return onTop('board');
      case 'box': {
        const food = foodShape(this.kit, s.item!);
        const pile = this.tools ? PILE : PILE_LITE;
        return fuse(
          onTop('crate'),
          ...pile.map(([x, y, z, size], k) => put(food, { x, y: 0.565 + y, z, ry: k * 1.3, s: size })),
        );
      }
      case 'plates':
        return onTop('plate_rack');
      case 'sink':
        return piece('sink');
      case 'trash':
        return piece('bin');
      case 'belt':
        return this.tools ? EMPTY : this.kit.piece('belt', venue);
      case 'stove': {
        const stove = {
          boil: 'stove_pot',
          stirfry: 'stove_wok',
          grill: 'stove_grill',
          fry: 'stove_fry',
        }[s.item ?? ''];
        return stove ? this.kit.piece(stove, venue) : EMPTY;
      }
      default:
        return EMPTY;
    }
  }

  private doorOf(door: ShopDoorPlan, w: number, h: number): { front: Shape; model: ShopDoorModel } | null {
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

  build(level: LevelDef, map: LevelMap): ShopModel {
    const { w, h } = map.grid;
    const { hall, plan, id, shop } = this;
    const place = (shape: Shape, x: number, y: number, ry = 0) =>
      put(shape, { x: worldX(w, x), z: worldZ(h, y), ry });
    const tableAt = new Map<number, { kind: string; sizeKey: string }>();
    const tableList = (level.tables ?? []).map((t) => {
      const [tx, ty] = t.at;
      const sizeKey = `${t.kind}:${t.size[0]}x${t.size[1]}`;
      for (let dy = 0; dy < t.size[1]; dy++)
        for (let dx = 0; dx < t.size[0]; dx++)
          tableAt.set((ty + dy) * w + tx + dx, { kind: t.kind, sizeKey });
      const bigNode = this.from.tables?.book.tables?.[sizeKey]?.[plan.venue];
      const shape = bigNode && this.tables ? this.tables.get(bigNode) : hall.get(`table_${t.kind}`);
      return { t, shape };
    });

    const zonePlans: readonly ShopZonePlan[] = plan.zones ?? [
      { node: `shop_${id}`, name: id, rect: [0, 0, w, h], floor: plan.floor ?? [] },
    ];
    const multi = zonePlans.length > 1;
    const zones = zonePlans.map((z, k): ShopZoneModel => {
      const own = multi ? ownRectOf(z.rect, k, w, h) : ([0, 0, w, h] as const);
      const still = [shop.get(z.node), shop.get(`${z.node}_out`)];
      for (const [name, x, zz, yaw] of z.floor)
        still.push(put(hall.get(name), { x, z: zz, ry: (yaw * Math.PI) / 180 }));
      if (multi && level.doors) {
        for (const [mx, my] of level.doors) {
          if (inRect(own, mx, my)) still.push(place(doorMat(), mx, my));
        }
      }
      for (const { t, shape } of tableList) {
        const [tx, ty] = t.at;
        let visible = !multi;
        for (let dy = 0; dy < t.size[1] && !visible; dy++)
          for (let dx = 0; dx < t.size[0] && !visible; dx++)
            if (inRect(own, tx + dx, ty + dy)) visible = true;
        if (visible) still.push(place(shape, tx + (t.size[0] - 1) / 2, ty + (t.size[1] - 1) / 2));
      }
      for (const s of map.stations) {
        if (multi && !inRect(own, s.x, s.y)) continue;
        if (s.kind === 'chair') {
          const info = tableAt.get(s.tableCell ?? -1) ?? { kind: 'square', sizeKey: 'square:1x1' };
          const seat =
            this.from.tables?.book.seats?.[info.sizeKey]?.[plan.venue] ??
            this.from.dining.book.seats?.[info.kind]?.[plan.venue];
          if (seat) still.push(place(hall.get(seat), s.x, s.y, seatFacingYaw(map, s)));
        } else {
          const eq = this.equipment(s, level.venue);
          if (eq.i.length === 0) continue;
          const ry = s.kind === 'belt' ? BELT_DIR[s.dir ?? 2]! : facing(map, s.x, s.y);
          still.push(place(eq, s.x, s.y, ry));
        }
      }
      let doorModel: ShopDoorModel | null = null;
      if (plan.door && (plan.door.zone ?? 0) === k) {
        const builtDoor = this.doorOf(plan.door, w, h);
        if (builtDoor) {
          still.push(builtDoor.front);
          doorModel = builtDoor.model;
        }
      }
      const fade = shop.raw(`${z.node}_shade`);
      return {
        still: fuse(...still),
        walls: shop.get(`${z.node}_walls`),
        glass: shop.get(`${z.node}_glass`),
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
