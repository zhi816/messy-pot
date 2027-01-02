import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import dolls from '../../../assets/glb/characters/dolls.json' with { type: 'json' };
import foods from '../../../assets/glb/ingredients/foods.json' with { type: 'json' };
import manifest from '../../../assets/glb/manifest.json' with { type: 'json' };
import { circleInsideTable, layoutTablePlates, tableSurface } from '../../../src/client/play/model/plates.ts';
import { TILE } from '../../../src/client/play/model/view.ts';
import { glbLoader, partsOf } from '../../../src/client/play/scene/assets.ts';
import { Cast, type DollBook } from '../../../src/client/play/scene/cast.ts';
import {
  BAG_BOX_SCALE,
  dirtyShape,
  dishBaseShape,
  dishFoodShape,
  PAN_SCALE,
  stackShape,
  wareShape,
} from '../../../src/client/play/scene/food.ts';
import { type FoodBook, Kit, type Manifest, type Part } from '../../../src/client/play/scene/kit.ts';
import { kitchenItemScale, kitchenPlateScale } from '../../../src/client/play/scene/play-view.ts';
import type { Shape } from '../../../src/client/play/scene/shape.ts';
import { KITCHEN_PLATE_SCALE } from '../../../src/client/play/scene/theme-model.ts';
import { LEVELS } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';
import { recipeOf } from '../../../src/shared/recipes.ts';

const read = async (path: string): Promise<Part[]> => {
  const file = readFileSync(new URL(`../../../assets/glb/${path}`, import.meta.url));
  const data = file.buffer.slice(file.byteOffset, file.byteOffset + file.byteLength) as ArrayBuffer;
  return partsOf((await glbLoader().parseAsync(data, '')).scene);
};

function bounds(shape: Shape) {
  let minX = Number.POSITIVE_INFINITY;
  let maxX = Number.NEGATIVE_INFINITY;
  let minZ = Number.POSITIVE_INFINITY;
  let maxZ = Number.NEGATIVE_INFINITY;
  for (let i = 0; i < shape.p.length; i += 3) {
    const x = shape.p[i]!;
    const z = shape.p[i + 2]!;
    if (x < minX) minX = x;
    if (x > maxX) maxX = x;
    if (z < minZ) minZ = z;
    if (z > maxZ) maxZ = z;
  }
  return { w: maxX - minX, d: maxZ - minZ, minX, maxX, minZ, maxZ };
}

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

