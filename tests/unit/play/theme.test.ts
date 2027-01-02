import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { type Mesh, MeshBasicMaterial, Scene } from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import dolls from '../../../assets/glb/characters/dolls.json' with { type: 'json' };
import dining from '../../../assets/glb/dining/dining.json' with { type: 'json' };
import guests from '../../../assets/glb/guests/guests.json' with { type: 'json' };
import foods from '../../../assets/glb/ingredients/foods.json' with { type: 'json' };
import manifest from '../../../assets/glb/manifest.json' with { type: 'json' };
import shops from '../../../assets/glb/shops/4-1.json' with { type: 'json' };
import tools from '../../../assets/glb/shops/tools.json' with { type: 'json' };
import { cover, hudBoxes } from '../../../src/client/play/model/bubbles.ts';
import { cameraSafe } from '../../../src/client/play/model/hold.ts';
import { menuOf } from '../../../src/client/play/model/hud.ts';
import { CHARACTERS, LOOKS } from '../../../src/client/play/model/looks.ts';
import { facePic } from '../../../src/client/play/model/pictures.ts';
import { standsIn, wholeMap } from '../../../src/client/play/model/seats.ts';
import { fitScreen, GUEST, project, SHOP_LEVELS, TILE } from '../../../src/client/play/model/view.ts';
import { glbLoader, partsOf } from '../../../src/client/play/scene/assets.ts';
import { Cast, type Doll, type DollBook } from '../../../src/client/play/scene/cast.ts';
import { Chef } from '../../../src/client/play/scene/chef.ts';
import { dishShape, foodShape } from '../../../src/client/play/scene/food.ts';
import { type FoodBook, Kit, type Manifest, type Part } from '../../../src/client/play/scene/kit.ts';
import { shotOf } from '../../../src/client/play/scene/pictures.ts';
import { PlayView } from '../../../src/client/play/scene/play-view.ts';
import { EMPTY, type Shape } from '../../../src/client/play/scene/shape.ts';
import { Stage } from '../../../src/client/play/scene/stage.ts';
import {
  type Book,
  type ShopModel,
  type ShopPlan,
  type Sources,
  Theme,
  WALK_FRAMES,
  withoutRedFloorFrame,
} from '../../../src/client/play/scene/theme-model.ts';
import { FALLBACK_SHOPS } from '../../../src/client/play/shops.ts';
import { LEVELS, levelById } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';
import type { Look } from '../../../src/shared/look.ts';
import {
  ingredientOf,
  isBreaded,
  mixParts,
  parsePart,
  recipeOf,
  splitMix,
} from '../../../src/shared/recipes.ts';
import { BURNT } from '../../../src/shared/sim/types.ts';

const read = async (path: string): Promise<Part[]> => {
  const file = readFileSync(new URL(`../../../assets/glb/${path}`, import.meta.url));
  const data = file.buffer.slice(file.byteOffset, file.byteOffset + file.byteLength) as ArrayBuffer;
  return partsOf((await glbLoader().parseAsync(data, '')).scene);
};
const heights = (s: Shape) => {
  const ys = s.p.filter((_, i) => i % 3 === 1);
  return { low: ys.reduce((a, b) => Math.min(a, b)), high: ys.reduce((a, b) => Math.max(a, b)) };
};
const triangles = (...shapes: Shape[]) => shapes.reduce((sum, s) => sum + s.i.length / 3, 0);

/** 找不到顏色的點：全亮的洋紅 */
const lost = (s: Shape): number => {
  let n = 0;
  for (let i = 0; i < s.c.length; i += 3) if (s.c[i]! > 0.4 && s.c[i + 1]! < 0.01 && s.c[i + 2]! > 0.3) n++;
  return n;
};

/** 盤子模型的半徑 */
const foodsPlate = 0.169;

const level = levelById('4-1')!;
const plan = (shops.shops as unknown as Record<string, ShopPlan>)['4-1']!;

