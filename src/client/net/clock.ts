import { TICK_MS } from '../../shared/config.ts';
import type { ClockInfo } from '../../shared/protocol.ts';

/** 保留多久的樣本。手機時鐘的漂移約百萬分之幾十，半分鐘內不到 2 ms，可以忽略 */
const WINDOW_MS = 30_000;
/** 追趕速度：最多快或慢 10%，畫面上看不出來 */
const SLEW = 0.1;
const RTT_SAMPLES = 5;
/** 差這麼多就不是抖動而是時鐘壞了（休眠後 performance.now 停住），直接改 */
const HARD_MS = 500;

interface Sample {
  at: number;
  lo: number;
  hi: number;
}

/**
 * 估計伺服器時間。
 *
 * 每次 ping/pong 都給出一個一定成立的範圍：伺服器蓋時間戳的瞬間，落在本機送出與收到之間，
 * 所以 offset ∈ [now − 收到, now − 送出]，寬度就是 RTT。取視窗內所有範圍的交集再取中點：
 * 低 RTT 的樣本範圍最窄，自然決定結果；上行最快和下行最快不必發生在同一次 ping，
 * 抖動大時比「只挑 RTT 最低的一次」更準。
 */
export class ServerClock {
  /** 目前採用的差值；向 target 慢慢靠攏 */
  private offset = 0;
  private target = 0;
  private synced = false;
  private readAt = 0;
  private samples: Sample[] = [];
  private rtts: number[] = [];
  private middle = 0;
  private dev = 0;

  get ready(): boolean {
    return this.synced;
  }
  get rtt(): number {
    return this.middle;
  }
  get jitter(): number {
    return this.dev;
  }

  /** instant = 現在沒有東西跟著 tick 動（大廳、暫停），直接對準不會被看見。回傳是否硬跳 */
  sample(sent: number, received: number, serverTime: number, instant: boolean): boolean {
    // 取最近幾次的中位數而不是平均：卡住一次會量到好幾秒，平均要很久才降得回來，
    // 而預測「意圖多久會到」需要的是平常的延遲
    this.rtts = [...this.rtts, Math.max(0, received - sent)].slice(-RTT_SAMPLES);
    this.middle = [...this.rtts].sort((a, b) => a - b)[this.rtts.length >> 1]!;
    this.dev = this.rtts.reduce((sum, v) => sum + Math.abs(v - this.middle), 0) / this.rtts.length;

    const next: Sample = { at: received, lo: serverTime - received, hi: serverTime - sent };
    this.samples = this.samples.filter((s) => received - s.at <= WINDOW_MS);
    this.samples.push(next);
    let lo = Number.NEGATIVE_INFINITY;
    let hi = Number.POSITIVE_INFINITY;
    for (const s of this.samples) {
      lo = Math.max(lo, s.lo);
      hi = Math.min(hi, s.hi);
    }
    // 沒有交集＝其中一邊的時鐘跳過了，舊樣本全部作廢（毫秒取整會差 1，所以留一點餘地）
    if (lo > hi + 2) {
      this.samples = [next];
      ({ lo, hi } = next);
    }

    this.serverNow(received);
    this.target = (lo + hi) / 2;
    const error = Math.abs(this.target - this.offset);
    if (this.synced && !instant && error <= HARD_MS) return false;
    this.synced = true;
    this.offset = this.target;
    return error > 0;
  }

  /** 從背景回來或換網路：舊樣本可能是休眠前的，不再採信 */
  forget(): void {
    this.samples = [];
  }

  serverNow(now: number): number {
    const step = Math.max(0, now - this.readAt) * SLEW;
    this.readAt = now;
    const error = this.target - this.offset;
    this.offset += Math.min(Math.max(error, -step), step);
    return now + this.offset;
  }
}

/** 倒退不超過這麼多 tick 時，寧可停著等 */
const HOLD_TICKS = 10;

export const tickOf = (c: ClockInfo, serverNow: number): number =>
  c.run ? c.k + Math.max(0, serverNow - c.at) / TICK_MS : c.k;

/** 伺服器時間 → tick。進行中只會前進；暫停時停在伺服器說的那一格。 */
export class TickClock {
  private info: ClockInfo | null = null;
  private last = 0;

  get running(): boolean {
    return this.info?.run ?? false;
  }

  /** 回傳 true 表示 tick 被重設（換局、暫停、繼續），畫面要自己銜接 */
  set(info: ClockInfo, serverNow: number): boolean {
    const going = this.running && info.run;
    this.info = info;
    // 伺服器重新對時差一點點：原地等它追上，不倒退。差很多代表它從較早的存檔接著跑，就照它的
    if (going && this.last - tickOf(info, serverNow) <= HOLD_TICKS) return false;
    this.last = info.k;
    return true;
  }

  /** 伺服器時間被硬跳後，允許 tick 倒退一次，不然會卡在原地等 */
  rebase(): void {
    this.last = this.info?.k ?? 0;
  }

  at(serverNow: number): number {
    const c = this.info;
    if (!c) return 0;
    if (c.run) this.last = Math.max(this.last, tickOf(c, serverNow));
    return this.last;
  }
}
