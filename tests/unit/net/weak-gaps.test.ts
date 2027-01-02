import { describe, expect, it } from 'vitest';
import type { NetCondition } from '../../../src/client/contract.ts';
import { NET_PRESETS, type NetPreset } from '../../../src/client/net/net-presets.ts';
import { createNetSim, type NetSim, seeded } from '../../../src/client/net/netsim.ts';
import { createSession } from '../../../src/client/net/session.ts';
import type { WireFactory } from '../../../src/client/net/wire.ts';
import { NET, Q } from '../../../src/shared/config.ts';
import { type Motion, poseAt } from '../../../src/shared/motion.ts';
import { RULES } from '../../../src/shared/sim/rules.ts';
import {
  type Client,
  connect,
  FakePage,
  FakeServer,
  frames,
  memorySeats,
  profileOf,
  until,
  World,
} from './harness.ts';

/**
 * 補齊 NETWORK.md §11.3 與 W7 列出的客戶端弱網路缺口：
 * - 1、3、4 人 × 四種網路（補 weak.test.ts 只有 2 人的部分）
 * - 1–4 人玩到一半斷線重連
 * - 混合房間：3 人良好＋1 人「很差」
 * - 遊戲中換網路（Wi-Fi → 4G，有/無 online 事件）
 * - 背景 10 秒、60 秒、90 秒（連線保留與凍結重連）
 * - 兩人同時斷線（3 人局與 4 人局）
 * - 手上拿著東西斷線（<10s 與 ≥10s）、兩人同時拿東西斷線、高延遲搶同一個東西
 */
const PRESETS = Object.keys(NET_PRESETS) as NetPreset[];
const SEEDS = [1, 2, 3];
const CLOCK_LIMIT: Record<NetPreset, number> = { good: 1, '4g': 1, bad: 2, awful: 3 };
const MAX_DOWNLINK_BPS = 5120; // NETWORK.md §1 目標：平均 < 5 KB/s

const online = (c: Client) => () => c.session.link.value === 'online';

const apart = (p: { x: number; y: number }, m: Motion, tick: number) => {
  const at = poseAt(m, tick);
  return Math.hypot(p.x - at.x / Q, p.y - at.y / Q);
};

const countTomatoes = (server: FakeServer) => {
  let held = 0;
  let onCounters = 0;
  for (const chef of server.game!.chefs.values()) {
    if (chef.hold?.t === 'food' && chef.hold.p === 'tomato') held++;
  }
  for (const st of server.game!.kitchen.state.values()) {
    if (st.i?.t === 'food' && st.i.p === 'tomato') onCounters++;
  }
  return { held, onCounters, total: held + onCounters };
};

const tomatoBoxes = (server: FakeServer) =>
  server.game!.map.stations.filter((s) => s.kind === 'box' && s.item === 'tomato');

const emptyCounters = (server: FakeServer) =>
  server.game!.map.stations.filter((s) => s.kind === 'counter' && !server.game!.kitchen.at(s.id).i);

/** 連上可切換網路條件的客戶端（模擬 Wi-Fi 換 4G） */
function connectSwitchable(
  server: FakeServer,
  n: number,
  initial: NetPreset | NetCondition,
  seed: number,
): Client & { switchTo(next: NetPreset | NetCondition): NetSim } {
  const { world } = server;
  const makeSim = (cond: NetPreset | NetCondition, s: number) =>
    createNetSim(typeof cond === 'string' ? NET_PRESETS[cond] : cond, {
      seed: s,
      timers: world.device(0, 0, s),
    });
  let gen = 0;
  let active = makeSim(initial, seed * 101 + n);
  const wire: WireFactory = (url, on) => active.wrap(server.wire)(url, on);
  const page = new FakePage();
  const seats = memorySeats();
  const session = createSession({
    code: 'ABCD',
    profile: profileOf(n),
    open: true,
    origin: 'https://example.test',
    wire,
    timers: world.device(12_345 * n, n % 2 ? 50e-6 : -50e-6, seed * 7 + n),
    page,
    seats,
  });
  return {
    session,
    get sim() {
      return active;
    },
    page,
    seats,
    switchTo(next) {
      gen++;
      const old = active;
      active = makeSim(next, seed * 101 + n + gen * 997);
      old.strand();
      return active;
    },
  };
}

