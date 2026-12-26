import { runDurableObjectAlarm } from 'cloudflare:test';
import { beforeAll, describe, expect, it } from 'vitest';
import { SERVER } from '../../src/server/config.ts';
import { NET, ROOM, TICK_MS } from '../../src/shared/config.ts';
import { RULES } from '../../src/shared/sim/rules.ts';
import {
  api,
  Client,
  gameOf,
  inside,
  migrate,
  newPlayer,
  newRoom,
  play,
  register,
  skip,
  stubOf,
  until,
} from './helpers.ts';

beforeAll(migrate);

const tickOf = (code: string) => inside(code, (room) => room.flow?.game?.tick ?? -1);

/**
 * 推進指定數量的遊戲 tick。
 * 因為 SERVER.maxCatchUpTicks 只有 5，每次只跳 4 * TICK_MS 並讓在線玩家 ping 一下，
 * 才能真的跑到掉手上的東西（dropHeldTicks = 200）與星線補償（compensateTicks = 200）。
 */
async function advanceTicks(code: string, ticks: number, online: Client[]): Promise<void> {
  const target = (await tickOf(code)) + ticks;
  while ((await tickOf(code)) < target) {
    skip(4 * TICK_MS);
    for (const c of online) await c.ping();
  }
}

/** 重連後推進至少一個快照週期讓差異（如解除缺人補償 g.easy）廣播出去，再暫停鎖定 tick 比對全體狀態 */
async function expectSynced(code: string, clients: Client[]): Promise<void> {
  await advanceTicks(code, NET.snapshotEveryTicks, clients);
  clients[0]!.send({ t: 'pause', on: true });
  await until(() => clients.every((c) => c.room?.pause), '暫停對齊狀態');
  for (const c of clients) await c.ping();
  const truth = await gameOf(code);
  for (const c of clients) expect(Object.fromEntries(c.entities)).toEqual(truth);
}

/** 讓指定座位走到最近的食材箱拿到一份食材 */
async function grabIngredient(code: string, client: Client, others: Client[]): Promise<void> {
  const boxId = await inside(code, (r) => {
    const game = r.flow!.game!;
    const boxes = game.map.stations.filter((s) => s.kind === 'box');
    return boxes[client.me % boxes.length]!.id;
  });
  client.send({ t: 'it', s: client.ack + 1, k: client.k, id: boxId });
  await until(() => client.ack >= 1, 'ack');
  const maxSteps = 200;
  for (let i = 0; i < maxSteps; i++) {
    const held = await inside(code, (r) => r.flow!.game!.chefs.get(client.me)?.hold ?? null);
    if (held) return;
    await advanceTicks(code, 4, [client, ...others]);
  }
  throw new Error(`seat ${client.me} 沒有拿到食材`);
}

describe('W7 伺服器端：單人斷線與 60 秒暫停規則（NETWORK.md §11.3）', () => {
  it('單人斷線 30 秒內回來：暫停、倒數後繼續、tick 不跳走', async () => {
    const code = await newRoom();
    const a = await Client.join(code, newPlayer('單人'));
    await play(code, [a]);
    await advanceTicks(code, 10, [a]);
    const beforeClose = await tickOf(code);

    await a.close();
    await until(async () => (await inside(code, (r) => r.data?.pause?.why)) === 'empty', '進入無人暫停');
    const pausedTick = await tickOf(code);
    expect(pausedTick).toBeGreaterThanOrEqual(beforeClose);
    skip(30_000);
    await runDurableObjectAlarm(stubOf(code));
    expect(await inside(code, (r) => r.data?.phase)).toBe('playing');
    expect(await tickOf(code)).toBe(pausedTick);

    const back = await Client.join(code, a.player, a.seat);
    expect(back.me).toBe(0);
    await until(() => back.room?.pause?.resumeAt, '開始繼續倒數');
    expect(await tickOf(code)).toBe(pausedTick);
    skip(ROOM.resumeMs);
    await back.ping();
    await until(() => back.room?.pause === null, '繼續遊戲');
    await advanceTicks(code, 4, [back]);
    expect(await tickOf(code)).toBeGreaterThanOrEqual(pausedTick + 4);
  });

  it('單人斷線超過 60 秒：結束這關回大廳，不寫入紀錄', async () => {
    const player = await register(newPlayer('斷線單人'));
    const code = await newRoom();
    const a = await Client.join(code, player);
    await play(code, [a]);
    await inside(code, (r) => {
      Object.assign(r.flow!.game!, { score: 300 });
    });

    await a.close();
    await until(async () => (await inside(code, (r) => r.data?.pause?.why)) === 'empty', '進入無人暫停');
    skip(NET.emptyPauseMs + 5000);
    await runDurableObjectAlarm(stubOf(code));

    expect(await inside(code, (r) => r.data?.phase)).toBe('lobby');
    expect(await inside(code, (r) => r.data?.result)).toBeNull();
    expect(await inside(code, (_, state) => state.storage.kv.get('game'))).toBeUndefined();
    const me = await api('GET', '/api/me', { as: player });
    expect(me.body.records).toEqual([]);
  });
});