describe('第一間新店面（4-1）', () => {
  let theme: Theme;
  let kit: Kit;
  let shop: ShopModel;
  beforeAll(async () => {
    const [kitchen, items, oldGuests, s, d, f, c, g, t] = await Promise.all(
      [
        'kitchen/kitchen-kit-lite.glb',
        'ingredients/items.glb',
        'guests/old-guests.glb',
        'shops/4-1-lite.glb',
        'dining/dining-lite.glb',
        'ingredients/foods-lite.glb',
        'characters/dolls-lite.glb',
        'guests/guests-lite.glb',
        'shops/tools.glb',
      ].map(read),
    );
    kit = new Kit([
      kitchen!,
      items!,
      oldGuests!,
      manifest as unknown as Manifest,
      { parts: f!, book: foods as unknown as FoodBook },
      new Cast({ parts: c!, book: dolls as unknown as DollBook }),
    ]);
    theme = new Theme(kit, level.id, plan, {
      shop: { parts: s!, book: shops },
      tools: { parts: t!, book: tools },
      dining: { parts: d!, book: dining },
      guests: { parts: g!, book: guests },
    } as unknown as Sources);
    shop = theme.build(level, parseLevel(level));
  });

  it('店面是照這一關的地圖做的，且 4-1-lite.glb／4-1.json 只含 4-1', () => {
    expect(Object.keys(shops.shops)).toEqual(['4-1']);
    expect(plan.map).toEqual(level.map);
    expect(plan.cells).toEqual([level.map[0]!.length, level.map.length]);
    const door = parseLevel(level).entrance!;
    expect(plan.door!.cell).toEqual([door.x, door.y]);
  });

  it('4-1-lite.glb 只打包 shop_4-1 的 5 個零件，不含其他店', async () => {
    const parts = await read('shops/4-1-lite.glb');
    expect(parts.map((p) => p.name).sort()).toEqual([
      'shop_4-1',
      'shop_4-1_glass',
      'shop_4-1_out',
      'shop_4-1_shade',
      'shop_4-1_walls',
    ]);
  });

  it('每一塊都有形狀，沒有漏掉顏色的地方', () => {
    const zone = shop.zones[0]!;
    const door = zone.door!;
    const all = [zone.still, zone.walls, zone.glass, door.view, door.glow];
    for (const s of [...all, ...door.leaves.map((l) => l.shape)]) {
      expect(triangles(s)).toBeGreaterThan(0);
      expect(s.p.every(Number.isFinite)).toBe(true);
      // 找不到的顏色是全亮的洋紅
      expect(lost(s)).toBe(0);
    }
    expect(zone.still.g).toHaveLength(zone.still.p.length / 3);
  });

  it('整間店不超過 4 萬個三角形', () => {
    const zone = shop.zones[0]!;
    const door = zone.door!;
    const doorShapes = [door.view, ...door.leaves.map((l) => l.shape)];
    expect(triangles(zone.still, zone.walls, zone.glass, zone.shade, ...doorShapes)).toBeLessThan(40_000);
  });

  it('選了哪個造型，首頁、舊店面、新店面、頭像都是同一個人，坐哪個位子都一樣', () => {
    // 2026-12-25 宇在手機上看到：外面選的和進去不一樣。以前新店面照座位派公仔，不看造型
    const stage = makeHeadlessStage();
    const old = levelById('1-1')!;
    const heads = new Set<string>();
    // 頭和身體的形狀、顏色都一樣才算同一個人
    const seen = (chef: Chef) => {
      const out: number[] = [];
      chef.root.traverse((o) => {
        const g = (o as Mesh).geometry;
        const color = g?.getAttribute('color');
        if (color?.count) out.push(color.count, ...Array.from(color.array.slice(0, 60)));
      });
      return createHash('sha256').update(JSON.stringify(out)).digest('hex');
    };
    const inside = (lv: typeof level, shop: Theme | undefined, seat: number, look: Look) => {
      const view = new PlayView(stage, kit, lv, parseLevel(lv), shop);
      // 先坐著別的造型再換，等於重新登入或在大廳改了造型
      view.dress(seat, LOOKS[look.who % LOOKS.length]!);
      view.dress(seat, look);
      const chef = view.chef(seat)!;
      // 腳下的座位圈每個位子顏色不同，不是造型
      chef.root.remove(chef.root.children.at(-1)!);
      return seen(chef);
    };
    for (const look of LOOKS) {
      const home = seen(new Chef(stage, kit, look));
      for (const seat of [0, 1, 3]) {
        expect(inside(old, undefined, seat, look)).toBe(home);
        expect(inside(level, theme, seat, look)).toBe(home);
      }
      const { shape } = shotOf(theme.kit, facePic(look));
      expect(shape.c.length).toBeGreaterThan(0);
      expect(shape.c).toEqual(shotOf(kit, facePic(look)).shape.c);
      heads.add(home);
    }
    expect(heads.size).toBe(LOOKS.length);
  });

  it('每個公仔該有的零件都有，而且長得不一樣', () => {
    const all: Doll[] = LOOKS.map((look) => kit.cast.of(look));
    expect(all).toHaveLength(CHARACTERS.length);
    expect(new Set(all.map((d) => d.model.head.shape.p.length)).size).toBe(all.length);
    for (const { model } of all)
      for (const part of ['body', 'head', 'eyes', 'lids', 'armL', 'armR', 'legL', 'legR'] as const) {
        expect(triangles(model[part].shape)).toBeGreaterThan(0);
        expect(lost(model[part].shape)).toBe(0);
      }
  });

  it('同一張單在每個人的畫面上都是同一個顏色，接連的客人不同色', () => {
    const six = [10, 11, 12, 13, 14, 15].map((order) => theme.colorOf(order));
    expect(new Set(six).size).toBe(6);
    expect(theme.colorOf(16)).toBe(six[0]);
  });

  it('牆包住整張地圖，前後左右都對得上，沒有偏掉', () => {
    const span = (axis: number) => {
      const v = shop.zones[0]!.walls.p.filter((_, i) => i % 3 === axis);
      return [v.reduce((a, b) => Math.min(a, b)), v.reduce((a, b) => Math.max(a, b))] as const;
    };
    const [wide, deep] = [level.map[0]!.length * TILE, level.map.length * TILE];
    for (const [[low, high], size] of [
      [span(0), wide],
      [span(2), deep],
    ] as const) {
      expect(low).toBeLessThan(-size / 2 + 0.05);
      expect(low).toBeGreaterThan(-size / 2 - 0.3);
      expect(high).toBeLessThan(size / 2 + 0.3);
      expect(high).toBeGreaterThan(size / 2 - 0.05);
    }
  });

  it('客人的每個姿勢都站在地上、和主廚差不多高', () => {
    const color = theme.colorOf(1);
    for (let k = 0; k < WALK_FRAMES; k++) {
      const { low, high } = heights(theme.guest(color, k));
      expect(low).toBeGreaterThan(-0.05);
      expect(low).toBeLessThan(0.08);
      expect(high / theme.people).toBeGreaterThan(0.85);
      expect(high / theme.people).toBeLessThan(1.1);
    }
    const sit = heights(theme.guest(color, 'sit'));
    // 泡泡是照這個高度讓開的：座位的 0.08 + 頭頂 0.9 + tall
    expect(sit.high).toBeLessThanOrEqual(0.08 + GUEST.head + theme.tall + 0.005);
    expect(heights(theme.guest(color, 'blink')).high).toBeCloseTo(sit.high, 3);
  });

  it('有新模型的食材用新的，還沒做的用原本的；店面裡外是同一套', () => {
    for (const name of ['item_tomato_raw', 'item_tomato_cut', 'item_burnt', 'ware_plate']) {
      expect(triangles(kit.item(name))).toBeGreaterThan(0);
      expect(theme.kit.item(name)).toEqual(kit.item(name));
    }
    expect(kit.food('pork')).toBeNull();
    expect(triangles(foodShape(kit, 'pork'))).toBeGreaterThan(0);
  });

  it('角落披薩和海灣自助餐的每一份料，每一步都有模型', () => {
    const late = LEVELS.filter((l) => ['4', '5'].includes(l.id[0]!));
    expect(late).toHaveLength(12);
    const subsets = (all: readonly string[]) =>
      Array.from({ length: 2 ** all.length }, (_, k) => all.filter((_, i) => (k >> i) & 1));
    const parts = new Set<string>([BURNT]);
    for (const def of [...new Set(late.flatMap(menuOf))].map(recipeOf)) {
      if (def.assemble) {
        const { base, needs } = def.assemble;
        // 配料可以照任何順序放，做到一半的每一種樣子都要有
        for (const some of subsets(needs.filter((n) => n !== base))) parts.add(mixParts(base, some));
      }
      for (const done of def.parts) {
        parts.add(done);
        for (const piece of splitMix(parsePart(done).item)) {
          parts.add(piece);
          parts.add(ingredientOf(piece));
          if (isBreaded(piece)) parts.add(piece.slice(0, -1));
        }
      }
    }
    expect(parts.size).toBeGreaterThan(30);
    expect([...parts].filter((p) => !triangles(kit.food(p) ?? { ...EMPTY }))).toEqual([]);
    // 不重複的樣子：每一份料都分得出來
    const look = new Set([...parts].map((p) => kit.food(p)!.p.slice(0, 90).join() + kit.food(p)!.i.length));
    expect(look.size).toBe(parts.size);
  });

  it('盤子裝什麼都不穿底、不浮空', () => {
    for (const part of [
      'bake(dough&mozzarella+&tomato+)',
      'fry(potato+)',
      'grill(meatball+)',
      'grill(greens)',
    ]) {
      const food = heights(foodShape(kit, part));
      const dish = heights(dishShape(kit, 'plate', [part]));
      // 盤子的平底在 0.016 公尺，盤邊在 0.037 公尺
      const under = dish.high - food.high + food.low;
      expect(under).toBeGreaterThan(0.01);
      expect(under).toBeLessThan(0.03);
    }
  });

  it('披薩從麵團到烤好，每一步都看得出不一樣，放得進盤子', () => {
    const steps = [
      'dough',
      'mozzarella',
      'mozzarella+',
      'dough&tomato+',
      'dough&mozzarella+',
      'dough&mozzarella+&tomato+',
      'bake(dough&mozzarella+&tomato+)',
    ].map((part) => foodShape(theme.kit, part));
    const look = new Set(steps.map((s) => `${s.i.length}/${s.c.slice(0, 60).join()}`));
    expect(look.size).toBe(steps.length);
    for (const s of steps) {
      expect(s.i.length).toBeGreaterThan(0);
      for (const axis of [0, 2]) {
        const v = s.p.filter((_, i) => i % 3 === axis);
        const [low, high] = [v.reduce((a, b) => Math.min(a, b)), v.reduce((a, b) => Math.max(a, b))];
        expect(high).toBeLessThan(0.18);
        expect(Math.abs(high + low)).toBeLessThan(0.05);
      }
      expect(heights(s).low).toBeGreaterThan(-0.01);
    }
  });
  it('麵團和起司的顏色、高矮都差很多，一眼分得出來', () => {
    const look = (part: string) => {
      const s = foodShape(theme.kit, part);
      const mean = [0, 1, 2].map(
        (k) => s.c.filter((_, i) => i % 3 === k).reduce((a, b) => a + b, 0) / (s.c.length / 3),
      );
      const wide = s.p.filter((_, i) => i % 3 === 0).reduce((a, b) => Math.max(a, b)) * 2;
      return { blue: mean[2]! / mean[0]!, slim: heights(s).high / wide };
    };
    const [dough, cheese] = [look('dough'), look('mozzarella')];
    // 麵團偏麥色（藍少），起司偏白
    expect(cheese.blue).toBeGreaterThan(0.7);
    expect(cheese.blue - dough.blue).toBeGreaterThan(0.2);
    expect(cheese.slim / dough.slim).toBeGreaterThan(1.5);
  });

  it('水槽有水龍頭，疊著的盤子放得進水槽和瀝水架', () => {
    const map = parseLevel(level);
    const sink = map.stations.find((s) => s.kind === 'sink')!;
    const plate = foodsPlate * theme.kit.plate;
    expect(plate).toBeGreaterThan(0.17);
    // 瀝水架寬 0.2 公尺多一點，水面半徑 0.21
    expect(plate * theme.stack(sink, false)).toBeLessThan(0.12);
    expect(plate * theme.stack(sink, true)).toBeLessThan(0.14);
  });

  it('場上擺的也是新店面那套料，不是只有小圖換', () => {
    // 沒有畫布的舞台：只要能把形狀變成網格就好
    const paint = new MeshBasicMaterial();
    const stage = Object.assign(Object.create(Stage.prototype) as Stage, {
      ...Object.fromEntries(
        ['toy', 'skin', 'glaze', 'glass', 'shade', 'outside', 'shine', 'glow'].map((k) => [k, paint]),
      ),
      scene: new Scene(),
      mood: () => {},
    });
    const map = parseLevel(level);
    const oven = map.stations.find((s) => s.item === 'bake')!;
    const p = 'dough&mozzarella+&tomato+';
    const view = new PlayView(stage, kit, level, map, theme);
    view.update({
      dt: 0.016,
      tick: 5,
      chefs: [],
      entities: new Map([[oven.id, { cook: { p, k: 0 } }]]),
      terrain: null,
      me: 0,
    });
    const want = foodShape(theme.kit, p).i.length / 3;
    const seen: number[] = [];
    stage.scene.traverse((o) => {
      const g = (o as Mesh).geometry;
      if (g) seen.push((g.index?.count ?? g.getAttribute('position')?.count ?? 0) / 3);
    });
    expect(seen).toContain(want);
    view.dispose();
  });
});

