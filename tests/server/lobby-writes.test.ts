import { evictDurableObject } from 'cloudflare:test';
import { beforeAll, describe, expect, it } from 'vitest';
import { SERVER } from '../../src/server/config.ts';
import { DEFAULT_LOOK } from '../../src/shared/look.ts';
import { Client, HOME, inside, migrate, newPlayer, newRoom, skip, stubOf } from './helpers.ts';

beforeAll(migrate);

/**
 * 大廳的 look / ready / pick 會改房間存檔。狀態沒變時不該再寫 SQLite；
 * 真的改了仍要立刻寫入，休眠或重啟後不能掉。
 */
const writes = { n: 0 };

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

describe('大廳操作的寫入', () => {
  it('相同的 look / ready / pick 重複送，不寫入房間存檔', async () => {
    const code = await newRoom();
    const host = await Client.join(code, newPlayer('房主'));
    const guest = await Client.join(code, newPlayer('客人'));
    await host.ping();
    await guest.ping();
    await count(code);
    writes.n = 0;

    const look = { name: guest.player.name, look: { ...DEFAULT_LOOK } };
    for (let i = 0; i < 20; i++) {
      guest.send({ t: 'look', ...look });
      guest.send({ t: 'ready', on: false });
      host.send({ t: 'pick', level: HOME[0]! });
    }
    await guest.ping();
    await host.ping();

    expect(writes.n).toBe(0);
    expect(guest.seatInfo(guest.me)).toMatchObject({ name: look.name, ready: false, look: DEFAULT_LOOK });
    expect(host.room?.level).toBe(HOME[0]);
  });

  it('真的改了 look / ready / pick 會寫入，休眠醒來仍在', async () => {
    const code = await newRoom();
    const host = await Client.join(code, newPlayer('房主'));
    const guest = await Client.join(code, newPlayer('客人'));
    await host.ping();
    await guest.ping();
    await count(code);
    writes.n = 0;

    const nextLook = { ...DEFAULT_LOOK, hat: 3 };
    guest.send({ t: 'look', name: '阿寶', look: nextLook });
    guest.send({ t: 'ready', on: true });
    await guest.ping();
    await host.ping();
    expect(writes.n).toBeGreaterThan(0);
    expect(host.seatInfo(guest.me)).toMatchObject({ name: '阿寶', ready: true, look: { hat: 3 } });

    writes.n = 0;
    guest.send({ t: 'look', name: '阿寶', look: nextLook });
    guest.send({ t: 'ready', on: true });
    host.send({ t: 'pick', level: host.room!.level });
    await guest.ping();
    await host.ping();
    expect(writes.n).toBe(0);

    for (let hat = 0; hat < 8; hat++) guest.send({ t: 'look', name: '阿寶', look: { ...nextLook, hat } });
    await guest.ping();
    await host.ping();
    expect(host.seatInfo(guest.me)?.look.hat).toBe(7);
    expect(writes.n).toBeLessThanOrEqual(1);

    skip(SERVER.lookSaveMs);
    await guest.ping();
    expect(writes.n).toBe(1);
    expect(await inside(code, (r) => (r as unknown as { timer: unknown }).timer)).toBeNull();

    await evictDurableObject(stubOf(code));
    await count(code);
    await host.ping();
    await guest.ping();
    expect(host.seatInfo(guest.me)).toMatchObject({ name: '阿寶', ready: true, look: { hat: 7 } });
    expect(await inside(code, (room) => room.data?.level)).toBe(HOME[0]);
  });

  it('大廳連續來回換造型會即時廣播，但合併寫入避免秒寫 30 次', async () => {
    const code = await newRoom();
    const host = await Client.join(code, newPlayer('房主'));
    const guest = await Client.join(code, newPlayer('客人'));
    await host.ping();
    await guest.ping();
    await count(code);
    writes.n = 0;

    for (let i = 0; i < 20; i++) {
      guest.send({ t: 'look', name: '阿寶', look: { ...DEFAULT_LOOK, hat: i % 8 } });
    }
    await guest.ping();
    await host.ping();
    // 廣播不延遲
    expect(host.seatInfo(guest.me)?.look.hat).toBe(19 % 8);
    // 20 次換造型只排一次合併寫入，還沒到時間前不瘋狂寫儲存
    expect(writes.n).toBe(0);

    skip(SERVER.lookSaveMs);
    await guest.ping();
    expect(writes.n).toBe(1);
    expect(await inside(code, (r) => (r as unknown as { timer: unknown }).timer)).toBeNull();

    await evictDurableObject(stubOf(code));
    await host.ping();
    await guest.ping();
    expect(host.seatInfo(guest.me)?.look.hat).toBe(19 % 8);
  });
});
