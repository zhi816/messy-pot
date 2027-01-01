import { DurableObject } from 'cloudflare:workers';
import { NET } from '../shared/config.ts';
import { levelById, nextAfter } from '../shared/levels/index.ts';
import { isSoon } from '../shared/levels/release.ts';
import { lookFor, parseLook } from '../shared/look.ts';
import {
  type ClientMsg,
  type JoinMsg,
  type Phase,
  parseClientMsg,
  type SaveState,
  type ServerMsg,
} from '../shared/protocol.ts';
import type { GameSummary } from '../shared/sim/game.ts';
import { RULES } from '../shared/sim/rules.ts';
import { withTimeout } from './async.ts';
import { sha256 } from './auth.ts';
import { SERVER } from './config.ts';
import { loadMember, type Progress } from './db/players.ts';
import { isBetter } from './db/records.ts';
import type { RunRecord } from './db/runs.ts';
import { errorText, log } from './log.ts';
import { Conn, MISSING_HEADER } from './room/conn.ts';
import { Flow } from './room/flow.ts';
import { Saver } from './room/saver.ts';
import { takeSeat } from './room/seats.ts';
import {
  hostOf,
  inRun,
  isIdle,
  newRoom,
  type RoomData,
  type RunData,
  roomView,
  type SeatData,
  starterOf,
  unlockedLevels,
} from './room/state.ts';
import { time } from './time.ts';

export interface RoomStatus {
  exists: boolean;
  players: number;
  phase: Phase | null;
}

/**
 * 一個房間一個 Durable Object：唯一決定遊戲結果的地方。
 * 這個類別只管連線、存檔、鬧鐘；一局的流程在 room/flow.ts，座位規則在 room/seats.ts。
 *
 * 每個進入點（訊息、斷線、計時器、鬧鐘）都是「改狀態 → commit()」，
 * 由 commit 統一推進時間、存檔、廣播、排下一個計時器。
 */
export class GameRoom extends DurableObject<Env> {
  private data: RoomData | null;
  private flow: Flow | null = null;
  private readonly conns = new Map<WebSocket, Conn>();
  private readonly saver: Saver;
  private timer: ReturnType<typeof setTimeout> | null = null;
  /** 已設定的鬧鐘；undefined = 剛重啟，還不知道 */
  private alarmAt: number | null | undefined;
  private roomDirty = false;
  private roomBroadcast = false;
  private lookDirty = false;
  private lookFlushAt: number | null = null;
  private clockDirty = false;
  private snapshotDue = false;
  private wasIdle = true;
  private dbTriedAt = Number.NEGATIVE_INFINITY;
  private failures = 0;
  /** 已寫入儲存。?open=1 可先在記憶體裡開房，第一個人坐上才算存在 */
  private persisted = false;

  constructor(ctx: DurableObjectState, env: Env) {
    super(ctx, env);
    const { kv } = ctx.storage;
    this.saver = new Saver(kv, env.DB, (run, state) => this.saveReport(run, state));
    const saved = kv.get<RoomData>('room');
    // 補上預設值：更新程式後，舊房間的存檔可能少了新欄位
    this.data = saved ? { ...newRoom(saved.code, saved.epoch), ...saved } : null;
    // 部署前就開著的房間，座位上可能還是拿掉的舊角色
    for (const seat of this.data?.seats ?? []) seat.look = parseLook(seat.look) ?? lookFor(seat.rawPid);
    // 0.1.2 以前有 3、2、1 的階段；剛好停在那裡的房間當成還在看菜單
    if ((this.data?.phase as string) === 'countdown') this.data!.phase = 'loading';
    this.persisted = this.data !== null;
    if (!this.data) {
      // 還沒寫入的 ?open=1 草稿碰上重啟：接回連線，仍用同一套房間時鐘
      const code = ctx.id.name;
      const sockets = [...ctx.getWebSockets()];
      if (!code || sockets.length === 0) return;
      this.open(code);
      const now = this.now();
      for (const ws of sockets) {
        const conn = Conn.restore(ws, now);
        if (!conn) continue;
        conn.joinBy = now + SERVER.joinTimeoutMs;
        conn.recount(now);
        this.conns.set(ws, conn);
      }
      this.schedule();
      return;
    }
    const now = this.now();
    for (const ws of ctx.getWebSockets()) {
      const conn = Conn.restore(ws, now);
      if (conn) this.conns.set(ws, conn);
    }
    this.flow = this.newFlow(this.data);
    this.flow.restore(kv.get<string>('game'), now);
    this.markLateSeats();
    this.fixLevel(); // 重新部署後，停在大廳的房間可能選著剛鎖住的關
    this.wasIdle = isIdle(this.data);
    for (const conn of this.conns.values()) {
      const seat = this.seatOf(conn);
      if (seat && !seat.on) conn.presumeQuiet();
      if (seat && this.wasIdle) conn.assume(this.flow.game?.entities() ?? {}, seat.seq);
    }
    this.refreshPresence(now);
    this.schedule();
    // 先問清楚鬧鐘設在什麼時候：大廳每次醒來都重設的話，一次就是一筆寫入
    ctx.blockConcurrencyWhile(async () => {
      this.alarmAt = await ctx.storage.getAlarm();
    });
  }

