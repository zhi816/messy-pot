import { describe, expect, it } from 'vitest';
import { cameraSafe, RAIL_LIP } from '../../../src/client/play/model/hold.ts';
import {
  createScreenLayout,
  crossViaNearestMat,
  isStationInScreen,
  nearestDoorMat,
  resolveScreen,
  resolveTapCell,
} from '../../../src/client/play/model/screens.ts';
import { standsIn } from '../../../src/client/play/model/seats.ts';
import {
  fitScreen,
  type Point,
  pick,
  project,
  railHeight,
  SHOP_LEVELS,
  TOP,
  type View,
  worldX,
  worldZ,
} from '../../../src/client/play/model/view.ts';
import type { Json } from '../../../src/shared/entities.ts';
import { cellOf, cellX, cellY } from '../../../src/shared/grid.ts';
import { LEVELS } from '../../../src/shared/levels/index.ts';
import type { LevelDef } from '../../../src/shared/levels/types.ts';
import { Game } from '../../../src/shared/sim/game.ts';
import { Bot } from '../../helpers/bot.ts';
import { doHost } from '../../helpers/escort.ts';

// 大場地分兩個畫面，要點門墊才走得到另一區。門墊點不到就整關卡住，所以這裡照手指點的位置一格一格量
const none = { top: 0, right: 0, bottom: 0, left: 0 };
const PHONES = [
  [667, 325],
  [667, 375],
  [844, 390],
  [852, 393],
] as const;
const twoScreens = LEVELS.filter((l) => (l.screens?.length ?? 0) > 1);

function open(level: LevelDef, crew: number, w: number, h: number) {
  const game = new Game(level, crew);
  const layout = createScreenLayout(level, game.map);
  const { grid } = game.map;
  const u = Math.min(1.8, Math.max(0.9, Math.min(w / 667, h / 375)));
  const views = layout.screens.map(
    (r) =>
      fitScreen(
        w,
        h,
        u,
        cameraSafe(level, w, h, u, none),
        [grid.w, grid.h],
        r,
        standsIn(level, r),
        SHOP_LEVELS.has(level.id),
      ).world,
  );
  // 食譜欄連凸出的盤子和菜名都算擋住（問題 48）：門墊中間要在那上面才點得到
  const shown = (p: Point) => p.x > 0 && p.x < w && p.y > 0 && p.y < h - railHeight(u) - RAIL_LIP * u;
  return { game, layout, grid, views, shown };
}

/** 一格裡平均取 20×20 個點，有多少比例點下去符合 ok */
function share(
  v: View,
  x: (col: number) => number,
  z: (row: number) => number,
  y: number,
  at: [number, number],
  ok: (p: Point) => boolean,
) {
  let hit = 0;
  for (let i = 0; i < 20; i++)
    for (let j = 0; j < 20; j++)
      if (ok(project(v, x(at[0] + (i - 9.5) / 20), y, z(at[1] + (j - 9.5) / 20)))) hit++;
  return hit / 400;
}

