import type { Cell, Grid } from '../grid.ts';

/**
 * 關卡＝純資料。地圖用字元畫，每個字元在 legend 裡對應一種東西。
 * '.' 地板、' ' 空的（不能走）、'1'–'4' 出生點，其餘字元都是工作站。
 */
export interface StationDef {
  /** 工作站種類：counter、box、board、stove、sink、serve、plates、trash… */
  kind: string;
  /** 食材箱放什麼、爐子上有沒有鍋子等，由玩法邏輯解讀 */
  item?: string;
}

export interface LevelDef {
  id: string;
  name: string;
  map: string[];
  legend: Record<string, StationDef>;
}

export interface Station extends StationDef {
  id: string;
  cell: Cell;
  x: number;
  y: number;
}

/** 解析後的地圖：尋路用的格子、工作站清單、出生點 */
export interface LevelMap {
  grid: Grid;
  stations: Station[];
  byId: ReadonlyMap<string, Station>;
  byCell: ReadonlyMap<Cell, Station>;
  spawns: Cell[];
}