  /** 伺服器時間：房間建立後經過的毫秒 */
  private now(): number {
    return time.now() - (this.data?.epoch ?? 0);
  }

  // ───────── Worker 呼叫的 RPC ─────────

  /** 用這個代碼開新房；已經有人在用就回傳 false */
  claim(code: string): boolean {
    if (this.data) return false;
    this.open(code);
    this.persisted = true;
    this.commit();
    return true;
  }

  status(): RoomStatus {
    const { data } = this;
    if (!data || !this.persisted) return { exists: false, players: 0, phase: null };
    return { exists: true, players: data.seats.filter((s) => s.on).length, phase: data.phase };
  }

  private open(code: string): void {
    this.data = newRoom(code, time.now());
    this.flow = this.newFlow(this.data);
    this.roomDirty = true;
    log('info', 'room-opened');
  }

  /** 草稿還沒人坐上：丟掉記憶體狀態，不留儲存與鬧鐘 */
  private discardDraft(): void {
    if (this.persisted) return;
    this.data = null;
    this.flow = null;
    this.roomDirty = false;
    this.roomBroadcast = false;
    this.lookDirty = false;
    this.lookFlushAt = null;
    clearTimeout(this.timer);
    this.timer = null;
  }

  // ───────── 連線進出 ─────────

  override async fetch(request: Request): Promise<Response> {
    if (!this.data && request.headers.get('x-try-open') === '1') {
      return new Response(null, { status: 404 });
    }
    const url = new URL(request.url);
    // 邀請連結：房間閒置關掉後，用同一個代碼重新打開。先在記憶體裡開房，第一個人坐上才寫入
    if (!this.data && url.searchParams.get('open') === '1') {
      this.open(url.pathname.split('/').pop() ?? this.ctx.id.name ?? '');
    }

    const { 0: client, 1: server } = new WebSocketPair();
    this.ctx.acceptWebSocket(server);
    const conn = new Conn(server, this.now());
    const headers: Record<string, string> = {};
    if (!this.data) {
      headers[MISSING_HEADER] = '1';
      conn.close('not-found');
    } else if (this.conns.size >= SERVER.maxSockets) conn.close('full');
    else {
      conn.remember();
      this.conns.set(server, conn);
      if (this.persisted) this.commit();
      else this.schedule();
    }
    return new Response(null, { status: 101, webSocket: client, headers });
  }

  override async webSocketMessage(ws: WebSocket, raw: string | ArrayBuffer): Promise<void> {
    const conn = this.conns.get(ws);
    if (!conn || !this.data) return;
    const now = this.now();
    conn.heard(now);
    const verdict = conn.spend(now);
    if (verdict === 'abuse') this.drop(conn, 'rate-limit');
    else if (verdict === 'ok') await this.receive(conn, raw);
    this.commit();
  }

