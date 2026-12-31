/**
 * 問題 84：雙畫面關畫面上露出另一區，點下去就要走得過去。
 * 照手指的位置點，再讓角色在真的模擬器裡走，走到了才算。
 */
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { cameraSafe, RAIL_LIP } from '../../../src/client/play/model/hold.ts';
import { OPEN_VIEW_LEVELS } from '../../../src/client/play/model/hud.ts';
import {
  createScreenLayout,
  isCellInScreen,
  isCellShown,
  nearestStand,
  type ScreenLayout,
  screenOfPoint,
  shownRect,
  tapInScreen,
} from '../../../src/client/play/model/screens.ts';
import { standsIn } from '../../../src/client/play/model/seats.ts';
import {
  fitScreen,
  type Point,
  project,
  railHeight,
  SHOP_LEVELS,
  TILE,
  TOP,
  unproject,
  type View,
  worldX,
  worldZ,
} from '../../../src/client/play/model/view.ts';
import { cellOf, cellX, cellY } from '../../../src/shared/grid.ts';
import { LEVELS, levelById } from '../../../src/shared/levels/index.ts';
import type { LevelDef } from '../../../src/shared/levels/types.ts';
import { Game } from '../../../src/shared/sim/game.ts';

const SIZES = [
  [667, 325],
  [844, 390],
] as const;
const DUAL = LEVELS.filter((l) => (l.screens?.length ?? 0) > 1);

/** 店面檔有分區的才是分區建模 */
function zoned(id: string): boolean {
  if (!SHOP_LEVELS.has(id)) return false;
  const file = JSON.parse(readFileSync(`assets/glb/shops/${id}.json`, 'utf8'));
  return (file.shops[id].zones?.length ?? 0) > 1;
}

function viewOf(level: LevelDef, layout: ScreenLayout, zone: number, width: number, height: number) {
  const u = Math.min(1.8, Math.max(0.9, Math.min(width / 667, height / 375)));
  const safe = cameraSafe(level, width, height, u, { top: 0, right: 0, bottom: 0, left: 0 });
  const rect = layout.screens[zone]!;
  const { grid } = layout.map;
  const stands = standsIn(level, rect);
  const { world } = fitScreen(
    width,
    height,
    u,
    safe,
    [grid.w, grid.h],
    rect,
    stands,
    SHOP_LEVELS.has(level.id),
  );
  // 食譜欄連凸出的盤子蓋住的地方，手指點不到畫布
  const onScreen = (p: Point) =>
    p.x > 0 && p.x < width && p.y > 0 && p.y < height - railHeight(u) - RAIL_LIP * u;
  return { world, onScreen };
}

/** 走到停下來，回傳停在哪一格 */
function walk(game: Game): number {
  const chef = game.chefs.get(0)!;
  for (let i = 0; i < 1200; i++) {
    game.step();
    game.takeEvents();
    if (i > 2 && !chef.goal && !chef.job && !chef.m.w) break;
  }
  const at = game.entities().c0 as unknown as { x: number; y: number };
  return cellOf(game.map.grid, Math.round(at.x / 256), Math.round(at.y / 256));
}

/** 一格地板上手指點得到它的那一點；整格都被檯面蓋住回 null */
function fingerOn(
  world: View,
  layout: ScreenLayout,
  zone: number,
  shown: Parameters<typeof tapInScreen>[4],
  cell: number,
) {
  const { grid } = layout.map;
  const [gx, gy] = [cellX(grid, cell), cellY(grid, cell)];
  const offsets = [0, -0.11, 0.11, -0.22, 0.22, -0.33, 0.33, -0.44, 0.44];
  for (const dy of offsets)
    for (const dx of offsets) {
      const at = project(world, worldX(grid.w, gx + dx), 0, worldZ(grid.h, gy + dy));
      const hit = tapInScreen(world, layout, zone, at, shown);
      if (hit?.do === 'move' && hit.cell === cell) return at;
    }
  return null;
}

