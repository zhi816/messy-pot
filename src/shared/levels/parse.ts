import { type Cell, cellOf, type Grid, standCells } from '../grid.ts';
import { type Motion, planInteractCells } from '../motion.ts';
import { findPath } from '../path.ts';
import { recipeById } from '../recipes.ts';
import type { LevelDef, LevelMap, Station, StationDef } from './types.ts';

/** catalog.json tiles 的字元 → 工作站。'#' 是牆或擺設：不能走也不能用 */
const TILES: Readonly<Record<string, StationDef>> = {
  '=': { kind: 'counter' },
  C: { kind: 'board' },
  S: { kind: 'stove', item: 'boil' },
  K: { kind: 'stove', item: 'stirfry' },
  G: { kind: 'stove', item: 'grill' },
  F: { kind: 'stove', item: 'fry' },
  M: { kind: 'stove', item: 'pour' },
  O: { kind: 'stove', item: 'bake' },
  L: { kind: 'dispenser' },
  I: { kind: 'dispenser' },
  R: { kind: 'cooler' },
  U: { kind: 'supply' },
  B: { kind: 'bowls' },
  A: { kind: 'assemble' },
  N: { kind: 'prep' },
  J: { kind: 'stall' },
  V: { kind: 'dumbwaiter' },
  k: { kind: 'curb' },
  Y: { kind: 'breading' },
  W: { kind: 'sink' },
  D: { kind: 'plates' },
  P: { kind: 'serve' },
  T: { kind: 'trash' },
  t: { kind: 'table' },
  h: { kind: 'chair' },
  E: { kind: 'entrance' },
  '^': { kind: 'belt', dir: 0 },
  '>': { kind: 'belt', dir: 1 },
  v: { kind: 'belt', dir: 2 },
  '<': { kind: 'belt', dir: 3 },
};

function stationAt(def: LevelDef, ch: string): StationDef | null {
  const own = def.legend?.[ch];
  if (own) return own;
  if (ch === '#' || ch === '_') return null;
  const crate = def.crates[ch];
  if (crate) return { kind: 'box', item: crate };
  const buffet = def.buffet?.[ch];
  if (buffet) {
    const { dish, cap, start } = buffet;
    return { kind: 'buffet', slot: ch, item: dish, cap, ...(start ? { start } : {}) };
  }
  // 桌邊與自助餐服務的關卡沒有出餐口（有混合外帶窗口 flow.window 者除外），那一格當檯面用
  if (ch === 'P' && (def.service === 'table' || def.service === 'buffet') && !def.flow?.window)
    return { kind: 'counter' };
  const tile = TILES[ch];
  if (!tile) throw new Error(`關卡 ${def.id}：地圖字元「${ch}」沒有定義`);
  if (tile.kind === 'dispenser' || (ch === 'M' && def.dispensers?.[ch])) {
    const explicit = def.dispensers?.[ch];
    const menuIds = [...new Set([...def.cycle, ...(def.change?.orderCycle ?? [])].flat())];
    const items = explicit ? [...explicit] : menuIds.filter((id) => recipeById(id)?.dispense?.tile === ch);
    return {
      kind: 'dispenser',
      ...(items[0] ? { item: items[0] } : {}),
      ...(items.length > 0 ? { items } : {}),
    };
  }
  return tile;
}

