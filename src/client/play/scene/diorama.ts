import type { LevelDef } from '../../../shared/levels/types.ts';
import { recipeOf } from '../../../shared/recipes.ts';
import { menuOf, partSteps } from '../model/hud.ts';
import { newDishes } from '../model/pictures.ts';
import { TILE } from '../model/view.ts';
import { dishShape, foodShape } from './food.ts';
import type { Kit } from './kit.ts';
import { machineShape, tableShape } from './kitchen.ts';
import { guestShape } from './old-guests.ts';
import { fuse, put, type Shape } from './shape.ts';

/**
 * 還沒換新店面的關卡，選關卡片上的小縮圖：後面一排設備，前面一盤這關的菜。
 * 全部照關卡資料擺，加新關卡不用另外做圖。有新店面的關卡用先拍好的店面照片（shop-thumbs.ts，問題 25）。
 */

/** 縮圖要看得到牆：遊戲裡的牆沉在檯面後面，這裡往下移一點就好 */
const WALL_DOWN = -0.34;
/** 前面那盤菜放大到多寬（公尺） */
const HERO = 0.95;

export function dioramaShape(kit: Kit, level: LevelDef): Shape {
  const { venue, index } = level;
  const menu = menuOf(level);
  const fresh = newDishes(level);
  const hero = fresh[0] ?? menu[index % menu.length]!;
  const side = [...fresh, ...menu].find((d) => d !== hero);
  // 每三關有一關拍客人，同一排的卡片才不會都一樣
  const people = index % 3 === 0;
  const shapes: Shape[] = [];
  const add = (shape: Shape, x: number, z: number, y = 0, s = 1) => shapes.push(put(shape, { x, y, z, s }));
  const dish = (id: string, x: number, z: number, y: number, width: number) => {
    const r = recipeOf(id);
    const shape = dishShape(kit, r.container, r.parts);
    const { wide, tall } = sizeOf(shape);
    // 淺盤看起來比碗小，放大一點；高的杯子照高度算，才不會頂到上緣
    add(shape, x, z, y, (width * (tall < wide * 0.3 ? 1.25 : 1)) / Math.max(wide, tall * 1.5));
  };

  for (let x = -3; x <= 3; x++)
    for (let z = -1; z <= 2; z++) add(kit.piece('floor', venue, (x + z) % 2 !== 0), x * TILE, z * TILE);
  const back = people && level.service === 'table' ? -0.65 : -0.1;
  const deco = [['wall_window'], ['wall_shelf'], ['wall_window', 'wall_shelf']][index % 3]!;
  for (let x = -2; x <= 2; x++) {
    const name = Math.abs(x) === 2 ? 'wall' : (deco[x + 1] ?? (x === 1 ? 'wall_window' : 'wall'));
    add(kit.piece(name, venue), x * TILE, back, WALL_DOWN);
  }

  if (people && level.service === 'table') {
    const spots = [
      [-0.72, 0.05],
      [0.72, 0.05],
      [0, 0.5],
    ].slice(0, index > 3 ? 3 : 2);
    spots.forEach(([x, z], k) => {
      add(tableShape(kit.palette(venue).pal.awning ?? '#ef6a52'), x!, z!);
      add(guestShape(kit, (index * 7 + k * 5) * 977 + 13), x!, z! - 0.42);
      dish(menu[k % menu.length]!, x!, z!, 0.4, 0.42);
    });
    return fuse(...shapes);
  }

  // 這關用得到的設備，最多三台；不夠就放裝食材的檯子
  const parts = [hero, ...menu].flatMap(partSteps);
  const steps = [...new Set(parts.flatMap((p) => p.steps))].sort(
    (a, b) => Number(a === '切') - Number(b === '切'),
  );
  const raws = [...new Set(parts.map((p) => p.item))];
  const slots = [0, 1, -1, 2, -2];
  slots.forEach((x, k) => {
    const step = k < 3 ? steps[k] : undefined;
    const raw = raws[k % raws.length];
    add(step ? machineShape(kit, step, venue) : kit.piece('counter', venue), x * TILE, 0);
    if (!step && raw && k < 3) add(foodShape(kit, raw), x * TILE, 0.02, 0.52, 1.6);
  });
  if (people)
    [-0.62, 0, 0.62].forEach((x, k) => {
      add(guestShape(kit, (index * 7 + k * 5) * 977 + 13), x, 0.72 + (k === 1 ? 0.1 : 0), -0.1);
    });
  else {
    dish(hero, side ? -0.34 : -0.1, 0.86, 0, HERO);
    if (side && index > 1) dish(side, 0.64, 0.8, 0, HERO * 0.72);
    else if (raws[0]) add(foodShape(kit, raws[0]), 0.72, 0.86, 0, 2.1);
  }
  return fuse(...shapes);
}

function sizeOf(s: Shape): { wide: number; tall: number } {
  let [r, tall] = [0.01, 0];
  for (let k = 0; k < s.p.length; k += 3) {
    r = Math.max(r, Math.hypot(s.p[k]!, s.p[k + 2]!));
    tall = Math.max(tall, s.p[k + 1]!);
  }
  return { wide: r * 2, tall };
}
