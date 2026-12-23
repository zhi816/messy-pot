import { describe, expect, it, vi } from 'vitest';
import { cellOf } from '../../../src/shared/grid.ts';
import type { LevelDef } from '../../../src/shared/levels/types.ts';
import { DEFAULT_LOOK } from '../../../src/shared/look.ts';
import type { GameEvent } from '../../../src/shared/protocol.ts';
import { type Client, connect, FakeServer, frames, until, World } from './harness.ts';

/** 測試專用的關卡，不受正式關卡增減影響：中間的流理台每 5 秒上下移動 */
vi.mock('../../../src/shared/levels/index.ts', async (original) => {
  const real = await original<typeof import('../../../src/shared/levels/index.ts')>();
  const base = real.levelById('sandbox')!;
  const moving: LevelDef = {
    ...base,
    id: 'moving',
    map: base.map.map((row, y) => (y === 3 ? '#...xxx...#' : row)),
    legend: { ...base.legend, x: { kind: 'counter', mover: 'island' } },
    movers: { island: { dx: 0, dy: 1, rest: 5, travel: 1 } },
  };
  return { ...real, levelById: (id: string) => (id === 'moving' ? moving : real.levelById(id)) };
});

const online = (c: Client) => () => c.session.link.value === 'online';
const mine = (c: Client) => c.session.chefs().find((p) => p.seat === c.session.me.value)!;

function room(net: Parameters<typeof connect>[2] = 'good', players = 1) {
  const world = new World();
  const server = new FakeServer(world);
  const clients: Client[] = [];
  for (let n = 1; n <= players; n++) {
    const c = connect(server, n, net, n);
    until(world, online(c));
    clients.push(c);
  }
  const events: GameEvent[] = [];
  clients[0]!.session.onEvent((e) => void events.push(e));
  return { world, server, clients, a: clients[0]!, b: clients[1]!, events };
}

/** 進到遊戲中，時鐘也對準了 */
function playing(...args: Parameters<typeof room>) {
  const t = room(...args);
  t.world.run(3000);
  t.server.play();
  t.world.run(2000);
  t.events.length = 0;
  return { ...t, grid: t.server.game!.map.grid };
}

const sent = (server: FakeServer, t: string) => server.heard.filter((h) => h.msg.t === t).map((h) => h.msg);

describe('進房與房間狀態', () => {
  it('帶 open=1 連線，拿到座位並記下憑證；大廳沒有地圖', () => {
    const { server, a } = room();
    expect(server.urls).toEqual(['wss://example.test/room/ABCD?open=1']);
    expect(a.session.me.value).toBe(0);
    expect(a.session.room.value?.phase).toBe('lobby');
    expect(a.session.map.value).toBeNull();
    expect(a.seats.map.get('ABCD')).toBe('seat-0');
    expect(server.invalid).toBe(0);
  });

  it('開始後有地圖與角色；換局換新地圖；回大廳全部清掉', () => {
    const { world, server, a } = playing('good', 2);
    const first = a.session.map.value!;
    expect(first).toBe(a.session.terrain.value!.map);
    expect(a.session.chefs().map((p) => p.seat)).toEqual([0, 1]);
    server.level = 'moving';
    server.phase = 'result';
    server.broadcast({ t: 'room', room: server.room() });
    server.play();
    world.run(500);
    expect(a.session.map.value).not.toBe(first);
    expect(a.session.chefs()).toHaveLength(2);
    expect(a.session.tick()).toBeLessThan(15);
    server.game = null;
    server.phase = 'lobby';
    server.broadcast({ t: 'room', room: server.room() });
    world.run(500);
    expect(a.session.map.value).toBeNull();
    expect(a.session.chefs()).toEqual([]);
    expect(a.session.entities.size).toBe(0);
  });

  it('離開：通知伺服器、清掉憑證、不再重連', () => {
    const { world, server, a } = room();
    a.session.leave();
    world.run(20_000);
    expect(sent(server, 'leave')).toHaveLength(1);
    expect(a.session.link.value).toBe('closed');
    expect(a.seats.map.size).toBe(0);
    expect(a.page.listeners).toBe(0);
    expect(server.joins).toBe(1);
  });
});

