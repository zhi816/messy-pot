/**
 * 問題 84：看得到的整座樓梯（每一階、兩側扶手）點了都要上下樓。
 * 樓梯畫在哪，直接讀店面模型的三角面投影到畫面上算，不用遊戲自己的判定框。
 */
import { beforeAll, describe, expect, it } from 'vitest';
import { cameraSafe, RAIL_LIP } from '../../../src/client/play/model/hold.ts';
import {
  createScreenLayout,
  isCellInScreen,
  type ScreenLayout,
  screenOfPoint,
  shownRect,
  tapInScreen,
} from '../../../src/client/play/model/screens.ts';
import { standsIn } from '../../../src/client/play/model/seats.ts';
import {
  fitScreen,
  type Point,
  pick,
  project,
  railHeight,
  SHOP_LEVELS,
  TILE,
  TOP,
  unproject,
  type View,
  worldX,
} from '../../../src/client/play/model/view.ts';
import { cellX, cellY } from '../../../src/shared/grid.ts';
import { levelById } from '../../../src/shared/levels/index.ts';
import type { LevelDef } from '../../../src/shared/levels/types.ts';
import { Game } from '../../../src/shared/sim/game.ts';
import { meshTriangles, type Triangle } from '../../helpers/glb.ts';

const SIZES = [
  [667, 325],
  [844, 390],
] as const;
const STEP = 4;
/** 手指按在扶手邊上幾像素內都算按扶手 */
const FINGER = 8;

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
  // 食譜欄蓋住的地方手指點不到畫布
  return { world, bottom: height - railHeight(u) - RAIL_LIP * u, width };
}

/** 模型裡樓梯和扶手的三角面：樓梯那幾格左右各多 0.2 公尺、離開地面的部分 */
async function stairMesh(level: LevelDef, layout: ScreenLayout, zone: number): Promise<Triangle[]> {
  const group = `shop_${level.id}_${zone === layout.split!.highIndex ? 'a' : 'b'}`;
  const tris = await meshTriangles(`assets/glb/shops/${level.id}-lite.glb`, [group, `${group}_walls`]);
  const { grid } = layout.map;
  const cols = layout.mats.map((m) => cellX(grid, m));
  const x0 = worldX(grid.w, Math.min(...cols)) - TILE / 2 - 0.21;
  const x1 = worldX(grid.w, Math.max(...cols)) + TILE / 2 + 0.21;
  // 樓下的樓梯往後上、樓上的往前下；超出這個前後範圍的是別的東西（牆上裝飾等）
  const [back, front] = zone === layout.split!.highIndex ? [-1.9, 1.2] : [-0.6, 1.7];
  return tris.filter(
    (t) =>
      t.every(([x, , z]) => x >= x0 && x <= x1 && z >= back && z <= front) &&
      t.some(([, y]) => Math.abs(y) > 0.05),
  );
}

/** 畫面上每 step 像素一點，落在任一個三角面裡的那些 */
function samples(
  world: View,
  tris: readonly Triangle[],
  width: number,
  bottom: number,
  step = STEP,
): Point[] {
  const found = new Map<string, Point>();
  for (const tri of tris) {
    const [a, b, c] = tri.map(([x, y, z]) => project(world, x, y, z)) as [Point, Point, Point];
    const side = (p: Point, q: Point, r: Point) => (q.x - p.x) * (r.y - p.y) - (q.y - p.y) * (r.x - p.x);
    const x0 = Math.ceil(Math.max(0, Math.min(a.x, b.x, c.x)) / step) * step;
    const y0 = Math.ceil(Math.max(0, Math.min(a.y, b.y, c.y)) / step) * step;
    for (let x = x0; x <= Math.min(width, Math.max(a.x, b.x, c.x)); x += step) {
      for (let y = y0; y <= Math.min(bottom, Math.max(a.y, b.y, c.y)); y += step) {
        const p = { x, y };
        const [u, v, w] = [side(a, b, p), side(b, c, p), side(c, a, p)];
        if ((u >= 0 && v >= 0 && w >= 0) || (u <= 0 && v <= 0 && w <= 0)) found.set(`${x},${y}`, p);
      }
    }
  }
  return [...found.values()];
}