describe('問題 72 補充／73：全關卡容器（bag、box、pan、bowl）比例與檯面／客桌不溢出檢查', () => {
  it('手拿與檯面上：bag/box/pan 寬度 ≥ 同場合盤子 0.9 倍；bowl 為 0.75～0.85 倍；且不超出一格檯面', async () => {
    const kit = await makeKit();
    const plateBase = bounds(dishBaseShape(kit, 'plate', []));
    const bowlBase = bounds(dishBaseShape(kit, 'bowl', []));
    const bagBase = bounds(dishBaseShape(kit, 'bag', []));
    const boxBase = bounds(dishBaseShape(kit, 'box', []));
    const panBase = bounds(dishBaseShape(kit, 'pan', []));

    expect(BAG_BOX_SCALE).toBeGreaterThan(1);
    expect(PAN_SCALE).toBeGreaterThan(1);

    // 手拿（基準 1.0x）
    expect(bagBase.w / plateBase.w).toBeGreaterThanOrEqual(0.9);
    expect(boxBase.w / plateBase.w).toBeGreaterThanOrEqual(0.9);
    expect(panBase.w / plateBase.w).toBeGreaterThanOrEqual(0.9);
    expect(bowlBase.w / plateBase.w).toBeGreaterThanOrEqual(0.75);
    expect(bowlBase.w / plateBase.w).toBeLessThanOrEqual(0.85);

    // 廚房檯面與架上（KITCHEN_PLATE_SCALE）
    const cPlate = plateBase.w * kitchenItemScale({ kind: 'counter' }, 'plate', { t: 'plate', c: [] });
    const cBag = bagBase.w * kitchenItemScale({ kind: 'counter' }, 'bag', { t: 'plate', c: [] });
    const cBox = boxBase.w * kitchenItemScale({ kind: 'counter' }, 'box', { t: 'plate', c: [] });
    const cPan = panBase.w * kitchenItemScale({ kind: 'counter' }, 'pan', { t: 'plate', c: [] });
    const cBowl =
      bowlBase.w * kitchenItemScale({ kind: 'counter' }, 'bowl', { t: 'plate', c: [], k: 'bowl' });

    expect(cBag / cPlate).toBeGreaterThanOrEqual(0.9);
    expect(cBox / cPlate).toBeGreaterThanOrEqual(0.9);
    expect(cPan / cPlate).toBeGreaterThanOrEqual(0.9);
    expect(cBowl / cPlate).toBeGreaterThanOrEqual(0.75);
    expect(cBowl / cPlate).toBeLessThanOrEqual(0.85);

    // 放大後容器寬深（含疊放與髒容器）皆不得超出單格檯面 TILE (0.75m)
    for (const ware of ['plate', 'bowl', 'bag', 'box', 'pan'] as const) {
      const s = kitchenPlateScale({ kind: 'counter' }, ware, false);
      expect(s).toBe(KITCHEN_PLATE_SCALE);
      const b = bounds(wareShape(kit, ware, []));
      const sb = bounds(stackShape(kit, ware, 5));
      const db = bounds(dirtyShape(kit, ware, 3));
      expect(b.w * s, `${ware} 寬`).toBeLessThan(TILE);
      expect(b.d * s, `${ware} 深`).toBeLessThan(TILE);
      expect(sb.w * s, `${ware} 疊寬`).toBeLessThan(TILE);
      expect(db.w * s, `${ware} 髒寬`).toBeLessThan(TILE);
    }

    // 逐關檢查每一道需要容器的菜：食材未飛出容器且裝好後的寬深在檯面內
    for (const level of LEVELS) {
      const ware = level.container ?? 'plate';
      const ids = new Set<string>([...level.cycle.flat(), ...(level.change?.orderCycle ?? []).flat()]);
      for (const id of ids) {
        const recipe = recipeOf(id);
        if (recipe.container === null) continue;
        const dishWare = recipe.container === 'bowl' ? 'bowl' : ware;
        const base = bounds(dishBaseShape(kit, dishWare, recipe.parts));
        const food = bounds(dishFoodShape(kit, dishWare, recipe.parts));
        const full = bounds(wareShape(kit, dishWare, recipe.parts));
        const scale = kitchenItemScale({ kind: 'counter' }, dishWare, {
          t: 'plate',
          c: recipe.parts,
          ...(dishWare === 'bowl' ? { k: 'bowl' as const } : {}),
        });
        expect(full.w * scale, `${level.id}/${id} 檯面寬`).toBeLessThan(TILE);
        expect(full.d * scale, `${level.id}/${id} 檯面深`).toBeLessThan(TILE);
        if (dishWare === 'bag' || dishWare === 'box') {
          expect(food.w, `${level.id}/${id} 食材寬<=容器`).toBeLessThanOrEqual(base.w + 0.01);
          expect(food.d, `${level.id}/${id} 食材深<=容器`).toBeLessThanOrEqual(base.d + 0.01);
        }
        // 4-4 披薩盒：裝好披薩不得超出紙盒
        if (level.id === '4-4') {
          expect(full.w, `${level.id}/${id} 披薩盒寬`).toBeLessThanOrEqual(base.w + 0.01);
          expect(full.d, `${level.id}/${id} 披薩盒深`).toBeLessThanOrEqual(base.d + 0.01);
        }
      }
    }
  });

  it('客人桌上：全關卡容器（plate/bowl/bag/box/pan）在桌上縮放後不超出桌面且與盤子相容', async () => {
    const kit = await makeKit();
    for (const level of LEVELS) {
      if (level.service !== 'table' && level.service !== 'buffet') continue;
      const map = parseLevel(level);
      const ware = level.container ?? 'plate';
      const base = bounds(dishBaseShape(kit, ware, []));
      const chairs = map.stations.filter((s) => s.kind === 'chair');
      for (const chair of chairs) {
        const surf = tableSurface(level, map, chair);
        const spot = layoutTablePlates(level, map, chair, 1)[0]!;
        const halfW = (base.w * spot.scale) / 2;
        const halfD = (base.d * spot.scale) / 2;
        const wx = chair.x * TILE + spot.x;
        const wz = chair.y * TILE + spot.z;
        if (ware === 'plate' || ware === 'bowl') {
          expect(
            circleInsideTable(surf, wx, wz, halfW, 0.02),
            `${level.id}/${chair.id} 圓形容器不超出桌面`,
          ).toBe(true);
        } else if (surf.kind === 'rect') {
          expect(Math.abs(wx - surf.cx) + halfW, `${level.id}/${chair.id} 桌寬`).toBeLessThanOrEqual(
            surf.rx + 0.02,
          );
          expect(Math.abs(wz - surf.cz) + halfD, `${level.id}/${chair.id} 桌深`).toBeLessThanOrEqual(
            surf.rz + 0.02,
          );
        } else {
          // 檢查矩形容器（bag/box/pan）四角落在橢圓桌面內
          for (const sx of [-1, 1]) {
            for (const sz of [-1, 1]) {
              const nx = (wx + sx * halfW - surf.cx) / surf.rx;
              const nz = (wz + sz * halfD - surf.cz) / surf.rz;
              expect(nx * nx + nz * nz, `${level.id}/${chair.id} 圓桌角`).toBeLessThanOrEqual(1.15);
            }
          }
        }
      }
    }
  });
});