describe('離開與結算', () => {
  it('被請出去但之後可能回得來：座位憑證留著', () => {
    const { a } = room();
    expect(a.seats.map.size).toBe(1);
    a.session.leave(true);
    expect(a.seats.map.size).toBe(1);
    expect(a.session.link.value).toBe('closed');
  });

  it('結算畫面和大廳一樣是慢心跳，房間才能休眠', () => {
    const { world, server, a } = playing('good');
    server.phase = 'result';
    server.broadcast({ t: 'room', room: server.room() });
    world.run(5000);
    const pings = () => sent(server, 'ping').length;
    const before = pings();
    world.run(60_000);
    expect(pings() - before).toBeLessThanOrEqual(4);
    expect(a.session.link.value).toBe('online');
  });
});

describe('自己的角色', () => {
  it('點下去同一個畫格就開始走，結果和伺服器完全相同', () => {
    const { world, server, a, grid } = playing('bad');
    const before = { ...mine(a) };
    a.session.moveTo(cellOf(grid, 9, 1));
    expect(mine(a).moving).toBe(true);
    world.run(50);
    expect(mine(a).x).toBeGreaterThan(before.x + 0.1);
    world.run(6000);
    expect(mine(a)).toMatchObject({ x: 9, y: 1, moving: false });
    const m = server.game!.chefs.get(0)!.m;
    expect([m.x / 256, m.y / 256]).toEqual([9, 1]);
    expect(a.session.stats.corrections).toBe(0);
  });

  it('走不到的工作站：本機發出 nope，改走到最近的地方', () => {
    const { world, server, a, events } = playing();
    a.session.interact('s0'); // 牆角，四面都碰不到
    expect(events).toMatchObject([{ e: 'nope', seat: 0, id: 's0', x: { why: 'far' } }]);
    world.run(3000);
    expect(server.executed.map((e) => e.msg.t)).toEqual(['mv']);
    expect(mine(a)).toMatchObject({ x: 1, y: 1 });
  });

  it('不存在的格子或工作站：什麼都不送', () => {
    const { world, server, a } = playing();
    a.session.interact('s999');
    a.session.moveTo(-1);
    a.session.moveTo(9999);
    world.run(500);
    expect(server.executed).toEqual([]);
  });

  it('暫停時不動；期間點的最後一下，繼續後才送出', () => {
    const { world, server, a, grid } = playing();
    server.run(false);
    world.run(1000);
    const at = a.session.tick();
    expect(at).toBe(server.game!.tick);
    const before = { ...mine(a) };
    a.session.moveTo(cellOf(grid, 1, 5));
    a.session.moveTo(cellOf(grid, 9, 1));
    world.run(2000);
    expect(a.session.tick()).toBe(at);
    expect(mine(a)).toEqual(before);
    expect(server.executed).toEqual([]);
    server.run(true);
    world.run(5000);
    expect(server.executed).toHaveLength(1);
    expect(mine(a)).toMatchObject({ x: 9, y: 1 });
    expect(a.session.stats.corrections).toBe(0);
  });

  it('走到一半被暫停：滑回伺服器的位置，不算瞬移', () => {
    const { world, server, a, grid, events } = playing('bad');
    a.session.moveTo(cellOf(grid, 9, 1));
    world.run(500);
    let last = { ...mine(a) };
    server.run(false);
    let jump = 0;
    frames(world, 2000, () => {
      const p = mine(a);
      jump = Math.max(jump, Math.hypot(p.x - last.x, p.y - last.y));
      last = { ...p };
    });
    expect(jump).toBeLessThan(0.3);
    expect(events.filter((e) => e.e === 'snap')).toEqual([]);
    const m = server.game!.chefs.get(0)!.m;
    expect(m.w).not.toBeNull();
    server.run(true);
    world.run(4000);
    expect(mine(a)).toMatchObject({ x: 9, y: 1 });
  });

  it('放下：預測走去的檯面和伺服器選的一樣', () => {
    const { world, server, a } = playing('bad');
    const box = a.session.map.value!.stations.find((s) => s.kind === 'box')!;
    a.session.interact(box.id);
    world.run(4000);
    expect(a.session.entities.get('c0')).toHaveProperty('h');
    a.session.drop();
    expect(mine(a)).toBeDefined();
    world.run(4000);
    expect(a.session.entities.get('c0')).not.toHaveProperty('h');
    expect(server.executed.map((e) => e.msg.t)).toEqual(['it', 'drop']);
    expect(a.session.stats.corrections).toBe(0);
  });

  it('意外被伺服器移走很遠：直接跳過去並通知畫面；一點點就用滑的', () => {
    const { world, server, a, events } = playing();
    const chef = server.game!.chefs.get(0)!;
    chef.m = { ...chef.m, x: chef.m.x + 77 }; // 0.3 格
    world.run(200);
    expect(events.filter((e) => e.e === 'snap')).toHaveLength(0);
    chef.m = { x: 9 * 256, y: 256, f: 2, w: null };
    world.run(200);
    expect(events.filter((e) => e.e === 'snap')).toHaveLength(1);
    expect(mine(a)).toMatchObject({ x: 9, y: 1 });
    expect(a.session.stats).toMatchObject({ corrections: 2, snaps: 1 });
  });
});

