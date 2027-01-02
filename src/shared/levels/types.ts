import type { Cell, Grid } from '../grid.ts';
import type { Container } from '../recipes.ts';

/**
 * 關卡＝純資料，來源是 docs/levels/data/*.json（由 levels.py 檢查並算出 generated）。
 * 地圖字元見 catalog.json 的 tiles；測試用的地圖可以用 legend 補自己的字元。
 */
export type StationKind =
  | 'counter' // 檯面，可放一樣東西
  | 'box' // 食材箱（item = 食材 id）
  | 'board' // 砧板
  | 'stove' // 會自己煮的設備（item = 加工方式：boil、stirfry、grill、fry、pour、bake）
  | 'dispenser' // 即時供應機：點一下就拿到，口味寫在關卡資料
  | 'cooler' // 冷藏櫃：一格一種小菜，拿出來已裝盤，有存量
  | 'supply' // 倉庫箱架：搬一箱補對應的冷藏櫃或飲料機
  | 'bowls' // 乾淨碗架：湯和飯用碗裝
  | 'assemble' // 組裝檯：包飯糰
  | 'prep' // 備餐檯：點一下一次端最多 3 份（2-5）
  | 'stall' // 攤位架：放上去讓學生自己拿（2-5，容量 6）
  | 'dumbwaiter' // 送菜梯：兩層樓共用排雙向傳遞（1-5、1-6）
  | 'curb' // 路邊機車停靠格：從騎樓交餐給騎士（2-3）
  | 'breading' // 沾粉碗：點一下就沾好，不用等
  | 'buffet' // 自助餐檯：存量／上限，廚師補菜、客人自己夾
  | 'plates' // 容器架：盤子、紙袋或鐵盤
  | 'sink' // 水槽，洗好的疊在旁邊可以直接拿
  | 'serve' // 出餐口
  | 'table' // 客人的桌子：點餐、上菜、收盤子、收錢都在這裡
  | 'chair' // 椅子：一格坐一位客人，每位有自己的訂單與結帳
  | 'entrance' // 客人的門：在最外圈，一張地圖一扇
  | 'trash' // 垃圾桶
  | 'belt' // 輸送帶（dir = 前進方向）
  | 'door'; // 小門：分隔廚房，單人或有一側沒人時會打開

export interface StationDef {
  kind: StationKind;
  item?: string;
  /** 即時供應機提供的食譜清單（對應 LevelDef.dispensers） */
  items?: readonly string[];
  /** 自助餐檯的地圖符號（'a'–'f'）與存量上限 */
  slot?: string;
  cap?: number;
  /** 自助餐檯開店時的份數 */
  start?: number;
  /** 輸送帶方向：0 上、1 右、2 下、3 左 */
  dir?: 0 | 1 | 2 | 3;
  /** 屬於哪一組移動流理台，對應 LevelDef.movers */
  mover?: string;
  /** 屬於 LevelDef.tables 的第幾張桌子（table 與 chair 都有） */
  table?: number;
  /** 椅子前面那格放盤子的桌子座標編號 */
  tableCell?: Cell;
  /** 被椅子圍住、旁邊沒地方站的桌面格：點它就走到同一張桌子站得到的地方 */
  reach?: Cell[];
  /** 半場才開放（LevelDef.change.opens） */
  late?: boolean;
  /** 存量／補貨配對（R 冷藏櫃、L 飲料機、U 倉庫箱架） */
  stock?: { item: string; pairIdx: number; targetId?: string };
}

export type TableKind =
  'solo' | 'square' | 'booth' | 'bar' | 'long' | 'cafe' | 'round' | 'banquet' | 'big-round';

export interface TableDef {
  kind: TableKind;
  at: readonly [number, number];
  size: readonly [number, number];
  /** 這張桌坐幾人；沒寫時由椅子格數決定 */
  seats?: number;
}