/** 把字元地圖轉成遊戲用的格子。地圖有問題直接丟錯：關卡是我們自己的資料，測試會跑過每一關。 */
export function parseLevel(def: LevelDef): LevelMap {
  const h = def.map.length;
  const w = Math.max(...def.map.map((r) => r.length));
  const grid: Grid = { w, h, walk: new Uint8Array(w * h) };
  const floor = new Uint8Array(w * h);
  const stations: Station[] = [];
  const late = new Set((def.change?.opens ?? []).map(([x, y]) => cellOf(grid, x, y)));
  let entrance: Station | undefined;
  const hostCells: Cell[] = [];

  def.map.forEach((row, y) => {
    for (let x = 0; x < w; x++) {
      const ch = row[x] ?? '#';
      const cell = cellOf(grid, x, y);
      if (ch === '.') {
        grid.walk[cell] = 1;
        continue;
      }
      if (ch === ',' || ch === 'H' || ch === 'X') {
        grid.walk[cell] = 1;
        floor[cell] = 1;
        if (ch === 'H') hostCells.push(cell);
        continue;
      }
      if (ch === 'E' || ch === 'h' || ch === 't') floor[cell] = 1;
      const spec = stationAt(def, ch);
      if (spec) {
        const st: Station = {
          ...spec,
          ...(late.has(cell) ? { late: true } : {}),
          id: `s${cell}`,
          cell,
          x,
          y,
        };
        stations.push(st);
        if (st.kind === 'entrance') entrance = st;
      }
    }
  });

  // 把桌子格子與相鄰的椅子綁到 LevelDef.tables 的同一組
  const byCell = new Map(stations.map((s) => [s.cell, s]));
  if (def.stock?.pairs.length) {
    def.stock.pairs.forEach((pair, pairIdx) => {
      const stCell = cellOf(grid, pair.station[0], pair.station[1]);
      const upCell = cellOf(grid, pair.supply[0], pair.supply[1]);
      const st = byCell.get(stCell);
      const up = byCell.get(upCell);
      if (!st || !up) throw new Error(`關卡 ${def.id}：stock.pairs[${pairIdx}] 找不到工作站`);
      st.stock = { item: pair.item, pairIdx };
      up.stock = { item: pair.item, pairIdx, targetId: st.id };
      if (st.kind === 'cooler') st.item = pair.item;
    });
  }
  if (def.tables?.length) {
    const owner = new Map<Cell, number>();
    def.tables.forEach((t, idx) => {
      const [tx, ty] = t.at;
      const [tw, th] = t.size;
      for (let dy = 0; dy < th; dy++) {
        for (let dx = 0; dx < tw; dx++) {
          const c = cellOf(grid, tx + dx, ty + dy);
          owner.set(c, idx);
          const st = byCell.get(c);
          if (st?.kind === 'table') st.table = idx;
        }
      }
    });
    for (const s of stations) {
      if (s.kind !== 'chair') continue;
      const adj: { x: number; y: number; cell: Cell; table: number }[] = [];
      for (const [dx, dy] of [
        [1, 0],
        [-1, 0],
        [0, 1],
        [0, -1],
      ] as const) {
        const nx = s.x + dx;
        const ny = s.y + dy;
        if (nx < 0 || ny < 0 || nx >= w || ny >= h) continue;
        const c = cellOf(grid, nx, ny);
        const tIdx = owner.get(c);
        if (tIdx !== undefined) adj.push({ x: nx, y: ny, cell: c, table: tIdx });
      }
      adj.sort((a, b) => a.x - b.x || a.y - b.y);
      if (adj[0]) {
        s.table = adj[0].table;
        s.tableCell = adj[0].cell;
      }
    }
    for (const s of stations) {
      if (s.kind !== 'table' || s.table === undefined || standCells(grid, s.cell).length > 0) continue;
      s.reach = stations.filter((o) => o.table === s.table).map((o) => o.cell);
    }
  }

  const spawns = def.spawns.map(([x, y]) => cellOf(grid, x, y));
  if (spawns.length !== 4 || spawns.some((c) => !grid.walk[c])) {
    throw new Error(`關卡 ${def.id}：要有 4 個站得上去的出生點`);
  }
  return {
    grid,
    floor,
    stations,
    byId: new Map(stations.map((s) => [s.id, s])),
    byCell,
    spawns,
    ...(entrance ? { entrance } : {}),
    ...(hostCells.length > 0 ? { hostCells } : {}),
  };
}

/** 互動時可站到旁邊的目標格：椅子同時接受椅子本身和前面那格桌子；圍在中間的桌面算整張桌子和它的椅子 */
export const stationTargets = (station: Station): readonly Cell[] =>
  station.reach ?? (station.tableCell !== undefined ? [station.cell, station.tableCell] : [station.cell]);

/** 規劃走到工作站互動的路線（伺服器與客戶端預測共用） */
export const planToStation = (
  grid: Grid,
  m: Motion,
  station: Station,
  tick: number,
): { m: Motion; arrive: number } | null => planInteractCells(grid, m, stationTargets(station), tick);

/** 目前是否已站在工作站可互動的鄰格（伺服器與客戶端預測共用） */
export const atStation = (grid: Grid, cell: Cell, station: Station): boolean =>
  stationTargets(station).some((t) => standCells(grid, t).some((s) => s.cell === cell));

/** 從某格出發，能不能走到某工作站旁邊 */
export function canReach(map: LevelMap, from: number, station: Station): boolean {
  const seen = new Set<Cell>();
  for (const target of stationTargets(station)) {
    for (const s of standCells(map.grid, target)) seen.add(s.cell);
  }
  const goals = [...seen];
  return goals.length > 0 && findPath(map.grid, [{ cell: from, cost: 0 }], goals) !== null;
}
