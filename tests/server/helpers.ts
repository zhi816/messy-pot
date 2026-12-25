import { applyD1Migrations, runInDurableObject } from 'cloudflare:test';
import { env, exports } from 'cloudflare:workers';
import type { GameRoom } from '../../src/server/index.ts';
import { time } from '../../src/server/time.ts';
import { NET } from '../../src/shared/config.ts';
import type { Entities, Json } from '../../src/shared/entities.ts';
import { applyPatch } from '../../src/shared/entities.ts';
import { LEVELS, levelsOf } from '../../src/shared/levels/index.ts';
import { RELEASE } from '../../src/shared/levels/release.ts';
import { DEFAULT_LOOK } from '../../src/shared/look.ts';
import type {
  ClientMsg,
  ClockInfo,
  ErrorCode,
  GameEvent,
  RoomState,
  ServerMsg,
} from '../../src/shared/protocol.ts';
import type { Game } from '../../src/shared/sim/game.ts';

export const ORIGIN = 'https://game.test';
/** 測試版實際的開放設定；release.test.ts 測這一份 */
export const TEST_BUILD = { ...RELEASE };
// 其他測試用正式版的規則：一關一關解鎖，30 關都做完
Object.assign(RELEASE, { openAll: false, soon: [] });

/** 第一個場地的關卡，依解鎖順序。測試只用這個場地，其他場地加關卡時不受影響 */
export const HOME = levelsOf(LEVELS[0]!.venue).map((l) => l.id);
/** 不帶教學的關卡：一開始就計時 */
export const LEVEL = HOME[1]!;
/** 新玩家就能選的關：只有 1-1 */
export const OPEN = [HOME[0]!];

export const migrate = () => applyD1Migrations(env.DB, env.TEST_MIGRATIONS);

// ───────── 時間 ─────────
let skew = 0;
time.now = () => Date.now() + skew;
/** 伺服器時間往前跳；房間要等下一次收到訊息或計時器才會發現 */
export const skip = (ms: number): void => {
  skew += ms;
};
/** 時間過去，期間這些人照常送心跳（不然會被當成斷線） */
export async function pass(ms: number, clients: Client[]): Promise<void> {
  for (let left = ms; left > 0; left -= 5000) {
    skip(Math.min(left, 5000));
    for (const c of clients) await c.ping();
  }
}
export const sleep = (ms: number) => new Promise((done) => setTimeout(done, ms));

export async function until<T>(get: () => T, what = 'condition', ms = 2500): Promise<NonNullable<T>> {
  const end = Date.now() + ms;
  for (;;) {
    const value = get();
    if (value) return value as NonNullable<T>;
    if (Date.now() > end) throw new Error(`等不到：${what}`);
    await sleep(5);
  }
}

// ───────── API ─────────
export interface Player {
  id: string;
  key: string;
  name: string;
}

let count = 0;
export function newPlayer(name = `玩家${++count}`): Player {
  const bytes = crypto.getRandomValues(new Uint8Array(32));
  const key = btoa(String.fromCharCode(...bytes))
    .replaceAll('+', '-')
    .replaceAll('/', '_')
    .replaceAll('=', '');
  return { id: crypto.randomUUID(), key, name };
}

export interface Reply {
  status: number;
  body: Record<string, unknown>;
  headers: Headers;
}

export async function api(
  method: string,
  path: string,
  options: { as?: Player; body?: unknown; headers?: Record<string, string> } = {},
): Promise<Reply> {
  const headers: Record<string, string> = { ...options.headers };
  if (options.as) headers.authorization = `Bearer ${options.as.id}.${options.as.key}`;
  const init: RequestInit = { method, headers };
  if (options.body !== undefined) {
    init.body = typeof options.body === 'string' ? options.body : JSON.stringify(options.body);
  }
  const res = await exports.default.fetch(new Request(ORIGIN + path, init));
  const text = await res.text();
  return { status: res.status, body: text ? JSON.parse(text) : {}, headers: res.headers };
}

export async function register(player = newPlayer()): Promise<Player> {
  const res = await api('PUT', '/api/me', { as: player, body: { name: player.name, look: DEFAULT_LOOK } });
  if (res.status !== 200) throw new Error(`註冊失敗 ${res.status}`);
  return player;
}

export const signIn = (as: Player, login: unknown, mine?: boolean) =>
  api('POST', '/api/login', { as, body: { login, create: true, ...(mine === undefined ? {} : { mine }) } });

export const newRoom = async (): Promise<string> => (await api('POST', '/api/rooms')).body.code as string;

// ───────── 連線 ─────────
export class Client {
  readonly log: ServerMsg[] = [];
  readonly entities = new Map<string, Json>();
  readonly events: GameEvent[] = [];
  room: RoomState | null = null;
  clock: ClockInfo | null = null;
  me = -1;
  seat = '';
  /** 最後一個快照的 tick 與確認序號 */
  k = 0;
  ack = -1;
  error: ErrorCode | null = null;
  closed: number | null = null;

