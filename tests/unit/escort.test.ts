import { describe, expect, it } from 'vitest';
import { hostGroupsOf } from '../../src/client/play/model/seating.ts';
import { TICK_HZ } from '../../src/shared/config.ts';
import { cellOf, cellX, cellY } from '../../src/shared/grid.ts';
import { levelById } from '../../src/shared/levels/index.ts';
import { besideTable, FOLLOW_GAP, followerSpots, tableStandCell } from '../../src/shared/sim/escort.ts';
import { Game } from '../../src/shared/sim/game.ts';
import type { HostGroupWire, SeatedGroupWire } from '../../src/shared/sim/types.ts';
import { chefAt, escort, pickUp, walking } from '../helpers/escort.ts';
import { Bench } from '../helpers/kitchen.ts';

/** 問題 85：廚師親自帶客人走到桌邊才能入座 */

const level = (id: string) => levelById(id)!;

const host = (g: Game, gid: number) => g.entities()[`h${gid}`] as unknown as HostGroupWire | undefined;
const seated = (g: Game, gid: number) => g.entities()[`q${gid}`] as unknown as SeatedGroupWire | undefined;

/** 直接放一組候位客人；自然進場的關掉，才不會搶座位 */
function queue(g: Game, gid: number, sz: number, slot = 0, patience = 90 * TICK_HZ): void {
  const inner = g as unknown as { hostQueue: object[]; nextArrivalTick: number; nextGroupId: number };
  inner.nextArrivalTick = Number.MAX_SAFE_INTEGER;
  inner.nextGroupId = Math.max(inner.nextGroupId, gid + 1000);
  const dishes = [g.level.cycle[0]![0]!];
  inner.hostQueue.push({ gid, sz, slot, b: g.tick, d: g.tick + patience, n: patience, dishes });
}

const bench = (id: string, crew = 2) => new Bench(level(id), crew, 7);
const stepOf = (b: Bench) => () => void b.run(1);
const why = (b: Bench) =>
  b.game
    .takeEvents()
    .filter((e) => e.e === 'nope')
    .map((e) => (e.x as { why: string }).why);

/** 走到某張桌子旁邊 */
function goTo(b: Bench, seat: number, tid: number): void {
  const cell = tableStandCell(b.game.map, chefAt(b.game, seat), tid)!;
  expect(b.game.move(seat, cell, b.game.tick)).toBe(true);
  for (let n = 0; n < 600 && walking(b.game, seat); n++) b.run(1);
  b.run(1);
}

describe('接客人', () => {
  it('在遠處認下不會跟；走到旁邊才開始跟', () => {
    const b = bench('1-4');
    queue(b.game, 1, 2);
    // 站著不動就認：走不到客人旁邊，馬上放掉
    b.game.lead(0, 1, true);
    expect(host(b.game, 1)!.by).toBeUndefined();
    expect(pickUp(b.game, 0, 1, stepOf(b))).toBe(true);
    expect(host(b.game, 1)).toMatchObject({ by: 0 });
    expect(host(b.game, 1)!.tr!.length).toBeGreaterThan(0);
  });

  it('走到一半改去做別的事，就不再佔著那一組', () => {
    const b = bench('1-4');
    queue(b.game, 1, 2);
    const [hx, hy] = level('1-4').seating!.host![0]!;
    b.game.move(0, cellOf(b.game.map.grid, hx - 1, hy), b.game.tick);
    b.game.lead(0, 1, true);
    b.run(2);
    expect(host(b.game, 1)).toMatchObject({ by: 0 });
    expect(host(b.game, 1)!.tr).toBeUndefined();
    b.game.move(0, b.game.map.spawns[0]!, b.game.tick);
    expect(host(b.game, 1)!.by).toBeUndefined();
  });

  it('一位廚師一次帶一組：改接另一組，前一組放回', () => {
    const b = bench('1-4');
    queue(b.game, 1, 2, 0);
    queue(b.game, 2, 2, 1);
    expect(pickUp(b.game, 0, 1, stepOf(b))).toBe(true);
    expect(pickUp(b.game, 0, 2, stepOf(b))).toBe(true);
    expect(host(b.game, 1)!.by).toBeUndefined();
    expect(host(b.game, 2)).toMatchObject({ by: 0 });
  });

  it('一組只能被一個人帶；再點一次取消後別人才接得走', () => {
    const b = bench('1-4');
    queue(b.game, 1, 2);
    expect(pickUp(b.game, 0, 1, stepOf(b))).toBe(true);
    b.game.takeEvents();
    expect(b.game.lead(1, 1, true)).toBe(false);
    expect(why(b)).toEqual(['led']);
    // 別人按取消不算數
    expect(b.game.lead(1, 1, false)).toBe(false);
    expect(host(b.game, 1)).toMatchObject({ by: 0 });
    b.game.lead(0, 1, false);
    expect(host(b.game, 1)!.by).toBeUndefined();
    expect(pickUp(b.game, 1, 1, stepOf(b))).toBe(true);
  });
});