/** 混合窗口外帶、內用與路邊機車的客流比例（2-2、2-3、2-4、2-6） */
export interface FlowDef {
  window: number;
  dine: number;
  curb?: number;
}

/** 路邊機車設定（2-3） */
export interface CurbDef {
  cells: readonly (readonly [number, number])[];
  patienceSec?: number;
  items: readonly [number, number];
  arcade?: readonly [number, number, number, number];
}

/** 辦桌事件設定（1-6） */
export interface FeastDef {
  atSec: Readonly<Record<string, number>>;
  size: number;
  table: number;
  courses: readonly (readonly [string, number])[];
  mainBeforeChange: string;
  mainAfterChange: string;
  eatSec: number;
  coursePatience: number;
  maxConcurrent: number;
  regularIntervalMulWhileActive: number;
  bonusMul: number;
  reserveFromSec: number;
}

/** 帶位與座位上限規則（1-4 起為 player 手動帶位；1-3、2-2 可僅設定 mode 與 maxGroups） */
export interface SeatingDef {
  mode: 'player' | 'auto' | 'self';
  merge: false;
  host?: readonly (readonly [number, number])[];
  groups?: Readonly<Record<string, number>>;
  /** 依遊玩人數覆蓋客人組合比例（沒寫則沿用 groups） */
  groupsByCrew?: Readonly<Record<string, Readonly<Record<string, number>>>>;
  queueMax?: number;
  maxGroups?: readonly number[];
  fitTipBonus?: number;
  dirtyLocks?: boolean;
  queuePatience?: Readonly<Record<string, number>>;
  /** 整桌一起點菜：客組人數 → 隨機抽選的菜數清單（沒寫則維持一人一份） */
  ordersPerTable?: Readonly<Record<string, readonly number[]>>;
}

/** 冷藏櫃／飲料機存量與倉庫補貨配對 */
export interface StockPairDef {
  station: readonly [number, number];
  item: string;
  supply: readonly [number, number];
}

export interface StockDef {
  start: number;
  cap: number;
  soloStart: number;
  soloCap: number;
  perBox: number;
  pairs: readonly StockPairDef[];
}

/** 耐心秒數設定：單一數字（全部人數共用），或依人數覆蓋 */
export type PatienceVal = number | Readonly<Record<string, number>>;

/** 關卡自訂模擬節奏（覆蓋預設公式；只在有寫的關卡生效） */
export interface SimConfigDef {
  levelSec: number;
  arrivalIntervalSec: Readonly<Record<string, number>>;
  /** 一般／內用耐心秒數 */
  patienceSec: PatienceVal;
  /** 外帶窗口耐心秒數（沒寫則沿用 patienceSec） */
  windowPatienceSec?: PatienceVal;
  /** 路邊機車耐心秒數（沒寫則沿用 patienceSec） */
  curbPatienceSec?: PatienceVal;
  eatSec?: number;
}

/** 校門口上課鐘與攤位設定（2-5） */
export interface BellDef {
  prep: readonly (readonly [number, number])[];
  stall: readonly (readonly [number, number])[];
  atSec: readonly number[];
  countdownSec: number;
  /** 學生走進來前幾秒公布那一波要什麼（問題 104）；沒寫就是走進來才知道 */
  previewSec?: number;
  stallItems: readonly string[];
  wave: readonly number[];
  stallCap: number;
  carryMax: number;
  gate: readonly [number, number];
  queue: readonly (readonly [number, number])[];
}

/** 一個畫面範圍：[左上欄, 左上列, 寬, 高] */
export type ScreenRect = readonly [number, number, number, number];

/** 一組會來回移動的流理台：停 rest 秒 → 花 travel 秒滑到另一邊 → 再停 */
export interface MoverDef {
  dx: number;
  dy: number;
  rest: number;
  travel: number;
}

export type VenueId = 'corner-pizza' | 'bay-buffet' | 'alley-diner' | 'breakfast-shop' | 'granny-buffet';

