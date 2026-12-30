import { cellX, cellY } from '../../../shared/grid.ts';
import { parseLevel } from '../../../shared/levels/parse.ts';
import type { LevelDef, LevelMap } from '../../../shared/levels/types.ts';
import { type Box, cover, hudBoxes } from './bubbles.ts';
import { createScreenLayout } from './screens.ts';
import { standsIn, wholeMap } from './seats.ts';
import {
  fitScreen,
  type Insets,
  project,
  railHeight,
  SHOP_LEVELS,
  TILE,
  TOP,
  worldX,
  worldZ,
} from './view.ts';

/**
 * 「放下」那顆長圓柱（問題 31）：右邊、暫停下面，左邊大圖、右邊名字。
 * 小手機上橫的會蓋住右牆的工作站時，改成直的（圖在上、名字在下）。
 */
export type HoldShape = 'wide' | 'tall';

/** 和 styles.css 的 .holding、.holding.tall 對齊。大小是乘介面倍率前的值 */
export function holdBox(width: number, u: number, safe: Insets, shape: HoldShape): Box {
  // 上面是時間和暫停那一排（高一顆按鈕）；隔一段才不會按錯
  const y = safe.top + 6 * u + Math.max(44 * u, 44) + 12 * u;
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
  half: number = TILE * 0.25,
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
        const [a, b] = [project(world, x - half, TOP, z - half), project(world, x + half, TOP, z + half)];
        return { x: a.x, y: a.y, w: b.x - a.x, h: b.y - a.y };
      });
  });
}

/** 蓋住工作站中間超過十分之一才算擋到（邊角碰到一兩個像素照樣點得到） */
export const hides = (spot: Box, button: Box): boolean => cover(spot, button) > spot.w * spot.h * 0.1;

const rooms = new Map<string, { top: number; bottom: number; right: number }>();
const keyOf = (level: LevelDef, width: number, height: number, u: number, safe: Insets) =>
  [level.id, width, height, u, safe.top, safe.right, safe.bottom, safe.left].join(' ');

/**
 * 鏡頭用的安全區：右上那一排（時間、暫停）或分數牌會蓋到工作站的關卡，上面多留一點，
 * 廚房往下移；雙畫面的門墊中間被食譜欄擋住的關卡，下面多留一點，整張圖往上讓（問題 48）。
 * 4-4 客人站在下緣，鏡頭原本貼住最後一排、後牆被裁掉，上面固定多留一點把視角拉遠
 * （宇 2026-12-26 20:11）；多留到 44 是為了右牆屋簷的披薩招牌完整露在時間牌下方
 * （問題 51，20:25／20:40：招牌本身不挪，挪了會穿進牆柱）。其他關卡原樣不動。
 * 介面本身照真正的安全區擺。
 */
const BACK_WALL_ROOM: Readonly<Record<string, number>> = { '4-4': 44 };
/** 2-5 上課鐘倒數條（兩行，對齊右上角時間牌正下方；寬度留空給右側的「暫停」與直式「放下」） */
export function bellBarBox(width: number, u: number, safe: Insets): Box {
  const [, , clock] = hudBoxes(width, u, safe);
  const w = 120 * u;
  const h = 48 * u;
  return {
    x: clock!.x + clock!.w - w,
    y: clock!.y + clock!.h + 6 * u,
    w,
    h,
  };
}