describe('入座', () => {
  it('沒走到桌邊、或沒在帶，伺服器都拒絕', () => {
    const b = bench('1-4');
    queue(b.game, 1, 2);
    expect(b.game.seatGroup(0, 1, 3)).toBe(false);
    expect(why(b)).toEqual(['near']);
    expect(pickUp(b.game, 0, 1, stepOf(b))).toBe(true);
    // 2 人桌 tid=4 在內用區另一頭
    const spot = chefAt(b.game, 0);
    expect(besideTable(b.game.map, spot.x, spot.y, 4)).toBe(false);
    b.game.takeEvents();
    expect(b.game.seatGroup(0, 1, 4)).toBe(false);
    expect(why(b)).toEqual(['near']);
    goTo(b, 0, 4);
    expect(b.game.seatGroup(0, 1, 4)).toBe(true);
    expect(host(b.game, 1)).toBeUndefined();
    expect(seated(b.game, 1)).toMatchObject({ tid: 4 });
  });

  it('廚房裡就算離桌子很近也不能入座', () => {
    const { map } = new Game(level('1-4'), 1);
    for (let y = 0; y < map.grid.h; y++) {
      for (let x = 0; x < map.grid.w; x++) {
        if (map.floor[cellOf(map.grid, x, y)] === 1) continue;
        for (let tid = 0; tid < 8; tid++) expect(besideTable(map, x, y, tid)).toBe(false);
      }
    }
  });

  it.each(['1-4', '1-5', '1-6'])('%s 每一張桌子都走得到、坐得下', (id) => {
    const tables = level(id).tables!;
    for (let tid = 0; tid < tables.length; tid++) {
      // 辦桌那張大桌開局就保留給辦桌客
      if (tid === level(id).feast?.table) continue;
      const b = bench(id, 1);
      queue(b.game, 1, 1);
      expect(escort(b.game, 0, 1, tid, stepOf(b)), `${id} 桌 ${tid}`).toBe(true);
    }
  });

  it('兩人各帶一組到同一桌，只有一個成功，另一組還跟著', () => {
    const b = bench('1-4');
    queue(b.game, 1, 2, 0);
    queue(b.game, 2, 2, 1);
    expect(pickUp(b.game, 0, 1, stepOf(b))).toBe(true);
    expect(pickUp(b.game, 1, 2, stepOf(b))).toBe(true);
    goTo(b, 0, 1);
    goTo(b, 1, 1);
    expect(b.game.seatGroup(0, 1, 1)).toBe(true);
    b.game.takeEvents();
    expect(b.game.seatGroup(1, 2, 1)).toBe(false);
    expect(why(b)).toEqual(['taken']);
    expect(host(b.game, 2)).toMatchObject({ by: 1 });
  });
});

describe('上下樓、兩區', () => {
  /** 這一格在第幾個畫面（共用排算前面那個） */
  const screenOf = (id: string, x: number, y: number) =>
    level(id).screens!.findIndex(([ox, oy, w, h]) => x >= ox && x < ox + w && y >= oy && y < oy + h);

  it.each(['1-5', '1-6'])('%s 從 1F 帶到 2F，客人沿樓梯跟上去', (id) => {
    const b = bench(id, 1);
    const [hx, hy] = level(id).seating!.host![0]!;
    const home = screenOf(id, hx, hy);
    const up = level(id).tables!.findIndex(
      (t, tid) => tid !== level(id).feast?.table && screenOf(id, t.at[0], t.at[1]) !== home,
    );
    queue(b.game, 1, 2, 0);
    expect(pickUp(b.game, 0, 1, stepOf(b))).toBe(true);
    const cell = tableStandCell(b.game.map, chefAt(b.game, 0), up)!;
    b.game.move(0, cell, b.game.tick);
    const floors = new Set<number>();
    for (let n = 0; n < 600 && walking(b.game, 0); n++) {
      b.run(1);
      const trail = host(b.game, 1)!.tr!;
      // 廚師走過的每一格都是能走的地板，客人照著走不會穿牆
      for (const c of trail) expect(b.game.map.grid.walk[c]).toBe(1);
      // 剛起步時路還不夠長，後面的人還沒跟上
      const last = followerSpots(b.game.map, chefAt(b.game, 0), trail, 2).at(-1);
      if (last) floors.add(screenOf(id, Math.round(last.x), Math.round(last.y)));
    }
    b.run(1);
    expect(floors.size).toBe(2);
    expect(b.game.seatGroup(0, 1, up)).toBe(true);
    // 入座的客人從廚師旁邊走過去，不是從門口瞬移
    const walk = b.game.entities()[`w${seated(b.game, 1)!.ids[0]}`] as unknown as { from: number };
    expect(screenOf(id, cellX(b.game.map.grid, walk.from), cellY(b.game.map.grid, walk.from))).not.toBe(home);
  });

  it('1-4 廚房和內用兩區：帶進廚房客人也跟著', () => {
    const b = bench('1-4', 1);
    queue(b.game, 1, 2);
    expect(pickUp(b.game, 0, 1, stepOf(b))).toBe(true);
    b.game.move(0, b.game.map.spawns[0]!, b.game.tick);
    for (let n = 0; n < 600 && walking(b.game, 0); n++) b.run(1);
    b.run(1);
    const chef = chefAt(b.game, 0);
    for (const s of followerSpots(b.game.map, chef, host(b.game, 1)!.tr!, 2)) {
      expect(screenOf('1-4', Math.round(s.x), Math.round(s.y))).toBe(screenOf('1-4', chef.x, chef.y));
    }
  });
});