  private constructor(
    readonly ws: WebSocket,
    readonly player: Player,
  ) {}

  static async open(
    code: string,
    player = newPlayer(),
    query = '',
    headers: Record<string, string> = {},
  ): Promise<Client> {
    const res = await exports.default.fetch(
      new Request(`${ORIGIN}/room/${code}${query}`, { headers: { upgrade: 'websocket', ...headers } }),
    );
    if (!res.webSocket) throw new Error(`沒有連上：${res.status}`);
    const client = new Client(res.webSocket, player);
    client.ws.addEventListener('message', (e) => client.receive(JSON.parse(e.data as string)));
    client.ws.addEventListener('close', (e) => {
      client.closed = e.code;
    });
    client.ws.accept();
    return client;
  }

  /** 連線並進房 */
  static async join(code: string, player = newPlayer(), seat?: string, query = ''): Promise<Client> {
    const client = await Client.open(code, player, query);
    client.hello(seat);
    await until(() => client.me >= 0 || client.error, 'welcome');
    return client;
  }

  hello(seat?: string, version: number = NET.protocolVersion): void {
    this.send({
      t: 'join',
      v: version,
      pid: this.player.id,
      key: this.player.key,
      name: this.player.name,
      look: DEFAULT_LOOK,
      ...(seat ? { seat } : {}),
    });
  }

  private receive(msg: ServerMsg): void {
    this.log.push(msg);
    switch (msg.t) {
      case 'welcome':
        this.me = msg.me;
        this.seat = msg.seat;
        this.room = msg.room;
        this.clock = msg.clock;
        break;
      case 'room':
        this.room = msg.room;
        break;
      case 'clock':
        this.clock = msg.clock;
        break;
      case 'snap':
        this.k = msg.k;
        this.ack = msg.a;
        if (msg.d) applyPatch(this.entities, msg.d, msg.f === 1);
        this.events.push(...(msg.e ?? []));
        break;
      case 'err':
        this.error = msg.code;
        break;
    }
  }

  send(msg: ClientMsg): void {
    this.ws.send(JSON.stringify(msg));
  }

  /** 送一次心跳並等回應：確定伺服器已經處理完前面的訊息 */
  async ping(): Promise<void> {
    const c = Math.random();
    this.send({ t: 'ping', c, k: this.k });
    await until(() => this.log.some((m) => m.t === 'pong' && m.c === c), 'pong');
  }

  async phase(phase: RoomState['phase'], ms?: number): Promise<void> {
    await until(() => this.room?.phase === phase, `phase ${phase}`, ms);
  }

  async close(): Promise<void> {
    this.ws.close(1000, '');
    await sleep(20);
  }

  seatInfo(i: number) {
    return this.room?.seats.find((s) => s.i === i);
  }
}

// ───────── 直接操作房間 ─────────
export const stubOf = (code: string) => env.ROOMS.getByName(code);

/** 測試才需要看的內部狀態 */
export interface Inside {
  data: import('../../src/server/room/state.ts').RoomData | null;
  flow: { game: Game | null } | null;
  commit(): void;
  webSocketMessage(ws: WebSocket, raw: string): Promise<void>;
  webSocketClose(ws: WebSocket): Promise<void>;
}

export const inside = <T>(code: string, fn: (room: Inside, state: DurableObjectState) => T | Promise<T>) =>
  runInDurableObject(stubOf(code), (room: GameRoom, state) => fn(room as unknown as Inside, state));

export const gameOf = async (code: string): Promise<Entities> =>
  inside(code, (room) => room.flow?.game?.entities() ?? {});

/** 從大廳開始一關，跳過倒數，直到遊戲進行中 */
export async function play(code: string, clients: Client[], level = LEVEL): Promise<void> {
  const host = clients.find((c) => c.me === c.room?.host) ?? clients[0]!;
  // 直接指定關卡：解鎖另外測
  await inside(code, (room) => {
    room.data!.level = level;
    const before = Object.fromEntries(LEVELS.map((l) => [l.id, 1]));
    for (const p of Object.values(room.data!.progress)) Object.assign(p.stars, before);
  });
  host.send({ t: 'start' });
  await host.phase('loading');
  for (const c of clients) c.send({ t: 'loaded' });
  await host.phase('countdown');
  skip(3000);
  for (const c of clients) await c.ping();
  await host.phase('playing');
}

/** 把這一局直接跑到時間結束，並指定分數 */
export async function finish(code: string, clients: Client[], score?: number): Promise<void> {
  await inside(code, (room) => {
    const game = room.flow!.game!;
    while (!game.over) game.step();
    if (score !== undefined) Object.assign(game, { score });
    room.commit();
  });
  for (const c of clients) await c.phase('result');
  await until(() => clients.every((c) => c.room?.result?.save !== 'saving'), 'saved');
}
