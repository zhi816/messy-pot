import type { Json } from '../../shared/entities.ts';
import {
  guestPathToChair,
  guestPathToStand,
  guestWalkTicksForDistance,
  pathDistance,
} from '../../shared/levels/guest-path.ts';
import type { LevelDef, LevelMap } from '../../shared/levels/types.ts';
import type { GameEvent, RoomState } from '../../shared/protocol.ts';
import type { CallWire, OrderWire, PendingCallWire, StationWire } from '../../shared/sim/types.ts';
import type { SfxName } from './sfx.ts';

/**
 * 沒有伺服器專屬事件、由客戶端狀態推算的音效追蹤器（W17b）：
 * - 客人快離開（impatient）：每位客人只提醒一次，重連／切回前景不補播
 * - 付完錢走出門（leave）：客人離開座位走到門口的輕微關門聲，重連不補播、不與 miss/leave 重複
 * - 走路腳步（step）：只播自己的，左右腳微調音高交替
 * - 房間進出與準備（join / gone / ready）：只在即時變動時響一次，剛進房與重連不補播
 *
 * 純邏輯、不碰 Web Audio，方便單元測試直接驗證。
 */

/** 剩餘耐心低於這個比例（且 > 0）時提醒一次「客人快離開」 */
export const IMPATIENT_RATIO = 0.25;
/** 多位客人同時快離開時的最小間隔（秒） */
export const IMPATIENT_COOLDOWN_SEC = 0.5;
/** 多位客人同時走出門時的最小關門聲間隔（秒） */
export const DOOR_CLOSE_DEDUPE_SEC = 0.5;
/** 自己的腳步聲間隔（秒） */
export const STEP_INTERVAL_SEC = 0.28;
/** 超過這個 tick 跳躍（3 秒）視為重連或時間回捲：靜默對齊、不補播 */
export const CUE_JUMP_TICKS = 60;
/** miss / leave 事件後這段 tick 內不重複播放離座關門聲 */
const NON_PAYING_SUPPRESS_TICKS = 40;

export type KitchenCue = { name: 'impatient' } | { name: 'leave' } | { name: 'step'; parity: number };

export interface KitchenCueInput {
  entities: ReadonlyMap<string, Json>;
  tick: number;
  nowSec: number;
  dt: number;
  playing: boolean;
  myMoving: boolean;
}

export class KitchenCueTracker {
  private readonly chairWalkTicks = new Map<string, number>();
  private readonly standWalkTicks = new Map<number, number>();
  private readonly warnedOrders = new Set<string>();
  private readonly occupiedSeats = new Set<string>();
  private readonly occupiedStands = new Set<number>();
  private readonly suppressedSeats = new Map<string, number>();
  private suppressedCounterExits: number[] = [];
  private pendingExits: number[] = [];
  private prevTick: number | null = null;
  private suppressUntilSec = Number.NEGATIVE_INFINITY;
  private lastImpatientSec = Number.NEGATIVE_INFINITY;
  private lastDoorCloseSec = Number.NEGATIVE_INFINITY;
  private stepAcc = 0;
  private stepParity = 0;
  private bound = false;

  /** 綁定關卡與地圖，預先算出各座位／櫃檯站位走到門口的 tick 數 */
  bind(level: LevelDef, map: LevelMap): void {
    this.chairWalkTicks.clear();
    this.standWalkTicks.clear();
    for (const st of map.stations) {
      if (st.kind === 'chair' || st.kind === 'table') {
        const path = guestPathToChair(map, st);
        this.chairWalkTicks.set(st.id, path.length >= 2 ? guestWalkTicksForDistance(pathDistance(path)) : 0);
      }
    }
    if (level.lane && level.stand) {
      for (let i = 0; i < level.stand.length; i++) {
        const path = guestPathToStand(level.lane, level.stand[i]!, level.standFrom?.[i]);
        this.standWalkTicks.set(i, path.length >= 2 ? guestWalkTicksForDistance(pathDistance(path)) : 0);
      }
    }
    this.bound = true;
  }

