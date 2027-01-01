import { batch, type Signal, signal } from '@preact/signals';
import { NET, ROOM, TICK_MS } from '../../shared/config.ts';
import { applyPatch, type Json } from '../../shared/entities.ts';
import { type Cell, cellOf } from '../../shared/grid.ts';
import { levelById } from '../../shared/levels/index.ts';
import { canReach } from '../../shared/levels/parse.ts';
import { Terrain } from '../../shared/levels/terrain.ts';
import type { LevelMap } from '../../shared/levels/types.ts';
import type { Look } from '../../shared/look.ts';
import {
  type ClockInfo,
  type ErrorCode,
  FATAL_ERRORS,
  type GameEvent,
  type LobbyMsg,
  type RoomState,
  type ServerMsg,
} from '../../shared/protocol.ts';
import type { ChefWire, StationWire, TerrainWire } from '../../shared/sim/types.ts';
import type { ChefPose, LinkQuality, LinkState, NetCondition, Profile, Session } from '../contract.ts';
import { ServerClock, TickClock, tickOf } from './clock.ts';
import { CommandLog } from './commands.ts';
import { Connection } from './connection.ts';
import { browserPage, browserTimers, type Page, type PageEvent, type Timers } from './env.ts';
import { EventGate } from './events.ts';
import { Ground } from './ground.ts';
import { type Draft, IntentLog, steers } from './intents.ts';
import { lazySim } from './lazy-sim.ts';
import { netFromUrl } from './net-presets.ts';
import { apiOrigin, roomUrl } from './origin.ts';
import { motionOf, OwnChef, type When } from './predict.ts';
import { RemoteChef, RemoteDelay } from './remote.ts';
import { browserSeatStore, type SeatStore } from './seat-store.ts';
import { type WireFactory, webSocketWire } from './wire.ts';

export interface SessionOptions {
  code: string;
  profile: Profile;
  /** 從邀請連結進來或剛建立房間：房間過期了就重新打開 */
  open?: boolean;
  /** 模擬弱網路；沒給時看網址的 ?net= */
  net?: NetCondition | null;
  // 以下讓測試換掉瀏覽器的部分
  origin?: string;
  wire?: WireFactory;
  timers?: Timers;
  page?: Page;
  seats?: SeatStore;
}

/** 連線品質的累計數字，不含個資（docs/tech/NETWORK.md §11.4） */
export interface NetStats {
  /** 自己的位置被伺服器改正幾次、最遠多少格、其中幾次直接跳過去 */
  corrections: number;
  maxCorrection: number;
  snaps: number;
  reconnects: number;
  /** 最近一次從斷線到回座位花了多久 */
  lastOutageMs: number;
}

export interface NetSession extends Session {
  readonly stats: Readonly<NetStats>;
}

/** 第一次進房連續失敗幾次後告訴玩家「連不上網路」；仍會繼續試 */
const GIVE_HINT_AFTER = 3;
/** 意圖送出後多久沒有確認就再送一次（重送同一個序號不會執行兩次） */
const UNACKED_MS = 3000;
const SYNC_EVERY_MS = 1000;
/** 斷線這麼久以內回來，接著走完斷線前要去的地方 */
const RESUME_WALK_MS = 10_000;

/**
 * 這些情況還可能回到原座位，憑證留著。auth：這台裝置會換成新的訪客身分再進來，
 * 伺服器看到憑證就把原座位給他
 */
const KEEP_SEAT: ReadonlySet<ErrorCode> = new Set(['full', 'version', 'auth']);

const NO_QUALITY: LinkQuality = { rtt: 0, jitter: 0, level: 'ok' };

class RoomSession implements NetSession {
  readonly link: Signal<LinkState> = signal('connecting');
  readonly quality: Signal<LinkQuality> = signal(NO_QUALITY);
  readonly room: Signal<RoomState | null> = signal(null);
  readonly me: Signal<number> = signal(-1);
  readonly error: Signal<ErrorCode | 'offline' | null> = signal(null);
  readonly map: Signal<LevelMap | null> = signal(null);
  readonly terrain: Signal<Terrain | null> = signal(null);
  readonly entities = new Map<string, Json>();
  readonly stats: NetStats = { corrections: 0, maxCorrection: 0, snaps: 0, reconnects: 0, lastOutageMs: 0 };