describe.each(PHONES)('門墊點得到（%i×%i）', (w, h) => {
  it.each(twoScreens.map((l) => [l.id, l] as const))(
    '%s：門墊、門墊前一格和旁邊的檯面都有六成以上點得到（問題 58）',
    (_, level) => {
      const { game, layout, grid, views, shown } = open(level, 2, w, h);
      const { map } = game;
      const x = (c: number) => worldX(grid.w, c);
      const z = (r: number) => worldZ(grid.h, r);
      views.forEach((v, screen) => {
        for (const mat of layout.mats) {
          const at: [number, number] = [cellX(grid, mat), cellY(grid, mat)];
          const crosses = (p: Point) => {
            const hit = pick(v, map, p, layout.doorTapSet);
            if (!shown(p) || hit?.do !== 'move') return false;
            const dest = resolveTapCell(layout, hit.cell, screen, layout.screens[screen]!);
            return dest !== null && dest !== hit.cell;
          };
          expect(share(v, x, z, 0, at, crosses), `門墊 ${at} 畫面 ${screen}`).toBeGreaterThanOrEqual(0.6);
          expect(crosses(project(v, x(at[0]), 0, z(at[1]))), `門墊 ${at} 正中央 畫面 ${screen}`).toBe(true);
          // 問題 58：門墊靠玩家這側的前一格（approach）也算點門，跨到對面，不只是走過去站著
          const split = layout.split!;
          const toward = screen === split.lowIndex ? -1 : 1;
          const approach: [number, number] =
            split.axis === 'y' ? [at[0], at[1] + toward] : [at[0] + toward, at[1]];
          const approachCell = cellOf(grid, approach[0], approach[1]);
          // 2-6 定案樓上 (7,6) 為椅子直接貼著樓梯 (7,7)，screens.ts 的 approachOf 不把站位／椅子納入兩格判定；只測可走空地
          if (grid.walk[approachCell] === 1 && !map.byCell.has(approachCell)) {
            expect(
              share(v, x, z, 0, approach, crosses),
              `門墊前一格 ${approach} 畫面 ${screen}`,
            ).toBeGreaterThanOrEqual(0.6);
            expect(
              crosses(project(v, x(approach[0]), 0, z(approach[1]))),
              `門墊前一格 ${approach} 正中央 畫面 ${screen}`,
            ).toBe(true);
          }
          // 門墊後面是牆的話，點在牆腳也算點門墊
          const behind = mat - grid.w;
          if (!grid.walk[behind] && !map.byCell.has(behind))
            expect(crosses(project(v, x(at[0]), 0, z(at[1] - 0.7))), `門墊 ${at} 後面的牆`).toBe(true);
          for (const s of map.stations) {
            // 門墊旁邊、和門墊前一格旁邊的櫃台都不能被兩格判定吃掉
            const nearMat = Math.max(Math.abs(s.x - at[0]), Math.abs(s.y - at[1])) <= 1;
            const nearApproach = Math.max(Math.abs(s.x - approach[0]), Math.abs(s.y - approach[1])) <= 1;
            if (!nearMat && !nearApproach) continue;
            if (s.kind === 'door' || !isStationInScreen(layout, screen, s)) continue;
            const uses = (p: Point) => {
              const hit = pick(v, map, p, layout.doorTapSet);
              return hit?.do === 'use' && hit.station === s;
            };
            expect(share(v, x, z, TOP, [s.x, s.y], uses), `${s.kind} ${s.x},${s.y}`).toBeGreaterThanOrEqual(
              0.6,
            );
            expect(uses(project(v, x(s.x), TOP, z(s.y))), `${s.kind} 正中央`).toBe(true);
          }
        }
      });
    },
  );

  it.each(twoScreens.flatMap((l) => [1, 2, 4].map((crew) => [l.id, crew, l] as const)))(
    '%s %i 人：只靠點畫面，整關玩得完、有星星',
    (_, crew, level) => {
      const { game, layout, grid, views, shown } = open(level, crew, w, h);
      const { map } = game;
      const seen: (number | null)[] = Array.from({ length: crew }, () => null);
      const bots = Array.from({ length: crew }, (_v, s) => {
        game.addChef(s);
        return { bot: new Bot(s, level), ready: s * 3 };
      });
      const missed: string[] = [];
      let crossed = 0;
      while (!game.over && game.tick < 20_000) {
        for (const b of bots) {
          const s = b.bot.seat;
          const entities = new Map<string, Json>(Object.entries(game.entities()));
          const me = entities.get(`c${s}`) as { x: number; y: number };
          const pos = { x: me.x / 256, y: me.y / 256 };
          const screen = resolveScreen(layout, pos, seen[s]!);
          seen[s] = screen;
          const chef = game.chefs.get(s)!;
          if (chef.goal || chef.job || chef.m.w) b.ready = game.tick + 6;
          if (game.tick < b.ready) continue;
          const v = views[screen]!;
          const seatCmd = b.bot.thinkSeat({ level, map, tick: game.tick, entities });
          if (seatCmd) {
            // 帶位（問題 85）：要點的東西（客人、桌子）在這個畫面就點，不在就先換區
            if (seatCmd.do === 'wait' || (seatCmd.do === 'lead' && !seatCmd.on)) {
              doHost(game, s, seatCmd);
              b.ready = game.tick + 6;
              continue;
            }
            const inside = (x: number, y: number) => {
              const [ox, oy, sw, sh] = layout.screens[screen]!;
              return x >= ox && x < ox + sw && y >= oy && y < oy + sh;
            };
            let target: { x: number; y: number; at: number } | undefined;
            if (seatCmd.do === 'lead') {
              const h = entities.get(`h${seatCmd.gid}`) as { slot: number };
              const [x, y] = level.seating!.host![h.slot]!;
              target = { x, y, at: 0.6 };
            } else if (seatCmd.do === 'walk') {
              target = { x: cellX(grid, seatCmd.cell), y: cellY(grid, seatCmd.cell), at: 0 };
            } else {
              const chairs = map.stations.filter((st) => st.table === seatCmd.tid);
              const chair = chairs.find((st) => inside(st.x, st.y)) ?? chairs[0]!;
              target = { x: chair.x, y: chair.y, at: TOP };
            }
            if (inside(target.x, target.y)) {
              const p = project(v, worldX(grid.w, target.x), target.at, worldZ(grid.h, target.y));
              const hit = seatCmd.do === 'seat' ? pick(v, map, p, layout.doorTapSet) : null;
              const tappable =
                seatCmd.do !== 'seat' || (hit?.do === 'use' && hit.station.table === seatCmd.tid);
              if (shown(p) && tappable) doHost(game, s, seatCmd);
              else missed.push(`帶位 ${seatCmd.do} ${target.x},${target.y}`);
              b.ready = game.tick + 6;
              continue;
            }
            const from = cellOf(grid, Math.round(pos.x), Math.round(pos.y));
            const mat = nearestDoorMat(layout, from)!;
            const p = project(v, worldX(grid.w, cellX(grid, mat)), 0, worldZ(grid.h, cellY(grid, mat)));
            const hit = pick(v, map, p, layout.doorTapSet);
            const dest =
              hit?.do === 'move' ? resolveTapCell(layout, hit.cell, screen, layout.screens[screen]!) : null;
            if (!shown(p) || dest === null || dest !== crossViaNearestMat(layout, from, screen)) {
              missed.push(`門墊 ${mat}`);
            } else if (game.move(s, dest, game.tick)) crossed++;
            b.ready = game.tick + 14;
            continue;
          }
          const id = b.bot.think({ level, map, tick: game.tick, entities });
          if (!id) continue;
          const station = map.byId.get(id)!;
          if (isStationInScreen(layout, screen, station)) {
            const p = project(v, worldX(grid.w, station.x), TOP, worldZ(grid.h, station.y));
            const hit = pick(v, map, p, layout.doorTapSet);
            if (shown(p) && hit?.do === 'use' && hit.station === station) game.interact(s, id, game.tick);
            else missed.push(id);
            continue;
          }
          const from = cellOf(grid, Math.round(pos.x), Math.round(pos.y));
          const mat = nearestDoorMat(layout, from)!;
          const p = project(v, worldX(grid.w, cellX(grid, mat)), 0, worldZ(grid.h, cellY(grid, mat)));
          const hit = pick(v, map, p, layout.doorTapSet);
          const dest =
            hit?.do === 'move' ? resolveTapCell(layout, hit.cell, screen, layout.screens[screen]!) : null;
          if (!shown(p) || dest === null || dest !== crossViaNearestMat(layout, from, screen)) {
            missed.push(`門墊 ${mat}`);
          } else if (game.move(s, dest, game.tick)) crossed++;
          b.ready = game.tick + 14;
        }
        game.step();
        game.takeEvents();
      }
      expect(missed).toEqual([]);
      if (crew === 1) expect(crossed).toBeGreaterThan(0);
      expect((game.summary() as { stars: number }).stars).toBeGreaterThanOrEqual(1);
    },
    60_000,
  );
});