const TWO_SCREEN_IDS = ['3-6', '4-5', '4-6', '5-5'] as const;

function makeHeadlessStage(): Stage {
  const paint = new MeshBasicMaterial();
  return Object.assign(Object.create(Stage.prototype) as Stage, {
    ...Object.fromEntries(
      ['toy', 'skin', 'glaze', 'glass', 'shade', 'outside', 'shine', 'glow'].map((k) => [k, paint]),
    ),
    scene: new Scene(),
    mood: () => {},
  });
}

describe('W47：雙畫面新店面（3-6、4-5、4-6、5-5；1-5／1-6 暫停接舊店面）', () => {
  let baseKit: Kit;
  let sharedDining: Part[];
  let sharedGuests: Part[];
  let sharedTables: Part[];
  let tablesBook: Book;

  beforeAll(async () => {
    const [kitchen, items, oldGuests, f, d, c, g, tb] = await Promise.all(
      [
        'kitchen/kitchen-kit-lite.glb',
        'ingredients/items.glb',
        'guests/old-guests.glb',
        'ingredients/foods-lite.glb',
        'dining/dining-lite.glb',
        'characters/dolls-lite.glb',
        'guests/guests-lite.glb',
        'shops/tables-lite.glb',
      ].map(read),
    );
    baseKit = new Kit([
      kitchen!,
      items!,
      oldGuests!,
      manifest as unknown as Manifest,
      { parts: f!, book: foods as unknown as FoodBook },
      new Cast({ parts: c!, book: dolls as unknown as DollBook }),
    ]);
    sharedDining = d!;
    sharedGuests = g!;
    sharedTables = tb!;
    tablesBook = JSON.parse(
      readFileSync(new URL('../../../assets/glb/shops/tables.json', import.meta.url), 'utf8'),
    ) as Book;
  });

  for (const id of TWO_SCREEN_IDS) {
    it(`${id}：地圖一致、兩區順序與畫面對齊、顏色齊全、面數 < 40,000、只顯示目前那一區`, async () => {
      expect(SHOP_LEVELS.has(id)).toBe(true);
      const lv = levelById(id)!;
      const map = parseLevel(lv);
      const raw = JSON.parse(
        readFileSync(new URL(`../../../assets/glb/shops/${id}.json`, import.meta.url), 'utf8'),
      ) as Book & { shops: Record<string, ShopPlan> };
      const shopPlan = raw.shops[id]!;
      const shopParts = await read(`shops/${id}-lite.glb`);

      expect(shopPlan.map).toEqual(lv.map);
      expect(shopPlan.cells).toEqual([lv.map[0]!.length, lv.map.length]);
      expect(shopPlan.zones).toHaveLength(2);
      expect(shopPlan.zones!.map((z) => z.rect)).toEqual(lv.screens);

      const theme = new Theme(baseKit, id, shopPlan, {
        shop: { parts: shopParts, book: raw },
        dining: { parts: sharedDining, book: dining as unknown as Book },
        tables: { parts: sharedTables, book: tablesBook },
        guests: { parts: sharedGuests, book: guests as unknown as Sources['guests']['book'] },
      });
      const built = theme.build(lv, map);
      expect(built.zones).toHaveLength(2);

      for (const [k, zone] of built.zones.entries()) {
        const doorShapes = zone.door
          ? [zone.door.view, zone.door.glow, ...zone.door.leaves.map((l) => l.shape)]
          : [];
        for (const s of [zone.still, zone.walls, zone.glass, ...doorShapes]) {
          expect(triangles(s)).toBeGreaterThan(0);
          expect(s.p.every(Number.isFinite)).toBe(true);
          let missing = 0;
          for (let i = 0; i < s.c.length; i += 3)
            if (s.c[i]! > 0.4 && s.c[i + 1]! < 0.01 && s.c[i + 2]! > 0.3) missing++;
          expect(missing, `${id} zone ${k} 不應有缺色洋紅`).toBe(0);
        }
        const total = triangles(zone.still, zone.walls, zone.glass, zone.shade, ...doorShapes);
        console.log(`[W47] ${id} zone ${k} (${shopPlan.zones![k]!.name}): ${Math.round(total)} tris`);
        expect(total).toBeLessThan(40_000);
      }

      if (id === '3-6') {
        expect(built.zones[0]!.door).toBeNull();
        expect(built.zones[1]!.door).toBeNull();
      } else {
        expect(built.zones[0]!.door).not.toBeNull();
        expect(built.zones[0]!.door!.yaw).toBeCloseTo(0, 5);
        expect(built.zones[1]!.door).toBeNull();
      }

      // 驗證未烘焙的爐子（S/K/G/F）與輸送帶確實從輕量版廚房零件補進對應區域，且烤爐（O）不重複放置
      const stovePiece = (s: { kind: string; item?: string }) =>
        s.kind === 'stove'
          ? { boil: 'stove_pot', stirfry: 'stove_wok', grill: 'stove_grill', fry: 'stove_fry' }[s.item ?? '']
          : undefined;
      const expectedExtra = (zoneIndex: number) => {
        const [ox, oy, rw, rh] = lv.screens![zoneIndex]!;
        const ex: [number, number, number, number] =
          zoneIndex === 0
            ? rh < lv.map.length
              ? [ox, oy, rw, Math.min(lv.map.length - oy, rh + 3)]
              : [ox, oy, Math.min(lv.map[0]!.length - ox, rw + 3), rh]
            : [ox, oy, rw, rh];
        let sum = 0;
        for (const s of map.stations) {
          if (s.x < ex[0] || s.x >= ex[0] + ex[2] || s.y < ex[1] || s.y >= ex[1] + ex[3]) continue;
          const p = stovePiece(s) ?? (s.kind === 'belt' ? 'belt' : undefined);
          if (p) sum += triangles(theme.kit.piece(p, lv.venue));
        }
        return sum;
      };
      if (['3-6', '5-5'].includes(id)) {
        const kZone = id === '3-6' ? 0 : 1;
        expect(expectedExtra(kZone), `${id} zone ${kZone} 應包含爐子或輸送帶零件`).toBeGreaterThan(0);
      } else {
        // 4-5、4-6 只有披薩烤爐（已烘焙在店面 GLB 裡），不應重複補放
        expect(expectedExtra(0)).toBe(0);
        expect(expectedExtra(1)).toBe(0);
      }

      const stage = makeHeadlessStage();
      const view = new PlayView(stage, baseKit, lv, map, theme);
      expect(view.zoneGroups).toHaveLength(2);
      view.showZone(0);
      expect(view.zoneGroups.map((g) => g.visible)).toEqual([true, false]);
      view.showZone(1);
      expect(view.zoneGroups.map((g) => g.visible)).toEqual([false, true]);
      view.openDoor();
      view.update({ dt: 0.016, tick: 1, chefs: [], entities: new Map(), terrain: null, me: 0 });
      view.dispose();
    });
  }
});