  private readonly conn: Connection;
  private readonly clock = new ServerClock();
  private readonly ticks = new TickClock();
  private readonly log = new IntentLog();
  private readonly commands = new CommandLog();
  private readonly gate = new EventGate();
  private readonly delay = new RemoteDelay();
  private readonly eventFns = new Set<(e: GameEvent) => void>();
  private readonly emoteFns = new Set<(seat: number, id: number) => void>();
  private readonly unlisten: () => void;

  private ground: Ground | null = null;
  private own: OwnChef | null = null;
  private readonly others = new Map<number, RemoteChef>();
  private readonly poses: ChefPose[] = [];
  private lastSnap = 0;
  private syncAt = Number.NEGATIVE_INFINITY;
  /** 從什麼時候開始等完整快照；null = 已經有了 */
  private waitingSince: number | null = null;
  private lostAt: number | null = null;
  private saidLoaded = false;
  /** 斷線時正要走去哪裡 */
  private unfinished: { cell: Cell; station: string | null; at: number } | null = null;

  constructor(
    private readonly code: string,
    private profile: Profile,
    url: string,
    wire: WireFactory,
    private readonly timers: Timers,
    private readonly page: Page,
    private readonly seats: SeatStore,
  ) {
    this.conn = new Connection(url, wire, timers, {
      hello: () => {
        const { id, key, name, look } = this.profile;
        const seat = this.seats.get(this.code);
        return { t: 'join', v: NET.protocolVersion, pid: id, key, name, look, ...(seat ? { seat } : {}) };
      },
      lastTick: () => this.lastSnap,
      message: (msg) => this.receive(msg),
      rtt: () => this.clock.rtt,
      busy: () => {
        const phase = this.room.peek()?.phase;
        return phase === 'loading' || phase === 'playing';
      },
      delivered: (sent) => this.commands.confirm(sent),
      sample: (sent, received, serverTime) => {
        // 硬跳表示本機時鐘曾經停住，所有角色都要重新對位
        const jumped = this.clock.sample(sent, received, serverTime, !this.ticks.running);
        if (jumped && this.ticks.running) {
          this.ticks.rebase();
          this.realign();
        }
        this.grade(0);
      },
      link: (state) => this.linked(state),
      beat: (silence) => this.beat(silence),
      garbled: () => this.askSync(),
      failed: (count) => {
        if (this.me.peek() < 0 && count >= GIVE_HINT_AFTER) this.error.value = 'offline';
      },
    });
    this.unlisten = page.listen((e) => this.pageChanged(e));
    this.conn.start();
  }

  // ───────── 讀取 ─────────

  serverNow(): number {
    return this.clock.serverNow(this.timers.now());
  }

  tick(): number {
    return this.ticks.at(this.serverNow());
  }

  /** 回傳的陣列與物件每次都重複使用，畫面當下讀完就好，不要留著 */
  chefs(): ChefPose[] {
    const now = this.timers.now();
    const tick = this.catchUp();
    const late = tick - this.delay.update(now, this.ticks.running);
    const me = this.me.peek();
    this.poses.length = 0;
    for (let seat = 0; seat < ROOM.maxPlayers; seat++) {
      const chef = seat === me ? this.own?.sample(tick, now) : this.others.get(seat)?.sample(late, now);
      if (chef) this.poses.push(chef);
    }
    return this.poses;
  }

  onEvent(fn: (e: GameEvent) => void): () => void {
    this.eventFns.add(fn);
    return () => this.eventFns.delete(fn);
  }

  onEmote(fn: (seat: number, id: number) => void): () => void {
    this.emoteFns.add(fn);
    return () => this.emoteFns.delete(fn);
  }

