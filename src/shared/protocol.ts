import { NET, ROOM } from './config.ts';
import type { EntityPatch, Json } from './entities.ts';
import { type Look, lookFor, parseLook } from './look.ts';
import { parseName } from './name.ts';

/**
 * 客戶端 ↔ 房間的訊息。客戶端只送「意圖」，結果一律由伺服器決定（AGENTS.md 規則 2）。
 * 欄位名刻意短，省頻寬。意圖帶 s（遞增序號）：重送同一個 s 不會執行兩次。
 */

// ───────── 客戶端 → 伺服器 ─────────
export interface JoinMsg {
  t: 'join';
  v: number;
  /** 匿名 ID 與密鑰；只給伺服器驗證身分，永不廣播 */
  pid: string;
  key: string;
  name: string;
  look: Look;
  /** 重連時帶上次拿到的座位憑證 */
  seat?: string;
}

/** k = 客戶端估計的 tick，伺服器據此把移動起點往回推（上限 NET.backdateMaxMs） */
export type Intent =
  | { t: 'mv'; s: number; k: number; c: number }
  | { t: 'it'; s: number; k: number; id: string }
  | { t: 'ac'; s: number; k: number; on: boolean }
  | { t: 'drop'; s: number; k: number }
  | { t: 'seat'; s: number; k: number; gid: number; tid: number }
  | { t: 'lead'; s: number; k: number; gid: number; on: boolean };

export type LobbyMsg =
  /** look 是 null：更新前就開著的頁面送來拿掉的舊角色，房間保留原本的樣子 */
  | { t: 'look'; name: string; look: Look | null }
  | { t: 'ready'; on: boolean }
  | { t: 'pick'; level: string }
  | { t: 'start' }
  /** 今日菜單看好了，可以開工 */
  | { t: 'loaded' }
  | { t: 'pause'; on: boolean }
  /** onDisconnect = 'wait' 時：不等了，繼續 */
  | { t: 'skip' }
  /** 結束這關回大廳 */
  | { t: 'quit' }
  | { t: 'again' }
  /** 結算按「下一關」：run 是這次結算的識別碼，伺服器靠它擋連點與重送（只能前進一關） */
  | { t: 'next'; run: string }
  | { t: 'kick'; seat: number }
  | { t: 'emote'; id: number };

export type LinkMsg =
  /** c = 客戶端送出時間；k = 收到的最後一個快照 tick，伺服器用來判斷是否塞車 */
  { t: 'ping'; c: number; k: number } | { t: 'away'; on: boolean } | { t: 'sync' } | { t: 'leave' };

export type ClientMsg = JoinMsg | Intent | LobbyMsg | LinkMsg;

// ───────── 伺服器 → 客戶端 ─────────
export interface SeatInfo {
  i: number;
  name: string;
  look: Look;
  /** 連線中（切到背景超過寬限時間也算 false） */
  on: boolean;
  ready: boolean;
  loaded: boolean;
  /** 這一局還沒上場：開局後才進來，等下一關或回大廳 */
  wait?: boolean;
}

export type Phase = 'lobby' | 'loading' | 'playing' | 'result';

export interface PauseInfo {
  /** user = 有人按暫停；empty = 沒有人連著；wait = 等斷線的人（ROOM.onDisconnect = 'wait' 時） */
  why: 'user' | 'empty' | 'wait';
  /** 按暫停的人，或正在等的人 */
  seats: number[];
  /** 正在倒數繼續：到這個伺服器時間恢復 */
  resumeAt?: number;
}

/** 某一關的個人最佳：先比星數，再比分數（ADR-0009） */
export interface BestInfo {
  stars: number;
  score: number;
}

export type SaveState = 'saving' | 'saved' | 'none';

export interface ResultInfo {
  /** 防止重複寫入的識別碼 */
  run: string;
  level: string;
  /** 開始時的人數，決定門檻與出單量 */
  crew: number;
  score: number;
  stars: number;
  /** 1★／2★／3★ 門檻 */
  marks: [number, number, number];
  /** 中途少了人，門檻比開局時低 */
  eased?: true;
  served: number;
  /** 送到客人手上的樣數（飲料也算）；改版前存下的結算沒有 */
  portions?: number;
  missed: number;
  lines: ScoreLines;
  /** 每個人做了什麼（只誇獎，不排名） */
  stats: Record<string, ChefStats>;
  /** 寫進資料庫成功才是 saved；none = 不寫紀錄（訪客、沒人連著而結束） */
  save: SaveState;
  /** 每個座位和自己舊紀錄的比較；沒有參加到（不記紀錄）的人不會出現 */
  best: Record<string, { better: boolean; old: BestInfo | null }>;
}

/** 結算逐行：dishes + tips − late − left − burnt = 總分（扣分用正數，已扣掉「不低於 0」沒真的扣到的部分） */
export interface ScoreLines {
  dishes: number;
  tips: number;
  left: number;
  burnt: number;
  /** 指名結帳來晚了少收的 */
  late: number;
}

export interface ChefStats {
  cut: number;
  cooked: number;
  plated: number;
  served: number;
  washed: number;
  fires: number;
}

export interface RoomState {
  code: string;
  phase: Phase;
  level: string;
  seats: SeatInfo[];
  /** 目前的房主座位；沒人在線時為 -1 */
  host: number;
  pause: PauseInfo | null;
  /** 這一局開始時的人數；大廳時等於目前人數 */
  crew: number;
  /** 可以選的關卡：在場所有人解鎖的聯集 */
  unlocked: string[];
  result?: ResultInfo;
}

