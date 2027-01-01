import { NET, ROOM, TICK_MS } from '../../shared/config.ts';
import { levelById } from '../../shared/levels/index.ts';
import type { GameEvent, Intent } from '../../shared/protocol.ts';
import { Game, type GameSummary } from '../../shared/sim/game.ts';
import { SERVER } from '../config.ts';
import { errorText, log } from '../log.ts';
import { inRun, type RoomData, type RunData, type SeatData } from './state.ts';

/** 流程需要房間配合的事。流程本身不碰連線、儲存空間、資料庫。 */
export interface FlowHooks {
  /** 房間狀態變了：要存檔並廣播 */
  changed(): void;
  /** tick 與時間的對應變了：要廣播 */
  clockChanged(): void;
  /** 換了一局：每條連線都要重新送完整快照 */
  resync(): void;
  /** 到了廣播快照的時間 */
  snapshot(): void;
  /** 該把遊戲進度存起來了 */
  save(): void;
  finished(run: RunData, summary: GameSummary, ticks: number): void;
}

/**
 * 一局的流程：大廳 → 載入與看今日菜單 → 遊戲（含暫停）→ 結算。
 * 所有期限都寫在 RoomData 裡，由 advance(now) 推進，所以重啟後照樣接得上。
 */
export class Flow {
  game: Game | null = null;
  private savedTick = 0;

  constructor(
    private readonly data: RoomData,
    private readonly hooks: FlowHooks,
  ) {}

  /** 房間重啟：讀回遊戲，時鐘從存檔的 tick 接著走 */
  restore(saved: string | undefined, now: number): void {
    const { data } = this;
    const level = levelById(data.level);
    try {
      if (saved && level) this.game = Game.load(level, JSON.parse(saved));
    } catch (err) {
      // 存檔格式對不上（例如剛更新程式）：放棄這一局，不要讓整個房間打不開
      log('error', 'game-restore-failed', { message: errorText(err) });
    }
    if (!this.game) {
      if (data.phase !== 'lobby') this.toLobby(now);
      return;
    }
    this.savedTick = this.game.tick;
    if (data.clock.run) this.setClock(now, true);
  }

  // ───────── 換階段 ─────────

  /** 開始一局：先看今日菜單，每一局大家都要重新按「看好了」。沒開成回傳 false，狀態不動 */
  start(now: number): boolean {
    const { data } = this;
    const level = levelById(data.level);
    const present = data.seats.filter((s) => s.on);
    if (!level || present.length === 0) return false;
    data.seats = data.seats.filter((s) => !s.left);
    for (const seat of data.seats) seat.late = !seat.on;
    const seed = crypto.getRandomValues(new Uint32Array(1))[0]!;
    const game = new Game(level, present.length, seed);
    // 依加入順序上場：分隔廚房靠這個把人分到兩邊
    for (const seat of [...present].sort((a, b) => a.order - b.order)) game.addChef(seat.i);
    this.game = game;
    this.savedTick = 0;
    data.run = {
      id: crypto.randomUUID(),
      crew: present.length,
      starters: present.map((s) => ({ seat: s.i, pid: s.pid, keyHash: s.keyHash, name: s.name, ticks: 0 })),
    };
    data.phase = 'loading';
    data.result = null;
    this.clearPause();
    for (const seat of data.seats) {
      seat.loaded = false;
      seat.waived = false;
    }
    this.setClock(now, false);
    this.hooks.changed();
    this.hooks.resync();
    this.hooks.save();
    return true;
  }

  /** 結束這關回大廳，不留結果 */
  toLobby(now: number): void {
    const { data } = this;
    this.game = null;
    data.phase = 'lobby';
    data.run = null;
    data.result = null;
    data.seats = data.seats.filter((s) => !s.left);
    for (const seat of data.seats) {
      seat.ready = false;
      seat.late = false;
    }
    this.clearPause();
    this.setClock(now, false);
    this.hooks.changed();
    this.hooks.resync();
    this.hooks.save();
  }

  private finish(now: number): void {
    const { data, game } = this;
    if (!game || !data.run) return;
    data.phase = 'result';
    this.clearPause();
    this.setClock(now, false);
    this.hooks.finished(data.run, game.summary(), game.tick);
    this.hooks.changed();
    this.hooks.save();
  }

  // ───────── 座位進出 ─────────

  get active(): boolean {
    const { phase } = this.data;
    return phase === 'loading' || phase === 'playing';
  }

  /** 有人進場（新加入或接回）：本局成員才上場；中途加入的人等下一關 */
  enter(seat: SeatData): void {
    if (this.active && inRun(this.data, seat)) this.game?.addChef(seat.i);
  }