describe('W7 伺服器端：背景 10 秒、60 秒、90 秒', () => {
  it('三人局一人切背景 10 秒：前 3 秒仍在線、之後離線但計時不停，回來恢復', async () => {
    const code = await newRoom();
    const [a, b, c] = [
      await Client.join(code, newPlayer('甲')),
      await Client.join(code, newPlayer('乙')),
      await Client.join(code, newPlayer('丙')),
    ];
    await play(code, [a, b, c]);

    c.send({ t: 'away', on: true });
    await c.ping();
    skip(NET.awayGraceMs - 1000);
    await a.ping();
    expect(a.seatInfo(2)?.on).toBe(true);

    skip(1500);
    await a.ping();
    await until(() => a.seatInfo(2)?.on === false, '丙離線');
    expect(a.room?.pause).toBeNull();

    // 等到合計 10 秒
    skip(7500);
    await a.ping();
    await b.ping();
    expect(a.room?.pause).toBeNull();

    c.send({ t: 'away', on: false });
    await c.ping();
    await until(() => a.seatInfo(2)?.on === true, '丙回到線上');
    const spawn = await inside(code, (r) => r.flow!.game!.map.spawns[0]!);
    c.send({ t: 'mv', s: 1, k: c.k, c: spawn });
    await until(() => c.ack === 1, '丙可繼續操作');
  });

  for (const awaySec of [60, 90]) {
    it(`三人局一人切背景 ${awaySec} 秒（連線未關但靜默）：隊友不停，回來重新連線接回原位`, async () => {
      const code = await newRoom();
      const [a, b, c] = [
        await Client.join(code, newPlayer('甲')),
        await Client.join(code, newPlayer('乙')),
        await Client.join(code, newPlayer('丙')),
      ];
      await play(code, [a, b, c]);

      c.send({ t: 'away', on: true });
      await c.ping();
      for (let elapsed = 0; elapsed < awaySec * 1000; elapsed += 5000) {
        skip(5000);
        await a.ping();
        await b.ping();
        expect(a.room?.pause).toBeNull();
      }
      // 超過 busy.drop (30s) 後伺服器會主動收掉靜默連線
      expect(a.seatInfo(2)?.on).toBe(false);
      expect(SERVER.silence.busy.drop).toBeLessThan(awaySec * 1000);

      const back = await Client.join(code, c.player, c.seat);
      expect(back.me).toBe(2);
      expect(back.room?.phase).toBe('playing');
      expect(back.room?.pause).toBeNull();
      await until(() => a.seatInfo(2)?.on === true, '丙重連回原位');
    });
  }

  it('單人切背景 10 秒：過 3 秒暫停，回來倒數繼續且 tick 不變', async () => {
    const code = await newRoom();
    const a = await Client.join(code, newPlayer('單人'));
    await play(code, [a]);
    await advanceTicks(code, 6, [a]);
    const tick = await tickOf(code);

    a.send({ t: 'away', on: true });
    await a.ping();
    skip(NET.awayGraceMs + 100);
    await a.ping();
    await until(() => a.room?.pause?.why === 'empty', '進入暫停');
    const pausedTick = await tickOf(code);
    expect(pausedTick).toBeGreaterThanOrEqual(tick);

    skip(10_000 - NET.awayGraceMs - 100);
    a.send({ t: 'away', on: false });
    await a.ping();
    await until(() => a.room?.pause?.resumeAt, '倒數繼續');
    expect(await tickOf(code)).toBe(pausedTick);
    skip(ROOM.resumeMs);
    await a.ping();
    await until(() => a.room?.pause === null, '繼續');
  });

  it('單人切背景 90 秒：滿 63 秒即結束回大廳且不寫紀錄', async () => {
    const player = await register(newPlayer('背景單人'));
    const code = await newRoom();
    const a = await Client.join(code, player);
    await play(code, [a]);
    await inside(code, (r) => {
      Object.assign(r.flow!.game!, { score: 250 });
    });

    a.send({ t: 'away', on: true });
    await a.ping();
    skip(NET.awayGraceMs + 100);
    await a.ping();
    await until(() => a.room?.pause?.why === 'empty', '進入暫停');

    skip(90_000 - NET.awayGraceMs);
    await runDurableObjectAlarm(stubOf(code));
    expect(await inside(code, (r) => r.data?.phase)).toBe('lobby');
    const me = await api('GET', '/api/me', { as: player });
    expect(me.body.records).toEqual([]);
  });
});

