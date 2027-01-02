import type { ChefStats } from '../protocol.ts';

/**
 * 廚房狀態在線上的格式。所有進度都用「累積量＋起算 tick」表示，
 * 客戶端自己算進度條，不必每個 tick 傳（docs/tech/NETWORK.md §3.2）。
 *
 * 實體鍵：
 *   c<座位>     ChefWire      角色
 *   s<格子>     StationWire   有動態內容的工作站（沒有內容時不出現）
 *   o<編號>     OrderWire     訂單
 *   h<組號>     HostGroupWire   門口候位區的客組（只有帶位關卡才有）
 *   q<組號>     SeatedGroupWire 已入座的客組與其佔用的椅子（整桌一起點菜時用來保留全員畫面與狀態）
 *   w<編號>     GuestWalkWire   正在走進門的客人
 *   t<第幾次>   PartyWire       預告中、還沒全部進門的整桌客人（只有用到的關卡才有）
 *   p           PendingCallWire 櫃檯客人拿到餐後、還沒開始指名結帳前的 2 秒仍在站位
 *   n           CallWire        正在指名結帳的客人（一次最多一位）
 *   b           BellWire        校門口上課鐘倒數、備餐檯、攤位架與排隊學生（2-5）
 *   g           BoardWire     分數與計時
 *   m           TerrainWire   會動的地形（只有用到的關卡才有）
 */

/** 會自己煮的加工方式；由哪一種設備來做見 levels/parse.ts */
export type Process = 'boil' | 'stirfry' | 'grill' | 'fry' | 'pour' | 'bake';

/**
 * 一份料，用字串表示：
 *   'pork'                            生的
 *   'pork+'                           切好的
 *   'drumstick^'                      沾粉的
 *   'shrimp+^'                        切好又沾粉的
 *   'fry(shrimp+^)'                   炸好的一份
 *   'boil(pork+)'                     煮好的一份
 *   'dough&mozzarella+&tomato+'       先組合的生料（底料在前，配料已排序）
 *   'bake(dough&mozzarella+&tomato+)' 組好後烤熟的一份
 *   'burnt'                           燒焦的，只能丟掉
 */
export type Part = string;
export const BURNT: Part = 'burnt';

export type Item =
  | { t: 'food'; p: Part }
  /** 容器（盤子、碗、紙袋、鐵盤或披薩盒）。裝了哪些料見 c；d = 用過的總數（db = 其中幾個是碗）；n = 幾個乾淨空的疊在一起；k = 'bowl' 表示碗 */
  | { t: 'plate'; c: Part[]; d?: number; db?: number; n?: number; k?: 'bowl' }
  /** 從備餐檯 N 一次端起的攤位餐點（最多 carryMax=3 份） */
  | { t: 'bundle'; r: string[] };

