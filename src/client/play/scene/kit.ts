import type { VenueId } from '../../../shared/levels/types.ts';
import { ingredientOf, parsePart, splitMix } from '../../../shared/recipes.ts';
import type { Part as Parts } from '../../../shared/sim/types.ts';
import type { Cast } from './cast.ts';
import { type ColorBook, Library, type Source } from './library.ts';
import { EMPTY, fuse, put, recolor, rgb, type Shape } from './shape.ts';

/**
 * 從 GLB 讀進來的零件。檔案裡沒有顏色，只有「這塊是什麼」：
 * 廚房和食材的頂點帶著（烘焙好的明暗, 色票編號 / 63），舊客人的零件整塊同一個色票。
 */
export interface Part {
  name: string;
  p: Float32Array;
  n: Float32Array;
  i: Uint32Array;
  /** 每頂點 4 個數：明暗、色票、混到第二個顏色多少（只有新一套模型有）、－ */
  tag?: Float32Array;
  extras: Readonly<Record<string, string>>;
  /** 轉動的支點（角色的頭、手、腳） */
  pivot: readonly [number, number, number];
}

export interface Palette {
  pal: Readonly<Record<string, string>>;
  bg: string;
  light: string;
}

/** assets/glb/manifest.json 裡用得到的部分 */
export interface Manifest {
  files: {
    'kitchen/kitchen-kit-lite.glb': { slots: string[]; venues: Record<string, Palette> };
    'ingredients/items.glb': { slots: string[]; palette: Record<string, string> };
  };
}

/** assets/glb/ingredients/foods.json：新一套食物的顏色，和「這份料用哪幾塊模型」 */
export interface FoodBook extends ColorBook {
  /** 食材代號 → 疊在同一個原點的幾塊，由下往上。待烤的披薩是餅皮加上每一樣料 */
  parts: Readonly<Record<string, readonly string[]>>;
  /** 放在 1.2 倍的盤子上要墊多高；沒寫就照一般的高度 */
  items: Readonly<Record<string, { lift?: number }>>;
}

/** 場地 → 素材裡的配色，再換掉幾個顏色。素材的 night 配色留給之後的夜市 */
const VENUE_LOOK: Readonly<Record<VenueId, { base: string; bg?: string; pal?: Record<string, string> }>> = {
  'corner-pizza': { base: 'seaside' },
  'bay-buffet': { base: 'cosy' },
  'alley-diner': { base: 'cosy' },
  'breakfast-shop': { base: 'seaside' },
  'granny-buffet': {
    base: 'cosy',
    bg: '#e9edd2',
    pal: {
      floorA: '#f5edd6',
      floorB: '#d5e2c0',
      base: '#c9b98d',
      baseDark: '#a8996d',
      wall: '#f7f0d2',
      wainscot: '#8fc09b',
      wainTop: '#78ab85',
      cab: '#f2bd62',
      cabDoor: '#f8d693',
      top: '#f1e4c6',
      knob: '#8a6236',
      stove: '#5fa08a',
      awning: '#4fa35e',
      woodDark: '#a9824f',
    },
  },
};

const tint = (part: Part, slots: readonly string[], pal: Readonly<Record<string, string>>, swap: boolean) => {
  const table = slots.map((s) => rgb(pal[s] ?? '#ff00ff'));
  const c = new Float32Array(part.p.length);
  for (let v = 0; v < part.p.length / 3; v++) {
    const light = 0.42 + 0.58 * (part.tag?.[v * 4] ?? 1);
    let slot = Math.round((part.tag?.[v * 4 + 1] ?? 0) * 63);
    if (swap && slot < 2) slot = 1 - slot;
    const color = table[slot] ?? table[0]!;
    for (let k = 0; k < 3; k++) c[v * 3 + k] = color[k]! * light;
  }
  return { p: part.p, n: part.n, i: part.i, c } satisfies Shape;
};