  private async receive(conn: Conn, raw: string | ArrayBuffer): Promise<void> {
    if (conn.joining) {
      if (typeof raw === 'string' && conn.queue.length < NET.maxMessagesPerSecond) conn.queue.push(raw);
      return;
    }
    const msg = parseClientMsg(raw);
    if (!msg) {
      const huge = typeof raw !== 'string' || raw.length > SERVER.hugeMessage;
      if (conn.strike() || huge) this.discard(conn, 4400, 'bad-message');
      return;
    }
    const seat = this.seatOf(conn);
    if (seat && msg.t !== 'join') this.handle(conn, seat, msg);
    else if (!seat && msg.t === 'join') await this.join(conn, msg);
    else if (conn.strike() || !seat) this.discard(conn, 4400, 'bad-message');
  }

  override async webSocketClose(ws: WebSocket): Promise<void> {
    this.lost(ws);
  }

  override async webSocketError(ws: WebSocket): Promise<void> {
    this.lost(ws);
  }

  private lost(ws: WebSocket): void {
    const conn = this.conns.get(ws);
    this.conns.delete(ws);
    conn?.hangUp(1000, '');
    this.commit();
  }

  /** 告訴對方原因並結束連線 */
  private drop(conn: Conn, code: Parameters<Conn['close']>[0]): void {
    this.conns.delete(conn.ws);
    conn.forget();
    conn.close(code);
    if (!this.persisted) this.commit();
  }

  private discard(conn: Conn, code: number, reason: string): void {
    this.conns.delete(conn.ws);
    conn.forget();
    conn.hangUp(code, reason);
    if (!this.persisted) this.commit();
  }

  private connOf(seat: number): Conn | undefined {
    for (const conn of this.conns.values()) if (conn.seat === seat) return conn;
    return undefined;
  }

  private seatOf(conn: Conn): SeatData | undefined {
    return conn.seat < 0 ? undefined : this.data?.seats.find((s) => s.i === conn.seat);
  }

  // ───────── 進房 ─────────

  private async join(conn: Conn, msg: JoinMsg): Promise<void> {
    if (msg.v !== NET.protocolVersion) return this.drop(conn, 'version');
    conn.joining = true;
    const keyHash = await sha256(msg.key);
    const known = this.data?.seats.find((s) => s.rawPid === msg.pid && s.keyHash === keyHash);
    // 剛斷線又回來的人已經驗過了，不必再問資料庫，重連才夠快
    const member =
      known && this.data?.progress[known.pid]
        ? { status: 'ok' as const, id: known.pid, since: 0 }
        : await this.identify(msg.pid, keyHash);
    conn.joining = false;

    // 等資料庫的期間，對方可能已經斷線，房間也可能關了
    if (!this.conns.has(conn.ws)) return;
    if (member.status === 'denied') return this.drop(conn, 'auth');
    const { data, flow } = this;
    if (!data || !flow) return;
    const now = this.now();
    const pid = member.status === 'ok' ? member.id : msg.pid;
    if (data.kicked.includes(pid) || data.kicked.includes(msg.pid)) return this.drop(conn, 'kicked');

    const choice = takeSeat(
      data,
      {
        pid,
        rawPid: msg.pid,
        keyHash,
        proven: member.status === 'ok',
        since: member.status === 'ok' ? member.since : null,
        name: msg.name,
        look: msg.look,
        token: msg.seat,
      },
      now,
      (i) => this.connOf(i) !== undefined,
    );
    if ('error' in choice) return this.drop(conn, choice.error === 'full' ? 'full' : 'auth');

    const { seat } = choice;
    const old = this.connOf(seat.i);
    // 直接斷線、不說原因：他的網頁會自己重連，坐到新的位子
    if (old && choice.moved) this.discard(old, 4000, 'moved');
    else if (old) this.drop(old, 'replaced');
    conn.seat = seat.i;
    conn.heard(now);
    conn.remember();
    this.markLate(seat);
    this.roomDirty = true;
    this.refreshPresence(now);
    flow.enter(seat);
    this.fixLevel();
    conn.send({
      t: 'welcome',
      me: seat.i,
      seat: seat.token,
      now,
      room: roomView(data),
      clock: data.clock,
    });
    this.snapshotTo(conn, now);
    for (const raw of conn.queue.splice(0)) await this.receive(conn, raw);
  }

