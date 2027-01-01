import type { Motion } from '../motion.ts';
import type { ChefStats, ScoreLines } from '../protocol.ts';
import type { StationState } from './kitchen.ts';
import type { BuffetStage, Item, TerrainWire } from './types.ts';

/** 模擬的內部狀態和存檔形狀（REFACTOR_PLAN 第 6 項）。規則在 game.ts。 */
export interface ChefState {
  seat: number;
  m: Motion;
  /** 走到後要動手的工作站。had = 出發時那裡有東西可拿 */
  goal: { id: string; at: number; had: boolean } | null;
  hold: Item | null;
  /** 正在做的工作站（切、洗、滅火） */
  job: string | null;
  /** 按住動作鈕（RULES.autoWork = false 時才需要） */
  acting: boolean;
  /** 移動起點最多只能往回推到這個 tick（上次改變路線或動手的時間） */
  fence: number;
  /** 斷線的 tick；在線為 null */
  off: number | null;
  stats: ChefStats;
}

export interface OrderState {
  id: number;
  /** 要哪幾樣，和哪幾樣已經送到（位元） */
  r: string[];
  got: number;
  b: number;
  n: number;
  /** 過期 tick；尚未開始計時為 null */
  d: number | null;
  /** 客人坐在哪張桌子 */
  at?: string;
  /** 櫃檯模式：客人站在第幾個 stand */
  stand?: number;
  /** 還沒有人去點餐 */
  ask?: true;
  hurry?: true;
  /** 吃完再點一輪 */
  again?: true;
  /** 續點客人保留第一張單的單號（顏色種子用） */
  guest?: number;
  /** 指名結帳：菜價先記在 held，收錢時才入帳 */
  named?: true;
  held: number;
  /** 第一樣送到的 tick */
  since?: number;
  /** 整桌客人的一位：第幾次（level.party 的索引）、耐心乘了多少 */
  party?: { i: number; slow: number };
  /** 帶位模式：屬於哪一組客人 */
  gid?: number;
  /** 路邊機車騎士（2-3）：不進店、不下車、送完即走不留髒盤 */
  curb?: true;
  /** 辦桌客（1-6） */
  feast?: true;
  /** 自助餐模式的進度，各階段見 sim/types.ts 的 OrderWire.buf */
  buffet?: {
    stage: BuffetStage;
    /** 客人手上有我們給的空盤（之後裝菜，也是他的那一個髒盤） */
    plate: boolean;
    target?: string;
    from?: string;
    /** 目標／目前佔用的餐檯站位格（walk / wait 時有效；離開或回座位時清掉） */
    spot?: number;
    /** 剛離開的餐檯站位格（換餐檯或回座位時記起點，確保路徑連貫） */
    fromSpot?: number;
    fromTick?: number;
    arrive?: number;
    minLeft: number;
  };
}

/** 正在結帳的那位客人 */
export interface CallState {
  /** 對應原本訂單的客人編號 */
  id?: number;
  /** 續點客人保留第一張單的單號（顏色種子用） */
  guest?: number;
  at: string;
  /** 櫃檯模式：客人站在第幾個 stand */
  stand?: number;
  /** 被叫到的座位；null = 誰都可以收 */
  seat: number | null;
  /** 開始叫的 tick；在那之前客人還在吃 */
  k: number;
  g: number;
  /** 叫了沒 */
  on: boolean;
  /** 最後叫到的座位；開放給任何人之後也記得，下一位才輪得到別人 */
  asked: number | null;
  pay: number;
  tip: number;
}

/** 正在從門走進來的客人（已保留座位或站位，尚未入座與開始算耐心） */
export interface ArrivalState {
  id: number;
  at?: string;
  stand?: number;
  /** 開門出發的 tick */
  open: number;
  /** 入座的 tick */
  seat: number;
  /** 整桌客人的一位：第幾次、點什麼 */
  party?: { i: number; r: string[] };
  /** 帶位模式：屬於哪一組客人，保留候位時開始倒數的耐心（整桌合點只在訂單錨點帶 dishes） */
  group?: { gid: number; dish?: string; dishes?: string[]; b: number; d: number; n: number; from: number };
}

/** 門口候位區的一組客人 */
export interface HostGroupState {
  gid: number;
  sz: number;
  slot: number;
  b: number;
  d: number;
  n: number;
  dishes: string[];
  feast?: true;
  /** 正在帶這一組的廚師座位；trail 有值 = 已經接到、客人跟著走 */
  by?: number;
  trail?: number[];
}

/** 已入座（或正在走往桌子）的一組客人 */
export interface SeatedGroupState {
  gid: number;
  tid: number;
  sz: number;
  fit: boolean;
  chairs: string[];
  /** 與 chairs 對應的客人編號（外觀種子與斷線重連一致） */
  ids: number[];
  /** 這組總共幾張訂單（整桌合點為 1，一人一份為 sz） */
  expectedOrders: number;
  served: number;
  paid: number;
  minLeft: number;
  feast?: true;
}