describe('1-6 辦桌', () => {
  it('辦桌客也要親自帶到大桌', () => {
    const b = bench('1-6', 1);
    const tid = level('1-6').feast!.table;
    queue(b.game, 1, 6);
    (b.game as unknown as { hostQueue: { feast?: boolean }[] }).hostQueue[0]!.feast = true;
    expect(b.game.seatGroup(0, 1, tid)).toBe(false);
    expect(why(b)).toEqual(['near']);
    expect(escort(b.game, 0, 1, tid, stepOf(b))).toBe(true);
  });
});

describe('放回候位區', () => {
  it.each([
    ['斷線', (g: Game) => g.halt(0)],
    ['離開', (g: Game) => g.removeChef(0)],
  ])('帶到一半%s：客人回到原來的候位格，別人接得走', (_, drop) => {
    const b = bench('1-4');
    queue(b.game, 1, 2, 2);
    expect(pickUp(b.game, 0, 1, stepOf(b))).toBe(true);
    drop(b.game);
    b.run(1);
    expect(host(b.game, 1)).toMatchObject({ slot: 2 });
    expect(host(b.game, 1)!.by).toBeUndefined();
    expect(host(b.game, 1)!.tr).toBeUndefined();
    expect(pickUp(b.game, 1, 1, stepOf(b))).toBe(true);
  });

  it('帶著走耐心照算，用完就走掉', () => {
    const b = bench('1-4');
    queue(b.game, 1, 2, 0, 10 * TICK_HZ);
    expect(pickUp(b.game, 0, 1, stepOf(b))).toBe(true);
    b.run(14 * TICK_HZ);
    expect(host(b.game, 1)).toBeUndefined();
    expect(seated(b.game, 1)).toBeUndefined();
    expect(b.game.summary().missed).toBe(1);
    expect(b.game.seatGroup(0, 1, 3)).toBe(false);
  });

  it('帶位中保留候位名額：新客人不會站到那一格', () => {
    const b = bench('1-4', 1);
    queue(b.game, 1, 2, 0);
    expect(pickUp(b.game, 0, 1, stepOf(b))).toBe(true);
    (b.game as unknown as { nextArrivalTick: number }).nextArrivalTick = b.game.tick;
    for (let n = 0; n < 40 * TICK_HZ; n++) {
      b.run(1);
      const waiting = Object.entries(b.game.entities())
        .filter(([k]) => k.startsWith('h'))
        .map(([, v]) => v as unknown as HostGroupWire);
      expect(waiting.filter((g) => g.slot === 0).length).toBeLessThanOrEqual(1);
      expect(waiting.length).toBeLessThanOrEqual(level('1-4').seating!.queueMax!);
    }
  });
});

describe('存檔與畫面', () => {
  it('存檔還原後還跟著同一位廚師，兩支手機算出來的位置一樣', () => {
    const b = bench('1-5');
    queue(b.game, 1, 4);
    expect(pickUp(b.game, 0, 1, stepOf(b))).toBe(true);
    goTo(b, 0, 2);
    const restored = Game.load(b.game.level, JSON.parse(JSON.stringify(b.game.save())));
    expect(restored.entities()).toEqual(b.game.entities());
    const view = (g: Game) => hostGroupsOf(new Map(Object.entries(g.entities())), g.level, g.tick, g.map);
    expect(view(restored)).toEqual(view(b.game));
    const [mine] = view(restored);
    expect(mine!.spots).toHaveLength(4);
    expect(restored.seatGroup(0, 1, 2)).toBe(true);
  });

  it('跟在後面的客人一個接一個，不疊在廚師身上', () => {
    const { map } = new Game(level('1-4'), 1);
    const at = (x: number, y: number) => cellOf(map.grid, x, y);
    const spots = followerSpots(map, { x: 14, y: 2 }, [at(11, 2), at(12, 2), at(13, 2), at(14, 2)], 3);
    expect(spots.map((s) => Number(s.x.toFixed(2)))).toEqual([13.4, 12.8, 12.2]);
    expect(spots.every((s) => s.y === 2)).toBe(true);
    expect(FOLLOW_GAP).toBeGreaterThan(0.5);
  });
});