  /** 驗身分並載入進度。資料庫連不上也讓人進來玩：寫紀錄時還會再核對一次密鑰 */
  private async identify(id: string, keyHash: string) {
    try {
      const { check, progress } = await withTimeout(
        loadMember(this.env.DB, { id, keyHash }),
        SERVER.dbTimeoutMs,
      );
      if (check.status === 'denied') return check;
      const pid = check.status === 'ok' ? check.id : id;
      this.learn(pid, progress);
      // 進房時 D1 逾時會先用客戶端自稱的 ID 入座；恢復後若已合併，要改成合併後的 ID
      if (check.status === 'ok') this.adopt(id, pid);
      return check;
    } catch (err) {
      this.dbTriedAt = this.now();
      log('warn', 'identify-failed', { message: errorText(err) });
      return { status: 'unknown' as const };
    }
  }

  /** 併入已知的進度，取較好的：這個房間剛打完的關可能還沒寫進資料庫 */
  private learn(pid: string, found: Progress): void {
    if (!this.data) return;
    this.data.progress[pid] ??= { stars: {}, fails: {} };
    const mine = this.data.progress[pid];
    for (const key of ['stars', 'fails'] as const) {
      for (const [level, n] of Object.entries(found[key])) {
        mine[key][level] = Math.max(mine[key][level] ?? 0, n);
      }
    }
    this.roomDirty = true;
  }

  /**
   * 把還停在舊訪客 ID 的座位改成合併後的 ID。
   * 不改的話 progress 寫在新 ID 底下，retryProgress 會以為還沒載入而一直重查。
   */
  private adopt(rawPid: string, pid: string): void {
    const { data } = this;
    if (!data || rawPid === pid) return;
    const stale = data.progress[rawPid];
    if (stale) {
      this.learn(pid, stale);
      delete data.progress[rawPid];
    }
    for (const seat of data.seats) {
      if (seat.pid !== rawPid && seat.rawPid !== rawPid) continue;
      const other = data.seats.find((s) => s !== seat && s.pid === pid);
      if (other) {
        // 合併後的身分已經在房間裡：這條是同一個人多出來的座位
        const conn = this.connOf(seat.i);
        // 另一個座位還連著：這條是重複分頁。那邊已離線：讓網頁自己重連回去
        if (conn) {
          if (other.on) this.drop(conn, 'replaced');
          else this.discard(conn, 4000, 'moved');
        }
        if (data.phase === 'lobby' || data.phase === 'result') this.removeSeat(seat);
        else seat.left = true;
        this.roomDirty = true;
        continue;
      }
      const before = seat.pid;
      seat.pid = pid;
      if (data.run) {
        for (const starter of data.run.starters) {
          // 座位可能已被別人接手：只改原本就是這個人的開局紀錄
          if (starter.seat === seat.i && starter.pid === before) starter.pid = pid;
        }
      }
      this.roomDirty = true;
    }
  }

  /** 進房時資料庫連不上的人，過一陣子再補載入進度 */
  private retryProgress(now: number): void {
    const missing = this.data?.seats.find((s) => s.on && !this.data?.progress[s.pid]);
    if (!missing || now - this.dbTriedAt < SERVER.dbRetryMs) return;
    this.dbTriedAt = now;
    const { rawPid, keyHash } = missing;
    this.background(
      this.identify(rawPid, keyHash).then((check) => {
        const data = this.data;
        const seat = data?.seats.find((s) => s.rawPid === rawPid && s.keyHash === keyHash);
        const conn = seat ? this.connOf(seat.i) : undefined;
        // 逾時先進來的人，恢復後若密鑰不對或已被踢，要停下來，不能一直重查
        if (conn && check.status === 'denied') this.drop(conn, 'auth');
        else if (
          conn &&
          check.status === 'ok' &&
          data &&
          (data.kicked.includes(check.id) || data.kicked.includes(rawPid))
        ) {
          this.drop(conn, 'kicked');
        }
        this.commit();
      }),
    );
  }

  // ───────── 訊息 ─────────