/** 開局並讓 n 位玩家都上線、對完時 */
function startRoom(nets: (NetPreset | NetCondition)[], seed = 1) {
  const world = new World();
  const server = new FakeServer(world);
  const clients = nets.map((net, i) => connect(server, i + 1, net, seed));
  for (const c of clients) until(world, online(c));
  world.run(4000);
  server.play();
  world.run(4000);
  return { world, server, clients };
}

/** 檢查所有客戶端看到的角色位置是否收斂至伺服器 */
function expectSettled(server: FakeServer, clients: Client[], limit = 0.01) {
  for (const c of clients) {
    for (const p of c.session.chefs()) {
      expect(apart(p, server.game!.chefs.get(p.seat)!.m, server.trueTick())).toBeLessThan(limit);
    }
  }
}

/** 檢查所有客戶端對所有實體（角色持有、檯面內容）是否與伺服器一致 */
function expectEntitiesMatch(server: FakeServer, clients: Client[]) {
  const truth = server.game!.entities();
  for (const c of clients) {
    for (const key of Object.keys(truth)) {
      if (key.startsWith('c')) {
        const want = truth[key] as Record<string, unknown>;
        const got = c.session.entities.get(key) as Record<string, unknown> | undefined;
        expect(got?.h).toEqual(want.h);
      } else if (key.startsWith('s')) {
        const want = truth[key] as Record<string, unknown>;
        const got = c.session.entities.get(key) as Record<string, unknown> | undefined;
        expect(got?.i).toEqual(want.i);
      }
    }
    for (const [key, val] of c.session.entities) {
      if (key.startsWith('s') && !(key in truth)) {
        expect((val as Record<string, unknown>).i).toBeUndefined();
      }
    }
  }
}

describe('W7 弱網路：1、3、4 人 × 四種網路', () => {
  for (const crew of [1, 3, 4]) {
    for (const net of PRESETS) {
      it(`${crew} 人 ${net}：對時、順序、頻寬與收斂都達標`, () => {
        for (const seed of SEEDS) {
          const { world, server, clients } = startRoom(
            Array.from({ length: crew }, () => net),
            seed,
          );
          const random = seeded(seed * 37 + crew * 13);
          const { grid, stations } = server.game!.map;
          const bytesBefore = clients.map((_, i) => server.bytes(i));
          const eyes = clients.map((c) => ({
            c,
            last: null as { x: number; y: number } | null,
            tick: 0,
            snaps: 0,
          }));
          let taps = 0;
          let corrections = 0;
          let snaps = 0;
          let maxCorrection = 0;
          let jump = 0;
          let clock = 0;
          let backwards = 0;
          let next = 0;

          const watch = () => {
            for (const eye of eyes) {
              const { session } = eye.c;
              const tick = session.tick();
              clock = Math.max(clock, Math.abs(tick - server.trueTick()));
              if (tick < eye.tick) backwards++;
              eye.tick = tick;
              const own = session.chefs().find((p) => p.seat === session.me.value);
              if (own) {
                const snapped = session.stats.snaps > eye.snaps;
                if (eye.last && !snapped) {
                  jump = Math.max(jump, Math.hypot(own.x - eye.last.x, own.y - eye.last.y));
                }
                eye.last = { x: own.x, y: own.y };
                eye.snaps = session.stats.snaps;
              }
            }
          };

          const durationMs = 30_000;
          frames(world, durationMs, () => {
            if (world.now() > next) {
              next = world.now() + 300 + random() * 1000;
              const { session } = clients[Math.floor(random() * crew)]!;
              if (random() < 0.6) session.interact(stations[Math.floor(random() * stations.length)]!.id);
              else session.moveTo(Math.floor(random() * grid.walk.length));
              taps++;
            }
            watch();
          });

          const avgBps =
            clients.reduce((sum, _, i) => sum + (server.bytes(i) - bytesBefore[i]!), 0) /
            crew /
            (durationMs / 1000);
          expect(avgBps).toBeLessThan(MAX_DOWNLINK_BPS);

          frames(world, 8000, watch);
          expectSettled(server, clients);

          for (const c of clients) {
            corrections += c.session.stats.corrections;
            maxCorrection = Math.max(maxCorrection, c.session.stats.maxCorrection);
            snaps += c.session.stats.snaps;
          }
          for (let seat = 0; seat < crew; seat++) {
            const seqs = server.executed.filter((e) => e.seat === seat).map((e) => e.msg.s);
            const repeated = seqs.filter((s, i) => i > 0 && s <= seqs[i - 1]!).length;
            expect(repeated).toBe(0);
          }
          expect(clock).toBeLessThan(CLOCK_LIMIT[net]);
          expect(backwards).toBe(0);
          expect(jump).toBeLessThan(NET.snapCells);
          if (net === 'good' || net === '4g') {
            expect(snaps).toBe(0);
            expect(maxCorrection).toBeLessThan(NET.snapCells);
            expect(corrections / Math.max(1, taps)).toBeLessThan(0.05);
          }
        }
      });
    }
  }
});

