import { readFileSync } from 'node:fs';
import { type Mesh, MeshBasicMaterial, Scene } from 'three';
import { describe, expect, it } from 'vitest';
import dolls from '../../../assets/glb/characters/dolls.json' with { type: 'json' };
import dining from '../../../assets/glb/dining/dining.json' with { type: 'json' };
import guests from '../../../assets/glb/guests/guests.json' with { type: 'json' };
import foods from '../../../assets/glb/ingredients/foods.json' with { type: 'json' };
import manifest from '../../../assets/glb/manifest.json' with { type: 'json' };
import shops from '../../../assets/glb/shops/4-1.json' with { type: 'json' };
import tools from '../../../assets/glb/shops/tools.json' with { type: 'json' };
import {
  DIRTY_STACK_DIAMETER,
  layoutTableExtras,
  layoutTablePlates,
  PLATE_DIAMETER,
  PLATE_SCALE,
} from '../../../src/client/play/model/plates.ts';
import { TILE } from '../../../src/client/play/model/view.ts';
import { glbLoader, partsOf } from '../../../src/client/play/scene/assets.ts';
import { Cast, type DollBook } from '../../../src/client/play/scene/cast.ts';
import { type FoodBook, Kit, type Manifest, type Part } from '../../../src/client/play/scene/kit.ts';
import { kitchenItemScale, kitchenPlateScale, PlayView } from '../../../src/client/play/scene/play-view.ts';
import { Stage } from '../../../src/client/play/scene/stage.ts';
import {
  KITCHEN_DRINK_SCALE,
  KITCHEN_PLATE_SCALE,
  type ShopPlan,
  SINK_CLEAN_SCALE,
  SINK_DIRTY_SCALE,
  type Sources,
  Theme,
} from '../../../src/client/play/scene/theme-model.ts';
import { levelById } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';

const read = async (path: string): Promise<Part[]> => {
  const file = readFileSync(new URL(`../../../assets/glb/${path}`, import.meta.url));
  const data = file.buffer.slice(file.byteOffset, file.byteOffset + file.byteLength) as ArrayBuffer;
  return partsOf((await glbLoader().parseAsync(data, '')).scene);
};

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