  private handle(conn: Conn, seat: SeatData, msg: Exclude<ClientMsg, JoinMsg>): void {
    const { data, flow } = this;
    if (!data || !flow) return;
    const now = this.now();
    const isHost = hostOf(data) === seat.i;
    const lobby = data.phase === 'lobby';
    const playing = inRun(data, seat);
    switch (msg.t) {
      case 'mv':
      case 'it':
      case 'ac':
      case 'drop':
      case 'seat':
      case 'lead': {
        if (!playing) break;
        const note = flow.intent(seat, msg, now);
        if (note) conn.note(note);
        break;
      }
      case 'ping':
        conn.ack(msg.k);
        conn.send({ t: 'pong', c: msg.c, now });
        this.retryProgress(now);
        break;
      case 'away':
        conn.awaySince = msg.on ? (conn.awaySince ?? now) : null;
        conn.remember();
        break;
      case 'sync':
        conn.resync();
        break;
      case 'emote':
        if (!playing || now - conn.emoteAt < SERVER.emoteMs) break;
        conn.emoteAt = now;
        this.broadcast({ t: 'emote', seat: seat.i, id: msg.id });
        break;
      case 'look': {
        const look = msg.look ?? seat.look;
        if (seat.name === msg.name && seat.look.who === look.who) break;
        seat.name = msg.name;
        seat.look = look;
        this.roomBroadcast = true;
        if (lobby) {
          this.lookDirty = true;
          this.lookFlushAt ??= now + SERVER.lookSaveMs;
        } else {
          this.roomDirty = true;
        }
        break;
      }
      case 'ready':
        if (!lobby || seat.ready === msg.on) break;
        seat.ready = msg.on;
        this.roomDirty = true;
        break;
      case 'loaded':
        if (seat.loaded) break;
        seat.loaded = true;
        this.roomDirty = true;
        break;
      case 'pause':
        if (playing) flow.pause(seat, msg.on);
        break;
      case 'skip':
        if (playing) flow.skipWait();
        break;
      case 'pick':
        if (!isHost || !lobby || data.level === msg.level || !unlockedLevels(data).includes(msg.level)) break;
        data.level = msg.level;
        this.roomDirty = true;
        break;
      case 'start':
        if (isHost && lobby && unlockedLevels(data).includes(data.level)) flow.start(now);
        break;
      case 'again':
        if (!isHost || data.phase !== 'result') break;
        if (!isSoon(data.level)) flow.start(now);
        else {
          // 玩到一半剛好重新部署、這關被鎖起來：回去選別關
          flow.toLobby(now);
          this.fixLevel();
        }
        break;
      case 'next': {
        // 結算「下一關」：換關＋開始在伺服器一次完成。run 對不上這次結算就不動，
        // 連點、兩個人同時按、斷線重連補送同一則，都只能前進一關（問題 63）
        if (!isHost || data.phase !== 'result' || data.result?.run !== msg.run) break;
        const next = nextAfter(data.result.level);
        if (!next || !unlockedLevels(data).includes(next)) break;
        const before = data.level;
        data.level = next;
        if (!flow.start(now)) data.level = before;
        break;
      }
      case 'quit':
        // 暫停時場上每個人都能帶大家回選關（問題 64）；playing 是本局成員，
        // 還沒進場等待的人不在裡面。沒暫停、載入、結算仍只有房主能結束這一關
        if (playing && !lobby && (isHost || data.pause)) flow.toLobby(now);
        break;
      case 'kick':
        if (isHost && playing && msg.seat !== seat.i) this.kick(msg.seat);
        break;
      case 'leave':
        this.discard(conn, 1000, 'leave');
        // 關卡中先留著角色（手上的東西會自動放下），回大廳才清掉座位
        if (lobby) this.removeSeat(seat);
        else seat.left = true;
        this.roomDirty = true;
        break;
    }
  }

  /** 舊房間可能還沒有 late；依開局名單補上，重啟後中途加入的人仍在等待 */
  private markLateSeats(): void {
    const { data } = this;
    if (!data?.run || isIdle(data)) return;
    for (const seat of data.seats) {
      seat.late ??= !starterOf(data, seat);
    }
  }

  /** 開局後才進來的人先等下一關；本局成員（含斷線重連、清掉儲存空間接回）隨時可以回來 */
  private markLate(seat: SeatData): void {
    const { data } = this;
    if (!data) return;
    if (!data.run || isIdle(data)) {
      seat.late = false;
      return;
    }
    seat.late = !starterOf(data, seat);
  }