describe('W7 弱網路：1–4 人玩到一半斷線再回來', () => {
  for (const crew of [1, 2, 3, 4]) {
    for (const net of PRESETS) {
      it(`${crew} 人 ${net}：seat 0 途中斷線，重連回原位、意圖不重複、隊友不受影響`, () => {
        const { world, server, clients } = startRoom(
          Array.from({ length: crew }, () => net),
          crew * 11,
        );
        const target = clients[0]!;
        const me = target.session.me.value;
        const goal = server.game!.map.grid.w + 9; // (9, 1)
        target.session.moveTo(goal);
        world.run(50);
        target.sim.cut();
        const from = world.now();
        until(world, () => target.session.stats.reconnects === 1);
        const took = world.now() - from;
        expect(took).toBeLessThan(net === 'awful' ? 5000 : 3000);
        frames(world, 10_000, () => {
          for (const c of clients) c.session.chefs();
        });
        expect(target.session.me.value).toBe(me);
        const mine = server.executed.filter((e) => e.seat === me);
        expect(new Set(mine.map((e) => e.msg.s)).size).toBe(mine.length);
        const { m } = server.game!.chefs.get(me)!;
        expect([m.x / Q, m.y / Q]).toEqual([9, 1]);
        expectSettled(server, clients);
        for (const c of clients.slice(1)) expect(c.session.stats.reconnects).toBe(0);
      });
    }
  }
});

describe('W7 弱網路：混合房間（3 人良好＋1 人很差）', () => {
  it('純移動 40 秒：3 位良好玩家零校正、零重連，4 人全體收斂', () => {
    const { world, server, clients } = startRoom(['good', 'good', 'good', 'awful'], 7);
    const cells = server.game!.map.grid.walk.length;
    const random = seeded(23);
    const lastTick = clients.map((c) => c.session.tick());
    let next = 0;

    frames(world, 40_000, () => {
      if (world.now() > next) {
        next = world.now() + 700;
        for (const c of clients) c.session.moveTo(Math.floor(random() * cells));
      }
      for (const [i, c] of clients.entries()) {
        const tick = c.session.tick();
        if (i < 3) expect(tick).toBeGreaterThanOrEqual(lastTick[i]!);
        lastTick[i] = tick;
        c.session.chefs();
      }
    });
    frames(world, 8000, () => {
      for (const c of clients) c.session.chefs();
    });
    for (const c of clients.slice(0, 3)) {
      expect(c.session.stats).toMatchObject({ corrections: 0, reconnects: 0, snaps: 0 });
    }
    expectSettled(server, clients);
  });

  it('走路＋工作站 40 秒：3 位良好玩家不斷線、無重複執行，4 人全體收斂', () => {
    const { world, server, clients } = startRoom(['good', 'good', 'good', 'awful'], 19);
    const { grid, stations } = server.game!.map;
    const random = seeded(41);
    let next = 0;

    frames(world, 40_000, () => {
      if (world.now() > next) {
        next = world.now() + 500;
        for (const c of clients) {
          if (random() < 0.6) c.session.interact(stations[Math.floor(random() * stations.length)]!.id);
          else c.session.moveTo(Math.floor(random() * grid.walk.length));
        }
      }
      for (const c of clients) c.session.chefs();
    });
    frames(world, 8000, () => {
      for (const c of clients) c.session.chefs();
    });
    for (let seat = 0; seat < 4; seat++) {
      const seqs = server.executed.filter((e) => e.seat === seat).map((e) => e.msg.s);
      expect(seqs.filter((s, i) => i > 0 && s <= seqs[i - 1]!).length).toBe(0);
    }
    for (const c of clients.slice(0, 3)) expect(c.session.stats.reconnects).toBe(0);
    expectSettled(server, clients);
  });
});

