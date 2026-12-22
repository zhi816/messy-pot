import { NET } from '../../shared/config.ts';

/** 再遠也在這段時間內追上，不然會看到角色一直在滑 */
const MAX_SPAN_MS = 500;

/**
 * 校正時不讓角色瞬移：位置立刻換成正確的，畫面上另外加一段會縮小到 0 的偏移。
 * 遊戲判斷永遠用正確位置，只有眼睛看到的慢慢靠過去。
 */
export class Glide {
  private x = 0;
  private y = 0;
  private from = 0;
  private span = 0;

  /** 差距越大給越多時間，追趕速度才不會越來越誇張 */
  start(x: number, y: number, now: number): void {
    const size = Math.hypot(x, y);
    this.x = x;
    this.y = y;
    this.from = now;
    this.span = Math.min(NET.smoothMs * Math.max(1, size / NET.snapCells), MAX_SPAN_MS);
  }

  stop(): void {
    this.span = 0;
  }

  /** 此刻還剩多少比例的偏移；頭尾速度為 0，看不出開始和結束 */
  private left(now: number): number {
    if (this.span === 0) return 0;
    const u = (now - this.from) / this.span;
    if (u >= 1) {
      this.span = 0;
      return 0;
    }
    return u <= 0 ? 1 : 1 - u * u * (3 - 2 * u);
  }

  offset(now: number, out: { x: number; y: number }): void {
    const k = this.left(now);
    out.x += this.x * k;
    out.y += this.y * k;
  }
}
