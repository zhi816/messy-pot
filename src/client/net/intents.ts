import type { Intent } from '../../shared/protocol.ts';

/** 還沒編號、還沒送出的意圖 */
export type Draft =
  | { t: 'mv'; c: number }
  | { t: 'it'; id: string }
  | { t: 'ac'; on: boolean }
  | { t: 'drop' }
  | { t: 'seat'; gid: number; tid: number }
  | { t: 'lead'; gid: number; on: boolean };

/** 會讓角色改變路線的意圖。drop 也算：伺服器會讓角色走去空檯面 */
export const steers = (d: { t: string }): boolean => d.t !== 'ac' && d.t !== 'seat' && d.t !== 'lead';

/** 排隊上限：離線亂點也不會在重連時一次湧出去，被伺服器當成洗版 */
const MAX_WAITING = 8;

/**
 * 意圖的編號、確認與補送。
 *
 * 伺服器只執行比「已處理序號」大的意圖，所以補送永遠安全；
 * 剛載入網頁時不知道伺服器處理到幾號，要等歡迎後的第一個快照（synced）才能編號。
 */
export class IntentLog {
  private seq = 0;
  /** 已編號、伺服器還沒確認 */
  private sent: { msg: Intent; at: number }[] = [];
  private waiting: Draft[] = [];
  private synced = false;
  private live = false;

  /** 知道該從幾號開始編了 */
  get ready(): boolean {
    return this.synced;
  }
  /** 還有改變路線的意圖在路上：這段期間伺服器說的「我的位置」是舊的 */
  get steering(): boolean {
    return this.live && this.sent.some((e) => steers(e.msg));
  }
  /** 排隊中已經有新的目的地 */
  get redirected(): boolean {
    return this.waiting.some(steers);
  }
  get oldestSentAt(): number | null {
    return this.sent[0]?.at ?? null;
  }

  /** 換了一條連線：在第一個快照之前都先排隊 */
  lost(): void {
    this.synced = false;
    this.live = false;
  }

  clear(): void {
    this.sent = [];
    this.waiting = [];
  }

  /** 排隊。改道會蓋掉還沒送出的舊改道與按鈕狀態（走開就等於放手）；帶位意圖各自保留 */
  hold(d: Draft): void {
    const keep = steers(d)
      ? () => false
      : d.t === 'seat' || d.t === 'lead'
        ? () => true
        : (w: Draft) => w.t !== d.t;
    this.waiting = [...this.waiting.filter(keep), d].slice(-MAX_WAITING);
  }

  number(d: Draft, k: number, now: number): Intent {
    const msg = { ...d, s: ++this.seq, k } as Intent;
    this.sent.push({ msg, at: now });
    return msg;
  }

  /** 快照說伺服器處理到第幾號 */
  ack(a: number): void {
    this.synced = true;
    this.seq = Math.max(this.seq, a);
    this.sent = this.sent.filter((e) => e.msg.s > a);
  }

  /**
   * 要補送的意圖：保留原本的 s 與 k、照原順序；後面還有改道的舊改道不用送，
   * 伺服器同一瞬間收到也只會照最後一個走。
   */
  resend(now: number): Intent[] {
    const last = this.redirected ? undefined : this.sent.filter((e) => steers(e.msg)).at(-1);
    this.sent = this.sent.filter((e) => !steers(e.msg) || e === last);
    for (const e of this.sent) e.at = now;
    return this.sent.map((e) => e.msg);
  }

  /** 這條連線上還沒補送過的意圖；已經補送過就是空的 */
  revive(now: number): Intent[] {
    if (this.live) return [];
    this.live = true;
    return this.resend(now);
  }

  /** 取出排隊中的意圖 */
  release(): Draft[] {
    const out = this.waiting;
    this.waiting = [];
    return out;
  }
}
