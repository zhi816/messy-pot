import { NET } from '../../shared/config.ts';
import { type ClientMsg, FATAL_ERRORS, type JoinMsg, type ServerMsg } from '../../shared/protocol.ts';
import type { LinkState } from '../contract.ts';
import type { Timers } from './env.ts';
import type { Wire, WireFactory } from './wire.ts';

/** 每次連線嘗試最多等多久（打開、收到歡迎各算一次） */
const ATTEMPT_MS = 6000;
/** 連上超過這段時間才算穩定；一連上就斷的情況要繼續退避，不能一直猛敲伺服器 */
const STABLE_MS = 5000;
/** 心跳、燈號、逾時都由同一個節拍檢查 */
const BEAT_MS = 500;
/** 節拍晚這麼多才來：頁面剛從凍結中醒來，這段空白不能算對方沒回應 */
const SLEPT_MS = 3000;
/** 剛連上時多測幾次，時鐘才能盡快對準 */
const WARM_UP_PINGS = 4;
const WARM_UP_MS = 300;
/** 回前景、網路恢復後的快速檢查：等多久沒回應就換一條連線 */
const CHECK_MIN_MS = 1000;
const CHECK_MAX_MS = 2500;
/** 退避等待中若玩家點了畫面，最快多久可以提早再試 */
const NUDGE_MS = 1000;

export interface ConnectionHooks {
  /** 每次連上都重新問，才會帶到最新的名字與座位憑證 */
  hello(): JoinMsg;
  /** 收到的最後一個快照 tick，隨心跳回報 */
  lastTick(): number;
  message(msg: Exclude<ServerMsg, { t: 'pong' }>): void;
  /** 一次往返量測；sent、received 是本機時間 */
  sample(sent: number, received: number, serverTime: number): void;
  /** sent 之前送出的東西，伺服器都收到了 */
  delivered(sent: number): void;
  /** 平常的往返時間（毫秒） */
  rtt(): number;
  /** 正在載入、倒數或遊戲中：心跳要密；大廳與結算畫面不用 */
  busy(): boolean;
  link(state: LinkState): void;
  /** 每個節拍呼叫：silence = 最久還沒回應的心跳已經等了多久 */
  beat(silence: number): void;
  /** 收到看不懂的內容 */
  garbled(): void;
  /** 又一次沒連上；count = 連續第幾次 */
  failed(count: number): void;
}

type Stage = 'idle' | 'dialing' | 'joining' | 'up' | 'waiting' | 'closed';

/**
 * 一條會自己修好的連線：撥號、心跳、偵測殭屍連線、退避重連。
 * 不懂遊戲內容，只負責「現在通不通」。
 */
export class Connection {
  private stage: Stage = 'idle';
  private wire: Wire | null = null;
  /** 每換一條連線就加一，舊連線晚到的回呼一律忽略 */
  private generation = 0;
  private everUp = false;
  private attempt = 0;
  private dialedAt = 0;
  private upAt = 0;
  private heardAt = 0;
  private beatAt = 0;
  /** 已送出、還沒回應的心跳（送出時間） */
  private pings: number[] = [];
  private pingsSent = 0;
  private wasBusy = false;
  private lastPingAt = 0;
  private checkUntil: number | null = null;
  private checkPing = 0;
  private stageTimer: unknown = null;
  private beatTimer: unknown = null;
  private state: LinkState = 'connecting';

  constructor(
    private readonly url: string,
    private readonly dialWire: WireFactory,
    private readonly timers: Timers,
    private readonly hooks: ConnectionHooks,
  ) {}

  get up(): boolean {
    return this.stage === 'up';
  }

  start(): void {
    if (this.stage === 'idle') this.dial();
  }

  /** 沒連上時回傳 false；要不要排隊由呼叫端決定 */
  send(msg: ClientMsg): boolean {
    if (this.stage !== 'up' || !this.wire) return false;
    this.wire.send(JSON.stringify(msg));
    return true;
  }

