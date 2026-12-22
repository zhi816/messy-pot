import { NET, Q, TICK_MS } from '../../shared/config.ts';
import { type Motion, poseAt, settle } from '../../shared/motion.ts';
import type { ChefPose } from '../contract.ts';
import { Glide } from './glide.ts';

/** 把某個 tick 的位置寫進重複使用的物件，每個畫格不必產生新的 */
export function writePose(out: ChefPose, m: Motion, tick: number): void {
  const pose = poseAt(m, tick);
  out.x = pose.x / Q;
  out.y = pose.y / Q;
  out.moving = pose.moving;
  // 停下來又沒有指定面向時，維持最後走的方向
  if (pose.dx !== 0 || pose.dy !== 0) {
    out.dx = pose.dx;
    out.dy = pose.dy;
  }
}

export const blankPose = (seat: number): ChefPose => ({ seat, x: 0, y: 0, dx: 0, dy: 1, moving: false });

/**
 * 別人要慢多少 tick 顯示。
 *
 * 為什麼別人要慢一點：伺服器說「他在 k 開始走這條路」時，消息到我這裡已經過了下行延遲，
 * 若照現在的 tick 畫，他會先繼續走舊路、再被拉到新路上。慢一個「快照的年紀」就能在該轉彎時才轉彎，
 * 而且和手上的東西、工作站的變化（同一批快照）對得起來。
 * 為什麼只到 300 ms：剩下的誤差來自對方自己的上行延遲，再慢也補不完，只會讓整間廚房看起來遲鈍；
 * 那部分交給 Glide。自己的角色不慢，因為是本機預測。
 * 卡住時不會凍結：路徑是已知的，照樣走到底。
 */
export class RemoteDelay {
  private mean: number = NET.interpMs / TICK_MS;
  private dev = 0;
  private ticks: number = NET.interpMs / TICK_MS;
  private readAt = 0;

  /** 收到快照時，它已經過了幾個 tick */
  measure(age: number): void {
    const a = Math.max(0, age);
    this.dev += (Math.abs(a - this.mean) - this.dev) / 8;
    this.mean += (a - this.mean) / 8;
  }

  /** 緩衝本身也慢慢變，不然所有人會同時頓一下。暫停時縮到 0，大家停在暫停的那一刻 */
  update(now: number, running: boolean): number {
    const step = Math.min(250, Math.max(0, now - this.readAt)) / TICK_MS;
    this.readAt = now;
    const wanted = Math.min(Math.max((this.mean + 2 * this.dev) * TICK_MS, NET.interpMs), NET.interpMaxMs);
    const error = (running ? wanted / TICK_MS : 0) - this.ticks;
    const limit = running ? step * 0.1 : step;
    this.ticks += Math.min(Math.max(error, -limit), limit);
    return this.ticks;
  }
}

/** 這麼久沒畫過（切到背景、鎖螢幕）就直接出現在正確位置，不從舊位置滑過來 */
const STALE_MS = 1000;

/** 別人的角色：依伺服器給的路徑推算，換路時銜接 */
export class RemoteChef {
  readonly pose: ChefPose;
  private m: Motion;
  /** 還沒到顯示時間的新路徑 */
  private next: { at: number; m: Motion }[] = [];
  private readonly glide = new Glide();
  private drawnAt = Number.NEGATIVE_INFINITY;

  constructor(seat: number, m: Motion) {
    this.pose = blankPose(seat);
    this.m = m;
  }

  /** k = 這個狀態所屬的快照 tick */
  push(m: Motion, k: number): void {
    this.next.push({ at: m.w ? Math.min(m.w.k, k) : k, m });
  }

  /** tick 被重設時（換局、暫停、重連）：排隊的路徑立刻生效，從上一個畫格的位置銜接過去 */
  rebase(tick: number, now: number): void {
    const last = this.next.at(-1);
    this.next = [];
    this.adopt(last?.m ?? this.m, tick, now, now - this.drawnAt < STALE_MS);
  }

  sample(tick: number, now: number): ChefPose {
    let due: Motion | null = null;
    while (this.next.length > 0 && this.next[0]!.at <= tick) due = this.next.shift()!.m;
    const seen = now - this.drawnAt < STALE_MS;
    this.draw(tick, now);
    if (due) this.adopt(due, tick, now, seen);
    return this.pose;
  }

  /** 換成新的路徑，畫面從目前畫出來的位置滑過去 */
  private adopt(m: Motion, tick: number, now: number, seen: boolean): void {
    const { x, y } = this.pose;
    this.m = m;
    this.glide.stop();
    this.draw(tick, now);
    if (seen) this.glide.start(x - this.pose.x, y - this.pose.y, now);
    this.glide.offset(now, this.pose);
  }

  private draw(tick: number, now: number): void {
    this.drawnAt = now;
    this.m = settle(this.m, tick);
    writePose(this.pose, this.m, tick);
    this.glide.offset(now, this.pose);
  }
}
