import type { Terrain } from '../../shared/levels/terrain.ts';
import type { TerrainWire } from '../../shared/sim/types.ts';

/**
 * 會動的地形在客戶端的樣子。伺服器只在「第幾次移動」改變時才送一次，
 * 中間由客戶端照同一套規則往前算，所以流理台開始滑的那一刻不用等網路。
 */
export class Ground {
  private wire: TerrainWire;

  constructor(readonly terrain: Terrain) {
    this.wire = terrain.initial();
  }

  get map() {
    return this.terrain.map;
  }

  receive(wire: TerrainWire): void {
    this.wire = wire;
  }

  /** 把地圖更新成某個 tick 的樣子；可走的格子有變化時回傳 true */
  at(tick: number): boolean {
    if (!this.terrain.dynamic) return false;
    let wire = this.wire;
    for (let next = this.terrain.advance(wire, tick); next !== wire; ) {
      wire = next;
      next = this.terrain.advance(wire, tick);
    }
    return this.terrain.update(wire, tick);
  }
}