describe('W7 伺服器端：鎖螢幕 30 秒與 2 分鐘', () => {
  it('單人鎖螢幕 30 秒（背景＋斷線）：回來接回原位並倒數繼續', async () => {
    const code = await newRoom();
    const a = await Client.join(code, newPlayer('單人'));
    await play(code, [a]);
    a.send({ t: 'away', on: true });
    await a.close();
    await until(async () => (await inside(code, (r) => r.data?.pause?.why)) === 'empty', '進入暫停');
    skip(30_000);
    await runDurableObjectAlarm(stubOf(code));
    expect(await inside(code, (r) => r.data?.phase)).toBe('playing');

    const back = await Client.join(code, a.player, a.seat);
    expect(back.me).toBe(0);
    await until(() => back.room?.pause?.resumeAt, '倒數繼續');
    skip(ROOM.resumeMs);
    await back.ping();
    await until(() => back.room?.pause === null, '繼續');
  });

  it('雙人全員鎖螢幕 30 秒：雙雙回來接回原位繼續', async () => {
    const code = await newRoom();
    const [a, b] = [await Client.join(code), await Client.join(code)];
    await play(code, [a, b]);
    a.send({ t: 'away', on: true });
    b.send({ t: 'away', on: true });
    await a.close();
    await b.close();
    await until(async () => (await inside(code, (r) => r.data?.pause?.why)) === 'empty', '進入暫停');
    skip(30_000);
    await runDurableObjectAlarm(stubOf(code));
    expect(await inside(code, (r) => r.data?.phase)).toBe('playing');

    const backA = await Client.join(code, a.player, a.seat);
    const backB = await Client.join(code, b.player, b.seat);
    expect(backA.me).toBe(0);
    expect(backB.me).toBe(1);
    skip(ROOM.resumeMs);
    await backA.ping();
    await backB.ping();
    await until(() => backA.room?.pause === null && backB.room?.pause === null, '繼續');
  });

  it('雙人全員鎖螢幕 2 分鐘：這關結束回大廳，雙方皆不寫紀錄', async () => {
    const [pa, pb] = [await register(newPlayer('甲')), await register(newPlayer('乙'))];
    const code = await newRoom();
    const [a, b] = [await Client.join(code, pa), await Client.join(code, pb)];
    await play(code, [a, b]);
    await inside(code, (r) => {
      Object.assign(r.flow!.game!, { score: 400 });
    });

    a.send({ t: 'away', on: true });
    b.send({ t: 'away', on: true });
    await a.close();
    await b.close();
    skip(120_000);
    await runDurableObjectAlarm(stubOf(code));

    expect(await inside(code, (r) => r.data?.phase)).toBe('lobby');
    expect(await inside(code, (r) => r.data?.result)).toBeNull();
    expect((await api('GET', '/api/me', { as: pa })).body.records).toEqual([]);
    expect((await api('GET', '/api/me', { as: pb })).body.records).toEqual([]);

    const back = await Client.join(code, pa, a.seat);
    expect(back.room?.phase).toBe('lobby');
  });

  it('三人局一人鎖螢幕 30 秒：另兩人不停，回來接回原位', async () => {
    const code = await newRoom();
    const [a, b, c] = [await Client.join(code), await Client.join(code), await Client.join(code)];
    await play(code, [a, b, c]);

    b.send({ t: 'away', on: true });
    await b.close();
    await until(() => a.seatInfo(1)?.on === false, '乙離線');
    for (let t = 0; t < 30_000; t += 5000) {
      skip(5000);
      await a.ping();
      await c.ping();
      expect(a.room?.pause).toBeNull();
    }
    const back = await Client.join(code, b.player, b.seat);
    expect(back.me).toBe(1);
    expect(back.room?.phase).toBe('playing');
    expect(back.room?.pause).toBeNull();
  });
});

