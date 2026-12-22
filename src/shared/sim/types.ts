import type { ChefStats } from '../protocol.ts';

/**
 * 廚房狀態在線上的格式。所有進度都用「累積量＋起算 tick」表示，
 * 客戶端自己算進度條，不必每個 tick 傳（docs/tech/NETWORK.md §3.2）。
 *
 * 實體鍵：
 *   c<座位>     ChefWire      角色
 *   s<格子>     StationWire   有動態內容的工作站（沒有內容時不出現）
 *   o<編號>     OrderWire     訂單
 *   g           BoardWire     分數與計時
 *   m           TerrainWire   會動的地形（只有用到的關卡才有）
 */

/**
 * 盤子或鍋子裡的一份料，用字串表示：
 *   'tomato'        生的
 *   'tomato+'       切好的
 *   'pot(tomato+)'  鍋子煮好的一份；多種料依字母排序以逗號分隔，例如 'pan(egg,rice)'
 */
export type Part = string;

export type Item =
  | { t: 'food'; p: Part }
  /** 盤子。d = 1 是髒的；裝了哪些料見 c（已排序） */
  | { t: 'plate'; d?: 1; c: Part[] }
  | Cookware;

/** 鍋具。c = 裡面的料；熱度 = b + (在火上 ? tick − k : 0)，再用 COOK 的時間表換算狀態 */
export type Ware = 'pot' | 'pan' | 'fry';

export interface Cookware {
  t: Ware;
  c: Part[];
  /** 離開爐火時已累積的 tick */
  b: number;
  /** 開始受熱的 tick；沒有受熱時省略 */
  k?: number;
  /** 還可以盛幾份；只有一鍋多份的關卡（LevelDef.batch）才有 */
  s?: number;
}

/** 要有人站著才會前進的工作（切、洗、滅火） */
export interface Work {
  /** 已完成的 tick */
  d: number;
  /** 總共需要的 tick */
  n: number;
  /** 正在進行時的起算 tick；停住時省略 */
  k?: number;
}

export interface StationWire {
  /** 檯面、砧板、爐子上的東西 */
  i?: Item;
  w?: Work;
  /** 盤架的乾淨盤數、回收處或水槽裡的髒盤數、自助餐檯上的份數 */
  n?: number;
  /** 桌子：客人吃到這個 tick 才吃完（i 是他的盤子，吃完後變髒盤） */
  eat?: number;
  /** 桌子：客人吃完後留下的小費與過期的 tick，走過去就收。還在吃（有 eat）時不要畫出來 */
  tip?: { pay: number; d: number };
  /** 餐檯半場換了菜：現在放的是這道（沒有就看關卡資料） */
  r?: string;
  /** 1 = 半場才開放，現在還不能用 */
  off?: 1;
  /** 著火中（w 是滅火進度） */
  fire?: 1;
  /** 輸送帶：東西在這個 tick 從上一格移進來（畫面用來補滑動） */
  m?: number;
}

/**
 * 會動的地形。只傳「第幾次移動、何時開始」，位置由 levels/terrain.ts 依 tick 算出，
 * 所以客戶端能提前預告，也能和伺服器得到同樣的可走格子。
 */
export interface TerrainWire {
  /** 1 = 小門已打開 */
  door: 0 | 1;
  /** 群組 → 已完成的移動次數 n、下一次（或進行中）移動開始的 tick k */
  g: Record<string, { n: number; k: number }>;
}

export interface ChefWire {
  /** 座標單位 1/256 格；走路時看 w */
  x: number;
  y: number;
  f: 0 | 1 | 2 | 3 | null;
  w?: { k: number; p: number[] };
  /** 手上的東西 */
  h?: Item;
  /** 正要去的工作站 */
  g?: string;
  /** 正在工作的工作站（切、洗、滅火） */
  j?: string;
}

export interface OrderWire {
  /** 食譜 id */
  r: string;
  /** 出現的 tick */
  b: number;
  /** 過期的 tick；第 1 關送出第一道菜之前不倒數，為 null */
  d: number | null;
  /** 耐心總長（tick） */
  n: number;
  /** 客人在哪張桌子，或指定哪個窗口（內用、外帶）；其他櫃檯與自助餐的客人沒有 */
  at?: string;
  /** 1 = 坐下了但還沒有人去點餐，畫面顯示「!」而不是菜 */
  ask?: 1;
}

export interface BoardWire {
  score: number;
  /** 關卡結束的 tick；尚未開始計時為 null */
  end: number | null;
  /** 關卡總長（tick） */
  len: number;
  /** 三顆星的分數線；隊友斷線時會下降 */
  marks: [number, number, number];
  served: number;
  missed: number;
  /** 1 = 有隊友斷線，出單變慢、門檻正在降低 */
  easy?: 1;
  /** 半場變化發生的 tick（有這個機制而且已經開始計時才有）；畫面提前 30 秒預告 */
  half?: number;
}

/** 遊戲事件 GameEvent.e 的種類與附加資料 x */
export interface EventMap {
  /** 拿起／放下 */
  take: { p?: Part };
  put: { p?: Part };
  /** 切好、洗好、滅火完成、煮好 */
  cut: { p: Part };
  washed: null;
  out: null;
  cooked: null;
  /** 快燒焦、燒焦、著火 */
  warn: null;
  burnt: { pay: number };
  fire: null;
  /** 裝盤 */
  plate: { dish?: string };
  trash: null;
  order: { r: string };
  /** 出餐：r 食譜、pay 菜價、tip 小費、mood 耐心等級 */
  serve: { r: string; pay: number; tip: number; mood: 'green' | 'yellow' | 'red' };
  /** 到桌邊點好餐 */
  ask: { r: string };
  /** 補了 n 份到自助餐檯 */
  stock: { r: string; n: number };
  /** 收到桌上的小費 */
  tip: { tip: number };
  /** 客人等不到而離開；pay 是負數 */
  miss: { r: string; pay: number };
  /** 隊友斷線，多出來的客人先離開，不扣分 */
  leave: { r: string };
  /** 做不到。why：taken 被拿走了、wrong 不合理、order 沒有這張單、far 過不去、closed 還沒開放 */
  nope: { why: 'taken' | 'wrong' | 'order' | 'far' | 'closed' };
  /** 半場變化：新區域開放、換菜 */
  half: null;
  /** 最後 30 秒 */
  rush: null;
  end: null;
}

export const emptyStats = (): ChefStats => ({ cut: 0, cooked: 0, plated: 0, served: 0, washed: 0, fires: 0 });