  private kick(i: number): void {
    const seat = this.data?.seats.find((s) => s.i === i);
    if (!seat || !this.data) return;
    const conn = this.connOf(i);
    if (conn) this.drop(conn, 'kicked');
    this.data.kicked.push(seat.pid);
    if (seat.rawPid !== seat.pid) this.data.kicked.push(seat.rawPid);
    this.flow?.catchUp(this.now());
    this.flow?.remove(seat);
    this.removeSeat(seat);
  }

  private removeSeat(seat: SeatData): void {
    if (!this.data) return;
    this.data.seats = this.data.seats.filter((s) => s !== seat);
    this.fixLevel();
    this.roomDirty = true;
  }

  /** 解鎖那一關的人走了，或那一關被鎖住：退回同一個場地裡大家還能選的最後一關 */
  private fixLevel(): void {
    const { data } = this;
    if (data?.phase !== 'lobby') return;
    const open = unlockedLevels(data);
    if (open.includes(data.level)) return;
    const venue = levelById(data.level)?.venue;
    data.level = open.filter((id) => levelById(id)?.venue === venue).at(-1) ?? open[0]!;
  }

  // ───────── 時間 ─────────

  /** 重新計算誰在線上；有變化就通知流程 */
  private refreshPresence(now: number): void {
    const { data, flow } = this;
    if (!data || !flow) return;
    const idle = isIdle(data);
    const limit = idle ? SERVER.silence.idle : SERVER.silence.busy;
    if (idle !== this.wasIdle) for (const conn of this.conns.values()) conn.recount(now);
    this.wasIdle = idle;
    for (const conn of [...this.conns.values()]) {
      if (conn.seat < 0 && now >= conn.joinBy && !conn.joining) this.drop(conn, 'bad-message');
      else if (conn.dead(now, limit)) this.discard(conn, 4408, 'silent');
    }
    for (const seat of data.seats) {
      const on = !seat.left && (this.connOf(seat.i)?.present(now, limit) ?? false);
      if (on === seat.on) continue;
      flow.catchUp(now); // 到這一刻為止還算舊狀態
      seat.on = on;
      seat.offSince = on ? null : now;
      flow.presence(seat);
      this.roomDirty = true;
    }
    data.idleSince = data.seats.some((s) => s.on) ? null : (data.idleSince ?? now);
  }

  /** 每次改完狀態都走這裡：推進 → 存檔 → 廣播 → 排下一次 */
  private commit(): void {
    const { data, flow } = this;
    if (!data || !flow) return;
    // 草稿還沒人坐上：先踢掉逾時連線，再決定丟掉或繼續等，不寫入、不設鬧鐘
    if (!this.persisted && data.seats.length === 0) {
      this.refreshPresence(this.now());
      if (!this.data) return;
      if (this.conns.size === 0) this.discardDraft();
      else this.schedule();
      return;
    }
    this.persisted = true;
    const now = this.now();
    this.refreshPresence(now);
    flow.advance(now);
    if (this.roomDirty || (this.lookDirty && this.lookFlushAt !== null && now >= this.lookFlushAt)) {
      this.fixLevel();
      this.ctx.storage.kv.put('room', data);
      if (this.roomDirty) this.roomBroadcast = true;
      this.roomDirty = false;
      this.lookDirty = false;
      this.lookFlushAt = null;
    }
    if (this.roomBroadcast) {
      this.broadcast({ t: 'room', room: roomView(data) });
      this.roomBroadcast = false;
    }
    if (this.clockDirty) {
      this.broadcast({ t: 'clock', clock: data.clock });
      this.clockDirty = false;
    }
    // 遊戲跑著的時候由 flow 決定何時廣播；停著時有變化就立刻送
    if (this.snapshotDue || !data.clock.run) this.snapshotAll(now);
    this.schedule();
    this.setAlarm();
  }