  reset(): void {
    this.warnedOrders.clear();
    this.occupiedSeats.clear();
    this.occupiedStands.clear();
    this.suppressedSeats.clear();
    this.suppressedCounterExits = [];
    this.pendingExits = [];
    this.prevTick = null;
    this.suppressUntilSec = Number.NEGATIVE_INFINITY;
    this.lastImpatientSec = Number.NEGATIVE_INFINITY;
    this.lastDoorCloseSec = Number.NEGATIVE_INFINITY;
    this.stepAcc = 0;
    this.stepParity = 0;
  }

  /** 重連或切回前景後，在此時間之前靜默更新狀態、不補播 */
  suppress(untilSec: number): void {
    this.suppressUntilSec = Math.max(this.suppressUntilSec, untilSec);
    this.suppressedCounterExits = [];
    this.pendingExits = [];
    this.stepAcc = 0;
  }

  /** 記錄伺服器已發出 miss / leave 的離場事件，避免之後客人走出門再重複播一次關門聲 */
  noteEvent(e: GameEvent): void {
    if (e.e !== 'miss' && e.e !== 'leave') return;
    if (e.id) this.suppressedSeats.set(e.id, e.k + NON_PAYING_SUPPRESS_TICKS);
    else this.suppressedCounterExits.push(e.k + NON_PAYING_SUPPRESS_TICKS);
  }

  update(input: KitchenCueInput): KitchenCue[] {
    const { entities, tick, nowSec, dt, playing, myMoving } = input;
    const cues: KitchenCue[] = [];
    const jumped = this.prevTick === null || tick < this.prevTick || tick - this.prevTick > CUE_JUMP_TICKS;
    const suppressed = nowSec < this.suppressUntilSec;

    // 1. 收集目前場上的訂單、座位與櫃檯站位
    const orderKeysNow = new Set<string>();
    const impatientNow: string[] = [];
    const seatsNow = new Set<string>();
    const standsNow = new Set<number>();

    const call = entities.get('n') as unknown as CallWire | undefined;
    const pending = entities.get('p') as unknown as PendingCallWire | undefined;

    for (const [key, value] of entities) {
      const tag = key[0];
      if (tag === 'o') {
        orderKeysNow.add(key);
        const o = value as unknown as OrderWire;
        if (o.at && (!this.bound || this.chairWalkTicks.has(o.at))) seatsNow.add(o.at);
        if (o.stand !== undefined) standsNow.add(o.stand);
        if (o.d !== null && o.n > 0) {
          const left = (o.d - tick) / o.n;
          if (left > 0 && left <= IMPATIENT_RATIO) impatientNow.push(key);
        }
      } else if (tag === 's') {
        const wire = value as unknown as StationWire;
        if ((wire.eat !== undefined || wire.again === 1) && (!this.bound || this.chairWalkTicks.has(key))) {
          seatsNow.add(key);
        }
      }
    }
    if (call) {
      if (call.at && (!this.bound || this.chairWalkTicks.has(call.at))) seatsNow.add(call.at);
      if (call.stand !== undefined) standsNow.add(call.stand);
    }
    if (pending) {
      standsNow.add(pending.stand);
    }

    // 清掉已經離開的訂單與過期抑制紀錄
    for (const key of this.warnedOrders) {
      if (!orderKeysNow.has(key)) this.warnedOrders.delete(key);
    }
    for (const [seatId, untilTick] of this.suppressedSeats) {
      if (tick > untilTick) this.suppressedSeats.delete(seatId);
    }
    this.suppressedCounterExits = this.suppressedCounterExits.filter((untilTick) => tick <= untilTick);

    // 2. 客人快離開：每位客人只提醒一次；首幀、重連跳轉、壓制期間靜默標記
    if (jumped || suppressed || !playing) {
      for (const key of impatientNow) this.warnedOrders.add(key);
    } else {
      let emitted = false;
      for (const key of impatientNow) {
        if (this.warnedOrders.has(key)) continue;
        this.warnedOrders.add(key);
        if (!emitted && nowSec - this.lastImpatientSec >= IMPATIENT_COOLDOWN_SEC) {
          this.lastImpatientSec = nowSec;
          cues.push({ name: 'impatient' });
          emitted = true;
        }
      }
    }

    // 3. 付完錢走出門的輕微關門聲：首幀、重連跳轉、壓制期間只同步不播
    if (jumped || suppressed) {
      this.pendingExits = [];
      this.suppressedCounterExits = [];
    } else if (playing) {
      for (const seatId of this.occupiedSeats) {
        if (seatsNow.has(seatId)) continue;
        const skipUntil = this.suppressedSeats.get(seatId);
        if (skipUntil !== undefined && tick <= skipUntil) {
          this.suppressedSeats.delete(seatId);
          continue;
        }
        const walkTicks = this.chairWalkTicks.get(seatId) ?? 0;
        this.pendingExits.push(tick + walkTicks);
      }
      for (const stand of this.occupiedStands) {
        if (standsNow.has(stand)) continue;
        if (this.suppressedCounterExits.length > 0) {
          this.suppressedCounterExits.shift();
          continue;
        }
        const walkTicks = this.standWalkTicks.get(stand) ?? 0;
        this.pendingExits.push(tick + walkTicks);
      }
      let emittedClose = false;
      const keep: number[] = [];
      for (const exitTick of this.pendingExits) {
        if (exitTick <= tick) {
          if (!emittedClose && nowSec - this.lastDoorCloseSec >= DOOR_CLOSE_DEDUPE_SEC) {
            this.lastDoorCloseSec = nowSec;
            cues.push({ name: 'leave' });
            emittedClose = true;
          }
        } else {
          keep.push(exitTick);
        }
      }
      this.pendingExits = keep;
    }

    this.occupiedSeats.clear();
    for (const s of seatsNow) this.occupiedSeats.add(s);
    this.occupiedStands.clear();
    for (const st of standsNow) this.occupiedStands.add(st);
    this.prevTick = tick;

    // 4. 自己的腳步聲（只追蹤本機玩家，不播隊友）
    if (!playing || !myMoving || suppressed || dt <= 0) {
      this.stepAcc = 0;
    } else {
      this.stepAcc = Math.min(this.stepAcc + dt, STEP_INTERVAL_SEC * 1.5);
      if (this.stepAcc >= STEP_INTERVAL_SEC) {
        this.stepAcc -= STEP_INTERVAL_SEC;
        this.stepParity = (this.stepParity + 1) & 1;
        cues.push({ name: 'step', parity: this.stepParity });
      }
    }

    return cues;
  }
}

