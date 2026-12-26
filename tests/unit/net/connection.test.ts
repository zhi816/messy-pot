import { describe, expect, it } from 'vitest';
import type { WireFactory } from '../../../src/client/net/wire.ts';
import { NET } from '../../../src/shared/config.ts';
import { FATAL_ERRORS } from '../../../src/shared/protocol.ts';
import { type Client, connect, FakeServer, until, World } from './harness.ts';

const online = (c: Client) => () => c.session.link.value === 'online';

function joined(net: Parameters<typeof connect>[2] = 'good') {
  const world = new World();
  const server = new FakeServer(world);
  const a = connect(server, 1, net, 1);
  until(world, online(a));
  world.run(6000);
  return { world, server, a };
}

describe('連線', () => {
  it('殭屍連線：看起來還開著，靠心跳發現並重連', () => {
    const { world, server, a } = joined();
    server.play();
    world.run(5000);
    a.sim.strand();
    const noticed = until(world, () => a.session.link.value === 'reconnecting');
    expect(noticed).toBeGreaterThan(5000);
    expect(noticed).toBeLessThan(9000);
    expect(until(world, online(a))).toBeLessThan(1000);
    expect(server.joins).toBe(2);
    expect(a.session.me.value).toBe(0);
  });

  it('大廳與結算畫面：20 秒一次心跳；一開始遊戲就變密，時鐘也重新對準', () => {
    const { world, server, a } = joined('4g');
    const pings = () => server.heard.filter((h) => h.msg.t === 'ping').length;
    let from = pings();
    world.run(120_000);
    expect(pings() - from).toBe(6);
    from = pings();
    server.play();
    world.run(3000);
    expect(pings() - from).toBeGreaterThanOrEqual(4);
    expect(Math.abs(a.session.tick() - server.trueTick())).toBeLessThan(0.5);
    from = pings();
    world.run(20_000);
    expect(pings() - from).toBe(10);
  });

  it('在大廳斷線：一按按鈕就很快發現，回來後補送；回到前景也立刻檢查', () => {
    const { world, server, a } = joined();
    world.run(30_000);
    a.sim.strand();
    a.session.ready(true);
    expect(until(world, () => a.session.stats.reconnects === 1)).toBeLessThan(7000);
    world.run(500);
    expect(server.heard.filter((h) => h.msg.t === 'ready')).toHaveLength(1);

    world.run(30_000);
    a.sim.strand();
    a.page.fire('hidden');
    a.page.fire('visible');
    expect(until(world, () => a.session.stats.reconnects === 2)).toBeLessThan(2000);
  });

  it('換網路有 online 事件：3 秒內回到座位', () => {
    for (const net of ['good', '4g', 'bad'] as const) {
      const { world, a } = joined(net);
      a.sim.strand();
      a.page.fire('offline');
      expect(a.session.link.value).toBe('reconnecting');
      a.page.fire('online');
      const from = world.now();
      until(world, () => a.session.stats.reconnects === 1);
      expect(world.now() - from).toBeLessThan(3500);
    }
  });

  it('offline 事件是誤報：資料還在進來就恢復成連線中，不重連', () => {
    const { world, server, a } = joined();
    a.page.fire('offline');
    expect(a.session.link.value).toBe('reconnecting');
    world.run(3000);
    expect(a.session.link.value).toBe('online');
    expect(server.joins).toBe(1);
  });

  it('沒有網路很久：退避拉長但不放棄；網路一恢復立刻重連', () => {
    const { world, server, a } = joined();
    a.sim.offline(true);
    a.sim.cut();
    world.run(120_000);
    expect(a.session.link.value).toBe('reconnecting');
    expect(server.joins).toBe(1);
    a.sim.offline(false);
    a.page.fire('online');
    expect(until(world, online(a))).toBeLessThan(1000);
  });

  it('一直被拒絕時依 NET.backoffMs 退避，不會猛敲', () => {
    const world = new World();
    const at: number[] = [];
    const refuse: WireFactory = (_url, on) => {
      at.push(world.now());
      world.set(() => on.close(), 1);
      return { send: () => {}, close: () => {} };
    };
    const a = connect(new FakeServer(world), 1, 'good', 1, { wire: refuse });
    // 失敗一兩次很平常，不要嚇人；第三次才說連不上
    while (at.length < 3) {
      expect(a.session.error.value).toBeNull();
      world.run(10);
    }
    world.run(60_000);
    const gaps = at.slice(1).map((t, i) => t - at[i]!);
    for (const [i, base] of [...NET.backoffMs, NET.backoffMs.at(-1)!].entries()) {
      expect(gaps[i]).toBeGreaterThanOrEqual(base * 0.7);
      expect(gaps[i]).toBeLessThanOrEqual(base * 1.3 + 2);
    }
    expect(a.session.link.value).toBe('connecting');
    expect(a.session.error.value).toBe('offline');
  });

  it('建立連線時直接丟錯也照樣重試', () => {
    const world = new World();
    let tries = 0;
    const a = connect(new FakeServer(world), 1, 'good', 1, {
      wire: () => {
        tries++;
        throw new Error('SecurityError');
      },
    });
    world.run(10_000);
    expect(tries).toBeGreaterThan(2);
    a.session.leave();
  });

  it('連上卻沒有回應：6 秒後換一條', () => {
    const world = new World();
    let dials = 0;
    const silent: WireFactory = (_url, on) => {
      dials++;
      world.set(() => on.open(), 1);
      return { send: () => {}, close: () => {} };
    };
    connect(new FakeServer(world), 1, 'good', 1, { wire: silent });
    world.run(5900);
    expect(dials).toBe(1);
    world.run(1000);
    expect(dials).toBe(2);
  });

  it('不可恢復的錯誤：停止重連並說明原因', () => {
    for (const code of FATAL_ERRORS) {
      const world = new World();
      const server = new FakeServer(world);
      server.refuse = code;
      const a = connect(server, 1, 'good', 1);
      a.seats.set('ABCD', 'old');
      world.run(60_000);
      expect(a.session.error.value).toBe(code);
      expect(a.session.link.value).toBe('closed');
      expect(server.joins).toBe(1);
      expect(a.seats.map.has('ABCD')).toBe(['full', 'version', 'auth'].includes(code));
    }
  });

  it('暫時的錯誤（太頻繁）：晚點再試，成功後清掉', () => {
    const world = new World();
    const server = new FakeServer(world);
    server.refuse = 'rate-limit';
    const a = connect(server, 1, 'good', 1);
    world.run(3000);
    expect(a.session.link.value).toBe('connecting');
    server.refuse = null;
    until(world, online(a));
    expect(a.session.error.value).toBeNull();
  });

  it('燈號：良好是綠，差是黃，很差或沒有回應是紅', () => {
    expect(joined('good').a.session.quality.value.level).toBe('good');
    expect(joined('bad').a.session.quality.value.level).toBe('ok');
    expect(joined('awful').a.session.quality.value.level).toBe('bad');
    const { world, server, a } = joined('good');
    server.play();
    world.run(3000);
    a.sim.freeze(5000);
    world.run(4000);
    expect(a.session.quality.value.level).toBe('bad');
    world.run(12_000);
    expect(a.session.quality.value.level).toBe('good');
    expect(a.session.stats.reconnects).toBe(0);
  });
});
