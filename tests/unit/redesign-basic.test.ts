import { describe, expect, it } from 'vitest';
import { cellOf } from '../../src/shared/grid.ts';
import { levelById } from '../../src/shared/levels/index.ts';
import { parseLevel } from '../../src/shared/levels/parse.ts';
import { Game } from '../../src/shared/sim/game.ts';
import { boxItem } from '../../src/shared/sim/kitchen.ts';
import { orderInterval } from '../../src/shared/sim/orders.ts';
import type { OrderWire } from '../../src/shared/sim/types.ts';
import { Bench } from '../helpers/kitchen.ts';

const ordersOf = (g: Game): OrderWire[] =>
  Object.entries(g.entities())
    .filter(([k]) => /^o\d+$/.test(k))
    .map(([, v]) => v as unknown as OrderWire);

describe('1-1、1-2、1-3、2-1、2-2 重設計規則驗證', () => {
  it('1-1：碗裝餛飩湯＋無限冬瓜茶，單人出客間隔 26 秒', () => {
    const lv = levelById('1-1')!;
    expect(orderInterval(lv, 1)).toBe(26);
    const g = new Game(lv, 2);
    expect(g.map.stations.some((s) => s.kind === 'bowls')).toBe(true);
    expect(g.map.stations.some((s) => s.kind === 'plates')).toBe(false);
    const disp = g.map.stations.find((s) => s.kind === 'dispenser')!;
    expect(g.kitchen.at(disp.id).stk).toBeUndefined();
  });

  it('1-2：冷藏櫃 R 與冬瓜茶機 L 皆有存量（多人 3/3、單人 6/6），倉庫 U 搬箱補滿不超上限', () => {
    const lv = levelById('1-2')!;
    const solo = new Bench(lv, 1);
    const cooler = solo.game.map.stations.find((s) => s.kind === 'cooler')!;
    const disp = solo.game.map.stations.find((s) => s.kind === 'dispenser')!;
    expect(solo.game.kitchen.at(cooler.id).stk).toMatchObject({ n: 6, cap: 6, item: 'cucumber-salad' });
    expect(solo.game.kitchen.at(disp.id).stk).toMatchObject({ n: 6, cap: 6, item: 'winter-melon-tea' });

    const team = new Bench(lv, 4);
    expect(team.game.kitchen.at(cooler.id).stk).toMatchObject({ n: 3, cap: 3 });
    expect(team.game.kitchen.at(disp.id).stk).toMatchObject({ n: 3, cap: 3 });

    // 拿 1 份再從倉庫補 1 箱（+3），上限鎖在 3
    team.use(cooler.id);
    expect(team.game.kitchen.at(cooler.id).stk!.n).toBe(2);
    team.give({ t: 'food', p: boxItem('cucumber-salad') });
    const ev = team.use(cooler.id);
    expect(ev.some((e) => e.e === 'stock')).toBe(true);
    expect(team.game.kitchen.at(cooler.id).stk!.n).toBe(3);
  });

  it('1-3：自動入座桌邊關，1P 同時佔桌不超過 maxGroups[0]=2，且同時有碗與盤要洗', () => {
    const lv = levelById('1-3')!;
    expect(lv.seating?.mode).toBe('auto');
    expect(lv.seating?.maxGroups).toEqual([2, 3, 3, 4]);
    expect(lv.wash).toBe(true);
    const b = new Bench(lv, 1);
    expect(b.game.map.stations.some((s) => s.kind === 'bowls')).toBe(true);
    expect(b.game.map.stations.some((s) => s.kind === 'plates')).toBe(true);
    b.run(20 * 120);
    const tablesUsed = new Set(
      ordersOf(b.game)
        .map((o) => (o.at ? b.game.map.byId.get(o.at)?.table : undefined))
        .filter((t) => t !== undefined),
    );
    expect(tablesUsed.size).toBeLessThanOrEqual(2);
  });

  it('2-1：外帶窗關卡，單人出客間隔 26 秒且豆漿不限量', () => {
    const lv = levelById('2-1')!;
    expect(orderInterval(lv, 1)).toBe(26);
    expect(lv.window).toEqual([
      [3, 5],
      [5, 5],
      [7, 5],
    ]);
    const g = new Game(lv, 2);
    const disp = g.map.stations.find((s) => s.kind === 'dispenser')!;
    expect(g.kitchen.at(disp.id).stk).toBeUndefined();
    expect(g.map.stations.filter((s) => s.kind === 'serve')).toHaveLength(3);
  });

  it('2-2：混合外帶窗 70%＋內用 30%，P 保留為出餐口且出餐不會錯送給內用桌，save/load 一致', () => {
    const lv = levelById('2-2')!;
    const map = parseLevel(lv);
    expect(map.byCell.get(cellOf(map.grid, 0, 5))?.kind).toBe('serve');
    expect(map.byCell.get(cellOf(map.grid, 0, 6))?.kind).toBe('serve');
    expect(map.stations.filter((s) => s.kind === 'assemble')).toHaveLength(2);

    // 200 筆客流分配比例驗證（約 70% window / 30% dine）
    const gFlow = new Game(lv, 4, 12345) as unknown as { flowChoice: (i: number) => 'window' | 'dine' };
    let win = 0;
    let dine = 0;
    for (let i = 0; i < 200; i++) {
      if (gFlow.flowChoice(i) === 'window') win++;
      else dine++;
    }
    expect(win / 200).toBeGreaterThan(0.58);
    expect(win / 200).toBeLessThan(0.82);
    expect(dine + win).toBe(200);

    // 出餐口 P 只能配給窗口單（o.at === undefined），不可隔空送到內用桌
    const b = new Bench(lv, 4, 7);
    const save = b.game.save();
    const chair = b.game.map.stations.find((s) => s.kind === 'chair')!;
    const serve = b.game.map.stations.find((s) => s.kind === 'serve')!;
    save.orders = [
      { id: 1, r: ['soy-milk'], got: 0, b: save.tick, d: save.tick + 400, n: 400, at: chair.id, held: 0 },
    ];
    save.arrivals = [];
    const gOnlyDine = Game.load(lv, save);
    gOnlyDine.chefs.get(0)!.hold = { t: 'food', p: 'soy-milk' };
    gOnlyDine.interact(0, serve.id, gOnlyDine.tick);
    for (let i = 0; i < 120; i++) gOnlyDine.step();
    const evs = gOnlyDine.takeEvents();
    expect(evs.some((e) => e.e === 'nope' && (e.x as { why?: string })?.why === 'order')).toBe(true);
    expect(evs.some((e) => e.e === 'serve')).toBe(false);

    // 加入窗口單後，端豆漿去 P 會送到窗口單而不是內用桌
    const saveBoth = b.game.save();
    saveBoth.orders = [
      {
        id: 1,
        r: ['soy-milk'],
        got: 0,
        b: saveBoth.tick,
        d: saveBoth.tick + 200,
        n: 400,
        at: chair.id,
        held: 0,
      },
      { id: 2, r: ['soy-milk'], got: 0, b: saveBoth.tick, d: saveBoth.tick + 600, n: 600, stand: 0, held: 0 },
    ];
    saveBoth.arrivals = [];
    const gBoth = Game.load(lv, saveBoth);
    gBoth.chefs.get(0)!.hold = { t: 'food', p: 'soy-milk' };
    gBoth.interact(0, serve.id, gBoth.tick);
    for (let i = 0; i < 120; i++) gBoth.step();
    const bothOrders = ordersOf(gBoth);
    expect(bothOrders).toHaveLength(1);
    expect(bothOrders[0]!.at).toBe(chair.id);

    // save/load 一致性
    const restored = Game.load(lv, JSON.parse(JSON.stringify(gBoth.save())));
    expect(restored.entities()).toEqual(gBoth.entities());
  });
});