describe('時間不連續', () => {
  it('卡住一陣子再湧進來：停在最新狀態，過時的裝飾事件略過，結果事件送到', () => {
    const { world, server, a, events } = playing();
    const fake = (e: string): GameEvent => ({ k: server.game!.tick, e, seat: 0 });
    a.sim.freeze(3000);
    const conn = server.seats[0]!.conn;
    server.send(conn, { t: 'snap', k: server.game!.tick, a: 0, e: [fake('cut'), fake('miss')] });
    world.run(2900);
    server.game!.chefs.get(0)!.m = { x: 5 * 256, y: 256, f: 2, w: null };
    server.send(conn, { t: 'snap', k: server.game!.tick, a: 0, e: [fake('put')] });
    world.run(1000);
    expect(events.map((e) => e.e).filter((e) => ['cut', 'miss', 'put'].includes(e))).toEqual(['miss', 'put']);
    expect(mine(a)).toMatchObject({ x: 5, y: 1 });
  });

  it('看不懂的內容或倒退的差異：要求完整快照，不當掉', () => {
    const { world, server, a } = playing();
    const conn = server.seats[0]!.conn!;
    conn.on.message('not json');
    world.run(200);
    expect(sent(server, 'sync')).toHaveLength(1);
    world.run(1000);
    server.send(conn, { t: 'snap', k: 1, a: 0, d: { c0: null } });
    world.run(200);
    expect(sent(server, 'sync')).toHaveLength(2);
    expect(a.session.chefs()).toHaveLength(1);
  });

  it('畫面回呼丟錯不影響連線', () => {
    const { world, server, a } = playing();
    const error = console.error;
    console.error = () => {};
    try {
      a.session.onEvent(() => {
        throw new Error('render bug');
      });
      a.session.interact('s0');
      a.session.moveTo(1 + a.session.map.value!.grid.w);
      world.run(2000);
    } finally {
      console.error = error;
    }
    expect(server.executed.length).toBeGreaterThan(0);
    expect(a.session.link.value).toBe('online');
  });
});

describe('會動的地形', () => {
  it('流理台移動後，客戶端的可走格子和伺服器一致', () => {
    const world = new World();
    const server = new FakeServer(world);
    server.level = 'moving';
    const a = connect(server, 1, '4g', 1);
    until(world, online(a));
    world.run(2000);
    server.play();
    world.run(1000);
    const seen = new Set<string>();
    let differs = 0;
    frames(world, 60_000, () => {
      a.session.chefs();
      const own = a.session.map.value!.grid.walk.join('');
      seen.add(own);
      // 差一個 tick 以內的邊界不算
      if (own !== server.game!.map.grid.walk.join('')) differs++;
    });
    expect(seen.size).toBeGreaterThan(2);
    expect(differs).toBeLessThan(30);
  });
});