  /** 連線狀態變了。放下手上的東西、出單變慢等都由 Game 依 tick 處理 */
  presence(seat: SeatData): void {
    // 等待中的人沒有本局角色；接手已離開的座位時也不能 resume，否則會取消斷線補償
    if (!inRun(this.data, seat)) return;
    if (seat.on) {
      seat.waived = false;
      this.enter(seat);
      this.game?.resume(seat.i);
    } else this.game?.halt(seat.i);
  }

  remove(seat: SeatData): void {
    this.game?.removeChef(seat.i);
  }

  // ───────── 玩家操作 ─────────

  /**
   * 執行一則意圖。同一個序號重送不會做兩次；看菜單與暫停時只記下序號、不執行。
   * 回傳要單獨告訴這位玩家的事件（走不到）。
   */
  intent(seat: SeatData, msg: Intent, now: number): GameEvent | null {
    if (msg.s <= seat.seq) return null;
    seat.seq = msg.s;
    this.catchUp(now);
    const { game } = this;
    if (!game || this.data.phase !== 'playing' || !this.data.clock.run) return null;
    let ok = true;
    switch (msg.t) {
      case 'mv':
        ok = game.move(seat.i, msg.c, msg.k);
        break;
      case 'it':
        ok = game.interact(seat.i, msg.id, msg.k);
        break;
      case 'ac':
        game.act(seat.i, msg.on);
        break;
      case 'drop':
        game.drop(seat.i, msg.k);
        break;
      case 'seat':
        game.seatGroup(seat.i, msg.gid, msg.tid);
        break;
      case 'lead':
        game.lead(seat.i, msg.gid, msg.on);
        break;
    }
    return ok ? null : { k: game.tick, e: 'nope', seat: seat.i, x: { why: 'far' } };
  }

  pause(seat: SeatData, on: boolean): void {
    if (this.data.phase !== 'playing') return;
    this.data.pausedBy = on ? (this.data.pausedBy ?? seat.i) : null;
  }

  /** 'wait' 模式：不等了 */
  skipWait(): void {
    if (this.data.waitSince === null) return;
    for (const seat of this.waiting()) seat.waived = true;
  }

  // ───────── 時間 ─────────

  /**
   * 先把遊戲走到現在，再處理剛收到的事。計時器每 50 ms 才跑一次，不先追上的話 game.tick
   * 可能落後一格，客戶端回報的起點會被當成「未來」而夾住，路徑就差一個 tick（ADR-0010）。
   */
  catchUp(now: number): void {
    if (this.data.phase === 'playing' && this.data.clock.run) this.tick(now);
  }

  /** 推進到現在。每次收到訊息、計時器或鬧鐘響時呼叫 */
  advance(now: number): void {
    const { data } = this;
    if (data.phase === 'loading') this.waitForAll(now);
    if (data.phase === 'playing') {
      this.updatePause(now);
      if (this.data.clock.run) this.tick(now);
    }
  }

  /**
   * 連著的人全部按了「看好了」就開工（ADR-0051）。沒有時間上限，房主也不能先開；
   * 斷線的人不算，回來直接進場。大家都斷線就和玩到一半一樣，等一陣子沒人回來便結束。
   */
  private waitForAll(now: number): void {
    const { data } = this;
    const crew = data.seats.filter((s) => inRun(data, s) && !s.left);
    const present = crew.filter((s) => s.on);
    data.emptySince = present.length > 0 ? null : (data.emptySince ?? now);
    if (crew.length === 0 || (data.emptySince !== null && now - data.emptySince >= NET.emptyPauseMs)) {
      this.toLobby(now);
      return;
    }
    if (present.length === 0 || !present.every((s) => s.loaded)) return;
    data.phase = 'playing';
    this.setClock(now, true);
    this.hooks.changed();
  }

  /**
   * 下一件有期限的事；沒有就不用計時器，房間可以休眠。
   * 沒有人在時的 60 秒由鬧鐘負責（room.ts 的 nextAlarm），不必為了等人一直醒著。
   */
  deadline(): number | null {
    const { data, game } = this;
    switch (data.phase) {
      case 'playing': {
        if (data.clock.run && game) return data.clock.at + (game.tick + 1 - data.clock.k) * TICK_MS;
        const at = [
          data.pause?.resumeAt,
          data.pausedAt === null || data.emptySince !== null ? undefined : data.pausedAt + NET.userPauseMs,
          data.waitSince === null ? undefined : data.waitSince + NET.emptyPauseMs,
        ].filter((v) => v !== undefined);
        return at.length > 0 ? Math.min(...at) : null;
      }
      default:
        return null;
    }
  }

