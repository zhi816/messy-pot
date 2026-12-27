import { afterEach, beforeAll, describe, expect, it } from 'vitest';
import { RELEASE } from '../../src/shared/levels/release.ts';
import { Client, finish, migrate, newRoom, play, TEST_BUILD } from './helpers.ts';

beforeAll(async () => {
  await migrate();
  Object.assign(RELEASE, TEST_BUILD);
});

afterEach(() => {
  Object.assign(RELEASE, TEST_BUILD);
});

/** 兩個人進同一房，玩完指定關卡停在結算 */
async function settled(level: string) {
  const code = await newRoom();
  const a = await Client.join(code);
  const b = await Client.join(code);
  await play(code, [a, b], level);
  await finish(code, [a, b], 0);
  expect(a.room).toMatchObject({ phase: 'result', level });
  return { code, a, b, run: a.room!.result!.run };
}

describe('問題 63：結算「下一關」由伺服器一次換關＋開始', () => {
  it('4-1 結束按下一關直接進 4-2；連點、別人按、舊訊息重送都只能前進一關', async () => {
    const { code, a, b, run } = await settled('4-1');

    // 不是房主的人按：不動
    b.send({ t: 'next', run });
    await b.ping();
    expect(a.room).toMatchObject({ phase: 'result', level: '4-1' });

    // 房主連點兩下：只前進一關，換關和開始一次完成（直接進今日菜單）
    a.send({ t: 'next', run });
    a.send({ t: 'next', run });
    await a.ping();
    await b.ping();
    expect(a.room).toMatchObject({ phase: 'loading', level: '4-2' });
    expect(b.room).toMatchObject({ phase: 'loading', level: '4-2' });

    // 斷線重連補送同一則舊訊息：還是不動
    a.send({ t: 'next', run });
    await a.ping();
    expect(a.room).toMatchObject({ phase: 'loading', level: '4-2' });

    a.send({ t: 'loaded' });
    b.send({ t: 'loaded' });
    await a.phase('playing');
    expect(a.room?.level).toBe('4-2');

    // 4-2 也結束後，舊結算的訊息不能再把人推到 4-3
    await finish(code, [a, b], 0);
    const run2 = a.room!.result!.run;
    expect(run2).not.toBe(run);
    a.send({ t: 'next', run });
    await a.ping();
    expect(a.room).toMatchObject({ phase: 'result', level: '4-2' });

    // 新結算的下一關照常可用
    a.send({ t: 'next', run: run2 });
    await a.ping();
    expect(a.room).toMatchObject({ phase: 'loading', level: '4-3' });
  });

  it('主題最後一關 4-6、5-6 沒有下一關', async () => {
    for (const level of ['4-6', '5-6']) {
      const { a, run } = await settled(level);
      a.send({ t: 'next', run });
      await a.ping();
      expect(a.room, level).toMatchObject({ phase: 'result', level });
    }
  });

  it('緊接的下一關還鎖著（即將開放）：不跳關、不開始', async () => {
    Object.assign(RELEASE, { soon: [...TEST_BUILD.soon, '4-2'] });
    const { a, run } = await settled('4-1');
    a.send({ t: 'next', run });
    await a.ping();
    expect(a.room).toMatchObject({ phase: 'result', level: '4-1' });
  });
});