/** 場地：一組共用主題和上菜方式的關卡 */
export interface VenueDef {
  id: VenueId;
  name: string;
  blurb: string;
}

export interface RushDef {
  fromSec: number;
  toSec: number;
  /** 出單間隔乘上這個數字 */
  gapFactor: number;
  /** 若有指定，尖峰期間優先使用此管道與單數（例如 2-6 學生外帶潮） */
  flow?: 'window' | 'dine' | 'curb';
  items?: number;
}

export interface BuffetSlotDef {
  dish: string;
  cap: number;
  /** 開店時先放幾份，沒寫是 0。半場換上來的菜一律從 0 開始 */
  start?: number;
}

export interface ChangeDef {
  atSec: number;
  /** 提前多久預告 */
  warnSec?: number;
  /** 之後的客人改點這些 */
  orderCycle: string[][];
  /** 半場換菜的自助餐檯設定 */
  buffet?: Readonly<Record<string, BuffetSlotDef>>;
  /** 這時才開放的桌子或出餐口 [x, y] */
  opens?: [number, number][];
  /** 給玩家看的一句話 */
  text?: string;
}

/** 一次整桌的客人：幾位、坐哪一桌、什麼時候開門（docs/design/BENCHMARK.md §4.6） */
export interface PartyDef {
  /** tables 的第幾張桌子 */
  table: number;
  /** 4 人局來幾位；人少時照 scoring.v1.json 的比例減少 */
  size: number;
  /** 開始計時後第幾秒開門；預告會更早出現 */
  atSec: number;
}

/** 單一關卡的畫面設定：只有某幾關不一樣的事寫在關卡資料裡。規則不讀，不影響分數 */
export interface LevelUi {
  /** 自己的鏡頭：俯角和垂直視角（度）。2-1 客人站在下面的街上，俯角高一點看得到更多街面（問題 88） */
  camera?: { pitch: number; fov: number };
  /**
   * 鏡頭上方固定多留幾 px，把視角拉遠。4-4 客人站在下緣，原本後牆被裁掉；
   * 44 是為了右牆屋簷的披薩招牌完整露在時間牌下方（問題 51）
   */
  headroom?: number;
  /** 直式「放下」按鈕蓋到工作站時右邊多留一點（2-6 在 667×325 的砧板） */
  clearHold?: boolean;
  /** 空間較密的雙畫面關：換區提示用短句和小框 */
  shortZoneHint?: boolean;
  /** 整間一個模型的雙畫面店：另一區畫面上就看得到，提示「點那邊」（問題 84） */
  openZones?: boolean;
  /** 點餐泡泡的尾巴較短 */
  shortTail?: boolean;
  /** 泡泡不蓋排隊取餐客人的臉：放頭上或旁邊（問題 88） */
  clearStand?: boolean;
  /** 這一關教的玩法，同一關排前面的先講（鍵名見 client/play/model/lessons.ts） */
  lessons?: readonly string[];
}