  close(last?: ClientMsg): void {
    if (last) this.send(last);
    this.hangUp();
    this.stage = 'closed';
    this.setLink('closed');
  }

  // ───────── 撥號 ─────────

  private setLink(state: LinkState): void {
    if (this.state === state) return;
    this.state = state;
    this.hooks.link(state);
  }

  private hangUp(): void {
    this.generation++;
    this.timers.clear(this.stageTimer);
    this.timers.clear(this.beatTimer);
    this.wire?.close();
    this.wire = null;
    this.pings = [];
    this.checkUntil = null;
  }

  private dial(): void {
    this.hangUp();
    this.stage = 'dialing';
    this.dialedAt = this.timers.now();
    this.setLink(this.everUp ? 'reconnecting' : 'connecting');
    const mine = this.generation;
    const current = () => mine === this.generation;
    this.stageTimer = this.timers.set(() => this.lost(), ATTEMPT_MS);
    try {
      this.wire = this.dialWire(this.url, {
        open: () => {
          if (current()) this.opened();
        },
        message: (data) => {
          if (current()) this.heard(data);
        },
        close: () => {
          if (current()) this.lost();
        },
      });
    } catch {
      // 網址或安全性設定有問題時 new WebSocket 會直接丟錯；當作這次沒連上
      this.lost();
    }
  }

  private opened(): void {
    this.stage = 'joining';
    this.timers.clear(this.stageTimer);
    this.stageTimer = this.timers.set(() => this.lost(), ATTEMPT_MS);
    this.dialedAt = this.timers.now();
    this.wire?.send(JSON.stringify(this.hooks.hello()));
  }

  private welcomed(serverTime: number): void {
    this.timers.clear(this.stageTimer);
    const now = this.timers.now();
    this.stage = 'up';
    this.everUp = true;
    this.upAt = now;
    this.beatAt = now;
    this.pingsSent = 0;
    this.hooks.sample(this.dialedAt, now, serverTime);
  }

  private lost(): void {
    if (this.stage === 'closed') return;
    const now = this.timers.now();
    const stable = this.stage === 'up' && now - this.upAt >= STABLE_MS;
    this.hangUp();
    this.stage = 'waiting';
    this.setLink(this.everUp ? 'reconnecting' : 'connecting');
    let wait: number;
    if (stable) {
      // 原本好好的才斷：多半是換網路或一時的狀況，立刻試一次才趕得上 3 秒內回座位。
      // 加一點隨機，伺服器更新時大家才不會同時敲門
      this.attempt = 0;
      wait = this.timers.random() * 100;
    } else {
      const base = NET.backoffMs[Math.min(this.attempt, NET.backoffMs.length - 1)]!;
      wait = base * (1 + (this.timers.random() * 2 - 1) * NET.backoffJitter);
      this.attempt++;
      this.hooks.failed(this.attempt);
    }
    this.stageTimer = this.timers.set(() => this.dial(), wait);
  }

  // ───────── 收訊息 ─────────

  private heard(data: string): void {
    let msg: ServerMsg;
    try {
      msg = JSON.parse(data) as ServerMsg;
    } catch {
      this.hooks.garbled();
      return;
    }
    const now = this.timers.now();
    this.heardAt = now;
    if (msg.t === 'pong') {
      this.ponged(msg.c, now, msg.now);
      return;
    }
    if (msg.t === 'err' && FATAL_ERRORS.has(msg.code)) {
      this.hangUp();
      this.stage = 'closed';
      this.hooks.message(msg);
      this.setLink('closed');
      return;
    }
    if (msg.t === 'welcome') this.welcomed(msg.now);
    this.hooks.message(msg);
    if (this.stage !== 'up') return;
    // 系統說離線但資料還在進來：其實還通
    this.setLink('online');
    if (msg.t === 'welcome') this.beat();
  }

