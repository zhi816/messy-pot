import type { NetCondition, Profile } from '../../../src/client/contract.ts';
import type { Page, PageEvent, Timers } from '../../../src/client/net/env.ts';
import { NET_PRESETS, type NetPreset } from '../../../src/client/net/net-presets.ts';
import { createNetSim, type NetSim, seeded } from '../../../src/client/net/netsim.ts';
import type { SeatStore } from '../../../src/client/net/seat-store.ts';
import { createSession, type NetSession, type SessionOptions } from '../../../src/client/net/session.ts';
import type { WireFactory, WireHandlers } from '../../../src/client/net/wire.ts';
import { NET, TICK_MS } from '../../../src/shared/config.ts';
import { EntityDiffer } from '../../../src/shared/entities.ts';
import { levelById } from '../../../src/shared/levels/index.ts';
import {
  type ClientMsg,
  type ClockInfo,
  type GameEvent,
  type Intent,
  type Phase,
  parseClientMsg,
  type RoomState,
  type ServerMsg,
} from '../../../src/shared/protocol.ts';
import { Game } from '../../../src/shared/sim/game.ts';

/** 虛擬時間：所有計時器照時間順序執行，不必真的等 */
export class World {
  private time = 0;
  private seq = 0;
  private queue: { at: number; id: number; fn: () => void }[] = [];

  now(): number {
    return this.time;
  }
  set(fn: () => void, ms: number): number {
    const id = ++this.seq;
    this.queue.push({ at: this.time + Math.max(0, ms || 0), id, fn });
    return id;
  }
  clear(id: unknown): void {
    this.queue = this.queue.filter((t) => t.id !== id);
  }
  run(ms: number): void {
    const end = this.time + ms;
    for (;;) {
      let next: (typeof this.queue)[number] | undefined;
      for (const t of this.queue) {
        if (t.at <= end && (!next || t.at < next.at || (t.at === next.at && t.id < next.id))) next = t;
      }
      if (!next) break;
      this.queue.splice(this.queue.indexOf(next), 1);
      this.time = next.at;
      next.fn();
    }
    this.time = end;
  }
  /** 某台裝置的時鐘：起點不同、走速略有誤差 */
  device(offset: number, drift: number, seed: number): Timers {
    return {
      now: () => this.time * (1 + drift) + offset,
      set: (fn, ms) => this.set(fn, ms),
      clear: (id) => this.clear(id),
      random: seeded(seed),
    };
  }
}

interface Seat {
  pid: string;
  i: number;
  a: number;
  conn: Conn | null;
}
interface Conn {
  on: WireHandlers;
  seat: Seat | null;
  differ: EntityDiffer;
  sentAck: number;
  fullAt: number;
  needFull: boolean;
  bytes: number;
}

const EPOCH = 1_700_000_000_000;

/** 記憶體裡的房間：照 protocol.ts 的規則跑真正的 Game */
export class FakeServer {
  readonly seats: Seat[] = [];
  readonly heard: { seat: number; msg: ClientMsg }[] = [];
  /** 依執行順序；late = 送到時已經晚了幾個 tick */
  readonly executed: { seat: number; msg: Intent; late: number }[] = [];
  readonly urls: string[] = [];
  invalid = 0;
  joins = 0;
  game: Game | null = null;
  phase: Phase = 'lobby';
  level = 'sandbox';
  clock: ClockInfo = { k: 0, at: 0, run: false };
  /** 測試用：收到 join 時改成回這個錯誤 */
  refuse: Extract<ServerMsg, { t: 'err' }>['code'] | null = null;
  /** 執行意圖前先把 tick 推進到現在 */
  catchUpFirst = true;
  private events: GameEvent[] = [];

  constructor(readonly world: World) {
    const loop = () => {
      this.pump();
      world.set(loop, TICK_MS);
    };
    world.set(loop, TICK_MS);
  }

  now = () => EPOCH + Math.floor(this.world.now());
  /** 真正的 tick（含小數），用來檢查客戶端估得準不準 */
  trueTick = () =>
    this.clock.run ? this.clock.k + (EPOCH + this.world.now() - this.clock.at) / TICK_MS : this.clock.k;

