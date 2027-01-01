/**
 * 問題 79：12 關每一區都要點得動。
 * 畫面上任何一點都有事做；每個可站格都點得到；每個工作檯點檯面中心就用它。
 */
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { cameraSafe } from '../../../src/client/play/model/hold.ts';
import {
  createScreenLayout,
  isCellInScreen,
  isCellShown,
  isStationInScreen,
  nearestStand,
  shownRect,
  tapInScreen,
} from '../../../src/client/play/model/screens.ts';
import { standsIn } from '../../../src/client/play/model/seats.ts';
import {
  fitScreen,
  project,
  SHOP_LEVELS,
  TOP,
  type View,
  worldX,
  worldZ,
} from '../../../src/client/play/model/view.ts';
import { cellOf } from '../../../src/shared/grid.ts';
import { LEVELS, levelById } from '../../../src/shared/levels/index.ts';
import { isSoon } from '../../../src/shared/levels/release.ts';
import { Terrain } from '../../../src/shared/levels/terrain.ts';

const IDS = LEVELS.map((l) => l.id).filter((id) => !isSoon(id));
const SIZES = [
  [667, 325],
  [844, 390],
] as const;

/** 店面檔有分區的才是分區建模 */
const zoned = (id: string): boolean =>
  (JSON.parse(readFileSync(`assets/glb/shops/${id}.json`, 'utf8')).shops[id].zones?.length ?? 0) > 1;

function screensOf(id: string) {
  const level = levelById(id)!;
  const { map } = new Terrain(level);
  const layout = createScreenLayout(level, map);
  const views: { zone: number; width: number; height: number; world: View }[] = [];
  for (const [zone, rect] of layout.screens.entries())
    for (const [width, height] of SIZES) {
      const u = Math.min(1.8, Math.max(0.9, Math.min(width / 667, height / 375)));
      const safe = cameraSafe(level, width, height, u, { top: 0, right: 0, bottom: 0, left: 0 });
      const size = [map.grid.w, map.grid.h] as const;
      const { world } = fitScreen(
        width,
        height,
        u,
        safe,
        size,
        rect,
        standsIn(level, rect),
        SHOP_LEVELS.has(id),
      );
      views.push({ zone, width, height, world });
    }
  return { map, layout, views };
}

describe('點了一定有反應（問題 79）：每個開放關卡、兩種尺寸', () => {
  for (const id of IDS) {
    it(`${id}`, () => {
      const { map, layout, views } = screensOf(id);
      const { grid } = map;
      const wrong: string[] = [];
      for (const { zone, width, height, world } of views) {
        const where = `區${zone} ${width}`;
        const shown = shownRect(layout, zone, zoned(id));
        for (let y = 3; y < height; y += 12)
          for (let x = 3; x < width; x += 12) {
            const at = { x, y };
            const hit = tapInScreen(world, layout, zone, at, shown);
            if (hit) continue;
            const cell = nearestStand(world, layout, at, shown);
            if (
              cell === null ||
              grid.walk[cell] !== 1 ||
              layout.matSet.has(cell) ||
              !isCellShown(layout, shown, cell)
            )
              wrong.push(`${where} 畫面(${x},${y}) → ${cell}`);
          }
        for (let gy = 0; gy < grid.h; gy++)
          for (let gx = 0; gx < grid.w; gx++) {
            const c = cellOf(grid, gx, gy);
            // 門墊和它前一格是點門換區，另外有測試
            if (grid.walk[c] !== 1 || !isCellInScreen(layout, zone, c) || layout.doorTapSet.has(c)) continue;
            const tap = (dx: number, dy: number) =>
              tapInScreen(
                world,
                layout,
                zone,
                project(world, worldX(grid.w, gx + dx), 0, worldZ(grid.h, gy + dy)),
                shown,
              );
            let reach = 0;
            for (let i = -4; i <= 4; i++)
              for (let j = -4; j <= 4; j++) {
                const hit = tap(i * 0.11, j * 0.11);
                if (hit?.do === 'move' && hit.cell === c) reach++;
              }
            // 整張料理檯後面那格大半被檯面蓋住，露出來的那一條要點得到
            if (reach < 8) wrong.push(`${where} 地板(${gx},${gy}) 只有 ${reach}/81 點得到`);
            // 椅子、桌子、垃圾桶比一格小：後面那格點正中央就要走過去
            const front = map.byCell.get(c + grid.w);
            if (front && ['chair', 'table', 'trash'].includes(front.kind)) {
              const hit = tap(0, 0);
              if (hit?.do !== 'move' || hit.cell !== c)
                wrong.push(`${where} ${front.kind} 後面(${gx},${gy}) 點不到`);
            }
          }
        for (const s of map.stations) {
          if (s.kind === 'door' || !isStationInScreen(layout, zone, s)) continue;
          const hit = tapInScreen(
            world,
            layout,
            zone,
            project(world, worldX(grid.w, s.x), TOP, worldZ(grid.h, s.y)),
            shown,
          );
          if (hit?.do !== 'use' || hit.station !== s) wrong.push(`${where} ${s.kind}(${s.x},${s.y}) 點不到`);
        }
      }
      expect(wrong).toEqual([]);
    });
  }
});