describe('W61：放大廚房裡的盤子（試玩問題 18），不動客人桌上的盤子', () => {
  it('廚房盤架與檯面盤子放大倍率大於客人桌基準，且放大後仍放得進一格檯面', () => {
    // 客人桌基準倍率與盤徑完全不變
    expect(PLATE_SCALE).toBe(1.2);
    expect(PLATE_DIAMETER).toBeCloseTo(foods.items.ware_plate.size[0]! * 1.2, 5);
    expect(DIRTY_STACK_DIAMETER).toBeCloseTo(foods.items.ware_plates_dirty.size[0]! * 1.2, 5);

    expect(KITCHEN_PLATE_SCALE).toBeGreaterThan(1.0);
    // 單盤與三疊髒盤放大後皆小於一格檯面 TILE (0.75 m)
    expect(PLATE_DIAMETER * KITCHEN_PLATE_SCALE).toBeLessThan(TILE);
    expect(DIRTY_STACK_DIAMETER * KITCHEN_PLATE_SCALE).toBeLessThan(TILE);
    // 新店面水槽仍受水龍頭與瀝水架幾何限制
    expect(SINK_CLEAN_SCALE).toBeGreaterThan(0.57);
    expect(SINK_DIRTY_SCALE).toBeGreaterThan(0.62);
    expect((PLATE_DIAMETER / 2) * SINK_CLEAN_SCALE).toBeLessThan(0.12);
    expect((PLATE_DIAMETER / 2) * SINK_DIRTY_SCALE).toBeLessThan(0.14);
  });

  it('kitchenPlateScale／kitchenItemScale：只放大廚房的盤子，客人桌、食材與非盤子容器維持原樣', () => {
    const fakeTheme = {
      stack: (s: { kind: string }, dirty: boolean) =>
        s.kind === 'sink' ? (dirty ? SINK_DIRTY_SCALE : SINK_CLEAN_SCALE) : KITCHEN_PLATE_SCALE,
    };

    // 廚房盤架、檯面、出餐口（新版與舊版店面都一樣放大）
    for (const kind of ['plates', 'counter', 'serve', 'board', 'belt'] as const) {
      expect(kitchenPlateScale({ kind }, 'plate', false)).toBe(KITCHEN_PLATE_SCALE);
      expect(kitchenPlateScale({ kind }, 'plate', true)).toBe(KITCHEN_PLATE_SCALE);
      expect(kitchenPlateScale({ kind }, 'plate', false, fakeTheme)).toBe(KITCHEN_PLATE_SCALE);
      expect(kitchenPlateScale({ kind }, 'plate', true, fakeTheme)).toBe(KITCHEN_PLATE_SCALE);

      // 單一物品：空盤、髒盤、盛菜盤皆放大；食材不動
      expect(kitchenItemScale({ kind }, 'plate', { t: 'plate', c: [] })).toBe(KITCHEN_PLATE_SCALE);
      expect(kitchenItemScale({ kind }, 'plate', { t: 'plate', c: [], d: 1 })).toBe(KITCHEN_PLATE_SCALE);
      expect(
        kitchenItemScale({ kind }, 'plate', { t: 'plate', c: ['bake(dough&mozzarella+&tomato+)'] }),
      ).toBe(KITCHEN_PLATE_SCALE);
      expect(kitchenItemScale({ kind }, 'plate', { t: 'food', p: 'tomato' })).toBe(1);
      expect(kitchenItemScale({ kind }, 'plate', undefined)).toBe(1);
      // 工作檯上的先備飲料／冰淇淋放大 1.8x，且不限盤子容器（4-4 外帶盒關卡也同樣放大）
      for (const drink of ['cola', 'ice-cream', 'pour(cup)'] as const) {
        expect(kitchenItemScale({ kind }, 'plate', { t: 'food', p: drink })).toBe(KITCHEN_DRINK_SCALE);
        expect(kitchenItemScale({ kind }, 'box', { t: 'food', p: drink })).toBe(KITCHEN_DRINK_SCALE);
      }
    }

    // 水槽：舊版 0.85（符合既有水槽與格位寬度）、新版依瀝水架／水面限制
    expect(kitchenPlateScale({ kind: 'sink' }, 'plate', false)).toBe(0.85);
    expect(kitchenPlateScale({ kind: 'sink' }, 'plate', true)).toBe(0.85);
    expect(kitchenPlateScale({ kind: 'sink' }, 'plate', false, fakeTheme)).toBe(SINK_CLEAN_SCALE);
    expect(kitchenPlateScale({ kind: 'sink' }, 'plate', true, fakeTheme)).toBe(SINK_DIRTY_SCALE);

    // 客人桌與椅子：維持 1（實際大小由 model/plates.ts 決定；飲料／冰淇淋回客人桌也恢復正常尺寸）
    for (const kind of ['table', 'chair'] as const) {
      expect(kitchenPlateScale({ kind }, 'plate', false)).toBe(1);
      expect(kitchenPlateScale({ kind }, 'plate', true)).toBe(1);
      expect(kitchenPlateScale({ kind }, 'plate', false, fakeTheme)).toBe(1);
      expect(kitchenItemScale({ kind }, 'plate', { t: 'plate', c: [] })).toBe(1);
      for (const drink of ['cola', 'ice-cream', 'pour(cup)'] as const) {
        expect(kitchenItemScale({ kind }, 'plate', { t: 'food', p: drink })).toBe(1);
      }
    }

    // 其他容器（外帶披薩盒、防油紙、自助餐鐵盤、碗）在廚房檯面與架上也一併放大，與盤子維持比例（問題 72 補充）
    for (const ware of ['box', 'bag', 'pan', 'bowl'] as const) {
      expect(kitchenPlateScale({ kind: 'plates' }, ware, false)).toBe(KITCHEN_PLATE_SCALE);
      expect(kitchenPlateScale({ kind: 'counter' }, ware, true, fakeTheme)).toBe(KITCHEN_PLATE_SCALE);
      expect(kitchenItemScale({ kind: 'counter' }, ware, { t: 'plate', c: [] })).toBe(KITCHEN_PLATE_SCALE);
      expect(kitchenItemScale({ kind: 'table' }, ware, { t: 'plate', c: [] })).toBe(1);
      expect(kitchenItemScale({ kind: 'chair' }, ware, { t: 'plate', c: [] })).toBe(1);
    }
  });

  it('4-1（新版店面）與 4-2（舊版店面）：實際場景中的原盤子位（無盤架）、廚房檯面與客人桌縮放皆正確', async () => {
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
    const kit = new Kit([
      kitchen!,
      items!,
      oldGuests!,
      manifest as unknown as Manifest,
      { parts: f!, book: foods as unknown as FoodBook },
      new Cast({ parts: c!, book: dolls as unknown as DollBook }),
    ]);
    const plan41 = (shops.shops as unknown as Record<string, ShopPlan>)['4-1']!;
    const theme41 = new Theme(kit, '4-1', plan41, {
      shop: { parts: s!, book: shops },
      tools: { parts: t!, book: tools },
      dining: { parts: d!, book: dining },
      guests: { parts: g!, book: guests },
    } as unknown as Sources);

    expect(theme41.kit.plate).toBe(1.2);
    expect(kit.plate).toBe(1.2);

    const cases = [
      { id: '4-1', theme: theme41, expectRackLift: false },
      { id: '4-2', theme: undefined, expectRackLift: false },
    ] as const;

    for (const { id, theme, expectRackLift } of cases) {
      const lv = levelById(id)!;
      const map = parseLevel(lv);
      const rack = map.stations.find((st) => st.kind === 'plates')!;
      const counter = map.stations.find((st) => st.kind === 'counter')!;
      const chair = map.stations.find((st) => st.kind === 'chair')!;
      const tableLayout = layoutTablePlates(lv, map, chair, 1)[0]!;
      const tableExtra = layoutTableExtras(lv, map, chair, 1);

      const stage = makeHeadlessStage();
      const view = new PlayView(stage, kit, lv, map, theme);
      const entities = new Map<string, unknown>([
        [rack.id, { n: 4 }],
        [counter.id, { i: { t: 'plate', c: [] } }],
        [chair.id, { on: ['margherita'] }],
      ]);
      // 先跑多次讓 pop 動畫歸零，讀穩定後的 scale
      for (let i = 0; i < 20; i++) {
        view.update({
          dt: 0.05,
          tick: i,
          chefs: [],
          entities: entities as never,
          terrain: null,
          me: 0,
        });
      }

      const spots = (
        view as unknown as {
          spots: {
            station: { id: string };
            clean: { mesh: Mesh; size: number };
            item: { mesh: Mesh; size: number };
            dishes: { mesh: Mesh; size: number }[];
            dirty: { mesh: Mesh; size: number };
          }[];
        }
      ).spots;
      const rackSpot = spots.find((sp) => sp.station.id === rack.id)!;
      const counterSpot = spots.find((sp) => sp.station.id === counter.id)!;
      const chairSpot = spots.find((sp) => sp.station.id === chair.id)!;

      expect(rackSpot.clean.size).toBe(KITCHEN_PLATE_SCALE);
      expect(rackSpot.clean.mesh.scale.x).toBeCloseTo(KITCHEN_PLATE_SCALE, 4);
      if (expectRackLift) {
        // 盤底高度 = 盤位 y + ware_plate 最低點(0.011) × kit.plate(1.2) × 縮放倍率(1.3) > 盤架框緣(0.554)
        const plateBottom = rackSpot.clean.mesh.position.y + 0.011 * 1.2 * KITCHEN_PLATE_SCALE;
        expect(plateBottom).toBeGreaterThan(0.554);
      }

      expect(counterSpot.item.size).toBe(KITCHEN_PLATE_SCALE);
      expect(counterSpot.item.mesh.scale.x).toBeCloseTo(KITCHEN_PLATE_SCALE, 4);

      // 客人桌上的盤子大小完全照 model/plates.ts，不受廚房放大倍率影響
      expect(chairSpot.dishes[0]!.size).toBeCloseTo(tableLayout.scale, 5);
      expect(chairSpot.dishes[0]!.mesh.scale.x).toBeCloseTo(tableLayout.scale, 4);

      // 客人桌髒盤也維持 model/plates.ts
      entities.set(chair.id, { d: 1 });
      for (let i = 20; i < 40; i++) {
        view.update({
          dt: 0.05,
          tick: i,
          chefs: [],
          entities: entities as never,
          terrain: null,
          me: 0,
        });
      }
      expect(chairSpot.dirty.size).toBeCloseTo(tableExtra.dirty.scale, 5);
      expect(chairSpot.dirty.mesh.scale.x).toBeCloseTo(tableExtra.dirty.scale, 4);

      // 飲料／冰淇淋放在工作檯上放大為 KITCHEN_DRINK_SCALE (1.8x)，端回客人桌仍恢復正常桌上縮放
      for (const drink of ['cola', 'ice-cream'] as const) {
        entities.set(counter.id, { i: { t: 'food', p: drink } });
        entities.set(chair.id, { eat: 100, got: [drink] });
        for (let i = 40; i < 60; i++) {
          view.update({
            dt: 0.05,
            tick: i,
            chefs: [],
            entities: entities as never,
            terrain: null,
            me: 0,
          });
        }
        expect(counterSpot.item.size).toBe(KITCHEN_DRINK_SCALE);
        expect(counterSpot.item.mesh.scale.x).toBeCloseTo(KITCHEN_DRINK_SCALE, 4);
        expect(chairSpot.dishes[0]!.size).toBeCloseTo(tableLayout.scale, 5);
        expect(chairSpot.dishes[0]!.mesh.scale.x).toBeCloseTo(tableLayout.scale, 4);
      }

      view.dispose();
    }
  });
});