  readonly wire: WireFactory = (url, on) => {
    this.urls.push(url);
    const conn: Conn = {
      on,
      seat: null,
      differ: new EntityDiffer(),
      sentAck: -1,
      fullAt: 0,
      needFull: true,
      bytes: 0,
    };
    let open = true;
    this.world.set(() => open && on.open(), 0);
    return {
      send: (data) => {
        if (open) this.receive(conn, data);
      },
      close: () => {
        open = false;
        this.gone(conn);
      },
    };
  };

  private gone(conn: Conn): void {
    const { seat } = conn;
    if (!seat || seat.conn !== conn) return;
    seat.conn = null;
    this.game?.halt(seat.i);
  }

  room(): RoomState {
    return {
      code: 'ABCD',
      phase: this.phase,
      level: this.level,
      seats: this.seats.map((s) => ({
        i: s.i,
        name: `P${s.i}`,
        look: { who: 1 },
        on: s.conn !== null,
        ready: false,
        loaded: false,
      })),
      host: 0,
      pause: null,
      crew: this.seats.length,
      unlocked: [],
    };
  }

  send(conn: Conn | null, msg: ServerMsg): void {
    if (!conn) return;
    const text = JSON.stringify(msg);
    conn.bytes += Buffer.byteLength(text);
    conn.on.message(text);
  }
  broadcast(msg: ServerMsg): void {
    for (const s of this.seats) this.send(s.conn, msg);
  }
  bytes(seat: number): number {
    return this.seats[seat]?.conn?.bytes ?? 0;
  }

  private receive(conn: Conn, data: string): void {
    const msg = parseClientMsg(data);
    if (!msg) {
      this.invalid++;
      return;
    }
    if (msg.t === 'join') {
      this.join(conn, msg.pid);
      return;
    }
    const { seat } = conn;
    if (!seat) return;
    this.heard.push({ seat: seat.i, msg });
    switch (msg.t) {
      case 'ping':
        this.send(conn, { t: 'pong', c: msg.c, now: this.now() });
        break;
      case 'sync':
        conn.needFull = true;
        break;
      case 'mv':
      case 'it':
      case 'ac':
      case 'drop':
      case 'lead':
      case 'seat':
        this.intent(seat, msg);
        break;
    }
  }

  private join(conn: Conn, pid: string): void {
    this.joins++;
    if (this.refuse) {
      this.send(conn, { t: 'err', code: this.refuse });
      conn.on.close();
      return;
    }
    let seat = this.seats.find((s) => s.pid === pid);
    if (!seat) {
      seat = { pid, i: this.seats.length, a: 0, conn: null };
      this.seats.push(seat);
      this.game?.addChef(seat.i);
    }
    if (seat.conn) this.gone(seat.conn);
    seat.conn = conn;
    conn.seat = seat;
    this.game?.resume(seat.i);
    this.send(conn, {
      t: 'welcome',
      me: seat.i,
      seat: `seat-${seat.i}`,
      now: this.now(),
      room: this.room(),
      clock: this.clock,
    });
    this.broadcast({ t: 'room', room: this.room() });
  }

  private intent(seat: Seat, msg: Intent): void {
    if (msg.s <= seat.a) return;
    seat.a = msg.s;
    if (this.catchUpFirst) this.step();
    this.executed.push({ seat: seat.i, msg, late: (this.game?.tick ?? 0) - msg.k });
    if (!this.game || !this.clock.run) return;
    if (msg.t === 'mv') this.game.move(seat.i, msg.c, msg.k);
    if (msg.t === 'it') this.game.interact(seat.i, msg.id, msg.k);
    if (msg.t === 'ac') this.game.act(seat.i, msg.on);
    if (msg.t === 'drop') this.game.drop(seat.i, msg.k);
    if (msg.t === 'lead') this.game.lead(seat.i, msg.gid, msg.on);
    if (msg.t === 'seat') this.game.seatGroup(seat.i, msg.gid, msg.tid);
  }

  play(): void {
    this.game = new Game(levelById(this.level)!, Math.max(1, this.seats.length));
    for (const s of this.seats) this.game.addChef(s.i);
    this.phase = 'playing';
    this.clock = { k: 0, at: this.now(), run: true };
    this.broadcast({ t: 'room', room: this.room() });
    this.broadcast({ t: 'clock', clock: this.clock });
    for (const s of this.seats) if (s.conn) s.conn.needFull = true;
  }

