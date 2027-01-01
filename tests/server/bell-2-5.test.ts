import { beforeAll, describe, expect, it } from 'vitest';
import { NET, TICK_HZ, TICK_MS } from '../../src/shared/config.ts';
import { cellOf } from '../../src/shared/grid.ts';
import { Game } from '../../src/shared/sim/game.ts';
import type { BellWire } from '../../src/shared/sim/types.ts';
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

describe('新 2-5 伺服器權威：並發備餐／攤位上限、打鐘邊界與斷線重連', () => {
  it('兩人同時從 N 端餐只有一人成功；同時放 J 滿了退回 full；斷線重連 b 狀態完全一致', async () => {
    const code = await newRoom();
    const a = await Client.join(code, newPlayer('測試甲'));
    const b = await Client.join(code, newPlayer('測試乙'));
    await play(code, [a, b], '2-5');

    const ids = await inside(code, (room) => {
      const g = room.flow!.game!;
      const prep = g.map.byCell.get(cellOf(g.map.grid, 4, 4))!;
      const stall0 = g.map.byCell.get(cellOf(g.map.grid, 11, 3))!;
      const stall1 = g.map.byCell.get(cellOf(g.map.grid, 12, 3))!;
      const save = g.save();
      save.prepItems = ['soy-milk', 'rice-ball', 'sandwich'];
      save.stallItems = ['soy-milk', 'soy-milk', 'rice-ball', 'sandwich'];
      // 已經公布的預訂單（問題 104）
      save.bellOrder = ['soy-milk', 'sandwich', 'soy-milk', 'rice-ball', 'rice-ball'];
      const loaded = Game.load(g.level, save);
      // 兩位廚師移到 N 旁邊
      loaded.chefs.get(0)!.m = { x: 4 * 256, y: 5 * 256, f: null, w: null };
      loaded.chefs.get(1)!.m = { x: 5 * 256, y: 4 * 256, f: null, w: null };
      room.flow!.game = loaded;
      return { prepId: prep.id, stall0Id: stall0.id, stall1Id: stall1.id };
    });

    await advanceTicks(code, NET.snapshotEveryTicks, [a, b]);
    const k1 = await tickOf(code);
    a.send({ t: 'it', s: 1, k: k1, id: ids.prepId });
    b.send({ t: 'it', s: 1, k: k1, id: ids.prepId });
    await advanceTicks(code, NET.snapshotEveryTicks, [a, b]);

    const takes = await inside(code, (room) => {
      const g = room.flow!.game!;
      return [0, 1].map((seat) => g.chefs.get(seat)!.hold);
    });
    const gotBundles = takes.filter((h) => h?.t === 'bundle');
    expect(gotBundles).toHaveLength(1);
    expect((gotBundles[0] as { t: 'bundle'; r: string[] }).r).toHaveLength(3);

    // 兩人拿 3 份同時放 J（場上已有 4/6）：一人放 2 留 1，另一人被拒絕 full 留 3
    await inside(code, (room) => {
      const g = room.flow!.game!;
      g.chefs.get(0)!.m = { x: 11 * 256, y: 4 * 256, f: null, w: null };
      g.chefs.get(1)!.m = { x: 12 * 256, y: 4 * 256, f: null, w: null };
      g.chefs.get(0)!.hold = { t: 'bundle', r: ['soy-milk', 'rice-ball', 'sandwich'] };
      g.chefs.get(1)!.hold = { t: 'bundle', r: ['soy-milk', 'soy-milk', 'soy-milk'] };
    });
    const k2 = await tickOf(code);
    a.send({ t: 'it', s: 2, k: k2, id: ids.stall0Id });
    b.send({ t: 'it', s: 2, k: k2, id: ids.stall1Id });
    await advanceTicks(code, NET.snapshotEveryTicks, [a, b]);

    const afterStall = await inside(code, (room) => {
      const g = room.flow!.game!;
      return {
        bell: g.entities().b as unknown as BellWire,
        holds: [0, 1].map((seat) => g.chefs.get(seat)!.hold),
      };
    });
    expect(afterStall.bell.stall).toHaveLength(6);
    const remainCount = afterStall.holds.reduce((sum, h) => sum + (h?.t === 'bundle' ? h.r.length : 0), 0);
    expect(remainCount).toBe(4);

    // B 斷線重連後，b（BellWire：倒數、攤位、備餐、學生）與 A 完全一致
    await b.close();
    await advanceTicks(code, 2 * TICK_HZ, [a]);
    const back = await Client.join(code, b.player, b.seat);
    await back.ping();
    await advanceTicks(code, NET.snapshotEveryTicks, [a, back]);

    expect(back.entities.get('b')).toEqual(a.entities.get('b'));
    // 兩人看到同一份學生預訂單，重連的人也一樣（問題 104）
    expect((back.entities.get('b') as unknown as BellWire).order).toEqual([
      'soy-milk',
      'sandwich',
      'soy-milk',
      'rice-ball',
      'rice-ball',
    ]);
    expect(back.entities.get('g')).toEqual(a.entities.get('g'));
  });
});