/** 設備裡正在煮的東西。進度 = tick − k，再用 cooking.ts 換算狀態 */
export interface Cooking {
  /** 放進去的料，例如 'pork+' */
  p: Part;
  /** 還可以盛幾份 */
  s: number;
  /** 開始煮的 tick；盛走第一份就關火，之後沒有這個欄位，也不會再燒焦 */
  k?: number;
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
  /** 檯面、砧板、輸送帶上的東西 */
  i?: Item;
  w?: Work;
  /** 爐子、煎台、飲料機裡的東西 */
  cook?: Cooking;
  /** 可以拿的乾淨容器數：容器架／碗架是共用那一疊，水槽是洗好還沒拿走的（nb = 乾淨碗） */
  n?: number;
  nb?: number;
  /** 等著洗的（水槽）或等著收的（桌子）用過的容器總數（db = 其中幾個是碗） */
  d?: number;
  db?: number;
  /** 冷藏櫃／飲料機的存量與倉庫配對編號 */
  stk?: { item: string; n: number; cap: number; idx: number };
  /** 倉庫箱架對應的配對編號 */
  pair?: number;
  /** 桌子：已經上桌的菜 */
  on?: string[];
  /** 桌子：客人吃到這個 tick 才吃完 */
  eat?: number;
  /** 桌子：客人留下的小費與過期的 tick，走過去就收。還在吃（有 eat）時不要畫出來 */
  tip?: { pay: number; d: number };
  /** 1 = 客人吃完要續點，第二張單還沒來之前座位仍有人 */
  again?: 1;
  /** 桌子：吃飯或等續點期間保留客人原始單號，讓重連的人看到的顏色一致 */
  guest?: number;
  /** 1 = 半場才開放，現在還不能用 */
  off?: 1;
  /** 著火中（w 是滅火進度） */
  fire?: 1;
  /** 輸送帶：東西在這個 tick 從上一格移進來（畫面用來補滑動） */
  m?: number;
  /** 自助餐檯：目前菜色、存量、上限、半場換菜待切換的下一道菜 */
  buf?: { dish: string; stock: number; cap: number; next?: string };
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

/**
 * 自己夾菜的店，客人走到哪一步：
 * plate 等我們給空盤、think 拿到盤子想要吃什麼（不扣耐心）、walk 走去那道菜的餐檯、
 * wait 站在餐檯前等補菜、back 夾完走回座位、sit 回到座位等飲料。都齊了訂單就結束，開始吃。
 * 關卡不用盤子（沒有 guestPlate）時沒有 plate，坐下就是 think。
 */
export type BuffetStage = 'plate' | 'think' | 'walk' | 'wait' | 'back' | 'sit';

export interface OrderWire {
  /** 要哪幾樣（食譜 id） */
  r: string[];
  /** 已經送到哪幾樣：第 i 樣送到了，第 i 個位元是 1 */
  got: number;
  /** 出現的 tick */
  b: number;
  /** 過期的 tick；教學關送出第一道菜之前不倒數，為 null */
  d: number | null;
  /** 耐心總長（tick） */
  n: number;
  /** 續點時保留第一張單的單號，讓重連的人看到的客人顏色一致；第一輪省略 */
  guest?: number;
  /** 桌邊模式：客人在哪張桌子 */
  at?: string;
  /** 帶位模式：屬於哪一組客人 */
  gid?: number;
  /** 1 = 路邊機車騎士（2-3） */
  curb?: 1;
  /** 1 = 辦桌客（1-6） */
  feast?: 1;
  /** 櫃檯模式：客人站在第幾個 stand */
  stand?: number;
  /** 是第幾次整桌客人的一位（level.party 的索引） */
  party?: number;
  /** 1 = 坐下了但還沒有人去點餐，畫面顯示「!」而不是菜 */
  ask?: 1;
  /** 1 = 趕時間的客人 */
  hurry?: 1;
  /** 1 = 吃完會再點一輪 */
  again?: 1;
  /** 1 = 會指名某個人來收錢（還不知道是誰） */
  named?: 1;
  /** 「一起上」的單：第一樣送到的 tick，超過 RULES.togetherTicks 就沒有小費 */
  since?: number;
  /** 自助餐模式狀態：s 階段、p 客人手上有盤子、to 目標工作站、at0 出發工作站、at 目標／佔用站位格、c0 出發站位格、k0 出發 tick、k1 抵達（或想好）的 tick */
  buf?: {
    s: BuffetStage;
    p?: 1;
    to?: string;
    at0?: string;
    at?: number;
    c0?: number;
    k0?: number;
    k1?: number;
  };
}

/** 門口候位區的一組客人（seating.mode = 'player'） */
export interface HostGroupWire {
  /** 組別 ID（帶位意圖送這個） */
  gid: number;
  /** 這組有幾人（1、2、4、6） */
  sz: number;
  /** 站在第幾個候位格（seating.host 索引） */
  slot: number;
  /** 到場的 tick */
  b: number;
  /** 耐心過期的 tick */
  d: number;
  /** 耐心總長（tick） */
  n: number;
  /** 1 = 辦桌客（1-6） */
  feast?: 1;
  /** 正在帶這一組的廚師座位（問題 85） */
  by?: number;
  /** 廚師走過的格子（舊到新）；有這欄 = 客人已經跟著走，沒有 = 廚師還在過去接 */
  tr?: number[];
}

/** 帶位模式：已入座（含正在走去座位）的一組客人 */
export interface SeatedGroupWire {
  gid: number;
  tid: number;
  sz: number;
  /** 這組佔用的所有椅子 station id（索引 0 為訂單錨點） */
  chairs: string[];
  /** 與 chairs 對應的客人編號（外觀種子用） */
  ids: number[];
  /** 1 = 辦桌客（1-6） */
  feast?: 1;
}

/** 正在從門走進來的客人（保留座位，尚未入座與開始算耐心） */
export interface GuestWalkWire {
  id: number;
  /** 桌邊／自助餐：要坐哪張椅子 */
  at?: string;
  /** 櫃檯模式：要站第幾個 stand */
  stand?: number;
  /** 開門出發的 tick */
  k0: number;
  /** 入座（耐心開始）的 tick */
  k1: number;
  /** 出發格（候位格帶位時設定；省略＝大門 E） */
  from?: number;
  /** 是第幾次整桌客人的一位（level.party 的索引） */
  party?: number;
}

/** 整桌客人的預告：這一桌先留著，時間到就開門 */
export interface PartyWire {
  /** LevelDef.tables 的第幾張桌子 */
  table: number;
  /** 會來幾位 */
  size: number;
  /** 開始預告的 tick */
  k0: number;
  /** 預定開門的 tick；桌子還沒空出來時會晚一點 */
  k1: number;
  /** 已經進門幾位；0 = 門還沒開 */
  in: number;
  /** 倒數完還沒開門的原因：'clean' 大桌真的有髒盤、'wait' 還有人坐或場上客人太多；還在倒數或已開始進門時省略 */
  wait?: 'clean' | 'wait';
  /** 1 = 等太久或來不及了，這桌不來了（純顯示用，保留約 4 秒後消失） */
  gone?: 1;
}

/** 客人指名結帳：只有被叫到的人能收，太慢會少收 */
export interface CallWire {
  /** 對應原本訂單的客人編號，讓客戶端維持同一位客人外觀 */
  id?: number;
  /** 續點客人進入指名結帳時保留第一張單的單號 */
  guest?: number;
  /** 客人在哪張桌子或哪個出餐口 */
  at: string;
  /** 櫃檯模式：客人站在第幾個 stand */
  stand?: number;
  /** 被叫到的座位；null = 等太久了，誰都可以收 */
  seat: number | null;
  /** 開始叫的 tick */
  k: number;
  /** 這麼多 tick 內收到就全拿 */
  g: number;
  pay: number;
  tip: number;
}

/** 櫃檯客人拿到餐後、還沒開始點名結帳前的 2 秒，讓客戶端知道這位客人還在原站位 */
export interface PendingCallWire {
  id: number;
  stand: number;
}

/** 校門口排隊或正在走過來的學生（2-5） */
export interface BellStudentWire {
  id: number;
  r: string;
  slot: number;
  k0: number;
  k1: number;
  wave: number;
}

/** 校門口上課鐘、備餐檯 N、攤位架 J 與排隊學生狀態（2-5） */
export interface BellWire {
  wave: number;
  warn: number;
  at: number;
  active: boolean;
  total: number;
  got: number;
  lost: number;
  /** 最近一次打鐘的 tick（畫面短暫顯示「打鐘！」） */
  ring?: number;
  prep: string[];
  stall: string[];
  cap: number;
  students: BellStudentWire[];
  /** 下一波學生要的餐；公布後到他們走進來之前才有（問題 104） */
  order?: string[];
}

export interface BoardWire {
  score: number;
  /** 關卡結束的 tick */
  end: number;
  /** 關卡總長（tick） */
  len: number;
  /** 三顆星的分數線；隊友斷線時會下降 */
  marks: [number, number, number];
  served: number;
  missed: number;
  /** 1 = 有隊友斷線，出單變慢、門檻正在降低 */
  easy?: 1;
  /** 半場變化發生的 tick（有這個機制而且已經開始計時才有）；畫面提前預告 */
  half?: number;
}

/** 遊戲事件 GameEvent.e 的種類與附加資料 x */
export interface EventMap {
  /** 拿起／放下 */
  take: { p?: Part };
  put: { p?: Part };
  /** 切好、洗好、滅火完成、煮好、沾粉 */
  cut: { p: Part };
  bread: { p: Part };
  washed: null;
  out: null;
  cooked: null;
  /** 開始煮 */
  cook: { p: Part };
  /** 快燒焦、燒焦、著火 */
  warn: null;
  burnt: { pay: number };
  fire: null;
  /** 裝盤；湊成一道菜時有 dish */
  plate: { dish?: string };
  trash: null;
  order: { r: string[] };
  /** 門打開、新客人開始走進來（ENTRANCE.md §3） */
  guest: { id: number; at?: string; stand?: number; open: number; seat: number };
  /** 預告整桌客人：第幾次、坐哪一桌、幾位、預定開門的 tick */
  party: { party: number; table: number; size: number; open: number };
  /** 出餐：r 食譜、pay 這樣的菜價、tip 小費、mood 耐心等級、more 這張單還差幾樣 */
  serve: { r: string; pay: number; tip: number; mood: 'green' | 'yellow' | 'red'; more: number };
  /** 自助餐檯補菜／客人自己夾菜 */
  stock: { r: string; n: number; cap: number };
  pick: { r: string };
  /** 玩家把候位組帶到某張桌子 */
  seat: { gid: number; tid: number; fit: boolean };
  /** 上課鐘倒數開始或打鐘（2-5） */
  bell: { wave: number; kind: 'warn' | 'ring'; lost?: number };
  /** 到桌邊點好餐 */
  ask: { r: string[] };
  /** 收到桌上的小費 */
  tip: { tip: number };
  /** 客人指名叫某個人（事件的 seat）來結帳 */
  call: null;
  /** 收到指名結帳的錢；late = 來晚了少收多少 */
  collect: { pay: number; late: number };
  /** 客人等不到而離開；pay 是負數 */
  miss: { r: string[]; pay: number };
  /** 隊友斷線，多出來的客人先離開，不扣分 */
  leave: { r: string[] };
  /**
   * 做不到。why：taken 被拿走了、wrong 不合理、order 沒有這張單、far 過不去、closed 還沒開放、
   * busy 還在煮、none 沒有乾淨的容器了、call 客人叫的是別人、wait 這個窗口的客人還沒結帳、
   * incomplete 料還沒組齊，不能進烤箱、full 自助餐檯已經滿了、cut 要先切、bread 要先沾粉、
   * plate 客人在等空盤、self 這道要放餐檯讓客人自己夾、thinking 客人還在想要吃什麼、
   * small 這桌坐不下、dirty 桌子還沒收、near 要先帶客人走到桌邊、led 別人正在帶這一組、empty 缺貨要去倉庫補、need-bowl 要裝在碗裡、need-plate 要裝在盤子裡
   */
  nope: {
    why:
      | 'taken'
      | 'wrong'
      | 'order'
      | 'far'
      | 'closed'
      | 'busy'
      | 'none'
      | 'call'
      | 'wait'
      | 'incomplete'
      | 'full'
      | 'stack'
      | 'cut'
      | 'bread'
      | 'plate'
      | 'self'
      | 'thinking'
      | 'small'
      | 'dirty'
      | 'near'
      | 'led'
      | 'empty'
      | 'need-bowl'
      | 'need-plate';
  };
  /** 帶位：客人開始跟著走（事件的 seat 是帶位的廚師） */
  follow: { gid: number };
  /** 帶位取消或廚師斷線，客人走回候位區 */
  unfollow: { gid: number };
  /** 半場變化：新區域開放、換菜 */
  half: null;
  /** 最後 30 秒 */
  rush: null;
  end: null;
}

export const emptyStats = (): ChefStats => ({ cut: 0, cooked: 0, plated: 0, served: 0, washed: 0, fires: 0 });