describe('W7 弱網路：遊戲中換網路（Wi-Fi → 4G）', () => {
  it('有 offline/online 事件：3 秒內回到原座位，意圖只執行一次，時鐘不倒退', () => {
    const world = new World();
    const server = new FakeServer(world);
    const a = connectSwitchable(server, 1, 'good', 3);
    const b = connect(server, 2, 'good', 3);
    for (const c of [a, b]) until(world, online(c));
    world.run(4000);
    server.play();
    world.run(4000);

    const me = a.session.me.value;
    const goal = server.game!.map.grid.w + 9;
    let lastTick = a.session.tick();
    a.session.moveTo(goal);
    world.run(40);
    a.switchTo('4g');
    a.page.fire('offline');
    expect(a.session.link.value).toBe('reconnecting');
    a.page.fire('online');
    const from = world.now();
    until(world, () => a.session.stats.reconnects === 1);
    expect(world.now() - from).toBeLessThan(3000);

    frames(world, 8000, () => {
      const tick = a.session.tick();
      expect(tick).toBeGreaterThanOrEqual(lastTick);
      lastTick = tick;
      expect(Math.abs(tick - server.trueTick())).toBeLessThan(1.5);
      a.session.chefs();
      b.session.chefs();
    });
    expect(a.session.me.value).toBe(me);
    const mine = server.executed.filter((e) => e.seat === me);
    expect(mine).toHaveLength(1);
    expectSettled(server, [a, b]);
    expect(b.session.stats.reconnects).toBe(0);
  });

  it('無 offline/online 事件（純 IP 變動殭屍連線）：心跳逾時後自動切回原座位', () => {
    const world = new World();
    const server = new FakeServer(world);
    const a = connectSwitchable(server, 1, 'good', 5);
    const b = connect(server, 2, 'good', 5);
    for (const c of [a, b]) until(world, online(c));
    world.run(4000);
    server.play();
    world.run(4000);

    const me = a.session.me.value;
    a.switchTo('4g');
    const took = until(world, () => a.session.stats.reconnects === 1, 15_000);
    expect(took).toBeLessThan(12_000);
    frames(world, 6000, () => {
      a.session.chefs();
      b.session.chefs();
    });
    expect(a.session.me.value).toBe(me);
    expectSettled(server, [a, b]);
    expect(b.session.stats.reconnects).toBe(0);
  });
});

describe('W7 弱網路：切到背景 10 秒、60 秒、90 秒', () => {
  for (const awayMs of [10_000, 60_000, 90_000]) {
    it(`連線還在：背景 ${awayMs / 1000} 秒後回來，同步完整快照、狀態收斂且可繼續操作`, () => {
      const { world, server, clients } = startRoom(['4g', '4g'], 29);
      const [a, b] = clients as [Client, Client];
      const me = a.session.me.value;
      const syncsBefore = server.heard.filter((h) => h.seat === me && h.msg.t === 'sync').length;
      const lastTick = a.session.tick();

      a.page.fire('hidden');
      const random = seeded(awayMs);
      const cells = server.game!.map.grid.walk.length;
      for (let t = 0; t < awayMs; t += 2000) {
        b.session.moveTo(Math.floor(random() * cells));
        world.run(2000);
      }
      a.page.fire('visible');
      frames(world, 5000, () => {
        a.session.chefs();
        b.session.chefs();
      });

      const aways = server.heard.filter((h) => h.seat === me && h.msg.t === 'away').map((h) => h.msg);
      expect(aways).toEqual([
        { t: 'away', on: true },
        { t: 'away', on: false },
      ]);
      const syncsAfter = server.heard.filter((h) => h.seat === me && h.msg.t === 'sync').length;
      expect(syncsAfter).toBeGreaterThan(syncsBefore);
      expect(a.session.tick()).toBeGreaterThanOrEqual(lastTick);
      expect(Math.abs(a.session.tick() - server.trueTick())).toBeLessThan(2);
      expectSettled(server, [a, b]);

      // 回來後能繼續操作並抵達目標
      const goal = server.game!.map.grid.w + 9;
      a.session.moveTo(goal);
      frames(world, 5000, () => a.session.chefs());
      const { m } = server.game!.chefs.get(me)!;
      expect([m.x / Q, m.y / Q]).toEqual([9, 1]);
    });

    it(`背景中被系統凍結（strand）：背景 ${awayMs / 1000} 秒後回來，3 秒內重連並同步`, () => {
      const { world, server, clients } = startRoom(['4g', '4g'], 31);
      const [a, b] = clients as [Client, Client];
      const me = a.session.me.value;
      const reconnectsBefore = a.session.stats.reconnects;

      a.page.fire('hidden');
      world.run(500);
      a.sim.offline(true);
      a.sim.strand();
      const random = seeded(awayMs + 1);
      const cells = server.game!.map.grid.walk.length;
      for (let t = 500; t < awayMs; t += 2000) {
        b.session.moveTo(Math.floor(random() * cells));
        world.run(2000);
      }
      const from = world.now();
      a.sim.offline(false);
      a.page.fire('visible');
      until(world, () => a.session.link.value === 'online');
      expect(world.now() - from).toBeLessThan(3000);
      frames(world, 5000, () => {
        a.session.chefs();
        b.session.chefs();
      });

      expect(a.session.stats.reconnects).toBeGreaterThan(reconnectsBefore);
      expect(a.session.me.value).toBe(me);
      expect(Math.abs(a.session.tick() - server.trueTick())).toBeLessThan(2);
      expectSettled(server, [a, b]);
      expect(b.session.stats.reconnects).toBe(0);
    });
  }
});