  /** 計時器只在有期限時存在；大廳與結算畫面沒有計時器，房間才能休眠省錢 */
  private schedule(): void {
    clearTimeout(this.timer);
    this.timer = null;
    const { data } = this;
    if (!data) return;
    const idle = isIdle(data);
    let at = this.flow?.deadline() ?? Number.POSITIVE_INFINITY;
    if (this.lookFlushAt !== null) at = Math.min(at, this.lookFlushAt);
    for (const conn of this.conns.values()) {
      if (conn.seat < 0) at = Math.min(at, conn.joinBy);
      else if (this.seatOf(conn)?.on) {
        if (conn.awaySince !== null) at = Math.min(at, conn.awaySince + NET.awayGraceMs);
        // 大廳裡沒聲音的人，等下一則訊息進來時順便檢查就好
        if (!idle) at = Math.min(at, conn.silentAt(SERVER.silence.busy));
      }
    }
    if (at === Number.POSITIVE_INFINITY) return;
    this.timer = setTimeout(() => this.wake(), Math.max(1, Math.ceil(at - this.now())));
  }

  private wake(): void {
    try {
      this.commit();
      this.failures = 0;
    } catch (err) {
      // 遊戲邏輯出錯不能讓整個房間卡死：先重試，還是不行就回大廳
      log('error', 'tick-failed', { message: errorText(err), phase: this.data?.phase });
      if (++this.failures >= 3) {
        this.failures = 0;
        this.flow?.toLobby(this.now());
      }
      this.timer = setTimeout(() => this.wake(), 100);
    }
  }

  // ───────── 鬧鐘（每個 Durable Object 只有一個） ─────────

  /**
   * 記憶體裡的計時器會隨重啟消失，鬧鐘不會。用它保證三件事一定會發生：
   * 重試寫入紀錄、結束沒人回來的關卡、關閉閒置的房間。平常也留一個最晚的當保險。
   */
  private nextAlarm(data: RoomData): number {
    const at = [time.now() + NET.roomIdleMs];
    if (data.idleSince !== null && !this.expired(data)) at.push(data.epoch + data.idleSince + NET.roomIdleMs);
    // 沒有人在的房間會休眠，靠這個醒來結束關卡：有人按了暫停就等久一點（flow.updatePause）
    if (data.emptySince !== null) {
      const end =
        data.pausedAt === null ? data.emptySince + NET.emptyPauseMs : data.pausedAt + NET.userPauseMs;
      at.push(data.epoch + end + 1000);
    }
    const save = this.saver.nextAt();
    if (save !== null) at.push(save);
    return Math.min(...at);
  }

  private setAlarm(): void {
    const { data } = this;
    if (!data || !this.persisted) return;
    const want = this.nextAlarm(data);
    // 已經有更早的就不動：它響的時候會重新計算，不必每次都寫入
    if (this.alarmAt !== undefined && this.alarmAt !== null && this.alarmAt <= want) return;
    this.alarmAt = want;
    this.background(this.ctx.storage.setAlarm(want));
  }

  private expired(data: RoomData): boolean {
    return data.idleSince !== null && this.now() - data.idleSince >= NET.roomIdleMs;
  }

  override async alarm(): Promise<void> {
    this.alarmAt = null;
    try {
      if (this.data) this.refreshPresence(this.now());
      await this.saver.retryDue();
      if (this.data && this.expired(this.data) && this.saver.empty) await this.shutDown();
      this.commit();
    } catch (err) {
      // 平台只會自動重試幾次，自己排下一次才不會漏
      log('error', 'alarm-failed', { message: errorText(err) });
      this.alarmAt = time.now() + 30_000;
      await this.ctx.storage.setAlarm(this.alarmAt);
    }
  }

  /** 閒置太久：清空，代碼可以回收 */
  private async shutDown(): Promise<void> {
    for (const conn of [...this.conns.values()]) this.drop(conn, 'closed');
    clearTimeout(this.timer);
    this.data = null;
    this.flow = null;
    this.persisted = false;
    await this.ctx.storage.deleteAll();
    log('info', 'room-closed');
  }

  // ───────── 廣播 ─────────

  private broadcast(msg: ServerMsg): void {
    const text = JSON.stringify(msg);
    for (const conn of this.conns.values()) if (conn.seat >= 0) conn.sendText(text);
  }