describe('斷線與重連', () => {
  it('切斷後自動回到原座位，沒確認的意圖剛好執行一次', () => {
    const { world, server, a, grid } = playing('4g');
    a.session.moveTo(cellOf(grid, 9, 1));
    world.run(5); // 還沒送到就斷線
    a.sim.cut();
    expect(a.session.link.value).toBe('reconnecting');
    const took = until(world, online(a));
    expect(took).toBeLessThan(3000);
    world.run(6000);
    expect(a.session.me.value).toBe(0);
    expect(server.executed.map((e) => e.msg)).toMatchObject([{ t: 'mv', s: 1 }]);
    expect(mine(a)).toMatchObject({ x: 9, y: 1 });
    expect(a.session.stats.reconnects).toBe(1);
  });

  it('伺服器做完了但確認沒送回來：補送不會做第二次', () => {
    const { world, server, a } = playing('4g');
    const box = a.session.map.value!.stations.find((s) => s.kind === 'box')!;
    a.session.interact(box.id);
    until(world, () => server.executed.length === 1);
    a.sim.cut();
    until(world, online(a));
    world.run(5000);
    expect(server.executed.filter((e) => e.msg.s === 1)).toHaveLength(1);
    // 半路斷線的那趟會接著走完，而且只拿一次
    expect(a.session.entities.get('c0')).toHaveProperty('h');
  });

  it('斷線時點的：不預測，回來後只送最後一個', () => {
    const { world, server, a, grid } = playing('4g');
    a.sim.offline(true);
    a.sim.cut();
    world.run(200);
    const before = { ...mine(a) };
    a.session.moveTo(cellOf(grid, 1, 5));
    a.session.interact('s1');
    a.session.moveTo(cellOf(grid, 9, 1));
    world.run(500);
    expect(mine(a)).toEqual(before);
    a.sim.offline(false);
    a.page.fire('online');
    until(world, online(a));
    world.run(5000);
    expect(server.executed.map((e) => e.msg)).toMatchObject([{ t: 'mv', c: cellOf(grid, 9, 1) }]);
    expect(mine(a)).toMatchObject({ x: 9, y: 1 });
    expect(a.session.stats.snaps).toBe(0);
  });

  it('重新載入網頁：帶著憑證接回座位，序號從伺服器的接下去', () => {
    const { world, server, a, grid } = playing('4g');
    for (const x of [9, 1, 5]) {
      a.session.moveTo(cellOf(grid, x, 1));
      world.run(300);
    }
    // 舊的頁面已經不在了
    a.sim.offline(true);
    a.sim.cut();
    const again = connect(server, 1, '4g', 9);
    again.seats.set('ABCD', 'seat-0');
    until(world, online(again));
    world.run(500);
    again.session.moveTo(cellOf(grid, 9, 5));
    world.run(500);
    expect(server.executed.at(-1)!.msg).toMatchObject({ s: 4, c: cellOf(grid, 9, 5) });
  });

  it('房間操作在重連後補送，畫面不用自己重試', () => {
    const { world, server, a } = room('4g');
    a.sim.cut();
    a.session.ready(true);
    a.session.setLook('新名字', { ...DEFAULT_LOOK, hat: 2 });
    until(world, online(a));
    world.run(3000);
    expect(sent(server, 'ready')).toEqual([{ t: 'ready', on: true }]);
    expect(sent(server, 'look')).toMatchObject([{ name: '新名字' }]);
  });

  it('踢人送出去之後斷線：不補送，免得踢到剛坐下的下一位', () => {
    const { world, server, a } = room('4g');
    a.session.kick(1);
    // 到了伺服器，但確認還沒回來就斷線
    until(world, () => sent(server, 'kick').length === 1);
    a.sim.cut();
    until(world, online(a));
    world.run(3000);
    const kicks = sent(server, 'kick').length;
    expect(kicks).toBe(1);
    // 斷線時按的還沒送過，回來要送
    a.sim.cut();
    a.session.kick(2);
    until(world, online(a));
    world.run(3000);
    expect(sent(server, 'kick').slice(kicks)).toEqual([{ t: 'kick', seat: 2 }]);
  });

  it('斷線期間他們重開了一局：舊的意圖作廢，換成新的一局', () => {
    const { world, server, a, grid } = playing('4g');
    world.run(5000);
    a.session.moveTo(cellOf(grid, 9, 1));
    a.sim.cut();
    server.play();
    until(world, online(a));
    world.run(3000);
    expect(server.executed).toEqual([]);
    expect(Math.abs(a.session.tick() - server.trueTick())).toBeLessThan(2);
    expect(mine(a)).toMatchObject({ x: 2, y: 2 });
  });

  it('切到背景與回來：通知伺服器、檢查連線、要完整快照', () => {
    const { world, server, a } = playing();
    a.page.fire('hidden');
    world.run(5000);
    a.page.fire('visible');
    world.run(500);
    expect(sent(server, 'away')).toEqual([
      { t: 'away', on: true },
      { t: 'away', on: false },
    ]);
    expect(sent(server, 'sync')).toHaveLength(1);
    expect(server.joins).toBe(1);
    // 在背景時重連：伺服器要知道人還沒回來
    a.page.fire('hidden');
    a.sim.cut();
    world.run(3000);
    expect(server.joins).toBe(2);
    expect(sent(server, 'away').at(-1)).toEqual({ t: 'away', on: true });
  });
});
