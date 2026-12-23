import { NET } from '../../shared/config.ts';
import { type Entities, EntityDiffer } from '../../shared/entities.ts';
import type { ErrorCode, GameEvent, ServerMsg } from '../../shared/protocol.ts';
import { SERVER } from '../config.ts';

/** 每種錯誤對應的關閉代碼（4000–4999 是應用程式自訂範圍） */
export const CLOSE_CODE: Record<ErrorCode, number> = {
  version: 4001,
  'not-found': 4004,
  full: 4003,
  kicked: 4005,
  replaced: 4006,
  closed: 4007,
  auth: 4401,
  'bad-message': 4400,
  'rate-limit': 4429,
};

/** 房間不存在時加在握手回應上，讓 Worker 知道要算一次「猜錯」 */
export const MISSING_HEADER = 'x-room-missing';

/** 沒聲音的時限，見 SERVER.silence */
export interface Silence {
  off: number;
  drop: number;
}

/** 存在 WebSocket 上、休眠後還在的資料。其餘欄位都能重建 */
interface Attachment {
  seat: number;
  joinBy: number;
  awaySince: number | null;
  /** 最後一次聽到這條連線的聲音 */
  heardAt: number;
}

/** 隔多久把「最後聽到的時間」記到 WebSocket 上一次 */
const NOTE_HEARD_MS = 5000;

/** 一條連線：限流、離開判定、快照進度。時間都是房間的伺服器時間（毫秒）。 */
export class Conn {
  /** 還沒 join 時為 -1 */
  seat = -1;
  /** 正在向資料庫驗證身分；這段時間收到的訊息先排隊 */
  joining = false;
  readonly queue: string[] = [];
  awaySince: number | null = null;
  /** 從什麼時候開始算「沒聲音」 */
  private quietFrom: number;
  private notedAt = Number.NEGATIVE_INFINITY;
  /** 已經因為沒聲音而算離線：要真的收到訊息才算回來，不會因為換階段、時限變長就自己復活 */
  private quiet = false;
  emoteAt = Number.NEGATIVE_INFINITY;

  // 限流（token bucket）
  private tokens = NET.maxMessagesPerSecond * 2;
  private refillAt: number;
  private dropped = 0;
  private warnedAt = Number.NEGATIVE_INFINITY;
  private strikes = 0;

  // 快照
  private differ = new EntityDiffer();
  private needFull = true;
  private fullAt = 0;
  private sentSeq = -1;
  /** 只給這個人看的事件（例如「過不去」），跟下一個快照一起送 */
  private notes: GameEvent[] = [];
  /** 送出去但客戶端還沒確認收到的快照 */
  private unacked: { k: number; at: number }[] = [];
  private stalled = false;

  constructor(
    readonly ws: WebSocket,
    now: number,
    public joinBy = now + SERVER.joinTimeoutMs,
  ) {
    this.quietFrom = now;
    this.refillAt = now;
  }

  /** 房間從休眠醒來：從 WebSocket 上的附件接回座位。沒有附件 = 已經不要的連線 */
  static restore(ws: WebSocket, now: number): Conn | null {
    const saved = ws.deserializeAttachment() as Attachment | null;
    if (!saved || ws.readyState !== WebSocket.OPEN) return null;
    const conn = new Conn(ws, now, saved.joinBy);
    conn.seat = saved.seat;
    conn.awaySince = saved.awaySince;
    // 房間在大廳會一直休眠又醒來：每次都從零算的話，已經斷線的人永遠不會被發現
    conn.quietFrom = Math.min(now, saved.heardAt ?? now);
    return conn;
  }

  /** 把座位記在 WebSocket 上，休眠醒來才認得 */
  remember(): void {
    const data: Attachment = {
      seat: this.seat,
      joinBy: this.joinBy,
      awaySince: this.awaySince,
      heardAt: this.quietFrom,
    };
    this.notedAt = this.quietFrom;
    try {
      this.ws.serializeAttachment(data);
    } catch {
      // 剛好斷線：webSocketClose 會處理座位
    }
  }

  /** 不再是房間的連線（被踢、被取代、離開）：之後的訊息一律不理 */
  forget(): void {
    this.seat = -1;
    try {
      this.ws.serializeAttachment(null);
    } catch {
      // 已經關掉的連線沒有附件可清
    }
  }

  // ───────── 送出 ─────────
  send(msg: ServerMsg): void {
    this.sendText(JSON.stringify(msg));
  }

  sendText(text: string): void {
    try {
      this.ws.send(text);
    } catch {
      // 連線剛好斷了：webSocketClose 會處理座位
    }
  }

