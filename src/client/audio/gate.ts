import type { GameEvent } from '../../shared/protocol.ts';
import { type AudioEventContext, type SfxName, sfxFor } from './sfx.ts';

/**
 * 客人進門與說話音效的去重與讓開閘道（ENTRANCE.md §4）。
 * 純邏輯、不碰 Web Audio，方便單元測試直接驗證所有時間窗與重連抑制。
 */

/** 0.5 秒內進來多位客人：只響一次門聲、說話聲最多兩個 */
export const DOOR_DEDUPE_SEC = 0.5;
export const CHATTER_DEDUPE_SEC = 0.5;
/** 警告聲（點名、著火、快燒焦）發生後讓開說話聲的秒數 */
export const WARN_DUCK_SEC = 1.1;
/** 門聲之後一小拍開始說話 */
export const CHATTER_DELAY_SEC = 0.18;
/** 比已見最新 tick 落後這麼多的事件視為重連補發，不補播 */
export const STALE_EVENT_TICKS = 10;

export interface AudioCue {
  name: SfxName;
  delay: number;
  guestId?: number;
}

const WARNING_EVENTS: ReadonlySet<string> = new Set(['call', 'fire', 'warn']);
const DEDUPED_SFX: ReadonlySet<SfxName> = new Set([
  'bread',
  'stock',
  'pick',
  'drink',
  'iceCream',
  'pizzaBox',
  'cookOven',
  'cookFryer',
  'cookedOven',
  'cookedFryer',
  'leave',
]);

function guestIdOf(e: GameEvent): number {
  if (typeof e.x === 'object' && e.x !== null && !Array.isArray(e.x)) {
    const id = (e.x as Record<string, unknown>).id;
    if (typeof id === 'number' && Number.isFinite(id)) return id;
  }
  return e.k;
}

export class EntranceAudioGate {
  private lastDoorSec = Number.NEGATIVE_INFINITY;
  private recentChatters: number[] = [];
  private duckUntilSec = Number.NEGATIVE_INFINITY;
  private suppressUntilSec = Number.NEGATIVE_INFINITY;
  private latestTick = -1;
  private seenKeys = new Set<string>();

  reset(): void {
    this.lastDoorSec = Number.NEGATIVE_INFINITY;
    this.recentChatters = [];
    this.duckUntilSec = Number.NEGATIVE_INFINITY;
    this.suppressUntilSec = Number.NEGATIVE_INFINITY;
    this.latestTick = -1;
    this.seenKeys.clear();
  }

  /** 重連或切回前景時，在此時間之前不補播進門與受控音效 */
  suppressEntrance(untilSec: number): void {
    this.suppressUntilSec = Math.max(this.suppressUntilSec, untilSec);
  }

  /** 警告聲剛響過，其他人聲要讓開 */
  warning(nowSec: number): boolean {
    return nowSec < this.duckUntilSec;
  }

  /** 決定一個遊戲事件當下該播放哪些音效 */
  decide(e: GameEvent, nowSec: number, activeWarning = false, ctx?: AudioEventContext): AudioCue[] {
    if (WARNING_EVENTS.has(e.e)) {
      this.duckUntilSec = Math.max(this.duckUntilSec, nowSec + WARN_DUCK_SEC);
    }

    if (e.e === 'guest') {
      const stale = this.latestTick >= 0 && this.latestTick - e.k > STALE_EVENT_TICKS;
      if (e.k > this.latestTick) this.latestTick = e.k;
      if (stale || nowSec < this.suppressUntilSec) return [];

      const cues: AudioCue[] = [];
      if (nowSec - this.lastDoorSec >= DOOR_DEDUPE_SEC) {
        this.lastDoorSec = nowSec;
        cues.push({ name: 'door', delay: 0 });
      }
      this.recentChatters = this.recentChatters.filter((t) => nowSec - t < CHATTER_DEDUPE_SEC);
      const ducked = activeWarning || nowSec < this.duckUntilSec;
      if (!ducked && this.recentChatters.length < 2) {
        this.recentChatters.push(nowSec);
        cues.push({ name: 'chatter', delay: CHATTER_DELAY_SEC, guestId: guestIdOf(e) });
      }
      return cues;
    }

    const name = sfxFor(e, ctx);
    if (name && DEDUPED_SFX.has(name)) {
      const stale = this.latestTick >= 0 && this.latestTick - e.k > STALE_EVENT_TICKS;
      if (e.k > this.latestTick) this.latestTick = e.k;
      if (stale || nowSec < this.suppressUntilSec) return [];

      const key = `${e.k}:${name}:${e.seat ?? ''}:${e.id ?? ''}`;
      if (this.seenKeys.has(key)) return [];
      this.seenKeys.add(key);
      if (this.seenKeys.size > 128) {
        const first = this.seenKeys.values().next().value;
        if (first !== undefined) this.seenKeys.delete(first);
      }
      return [{ name, delay: 0 }];
    }

    if (e.k > this.latestTick) this.latestTick = e.k;
    return name ? [{ name, delay: 0 }] : [];
  }
}