/** 上好色、可以直接擺的素材 */
export class Kit {
  private readonly kitchen: ReadonlyMap<string, Part>;
  private readonly items: ReadonlyMap<string, Part>;
  private readonly itemShapes = new Map<string, Shape>();
  /** 舊客人的零件（old-guests.ts） */
  readonly oldGuests: readonly Part[];
  /** 玩家可以選的公仔 */
  readonly cast: Cast;
  /** 盤子模型放大幾倍：半徑 0.2 公尺，剛好放得下披薩 */
  readonly plate: number = 1.2;
  private readonly manifest: Manifest;
  private readonly foods: Library;
  private readonly foodBook: FoodBook;

  constructor(
    /** 做這一套用的零件，主題要換掉其中幾樣時再用一次 */
    readonly made: readonly [
      kitchen: readonly Part[],
      items: readonly Part[],
      oldGuests: readonly Part[],
      manifest: Manifest,
      foods: Source<FoodBook>,
      cast: Cast,
    ],
  ) {
    const [kitchen, items, oldGuests, manifest, foods, cast] = made;
    this.foods = new Library(foods);
    this.foodBook = foods.book;
    this.oldGuests = oldGuests;
    this.cast = cast;
    this.manifest = manifest;
    this.kitchen = new Map(kitchen.map((p) => [p.name, p]));
    this.items = new Map(items.map((p) => [p.name, p]));
  }

  palette(venue: VenueId): Palette {
    const all = this.manifest.files['kitchen/kitchen-kit-lite.glb'].venues;
    const look = VENUE_LOOK[venue];
    const base = all[look.base] ?? Object.values(all)[0]!;
    return { ...base, bg: look.bg ?? base.bg, pal: { ...base.pal, ...look.pal } };
  }

  /** swap：地板的兩個顏色對調，排成棋盤格 */
  piece(name: string, venue: VenueId, swap = false): Shape {
    const part = this.kitchen.get(name);
    if (!part) return EMPTY;
    return tint(
      part,
      this.manifest.files['kitchen/kitchen-kit-lite.glb'].slots,
      this.palette(venue).pal,
      swap,
    );
  }

  /** 這份料的新模型；還沒做的回傳 null，用 food.ts 的 */
  food(part: Parts): Shape | null {
    const names = this.foodBook.parts[part];
    if (names) return fuse(...names.map((name) => this.foods.get(name)));
    // 兩段烘烤披薩（4-7／4-9）：不改 .glb，以既有餅底與配料模型組合出淺金黃微澎預烤餅底與成品
    if (part === 'bake(dough)') {
      return put(recolor(this.foods.get('item_pizza_base'), '#e8b96a'), { s: [1.02, 1.18, 1.02] });
    }
    const { process, item } = parsePart(part);
    const pieces = splitMix(item);
    if (pieces[0] === 'bake(dough)') {
      if (process === 'bake') {
        const normalized = `bake(${['dough', ...pieces.slice(1)].join('&')})`;
        const base = this.foodBook.parts[normalized];
        return base ? put(fuse(...base.map((n) => this.foods.get(n))), { s: [1.01, 1.05, 1.01] }) : null;
      }
      const crust = put(recolor(this.foods.get('item_pizza_base'), '#e8b96a'), { s: [1.02, 1.18, 1.02] });
      const tops = pieces.slice(1).map((p) => this.foods.get(`item_pizza_top_${ingredientOf(p)}`));
      return fuse(crust, ...tops);
    }
    return null;
  }
  /** 這份料放在盤子上要墊多高：披薩比盤子的平底大，要架在盤邊上 */
  foodLift(part: Parts): number | undefined {
    const direct = this.foodBook.parts[part];
    const [first] =
      direct ??
      (part.includes('bake(dough)')
        ? this.foodBook.parts[part.replace('bake(dough)', 'dough')]
        : undefined) ??
      [];
    return first === undefined ? undefined : this.foodBook.items[first]?.lift;
  }

  /** 食材和餐具：有新模型的用新的，其他照舊 */
  item(name: string): Shape {
    if (this.foods.has(name)) return this.foods.get(name);
    let shape = this.itemShapes.get(name);
    if (!shape) {
      const part = this.items.get(name);
      const file = this.manifest.files['ingredients/items.glb'];
      shape = part ? tint(part, file.slots, file.palette, false) : EMPTY;
      this.itemShapes.set(name, shape);
    }
    return shape;
  }
}
