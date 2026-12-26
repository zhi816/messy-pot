import { parseLevel } from '../../../shared/levels/parse.ts';
import type { LevelDef, LevelMap } from '../../../shared/levels/types.ts';
import { type Box, cover } from './bubbles.ts';
import { createScreenLayout } from './screens.ts';
import { standsIn, wholeMap } from './seats.ts';
import { fitScreen, type Insets, project, SHOP_LEVELS, TILE, TOP, worldX, worldZ } from './view.ts';

/**
 * 「放下」那顆長圓柱（問題 31）：右邊、暫停下面，左邊大圖、右邊名字。
 * 小手機上橫的會蓋住右牆的工作站時，改成直的（圖在上、名字在下）。
 */
export type HoldShape = 'wide' | 'tall';

/** 和 styles.css 的 .holding、.holding.tall 對齊。大小是乘介面倍率前的值 */
export function holdBox(width: number, u: number, safe: Insets, shape: HoldShape): Box {
  // 暫停的下緣是 4.45rem＋8px＋一顆按鈕的高；再隔一段才不會按錯
  const y = safe.top + 44.5 * u + 8 + Math.max(44 * u, 44) + 12 * u;
  const [w, h, edge] =
    shape === 'wide' ? [104 * u, Math.max(52 * u, 48), 6 * u] : [Math.max(48 * u, 46), 84 * u, 2 * u];
  return { x: width - safe.right - edge - w, y, w, h };
}

/** 這一關各區工作站的檯面中間（點的就是這裡），半格寬的小框 */
export function stationSpots(
  level: LevelDef,
  map: LevelMap,
  width: number,
  height: number,
  u: number,
  safe: Insets,
): Box[] {
  const { w, h } = map.grid;
  const layout = createScreenLayout(level, map);
  const rects = layout.split ? layout.screens : [wholeMap(map)];
  return rects.flatMap((rect) => {
    const { world } = fitScreen(
      width,
      height,
      u,
      safe,
      [w, h],
      rect,
      standsIn(level, rect),
      SHOP_LEVELS.has(level.id),
    );
    const [ox, oy, rw, rh] = rect;
    return map.stations
      .filter((s) => s.x >= ox && s.x < ox + rw && s.y >= oy && s.y < oy + rh)
      .map((s) => {
        const [x, z] = [worldX(w, s.x), worldZ(h, s.y)];
        const [a, b] = [
          project(world, x - TILE * 0.25, TOP, z - TILE * 0.25),
          project(world, x + TILE * 0.25, TOP, z + TILE * 0.25),
        ];
        return { x: a.x, y: a.y, w: b.x - a.x, h: b.y - a.y };
      });
  });
}

/** 蓋住工作站中間超過十分之一才算擋到（邊角碰到一兩個像素照樣點得到） */
export const hides = (spot: Box, button: Box): boolean => cover(spot, button) > spot.w * spot.h * 0.1;

const shapes = new Map<string, HoldShape>();

/** 橫的放得下就用橫的。同一關同一個畫面大小固定一種，拿起放下時不會變來變去 */
export function holdShape(
  level: LevelDef,
  width: number,
  height: number,
  u: number,
  safe: Insets,
): HoldShape {
  const key = [level.id, width, height, u, safe.top, safe.right, safe.bottom, safe.left].join(' ');
  let shape = shapes.get(key);
  if (!shape) {
    const wide = holdBox(width, u, safe, 'wide');
    const spots = stationSpots(level, parseLevel(level), width, height, u, safe);
    shape = spots.some((s) => hides(s, wide)) ? 'tall' : 'wide';
    shapes.set(key, shape);
  }
  return shape;
}

/** 這一關這個畫面大小，「放下」出現時占哪裡。客人的泡泡一直讓開它，拿起東西時才不會跳位置 */
export const holdKeep = (
  level: LevelDef,
  view: { width: number; height: number },
  u: number,
  safe: Insets,
): Box => holdBox(view.width, u, safe, holdShape(level, view.width, view.height, u, safe));