describe('W7 弱網路：兩個人同時斷線', () => {
  for (const [crew, net] of [
    [3, 'bad'],
    [4, '4g'],
  ] as const) {
    it(`${crew} 人局（${net}）：seats 1 與 2 同時斷線，其餘人不受影響，重連後全體收斂`, () => {
      const { world, server, clients } = startRoom(
        Array.from({ length: crew }, () => net),
        43,
      );
      const stays = clients.filter((_, i) => i !== 1 && i !== 2);
      const c1 = clients[1]!;
      const c2 = clients[2]!;
      const seat1 = c1.session.me.value;
      const seat2 = c2.session.me.value;
      const goal1 = server.game!.map.grid.w + 9;
      const goal2 = server.game!.map.grid.w * 5 + 9;
      c1.session.moveTo(goal1);
      c2.session.moveTo(goal2);
      world.run(30);
      c1.sim.cut();
      c2.sim.cut();

      // 斷線期間，在線玩家繼續操作
      stays[0]!.session.moveTo(server.game!.map.grid.w * 2 + 5);
      until(world, () => c1.session.stats.reconnects === 1 && c2.session.stats.reconnects === 1);
      frames(world, 10_000, () => {
        for (const c of clients) c.session.chefs();
      });

      for (const s of stays) expect(s.session.stats.reconnects).toBe(0);
      expect(c1.session.me.value).toBe(seat1);
      expect(c2.session.me.value).toBe(seat2);
      for (const seat of [seat1, seat2]) {
        const seqs = server.executed.filter((e) => e.seat === seat).map((e) => e.msg.s);
        expect(new Set(seqs).size).toBe(seqs.length);
      }
      expectSettled(server, clients);
    });
  }
});