describe('雙畫面關：看得到的另一區點得到、走得到（問題 84）', () => {
  const cases = DUAL.flatMap((level) => [0, 1].map((zone) => [level.id, zone, level] as const));

  it.each(cases)(
    '%s 看著第 %i 區',
    (id, zone, level) => {
      const game = new Game(level, 1);
      game.addChef(0);
      const layout = createScreenLayout(level, game.map);
      const { grid } = game.map;
      const shown = shownRect(layout, zone, zoned(id));
      const other = (c: number) => screenOfPoint(layout, cellX(grid, c), cellY(grid, c)) === 1 - zone;
      const home = [...grid.walk.keys()].find(
        (c) =>
          grid.walk[c] === 1 && !layout.doorTapSet.has(c) && isCellInScreen(layout, zone, c) && !other(c),
      )!;
      const wrong: string[] = [];

      for (const [width, height] of SIZES) {
        const { world, onScreen } = viewOf(level, layout, zone, width, height);
        let walked = 0;

        // 地板：每一格露出來的另一區地板
        for (let c = 0; c < grid.walk.length; c++) {
          if (grid.walk[c] !== 1 || !other(c) || layout.doorTapSet.has(c) || !isCellShown(layout, shown, c))
            continue;
          const centre = project(world, worldX(grid.w, cellX(grid, c)), 0, worldZ(grid.h, cellY(grid, c)));
          if (!onScreen(centre)) continue;
          const at = fingerOn(world, layout, zone, shown, c);
          if (!at) continue; // 整格被高檯面蓋住
          // 每一格開新的一局：一直走下去會超過營業時間，之後就不收指令了
          const run = new Game(level, 1);
          run.addChef(0);
          run.move(0, home, run.tick);
          walk(run);
          run.move(0, c, run.tick);
          const stopped = walk(run);
          if (stopped !== c) wrong.push(`${width} 地板(${cellX(grid, c)},${cellY(grid, c)}) 停在 ${stopped}`);
          walked++;
        }

        // 工作檯、桌椅、箱子：點檯面中心就用它
        for (const s of game.map.stations) {
          if (s.kind === 'door' || !other(s.cell) || !isCellShown(layout, shown, s.cell)) continue;
          const at = project(world, worldX(grid.w, s.x), TOP, worldZ(grid.h, s.y));
          if (!onScreen(at)) continue;
          const hit = tapInScreen(world, layout, zone, at, shown);
          if (hit?.do !== 'use' || hit.station !== s) wrong.push(`${width} ${s.kind}(${s.x},${s.y}) 點不到`);
        }

        // 點在不能站的地方：走到手指那一區
        for (let y = 6; y < height; y += 14)
          for (let x = 6; x < width; x += 14) {
            if (!onScreen({ x, y })) continue;
            const floor = unproject(world, { x, y }, 0);
            const col = floor.x / TILE + (grid.w - 1) / 2;
            const row = floor.z / TILE + (grid.h - 1) / 2;
            const inside = col > 0 && row > 0 && col < grid.w - 1 && row < grid.h - 1;
            const far = inside && other(cellOf(grid, Math.round(col), Math.round(row)));
            if (!far || !isCellShown(layout, shown, cellOf(grid, Math.round(col), Math.round(row)))) continue;
            if (tapInScreen(world, layout, zone, { x, y }, shown)) continue;
            const cell = nearestStand(world, layout, { x, y }, shown);
            const near = cell !== null && Math.hypot(cellX(grid, cell) - col, cellY(grid, cell) - row) < 3;
            if (!near) wrong.push(`${width} 畫面(${x},${y}) → ${cell}`);
          }

        // 整間一個模型的店另一區露出一大片，一定要有很多格走得過去
        if (OPEN_VIEW_LEVELS.has(id)) expect(walked, `${id} 區${zone} ${width}`).toBeGreaterThanOrEqual(8);
      }
      expect(wrong).toEqual([]);
    },
    60_000,
  );

  it('直接點就走得到的提示，只用在整間一個模型的雙畫面店', () => {
    const open = DUAL.filter((l) => SHOP_LEVELS.has(l.id) && !zoned(l.id)).map((l) => l.id);
    expect(open.sort()).toEqual([...OPEN_VIEW_LEVELS].sort());
  });

  it.each(['1-5', '1-6', '2-6'])('%s 樓梯關：沒畫出來的另一層點不到', (id) => {
    const level = levelById(id)!;
    const game = new Game(level, 1);
    const layout = createScreenLayout(level, game.map);
    for (const zone of [0, 1]) expect(shownRect(layout, zone, zoned(id))).toEqual(level.screens![zone]);
  });
});
