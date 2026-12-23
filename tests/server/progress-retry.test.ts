import { env } from 'cloudflare:workers';
import { beforeAll, describe, expect, it } from 'vitest';
import { SERVER } from '../../src/server/config.ts';
import {
  api,
  Client,
  finish,
  HOME,
  inside,
  LEVEL,
  migrate,
  newPlayer,
  newRoom,
  OPEN,
  pass,
  register,
  signIn,
  skip,
  sleep,
  until,
} from './helpers.ts';

beforeAll(migrate);

const broken = {
  prepare: () => ({ bind: () => ({}) }),
  batch: () => Promise.reject(new Error('D1 down')),
} as unknown as D1Database;

/** 讓房間暫時看不到資料庫，模擬進房時 D1 逾時 */
const breakDb = (code: string) => inside(code, (r) => Object.assign(r, { env: { ...env, DB: broken } }));
const restoreDb = (code: string, db: D1Database = env.DB) =>
  inside(code, (r) => Object.assign(r, { env: db === env.DB ? env : { ...env, DB: db } }));

/** 數房間對 D1 的 batch 次數；loadMember 走這條。不能用 Proxy，D1 會讀私有欄位 */
function counted(db: D1Database): { db: D1Database; batches: () => number } {
  let n = 0;
  return {
    db: {
      prepare: db.prepare.bind(db),
      batch: (...args: Parameters<D1Database['batch']>) => {
        n++;
        return db.batch(...args);
      },
      exec: db.exec.bind(db),
      dump: db.dump.bind(db),
    } as D1Database,
    batches: () => n,
  };
}

const seatOf = (code: string, rawPid: string) =>
  inside(code, (r) => r.data!.seats.find((s) => s.rawPid === rawPid)!);

const progressOf = (code: string, pid: string) => inside(code, (r) => r.data!.progress[pid]);

async function waitPid(code: string, rawPid: string, pid: string): Promise<void> {
  const deadline = Date.now() + 2500;
  while ((await seatOf(code, rawPid)).pid !== pid && Date.now() < deadline) await sleep(10);
}

async function waitProgress(code: string, pid: string): Promise<void> {
  const deadline = Date.now() + 2500;
  while (!(await progressOf(code, pid)) && Date.now() < deadline) await sleep(10);
}

/** 資料庫掛掉時只能開本來就解鎖的 1-1 */
async function playOpen(code: string, clients: Client | Client[]): Promise<void> {
  const all = Array.isArray(clients) ? clients : [clients];
  const host = all.find((c) => c.me === c.room?.host) ?? all[0]!;
  host.send({ t: 'pick', level: HOME[0]! });
  host.send({ t: 'start' });
  await host.phase('loading');
  for (const c of all) c.send({ t: 'loaded' });
  await host.phase('countdown');
  await inside(code, (r) => {
    r.data!.startAt = 0;
    r.commit();
  });
  for (const c of all) await c.ping();
  await host.phase('playing');
}

const starterPid = (code: string, seat: number) =>
  inside(code, (r) => r.data!.run!.starters.find((s) => s.seat === seat)!.pid);