describe('W63：單畫面新店面', () => {
  const SINGLE_IDS = ['4-2', '4-3', '4-4', '5-1', '5-2'] as const;
  let baseKit: Kit;
  let sharedDining: Part[];
  let sharedGuests: Part[];
  let sharedTools: Part[];

  beforeAll(async () => {
    const [kitchen, items, chef, f, d, c, g, t] = await Promise.all(
      [
        'kitchen/kitchen-kit-lite.glb',
        'ingredients/items.glb',
        'guests/old-guests.glb',
        'ingredients/foods-lite.glb',
        'dining/dining-lite.glb',
        'characters/dolls-lite.glb',
        'guests/guests-lite.glb',
        'shops/tools.glb',
      ].map(read),
    );
    baseKit = new Kit([
      kitchen!,
      items!,
      chef!,
      manifest as unknown as Manifest,
      { parts: f!, book: foods as unknown as FoodBook },
      new Cast({ parts: c!, book: dolls as unknown as DollBook }),
    ]);
    sharedDining = d!;
    sharedGuests = g!;
    sharedTools = t!;
  });

  for (const id of SINGLE_IDS) {
    it(`${id}：獨立 GLB 只有 5 個零件、地圖對齊、顏色齊全、面數 < 40,000、廚房設備正確`, async () => {
      expect(SHOP_LEVELS.has(id)).toBe(true);
      const lv = levelById(id)!;
      const map = parseLevel(lv);
      const raw = JSON.parse(
        readFileSync(new URL(`../../../assets/glb/shops/${id}.json`, import.meta.url), 'utf8'),
      ) as Book & { shops: Record<string, ShopPlan> };
      expect(Object.keys(raw.shops)).toEqual([id]);
      const shopPlan = raw.shops[id]!;
      const shopParts = await read(`shops/${id}-lite.glb`);

      expect(shopParts.map((p) => p.name).sort()).toEqual([
        `shop_${id}`,
        `shop_${id}_glass`,
        `shop_${id}_out`,
        `shop_${id}_shade`,
        `shop_${id}_walls`,
      ]);
      expect(shopPlan.map).toEqual(lv.map);
      expect(shopPlan.cells).toEqual([lv.map[0]!.length, lv.map.length]);
      // 窗口外帶的關卡（4-4）沒有入口，店面也不能有門
      const door = map.entrance;
      expect(shopPlan.door?.cell ?? null).toEqual(door ? [door.x, door.y] : null);

      const t = new Theme(baseKit, id, shopPlan, {
        shop: { parts: shopParts, book: raw },
        tools: { parts: sharedTools, book: tools as unknown as Book },
        dining: { parts: sharedDining, book: dining as unknown as Book },
        guests: { parts: sharedGuests, book: guests as unknown as Sources['guests']['book'] },
      });
      const built = t.build(lv, map);
      expect(built.zones).toHaveLength(1);
      const zone = built.zones[0]!;
      expect(Boolean(zone.door)).toBe(Boolean(door));

      const doorShapes = zone.door
        ? [zone.door.view, zone.door.glow, ...zone.door.leaves.map((l) => l.shape)]
        : [];
      for (const s of [zone.still, zone.walls, zone.glass, ...doorShapes]) {
        expect(triangles(s)).toBeGreaterThan(0);
        expect(s.p.every(Number.isFinite)).toBe(true);
        let missing = 0;
        for (let i = 0; i < s.c.length; i += 3)
          if (s.c[i]! > 0.4 && s.c[i + 1]! < 0.01 && s.c[i + 2]! > 0.3) missing++;
        expect(missing, `${id} 不應有缺色洋紅`).toBe(0);
      }
      const total = triangles(zone.still, zone.walls, zone.glass, zone.shade, ...doorShapes);
      console.log(`[W63] ${id}: ${Math.round(total)} tris`);
      expect(total).toBeLessThan(40_000);

      // 5-1 的 2 座炸鍋（F）未烘焙進店面 GLB，需由 kitchen-kit-lite.glb 補上
      if (id === '5-1') {
        const fryers = map.stations.filter((s) => s.kind === 'stove' && s.item === 'fry');
        expect(fryers).toHaveLength(2);
        expect(triangles(t.kit.piece('stove_fry', lv.venue))).toBeGreaterThan(0);
      }

      const stage = makeHeadlessStage();
      const view = new PlayView(stage, baseKit, lv, map, t);
      view.openDoor();
      view.update({ dt: 0.016, tick: 1, chefs: [], entities: new Map(), terrain: null, me: 0 });
      view.dispose();
    });
  }
});

