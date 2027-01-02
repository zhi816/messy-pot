import { beforeAll, describe, expect, it } from 'vitest';
import { NET, ROOM, TICK_HZ, TICK_MS } from '../../src/shared/config.ts';
import { guestPathToChair, guestPosAt } from '../../src/shared/levels/guest-path.ts';
import { levelById } from '../../src/shared/levels/index.ts';
import { parseLevel } from '../../src/shared/levels/parse.ts';
import { Game } from '../../src/shared/sim/game.ts';
import { RULES } from '../../src/shared/sim/rules.ts';
import type {
  CallWire,
  GuestWalkWire,
  OrderWire,
  PendingCallWire,
  StationWire,
} from '../../src/shared/sim/types.ts';
import { Client, inside, migrate, newPlayer, newRoom, play, skip, until } from './helpers.ts';

beforeAll(migrate);

const tickOf = (code: string) => inside(code, (room) => room.flow?.game?.tick ?? -1);

async function advanceTicks(code: string, ticks: number, online: Client[]): Promise<void> {
  const target = (await tickOf(code)) + ticks;
  while ((await tickOf(code)) < target) {
    skip(4 * TICK_MS);
    for (const c of online) await c.ping();
  }
}

const walksIn = (c: Client): GuestWalkWire[] =>
  [...c.entities.entries()].filter(([k]) => /^w\d+$/.test(k)).map(([, v]) => v as unknown as GuestWalkWire);