export interface LevelDef {
  /** 例如 '1-4' */
  id: string;
  venue: VenueId;
  ui?: LevelUi;
  /** 場地裡第幾關（1–6）；決定忙碌程度、耐心與長度 */
  index: number;
  name: string;
  /** 選關畫面的一句話 */
  blurb: string;
  seconds: number;
  map: readonly string[];
  /** 數字格子 → 食材 id */
  crates: Readonly<Record<string, string>>;
  /** 供應機字元 → 食譜 id 清單，例如 { L: ['cola'] } */
  dispensers?: Readonly<Record<string, readonly string[]>>;
  /** 自助餐檯字元 → 菜色與存量上限，例如 { a: { dish: 'fries', cap: 5 } } */
  buffet?: Readonly<Record<string, BuffetSlotDef>>;
  spawns: readonly (readonly [number, number])[];
  /** 自助餐：客人要先拿到我們給的空盤才開始點菜、夾菜；沒寫就是不用盤子，坐下就開始想 */
  guestPlate?: boolean;
  /** counter：送到出餐口；table：要到桌邊點餐、上菜、收盤子；buffet：送空盤、補餐檯、客人自取 */
  service: 'counter' | 'table' | 'buffet';
  container: Container;
  /** 客人點的東西，依序循環。每張單 1–3 樣 */
  cycle: readonly (readonly string[])[];
  /** W：每道菜一個人從頭做到出餐的估計秒數 */
  work: Readonly<Record<string, number>>;
  /** 人數 → 三顆星的分數；沒有就用 scoring.v1.json 的比例 */
  stars?: Readonly<Record<string, readonly number[]>>;
  /** 教學關：送出第一道菜才開始計時與倒數耐心 */
  teach?: boolean;
  /** 用過的容器要洗 */
  wash?: boolean;
  /** 燒焦後會著火 */
  fire?: boolean;
  rush?: readonly RushDef[];
  /** 半場變化，一局最多一次 */
  change?: ChangeDef;
  /** 每幾位客人有一位趕時間 */
  hurryEvery?: number;
  /** 每幾位客人有一位會續點 */
  secondRoundEvery?: number;
  /** 同一張單要一起上，不然沒有小費 */
  serveTogether?: boolean;
  /** 整桌客人一起到，依時間排好；沒寫就沒有這種客人 */
  party?: readonly PartyDef[];
  /** 人數 → 負載微調 */
  loadAdjust?: Readonly<Record<string, number>>;
  /** 人數 → 耐心倍數，沒寫是 1。自助餐等空盤的時間不受影響 */
  patienceAdjust?: Readonly<Record<string, number>>;
  /** 分區名稱，畫面標示用 */
  zones?: readonly { name: string; cell: readonly [number, number] }[];
  /** 桌型清單（桌邊模式） */
  tables?: readonly TableDef[];
  /** 玩家手動帶位設定（沒寫時維持自動入座） */
  seating?: SeatingDef;
  /** 冷藏櫃與飲料機存量＋倉庫配對 */
  stock?: StockDef;
  /** 單人減壓：兩區關單人時拉長出客間隔、耐心與降低 6 人組機率 */
  soloRelief?: boolean;
  /** 關卡自訂節奏（秒數、出客間隔、耐心、吃飯時間） */
  sim?: SimConfigDef;
  /** 校門口上課鐘與攤位（2-5） */
  bell?: BellDef;
  /** 大場地分兩個畫面 */
  screens?: readonly ScreenRect[];
  /** 分區小門／雙畫面門墊座標 */
  doors?: readonly (readonly [number, number])[];
  /** 櫃檯關客人走的路線與 5 個站位（地圖外座標，可為半格） */
  lane?: readonly (readonly [number, number])[];
  stand?: readonly (readonly [number, number])[];
  /** 走到各站位的起點（和站位同一條直線）。沒寫就從 lane 的起點走；換站位又不想動走路時間時用 */
  standFrom?: readonly (readonly [number, number])[];
  /** 早餐店外帶窗座標（保留 P 為出餐口） */
  window?: readonly (readonly [number, number])[];
  /** 混合外帶窗與內用桌的客流比例 */
  flow?: FlowDef;
  /** 路邊機車停靠格（2-3） */
  curb?: CurbDef;
  /** 辦桌事件（1-6） */
  feast?: FeastDef;
  /** 額外或覆蓋的地圖字元 */
  legend?: Readonly<Record<string, StationDef>>;
  movers?: Readonly<Record<string, MoverDef>>;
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
  /** 內外場地板：0 = 內場（. 與工作站），1 = 外場（,、E、h、t） */
  floor: Uint8Array;
  stations: Station[];
  byId: ReadonlyMap<string, Station>;
  byCell: ReadonlyMap<Cell, Station>;
  spawns: Cell[];
  /** 客人的門（桌邊與自助餐關卡） */
  entrance?: Station;
  /** 候位區地墊格（seating.host 對應，可走） */
  hostCells?: Cell[];
}
