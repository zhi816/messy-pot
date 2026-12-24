import { readFileSync } from 'node:fs';
import { type Mesh, MeshBasicMaterial, Scene } from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import dolls from '../../../assets/glb/characters/dolls.json' with { type: 'json' };
import dining from '../../../assets/glb/dining/dining.json' with { type: 'json' };
import guests from '../../../assets/glb/guests/guests.json' with { type: 'json' };
import foods from '../../../assets/glb/ingredients/foods.json' with { type: 'json' };
import manifest from '../../../assets/glb/manifest.json' with { type: 'json' };
import shops from '../../../assets/glb/shops/shops.json' with { type: 'json' };
import { GUEST } from '../../../src/client/play/model/view.ts';
import { glbLoader, partsOf } from '../../../src/client/play/scene/assets.ts';
import { foodShape } from '../../../src/client/play/scene/food.ts';
import { Kit, type Manifest, type Part } from '../../../src/client/play/scene/kit.ts';
import { PlayView } from '../../../src/client/play/scene/play-view.ts';
import type { Shape } from '../../../src/client/play/scene/shape.ts';
import { Stage } from '../../../src/client/play/scene/stage.ts';
import {
  type ShopModel,
  type ShopPlan,
  type Sources,
  Theme,
  WALK_FRAMES,
} from '../../../src/client/play/scene/theme-model.ts';
import { levelById } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';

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

const level = levelById('4-1')!;
const plan = (shops.shops as unknown as Record<string, ShopPlan>)['4-1']!;

describe('第一間新店面（4-1）', () => {
  let theme: Theme;
  let kit: Kit;
  let shop: ShopModel;
  beforeAll(async () => {
    const [kitchen, items, chef, s, d, f, c, g, x] = await Promise.all(
      [
        'kitchen/kitchen-kit.glb',
        'ingredients/items.glb',
        'characters/chef.glb',
        'shops/shops-lite.glb',
        'dining/dining-lite.glb',
        'ingredients/foods-lite.glb',
        'characters/dolls-lite.glb',
        'guests/guests-lite.glb',
        'shops/fillers.glb',
      ].map(read),
    );
    kit = new Kit([kitchen!, items!, chef!, manifest as unknown as Manifest]);
    theme = new Theme(kit, level.id, plan, {
      shop: { parts: s!, book: shops },
      fillers: { parts: x!, book: shops },
      dining: { parts: d!, book: dining },
      foods: { parts: f!, book: foods },
      dolls: { parts: c!, book: dolls },
      guests: { parts: g!, book: guests },
    } as unknown as Sources);
    shop = theme.build(level, parseLevel(level));
  });

  it('店面是照這一關的地圖做的', () => {
    expect(plan.map).toEqual(level.map);
    const door = parseLevel(level).entrance!;
    expect(plan.door.cell).toEqual([door.x, door.y]);
  });

  it('每一塊都有形狀，沒有漏掉顏色的地方', () => {
    const all = [shop.still, shop.walls, shop.glass, shop.door.view, shop.door.glow];
    for (const s of [...all, ...shop.door.leaves.map((l) => l.shape)]) {
      expect(triangles(s)).toBeGreaterThan(0);
      expect(s.p.every(Number.isFinite)).toBe(true);
      // 找不到的顏色是全亮的洋紅
      let missing = 0;
      for (let i = 0; i < s.c.length; i += 3)
        if (s.c[i]! > 0.4 && s.c[i + 1]! < 0.01 && s.c[i + 2]! > 0.3) missing++;
      expect(missing).toBe(0);
    }
    expect(shop.still.g).toHaveLength(shop.still.p.length / 3);
  });

  it('整間店不超過 4 萬個三角形', () => {
    const door = [shop.door.view, ...shop.door.leaves.map((l) => l.shape)];
    expect(triangles(shop.still, shop.walls, shop.glass, shop.shade, ...door)).toBeLessThan(40_000);
  });

  it('四個人是四個不同的公仔，第五個以後從頭輪', () => {
    const four = [0, 1, 2, 3].map((seat) => theme.doll(seat));
    expect(new Set(four).size).toBe(4);
    expect(theme.doll(5)).toBe(four[0]);
    for (const { model } of four)
      for (const part of ['body', 'head', 'eyes', 'lids', 'armL', 'armR', 'legL', 'legR'] as const)
        expect(triangles(model[part].shape)).toBeGreaterThan(0);
  });

  it('同一張單在每個人的畫面上都是同一個顏色，接連的客人不同色', () => {
    const six = [10, 11, 12, 13, 14, 15].map((order) => theme.colorOf(order));
    expect(new Set(six).size).toBe(6);
    expect(theme.colorOf(16)).toBe(six[0]);
  });

  it('客人的每個姿勢都站在地上、和主廚差不多高', () => {
    const color = theme.colorOf(1);
    for (let k = 0; k < WALK_FRAMES; k++) {
      const { low, high } = heights(theme.guest(color, k));
      expect(low).toBeGreaterThan(-0.05);
      expect(low).toBeLessThan(0.08);
      expect(high).toBeGreaterThan(0.85);
      expect(high).toBeLessThan(1.1);
    }
    const sit = heights(theme.guest(color, 'sit'));
    // 泡泡是照這個高度讓開的：座位的 0.08 + 頭頂 0.9 + tall
    expect(sit.high).toBeLessThanOrEqual(0.08 + GUEST.head + theme.tall + 0.005);
    expect(heights(theme.guest(color, 'blink')).high).toBeCloseTo(sit.high, 3);
  });

  it('有新模型的食材用新的，還沒做的用原本的', () => {
    for (const name of ['item_tomato_raw', 'item_tomato_cut', 'ware_plate']) {
      const made = theme.kit.item(name);
      expect(made).not.toBe(kit.item(name));
      expect(triangles(made)).toBeGreaterThan(0);
    }
    expect(theme.kit.item('item_burnt')).toEqual(kit.item('item_burnt'));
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
      entities: new Map([[oven.id, { cook: { p, k0: 0 } }]]),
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