  // ───────── 遊戲中的意圖 ─────────

  moveTo(cell: number): void {
    this.intend({ t: 'mv', c: cell });
  }
  interact(stationId: string): void {
    if (this.ground?.map.byId.has(stationId)) this.intend({ t: 'it', id: stationId });
  }
  act(on: boolean): void {
    this.intend({ t: 'ac', on });
  }
  drop(): void {
    this.intend({ t: 'drop' });
  }
  seatGroup(gid: number, tid: number): void {
    this.intend({ t: 'seat', gid, tid });
  }
  lead(gid: number, on: boolean): void {
    this.intend({ t: 'lead', gid, on });
  }

  private intend(d: Draft): void {
    const phase = this.room.peek()?.phase;
    if (phase !== 'playing') return;
    // 一律先排隊。暫停時伺服器不執行意圖，等時鐘動了再送，搶先點的那一下才不會白點；
    // 知道自己斷線時也不預測：伺服器上的角色站著不動，先走出去，回來只會被拉回原地
    this.log.hold(d);
    this.flush();
    this.conn.nudge();
  }

  /** 能送的時候把排隊的意圖送出去：連著、知道序號、時鐘在走 */
  private flush(): void {
    if (!this.conn.up || !this.log.ready || !this.ticks.running) return;
    this.rejoin();
    for (const d of this.log.release()) this.issue(d);
  }

  private issue(d: Draft): void {
    const tick = this.catchUp();
    let k = Math.floor(tick);
    let draft = d;
    if (this.own) {
      let from = this.predict(draft, tick);
      if (from === null && draft.t === 'it') {
        const { id } = draft;
        this.emit({ k, e: 'nope', seat: this.me.peek(), id, x: { why: 'far' } });
        draft = { t: 'mv', c: this.ground!.map.byId.get(id)!.cell };
        from = this.predict(draft, tick);
      }
      if (from === null && draft.t === 'mv') return;
      k = from ?? k;
    }
    this.conn.send(this.log.number(draft, k, this.timers.now()));
  }

  /** 在本機先走。回傳起點 tick；沒有路線可算時回傳 null */
  private predict(d: Draft, tick: number, from = tick): number | null {
    const own = this.own;
    if (!own) return null;
    const uplink = this.clock.rtt / 2 / TICK_MS;
    const when: When = { from, tick, now: this.timers.now(), uplink };
    if (d.t === 'mv') return own.move(d.c, when);
    if (d.t === 'it') return own.interact(d.id, when);
    const spot = d.t === 'drop' ? this.freeCounter(own, tick) : null;
    return spot ? own.interact(spot, when) : null;
  }

  /** 與 sim/game.ts 的 freeCounter 同一套規則：最近的、走得到的空檯面 */
  private freeCounter(own: OwnChef, tick: number): string | null {
    const wire = this.wireOf(this.me.peek());
    if (!wire?.h || !this.ground) return null;
    const { map } = this.ground;
    const spot = own.spot(tick);
    const here = cellOf(map.grid, Math.round(spot.x), Math.round(spot.y));
    let best: string | null = null;
    let bestDistance = Number.POSITIVE_INFINITY;
    for (const s of map.stations) {
      if (s.kind !== 'counter' || (this.entities.get(s.id) as StationWire | undefined)?.i) continue;
      const distance = (s.x - spot.x) ** 2 + (s.y - spot.y) ** 2;
      if (distance < bestDistance && canReach(map, here, s)) {
        best = s.id;
        bestDistance = distance;
      }
    }
    return best;
  }

  // ───────── 房間操作 ─────────

