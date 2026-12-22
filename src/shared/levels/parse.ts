import { cellOf, type Grid, standCells } from '../grid.ts';
import { findPath } from '../path.ts';
import type { LevelDef, LevelMap, Station } from './types.ts';

/** 把字元地圖轉成遊戲用的格子。地圖有問題直接丟錯：關卡是我們自己的資料，測試會跑過每一關。 */
export function parseLevel(def: LevelDef): LevelMap {
  const h = def.map.length;
  const w = Math.max(...def.map.map((r) => r.length));
  const grid: Grid = { w, h, walk: new Uint8Array(w * h) };
  const stations: Station[] = [];
  const spawns: number[] = [];

  def.map.forEach((row, y) => {
    for (let x = 0; x < w; x++) {
      const ch = row[x] ?? ' ';
      const cell = cellOf(grid, x, y);
      if (ch === ' ') continue;
      if (ch === '.') {
        grid.walk[cell] = 1;
      } else if (ch >= '1' && ch <= '4') {
        grid.walk[cell] = 1;
        spawns[Number(ch) - 1] = cell;
      } else {
        const spec = def.legend[ch];
        if (!spec) throw new Error(`關卡 ${def.id}：地圖字元「${ch}」沒有定義`);
        stations.push({ ...spec, id: `s${cell}`, cell, x, y });
      }
    }
  });

  if (spawns.length < 4 || spawns.includes(undefined as unknown as number)) {
    throw new Error(`關卡 ${def.id}：出生點要有 1–4`);
  }
  return {
    grid,
    stations,
    byId: new Map(stations.map((s) => [s.id, s])),
    byCell: new Map(stations.map((s) => [s.cell, s])),
    spawns,
  };
}

/** 從某格出發，能不能走到某工作站旁邊 */
export function canReach(map: LevelMap, from: number, station: Station): boolean {
  const goals = standCells(map.grid, station.cell).map((s) => s.cell);
  return goals.length > 0 && findPath(map.grid, [{ cell: from, cost: 0 }], goals) !== null;
}