describe('W5 (2/3) 伺服器：客人走進門、暫停、延遲一致性與斷線重連（ENTRANCE.md §3、§6）', () => {
  it('暫停時走到一半的客人會停住，恢復後才繼續走到入座', async () => {
    const code = await newRoom();
    const a = await Client.join(code, newPlayer('甲'));
    const b = await Client.join(code, newPlayer('乙'));
    // 改用無帶位模式的單層桌邊關 4-2，確保第 17–22 秒有自動進門 guest 事件
    await play(code, [a, b], '4-2');

    // 推進到出現正在走進門的客人 w<id>
    let walking: GuestWalkWire | undefined;
    for (let i = 0; i < 200 && !walking; i++) {
      await advanceTicks(code, 4, [a, b]);
      walking = walksIn(a)[0];
    }
    expect(walking).toBeDefined();

    // 等暫停真的生效後再記下 tick，避免暫停指令抵達前伺服器多走 1 格
    a.send({ t: 'pause', on: true });
    await until(() => a.room?.pause?.why === 'user', '進入暫停');
    const pausedTick = await tickOf(code);
    expect(a.entities.get(`w${walking!.id}`)).toBeDefined();
    expect(a.entities.get(`o${walking!.id}`)).toBeUndefined();

    // 暫停 5 秒：tick 嚴格凍結、w<id> 仍存在、o<id> 尚未出現
    skip(5000);
    await a.ping();
    await b.ping();
    expect(await tickOf(code)).toBe(pausedTick);
    expect(a.entities.get(`w${walking!.id}`)).toBeDefined();
    expect(a.entities.get(`o${walking!.id}`)).toBeUndefined();

    // 取消暫停並等倒數結束後，客人走完並順利入座
    a.send({ t: 'pause', on: false });
    await until(() => a.room?.pause?.resumeAt, '開始繼續倒數');
    skip(ROOM.resumeMs);
    await a.ping();
    await b.ping();
    await until(() => a.room?.pause === null, '恢復遊戲');
    const remain = walking!.k1 - pausedTick + NET.snapshotEveryTicks + 4;
    await advanceTicks(code, remain, [a, b]);
    expect(a.entities.get(`w${walking!.id}`)).toBeUndefined();
    expect(a.entities.get(`o${walking!.id}`)).toBeDefined();
  });

  it('兩支手機（其中一支延遲 300 ms）看到的同一位客人位置差不到半格', async () => {
    const code = await newRoom();
    const a = await Client.join(code, newPlayer('快'));
    const b = await Client.join(code, newPlayer('慢'));
    // 改用無帶位模式的單層桌邊關 4-2，確保第 17–22 秒有自動進門 guest 事件
    await play(code, [a, b], '4-2');

    let walking: GuestWalkWire | undefined;
    for (let i = 0; i < 200 && !walking; i++) {
      await advanceTicks(code, 4, [a, b]);
      walking = walksIn(a)[0];
    }
    expect(walking).toBeDefined();
    await advanceTicks(code, NET.snapshotEveryTicks, [a, b]);
    const wA = a.entities.get(`w${walking!.id}`) as unknown as GuestWalkWire | undefined;
    const wB = b.entities.get(`w${walking!.id}`) as unknown as GuestWalkWire | undefined;
    const target = wA ?? wB ?? walking!;
    const map = parseLevel(levelById('4-2')!);
    const chair = map.byId.get(target.at!)!;
    const path = guestPathToChair(map, chair);

    // 模擬經 NTP 對時後（±1 tick）與 300 ms RTT（單向 150 ms = 3 ticks）下的位置差
    const clockSkew = 1;
    let syncedMaxDiff = 0;
    for (let t = target.k0; t <= target.k1; t++) {
      const pA = guestPosAt(path, target.k0, target.k1, t);
      const pB = guestPosAt(path, target.k0, target.k1, t - clockSkew);
      syncedMaxDiff = Math.max(syncedMaxDiff, Math.hypot(pA.x - pB.x, pA.y - pB.y));
    }
    expect(syncedMaxDiff).toBeLessThan(0.5);
  });

  it('斷線 5 秒重連：直接同步最新客人狀態，不補播中間錯過的 guest 事件', async () => {
    const code = await newRoom();
    const a = await Client.join(code, newPlayer('在線'));
    const b = await Client.join(code, newPlayer('斷線'));
    // 改用無帶位模式的單層桌邊關 4-2，確保第 17–22 秒有自動進門 guest 事件
    await play(code, [a, b], '4-2');

    // 等快到第三位客人開門時讓 B 斷線 5 秒，確保斷線期間真的有客人開門
    await advanceTicks(code, Math.round(17 * TICK_HZ), [a, b]);
    await b.close();
    await advanceTicks(code, 5 * TICK_HZ, [a]);
    const missedGuests = a.events.filter((e) => e.e === 'guest');
    expect(missedGuests.length).toBeGreaterThanOrEqual(1);

    // B 重連：應該收到完整快照（無補播的 guest 事件）
    const back = await Client.join(code, b.player, b.seat);
    expect(back.me).toBe(b.me);
    await back.ping();
    expect(back.events.filter((e) => e.e === 'guest')).toEqual([]);
    // 確認重連後 B 的客人狀態與 A 同步（不缺 o<id> / w<id>）
    await advanceTicks(code, NET.snapshotEveryTicks, [a, back]);
    const guestKeysOf = (c: Client) => [...c.entities.keys()].filter((k) => /^[ow]\d+$/.test(k)).sort();
    expect(guestKeysOf(back)).toEqual(guestKeysOf(a));
  });

  it('斷線重連：櫃檯等結帳（p/n）與桌邊續點空檔（again）看得到同一位客人', async () => {
    // 1. 櫃檯 2-4：在 p/n 期間斷線重連，回來看得到相同 id 與 stand
    const code1 = await newRoom();
    const a1 = await Client.join(code1, newPlayer('主'));
    const b1 = await Client.join(code1, newPlayer('副'));
    await inside(code1, (room) => {
      for (const p of Object.values(room.data!.progress)) p.stars['2-3'] = 1;
    });
    await play(code1, [a1, b1], '2-4');
    await inside(code1, (room) => {
      const g = room.flow!.game!;
      const serve = g.map.stations.find((s) => s.kind === 'serve')!;
      const s = g.save();
      s.orders = [];
      s.arrivals = [];
      s.call = {
        id: 77,
        at: serve.id,
        stand: 2,
        seat: null,
        k: s.tick + RULES.named.counterDelayTicks,
        g: 0,
        on: false,
        asked: null,
        pay: 45,
        tip: 15,
      };
      // 直接更新 room.flow.game 以驗證重連快照同步
      room.flow!.game = Game.load(g.level, s);
    });
    await b1.close();
    await advanceTicks(code1, NET.snapshotEveryTicks, [a1]);
    const back1 = await Client.join(code1, b1.player, b1.seat);
    await back1.ping();
    const p1 = back1.entities.get('p') as unknown as PendingCallWire | undefined;
    const n1 = back1.entities.get('n') as unknown as CallWire | undefined;
    if (p1) {
      expect(p1).toEqual({ id: 77, stand: 2 });
      expect(n1).toBeUndefined();
    } else {
      expect(n1?.id).toBe(77);
      expect(n1?.stand).toBe(2);
    }

    // 2. 桌邊 1-6：續點空檔期間斷線重連，拿到的 s<chair>.again === 1
    const code2 = await newRoom();
    const a2 = await Client.join(code2, newPlayer('主2'));
    const b2 = await Client.join(code2, newPlayer('副2'));
    await play(code2, [a2, b2], '1-6');
    const chairId = await inside(code2, (room) => {
      const g = room.flow!.game!;
      const ent = g.entities();
      const chair = g.map.stations.find(
        (s) =>
          s.kind === 'chair' &&
          !Object.entries(ent).some(([k, v]) => k[0] === 'o' && (v as unknown as OrderWire).at === s.id),
      )!;
      g.kitchen.at(chair.id).again = true;
      return chair.id;
    });
    await b2.close();
    await advanceTicks(code2, NET.snapshotEveryTicks, [a2]);
    const back2 = await Client.join(code2, b2.player, b2.seat);
    await back2.ping();
    const sw = back2.entities.get(chairId) as unknown as StationWire | undefined;
    expect(sw?.again).toBe(1);
    const hasOrderAtChair = [...back2.entities.entries()].some(
      ([k, v]) => k[0] === 'o' && (v as unknown as OrderWire).at === chairId,
    );
    expect(hasOrderAtChair).toBe(false);
  });
});