describe('4-4 地板紅線框拿掉（問題 50）', () => {
  it('只有貼地板的 cloth 改成勾縫色，高一點的紅色裝飾不動', () => {
    const book = shops as unknown as Book;
    const cloth = book.slots.indexOf('cloth');
    const grout = book.slots.indexOf('grout');
    expect(cloth).toBeGreaterThanOrEqual(0);
    expect(grout).toBeGreaterThanOrEqual(0);
    const part: Part = {
      name: 'shop_4-4',
      p: new Float32Array([0, 0.002, 0, 1, 0.002, 0, 0, 0.5, 0]),
      n: new Float32Array(9),
      i: new Uint32Array([0, 1, 2]),
      tag: new Float32Array([1, cloth / 63, 0.5, 0, 1, cloth / 63, 0.5, 0, 1, cloth / 63, 0.5, 0]),
      extras: {},
      pivot: [0, 0, 0],
    };
    const [out] = withoutRedFloorFrame([part], book);
    expect(Math.round(out!.tag![1]! * 63)).toBe(grout);
    expect(Math.round(out!.tag![5]! * 63)).toBe(grout);
    expect(Math.round(out!.tag![9]! * 63)).toBe(cloth);
    // 原零件不被改掉
    expect(Math.round(part.tag![1]! * 63)).toBe(cloth);
  });
});