  private snapshotAll(now: number): void {
    this.snapshotDue = false;
    const game = this.flow?.game;
    const events = game?.takeEvents() ?? [];
    const entities = game?.entities() ?? {};
    for (const conn of this.conns.values()) {
      const seat = this.seatOf(conn);
      if (seat) conn.snapshot(game?.tick ?? 0, seat.seq, entities, events, now, this.data!.clock.run);
    }
  }

  /** 剛進房的人不等下一次廣播。第一個快照的 a 告訴客戶端序號要從哪裡接下去 */
  private snapshotTo(conn: Conn, now: number): void {
    const seat = this.seatOf(conn);
    const game = this.flow?.game;
    if (seat) conn.snapshot(game?.tick ?? 0, seat.seq, game?.entities() ?? {}, [], now, false);
  }

  // ───────── 流程的通知 ─────────

  private newFlow(data: RoomData): Flow {
    return new Flow(data, {
      changed: () => {
        this.roomDirty = true;
      },
      clockChanged: () => {
        this.clockDirty = true;
      },
      resync: () => {
        for (const conn of this.conns.values()) conn.resync();
      },
      snapshot: () => {
        this.snapshotDue = true;
      },
      save: () => this.saveGame(data),
      finished: (run, summary, ticks) => this.finished(data, run, summary, ticks),
    });
  }

  private saveGame(data: RoomData): void {
    const { kv } = this.ctx.storage;
    const game = this.flow?.game;
    // 兩筆寫入之間沒有 await，會一起成功或一起失敗
    if (game) kv.put('game', JSON.stringify(game.save()));
    else kv.delete('game');
    kv.put('room', data);
    this.flow?.saved();
  }

  private finished(data: RoomData, run: RunData, summary: GameSummary, ticks: number): void {
    this.snapshotAll(this.now()); // 最後一刻的事件要在換到結算畫面之前送到
    data.result = {
      run: run.id,
      level: data.level,
      crew: run.crew,
      ...summary,
      save: 'saving',
      best: {},
    };
    // 有參加 = 開始時在場，而且結束時連著或連線夠久。最後一刻斷線的人不會失去紀錄
    const played = run.starters.filter(
      (s) => this.flow?.isOn(s.seat, s.pid) || s.ticks >= ticks * RULES.recordMinRatio,
    );
    for (const { pid } of played) {
      data.progress[pid] ??= { stars: {}, fails: {} };
      const { stars, fails } = data.progress[pid];
      stars[data.level] = Math.max(stars[data.level] ?? 0, summary.stars);
      if (summary.stars === 0) fails[data.level] = (fails[data.level] ?? 0) + 1;
    }
    const record: RunRecord = {
      id: run.id,
      level: data.level,
      crew: run.crew,
      score: { stars: summary.stars, score: summary.score },
      endedAt: time.now(),
      players: played.map((s) => ({
        seat: s.seat,
        pid: s.pid,
        keyHash: s.keyHash,
        mates: run.starters.filter((o) => o !== s).map((o) => ({ id: o.pid, name: o.name })),
      })),
    };
    // 不記局的編號：它能對到資料庫裡的玩家
    log('info', 'level-finished', {
      level: data.level,
      crew: run.crew,
      stars: summary.stars,
      score: summary.score,
    });
    this.background(this.saver.add(record).then(() => this.commit()));
  }

  /** 紀錄有進展：更新結算畫面。那時房間可能已經在玩下一局了 */
  private saveReport(record: RunRecord, state: SaveState): void {
    const result = this.data?.result;
    if (!this.data || result?.run !== record.id) return;
    result.save = state;
    result.best = {};
    for (const p of record.players) {
      const same = this.data.seats.some((s) => s.i === p.seat && s.pid === p.pid);
      if (p.registered && same) {
        result.best[p.seat] = { better: isBetter(record.score, p.old ?? null), old: p.old ?? null };
      }
    }
    this.roomDirty = true;
    this.commit();
  }

  private background(work: Promise<unknown>): void {
    this.ctx.waitUntil(
      work.catch((err: unknown) => log('error', 'background-failed', { message: errorText(err) })),
    );
  }
}