interface SeatSnapshot {
  on: boolean;
  ready: boolean;
}

/** 追蹤大廳與房間狀態變化，產生 join / gone / ready 音效（剛進房與重連不補播） */
export class RoomAudioTracker {
  private code: string | null = null;
  private seats: Map<number, SeatSnapshot> | null = null;

  reset(): void {
    this.code = null;
    this.seats = null;
  }

  update(room: RoomState | null, me: number, online: boolean): SfxName[] {
    if (!room || me < 0 || !online) {
      this.seats = null;
      this.code = room?.code ?? null;
      return [];
    }

    const next = new Map<number, SeatSnapshot>();
    for (const s of room.seats) next.set(s.i, { on: s.on, ready: s.ready });

    if (this.seats === null || this.code !== room.code) {
      this.seats = next;
      this.code = room.code;
      return [];
    }

    const cues: SfxName[] = [];
    let joined = false;
    let left = false;
    let readied = false;

    for (const s of room.seats) {
      const prev = this.seats.get(s.i);
      if (s.i !== me && s.on && prev?.on !== true) joined = true;
      if (room.phase === 'lobby' && s.on && s.ready && prev?.ready !== true) readied = true;
    }
    for (const [seatId, prev] of this.seats) {
      if (seatId === me || !prev.on) continue;
      const cur = next.get(seatId);
      if (!cur?.on) left = true;
    }

    this.seats = next;
    if (joined) cues.push('join');
    if (left) cues.push('gone');
    if (readied) cues.push('ready');
    return cues;
  }
}