describe('4-4 披薩招牌不被時間牌擋住（問題 51，宇 2026-12-26 20:25／20:40）', () => {
  it('招牌不挪（挪了穿牆柱），鏡頭上方多留讓它完整露在時間牌下方', async () => {
    const parts = await read('shops/4-4-lite.glb');
    // 右牆屋簷那組招牌幾何的原始位置：x 4.35–5.18、y 2.14–3.07、z 0.03–0.83，
    // 貼著屋簷和牆柱。上一版平移 (+0.1,-0.3,+0.45) 插進牆柱穿模，已推翻；
    // 現在招牌原樣不動，只靠 cameraSafe 上方多留 44px。
    const sign: [number, number, number][] = [];
    for (const part of parts)
      for (let v = 0; v < part.p.length / 3; v++) {
        const at: [number, number, number] = [part.p[v * 3]!, part.p[v * 3 + 1]!, part.p[v * 3 + 2]!];
        if (at[0] > 4.3 && at[1] > 2.14 && at[2] < 1) sign.push(at);
      }
    expect(sign.length).toBeGreaterThan(300);
    for (const [x, y, z] of sign) {
      expect(x).toBeLessThanOrEqual(5.18);
      expect(y).toBeLessThanOrEqual(3.07);
      expect(z).toBeLessThanOrEqual(0.83);
    }
    const level = levelById('4-4')!;
    const map = parseLevel(level);
    const cases = [
      [852, 393, { top: 0, right: 0, bottom: 0, left: 0 }],
      [667, 325, { top: 0, right: 0, bottom: 0, left: 0 }],
      [852, 393, { top: 0, right: 59, bottom: 21, left: 59 }],
      [932, 430, { top: 0, right: 59, bottom: 21, left: 59 }],
    ] as const;
    for (const [w, h, safe] of cases) {
      const u = Math.min(1.8, Math.max(0.9, Math.min(w / 667, h / 375)));
      const { world } = fitScreen(
        w,
        h,
        u,
        cameraSafe(level, w, h, u, safe),
        [map.grid.w, map.grid.h],
        wholeMap(map),
        standsIn(level, wholeMap(map)),
        SHOP_LEVELS.has(level.id),
      );
      const pts = sign.map(([x, y, z]) => project(world, x, y, z));
      const box = {
        x: Math.min(...pts.map((pt) => pt.x)),
        y: Math.min(...pts.map((pt) => pt.y)),
        w: Math.max(...pts.map((pt) => pt.x)) - Math.min(...pts.map((pt) => pt.x)),
        h: Math.max(...pts.map((pt) => pt.y)) - Math.min(...pts.map((pt) => pt.y)),
      };
      const [, , clock, pause] = hudBoxes(w, u, safe);
      expect(cover(box, clock!), `${w}×${h} 時間`).toBe(0);
      expect(cover(box, pause!), `${w}×${h} 暫停`).toBe(0);
      expect(box.y - (clock!.y + clock!.h), `${w}×${h} 間距`).toBeGreaterThanOrEqual(3);
    }
  });
});

