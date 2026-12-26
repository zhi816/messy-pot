import { evictDurableObject, runDurableObjectAlarm } from 'cloudflare:test';
import { beforeAll, describe, expect, it } from 'vitest';
import { NET, TICK_MS } from '../../src/shared/config.ts';
import { LEVELS } from '../../src/shared/levels/index.ts';
import {
  Client,
  finish,
  inside,
  migrate,
  newPlayer,
  newRoom,
  pass,
  play,
  register,
  skip,
  sleep,
  stubOf,
  until,
} from './helpers.ts';

beforeAll(migrate);

/**
 * 免費方案的用量（docs/tech/ARCHITECTURE.md）：房間醒著的時間與寫入的列數有每日上限。
 * 鍵值的 put、delete 和 setAlarm 都各算一列。
 */
const writes = { n: 0 };

/** 數這個房間寫了幾列。重啟後要再呼叫一次 */
const count = (code: string) =>
  inside(code, (_, { storage }) => {
    const { kv } = storage;
    for (const [target, name] of [
      [kv, 'put'],
      [kv, 'delete'],
      [storage, 'setAlarm'],
    ] as const) {
      const original = (target as unknown as Record<string, (...args: unknown[]) => unknown>)[name]!;
      Object.defineProperty(target, name, {
        configurable: true,
        value: (...args: unknown[]) => {
          writes.n++;
          return original.apply(target, args);
        },
      });
    }
  });

const timerOf = (code: string) => inside(code, (r) => (r as unknown as { timer: unknown }).timer);

describe('免費方案的用量', () => {
  it('四分鐘的一局寫入不到 150 列，不是每個 tick 都寫', { timeout: 30_000 }, async () => {
    const code = await newRoom();
    const clients = [await Client.join(code, await register()), await Client.join(code, await register())];
    await count(code);
    writes.n = 0;
    const level = LEVELS.find((l) => l.seconds === 240)!;
    await play(code, clients, level.id);
    for (let n = 0; clients[0]!.room?.phase !== 'result' && n < 2000; n++) {
      skip(4 * TICK_MS);
      await clients[n % 2]!.ping();
    }
    expect(await inside(code, (r) => r.flow!.game!.tick)).toBeGreaterThanOrEqual((230 * 1000) / TICK_MS);
    expect(writes.n).toBeGreaterThan(20); // 確定真的有數到
    expect(writes.n).toBeLessThan(150);
  });

  it('大廳、結算畫面、沒有人的房間都沒有計時器', async () => {
    const code = await newRoom();
    const [a, b] = [await Client.join(code), await Client.join(code)];
    expect(await timerOf(code)).toBeNull();
    await play(code, [a, b]);
    expect(await timerOf(code)).not.toBeNull();
    await finish(code, [a, b], 0);
    await sleep(20);
    expect(await timerOf(code)).toBeNull();
    a.send({ t: 'quit' });
    await a.phase('lobby');
    await play(code, [a, b]);
    // 全員切到背景：連線還在，但暫停中的房間可以休眠，60 秒由鬧鐘結束
    a.send({ t: 'away', on: true });
    b.send({ t: 'away', on: true });
    await b.ping();
    skip(NET.awayGraceMs);
    await a.ping();
    await until(() => a.room?.pause?.why === 'empty', '沒有人在，暫停');
    expect(await timerOf(code)).toBeNull();
    await evictDurableObject(stubOf(code));
    skip(NET.emptyPauseMs + 1000);
    expect(await runDurableObjectAlarm(stubOf(code))).toBe(true);
    await a.phase('lobby');

    a.send({ t: 'away', on: false });
    b.send({ t: 'away', on: false });
    await b.ping();
    await play(code, [a, b]);
    await a.close();
    await b.close();
    expect(await timerOf(code)).toBeNull();
  });

  it('大廳的心跳不寫入；休眠後醒來也不寫入、不重送畫面', async () => {
    const code = await newRoom();
    const a = await Client.join(code, newPlayer());
    await a.ping();
    await count(code);
    writes.n = 0;
    await pass(5 * 60_000, [a]);
    expect(writes.n).toBe(0);
    const heard = a.log.filter((m) => m.t !== 'pong').length;
    const alarm = await inside(code, (_, state) => state.storage.getAlarm());
    await evictDurableObject(stubOf(code));
    await count(code);
    await a.ping();
    await a.ping();
    expect(writes.n).toBe(0);
    expect(await inside(code, (_, state) => state.storage.getAlarm())).toBe(alarm);
    expect(a.log.filter((m) => m.t !== 'pong')).toHaveLength(heard);
  });
});
