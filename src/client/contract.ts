import type { ReadonlySignal } from '@preact/signals';
import type { Json } from '../shared/entities.ts';
import type { Terrain } from '../shared/levels/terrain.ts';
import type { LevelMap } from '../shared/levels/types.ts';
import type { Look } from '../shared/look.ts';
import type { ErrorCode, GameEvent, RoomState } from '../shared/protocol.ts';

/**
 * 客戶端各層的分界。連線層（net/）實作 Session，畫面（render/、ui/）只透過這裡讀狀態、送意圖，
 * 不直接碰 WebSocket；平台功能一律走 Platform（ADR-0007）。
 */

// ───────── 平台 ─────────
export interface Profile {
  /** 裝置的匿名 ID 與密鑰：只存在本機並送給自己的伺服器。和玩家取的登入 ID 是兩回事 */
  id: string;
  key: string;
  name: string;
  look: Look;
}

export interface LevelRecord {
  level: string;
  /** 每關只留一筆個人最佳：先比星數，再比分數（ADR-0009） */
  stars: number;
  score: number;
  /** 那一局開始時的人數與當時隊友的暱稱，只是標籤 */
  crew: number;
  mates: string[];
}

export type ShareResult = 'shared' | 'copied' | 'cancelled' | 'failed';

/**
 * 登入的結果。物件 = 要先問玩家一句，確認後帶著同一個 answer 再呼叫一次：
 * new：還沒有人用過，要建立新的嗎？ mine：有人用過，這是你嗎？（附總星數好認人）
 */
export type SignInAnswer = 'new' | 'mine';
export type SignInResult =
  | 'ok'
  | 'invalid'
  | 'rate-limit'
  | 'offline'
  | { ask: 'new' }
  | { ask: 'mine'; login: string; stars: number };

export interface Platform {
  identity: {
    /** 目前身分。第一次開啟時在本機產生，不等網路 */
    profile: ReadonlySignal<Profile>;
    /** 玩家是否已取過暱稱 */
    named: ReadonlySignal<boolean>;
    /** 改暱稱、外觀：先存本機，背景同步到伺服器 */
    update(patch: Partial<Pick<Profile, 'name' | 'look'>>): void;
  };
  saves: {
    records: ReadonlySignal<ReadonlyMap<string, LevelRecord>>;
    /** 玩家取的登入 ID；還是訪客時為 null（訪客的紀錄也有保存，只是換裝置找不回來） */
    login: ReadonlySignal<string | null>;
    /** 重新從伺服器抓紀錄（關卡結束後呼叫） */
    refresh(): Promise<void>;
    /**
     * 設定登入 ID，或用它登入。這台裝置的訪客紀錄會併進去，每關留較好的一筆。
     * 建立新的 ID、或換成已有的 ID 之前都會先回一個問題（防呆），玩家確認後才真的做。
     */
    signIn(login: string, answer?: SignInAnswer): Promise<SignInResult>;
    /** 登出：這台裝置換成全新的訪客。紀錄留在伺服器 */
    signOut(): void;
  };
  rooms: {
    create(): Promise<{ ok: true; code: string } | { ok: false; why: 'offline' | 'rate-limit' }>;
  };
  invite: {
    link(code: string): string;
    share(code: string): Promise<ShareResult>;
    /** 目前網址帶的房號（/r/<代碼>），沒有就是 null */
    roomFromUrl(): string | null;
    /** 進出房間時更新網址，不重新載入 */
    setUrl(code: string | null): void;
  };
}

// ───────── 連線中的房間 ─────────
export type LinkState = 'connecting' | 'online' | 'reconnecting' | 'closed';

export interface LinkQuality {
  rtt: number;
  jitter: number;
  level: 'good' | 'ok' | 'bad';
}

/** 某個角色此刻要畫在哪裡（座標單位：格） */
export interface ChefPose {
  seat: number;
  x: number;
  y: number;
  /** 前進或面向的方向（未正規化，可能是 0,0） */
  dx: number;
  dy: number;
  moving: boolean;
}

export interface Session {
  link: ReadonlySignal<LinkState>;
  quality: ReadonlySignal<LinkQuality>;
  /** 伺服器說的房間狀態；尚未進房為 null */
  room: ReadonlySignal<RoomState | null>;
  /** 自己的座位；尚未進房為 -1 */
  me: ReadonlySignal<number>;
  /** 連線被伺服器結束的原因 */
  error: ReadonlySignal<ErrorCode | 'offline' | null>;
  /** 目前關卡解析後的地圖；大廳為 null */
  map: ReadonlySignal<LevelMap | null>;
  /** 會動的地形（輸送帶以外）；map 就是 terrain.map。畫面用 offsetAt 取得平滑位置 */
  terrain: ReadonlySignal<Terrain | null>;

  /** 目前估計的伺服器時間（毫秒），RoomState 裡的時間都用它比較 */
  serverNow(): number;
  /** 目前估計的 tick，可為小數；暫停時不前進 */
  tick(): number;
  /** 每個畫格呼叫：所有角色的位置（自己為預測、別人為推算＋平滑） */
  chefs(): ChefPose[];
  /** 遊戲實體的最新狀態（鍵的格式見 src/shared/sim） */
  entities: ReadonlyMap<string, Json>;
  /** 收到遊戲事件或表情；回傳取消訂閱的函式 */
  onEvent(fn: (e: GameEvent) => void): () => void;
  onEmote(fn: (seat: number, id: number) => void): () => void;

  // 遊戲中的意圖
  moveTo(cell: number): void;
  interact(stationId: string): void;
  act(on: boolean): void;
  drop(): void;
  seatGroup(gid: number, tid: number): void;
  /** 帶位：認下（on）或放掉一組候位客人 */
  lead(gid: number, on: boolean): void;
  // 房間操作
  setLook(name: string, look: Look): void;
  ready(on: boolean): void;
  pick(level: string): void;
  start(): void;
  loaded(): void;
  pause(on: boolean): void;
  skipWait(): void;
  quitLevel(): void;
  again(): void;
  /** 結算按「下一關」：帶這次結算的 run，伺服器一次換關＋開始 */
  nextLevel(run: string): void;
  kick(seat: number): void;
  emote(id: number): void;
  /** 主動離開房間並關閉連線。keepSeat：座位憑證留著，重新整理還能回原座位 */
  leave(keepSeat?: boolean): void;
}

/** 開發用弱網路條件（docs/tech/NETWORK.md §11） */
export interface NetCondition {
  /** 單程延遲與抖動（毫秒） */
  delay: number;
  jitter: number;
  /** 遺失率 0–1。WebSocket 走 TCP，遺失表現為「後面全部卡住等重傳」 */
  loss: number;
  /** 每隔多久整段卡住、卡多久（毫秒）；0 = 不卡 */
  stallEvery: number;
  stallFor: number;
}