describe('1、2 主題重設計 12 間新店面（df565b6）', () => {
  const IDS = ['1-1', '1-2', '1-3', '1-4', '1-5', '1-6', '2-1', '2-2', '2-3', '2-4', '2-5', '2-6'] as const;
  const DUAL = new Set(['1-5', '1-6', '2-6']);
  let baseKit: Kit;
  let sharedDining: Part[];
  let sharedGuests: Part[];
  let sharedTools: Part[];
  let sharedTables: Part[];
  let tablesBook: Book;

  beforeAll(async () => {
    const [kitchen, items, chef, f, d, c, g, t, tb] = await Promise.all(
      [
        'kitchen/kitchen-kit-lite.glb',
        'ingredients/items.glb',
        'guests/old-guests.glb',
        'ingredients/foods-lite.glb',
        'dining/dining-lite.glb',
        'characters/dolls-lite.glb',
        'guests/guests-lite.glb',
        'shops/tools.glb',
        'shops/tables-lite.glb',
      ].map(read),
    );
    baseKit = new Kit([
      kitchen!,
      items!,
      chef!,
      manifest as unknown as Manifest,
      { parts: f!, book: foods as unknown as FoodBook },
      new Cast({ parts: c!, book: dolls as unknown as DollBook }),
    ]);
    sharedDining = d!;
    sharedGuests = g!;
    sharedTools = t!;
    sharedTables = tb!;
    tablesBook = JSON.parse(
      readFileSync(new URL('../../../assets/glb/shops/tables.json', import.meta.url), 'utf8'),
    ) as Book;
  });

  it.each(IDS)('%s：地圖一致、無缺色、雙層順序對齊 screens、PlayView 正常掛載與卸載', async (id) => {
    expect(SHOP_LEVELS.has(id)).toBe(true);
    expect(FALLBACK_SHOPS.has(id)).toBe(true);
    const lv = levelById(id)!;
    const map = parseLevel(lv);
    const raw = JSON.parse(
      readFileSync(new URL(`../../../assets/glb/shops/${id}.json`, import.meta.url), 'utf8'),
    ) as Book & { shops: Record<string, ShopPlan> };
    const shopPlan = raw.shops[id]!;
    expect(shopPlan.map).toEqual(lv.map);
    const shopParts = await read(`shops/${id}-lite.glb`);
    const isDual = DUAL.has(id);
    const theme = new Theme(baseKit, id, shopPlan, {
      shop: { parts: shopParts, book: raw },
      dining: { parts: sharedDining, book: dining as unknown as Book },
      ...(isDual
        ? { tables: { parts: sharedTables, book: tablesBook } }
        : { tools: { parts: sharedTools, book: tools as unknown as Book } }),
      guests: { parts: sharedGuests, book: guests as unknown as Sources['guests']['book'] },
    });
    const built = theme.build(lv, map);
    expect(built.zones).toHaveLength(isDual ? 2 : 1);
    for (const [k, zone] of built.zones.entries()) {
      expect(triangles(zone.still), `${id} zone ${k} still`).toBeGreaterThan(0);
      expect(zone.still.p.every(Number.isFinite)).toBe(true);
      expect(lost(zone.still), `${id} zone ${k} still 無缺色`).toBe(0);
      expect(lost(zone.walls), `${id} zone ${k} walls 無缺色`).toBe(0);
    }
    if (isDual) {
      // 雙層樓 zones[0] 必須對應 screens[0]（2F，z 較小／負方向），zones[1] 對應 1F（z 較大／正方向）
      const avgZ = (s: Shape) => {
        let sum = 0;
        let cnt = 0;
        for (let i = 2; i < s.p.length; i += 3) {
          sum += s.p[i]!;
          cnt++;
        }
        return sum / Math.max(1, cnt);
      };
      expect(avgZ(built.zones[0]!.walls), `${id} 2F 應在 1F 後方（-z）`).toBeLessThan(
        avgZ(built.zones[1]!.walls),
      );
    }
    const stage = makeHeadlessStage();
    const view = new PlayView(stage, baseKit, lv, map, theme);
    if (isDual) {
      expect(view.zoneGroups).toHaveLength(2);
      view.showZone(0);
      expect(view.zoneGroups.map((g) => g.visible)).toEqual([true, false]);
      view.showZone(1);
      expect(view.zoneGroups.map((g) => g.visible)).toEqual([false, true]);
    }
    view.update({ dt: 0.016, tick: 1, chefs: [], entities: new Map(), terrain: null, me: 0 });
    view.dispose();
  });
});