  /**
   * 該不該暫停只看三件事，依序：沒有人連著、有人按暫停、正在等人（ADR-0008）。
   * 都沒有了就倒數幾秒再繼續；倒數中又發生任何一件就重新停住。
   */
  private updatePause(now: number): void {
    const { data } = this;
    const active = data.seats.filter((s) => inRun(data, s));
    if (active.length === 0 || active.every((s) => s.left)) {
      this.toLobby(now); // 本局成員都走了，不用等還在看的人
      return;
    }
    const empty = !data.seats.some((s) => s.on && inRun(data, s));
    data.emptySince = empty ? (data.emptySince ?? now) : null;
    data.pausedAt = data.pausedBy === null ? null : (data.pausedAt ?? now);
    // 按了暫停再放下手機，螢幕會自己關掉，所以有人按暫停時照暫停的期限算
    if (data.pausedAt === null && data.emptySince !== null && now - data.emptySince >= NET.emptyPauseMs) {
      this.toLobby(now); // 等太久沒人回來：這關結束，不寫紀錄
      return;
    }
    if (data.pausedAt !== null && now - data.pausedAt >= NET.userPauseMs) {
      this.toLobby(now); // 按了暫停就去忙別的了
      return;
    }

    let waiting = empty ? [] : this.waiting();
    data.waitSince = waiting.length > 0 ? (data.waitSince ?? now) : null;
    if (data.waitSince !== null && now - data.waitSince >= NET.emptyPauseMs) {
      for (const seat of waiting) seat.waived = true;
      waiting = [];
      data.waitSince = null;
    }

    const why = empty ? 'empty' : data.pausedBy !== null ? 'user' : waiting.length > 0 ? 'wait' : null;
    const { pause } = data;
    if (why) {
      const seats = why === 'user' ? [data.pausedBy!] : waiting.map((s) => s.i);
      const same = pause?.why === why && pause.resumeAt === undefined && pause.seats.join() === seats.join();
      if (same) return;
      data.pause = { why, seats };
      if (data.clock.run) {
        this.tick(now); // 先走完到現在的部分再停
        if (data.phase !== 'playing') return;
        this.setClock(now, false);
        this.hooks.save();
      }
      this.hooks.changed();
    } else if (pause) {
      if (pause.resumeAt === undefined) {
        data.pause = { ...pause, resumeAt: now + ROOM.resumeMs };
        this.hooks.changed();
      } else if (now >= pause.resumeAt) {
        data.pause = null;
        this.setClock(this.recent(pause.resumeAt, now), true);
        this.hooks.changed();
      }
    }
  }

  private waiting(): SeatData[] {
    if (ROOM.onDisconnect !== 'wait') return [];
    return this.data.seats.filter(
      (s) => !s.on && !s.left && !s.waived && inRun(this.data, s) && this.game?.chefs.has(s.i),
    );
  }

  private tick(now: number): void {
    const { data, game } = this;
    if (!game) return;
    const target = data.clock.k + Math.floor((now - data.clock.at) / TICK_MS);
    const from = game.tick;
    while (game.tick < target && game.tick - from < SERVER.maxCatchUpTicks && !game.over) {
      game.step();
      for (const s of data.run?.starters ?? []) if (this.isOn(s.seat, s.pid)) s.ticks++;
    }
    if (game.over) {
      this.finish(now);
      return;
    }
    // 落後太多（機器忙或剛恢復）就從現在重新對時，不要快轉讓大家看不懂
    if ((target - game.tick) * TICK_MS > SERVER.maxLagMs) this.setClock(now, true);
    const every = NET.snapshotEveryTicks;
    if (Math.floor(game.tick / every) !== Math.floor(from / every)) this.hooks.snapshot();
    if (game.tick - this.savedTick >= SERVER.saveEveryTicks) this.hooks.save();
  }

  /** 座位可能中途換人，要同一個人才算 */
  isOn(seat: number, pid: string): boolean {
    return this.data.seats.some((s) => s.i === seat && s.pid === pid && s.on);
  }

  saved(): void {
    this.savedTick = this.game?.tick ?? 0;
  }

  private setClock(at: number, run: boolean): void {
    this.data.clock = { k: this.game?.tick ?? 0, at, run };
    this.hooks.clockChanged();
  }

  /** 預定的時間點只要不是太久以前，就照預定的算，每個人的畫面才會剛好接上 */
  private recent(planned: number, now: number): number {
    return now - planned > SERVER.maxLagMs ? now : planned;
  }

  private clearPause(): void {
    Object.assign(this.data, {
      pause: null,
      pausedBy: null,
      pausedAt: null,
      emptySince: null,
      waitSince: null,
    });
  }
}
