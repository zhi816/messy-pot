import { beforeAll, describe, expect, it } from 'vitest';
import { TICK_MS } from '../../src/shared/config.ts';
import { levelById } from '../../src/shared/levels/index.ts';
import { Bot } from '../helpers/bot.ts';
import {
  api,
  Client,
  gameOf,
  inside,
  LEVEL,
  migrate,
  newPlayer,
  newRoom,
  play,
  register,
  skip,
  until,
} from './helpers.ts';

beforeAll(migrate);

describe('整關走一遍', () => {
  /**
   * 兩個機器人只看自己收到的快照、只送真的協定訊息，把一關從頭煮到尾。
   * 伺服器時間往前跳，所以幾分鐘的關卡只花幾秒。
   */
  it('兩個機器人透過 WebSocket 煮完一關：出過餐、拿到星星、寫進紀錄', { timeout: 60_000 }, async () => {
    const [p, q] = [await register(newPlayer('機器人甲')), await register(newPlayer('機器人乙'))];
    const code = await newRoom();
    const clients = [await Client.join(code, p), await Client.join(code, q)];
    await play(code, clients);
    const level = levelById(LEVEL)!;
    const map = await inside(code, (r) => r.flow!.game!.map);
    const bots = clients.map((c) => ({ c, bot: new Bot(c.me, level), seq: 0, wait: 0 }));

    const over = () => clients[0]!.room?.phase === 'result';
    for (let n = 0; n < 6000 && !over(); n++) {
      skip(4 * TICK_MS);
      for (const b of bots) {
        await b.c.ping();
        if (over() || --b.wait > 0 || b.c.ack < b.seq) continue;
        const id = b.bot.think({ level, map, tick: b.c.k, entities: b.c.entities });
        if (!id) continue;
        b.c.send({ t: 'it', s: ++b.seq, k: b.c.k, id });
        b.wait = 2;
      }
    }
    expect(over()).toBe(true);
    await until(() => clients.every((c) => c.room?.result?.save === 'saved'), '寫入紀錄');

    const result = clients[0]!.room!.result!;
    expect(result.served).toBeGreaterThan(3);
    expect(result.stars).toBeGreaterThanOrEqual(1);
    expect(clients[1]!.room!.result).toEqual(result);
    // 沒有任何人因為正常的操作量被限流
    for (const c of clients) expect(c.error).toBeNull();
    // 一路只套用差異，最後的畫面仍與伺服器一致
    const truth = await gameOf(code);
    for (const c of clients) expect(Object.fromEntries(c.entities)).toEqual(truth);
    for (const who of [p, q]) {
      expect((await api('GET', '/api/me', { as: who })).body.records).toMatchObject([
        { level: LEVEL, stars: result.stars, score: result.score, crew: 2 },
      ]);
    }
  });
});