/** 辦桌進度（1-6） */
export interface FeastState {
  phase: 'pending' | 'queued' | 'seated' | 'eating' | 'dirty' | 'done';
  gid?: number;
  course: number;
  totalPaid: number;
  totalTip?: number;
}

/** 預告中或正在進門的整桌客人；全部進門後就和一般客人一樣各自點餐、結帳 */
export interface PartyState {
  i: number;
  table: number;
  size: number;
  /** 開始預告的 tick；null = 只是先不讓別人坐這一桌，還沒告訴玩家 */
  warned: number | null;
  /** 預定開門的 tick */
  due: number;
  /** 實際開門的 tick、第一位的編號、一張一位的椅子；null = 還沒開 */
  door: { k: number; first: number; chairs: string[]; menu: string[][] } | null;
  /** 已經進門幾位 */
  came: number;
}

/** 放棄後的整桌客人短暫顯示紀錄（純顯示用，不擋平常客人入座） */
export interface PartyGoneState {
  i: number;
  table: number;
  size: number;
  k0: number;
  k1: number;
  until: number;
}

/** 校門口排隊或正在走過來的學生（2-5） */
export interface StudentState {
  id: number;
  r: string;
  slot: number;
  k0: number;
  k1: number;
  wave: number;
}

/** 進行中的上課鐘波次（2-5） */
export interface BellActiveState {
  wave: number;
  warn: number;
  at: number;
  total: number;
  got: number;
  lost: number;
}

/** 存檔欄位有變就加一；舊格式的局會放棄，不會載入到一半才壞 */
export const SAVE_VERSION = 14;

export interface GameSave {
  v: typeof SAVE_VERSION;
  level: string;
  crew: number;
  tick: number;
  start: number;
  chefs: ChefState[];
  stations: [string, StationState][];
  /** 乾淨的容器數 */
  clean: number;
  /** 乾淨的碗數（有碗架 B 時用到） */
  cleanBowls?: number;
  /** 冷藏櫃已產出的小菜盤數 */
  coolerPlates?: number;
  orders: OrderState[];
  arrivals: ArrivalState[];
  /** 帶位模式：候位組、已入座組、開局種子與亂數狀態 */
  hostQueue?: HostGroupState[];
  seatedGroups?: SeatedGroupState[];
  nextGroupId?: number;
  nextArrivalTick?: number;
  seed?: number;
  rng?: number;
  /** 校門口上課鐘與攤位（2-5） */
  prepItems?: string[];
  stallItems?: string[];
  bellWaveNext?: number;
  bellActive?: BellActiveState | null;
  bellLastRing?: number | null;
  students?: StudentState[];
  nextStudentId?: number;
  /** 辦桌進度（1-6） */
  feastState?: FeastState | null;
  score: number;
  lines: ScoreLines;
  served: number;
  /** 2026-12-26 加的；更早的存檔沒有 */
  portions?: number;
  missed: number;
  /** 出單進度，見 Game.queue */
  queue: OrderQueue;
  /** 整桌客人：下一次是第幾次、現在正要來的那一桌、以及剛放棄要短暫顯示「不來了」的紀錄 */
  party: { next: number; now: PartyState | null; gone?: PartyGoneState };
  /** 燒焦已扣的分，等對應的客人離開時抵掉 */
  credits: BurntCredit[];
  /** 隊友斷線、正在補償的時間（tick），依當時的在線人數分開記 */
  short: Record<string, number>;
  /** 人數不足從哪個 tick 開始 */
  shortSince: number | null;
  /** 用過的容器回到水槽的 tick（returningBowls 為其中的碗） */
  returning: number[];
  returningBowls?: number[];
  idleSince: number | null;
  terrain: TerrainWire;
  /** 半場變化發生了沒 */
  half: boolean;
  call: CallState | null;
  /** 上一次指名：叫了誰（不是誰收的）、什麼時候收完 */
  lastCall: { seat: number; k: number } | null;
  over: boolean;
}

export interface OrderQueue {
  /** 下一張要出的單（plan.orders 的索引） */
  next: number;
  /** 出單時間表整體往後（正）或往前（負）移了多少 tick */
  shift: number;
  /** 場上訂單低於開場數，從哪個 tick 開始 */
  lowSince: number | null;
  /** 半場前後各出了幾張（決定下一位點什麼） */
  taken: [number, number];
}

export interface BurntCredit {
  /** 燒掉的那份料，例如 'boil(tomato+)' */
  part: string;
  /** 燒焦當下已經在等的訂單 */
  orders: number[];
}

export interface GameSummary {
  score: number;
  stars: number;
  marks: [number, number, number];
  /** 中途少了人，門檻比開局時低 */
  eased?: true;
  served: number;
  portions: number;
  missed: number;
  lines: ScoreLines;
  stats: Record<string, ChefStats>;
}
