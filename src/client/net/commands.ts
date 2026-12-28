import type { LobbyMsg } from '../../shared/protocol.ts';

/** 斷線超過這段時間的房間操作就作廢，回來時情況多半已經不同 */
const EXPIRE_MS = 10_000;

/**
 * 房間操作（準備、選關、開始…）沒有序號，伺服器也不會逐一確認。
 * 連線是有序的，所以「之後送出的心跳有回應」就代表這些操作已經到了；
 * 還沒得到這個保證就斷線的，重連後再送一次。除了踢人，這些操作重做一次結果都一樣，重複送達不會出錯；
 * 「下一關」帶結算的 run，伺服器只認第一次，重送不會再前進一關（問題 63）。
 */
export class CommandLog {
  /** at = 玩家按下的時間；sent = 最近一次送出的時間，還沒送過為 null */
  private unsure: { msg: LobbyMsg; at: number; sent: number | null }[] = [];

  add(msg: LobbyMsg, now: number, sent: boolean): void {
    // 同一種操作只有最後一次算數（準備 → 取消準備）
    this.unsure = [
      ...this.unsure.filter((e) => e.msg.t !== msg.t),
      { msg, at: now, sent: sent ? now : null },
    ];
  }

  /** 在 ping 這個時間送出的心跳有回應了 */
  confirm(ping: number): void {
    if (this.unsure.length > 0) this.unsure = this.unsure.filter((e) => e.sent === null || e.sent >= ping);
  }

  /** 重連後要補送的操作。踢人不補：座位上可能已經換人了，寧可讓房主再按一次 */
  resend(now: number): LobbyMsg[] {
    this.unsure = this.unsure.filter(
      (e) => now - e.at <= EXPIRE_MS && (e.msg.t !== 'kick' || e.sent === null),
    );
    for (const e of this.unsure) e.sent = now;
    return this.unsure.map((e) => e.msg);
  }
}