describe('W7 弱網路：手上拿著東西時斷線與搶同一份物品', () => {
  it('拿東西斷線 5 秒（<10 秒）：物品仍在手上，檯面無複製品，雙方一致', () => {
    const { world, server, clients } = startRoom(['4g', '4g'], 53);
    const [a, b] = clients as [Client, Client];
    const seatB = b.session.me.value;
    const box = tomatoBoxes(server)[0]!;
    b.session.interact(box.id);
    until(world, () => server.game!.chefs.get(seatB)!.hold !== null, 10_000);
    expect(countTomatoes(server)).toEqual({ held: 1, onCounters: 0, total: 1 });

    b.sim.offline(true);
    b.sim.cut();
    world.run(5000);
    expect(countTomatoes(server)).toEqual({ held: 1, onCounters: 0, total: 1 });
    expect(server.game!.chefs.get(seatB)!.hold).not.toBeNull();

    b.sim.offline(false);
    b.page.fire('online');
    until(world, online(b));
    frames(world, 4000, () => {
      a.session.chefs();
      b.session.chefs();
    });
    expect(countTomatoes(server)).toEqual({ held: 1, onCounters: 0, total: 1 });
    expectEntitiesMatch(server, [a, b]);
  });

  it('拿東西斷線 12 秒（≥10 秒）：物品放到檯面，隊友拿走後重連，總數仍為 1 且一致', () => {
    const { world, server, clients } = startRoom(['4g', '4g'], 59);
    const [a, b] = clients as [Client, Client];
    const seatA = a.session.me.value;
    const seatB = b.session.me.value;
    const box = tomatoBoxes(server)[0]!;
    b.session.interact(box.id);
    until(world, () => server.game!.chefs.get(seatB)!.hold !== null, 10_000);

    b.sim.offline(true);
    b.sim.cut();
    world.run(12_000);
    expect(server.game!.chefs.get(seatB)!.hold).toBeNull();
    expect(countTomatoes(server)).toEqual({ held: 0, onCounters: 1, total: 1 });

    const dropped = server.game!.map.stations.find(
      (s) => s.kind === 'counter' && server.game!.kitchen.at(s.id).i?.t === 'food',
    )!;
    a.session.interact(dropped.id);
    until(world, () => server.game!.chefs.get(seatA)!.hold !== null, 10_000);
    expect(countTomatoes(server)).toEqual({ held: 1, onCounters: 0, total: 1 });

    b.sim.offline(false);
    b.page.fire('online');
    until(world, online(b));
    frames(world, 4000, () => {
      a.session.chefs();
      b.session.chefs();
    });
    expect(server.game!.chefs.get(seatB)!.hold).toBeNull();
    expect(server.game!.chefs.get(seatA)!.hold).not.toBeNull();
    expect(countTomatoes(server)).toEqual({ held: 1, onCounters: 0, total: 1 });
    expectEntitiesMatch(server, [a, b]);
  });

  it('三人局兩人同時拿東西斷線 12 秒：兩份分別落在不同空檯面，無覆蓋遺失', () => {
    const { world, server, clients } = startRoom(['4g', '4g', '4g'], 61);
    const seat1 = clients[1]!.session.me.value;
    const seat2 = clients[2]!.session.me.value;
    const boxes = tomatoBoxes(server);
    clients[1]!.session.interact(boxes[0]!.id);
    clients[2]!.session.interact(boxes[1]!.id);
    until(
      world,
      () => server.game!.chefs.get(seat1)!.hold !== null && server.game!.chefs.get(seat2)!.hold !== null,
      10_000,
    );
    expect(countTomatoes(server)).toEqual({ held: 2, onCounters: 0, total: 2 });

    clients[1]!.sim.offline(true);
    clients[2]!.sim.offline(true);
    clients[1]!.sim.cut();
    clients[2]!.sim.cut();
    world.run(RULES.dropHeldTicks * 50 + 2000);

    expect(server.game!.chefs.get(seat1)!.hold).toBeNull();
    expect(server.game!.chefs.get(seat2)!.hold).toBeNull();
    expect(countTomatoes(server)).toEqual({ held: 0, onCounters: 2, total: 2 });

    const droppedStations = server.game!.map.stations.filter(
      (s) => s.kind === 'counter' && server.game!.kitchen.at(s.id).i?.t === 'food',
    );
    expect(droppedStations).toHaveLength(2);
    expectEntitiesMatch(server, [clients[0]!]);

    for (const c of [clients[1]!, clients[2]!]) {
      c.sim.offline(false);
      c.page.fire('online');
    }
    until(world, () => online(clients[1]!)() && online(clients[2]!)());
    frames(world, 4000, () => {
      for (const c of clients) c.session.chefs();
    });
    expect(countTomatoes(server)).toEqual({ held: 0, onCounters: 2, total: 2 });
    expectEntitiesMatch(server, clients);
  });

  it('高延遲（good + awful）搶同一個東西：最多一人拿到，雙方看到同一位持有者', () => {
    const { world, server, clients } = startRoom(['good', 'awful'], 67);
    const [a, b] = clients as [Client, Client];
    const target = emptyCounters(server).find((s) => s.cell % server.game!.map.grid.w === 5)!;
    // 在檯面上放一份番茄
    server.game!.kitchen.at(target.id).i = { t: 'food', p: 'tomato' };
    world.run(1000);

    a.session.interact(target.id);
    b.session.interact(target.id);
    frames(world, 10_000, () => {
      a.session.chefs();
      b.session.chefs();
    });

    const counts = countTomatoes(server);
    expect(counts.total).toBe(1);
    expect(counts.held).toBeLessThanOrEqual(1);
    expectEntitiesMatch(server, [a, b]);
  });
});