describe('W7 伺服器端：3–4 人局一人斷線與兩人同時斷線', () => {
  for (const crew of [3, 4]) {
    it(`${crew} 人局一人斷線：計時不停，回來接回原位`, async () => {
      const code = await newRoom();
      const clients: Client[] = [];
      for (let i = 0; i < crew; i++) clients.push(await Client.join(code));
      await play(code, clients);
      const stay = clients.slice(0, crew - 1);
      const gone = clients[crew - 1]!;

      const tick = await tickOf(code);
      await gone.close();
      await until(() => stay[0]!.seatInfo(gone.me)?.on === false, '隊友離線');
      expect(stay[0]!.room?.pause).toBeNull();
      await advanceTicks(code, 20, stay);
      expect(await tickOf(code)).toBeGreaterThanOrEqual(tick + 20);

      const back = await Client.join(code, gone.player, gone.seat);
      expect(back.me).toBe(gone.me);
      expect(await inside(code, (r) => r.flow!.game!.chefs.get(gone.me)!.off)).toBeNull();
    });

    it(`${crew} 人局兩人同時斷線：計時不停、星線開始補償、雙雙重連後狀態一致`, async () => {
      const code = await newRoom();
      const clients: Client[] = [];
      for (let i = 0; i < crew; i++) clients.push(await Client.join(code));
      await play(code, clients);
      const stay = clients.filter((_, i) => i !== 1 && i !== 2);
      const g1 = clients[1]!;
      const g2 = clients[2]!;
      const marksBefore = await inside(code, (r) => [...r.flow!.game!.marks]);

      await Promise.all([g1.close(), g2.close()]);
      await until(() => stay[0]!.seatInfo(1)?.on === false && stay[0]!.seatInfo(2)?.on === false, '兩人離線');
      expect(stay[0]!.room?.pause).toBeNull();
      expect(await inside(code, (r) => r.flow!.game!.chefs.get(1)!.off)).not.toBeNull();
      expect(await inside(code, (r) => r.flow!.game!.chefs.get(2)!.off)).not.toBeNull();

      await advanceTicks(code, RULES.compensateTicks + 60, stay);
      const marksAfter = await inside(code, (r) => [...r.flow!.game!.marks]);
      expect(marksAfter[2]!).toBeLessThan(marksBefore[2]!);

      const [b1, b2] = await Promise.all([
        Client.join(code, g1.player, g1.seat),
        Client.join(code, g2.player, g2.seat),
      ]);
      expect(b1.me).toBe(1);
      expect(b2.me).toBe(2);
      expect(await inside(code, (r) => r.flow!.game!.chefs.get(1)!.off)).toBeNull();
      expect(await inside(code, (r) => r.flow!.game!.chefs.get(2)!.off)).toBeNull();

      const spawn = await inside(code, (r) => r.flow!.game!.map.spawns[0]!);
      b1.send({ t: 'mv', s: 1, k: b1.k, c: spawn });
      b2.send({ t: 'mv', s: 1, k: b2.k, c: spawn });
      await until(() => b1.ack === 1 && b2.ack === 1, '兩人重連後操作確認');
      await expectSynced(code, [...stay, b1, b2]);
    }, 20_000);
  }
});

