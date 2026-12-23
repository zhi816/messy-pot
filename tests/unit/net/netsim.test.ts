import { describe, expect, it } from 'vitest';
import type { NetCondition } from '../../../src/client/contract.ts';
import { NET_PRESETS, netFromUrl } from '../../../src/client/net/net-presets.ts';
import { createNetSim } from '../../../src/client/net/netsim.ts';
import type { WireFactory, WireHandlers } from '../../../src/client/net/wire.ts';
import { World } from './harness.ts';

const CALM: NetCondition = { delay: 50, jitter: 0, loss: 0, stallEvery: 0, stallFor: 0 };

/** 一條會記錄兩端收到什麼、何時收到的連線 */
function setup(cond: NetCondition, seed = 1) {
  const world = new World();
  const sim = createNetSim(cond, { seed, timers: world.device(0, 0, seed) });
  const atServer: { data: string; at: number }[] = [];
  const atClient: { data: string; at: number }[] = [];
  const log: string[] = [];
  let server: WireHandlers | null = null;
  const inner: WireFactory = (_url, on) => {
    server = on;
    world.set(() => on.open(), 0);
    return {
      send: (data) => void atServer.push({ data, at: world.now() }),
      close: () => void log.push('server-closed'),
    };
  };
  const open = () =>
    sim.wrap(inner)('ws://x', {
      open: () => void log.push(`open@${Math.round(world.now())}`),
      message: (data) => void atClient.push({ data, at: world.now() }),
      close: () => void log.push('client-closed'),
    });
  return { world, sim, atServer, atClient, log, open, server: () => server! };
}

describe('弱網路模擬器', () => {
  it('握手要三次往返，之後每則訊息晚一個單程', () => {
    const t = setup(CALM);
    const wire = t.open();
    t.world.run(1000);
    expect(t.log).toEqual(['open@300']);
    wire.send('hi');
    t.world.run(49);
    expect(t.atServer).toEqual([]);
    t.world.run(2);
    expect(t.atServer).toEqual([{ data: 'hi', at: 1050 }]);
  });

  it('每種網路、兩個方向：不漏、不重複、順序不變；同一個種子結果相同', () => {
    for (const cond of Object.values(NET_PRESETS)) {
      const play = (seed: number) => {
        const t = setup(cond, seed);
        const wire = t.open();
        t.world.run(20_000);
        for (let i = 0; i < 400; i++) {
          wire.send(String(i));
          t.server().message(String(i));
          t.world.run(37);
        }
        t.world.run(60_000);
        return { up: t.atServer, down: t.atClient };
      };
      const a = play(5);
      const want = Array.from({ length: 400 }, (_, i) => String(i));
      expect(a.up.map((m) => m.data)).toEqual(want);
      expect(a.down.map((m) => m.data)).toEqual(want);
      expect(play(5)).toEqual(a);
      if (cond.jitter > 0) expect(play(6)).not.toEqual(a);
    }
  });

  it('遺失＝自己晚一個重傳逾時，後面的全部跟著塞住再一次湧進來', () => {
    const t = setup({ ...CALM, loss: 0.2 }, 3);
    const wire = t.open();
    t.world.run(20_000);
    const from = t.world.now();
    for (let i = 0; i < 100; i++) {
      wire.send(String(i));
      t.world.run(20);
    }
    t.world.run(20_000);
    const delay = t.atServer.map((m, i) => m.at - from - i * 20);
    expect(Math.min(...delay)).toBeCloseTo(50);
    expect(Math.max(...delay)).toBeGreaterThanOrEqual(50 + 300); // RTO 200 + 往返 100
    // 被擋住的訊息在同一瞬間到達
    const burst = t.atServer.filter((m, i) => i > 0 && m.at === t.atServer[i - 1]!.at);
    expect(burst.length).toBeGreaterThan(5);
    expect(t.sim.stats.lost).toBeGreaterThan(0);
  });

  it('定時卡住與手動 freeze：期間什麼都不到，結束後立刻到', () => {
    const t = setup({ ...CALM, stallEvery: 10_000, stallFor: 1000 });
    const wire = t.open();
    t.world.run(9500);
    wire.send('stalled');
    t.world.run(5000);
    expect(t.atServer[0]!.at).toBe(10_000);
    wire.send('in flight');
    t.sim.freeze(3000);
    t.world.run(2999);
    expect(t.atServer).toHaveLength(1);
    t.world.run(2);
    expect(t.atServer).toHaveLength(2);
  });

  it('cut：兩端都知道；strand：兩端都不知道；offline：連不上也沒有錯誤', () => {
    const a = setup(CALM);
    a.open();
    a.world.run(1000);
    a.sim.cut();
    expect(a.log.slice(1)).toEqual(['server-closed', 'client-closed']);

    const b = setup(CALM);
    const wire = b.open();
    b.world.run(1000);
    b.sim.strand();
    wire.send('lost');
    b.server().message('lost');
    b.world.run(100_000);
    expect(b.log).toHaveLength(1);
    expect([...b.atServer, ...b.atClient]).toEqual([]);

    const c = setup(CALM);
    c.sim.offline(true);
    c.open();
    c.world.run(100_000);
    expect(c.log).toEqual([]);
    c.sim.offline(false);
    c.open();
    c.world.run(1000);
    expect(c.log).toHaveLength(1);
  });

  it('自己關閉：先前送出的 leave 仍會送達，之後不再收到任何回呼', () => {
    const t = setup(CALM);
    const wire = t.open();
    t.world.run(1000);
    wire.send('leave');
    wire.close();
    t.server().message('late');
    t.world.run(1000);
    expect(t.atServer.map((m) => m.data)).toEqual(['leave']);
    expect(t.log.slice(1)).toEqual(['server-closed']);
    expect(t.atClient).toEqual([]);
  });
});

describe('?net=', () => {
  it('開發時直接可用，正式網站要加 debug=1，亂填無效', () => {
    expect(netFromUrl('?net=bad', true)).toBe(NET_PRESETS.bad);
    expect(netFromUrl('?net=bad', false)).toBeNull();
    expect(netFromUrl('?net=awful&debug=1', false)).toBe(NET_PRESETS.awful);
    expect(netFromUrl('?net=toString', true)).toBeNull();
    expect(netFromUrl('', true)).toBeNull();
  });
});
