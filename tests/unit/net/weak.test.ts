import { afterAll, describe, expect, it } from 'vitest';
import type { NetCondition } from '../../../src/client/contract.ts';
import { NET_PRESETS, type NetPreset } from '../../../src/client/net/net-presets.ts';
import { seeded } from '../../../src/client/net/netsim.ts';
import { NET, Q, TICK_MS } from '../../../src/shared/config.ts';
import { type Motion, poseAt } from '../../../src/shared/motion.ts';
import { type Client, connect, FakeServer, frames, until, World } from './harness.ts';

/**
 * NETWORK.md §11.3 的情境，種子固定。數字會印出來（--reporter=verbose），調整參數前後可以比較。
 */
const PRESETS = Object.keys(NET_PRESETS) as NetPreset[];
const SEEDS = [1, 2, 3, 4, 5, 6];
const BACKDATE_TICKS = Math.floor(NET.backdateMaxMs / TICK_MS);
const report: Record<string, Record<string, number | string>> = {};
const note = (row: string, values: Record<string, number | string>) => {
  report[row] = { ...report[row], ...values };
};
const round = (v: number) => Math.round(v * 100) / 100;
afterAll(() => console.table(report));

/** 畫面上的位置和伺服器在 tick 時的位置差幾格 */
const apart = (p: { x: number; y: number }, m: Motion, tick: number) => {
  const at = poseAt(m, tick);
  return Math.hypot(p.x - at.x / Q, p.y - at.y / Q);
};

const online = (c: Client) => () => c.session.link.value === 'online';

interface Result {
  taps: number;
  corrections: number;
  maxCorrection: number;
  snaps: number;
  /** 沒有 snap 事件的畫格裡，自己的角色一格畫面移動最多幾格 */
  jump: number;
  /** 前面沒有「太晚送到的意圖」可以解釋的修正 */
  unexplained: number;
  clock: number;
  backwards: number;
  /** 停手後，每個人看到的每個角色和伺服器差最多幾格 */
  settled: number;
  /** 進行中，別人的角色和伺服器上同一時刻的平均差距（刻意慢 100–300 ms 顯示） */
  remote: number;
  bytes: number;
  repeated: number;
}

/** 兩個人在同一個房間亂點 40 秒，然後停手 */
function play(net: NetPreset | NetCondition, seed: number, stations: boolean): Result {
  const world = new World();
  const server = new FakeServer(world);
  const clients = [1, 2].map((n) => connect(server, n, net, seed));
  for (const c of clients) until(world, online(c));
  world.run(4000);
  server.play();
  world.run(4000);

  const random = seeded(seed * 31);
  const { grid, stations: all } = server.game!.map;
  const r: Result = {
    taps: 0,
    corrections: 0,
    maxCorrection: 0,
    snaps: 0,
    jump: 0,
    unexplained: 0,
    clock: 0,
    backwards: 0,
    settled: 0,
    remote: 0,
    bytes: 0,
    repeated: 0,
  };
  const eyes = clients.map((c) => ({
    c,
    last: null as { x: number; y: number } | null,
    tick: 0,
    fixed: 0,
    snaps: 0,
  }));
  const from = [0, 1].map((i) => server.bytes(i));
  let remote = 0;
  let samples = 0;
  let next = 0;
  const watch = () => {
    for (const eye of eyes) {
      const { session } = eye.c;
      const tick = session.tick();
      r.clock = Math.max(r.clock, Math.abs(tick - server.trueTick()));
      if (tick < eye.tick) r.backwards++;
      eye.tick = tick;
      for (const p of session.chefs()) {
        if (p.seat !== session.me.value) {
          remote += apart(p, server.game!.chefs.get(p.seat)!.m, server.trueTick());
          samples++;
          continue;
        }
        const snapped = session.stats.snaps > eye.snaps;
        if (eye.last && !snapped) r.jump = Math.max(r.jump, Math.hypot(p.x - eye.last.x, p.y - eye.last.y));
        eye.last = { x: p.x, y: p.y };
        eye.snaps = session.stats.snaps;
      }
      if (session.stats.corrections > eye.fixed) {
        eye.fixed = session.stats.corrections;
        const recent = server.executed.filter((e) => e.seat === session.me.value).slice(-6);
        if (!recent.some((e) => e.late > BACKDATE_TICKS)) r.unexplained++;
      }
    }
  };
  frames(world, 40_000, () => {
    if (world.now() > next) {
      next = world.now() + 250 + random() * 1200;
      const { session } = clients[random() < 0.5 ? 0 : 1]!;
      if (stations && random() < 0.6) session.interact(all[Math.floor(random() * all.length)]!.id);
      else session.moveTo(Math.floor(random() * grid.walk.length));
      r.taps++;
    }
    watch();
  });
  r.bytes = (server.bytes(0) + server.bytes(1) - from[0]! - from[1]!) / 2 / 40;
  r.remote = remote / samples;

  frames(world, 8000, watch);
  for (const c of clients) {
    for (const p of c.session.chefs()) {
      r.settled = Math.max(r.settled, apart(p, server.game!.chefs.get(p.seat)!.m, server.trueTick()));
    }
    r.corrections += c.session.stats.corrections;
    r.maxCorrection = Math.max(r.maxCorrection, c.session.stats.maxCorrection);
    r.snaps += c.session.stats.snaps;
  }
  for (const seat of [0, 1]) {
    const order = server.executed.filter((e) => e.seat === seat).map((e) => e.msg.s);
    r.repeated += order.filter((s, i) => i > 0 && s <= order[i - 1]!).length;
  }
  return r;
}

