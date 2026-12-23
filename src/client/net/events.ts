import { TICK_MS } from '../../shared/config.ts';
import type { GameEvent } from '../../shared/protocol.ts';

/** 卡住一陣子後一次湧進來時，比這更舊的動畫和音效就不補了 */
const STALE_TICKS = 1500 / TICK_MS;
/** 和結果有關、錯過會看不懂的事件，再舊也要送到 */
const MUST_KEEP: ReadonlySet<string> = new Set(['serve', 'miss', 'rush', 'end']);
const REMEMBER = 64;

const keyOf = (e: GameEvent) => `${e.k}|${e.e}|${e.seat ?? ''}|${e.id ?? ''}|${JSON.stringify(e.x ?? '')}`;

/** 決定哪些事件要交給畫面：太舊的裝飾性事件略過，重連時重複送來的只算一次 */
export class EventGate {
  private seen: string[] = [];

  clear(): void {
    this.seen = [];
  }

  /** 傳入一個快照裡的全部事件。同一個快照內長得一樣的（兩張同菜色的單同時過期）都算數 */
  pass(events: readonly GameEvent[], tick: number): GameEvent[] {
    const before = new Set(this.seen);
    const fresh = events.filter((e) => !before.has(keyOf(e)));
    this.seen = [...this.seen, ...fresh.map(keyOf)].slice(-REMEMBER);
    return fresh.filter((e) => MUST_KEEP.has(e.e) || tick - e.k <= STALE_TICKS);
  }
}