describe.each(['1-5', '1-6', '2-6'])('%s 樓梯整座都點得到（問題 84）', (id) => {
  const level = levelById(id)!;
  const game = new Game(level, 1);
  const layout = createScreenLayout(level, game.map);
  const { grid } = game.map;
  const floorOf = (cell: number) => screenOfPoint(layout, cellX(grid, cell), cellY(grid, cell));
  const meshes: Triangle[][] = [];
  beforeAll(async () => {
    for (const zone of [0, 1]) meshes[zone] = await stairMesh(level, layout, zone);
  });

  it.each([0, 1])('看著第 %i 區：樓梯上每一點都有反應、幾乎都上下樓', (zone) => {
    const shown = shownRect(layout, zone, true);
    const crossed = new Set<number>();
    for (const [width, height] of SIZES) {
      const { world, bottom } = viewOf(level, layout, zone, width, height);
      const points = samples(world, meshes[zone]!, width, bottom);
      expect(points.length, `${width} 取樣點`).toBeGreaterThan(100);
      let across = 0;
      const silent: Point[] = [];
      for (const at of points) {
        const hit = tapInScreen(world, layout, zone, at, shown);
        if (!hit) silent.push(at);
        else if (hit.do === 'move' && floorOf(hit.cell) === 1 - zone) {
          across++;
          crossed.add(hit.cell);
        }
      }
      expect(silent, `${width} 沒反應的點`).toEqual([]);
      // 剩下的是手指同時按在這一層的工作檯或地板上，以它們為準
      expect(across / points.length, `${width} 上下樓比例`).toBeGreaterThan(0.9);
    }
    // 落點真的走得到另一層
    for (const cell of crossed) {
      const run = new Game(level, 1);
      run.addChef(0);
      const start = [...grid.walk.keys()].find(
        (c) => grid.walk[c] === 1 && !layout.doorTapSet.has(c) && floorOf(c) === zone,
      )!;
      for (const dest of [start, cell]) {
        run.move(0, dest, run.tick);
        const chef = run.chefs.get(0)!;
        for (let i = 0; i < 1200; i++) {
          run.step();
          run.takeEvents();
          if (i > 2 && !chef.goal && !chef.job && !chef.m.w) break;
        }
      }
      const at = run.entities().c0 as unknown as { x: number; y: number };
      expect([Math.round(at.x / 256), Math.round(at.y / 256)]).toEqual([
        cellX(grid, cell),
        cellY(grid, cell),
      ]);
    }
  });

  it.each([0, 1])('看著第 %i 區：工作檯和地板沒有被樓梯搶走', (zone) => {
    const shown = shownRect(layout, zone, true);
    const stolen: string[] = [];
    for (const [width, height] of SIZES) {
      const { world, bottom } = viewOf(level, layout, zone, width, height);
      // 模型的樓梯和扶手蓋住的地方（加手指的寬度），看到的是樓梯，不是後面的地板
      const covered = new Set<string>();
      for (const p of samples(world, meshes[zone]!, width, bottom, 1))
        for (let dx = -FINGER; dx <= FINGER; dx++)
          for (let dy = -FINGER; dy <= FINGER; dy++) covered.add(`${p.x + dx},${p.y + dy}`);
      for (let y = 3; y < bottom; y += 6)
        for (let x = 3; x < width; x += 6) {
          const plain = pick(world, layout.map, { x, y }, layout.doorTapSet);
          if (!plain) continue;
          const cell = plain.do === 'use' ? plain.station.cell : plain.cell;
          if (!isCellInScreen(layout, zone, cell) || floorOf(cell) !== zone) continue;
          if (plain.do === 'move' && (grid.walk[cell] !== 1 || layout.doorTapSet.has(cell))) continue;
          // 只是靠得近（手指寬容範圍）的不算：要正正按在那一格上
          const on = [0, TOP].some((h) => {
            const p = unproject(world, { x, y }, h);
            const col = Math.round(p.x / TILE + (grid.w - 1) / 2);
            const row = Math.round(p.z / TILE + (grid.h - 1) / 2);
            return col === cellX(grid, cell) && row === cellY(grid, cell);
          });
          if (!on) continue;
          if (covered.has(`${x},${y}`)) continue;
          const hit = tapInScreen(world, layout, zone, { x, y }, shown);
          const same =
            plain.do === 'use'
              ? hit?.do === 'use' && hit.station === plain.station
              : hit?.do === 'move' && hit.cell === cell;
          if (!same)
            stolen.push(`${width} (${x},${y}) ${plain.do} ${cellX(grid, cell)},${cellY(grid, cell)}`);
        }
    }
    expect(stolen).toEqual([]);
  });
});