/** tick 與伺服器時間的對應。run = false 時 tick 停在 k（暫停、大廳）。 */
export interface ClockInfo {
  k: number;
  at: number;
  run: boolean;
}

/** 一次性的事件（拿起、出餐、燒焦…），k = 發生的 tick。畫面與音效用，不影響狀態。 */
export interface GameEvent {
  k: number;
  e: string;
  seat?: number;
  id?: string;
  x?: Json;
}

export type ErrorCode =
  | 'version' // 版本不同，請重新整理
  | 'not-found'
  | 'full'
  | 'kicked'
  | 'replaced' // 同一個人在別處開啟
  | 'closed' // 房間閒置關閉
  | 'auth' // 這台裝置的身分和伺服器記錄的不符
  | 'bad-message'
  | 'rate-limit';

export type ServerMsg =
  | {
      t: 'welcome';
      me: number;
      /** 座位憑證，重連時送回 */
      seat: string;
      now: number;
      room: RoomState;
      clock: ClockInfo;
    }
  | { t: 'room'; room: RoomState }
  | { t: 'clock'; clock: ClockInfo }
  | {
      t: 'snap';
      k: number;
      /** 1 = 完整快照 */
      f?: 1;
      /** 已處理的最後一個意圖序號 */
      a: number;
      d?: EntityPatch;
      e?: GameEvent[];
    }
  | { t: 'pong'; c: number; now: number }
  | { t: 'emote'; seat: number; id: number }
  | { t: 'err'; code: ErrorCode };

/** 這些錯誤之後伺服器會關閉連線，客戶端不該自動重連 */
export const FATAL_ERRORS: ReadonlySet<ErrorCode> = new Set([
  'version',
  'not-found',
  'full',
  'kicked',
  'replaced',
  'closed',
  'auth',
]);

// ───────── 驗證（伺服器端使用；格式不對一律回傳 null） ─────────
const isInt = (v: unknown, min: number, max: number): v is number =>
  typeof v === 'number' && Number.isInteger(v) && v >= min && v <= max;
const isStr = (v: unknown, max: number): v is string =>
  typeof v === 'string' && v.length > 0 && v.length <= max;

const MAX_SEQ = 2 ** 31;
export const PLAYER_ID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
export const PLAYER_KEY = /^[A-Za-z0-9_-]{43}$/;
export const EMOTES = 6;

export function parseClientMsg(raw: unknown): ClientMsg | null {
  if (typeof raw !== 'string' || raw.length > NET.maxMessageBytes) return null;
  let m: Record<string, unknown>;
  try {
    const parsed: unknown = JSON.parse(raw);
    if (typeof parsed !== 'object' || parsed === null || Array.isArray(parsed)) return null;
    m = parsed as Record<string, unknown>;
  } catch {
    return null;
  }
  const seqOk = isInt(m.s, 1, MAX_SEQ) && isInt(m.k, 0, MAX_SEQ);
  const s = m.s as number;
  const k = m.k as number;
  const bool = typeof m.on === 'boolean';
  const on = m.on === true;

  switch (m.t) {
    case 'join': {
      const name = parseName(m.name);
      if (!name || typeof m.v !== 'number') return null;
      if (typeof m.pid !== 'string' || !PLAYER_ID.test(m.pid)) return null;
      if (typeof m.key !== 'string' || !PLAYER_KEY.test(m.key)) return null;
      const join: JoinMsg = {
        t: 'join',
        v: m.v,
        pid: m.pid,
        key: m.key,
        name,
        look: parseLook(m.look) ?? lookFor(m.pid),
      };
      if (isStr(m.seat, 100)) join.seat = m.seat;
      return join;
    }
    case 'mv':
      return seqOk && isInt(m.c, 0, 4095) ? { t: 'mv', s, k, c: m.c } : null;
    case 'it':
      return seqOk && isStr(m.id, 16) ? { t: 'it', s, k, id: m.id } : null;
    case 'ac':
      return seqOk && bool ? { t: 'ac', s, k, on } : null;
    case 'drop':
      return seqOk ? { t: 'drop', s, k } : null;
    case 'seat':
      return seqOk && isInt(m.gid, 1, MAX_SEQ) && isInt(m.tid, 0, 63)
        ? { t: 'seat', s, k, gid: m.gid, tid: m.tid }
        : null;
    case 'lead':
      return seqOk && bool && isInt(m.gid, 1, MAX_SEQ) ? { t: 'lead', s, k, gid: m.gid, on } : null;
    case 'look': {
      const name = parseName(m.name);
      return name ? { t: 'look', name, look: parseLook(m.look) } : null;
    }
    case 'ready':
    case 'pause':
    case 'away':
      return bool ? { t: m.t, on } : null;
    case 'pick':
      return isStr(m.level, 32) ? { t: 'pick', level: m.level } : null;
    case 'next':
      return isStr(m.run, 100) ? { t: 'next', run: m.run } : null;
    case 'start':
    case 'loaded':
    case 'skip':
    case 'quit':
    case 'again':
    case 'sync':
    case 'leave':
      return { t: m.t };
    case 'kick':
      return isInt(m.seat, 0, ROOM.maxPlayers - 1) ? { t: 'kick', seat: m.seat } : null;
    case 'emote':
      return isInt(m.id, 0, EMOTES - 1) ? { t: 'emote', id: m.id } : null;
    case 'ping':
      return typeof m.c === 'number' && Number.isFinite(m.c) && isInt(m.k, 0, MAX_SEQ)
        ? { t: 'ping', c: m.c, k }
        : null;
    default:
      return null;
  }
}
