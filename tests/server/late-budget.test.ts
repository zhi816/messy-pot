import { env } from 'cloudflare:test';
import { beforeAll, describe, expect, it } from 'vitest';
import { TICK_MS } from '../../src/shared/config.ts';
import { levelById } from '../../src/shared/levels/index.ts';
import { Bot } from '../helpers/bot.ts';
import { Client, inside, migrate, newPlayer, newRoom, play, register, skip, until } from './helpers.ts';

beforeAll(migrate);

const LATE_LEVELS = ['3-6', '1-6', '4-6', '5-6'] as const;
/** 一局的寫入隨局長增加：4 分鐘上限 150 列（免費額度每天 100,000 列），加長的關卡按比例（問題 105） */
const writeBudget = (id: string) => Math.ceil((150 * levelById(id)!.seconds) / 240);

/** 數房間 DO storage 寫入列數（put / delete / setAlarm 各算一列） */
const attachWriteCounter = (code: string, counter: { n: number }) =>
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
          counter.n++;
          return original.apply(target, args);
        },
      });
    }
  });

const timerOf = (code: string) => inside(code, (r) => (r as unknown as { timer: unknown }).timer);

async function countTableRows(table: 'runs' | 'level_records'): Promise<number> {
  const row = await env.DB.prepare(`SELECT COUNT(*) AS n FROM ${table}`).first<{ n: number }>();
  return Number(row?.n ?? 0);
}

const msgBytes = (msg: unknown): number => new TextEncoder().encode(JSON.stringify(msg)).length;