  setLook(name: string, look: Look): void {
    this.profile = { ...this.profile, name, look };
    this.command({ t: 'look', name, look });
  }
  ready(on: boolean): void {
    this.command({ t: 'ready', on });
  }
  pick(level: string): void {
    this.command({ t: 'pick', level });
  }
  start(): void {
    this.command({ t: 'start' });
  }
  loaded(): void {
    this.saidLoaded = true;
    this.conn.send({ t: 'loaded' });
  }
  pause(on: boolean): void {
    this.command({ t: 'pause', on });
  }
  skipWait(): void {
    this.command({ t: 'skip' });
  }
  quitLevel(): void {
    this.command({ t: 'quit' });
  }
  again(): void {
    this.command({ t: 'again' });
  }
  nextLevel(run: string): void {
    this.command({ t: 'next', run });
  }
  kick(seat: number): void {
    this.command({ t: 'kick', seat });
  }
  emote(id: number): void {
    this.conn.send({ t: 'emote', id });
  }

  private command(msg: LobbyMsg): void {
    const sent = this.conn.send(msg);
    this.commands.add(msg, this.timers.now(), sent);
    if (sent) this.conn.confirm();
    else this.conn.nudge();
  }

  leave(keepSeat = false): void {
    this.unlisten();
    this.conn.close({ t: 'leave' });
    if (!keepSeat) this.seats.clear(this.code);
  }

  // ───────── 連線狀態 ─────────

  private linked(state: LinkState): void {
    const now = this.timers.now();
    if (state === 'reconnecting' && this.lostAt === null) {
      this.lostAt = now;
      const heading = this.own?.heading;
      this.unfinished = heading ? { ...heading, at: now } : null;
      this.quality.value = { ...this.quality.peek(), level: 'bad' };
    }
    if (state === 'online') this.lostAt = null;
    this.link.value = state;
  }

  private pageChanged(e: PageEvent): void {
    if (e === 'hidden') {
      this.conn.send({ t: 'away', on: true });
    } else if (e === 'visible') {
      this.conn.send({ t: 'away', on: false });
      this.clock.forget();
      this.conn.check();
      this.askSync();
    } else if (e === 'online') this.conn.check();
    else this.conn.suspect();
  }

  private askSync(): void {
    const now = this.timers.now();
    if (now - this.syncAt < SYNC_EVERY_MS) return;
    if (this.conn.send({ t: 'sync' })) this.syncAt = now;
  }

  private beat(silence: number): void {
    const now = this.timers.now();
    this.grade(silence);
    // 伺服器在進房和換局時會主動送完整快照；沒收到才開口要
    if (this.ground && this.waitingSince !== null && now - this.waitingSince > SYNC_EVERY_MS) this.askSync();
    const oldest = this.log.oldestSentAt;
    if (this.log.steering && oldest !== null && now - oldest > Math.max(UNACKED_MS, this.clock.rtt * 4)) {
      for (const msg of this.log.resend(now)) this.conn.send(msg);
    }
  }

  private grade(silence: number): void {
    const rtt = Math.round(this.clock.rtt);
    const jitter = Math.round(this.clock.jitter);
    const worst = Math.max(rtt, silence);
    const level =
      worst > NET.rttOkMs ? 'bad' : worst > NET.rttGoodMs || jitter > NET.rttGoodMs / 2 ? 'ok' : 'good';
    const old = this.quality.peek();
    if (old.rtt !== rtt || old.jitter !== jitter || old.level !== level) {
      this.quality.value = { rtt, jitter, level };
    }
  }

  // ───────── 收訊息 ─────────

  private receive(msg: Exclude<ServerMsg, { t: 'pong' }>): void {
    switch (msg.t) {
      case 'welcome':
        this.welcome(msg);
        break;
      case 'room':
        this.enter(msg.room, false);
        break;
      case 'clock':
        this.setClock(msg.clock);
        break;
      case 'snap':
        this.snapshot(msg);
        break;
      case 'emote':
        for (const fn of [...this.emoteFns]) guard(() => fn(msg.seat, msg.id));
        break;
      case 'err':
        if (!FATAL_ERRORS.has(msg.code)) break; // 格式、頻率：伺服器只是忽略那一則
        this.error.value = msg.code;
        if (!KEEP_SEAT.has(msg.code)) this.seats.clear(this.code);
        break;
    }
  }