describe('補載入進度', () => {
  it('已合併的舊訪客：D1 恢復後改用合併後的 ID，之後不再重查', async () => {
    const owner = await register(newPlayer('本人'));
    await signIn(owner, 'retrykeep');
    const guest = await register(newPlayer('舊訪客'));
    expect((await signIn(guest, 'retrykeep', true)).status).toBe(200);

    const code = await newRoom();
    await breakDb(code);
    const c = await Client.join(code, guest);
    expect(c.me).toBe(0);
    expect(c.room?.unlocked).toEqual(OPEN);
    expect((await seatOf(code, guest.id)).pid).toBe(guest.id);
    expect(await progressOf(code, guest.id)).toBeUndefined();

    const meter = counted(env.DB);
    await restoreDb(code, meter.db);
    await pass(SERVER.dbRetryMs + 1000, [c]);
    await waitPid(code, guest.id, owner.id);

    const seat = await seatOf(code, guest.id);
    expect(seat.pid).toBe(owner.id);
    expect(await progressOf(code, owner.id)).toEqual({ stars: {}, fails: {} });
    const afterRetry = meter.batches();
    expect(afterRetry).toBeGreaterThan(0);

    await pass(SERVER.dbRetryMs + 1000, [c]);
    await c.ping();
    expect(meter.batches()).toBe(afterRetry);
    expect((await seatOf(code, guest.id)).pid).toBe(owner.id);
  });

  it('已合併且對方有星數：補上之後大廳解鎖下一關', async () => {
    const owner = await register();
    await signIn(owner, 'retrystar');
    const guest = await register();
    expect((await signIn(guest, 'retrystar', true)).status).toBe(200);

    const first = await newRoom();
    const played = await Client.join(first, owner);
    await playOpen(first, played);
    await finish(first, [played], 500);

    const code = await newRoom();
    await breakDb(code);
    const c = await Client.join(code, guest);
    expect(c.room?.unlocked).toEqual(OPEN);

    await restoreDb(code);
    await pass(SERVER.dbRetryMs + 1000, [c]);
    await until(() => c.room!.unlocked.includes(LEVEL), '解鎖下一關');
    expect((await seatOf(code, guest.id)).pid).toBe(owner.id);
    expect((await progressOf(code, owner.id))?.stars[HOME[0]!]).toBeGreaterThan(0);
  });

  it('D1 恢復後發現密鑰不對：斷線且不再重查', async () => {
    const real = await register();
    const fake = { ...real, key: newPlayer().key };
    const code = await newRoom();
    await breakDb(code);
    const c = await Client.join(code, fake);
    expect(c.me).toBe(0);

    const meter = counted(env.DB);
    await restoreDb(code, meter.db);
    skip(SERVER.dbRetryMs + 1000);
    c.send({ t: 'ping', c: 1, k: 0 });
    await until(() => c.closed, 'auth closed');
    expect(c.error).toBe('auth');
    const afterDeny = meter.batches();
    expect(afterDeny).toBeGreaterThan(0);

    await sleep(20);
    expect(meter.batches()).toBe(afterDeny);
  });

  it('還沒註冊的人：補上空進度後停止重查', async () => {
    const guest = newPlayer();
    const code = await newRoom();
    await breakDb(code);
    const c = await Client.join(code, guest);
    expect(await progressOf(code, guest.id)).toBeUndefined();

    const meter = counted(env.DB);
    await restoreDb(code, meter.db);
    await pass(SERVER.dbRetryMs + 1000, [c]);
    await waitProgress(code, guest.id);
    expect(await progressOf(code, guest.id)).toEqual({ stars: {}, fails: {} });
    const afterRetry = meter.batches();
    expect(afterRetry).toBeGreaterThan(0);

    await pass(SERVER.dbRetryMs + 1000, [c]);
    await c.ping();
    expect(meter.batches()).toBe(afterRetry);
    expect((await seatOf(code, guest.id)).pid).toBe(guest.id);
  });

  it('關卡中才對上合併身分：結束時仍算同一人，紀錄寫進合併後的帳號', async () => {
    const owner = await register();
    await signIn(owner, 'retryrun');
    const guest = await register();
    expect((await signIn(guest, 'retryrun', true)).status).toBe(200);

    const code = await newRoom();
    await breakDb(code);
    const c = await Client.join(code, guest);
    await playOpen(code, c);

    await restoreDb(code);
    await pass(SERVER.dbRetryMs + 1000, [c]);
    await waitPid(code, guest.id, owner.id);
    expect((await seatOf(code, guest.id)).pid).toBe(owner.id);

    await finish(code, [c], 500);
    expect(c.room?.result?.save).toBe('saved');
    const records = (await api('GET', '/api/me', { as: owner })).body.records as {
      level: string;
      score: number;
    }[];
    expect(records).toMatchObject([{ level: HOME[0], score: 500 }]);
  });

  it('D1 仍連不上：繼續留在房間，之後恢復才補進度', async () => {
    const p = await register();
    const first = await newRoom();
    const played = await Client.join(first, p);
    await playOpen(first, played);
    await finish(first, [played], 500);

    const code = await newRoom();
    await breakDb(code);
    const c = await Client.join(code, p);
    expect(c.room?.unlocked).toEqual(OPEN);
    await pass(SERVER.dbRetryMs + 1000, [c]);
    expect(c.closed).toBeNull();
    expect(c.room?.unlocked).toEqual(OPEN);
    expect(await progressOf(code, p.id)).toBeUndefined();

    await restoreDb(code);
    await pass(SERVER.dbRetryMs + 1000, [c]);
    await until(() => c.room!.unlocked.includes(LEVEL), '恢復後解鎖');
    expect((await progressOf(code, p.id))?.stars[HOME[0]!]).toBeGreaterThan(0);
  });

  it('補上合併身分後，舊訪客憑證重連仍坐回原位', async () => {
    const owner = await register();
    await signIn(owner, 'retryback');
    const guest = await register();
    expect((await signIn(guest, 'retryback', true)).status).toBe(200);

    const code = await newRoom();
    await breakDb(code);
    const c = await Client.join(code, guest);
    const seat = c.me;
    await restoreDb(code);
    await pass(SERVER.dbRetryMs + 1000, [c]);
    await waitPid(code, guest.id, owner.id);

    await c.close();
    const back = await Client.join(code, guest);
    expect(back.me).toBe(seat);
    expect((await seatOf(code, guest.id)).pid).toBe(owner.id);
  });

  it('原本的人離開、座位被接手後才合併：開局名單仍是原本那個人', async () => {
    const owner = await register();
    await signIn(owner, 'retrystarter');
    const guest = await register();
    expect((await signIn(guest, 'retrystarter', true)).status).toBe(200);

    const code = await newRoom();
    const starters = await Promise.all([0, 1, 2, 3].map(() => Client.join(code)));
    await playOpen(code, starters);
    const left = starters[0]!;
    const leftPid = left.player.id;
    const leftSeat = left.me;
    left.send({ t: 'leave' });
    await until(() => starters[1]!.seatInfo(leftSeat)?.on === false, '原本的人離開');
    expect(await starterPid(code, leftSeat)).toBe(leftPid);

    await breakDb(code);
    const taker = await Client.join(code, guest);
    expect(taker.me).toBe(leftSeat);
    expect((await seatOf(code, guest.id)).pid).toBe(guest.id);

    await restoreDb(code);
    await pass(SERVER.dbRetryMs + 1000, [...starters.slice(1), taker]);
    await waitPid(code, guest.id, owner.id);
    expect((await seatOf(code, guest.id)).pid).toBe(owner.id);
    expect(await starterPid(code, leftSeat)).toBe(leftPid);
  });
});