describe('W7 伺服器端：手上拿著東西時斷線', () => {
  it('拿食材斷線 5 秒（<10 秒）：重連後東西還在手上，檯面無複製品', async () => {
    const code = await newRoom();
    const [a, b] = [await Client.join(code), await Client.join(code)];
    await play(code, [a, b]);
    await grabIngredient(code, b, [a]);
    const heldBefore = await inside(code, (r) => r.flow!.game!.chefs.get(1)!.hold);
    expect(heldBefore).not.toBeNull();

    await b.close();
    await until(() => a.seatInfo(1)?.on === false, '乙離線');
    await advanceTicks(code, 100, [a]); // 5 秒

    const back = await Client.join(code, b.player, b.seat);
    await back.ping();
    await a.ping();
    expect(await inside(code, (r) => r.flow!.game!.chefs.get(1)!.hold)).toEqual(heldBefore);
    const countersWithFood = await inside(
      code,
      (r) => [...r.flow!.game!.kitchen.state.values()].filter((s) => s.i?.t === 'food').length,
    );
    expect(countersWithFood).toBe(0);
    await expectSynced(code, [a, back]);
  }, 15_000);

  it('拿食材斷線 11 秒（≥10 秒）：自動放檯面，隊友拿走後重連，無重複無遺失', async () => {
    const code = await newRoom();
    const [a, b] = [await Client.join(code), await Client.join(code)];
    await play(code, [a, b]);
    await grabIngredient(code, b, [a]);

    await b.close();
    await until(() => a.seatInfo(1)?.on === false, '乙離線');
    await advanceTicks(code, RULES.dropHeldTicks + 20, [a]);

    expect(await inside(code, (r) => r.flow!.game!.chefs.get(1)!.hold)).toBeNull();
    const droppedId = await inside(
      code,
      (r) =>
        r.flow!.game!.map.stations.find(
          (s) => s.kind === 'counter' && r.flow!.game!.kitchen.at(s.id).i?.t === 'food',
        )?.id,
    );
    expect(droppedId).toBeDefined();

    // 甲走過去把檯面上的食材拿起來
    a.send({ t: 'it', s: a.ack + 1, k: a.k, id: droppedId! });
    for (let i = 0; i < 60; i++) {
      const got = await inside(code, (r) => r.flow!.game!.chefs.get(0)!.hold);
      if (got) break;
      await advanceTicks(code, 4, [a]);
    }
    expect(await inside(code, (r) => r.flow!.game!.chefs.get(0)!.hold)).not.toBeNull();
    expect(await inside(code, (r) => r.flow!.game!.kitchen.at(droppedId!).i)).toBeNull();

    const back = await Client.join(code, b.player, b.seat);
    await back.ping();
    await a.ping();
    expect(await inside(code, (r) => r.flow!.game!.chefs.get(1)!.hold)).toBeNull();
    await expectSynced(code, [a, back]);
  }, 20_000);

  it('三人局兩人同時拿食材斷線 11 秒：兩份落於不同空檯面，無覆蓋無遺失', async () => {
    const code = await newRoom();
    const [a, b, c] = [await Client.join(code), await Client.join(code), await Client.join(code)];
    await play(code, [a, b, c]);
    await grabIngredient(code, b, [a, c]);
    await grabIngredient(code, c, [a, b]);

    await Promise.all([b.close(), c.close()]);
    await until(() => a.seatInfo(1)?.on === false && a.seatInfo(2)?.on === false, '乙丙離線');
    await advanceTicks(code, RULES.dropHeldTicks + 20, [a]);

    const summary = await inside(code, (r) => {
      const game = r.flow!.game!;
      return {
        bHold: game.chefs.get(1)!.hold,
        cHold: game.chefs.get(2)!.hold,
        counters: [...game.kitchen.state.values()].filter((s) => s.i?.t === 'food').length,
      };
    });
    expect(summary).toEqual({ bHold: null, cHold: null, counters: 2 });

    const [backB, backC] = await Promise.all([
      Client.join(code, b.player, b.seat),
      Client.join(code, c.player, c.seat),
    ]);
    await expectSynced(code, [a, backB, backC]);
  }, 20_000);
});
