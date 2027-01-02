import { describe, expect, it } from 'vitest';
import { cellOf } from '../../src/shared/grid.ts';
import { levelById } from '../../src/shared/levels/index.ts';
import { parseLevel } from '../../src/shared/levels/parse.ts';
import { recipeOf } from '../../src/shared/recipes.ts';
import { Game } from '../../src/shared/sim/game.ts';
import { orderInterval, patienceSeconds } from '../../src/shared/sim/orders.ts';
import type { HostGroupWire, OrderWire } from '../../src/shared/sim/types.ts';
import { plateCount } from '../helpers/count.ts';
import { escort } from '../helpers/escort.ts';
import { Bench } from '../helpers/kitchen.ts';

const ordersOf = (g: Game): OrderWire[] =>
  Object.entries(g.entities())
    .filter(([k]) => /^o\d+$/.test(k))
    .map(([, v]) => v as unknown as OrderWire);

const hostsOf = (g: Game): HostGroupWire[] =>
  Object.entries(g.entities())
    .filter(([k]) => /^h\d+$/.test(k))
    .map(([, v]) => v as unknown as HostGroupWire);

describe('1-5、1-6、2-3、2-4、2-6 重設計規則驗證', () => {
  it('soloRelief 僅限 1-4、1-5、1-6、2-5、2-6 五關（2-4 等關不可開啟）', () => {
    for (const id of ['1-4', '1-5', '1-6', '2-5', '2-6']) {
      expect(levelById(id)!.soloRelief, id).toBe(true);
    }
    for (const id of ['1-1', '1-2', '1-3', '2-1', '2-2', '2-3', '2-4']) {
      expect(levelById(id)!.soloRelief, id).toBeUndefined();
    }
  });

  it('1-5：兩層樓含送菜梯 V（雙向傳遞）與樓梯 X（可走），皮蛋豆腐與 1-5 新數字正確', () => {
    const lv = levelById('1-5')!;
    expect(orderInterval(lv, 1)).toBe(25 * 1.2);
    expect(orderInterval(lv, 4)).toBe(11.5);
    expect(patienceSeconds(0, lv, false, 2, 'dine')).toBe(115);
    const map = parseLevel(lv);
    expect(map.byCell.get(cellOf(map.grid, 1, 7))?.kind).toBe('dumbwaiter');
    expect(map.byCell.get(cellOf(map.grid, 2, 7))?.kind).toBe('dumbwaiter');
    expect(map.grid.walk[cellOf(map.grid, 11, 7)]).toBe(1);
    expect(map.floor[cellOf(map.grid, 11, 7)]).toBe(1);

    // 1F 把東西放上送菜梯 V，2F 可以直接拿起來
    const b = new Bench(lv, 2);
    const v = map.byCell.get(cellOf(map.grid, 1, 7))!;
    b.give({ t: 'plate', c: ['tofu+'] });
    b.use(v.id);
    expect(b.game.kitchen.at(v.id).i).toEqual({ t: 'plate', c: ['tofu+'] });
    b.give(null);
    b.use(v.id);
    expect(b.hold()).toEqual({ t: 'plate', c: ['tofu+'] });
    expect(b.game.kitchen.at(v.id).i).toBeNull();
  });

  it('1-6：辦桌桌開局預訂不可給一般客；單人 20s／多人 40s 進場、三道依序吃完收盤才出下一道、save/load 一致', () => {
    const lv = levelById('1-6')!;
    expect(lv.feast?.table).toBe(0);
    expect(lv.feast?.atSec['1']).toBe(20);
    expect(lv.feast?.atSec['2']).toBe(40);

    // 單人：第 20 秒進候位
    const g1 = new Game(lv, 1, 7);
    g1.addChef(0);
    for (let t = 0; t < 20 * 20; t++) g1.step();
    const feast1 = hostsOf(g1).find((h) => h.feast === 1);
    expect(feast1).toBeDefined();
    expect(feast1!.sz).toBe(6);

    // 一般客不能坐被預訂的辦桌桌（table 0）
    const gSave = g1.save();
    gSave.hostQueue!.push({
      gid: 99,
      sz: 6,
      slot: 1,
      b: gSave.tick,
      d: gSave.tick + 2000,
      n: 2000,
      dishes: ['wonton-soup'],
    });
    const g2 = Game.load(lv, gSave);
    expect(g2.seatGroup(0, 99, 0)).toBe(false);
    // 辦桌客只能坐 table 0
    expect(g2.seatGroup(0, feast1!.gid, 1)).toBe(false);
    expect(escort(g2, 0, feast1!.gid, 0)).toBe(true);

    // 推進到辦桌入座並依序送完三道（每道吃 6s、清盤後出下一道）
    for (let t = 0; t < 300 && !ordersOf(g2).some((o) => o.feast === 1); t++) g2.step();
    const anchor = ordersOf(g2).find((o) => o.feast === 1)!;
    expect(anchor.r).toEqual(['cucumber-salad']);

    // 第 1 道：涼拌小黃瓜
    g2.chefs.get(0)!.hold = { t: 'plate', c: ['cucumber+'] };
    g2.interact(0, anchor.at!, g2.tick);
    // 等廚師走上 2F 送達並吃完 6s，確認進入髒盤階段且尚未出第 2 道
    const chairs0 = g2.map.stations.filter((s) => s.table === 0);
    for (let t = 0; t < 400 && !chairs0.some((c) => g2.kitchen.at(c.id).dirty > 0); t++) g2.step();
    expect(chairs0.some((c) => g2.kitchen.at(c.id).dirty > 0)).toBe(true);
    // 髒盤未收前不可出第 2 道
    expect(ordersOf(g2).some((o) => o.feast === 1)).toBe(false);
    // 收盤（清掉 table 0 髒盤並推兩步）
    for (const c of chairs0) g2.kitchen.at(c.id).dirty = 0;
    g2.step();
    g2.step();
    const course2 = ordersOf(g2).find((o) => o.feast === 1)!;
    expect(course2).toBeDefined();
    expect(course2.r).toEqual(['wonton-soup']);

    // 存檔還原一致
    const reloaded = Game.load(lv, JSON.parse(JSON.stringify(g2.save())));
    expect(ordersOf(reloaded).find((o) => o.feast === 1)?.r).toEqual(['wonton-soup']);

    // 第 2 道：餛飩湯（用碗），清盤後出第 3 道（主食：120s 前 dry-noodles / 後 beef-noodles）
    const c2 = ordersOf(reloaded).find((o) => o.feast === 1)!;
    const r2 = recipeOf('wonton-soup');
    reloaded.chefs.get(0)!.hold = { t: 'plate', k: 'bowl', c: [...r2.parts].sort() };
    reloaded.interact(0, c2.at!, reloaded.tick);
    for (let t = 0; t < 400 && !chairs0.some((c) => reloaded.kitchen.at(c.id).dirty > 0); t++) {
      reloaded.step();
    }
    expect(chairs0.some((c) => reloaded.kitchen.at(c.id).dirty > 0)).toBe(true);
    for (const c of chairs0) reloaded.kitchen.at(c.id).dirty = 0;
    reloaded.step();
    reloaded.step();
    const c3 = ordersOf(reloaded).find((o) => o.feast === 1)!;
    expect(c3).toBeDefined();
    const mainDish = c3.r[0]!;
    expect(['dry-noodles', 'beef-noodles']).toContain(mainDish);

    // 第 3 道送完吃完後應在錨點桌留下含 bonusMul=2 的整桌小費
    const r3 = recipeOf(mainDish);
    reloaded.chefs.get(0)!.hold = {
      t: 'plate',
      ...(r3.container === 'bowl' ? { k: 'bowl' as const } : {}),
      c: [...r3.parts].sort(),
    };
    reloaded.interact(0, c3.at!, reloaded.tick);
    for (let t = 0; t < 400 && !reloaded.kitchen.at(c3.at!).tip; t++) reloaded.step();
    expect(reloaded.kitchen.at(c3.at!).tip?.pay ?? 0).toBeGreaterThan(0);
  });

  it('2-3：路邊機車停靠格 k（0,2 與 0,4），收完袋子即走不留髒盤，三種管道耐心分開', () => {
    const lv = levelById('2-3')!;
    expect(lv.soloRelief).toBeUndefined();
    expect(patienceSeconds(0, lv, false, 1, 'window')).toBe(85);
    expect(patienceSeconds(0, lv, false, 1, 'dine')).toBe(65);
    expect(patienceSeconds(0, lv, false, 1, 'curb')).toBe(75);
    expect(patienceSeconds(0, lv, false, 2, 'curb')).toBe(50);
    expect(patienceSeconds(0, lv, false, 4, 'curb')).toBe(45);

    const g = new Game(lv, 2, 11);
    g.addChef(0);
    const curb = g.map.stations.find((s) => s.kind === 'curb')!;
    const save = g.save();
    save.orders = [
      {
        id: 77,
        r: ['soy-milk'],
        got: 0,
        b: save.tick,
        d: save.tick + 1000,
        n: 1000,
        at: curb.id,
        curb: true,
        held: 0,
      },
    ];
    save.arrivals = [];
    const run = Game.load(lv, save);
    const score0 = run.score;
    run.chefs.get(0)!.hold = { t: 'food', p: 'soy-milk' };
    run.interact(0, curb.id, run.tick);
    for (let t = 0; t < 240; t++) run.step();
    expect(run.score).toBeGreaterThan(score0);
    expect(run.kitchen.at(curb.id).dirty).toBe(0);
    expect(run.kitchen.at(curb.id).eat).toBeUndefined();
    expect(ordersOf(run).some((o) => o.at === curb.id)).toBe(false);
    // 連續 20 筆機車外送（含裝袋／裝盤的 sandwich）：容器總數必須完全守恆
    let curbGame = Game.load(lv, g.save());
    const startPlates = plateCount(curbGame);
    for (let i = 0; i < 20; i++) {
      const s = curbGame.save();
      s.orders = [
        {
          id: 200 + i,
          r: ['sandwich'],
          got: 0,
          b: s.tick,
          d: s.tick + 1000,
          n: 1000,
          at: curb.id,
          curb: true,
          held: 0,
        },
      ];
      s.arrivals = [];
      s.clean = Math.max(0, s.clean - 1);
      curbGame = Game.load(lv, s);
      const sw = recipeOf('sandwich');
      curbGame.chefs.get(0)!.hold = { t: 'plate', c: [...sw.parts].sort() };
      curbGame.interact(0, curb.id, curbGame.tick);
      for (let t = 0; t < 240 && ordersOf(curbGame).some((o) => o.at === curb.id); t++) {
        curbGame.step();
      }
      expect(plateCount(curbGame)).toBe(startPlates);
    }
  });

  it('2-4 與 2-6：2-4 無 soloRelief、2-6 新版二樓 7 桌 20 位與外帶尖峰（200–235s、265–295s）', () => {
    const lv24 = levelById('2-4')!;
    expect(lv24.soloRelief).toBeUndefined();
    expect(patienceSeconds(0, lv24, false, 1, 'window')).toBe(90);
    expect(patienceSeconds(0, lv24, false, 1, 'dine')).toBe(85);
    expect(patienceSeconds(0, lv24, false, 4, 'window')).toBe(70);

    const lv26 = levelById('2-6')!;
    expect(lv26.soloRelief).toBe(true);
    expect(lv26.flow).toEqual({ window: 0.5, dine: 0.5 });
    expect(lv26.seating?.maxGroups).toEqual([2, 4, 5, 6]);
    expect(lv26.tables?.map((t) => t.seats)).toEqual([6, 4, 4, 2, 2, 1, 1]);
    expect(lv26.tables?.reduce((s, t) => s + (t.seats ?? 0), 0)).toBe(20);
    expect(orderInterval(lv26, 1)).toBeCloseTo(19 * 1.2, 5);
    expect(patienceSeconds(0, lv26, false, 2, 'dine')).toBe(90);
    expect(patienceSeconds(0, lv26, false, 4, 'dine')).toBe(85);

    // 尖峰期間（200–235s）flowChoice 強制為 window
    const g = new Game(lv26, 4, 99);
    const s = g.save();
    s.tick = 210 * 20;
    const gRush = Game.load(lv26, s) as unknown as { flowChoice: (i: number) => string };
    for (let i = 0; i < 20; i++) expect(gRush.flowChoice(i)).toBe('window');
  });
});
