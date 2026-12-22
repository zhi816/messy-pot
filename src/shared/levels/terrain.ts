import { TICK_HZ } from '../config.ts';
import { cellOf, inGrid } from '../grid.ts';
import type { TerrainWire } from '../sim/types.ts';
import { parseLevel } from './parse.ts';
import type { LevelDef, LevelMap, MoverDef, Station } from './types.ts';

interface Home {
  station: Station;
  x: number;
  y: number;
}

/**
 * 會動的地形：依 TerrainWire 與 tick 就地更新地圖。伺服器和客戶端都用這個類別，
 * 所以同一個 tick 會得到同樣的可走格子與工作站位置。
 */
export class Terrain {
  readonly map: LevelMap;
  private readonly floor: Uint8Array;
  private readonly movers: { name: string; def: MoverDef; parts: Home[] }[];
  private readonly doors: number[];
  private signature = '';

  constructor(level: LevelDef) {
    this.map = parseLevel(level);
    const { grid, stations } = this.map;
    this.movers = Object.entries(level.movers ?? {}).map(([name, def]) => ({
      name,
      def,
      parts: stations.filter((s) => s.mover === name).map((s) => ({ station: s, x: s.x, y: s.y })),
    }));
    this.doors = stations.filter((s) => s.kind === 'door').map((s) => s.cell);
    // 移動流理台底下和滑過的地方都是地板
    this.floor = grid.walk.slice();
    for (const m of this.movers) for (const p of m.parts) this.floor[cellOf(grid, p.x, p.y)] = 1;
  }

  get dynamic(): boolean {
    return this.movers.length > 0 || this.doors.length > 0;
  }

  /** 關卡開始時的狀態 */
  initial(): TerrainWire {
    const g: TerrainWire['g'] = {};
    for (const m of this.movers) g[m.name] = { n: 0, k: Math.round(m.def.rest * TICK_HZ) };
    return { door: 0, g };
  }

  /** 移動結束就排下一次；回傳新的狀態（沒變就回傳原物件） */
  advance(wire: TerrainWire, tick: number): TerrainWire {
    let next = wire;
    for (const m of this.movers) {
      const s = next.g[m.name]!;
      const travel = Math.round(m.def.travel * TICK_HZ);
      if (tick < s.k + travel) continue;
      const k = s.k + travel + Math.round(m.def.rest * TICK_HZ);
      next = { ...next, g: { ...next.g, [m.name]: { n: s.n + 1, k } } };
    }
    return next;
  }

  /** 畫面用：某組流理台此刻離原位多少格（可為小數），以及離下次移動還有幾個 tick */
  offsetAt(wire: TerrainWire, name: string, tick: number): { x: number; y: number; until: number } {
    const m = this.movers.find((v) => v.name === name);
    const s = wire.g[name];
    if (!m || !s) return { x: 0, y: 0, until: Number.POSITIVE_INFINITY };
    const travel = Math.max(1, m.def.travel * TICK_HZ);
    const t = Math.min(Math.max((tick - s.k) / travel, 0), 1);
    const eased = t * t * (3 - 2 * t);
    const at = s.n % 2 === 0 ? eased : 1 - eased;
    return { x: m.def.dx * at, y: m.def.dy * at, until: s.k - tick };
  }

  /** 更新可走格子與工作站位置；有變化時回傳 true */
  update(wire: TerrainWire, tick: number): boolean {
    let signature = String(wire.door);
    const moving = this.movers.map((m) => {
      const s = wire.g[m.name] ?? { n: 0, k: Number.POSITIVE_INFINITY };
      const started = tick >= s.k;
      const arrived = tick >= s.k + Math.round(m.def.travel * TICK_HZ);
      signature += `|${s.n + (started ? 1 : 0)}${started && !arrived ? '~' : ''}`;
      return { m, side: (s.n + (started ? 1 : 0)) % 2, sweeping: started && !arrived };
    });
    if (signature === this.signature) return false;
    this.signature = signature;

    const { grid, stations } = this.map;
    grid.walk.set(this.floor);
    if (wire.door) for (const c of this.doors) grid.walk[c] = 1;
    const block = (x: number, y: number) => {
      if (inGrid(grid, x, y)) grid.walk[cellOf(grid, x, y)] = 0;
    };
    for (const { m, side, sweeping } of moving) {
      const steps = Math.max(Math.abs(m.def.dx), Math.abs(m.def.dy));
      for (const p of m.parts) {
        // 一開始滑動，工作站就算在新位置；滑過的格子在抵達前都不能走
        p.station.x = p.x + m.def.dx * side;
        p.station.y = p.y + m.def.dy * side;
        p.station.cell = cellOf(grid, p.station.x, p.station.y);
        block(p.station.x, p.station.y);
        if (!sweeping) continue;
        for (let i = 0; i <= steps; i++) {
          block(p.x + Math.round((m.def.dx * i) / steps), p.y + Math.round((m.def.dy * i) / steps));
        }
      }
    }
    const byCell = this.map.byCell as Map<number, Station>;
    byCell.clear();
    for (const s of stations) if (s.kind !== 'door' || !wire.door) byCell.set(s.cell, s);
    return true;
  }
}
