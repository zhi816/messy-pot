import { describe, expect, it } from 'vitest';
import { hostGroupsOf, waitingOffsets } from '../../src/client/play/model/seating.ts';
import { TICK_HZ } from '../../src/shared/config.ts';
import { cellOf } from '../../src/shared/grid.ts';
import { levelById } from '../../src/shared/levels/index.ts';
import { FOLLOW_APART, followerSpots, type Spot, tableStandCell } from '../../src/shared/sim/escort.ts';
import { Game } from '../../src/shared/sim/game.ts';
import { chefAt, pickUp, walking } from '../helpers/escort.ts';
import { Bench } from '../helpers/kitchen.ts';

/** 問題 111：帶幾人組就看得到幾個人跟著走，彼此不疊在一起 */

const closest = (spots: readonly Spot[]): number => {
  let min = Number.POSITIVE_INFINITY;
  for (let i = 0; i < spots.length; i++)
    for (let j = i + 1; j < spots.length; j++)
      min = Math.min(min, Math.hypot(spots[i]!.x - spots[j]!.x, spots[i]!.y - spots[j]!.y));
  return min;
};
const apart = (spots: readonly Spot[]) => expect(closest(spots)).toBeGreaterThanOrEqual(FOLLOW_APART - 1e-6);

/** 直接放一組候位客人，自然進場的關掉 */
function queue(g: Game, sz: number): void {
  const inner = g as unknown as {
    hostQueue: object[];
    nextArrivalTick: number;
    nextGroupId: number;
  };
  inner.nextArrivalTick = Number.MAX_SAFE_INTEGER;
  inner.nextGroupId = 100;
  const d = g.tick + 300 * TICK_HZ;
  inner.hostQueue.push({
    gid: 1,
    sz,
    slot: 0,
    b: g.tick,
    d,
    n: 300 * TICK_HZ,
    dishes: [g.level.cycle[0]![0]!],
  });
}

const view = (g: Game) => hostGroupsOf(new Map(Object.entries(g.entities())), g.level, g.tick, g.map)[0]!;

describe.each(['1-4', '1-5', '1-6'])('%s 帶一整組走到桌邊', (id) => {
  it.each([4, 6])('%i 人：一路上不重疊、不踩到牆和桌椅，到桌邊看得到每一個人', (sz) => {
    const level = levelById(id)!;
    const b = new Bench(level, 1, 7);
    queue(b.game, sz);
    expect(pickUp(b.game, 0, 1, () => void b.run(1))).toBe(true);
    // 挑離候位區最遠的那張夠大的桌子，路上會轉彎
    const [hx, hy] = level.seating!.host![0]!;
    const far = (t: readonly [number, number]) => Math.hypot(t[0] - hx, t[1] - hy);
    const tid = level
      .tables!.map((t, i) => ({ t, i }))
      .filter(({ t }) => (t.seats ?? 0) >= sz)
      .sort((a, c) => far(c.t.at) - far(a.t.at))[0]!.i;
    b.game.move(0, tableStandCell(b.game.map, chefAt(b.game, 0), tid)!, b.game.tick);
    const { grid } = b.game.map;
    let most = 0;
    for (let n = 0; n < 900 && walking(b.game, 0); n++) {
      b.run(1);
      const spots = view(b.game).spots!;
      most = Math.max(most, spots.length);
      apart([chefAt(b.game, 0), ...spots]);
      for (const s of spots) expect(grid.walk[cellOf(grid, Math.round(s.x), Math.round(s.y))]).toBe(1);
    }
    b.run(1);
    expect(most).toBe(sz);
    expect(view(b.game).spots).toHaveLength(sz);
  });
});

describe('排隊位置', () => {
  const { map } = new Game(levelById('1-4')!, 1);
  const trail = (...cells: [number, number][]) => cells.map(([x, y]) => cellOf(map.grid, x, y));

  it('剛起步：路只夠排一個人，其他人先不算跟上，不全擠在同一格', () => {
    const spots = followerSpots(map, { x: 13, y: 2 }, trail([12, 2], [13, 2]), 6);
    expect(spots).toEqual([{ x: 12.4, y: 2 }]);
  });

  it('轉直角：沿路量夠了但直線太近的，再往後排', () => {
    const chef = { x: 14.3, y: 2 };
    const spots = followerSpots(
      map,
      chef,
      trail([11, 5], [11, 4], [11, 3], [11, 2], [12, 2], [13, 2], [14, 2]),
      6,
    );
    expect(spots).toHaveLength(6);
    apart([chef, ...spots]);
  });

  it('走回頭路：去程和回程不排在一起', () => {
    const chef = { x: 12, y: 2 };
    const path = trail([9, 2], [10, 2], [11, 2], [12, 2], [13, 2], [14, 2], [13, 2], [12, 2]);
    const spots = followerSpots(map, chef, path, 6);
    expect(spots.length).toBeGreaterThan(1);
    apart([chef, ...spots]);
  });

  it.each([1, 2, 4, 6])('候位時 %i 人組站 %i 個位置，都在自己那一格附近', (sz) => {
    const offsets = waitingOffsets(sz);
    expect(offsets).toHaveLength(sz);
    expect(closest(offsets.map(([x, y]) => ({ x, y })))).toBeGreaterThan(sz > 1 ? 0.2 : 0);
    for (const [x, z] of offsets) expect(Math.max(Math.abs(x), Math.abs(z))).toBeLessThanOrEqual(0.3);
  });
});
