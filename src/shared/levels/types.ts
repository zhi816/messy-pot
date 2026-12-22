import type { Cell, Grid } from '../grid.ts';
import type { Tier } from '../sim/rules.ts';

/**
 * 關卡＝純資料。地圖用字元畫，每個字元在 legend 裡對應一種東西。
 * '.' 地板、' ' 空的（不能走）、'1'–'4' 出生點，其餘字元都是工作站。
 */
export type StationKind =
  | 'counter' // 檯面，可放一樣東西
  | 'box' // 食材箱（item = 食材 id）
  | 'board' // 砧板
  | 'stove' // 爐子（item = 'pot'、'pan' 或 'fry'（炸籃），開場就在上面）
  | 'plates' // 乾淨盤架
  | 'return' // 髒盤回收處
  | 'sink' // 水槽
  | 'serve' // 出餐口；有 item（食譜 id）時是自助餐檯，只收那道菜，可以先補著等客人拿
  | 'table' // 客人的桌子：點餐、上菜、收盤子和小費都在這裡
  | 'trash' // 垃圾桶
  | 'belt' // 輸送帶（dir = 前進方向）
  | 'door'; // 小門：分隔廚房，單人或有一側沒人時會打開

export interface StationDef {
  kind: StationKind;
  item?: string;
  /** 輸送帶方向：0 上、1 右、2 下、3 左 */
  dir?: 0 | 1 | 2 | 3;
  /** 屬於哪一組移動流理台，對應 LevelDef.movers */
  mover?: string;
  /** 半場才開放的桌子或窗口（LevelDef.half） */
  late?: boolean;
  /** 出餐口分內用（in）與外帶（out）：客人會指定要在哪個窗口拿 */
  tag?: 'in' | 'out';
}

/** 一組會來回移動的流理台：停 rest 秒 → 花 travel 秒滑到另一邊 → 再停 */
export interface MoverDef {
  dx: number;
  dy: number;
  rest: number;
  travel: number;
}

export interface MenuEntry {
  /** 食譜 id */
  r: string;
  /** W：一個人從頭做到出餐的估計秒數（含走路、裝盤、洗盤） */
  w: number;
  /** 出現比重，預設 1；0 = 只在半場換菜後才出現 */
  share?: number;
}

export type VenueId = 'bistro' | 'buffet' | 'diner' | 'home';

/** 場地：一組共用主題和上菜方式的關卡 */
export interface VenueDef {
  id: VenueId;
  name: string;
  blurb: string;
  /** 預計幾關；選關畫面把還沒做好的顯示成「未開放」 */
  slots: number;
}

export interface LevelDef {
  id: string;
  venue: VenueId;
  name: string;
  /** 選關畫面的一句話 */
  blurb: string;
  tier: Tier;
  seconds: number;
  menu: MenuEntry[];
  map: string[];
  legend: Record<string, StationDef>;
  movers?: Record<string, MoverDef>;
  /** 第 1 關：送出第一道菜才開始計時與倒數耐心 */
  teach?: boolean;
  /** 出餐後回來的是髒盤，要洗（第 3 關起） */
  dirty?: boolean;
  /** 燒焦後會著火（第 4 關起） */
  fire?: boolean;
  /** 一鍋可以盛幾份，預設 1（自助餐） */
  batch?: number;
  /** 客人幾個一批來，預設 1；平均速度不變，但有尖峰 */
  burst?: number;
  /** 半場變化，一局最多一次：開放 late 的工作站，並把菜換掉（原本的菜 → 新的菜） */
  half?: { swap?: Record<string, string> };
}

export interface Station extends StationDef {
  /** 's' + 格子編號 */
  id: string;
  cell: Cell;
  x: number;
  y: number;
}

/**
 * 解析後的地圖：尋路用的格子、工作站清單、出生點。
 * 有會動的地形時，Terrain 會就地更新 grid.walk 與 stations 的位置；station.id 永遠不變。
 */
export interface LevelMap {
  grid: Grid;
  stations: Station[];
  byId: ReadonlyMap<string, Station>;
  byCell: ReadonlyMap<Cell, Station>;
  spawns: Cell[];
}