const MOST = ['maxCorrection', 'jump', 'clock', 'settled', 'remote', 'bytes'] as const;

function total(net: NetPreset | NetCondition, stations: boolean): Result {
  const all = SEEDS.map((seed) => play(net, seed, stations));
  const sum = { ...all[0]! };
  for (const r of all.slice(1)) {
    for (const key of Object.keys(sum) as (keyof Result)[]) {
      const most = (MOST as readonly string[]).includes(key);
      sum[key] = most ? Math.max(sum[key], r[key]) : sum[key] + r[key];
    }
  }
  return sum;
}

const show = (r: Result) => Object.fromEntries(Object.entries(r).map(([k, v]) => [k, round(v)]));
const CLOCK_LIMIT: Record<NetPreset, number> = { good: 1, '4g': 1, bad: 2, awful: 3 };

describe('弱網路：兩個人邊走邊點', () => {
  for (const net of PRESETS) {
    it(`${net}：對時、順序、收斂都成立`, () => {
      const r = total(net, true);
      note(`${net} 走路＋工作站`, show(r));
      expect(r.clock).toBeLessThan(CLOCK_LIMIT[net]);
      expect(r.backwards).toBe(0);
      expect(r.repeated).toBe(0);
      expect(r.settled).toBeLessThan(0.01);
      // 沒宣告 snap 的移動，一個畫格不能跳超過平滑拉回的上限
      expect(r.jump).toBeLessThan(NET.snapCells);
      if (net === 'good' || net === '4g') {
        expect(r.snaps).toBe(0);
        expect(r.maxCorrection).toBeLessThan(NET.snapCells);
        expect(r.corrections / r.taps).toBeLessThan(0.02);
      }
    });

    it(`${net}：只走路時，預測和伺服器完全相同，除非意圖晚到超過 ${NET.backdateMaxMs} ms`, () => {
      const r = total(net, false);
      note(`${net} 只走路`, show(r));
      expect(r.unexplained).toBe(0);
      if (net === 'good' || net === '4g') expect(r.corrections).toBe(0);
      expect(r.settled).toBeLessThan(0.01);
    });
  }

  it('差網路但沒有遺失：延遲在回推範圍內，走路一次都不用修正', () => {
    const r = total({ ...NET_PRESETS.bad, loss: 0 }, false);
    note('bad 無遺失 只走路', show(r));
    expect(r.corrections).toBe(0);
  });
});

describe('弱網路：斷線後重連', () => {
  for (const net of PRESETS) {
    it(`${net}：切斷後回到原座位，意圖不重複也不遺漏最後一個`, () => {
      const times: number[] = [];
      for (let seed = 1; seed <= 20; seed++) {
        const world = new World();
        const server = new FakeServer(world);
        const [a, b] = [1, 2].map((n) => connect(server, n, net, seed)) as [Client, Client];
        for (const c of [a, b]) until(world, online(c));
        world.run(4000);
        server.play();
        world.run(6000 + seed * 137);
        const goal = server.game!.map.grid.w + 9; // (9, 1)
        const me = a.session.me.value; // 誰先連上就坐前面，不一定是 0
        a.session.moveTo(goal);
        world.run((seed * 53) % 700); // 有時已送到、有時還在路上
        a.sim.cut();
        const from = world.now();
        until(world, () => a.session.stats.reconnects === 1);
        times.push(world.now() - from);
        frames(world, 12_000, () => a.session.chefs());
        const mine = server.executed.filter((e) => e.seat === me);
        expect(new Set(mine.map((e) => e.msg.s)).size).toBe(mine.length);
        expect(a.session.me.value).toBe(me);
        const { m } = server.game!.chefs.get(me)!;
        expect([m.x / Q, m.y / Q]).toEqual([9, 1]);
        for (const c of [a, b]) {
          const seen = c.session.chefs().find((p) => p.seat === me)!;
          expect([seen.x, seen.y]).toEqual([9, 1]);
        }
        expect(b.session.stats.reconnects).toBe(0);
      }
      times.sort((x, y) => x - y);
      note(`${net} 重連`, { 中位數: times[10]!, 最久: times[19]! });
      if (net !== 'awful') expect(times[19]).toBeLessThan(3000);
      else expect(times[10]).toBeLessThan(4000);
    });
  }

  it('殭屍連線：每種網路都會發現並回到座位', () => {
    for (const net of PRESETS) {
      const times: number[] = [];
      for (const seed of SEEDS) {
        const world = new World();
        const server = new FakeServer(world);
        const a = connect(server, 1, net, seed);
        until(world, online(a));
        server.play();
        world.run(8000 + seed * 311);
        a.sim.strand();
        times.push(until(world, () => a.session.stats.reconnects === 1));
      }
      note(`${net} 殭屍`, { 最快: Math.min(...times), 最久: Math.max(...times) });
      expect(Math.max(...times)).toBeLessThan(15_000);
    }
  });

  it('混合房間：一個人很差，不影響另一個人', () => {
    const world = new World();
    const server = new FakeServer(world);
    const a = connect(server, 1, 'good', 3);
    const b = connect(server, 2, 'awful', 3);
    for (const c of [a, b]) until(world, online(c));
    world.run(3000);
    server.play();
    const cells = server.game!.map.grid.walk.length;
    const random = seeded(9);
    let next = 0;
    frames(world, 60_000, () => {
      if (world.now() > next) {
        next = world.now() + 700;
        a.session.moveTo(Math.floor(random() * cells));
        b.session.moveTo(Math.floor(random() * cells));
      }
      a.session.chefs();
      b.session.chefs();
    });
    expect(a.session.stats).toMatchObject({ corrections: 0, reconnects: 0 });
  });
});