  close(code: ErrorCode): void {
    this.send({ t: 'err', code });
    this.hangUp(CLOSE_CODE[code], code);
  }

  hangUp(code: number, reason: string): void {
    try {
      this.ws.close(code, reason);
    } catch {
      // 已經關了
    }
  }

  // ───────── 限流 ─────────
  /** 正常玩家遠低於上限；容許兩秒份的突發，因為網路卡住後會一次湧進來 */
  spend(now: number): 'ok' | 'drop' | 'abuse' {
    const rate = NET.maxMessagesPerSecond;
    this.tokens = Math.min(rate * 2, this.tokens + ((now - this.refillAt) / 1000) * rate);
    this.refillAt = now;
    if (this.tokens >= 1) {
      this.tokens--;
      this.dropped = Math.max(0, this.dropped - 1);
      return 'ok';
    }
    if (++this.dropped > SERVER.floodLimit) return 'abuse';
    if (now - this.warnedAt >= 1000) {
      this.warnedAt = now;
      this.send({ t: 'err', code: 'rate-limit' });
    }
    return 'drop';
  }

  /** 看不懂的訊息。回傳 true = 太多次，該斷線了 */
  strike(): boolean {
    this.send({ t: 'err', code: 'bad-message' });
    return ++this.strikes >= SERVER.badMessageLimit;
  }

  // ───────── 在不在 ─────────
  /** 收到任何訊息 */
  heard(now: number): void {
    this.quietFrom = now;
    this.quiet = false;
    if (now - this.notedAt >= NOTE_HEARD_MS) this.remember();
  }

  /** 換了階段、心跳間隔不同：從現在重新算，不拿大廳裡的安靜當作遊戲中的斷線 */
  recount(now: number): void {
    this.quietFrom = now;
    this.remember();
  }

  /** 休眠前就已經算離線的連線，醒來不要自己變回在線 */
  presumeQuiet(): void {
    this.quiet = true;
  }

  /** 切到背景超過寬限，或太久沒聲音（換網路後的殭屍連線），都算離開 */
  present(now: number, limit: Silence): boolean {
    if (now - this.quietFrom >= limit.off) this.quiet = true;
    if (this.awaySince !== null && now - this.awaySince >= NET.awayGraceMs) return false;
    return !this.quiet;
  }

  /** 該關掉了：太久沒聲音。切到背景的不算，手機會停掉網頁的計時器 */
  dead(now: number, limit: Silence): boolean {
    return this.awaySince === null && now - this.quietFrom >= limit.drop;
  }

  /** 什麼時候會因為沒聲音變成離線 */
  silentAt(limit: Silence): number {
    return this.quietFrom + limit.off;
  }

  // ───────── 快照 ─────────
  /** 下一次一定送完整快照（剛進房、換關、客戶端要求） */
  resync(): void {
    this.needFull = true;
    this.unacked = [];
    this.stalled = false;
  }

  note(event: GameEvent): void {
    this.notes.push(event);
  }

  /** 休眠醒來：客戶端手上已經是這個樣子，沒變化就不用重送 */
  assume(entities: Entities, seq: number): void {
    this.differ.diff(entities);
    this.needFull = false;
    this.sentSeq = seq;
  }

  /** 客戶端回報收到的最後一個快照 */
  ack(k: number): void {
    this.unacked = this.unacked.filter((s) => s.k > k);
    if (this.stalled && this.unacked.length === 0) this.resync();
  }

  /**
   * 有變化才送。客戶端太久沒確認就停送，避免在慢網路裡越積越多；
   * 等它追上再補一份完整的（docs/tech/NETWORK.md §7）。
   */
  snapshot(
    k: number,
    seq: number,
    entities: Entities,
    events: GameEvent[],
    now: number,
    live: boolean,
  ): void {
    const oldest = this.unacked[0];
    if (oldest && now - oldest.at > NET.staleClientMs) this.stalled = true;
    const mine = this.notes.length > 0 ? [...events, ...this.notes] : events;
    this.notes = [];
    if (this.stalled) return;

    const full = this.needFull || (live && now - this.fullAt >= NET.fullSnapshotMs);
    if (full) this.differ = new EntityDiffer();
    const patch = this.differ.diff(entities);
    if (!full && !patch && mine.length === 0 && seq === this.sentSeq) return;

    const msg: Extract<ServerMsg, { t: 'snap' }> = { t: 'snap', k, a: seq };
    if (full) {
      msg.f = 1;
      msg.d = patch ?? {};
      this.needFull = false;
      this.fullAt = now;
    } else if (patch) msg.d = patch;
    if (mine.length > 0) msg.e = mine;
    this.sentSeq = seq;
    this.unacked.push({ k, at: now });
    this.send(msg);
  }
}