export function cameraSafe(level: LevelDef, width: number, height: number, u: number, safe: Insets): Insets {
  const key = keyOf(level, width, height, u, safe);
  let room = rooms.get(key);
  if (room === undefined) {
    const map = parseLevel(level);
    const [score, , clock, pause] = hudBoxes(width, u, safe);
    const bell = level.bell ? bellBarBox(width, u, safe) : null;
    const guards = bell ? [score!, clock!, pause!, bell] : [score!, clock!, pause!];
    const covered = (top: number, bottom: number, right = 0) =>
      stationTops(level, map, width, height, u, {
        ...safe,
        top: safe.top + top,
        bottom: safe.bottom + bottom,
        right: safe.right + right,
      }).some((station) => guards.some((button) => overlaps(station, button)));
    let top = BACK_WALL_ROOM[level.id] ?? 0;
    // 問題 48：雙畫面的門墊前緣不能落在食譜欄（連凸出的盤子和菜名）後面，
    // 不然點門墊會打開食譜、角色不走。下面多留一點，整張圖往上讓。
    const layout = createScreenLayout(level, map);
    const railTop = height - safe.bottom - railHeight(u) - RAIL_LIP * u;
    const matCovered = (topRoom: number, extra: number, right = 0) => {
      if (!layout.split) return false;
      const inset = {
        ...safe,
        top: safe.top + topRoom,
        bottom: safe.bottom + extra,
        right: safe.right + right,
      };
      return layout.screens.some((rect) => {
        const { world } = fitScreen(
          width,
          height,
          u,
          inset,
          [map.grid.w, map.grid.h],
          rect,
          standsIn(level, rect),
          SHOP_LEVELS.has(level.id),
        );
        return layout.mats.some((mat) => {
          // 查前緣（朝鏡頭那邊）而不是正中央：中央還露著、前緣被食譜欄蓋住時一樣點不到
          const at = project(
            world,
            worldX(map.grid.w, cellX(map.grid, mat)),
            0,
            worldZ(map.grid.h, cellY(map.grid, mat)) + TILE * 0.35,
          );
          return at.y > railTop;
        });
      });
    };
    let bottom = 0;
    // 上下互相影響（下面讓了，上面可能又蓋到）：來回算到穩定
    for (let round = 0; round < 4; round++) {
      while (top < MOST_ROOM && covered(top, bottom)) top += 2;
      while (bottom < MOST_ROOM && matCovered(top, bottom)) bottom += 2;
      if (!covered(top, bottom) && !matCovered(top, bottom)) break;
    }
    let right = 0;
    // 雙畫面關上方最多讓 12px（原標準）：門墊前緣要讓、下面多留會把上排工作站推向
    // 右上時間牌，上面再往下讓廚房就太矮。改成右邊多留一點，整間廚房往左推離時間牌，
    // 上方停在 12px；工作站和門墊一樣要全露出來，找不到就退回上面多讓的舊算法。
    if (layout.split && top > TOP_ROOM && BACK_WALL_ROOM[level.id] === undefined) {
      for (let r = 2; r <= MOST_ROOM; r += 2) {
        let b = bottom;
        while (b < MOST_ROOM && matCovered(TOP_ROOM, b, r)) b += 2;
        if (!covered(TOP_ROOM, b, r) && !matCovered(TOP_ROOM, b, r)) {
          top = TOP_ROOM;
          bottom = b;
          right = r;
          break;
        }
      }
    }
    // 2-6 一樓右側 (15,11) 的砧板在 667×325 會擦到直式「放下」按鈕左下角：右邊略微多留一點避開
    const tallHold = holdBox(width, u, safe, 'tall');
    const hidesTall = (r: number) =>
      level.id === '2-6' &&
      stationSpots(level, map, width, height, u, {
        ...safe,
        top: safe.top + top,
        bottom: safe.bottom + bottom,
        right: safe.right + r,
      }).some((s) => hides(s, tallHold));
    while (right < MOST_ROOM && hidesTall(right)) right += 2;
    room = { top, bottom, right };
    rooms.set(key, room);
  }
  return room.top === 0 && room.bottom === 0 && room.right === 0
    ? safe
    : {
        ...safe,
        top: safe.top + room.top,
        bottom: safe.bottom + room.bottom,
        right: safe.right + room.right,
      };
}

/** 食譜欄的盤子和菜名凸出上緣多少（乘介面倍率前，styles.css 的 .dome／.tray > b） */
export const RAIL_LIP = 10;

/** 最多往下讓這麼多（px）。超過代表版面要重想，測試會擋下來 */
const MOST_ROOM = 64;

/** 雙畫面關鏡頭上方最多讓這麼多（px），不夠就改右邊多留（見 cameraSafe） */
const TOP_ROOM = 12;

/** 整張檯面（含前後緣）在畫面上的範圍：上面那排介面看的是這個，蓋到一角就看得出來 */
export const stationTops = (
  level: LevelDef,
  map: LevelMap,
  width: number,
  height: number,
  u: number,
  safe: Insets,
): Box[] => stationSpots(level, map, width, height, u, safe, TILE * 0.45);

/** 邊緣擦到一點點不算 */
export const overlaps = (top: Box, button: Box): boolean => cover(top, button) > top.w * top.h * 0.04;

const shapes = new Map<string, HoldShape>();

/** 橫的放得下就用橫的。同一關同一個畫面大小固定一種，拿起放下時不會變來變去 */
export function holdShape(
  level: LevelDef,
  width: number,
  height: number,
  u: number,
  safe: Insets,
): HoldShape {
  const key = keyOf(level, width, height, u, safe);
  let shape = shapes.get(key);
  if (!shape) {
    if (level.bell) {
      // 有上課鐘倒數條佔住時間牌正下方，「放下」固定改直式放暫停正下方，互不重疊
      shape = 'tall';
    } else {
      const wide = holdBox(width, u, safe, 'wide');
      const camera = cameraSafe(level, width, height, u, safe);
      const spots = stationSpots(level, parseLevel(level), width, height, u, camera);
      shape = spots.some((s) => hides(s, wide)) ? 'tall' : 'wide';
    }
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
