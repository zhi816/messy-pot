import { beforeAll, describe, expect, it } from 'vitest';
import { NET, TICK_HZ, TICK_MS } from '../../src/shared/config.ts';
import { cellOf } from '../../src/shared/grid.ts';
import { Game } from '../../src/shared/sim/game.ts';
import type { HostGroupWire, SeatedGroupWire, StationWire } from '../../src/shared/sim/types.ts';
import { Client, inside, migrate, newPlayer, newRoom, play, skip } from './helpers.ts';

beforeAll(migrate);

const tickOf = (code: string) => inside(code, (room) => room.flow?.game?.tick ?? -1);

async function advanceTicks(code: string, ticks: number, online: Client[]): Promise<void> {
  const target = (await tickOf(code)) + ticks;
  while ((await tickOf(code)) < target) {
    skip(4 * TICK_MS);
    for (const c of online) await c.ping();
  }
}

describe('新 1-4 伺服器權威：隨機種子、並發帶位、整桌入座與斷線重連', () => {
  it('伺服器開局產生隨機種子並存進存檔；兩間房種子不同', async () => {
    const code1 = await newRoom();
    const a1 = await Client.join(code1, newPlayer('甲'));
    await play(code1, [a1], '1-4');
    const seed1 = await inside(code1, (room) => room.flow!.game!.save().seed);

    const code2 = await newRoom();
    const a2 = await Client.join(code2, newPlayer('乙'));
    await play(code2, [a2], '1-4');
    const seed2 = await inside(code2, (room) => room.flow!.game!.save().seed);

    expect(typeof seed1).toBe('number');
    expect(typeof seed2).toBe('number');
    expect(seed1).not.toBe(seed2);
  });

  it('兩人同時帶同一組或搶同一桌，只有一個成功；重連完整同步候位、整桌入座、耐心、髒碗與存量', async () => {
    const code = await newRoom();
    const a = await Client.join(code, newPlayer('甲'));
    const b = await Client.join(code, newPlayer('乙'));
    await play(code, [a, b], '1-4');

    // 在伺服器塞三組候位客人＋扣減存量＋髒碗，測並發與重連
    const ids = await inside(code, (room) => {
      const g = room.flow!.game!;
      const save = g.save();
      const pat = Math.round(105 * TICK_HZ);
      save.hostQueue = [
        {
          gid: 101,
          sz: 2,
          slot: 0,
          b: save.tick,
          d: save.tick + pat,
          n: pat,
          dishes: ['wonton-soup', 'dry-noodles'],
        },
        {
          gid: 102,
          sz: 2,
          slot: 1,
          b: save.tick,
          d: save.tick + pat,
          n: pat,
          dishes: ['winter-melon-tea'],
        },
        {
          gid: 103,
          sz: 4,
          slot: 2,
          b: save.tick,
          d: save.tick + pat,
          n: pat,
          dishes: ['wonton-soup', 'dry-noodles', 'braised-pork-bowl'],
        },
      ];
      save.nextGroupId = 104;
      const loaded = Game.load(g.level, save);
      const cooler = loaded.map.byCell.get(cellOf(loaded.map.grid, 9, 0))!;
      loaded.kitchen.at(cooler.id).stk!.n = 1;
      const chair = loaded.map.stations.find((s) => s.table === 1)!;
      loaded.kitchen.at(chair.id).dirty = 2;
      loaded.kitchen.at(chair.id).dirtyBowls = 1;
      room.flow!.game = loaded;
      return { coolerId: cooler.id, chairId: chair.id };
    });

    await advanceTicks(code, NET.snapshotEveryTicks, [a, b]);
    const k = await tickOf(code);

    // 1. 4 人組帶去 2 人桌 (tid=3) → 被伺服器拒絕 small
    a.send({ t: 'seat', s: 1, k, gid: 103, tid: 3 });
    await advanceTicks(code, NET.snapshotEveryTicks, [a, b]);
    expect(a.events.find((e) => e.e === 'nope')?.x).toEqual({ why: 'small' });

    // 2. 2 人組帶去髒桌 (tid=1) → 被伺服器拒絕 dirty
    a.send({ t: 'seat', s: 2, k, gid: 101, tid: 1 });
    await advanceTicks(code, NET.snapshotEveryTicks, [a, b]);
    expect(a.events.filter((e) => e.e === 'nope').at(-1)?.x).toEqual({ why: 'dirty' });

    // 3. 兩人同時帶同一組 gid=101 去 2 人桌 tid=3 → 只有一人成功，另一人收到 taken
    const k2 = await tickOf(code);
    a.send({ t: 'seat', s: 3, k: k2, gid: 101, tid: 3 });
    b.send({ t: 'seat', s: 1, k: k2, gid: 101, tid: 3 });
    await advanceTicks(code, NET.snapshotEveryTicks, [a, b]);
    const seatEvents = [...a.events, ...b.events].filter((e) => e.e === 'seat');
    const uniqueSeatEvents = new Set(seatEvents.map((e) => `${e.k}:${e.seat}:${JSON.stringify(e.x)}`));
    expect(uniqueSeatEvents.size).toBe(1);
    const takenCount = [...a.events, ...b.events].filter(
      (e) => e.e === 'nope' && (e.x as { why?: string })?.why === 'taken',
    ).length;
    expect(takenCount).toBeGreaterThanOrEqual(1);

    // 4. B 斷線重連：候位、整桌入座 q101、耐心、髒碗、冷藏櫃存量都和 A 一致
    await b.close();
    await advanceTicks(code, 2 * TICK_HZ, [a]);
    const back = await Client.join(code, b.player, b.seat);
    await back.ping();
    await advanceTicks(code, NET.snapshotEveryTicks, [a, back]);

    const hA = a.entities.get('h102') as unknown as HostGroupWire;
    const hB = back.entities.get('h102') as unknown as HostGroupWire;
    expect(hB).toEqual(hA);
    expect(back.entities.get('h101')).toBeUndefined();
    const qA = a.entities.get('q101') as unknown as SeatedGroupWire;
    const qB = back.entities.get('q101') as unknown as SeatedGroupWire;
    expect(qB).toEqual(qA);
    expect(qB.chairs).toHaveLength(2);
    const coolerB = back.entities.get(ids.coolerId) as unknown as StationWire;
    expect(coolerB.stk?.n).toBe(1);
    const chairB = back.entities.get(ids.chairId) as unknown as StationWire;
    expect(chairB.d).toBe(2);
    expect(chairB.db).toBe(1);
  });
});