  private ponged(sent: number, now: number, serverTime: number): void {
    this.pings = this.pings.filter((c) => c > sent);
    if (this.checkUntil !== null && sent >= this.checkPing) this.checkUntil = null;
    this.hooks.delivered(sent);
    this.hooks.sample(sent, now, serverTime);
    if (this.stage === 'up') this.setLink('online');
  }

  // ───────── 心跳 ─────────

  private ping(): void {
    // 無條件捨去：在這之後才送出的東西，時間一定不小於 c，才能用 pong 判斷哪些已經送達
    const now = Math.floor(this.timers.now());
    this.lastPingAt = now;
    this.pingsSent++;
    this.pings.push(now);
    this.send({ t: 'ping', c: now, k: this.hooks.lastTick() });
  }

  private beat(): void {
    this.timers.clear(this.beatTimer);
    if (this.stage !== 'up') return;
    const now = this.timers.now();
    if (now - this.beatAt > SLEPT_MS) {
      this.check();
      return;
    }
    this.beatAt = now;

    const busy = this.hooks.busy();
    // 在大廳很久沒對時了，開始前重新多測幾次
    if (busy && !this.wasBusy) this.pingsSent = 0;
    this.wasBusy = busy;
    const often = busy || this.state !== 'online'; // 懷疑斷線時也要勤一點，才能盡快弄清楚
    const every = this.pingsSent < WARM_UP_PINGS ? WARM_UP_MS : often ? NET.pingMs : NET.idlePingMs;
    if (now - this.lastPingAt >= every) this.ping();
    if (this.dead(now)) {
      this.lost();
      return;
    }
    this.hooks.beat(this.pings.length > 0 ? now - this.pings[0]! : 0);
    const soon = this.checkUntil !== null || this.pingsSent < WARM_UP_PINGS;
    this.beatTimer = this.timers.set(() => this.beat(), soon ? WARM_UP_MS : BEAT_MS);
  }

  /**
   * 手機換網路時 socket 常常「看起來還開著」，要自己判定。
   * 心跳沒回但其他資料剛到，代表只是前面塞住，再多等一輪。
   */
  private dead(now: number): boolean {
    const talking = now - this.heardAt < NET.pingMs;
    if (this.checkUntil !== null && now >= this.checkUntil && !talking) return true;
    const limit = NET.missedPongs * NET.pingMs;
    const oldest = this.pings[0];
    return oldest !== undefined && now - oldest >= (talking ? limit * 2 : limit);
  }

  /** 立刻確認連線還活著：回到前景、網路恢復時呼叫 */
  check(): void {
    const now = this.timers.now();
    if (this.stage === 'waiting') {
      this.attempt = 0;
      this.dial();
    } else if (this.stage === 'dialing' || this.stage === 'joining') {
      // 網路恢復前撥出去的連線多半卡在很久以後才重試，重撥比較快
      if (now - this.dialedAt > NUDGE_MS) this.dial();
    } else if (this.stage === 'up') {
      this.ping();
      this.heardAt = Math.min(this.heardAt, now - NET.pingMs);
      this.checkPing = this.lastPingAt;
      this.checkUntil = now + Math.min(Math.max(this.hooks.rtt() * 4, CHECK_MIN_MS), CHECK_MAX_MS);
      this.timers.clear(this.beatTimer);
      this.beatAt = now;
      this.beatTimer = this.timers.set(() => this.beat(), this.checkUntil - now);
    }
  }

  /** 剛送出一個重要的操作：大廳的心跳很疏，補一個才能很快知道有沒有送到 */
  confirm(): void {
    if (this.stage === 'up' && !this.hooks.busy()) this.ping();
  }

  /** 系統說沒有網路：先亮燈，連線留著，因為這個通知不一定準 */
  suspect(): void {
    if (this.stage === 'up') this.setLink('reconnecting');
  }

  /** 玩家在等重連時點了畫面：提早再試，不必等完退避時間 */
  nudge(): void {
    if (this.stage === 'waiting' && this.timers.now() - this.dialedAt > NUDGE_MS) this.dial();
  }
}
