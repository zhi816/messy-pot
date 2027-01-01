import { describe, expect, it } from 'vitest';
import type { NetPreset } from '../../../src/client/net/net-presets.ts';
import { Q } from '../../../src/shared/config.ts';
import { poseAt } from '../../../src/shared/motion.ts';
import { pickupCell, tableStandCell } from '../../../src/shared/sim/escort.ts';
import type { HostGroupWire, SeatedGroupWire } from '../../../src/shared/sim/types.ts';
import { type Client, connect, FakeServer, profileOf, until, World } from './harness.ts';

/** 問題 85：帶位在 NETWORK.md §11.3 的弱網路下，兩支手機最後看到一樣、斷線的組會放回 */

const online = (c: Client) => () => c.session.link.value === 'online';
const group = (c: Client, gid: number) =>
  c.session.entities.get(`h${gid}`) as unknown as HostGroupWire | undefined;

function room(net: NetPreset, seed: number) {
  const world = new World();
  const server = new FakeServer(world);
  server.level = '1-4';
  const clients = [connect(server, 1, net, seed), connect(server, 2, net, seed)] as const;
  for (const c of clients) until(world, online(c), 60_000);
  world.run(4000);
  server.play();
  until(
    world,
    () =>
      clients.every(
        (c) =>
          c.session.entities.size > 0 && Object.keys(server.game!.entities()).some((k) => /^h\d+$/.test(k)),
      ),
    120_000,
  );
  const gid = Number(
    Object.keys(server.game!.entities())
      .find((k) => /^h\d+$/.test(k))!
      .slice(1),
  );
  // 弱網路下誰先加入不一定，座位號問伺服器
  const seats = [1, 2].map((n) => server.seats.find((x) => x.pid === profileOf(n).id)!.i) as [number, number];
  return { world, server, clients, gid, seats };
}

/** 第 seat 位走過去接 gid */
function fetch(server: FakeServer, c: Client, seat: number, gid: number): void {
  const game = server.game!;
  const pose = poseAt(game.chefs.get(seat)!.m, game.tick);
  const slot = (game.entities()[`h${gid}`] as unknown as HostGroupWire).slot;
  c.session.moveTo(pickupCell(game.map, { x: pose.x / Q, y: pose.y / Q }, game.level.seating!.host![slot]!));
  c.session.lead(gid, true);
}

describe.each(['bad', 'awful'] as const)('帶位・弱網路 %s', (net) => {
  it.each([1, 2, 3])('種子 %i：接人 → 走到桌邊 → 入座，兩邊看到一樣', (seed) => {
    const { world, server, clients, gid, seats } = room(net, seed);
    const [a, b] = clients;
    const game = server.game!;
    fetch(server, a, seats[0], gid);
    // 兩支手機都看到是第一位在帶
    until(world, () => clients.every((c) => (group(c, gid)?.tr?.length ?? 0) > 0), 60_000);
    expect(group(b, gid)?.by).toBe(seats[0]);
    // 另一位同時想接：伺服器不給
    b.session.lead(gid, true);
    world.run(4000);
    expect(group(a, gid)?.by).toBe(seats[0]);

    const sz = group(a, gid)!.sz;
    const tid = game.level.tables!.findIndex((t) => (t.seats ?? 4) >= sz);
    const pose = poseAt(game.chefs.get(seats[0])!.m, game.tick);
    a.session.moveTo(tableStandCell(game.map, { x: pose.x / Q, y: pose.y / Q }, tid)!);
    world.run(9000);
    a.session.seatGroup(gid, tid);
    until(world, () => clients.every((c) => !group(c, gid) && c.session.entities.has(`q${gid}`)), 60_000);
    const seated = (c: Client) => c.session.entities.get(`q${gid}`) as unknown as SeatedGroupWire;
    expect(seated(a).tid).toBe(tid);
    expect(seated(b)).toEqual(seated(a));
  });

  it('帶到一半斷線：另一支手機看到客人回候位區，可以接手', () => {
    const { world, server, clients, gid, seats } = room(net, 4);
    const [a, b] = clients;
    fetch(server, a, seats[0], gid);
    until(world, () => (group(b, gid)?.tr?.length ?? 0) > 0, 60_000);
    a.session.leave(true);
    until(world, () => group(b, gid) !== undefined && group(b, gid)!.by === undefined, 60_000);
    expect(group(b, gid)!.tr).toBeUndefined();
    fetch(server, b, seats[1], gid);
    until(world, () => (group(b, gid)?.tr?.length ?? 0) > 0, 60_000);
    expect(group(b, gid)!.by).toBe(seats[1]);
  });
});