async function runFourPlayerLevel(levelId: string, withDisconnect: boolean) {
  const players = [];
  for (let i = 0; i < 4; i++) players.push(await register(newPlayer(`機器人${i + 1}`)));
  const code = await newRoom();
  const clients: Client[] = [];
  for (const p of players) clients.push(await Client.join(code, p));

  const sentCounts = [0, 0, 0, 0];
  const trackSend = (c: Client, idx: number) => {
    const orig = c.send.bind(c);
    c.send = (m) => {
      sentCounts[idx] = (sentCounts[idx] ?? 0) + 1;
      orig(m);
    };
  };
  for (const [i, c] of clients.entries()) trackSend(c, i);

  const writes = { n: 0 };
  await attachWriteCounter(code, writes);
  const runsBefore = await countTableRows('runs');
  const recordsBefore = await countTableRows('level_records');

  const level = levelById(levelId)!;
  await play(code, clients, levelId);
  const map = await inside(code, (r) => r.flow!.game!.map);
  const bots = clients.map((c, i) => ({ c, i, bot: new Bot(c.me, level), seq: 0, wait: 0, off: false }));

  // 清除大廳階段的訊息紀錄，只量這局遊戲中到結算收完
  const startLogLen = clients.map((c) => c.log.length);
  const startSent = [...sentCounts];
  const activeStartMs = Date.now();
  let disconnectDone = false;
  let reconnected = false;
  let reconnectStart = 0;
  let catchupBytes = 0;
  let reconnectClient: Client | null = null;
  const savedSeat = clients[3]!.seat;

  const over = () => clients[0]!.room?.phase === 'result';
  for (let n = 0; n < 3000 && !over(); n++) {
    skip(4 * TICK_MS);
    const curTick = clients[0]!.k;

    // 選一關中途讓 4 號玩家斷線 15 秒再重連，量補快照大小
    if (withDisconnect && !disconnectDone && curTick >= 400) {
      disconnectDone = true;
      reconnectStart = curTick;
      bots[3]!.off = true;
      await clients[3]!.close();
    } else if (withDisconnect && disconnectDone && !reconnected && curTick >= reconnectStart + 300) {
      reconnected = true;
      reconnectClient = await Client.join(code, players[3]!, savedSeat);
      trackSend(reconnectClient, 3);
      // 完整快照在進房回應之後才到，機器忙的時候會慢一點，要等到它來
      const full = () => reconnectClient!.log.find((m) => m.t === 'snap' && m.f === 1);
      await until(() => full() !== undefined, '重連後的完整快照');
      catchupBytes = msgBytes(full());
      clients[3] = reconnectClient;
      bots[3] = {
        c: reconnectClient,
        i: 3,
        bot: new Bot(reconnectClient.me, level),
        seq: 0,
        wait: 0,
        off: false,
      };
    }

    // 四個人一起等回音；一個一個等，光是等待就佔掉整份測試大半的時間
    const online = bots.filter((b) => !b.off);
    await Promise.all(online.map((b) => b.c.ping()));
    for (const b of online) {
      if (over() || --b.wait > 0 || b.c.ack < b.seq) continue;
      const view = { level, map, tick: b.c.k, entities: b.c.entities };
      // 帶位關（1-6）要有人帶位。少了這一步只有一人組會自動入座，整局沒抽到一人組就出 0 份
      const act = b.bot.thinkSeat(view);
      if (act) {
        const k = b.c.k;
        if (act.do === 'seat') b.c.send({ t: 'seat', s: ++b.seq, k, gid: act.gid, tid: act.tid });
        else if (act.do === 'walk') b.c.send({ t: 'mv', s: ++b.seq, k, c: act.cell });
        else if (act.do === 'lead') {
          if (act.cell !== null) b.c.send({ t: 'mv', s: ++b.seq, k, c: act.cell });
          b.c.send({ t: 'lead', s: ++b.seq, k, gid: act.gid, on: act.on });
        }
        b.wait = 2;
        continue;
      }
      const id = b.bot.think(view);
      if (!id) continue;
      b.c.send({ t: 'it', s: ++b.seq, k: b.c.k, id });
      b.wait = 2;
    }
  }

  expect(over()).toBe(true);
  await until(
    () => clients.filter((_, i) => !bots[i]!.off).every((c) => c.room?.result?.save === 'saved'),
    '寫入紀錄',
  );
  const timerAfter = await timerOf(code);
  const wallMs = Date.now() - activeStartMs;
  const gameTick = await inside(code, (r) => r.flow!.game!.tick);
  const runsDelta = (await countTableRows('runs')) - runsBefore;
  const recordsDelta = (await countTableRows('level_records')) - recordsBefore;

  // 統計每台收到的訊息數與位元組
  const recvMsgs = clients.map((c, i) =>
    i === 3 && reconnected ? c.log.length : c.log.length - startLogLen[i]!,
  );
  const recvBytes = clients.map((c, i) => {
    const slice = i === 3 && reconnected ? c.log : c.log.slice(startLogLen[i]!);
    return slice.reduce((sum, m) => sum + msgBytes(m), 0);
  });
  const totalInMsgs = sentCounts.reduce((s, v, i) => s + (v - startSent[i]!), 0);
  const totalRecvKb = recvBytes.reduce((s, b) => s + b, 0) / 1024;
  const maxRecvKb = Math.max(...recvBytes) / 1024;
  const avgRecvMsgs = recvMsgs.reduce((s, m) => s + m, 0) / 4;
  const result = clients[0]!.room!.result!;

  console.log(
    `[W36] ${levelId}${withDisconnect ? ' (+15s斷線)' : ''}: ` +
      `tick=${gameTick} (${((gameTick * TICK_MS) / 1000).toFixed(0)}s, sim=${wallMs}ms) ` +
      `score=${result.score} stars=${result.stars} served=${result.served} | ` +
      `DO寫入=${writes.n} D1新增=${runsDelta}runs+${recordsDelta}rec | ` +
      `上行WS=${totalInMsgs}則 下行平均=${avgRecvMsgs.toFixed(0)}則/人 最大=${maxRecvKb.toFixed(1)}KB/人 合計=${totalRecvKb.toFixed(1)}KB` +
      (withDisconnect ? ` | 斷線重連完整快照=${(catchupBytes / 1024).toFixed(2)}KB` : ''),
  );

  for (const c of clients) await c.close();
  return {
    levelId,
    gameSec: Math.round((gameTick * TICK_MS) / 1000),
    doWrites: writes.n,
    runsDelta,
    recordsDelta,
    totalInMsgs,
    maxRecvKb,
    totalRecvKb,
    catchupBytes,
    timerAfter,
    served: result.served,
    score: result.score,
    stars: result.stars,
  };
}

describe('W36：後期關卡四人免費額度實測', () => {
  it.each(LATE_LEVELS)(
    '%s 四人玩完整局：DO 寫入照局長不超過每 4 分鐘 150 列、結算後無計時器',
    { timeout: 60_000 },
    async (levelId) => {
      const stats = await runFourPlayerLevel(levelId, false);
      // 機器人要真的有在做事，量到的寫入和流量才算數。只靠自動入座時 1-6 最多 4 份
      expect(stats.served).toBeGreaterThanOrEqual(5);
      expect(stats.doWrites).toBeGreaterThan(10);
      expect(stats.doWrites).toBeLessThan(writeBudget(levelId));
      expect(stats.runsDelta).toBe(1);
      expect(stats.recordsDelta).toBe(4);
      expect(stats.timerAfter).toBeNull();
    },
  );

  it('5-6 四人中途斷線 15 秒再重連：補資料快照小、DO 寫入仍在局長比例的上限內', {
    timeout: 60_000,
  }, async () => {
    const stats = await runFourPlayerLevel('5-6', true);
    expect(stats.doWrites).toBeGreaterThan(10);
    expect(stats.doWrites).toBeLessThan(writeBudget('5-6'));
    expect(stats.catchupBytes).toBeGreaterThan(0);
    expect(stats.catchupBytes).toBeLessThan(32 * 1024);
    expect(stats.timerAfter).toBeNull();
  });
});