  private welcome(msg: Extract<ServerMsg, { t: 'welcome' }>): void {
    const now = this.timers.now();
    if (this.lostAt !== null) {
      this.stats.reconnects++;
      this.stats.lastOutageMs = now - this.lostAt;
    }
    this.waitingSince = now;
    this.seats.set(this.code, msg.seat);
    this.log.lost();
    batch(() => {
      this.error.value = null;
      if (this.me.peek() !== msg.me) {
        this.own = null;
        this.others.delete(msg.me);
        this.me.value = msg.me;
      }
      // 同一關但 tick 變小：斷線期間他們已經重開一局
      this.enter(msg.room, tickOf(msg.clock, msg.now) < this.lastSnap - 1);
    });
    this.setClock(msg.clock);

    if (this.page.hidden()) this.conn.send({ t: 'away', on: true });
    for (const c of this.commands.resend(now)) this.conn.send(c);
    const seat = msg.room.seats.find((s) => s.i === msg.me);
    if (this.saidLoaded && msg.room.phase === 'loading' && !seat?.loaded) this.conn.send({ t: 'loaded' });
  }

  /** 更新房間狀態；換了一局就換地圖並清掉舊的 */
  private enter(room: RoomState, restarted: boolean): void {
    const before = this.room.peek();
    const resting = !before || before.phase === 'lobby' || before.phase === 'result';
    const active = room.phase !== 'lobby' && room.phase !== 'result';
    const fresh =
      room.phase !== 'lobby' &&
      (restarted || !this.ground || before?.level !== room.level || (resting && active));
    batch(() => {
      if (fresh || room.phase === 'lobby') {
        this.reset();
        const level = fresh ? levelById(room.level) : undefined;
        this.ground = level ? new Ground(new Terrain(level)) : null;
        this.terrain.value = this.ground?.terrain ?? null;
        this.map.value = this.ground?.map ?? null;
      }
      this.room.value = room;
    });
  }

  private reset(): void {
    this.entities.clear();
    this.own = null;
    this.others.clear();
    this.log.clear();
    this.gate.clear();
    this.lastSnap = 0;
    this.waitingSince = this.timers.now();
    this.unfinished = null;
    this.saidLoaded = false;
  }

  private setClock(info: ClockInfo): void {
    if (this.ticks.set(info, this.serverNow())) this.realign();
    this.flush();
  }

  /** tick 不連續了：所有角色從畫面上的位置滑到新的 tick 該在的位置 */
  private realign(): void {
    const now = this.timers.now();
    const tick = this.tick();
    const wire = this.wireOf(this.me.peek());
    if (this.own && wire) this.own.rebase(wire, this.lastSnap, tick, now);
    const late = tick - this.delay.update(now, this.ticks.running);
    for (const chef of this.others.values()) chef.rebase(late, now);
  }

  // ───────── 快照 ─────────

  private wireOf(seat: number): ChefWire | undefined {
    return this.entities.get(`c${seat}`) as unknown as ChefWire | undefined;
  }

  private catchUp(): number {
    const tick = this.tick();
    if (this.own) this.own.advance(tick);
    else this.ground?.at(Math.floor(tick));
    return tick;
  }

  private snapshot(msg: Extract<ServerMsg, { t: 'snap' }>): void {
    const { ground } = this;
    if (!ground) {
      this.log.ack(msg.a);
      return;
    }
    const full = msg.f === 1;
    if (!full && msg.k < this.lastSnap) {
      this.askSync();
      return;
    }
    const tick = this.catchUp();
    if (this.ticks.running) this.delay.measure(tick - msg.k);
    this.lastSnap = msg.k;
    const patch = msg.d ?? {};
    applyPatch(this.entities, patch, full);
    if (patch.m) ground.receive(patch.m as unknown as TerrainWire);

    this.log.ack(msg.a);
    this.placeOthers(patch, full, msg.k);
    this.placeMe(msg.k, tick);
    if (full) this.waitingSince = null;
    this.flush();
    if (!this.own && this.me.peek() >= 0 && this.room.peek()?.phase === 'playing') this.askSync();
    if (msg.e) for (const e of this.gate.pass(msg.e, tick)) this.emit(e);
  }

