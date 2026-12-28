import { beforeAll, describe, expect, it } from 'vitest';
import { LEVELS } from '../../src/shared/levels/index.ts';
import { RELEASE } from '../../src/shared/levels/release.ts';
import { Client, finish, inside, migrate, newRoom, play, TEST_BUILD, until } from './helpers.ts';

const OPEN = LEVELS.map((l) => l.id).filter((id) => !TEST_BUILD.soon.includes(id));

beforeAll(async () => {
  await migrate();
  Object.assign(RELEASE, TEST_BUILD);
});

describe('測試版的關卡（ADR-0048）', () => {
  it('新玩家一進房就能選 24 關，每一關都選得到（0.1.5.3）', async () => {
    const a = await Client.join(await newRoom());
    expect(a.room?.unlocked).toEqual(OPEN);
    expect(OPEN).toEqual([
      '4-1',
      '4-2',
      '4-3',
      '4-4',
      '4-5',
      '4-6',
      '5-1',
      '5-2',
      '5-3',
      '5-4',
      '5-5',
      '5-6',
      '1-1',
      '1-2',
      '1-3',
      '1-4',
      '1-5',
      '1-6',
      '2-1',
      '2-2',
      '2-3',
      '2-4',
      '2-5',
      '2-6',
    ]);
    for (const level of OPEN) {
      a.send({ t: 'pick', level });
      await a.ping();
      expect(a.room?.level).toBe(level);
    }
  });

  it('鎖住的 6 關（阿嬤 3-x）：直接送訊息也選不到，有舊紀錄也一樣', async () => {
    const code = await newRoom();
    const a = await Client.join(code);
    await inside(code, (room) => {
      const all = Object.fromEntries(LEVELS.map((l) => [l.id, 3]));
      Object.assign(room.data!.progress[a.player.id]!.stars, all);
    });
    for (const level of TEST_BUILD.soon) {
      a.send({ t: 'pick', level });
      await a.ping();
      expect(a.room?.level, level).toBe('4-1');
    }
  });

  it('房間停在鎖住的關：按開始不會開局', async () => {
    const code = await newRoom();
    const a = await Client.join(code);
    for (const level of TEST_BUILD.soon) {
      await inside(code, (room) => {
        room.data!.level = level;
      });
      a.send({ t: 'start' });
      await a.ping();
      expect(a.room?.phase, level).toBe('lobby');
    }
  });

  it('玩到一半那關被鎖住：再來一次改成回選關，停在能玩的關', async () => {
    const code = await newRoom();
    const a = await Client.join(code);
    Object.assign(RELEASE, { soon: [] });
    await play(code, [a], '3-5'); // 0.1.5.3 後仍鎖住的阿嬤關
    await finish(code, [a], 0);
    await a.phase('result');
    Object.assign(RELEASE, TEST_BUILD);
    a.send({ t: 'again' });
    await until(() => a.room?.phase === 'lobby', '回大廳');
    expect(OPEN).toContain(a.room?.level);
    a.send({ t: 'start' });
    await a.phase('loading');
  });

  it('沒鎖的關照樣可以再來一次', async () => {
    const code = await newRoom();
    const a = await Client.join(code);
    await play(code, [a], '4-2');
    await finish(code, [a], 0);
    await a.phase('result');
    a.send({ t: 'again' });
    await a.phase('loading');
    a.send({ t: 'loaded' });
    await a.phase('playing');
    expect(a.room?.level).toBe('4-2');
  });
});
