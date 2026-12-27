import { beforeAll, describe, expect, it } from 'vitest';
import { Client, HOME, migrate, newPlayer, newRoom, play, until } from './helpers.ts';

beforeAll(migrate);

/** 問題 64：暫停時場上每個人都能回選關，不只房主 */
describe('問題 64：暫停時回選關', () => {
  it('非房主暫停後回選關：全部人一起回、房間座位保留、不記成績、選關仍只有房主', async () => {
    const code = await newRoom();
    const a = await Client.join(code);
    const b = await Client.join(code);
    await play(code, [a, b]);
    expect(a.room?.host).toBe(a.me);
    expect(b.room?.host).not.toBe(b.me);

    // 沒暫停時非房主直接送回選關：不動（畫面上也只有暫停時才有這顆按鈕）
    b.send({ t: 'quit' });
    await b.ping();
    await a.ping();
    expect(a.room?.phase).toBe('playing');

    // 非房主按暫停，再回選關：全部人一起回選關
    b.send({ t: 'pause', on: true });
    await until(() => a.room?.pause && b.room?.pause, '暫停');
    b.send({ t: 'quit' });
    await until(() => a.room?.phase === 'lobby' && b.room?.phase === 'lobby', '一起回選關');
    expect(a.room?.seats).toHaveLength(2);
    expect(b.room?.seats).toHaveLength(2);
    expect(a.room?.result ?? null).toBeNull();
    expect(a.room?.pause).toBeNull();
    expect(a.room?.level).toBe(HOME[1]);

    // 回選關後選哪一關仍由房主決定
    b.send({ t: 'pick', level: HOME[2]! });
    await b.ping();
    await a.ping();
    expect(a.room?.level).toBe(HOME[1]);
    a.send({ t: 'pick', level: HOME[2]! });
    await until(() => b.room?.level === HOME[2], '房主選關');
  });

  it('房主暫停後回選關照常可用', async () => {
    const code = await newRoom();
    const a = await Client.join(code);
    const b = await Client.join(code);
    await play(code, [a, b]);
    a.send({ t: 'pause', on: true });
    await until(() => b.room?.pause, '暫停');
    a.send({ t: 'quit' });
    await until(() => a.room?.phase === 'lobby' && b.room?.phase === 'lobby', '一起回選關');
    expect(a.room?.seats).toHaveLength(2);
    expect(a.room?.result ?? null).toBeNull();
  });

  it('還沒進場（中途加入等待）的人暫停時也不能回選關', async () => {
    const code = await newRoom();
    const a = await Client.join(code);
    const b = await Client.join(code);
    await play(code, [a, b]);
    const late = await Client.join(code, newPlayer('晚到'));
    await late.ping();
    expect(late.seatInfo(late.me)?.wait).toBe(true);

    a.send({ t: 'pause', on: true });
    await until(() => late.room?.pause, '暫停');
    late.send({ t: 'quit' });
    await late.ping();
    await a.ping();
    expect(a.room?.phase).toBe('playing');
    expect(a.room?.pause).not.toBeNull();

    // 場上的人按就真的回去，等待的人座位也保留、下一關一起玩
    b.send({ t: 'quit' });
    await until(() => a.room?.phase === 'lobby' && late.room?.phase === 'lobby', '一起回選關');
    expect(a.room?.seats).toHaveLength(3);
    expect(late.seatInfo(late.me)?.wait).toBeUndefined();
  });
});
