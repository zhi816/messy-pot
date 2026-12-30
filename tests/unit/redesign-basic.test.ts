import { describe, expect, it } from 'vitest';
import { cellOf } from '../../src/shared/grid.ts';
import { levelById } from '../../src/shared/levels/index.ts';
import { parseLevel } from '../../src/shared/levels/parse.ts';
import { Game } from '../../src/shared/sim/game.ts';
import { boxItem } from '../../src/shared/sim/kitchen.ts';
import { groupsForCrew, orderInterval, patienceSeconds } from '../../src/shared/sim/orders.ts';
import type { OrderWire } from '../../src/shared/sim/types.ts';
import { Bench } from '../helpers/kitchen.ts';

const ordersOf = (g: Game): OrderWire[] =>
  Object.entries(g.entities())
    .filter(([k]) => /^o\d+$/.test(k))
    .map(([, v]) => v as unknown as OrderWire);

describe('1-1、1-2、1-3、2-1、2-2 重設計規則驗證', () => {
  it('1-1：碗裝餛飩湯＋無限冬瓜茶，新間隔與耐心，單人不啟用 soloRelief', () => {
    const lv = levelById('1-1')!;
    expect(lv.soloRelief).toBeUndefined();
    expect(orderInterval(lv, 1)).toBe(20);
    expect(orderInterval(lv, 4)).toBe(4.2);
    expect(patienceSeconds(0, lv, false, 1, 'dine')).toBe(80);
    expect(patienceSeconds(0, lv, false, 4, 'dine')).toBe(60);
    const g = new Game(lv, 2);
    expect(g.map.stations.some((s) => s.kind === 'bowls')).toBe(true);
    expect(g.map.stations.some((s) => s.kind === 'plates')).toBe(false);
    const disp = g.map.stations.find((s) => s.kind === 'dispenser')!;
    expect(g.kitchen.at(disp.id).stk).toBeUndefined();
  });

  it('問題 74：1-1 與 1-2 連續出 20 碗餛飩湯，碗總數守恆且不變盤子；要洗關卡經 returningBowls 進髒碗', () => {
    for (const id of ['1-1', '1-2'] as const) {
      const lv = levelById(id)!;
      const g = new Game(lv, 2, 42);
      g.addChef(0);
      const serve = g.map.stations.find((s) => s.kind === 'serve')!;
      const bowls0 = g.kitchen.cleanBowls;
      const plates0 = g.kitchen.clean;
      expect(bowls0).toBeGreaterThan(0);
      for (let i = 0; i < 20; i++) {
        const save = g.save();
        save.orders = [
          {
            id: 500 + i,
            r: ['wonton-soup'],
            got: 0,
            b: save.tick,
            d: save.tick + 1200,
            n: 1200,
            stand: 0,
            held: 0,
          },
        ];
        save.arrivals = [];
        const stepG = Game.load(lv, save);
        expect(stepG.kitchen.cleanBowls, `${id} 第 ${i + 1} 碗出餐前`).toBe(bowls0);
        // 模擬玩家真的從碗架扣 1 個碗再出餐
        stepG.kitchen.cleanBowls--;
        stepG.chefs.get(0)!.hold = { t: 'plate', c: ['boil(wonton)', 'scallion+'], k: 'bowl' };
        stepG.interact(0, serve.id, stepG.tick);
        for (let t = 0; t < 160; t++) stepG.step();
        expect(stepG.kitchen.cleanBowls, `${id} 第 ${i + 1} 碗出餐後`).toBe(bowls0);
        expect(stepG.kitchen.clean, `${id} 第 ${i + 1} 碗盤數不可增加`).toBe(plates0);
      }
    }

    // 要洗關卡：碗出餐後應進入 returningBowls，到期呼叫 toSink(1, 1) 進 dirtyBowls 而非盤子
    const washLv = {
      ...levelById('1-1')!,
      id: 't-wash-bowl',
      wash: true,
      map: ['#1=B=W=P#', '#.......#'],
      spawns: [
        [1, 1],
        [2, 1],
        [3, 1],
        [4, 1],
      ] as const,
    };
    const wg = new Game(washLv, 1, 7);
    wg.addChef(0);
    const wServe = wg.map.stations.find((s) => s.kind === 'serve')!;
    const wSink = wg.map.stations.find((s) => s.kind === 'sink')!;
    const save = wg.save();
    save.orders = [
      { id: 1, r: ['wonton-soup'], got: 0, b: save.tick, d: save.tick + 1200, n: 1200, held: 0 },
    ];
    save.arrivals = [];
    const run = Game.load(washLv, save);
    run.kitchen.cleanBowls--;
    run.chefs.get(0)!.hold = { t: 'plate', c: ['boil(wonton)', 'scallion+'], k: 'bowl' };
    run.interact(0, wServe.id, run.tick);
    for (let t = 0; t < 40; t++) run.step();
    const savedMid = JSON.parse(JSON.stringify(run.save()));
    expect(savedMid.returningBowls?.length).toBe(1);
    const reloaded = Game.load(washLv, savedMid);
    for (let t = 0; t < 160; t++) reloaded.step();
    expect(reloaded.kitchen.at(wSink.id).dirty).toBe(1);
    expect(reloaded.kitchen.at(wSink.id).dirtyBowls).toBe(1);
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

  it('2-1：外帶窗關卡，新間隔與外帶耐心，單人不啟用 soloRelief', () => {
    const lv = levelById('2-1')!;
    expect(lv.soloRelief).toBeUndefined();
    expect(orderInterval(lv, 1)).toBe(18);
    expect(patienceSeconds(0, lv, false, 1, 'window')).toBe(75);
    expect(patienceSeconds(0, lv, false, 4, 'window')).toBe(55);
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

  it('關卡格式擴充：groupsByCrew、依人數耐心、窗口與機車分開耐心、soloRelief 僅限五關', () => {
    const lv14 = levelById('1-4')!;
    expect(groupsForCrew(lv14.seating, 1)).toEqual({ '1': 0.6, '2': 0.4 });
    expect(groupsForCrew(lv14.seating, 4)).toEqual({ '1': 0.25, '2': 0.4, '4': 0.25, '6': 0.1 });
    const lv22 = levelById('2-2')!;
    expect(patienceSeconds(0, lv22, false, 1, 'window')).toBe(80);
    expect(patienceSeconds(0, lv22, false, 1, 'dine')).toBe(60);
    expect(patienceSeconds(0, lv22, false, 4, 'window')).toBe(60);
    const curbLv = {
      ...lv22,
      sim: { ...lv22.sim!, curbPatienceSec: { '1': 75, '2': 50, '3': 45, '4': 45 } },
    };
    expect(patienceSeconds(0, curbLv, false, 1, 'curb')).toBe(75);
    expect(patienceSeconds(0, curbLv, false, 2, 'curb')).toBe(50);
    expect(patienceSeconds(0, curbLv, false, 4, 'curb')).toBe(45);
    // basic 分支範圍內 soloRelief 僅限 1-4 與 2-5
    for (const id of ['1-1', '1-2', '1-3', '2-1', '2-2']) expect(levelById(id)!.soloRelief).toBeUndefined();
    for (const id of ['1-4', '2-5']) expect(levelById(id)!.soloRelief).toBe(true);
  });

  it('2-2：窗口站滿時外帶客人原地等待不改坐桌子；內用桌滿時內用客人不跑去窗口', () => {
    const lv = levelById('2-2')!;
    const gBase = new Game(lv, 4, 12345);
    const gProbe = gBase as unknown as {
      flowChoice: (i: number) => 'window' | 'dine';
      releaseOrders: () => void;
    };
    let winIdx = -1;
    let dineIdx = -1;
    for (let i = 0; i < 40; i++) {
      const c = gProbe.flowChoice(i);
      if (c === 'window' && winIdx < 0) winIdx = i;
      if (c === 'dine' && dineIdx < 0) dineIdx = i;
    }
    expect(winIdx).toBeGreaterThanOrEqual(0);
    expect(dineIdx).toBeGreaterThanOrEqual(0);

    // 1. 窗口 5 站位全滿，下一位是外帶客人：即使有空桌也不准坐進去
    const sWin = gBase.save();
    sWin.queue.next = winIdx;
    sWin.arrivals = [];
    sWin.orders = Array.from({ length: 5 }, (_, s) => ({
      id: 900 + s,
      r: ['soy-milk'],
      got: 0,
      b: sWin.tick,
      d: sWin.tick + 1200,
      n: 1200,
      stand: s,
      held: 0,
    }));
    const gWinFull = Game.load(lv, sWin);
    (gWinFull as unknown as { releaseOrders: () => void }).releaseOrders();
    expect(ordersOf(gWinFull).filter((o) => o.at !== undefined)).toHaveLength(0);
    expect(gWinFull.save().arrivals).toHaveLength(0);

    // 2. 兩張內用桌都有人（達 maxGroups=2），下一位是內用客人：即使窗口全空也不准跑去窗口
    const sDine = gBase.save();
    sDine.queue.next = dineIdx;
    sDine.arrivals = [];
    const table0Chair = gBase.map.stations.find((s) => s.kind === 'chair' && s.table === 0)!;
    const table1Chair = gBase.map.stations.find((s) => s.kind === 'chair' && s.table === 1)!;
    sDine.orders = [
      {
        id: 910,
        r: ['soy-milk'],
        got: 0,
        b: sDine.tick,
        d: sDine.tick + 1200,
        n: 1200,
        at: table0Chair.id,
        held: 0,
      },
      {
        id: 911,
        r: ['soy-milk'],
        got: 0,
        b: sDine.tick,
        d: sDine.tick + 1200,
        n: 1200,
        at: table1Chair.id,
        held: 0,
      },
    ];
    const gDineFull = Game.load(lv, sDine);
    (gDineFull as unknown as { releaseOrders: () => void }).releaseOrders();
    expect(ordersOf(gDineFull).filter((o) => o.stand !== undefined)).toHaveLength(0);
    expect(gDineFull.save().arrivals).toHaveLength(0);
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