  private placeOthers(patch: Record<string, Json>, full: boolean, k: number): void {
    const me = this.me.peek();
    for (let seat = 0; seat < ROOM.maxPlayers; seat++) {
      const id = `c${seat}`;
      if (seat === me || !(full || id in patch)) continue;
      const wire = this.wireOf(seat);
      const chef = this.others.get(seat);
      if (!wire) this.others.delete(seat);
      else if (chef) chef.push(motionOf(wire), k);
      else this.others.set(seat, new RemoteChef(seat, motionOf(wire)));
    }
  }

  private placeMe(k: number, tick: number): void {
    const me = this.me.peek();
    const wire = this.wireOf(me);
    if (!wire || !this.ground) {
      this.own = null;
      return;
    }
    if (!this.own) {
      this.own = new OwnChef(me, this.ground, wire, k, tick);
      return;
    }
    // 還有改道沒被確認：這個快照裡的我還在走舊路，先不理
    if (this.log.steering) return;
    const paused = !this.ticks.running;
    const off = this.own.reconcile(wire, k, tick, this.timers.now(), paused);
    if (off === 0 || paused) return;
    this.stats.corrections++;
    this.stats.maxCorrection = Math.max(this.stats.maxCorrection, off);
    if (off < NET.snapCells) return;
    this.stats.snaps++;
    this.emit({ k: Math.floor(tick), e: 'snap', seat: me });
  }

  /** 回到座位後第一次能送意圖時：先補送沒確認的，都沒有的話接著走完斷線前的路 */
  private rejoin(): void {
    const again = this.log.revive(this.timers.now());
    const tick = this.catchUp();
    for (const msg of again) {
      this.predict(msg, tick, OwnChef.resendTick(msg.k, tick, this.clock.rtt / 2));
      this.conn.send(msg);
    }
    const next = this.continueWalk();
    if (next && !again.some(steers) && !this.log.redirected) this.log.hold(next);
  }

  /**
   * 斷線時伺服器會讓角色停在半路。短暫斷線回來就接著走完，玩家不用重點一次。
   * 已經站定在目的地代表動作做過了，再送一次會變成「拿起又放下」，所以不送；
   * 只差半格就不算到，要比對精確位置而不是在哪一格。
   */
  private continueWalk(): Draft | null {
    const to = this.unfinished;
    this.unfinished = null;
    const wire = this.wireOf(this.me.peek());
    if (!to || !wire || wire.w || wire.g || !this.own || !this.ground) return null;
    if (this.timers.now() - to.at > RESUME_WALK_MS) return null;
    const spot = this.own.spot(this.tick());
    const settled = Number.isInteger(spot.x) && Number.isInteger(spot.y);
    if (settled && cellOf(this.ground.map.grid, spot.x, spot.y) === to.cell) return null;
    return to.station ? { t: 'it', id: to.station } : { t: 'mv', c: to.cell };
  }

  private emit(e: GameEvent): void {
    for (const fn of [...this.eventFns]) guard(() => fn(e));
  }
}

/** 畫面的回呼出錯不能弄斷連線處理 */
function guard(fn: () => void): void {
  try {
    fn();
  } catch (error) {
    console.error(error);
  }
}

export function createSession(opts: SessionOptions): NetSession {
  const cond = opts.net ?? (opts.wire ? null : netFromUrl(location.search, import.meta.env.DEV));
  const wire = opts.wire ?? webSocketWire;
  return new RoomSession(
    opts.code,
    opts.profile,
    roomUrl(opts.origin ?? apiOrigin(), opts.code, opts.open ?? false),
    cond ? lazySim(cond, wire) : wire,
    opts.timers ?? browserTimers,
    opts.page ?? browserPage,
    opts.seats ?? browserSeatStore(),
  );
}
