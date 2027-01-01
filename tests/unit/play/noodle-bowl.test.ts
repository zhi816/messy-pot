// 問題 101：盤裝的乾麵不能畫成湯碗，要和碗裝的餛飩湯分得出來。
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import dolls from '../../../assets/glb/characters/dolls.json' with { type: 'json' };
import foods from '../../../assets/glb/ingredients/foods.json' with { type: 'json' };
import manifest from '../../../assets/glb/manifest.json' with { type: 'json' };
import { glbLoader, partsOf } from '../../../src/client/play/scene/assets.ts';
import { Cast, type DollBook } from '../../../src/client/play/scene/cast.ts';
import { dishBaseShape, dishFoodShape } from '../../../src/client/play/scene/food.ts';
import { type FoodBook, Kit, type Manifest, type Part } from '../../../src/client/play/scene/kit.ts';
import { rgb, type Shape } from '../../../src/client/play/scene/shape.ts';
import { LEVELS } from '../../../src/shared/levels/index.ts';
import { recipeOf } from '../../../src/shared/recipes.ts';

const read = async (path: string): Promise<Part[]> => {
  const file = readFileSync(new URL(`../../../assets/glb/${path}`, import.meta.url));
  const data = file.buffer.slice(file.byteOffset, file.byteOffset + file.byteLength) as ArrayBuffer;
  return partsOf((await glbLoader().parseAsync(data, '')).scene);
};

async function makeKit() {
  const [kitchen, items, oldGuests, f, c] = await Promise.all(
    [
      'kitchen/kitchen-kit-lite.glb',
      'ingredients/items.glb',
      'guests/old-guests.glb',
      'ingredients/foods-lite.glb',
      'characters/dolls-lite.glb',
    ].map(read),
  );
  return new Kit([
    kitchen!,
    items!,
    oldGuests!,
    manifest as unknown as Manifest,
    { parts: f!, book: foods as unknown as FoodBook },
    new Cast({ parts: c!, book: dolls as unknown as DollBook }),
  ]);
}

/** 這個形狀裡有沒有這個顏色的面 */
const painted = (shape: Shape, hex: string): boolean => {
  const want = rgb(hex);
  for (let i = 0; i < shape.c.length; i += 3)
    if (want.every((v, k) => Math.abs(shape.c[i + k]! - v) < 1e-4)) return true;
  return false;
};

const SOUPS = ['#f3d08f', '#dd9f45', '#a8552f'];

describe('問題 101：乾麵和餛飩湯分得出來', () => {
  it('乾麵（含只放了麵的盤子）畫在盤子上、沒有湯，鋪得比高的寬很多', async () => {
    const kit = await makeKit();
    const plate = dishBaseShape(kit, 'plate', ['cucumber+']);
    const dry = recipeOf('dry-noodles');
    for (const parts of [dry.parts, ['boil(noodle)']]) {
      expect(dishBaseShape(kit, dry.container, parts)).toBe(plate);
      const food = dishFoodShape(kit, dry.container, parts);
      for (const soup of SOUPS) expect(painted(food, soup), soup).toBe(false);
      // 扁扁鋪開，不是一塊蛋糕那樣的圓柱；面數也不能無限長大
      const span = (axis: number) => {
        const v = food.p.filter((_, i) => i % 3 === axis);
        return Math.max(...v) - Math.min(...v);
      };
      expect(span(1)).toBeGreaterThan(0.04);
      expect(Math.min(span(0), span(2))).toBeGreaterThan(span(1) * 2.8);
      expect(food.i.length / 3).toBeLessThan(5500);
    }
  });

  it('餛飩湯在碗裡看得到湯；牛肉麵還是湯碗', async () => {
    const kit = await makeKit();
    const plate = dishBaseShape(kit, 'plate', ['cucumber+']);
    for (const id of ['wonton-soup', 'beef-noodles']) {
      const { container, parts } = recipeOf(id);
      expect(dishBaseShape(kit, container, parts), id).not.toBe(plate);
      const food = dishFoodShape(kit, container, parts);
      expect(
        SOUPS.some((soup) => painted(food, soup)),
        id,
      ).toBe(true);
    }
  });

  it('有碗也有盤的關卡，沒標成碗的容器算盤子，手上和檯面才不會畫成碗', () => {
    const mixed = LEVELS.filter((l) => {
      const used = new Set(
        [...l.cycle, ...(l.change?.orderCycle ?? [])].flat().map((id) => recipeOf(id).container),
      );
      return used.has('bowl') && used.has('plate');
    });
    expect(mixed.map((l) => l.id)).toContain('1-3');
    for (const level of mixed) expect(level.container, level.id).toBe('plate');
  });
});