  run(on: boolean): void {
    this.clock = { k: this.game!.tick, at: this.now(), run: on };
    this.broadcast({ t: 'clock', clock: this.clock });
  }

  private step(): void {
    const { game } = this;
    if (game && this.clock.run) while (game.tick < Math.floor(this.trueTick() + 1e-6)) game.step();
  }

  private pump(): void {
    const { game } = this;
    if (!game) return;
    this.step();
    if (game.tick % NET.snapshotEveryTicks !== 0 && this.clock.run) return;
    this.events.push(...game.takeEvents());
    const events = this.events;
    this.events = [];
    for (const seat of this.seats) {
      const { conn } = seat;
      if (!conn) continue;
      const full = conn.needFull || this.world.now() - conn.fullAt >= NET.fullSnapshotMs;
      if (full) conn.differ = new EntityDiffer();
      const d = conn.differ.diff(game.entities());
      if (!full && !d && events.length === 0 && conn.sentAck === seat.a) continue;
      if (full) conn.fullAt = this.world.now();
      conn.needFull = false;
      conn.sentAck = seat.a;
      this.send(conn, {
        t: 'snap',
        k: game.tick,
        ...(full ? { f: 1 as const } : {}),
        a: seat.a,
        ...(d ? { d } : {}),
        ...(events.length > 0 ? { e: events } : {}),
      });
    }
  }
}

export class FakePage implements Page {
  private fns = new Set<(e: PageEvent) => void>();
  isHidden = false;
  hidden = () => this.isHidden;
  listen(fn: (e: PageEvent) => void): () => void {
    this.fns.add(fn);
    return () => this.fns.delete(fn);
  }
  fire(e: PageEvent): void {
    if (e === 'hidden') this.isHidden = true;
    if (e === 'visible') this.isHidden = false;
    for (const fn of [...this.fns]) fn(e);
  }
  get listeners(): number {
    return this.fns.size;
  }
}

export function memorySeats(): SeatStore & { map: Map<string, string> } {
  const map = new Map<string, string>();
  return {
    map,
    get: (code) => map.get(code) ?? null,
    set: (code, token) => void map.set(code, token),
    clear: (code) => void map.delete(code),
  };
}

export const profileOf = (n: number): Profile => ({
  id: `00000000-0000-4000-8000-00000000000${n}`,
  key: String(n).repeat(43),
  name: `玩家${n}`,
  look: { who: 1 },
});

export interface Client {
  session: NetSession;
  sim: NetSim;
  page: FakePage;
  seats: ReturnType<typeof memorySeats>;
}

export function connect(
  server: FakeServer,
  n: number,
  net: NetPreset | NetCondition,
  seed: number,
  join: Partial<SessionOptions> = {},
): Client {
  const { world } = server;
  const sim = createNetSim(typeof net === 'string' ? NET_PRESETS[net] : net, {
    seed: seed * 101 + n,
    timers: world.device(0, 0, seed),
  });
  const page = new FakePage();
  const seats = memorySeats();
  const session = createSession({
    code: 'ABCD',
    profile: profileOf(n),
    open: true,
    origin: 'https://example.test',
    wire: sim.wrap(server.wire),
    // 每台裝置的時鐘起點不同，快慢差 50 ppm
    timers: world.device(12_345 * n, n % 2 ? 50e-6 : -50e-6, seed * 7 + n),
    page,
    seats,
    ...join,
  });
  return { session, sim, page, seats };
}

export const FRAME = 1000 / 60;

/** 逐格往前跑，每格呼叫一次 fn（像真的畫面更新） */
export function frames(world: World, ms: number, fn: () => void): void {
  for (let t = 0; t < ms; t += FRAME) {
    world.run(FRAME);
    fn();
  }
}

/** 一直等到條件成立，回傳花了多久 */
export function until(world: World, ok: () => boolean, limit = 30_000): number {
  const from = world.now();
  while (!ok()) {
    if (world.now() - from > limit) throw new Error('等太久');
    world.run(10);
  }
  return world.now() - from;
}
