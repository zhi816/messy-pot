import { describe, expect, it } from 'vitest';
import { TICK_HZ } from '../../src/shared/config.ts';
import { cellOf } from '../../src/shared/grid.ts';
import { levelById } from '../../src/shared/levels/index.ts';
import { parseLevel } from '../../src/shared/levels/parse.ts';
import { priceOf, recipeOf } from '../../src/shared/recipes.ts';
import { Game } from '../../src/shared/sim/game.ts';
import { RULES } from '../../src/shared/sim/rules.ts';
import type { BellWire, Item } from '../../src/shared/sim/types.ts';

function runTicks(game: Game, n: number) {
  const events = [];
  for (let i = 0; i < n; i++) {
    game.step();
    events.push(...game.takeEvents());
  }
  return events;
}

function moveChefNextTo(game: Game, seat: number, stationId: string) {
  const chef = game.chefs.get(seat)!;
  const st = game.map.byId.get(stationId)!;
  for (const [dx, dy] of [
    [0, 1],
    [0, -1],
    [1, 0],
    [-1, 0],
  ] as const) {
    const x = st.x + dx;
    const y = st.y + dy;
    if (x < 0 || y < 0 || x >= game.map.grid.w || y >= game.map.grid.h) continue;
    const c = cellOf(game.map.grid, x, y);
    if (game.map.grid.walk[c]) {
      chef.m = { x: x * 256, y: y * 256, f: null, w: null };
      chef.goal = null;
      chef.job = null;
      return;
    }
  }
  throw new Error(`找不到 ${stationId} 旁的可走格`);
}

function tap(game: Game, seat: number, stationId: string) {
  moveChefNextTo(game, seat, stationId);
  const ok = game.interact(seat, stationId, game.tick);
  expect(ok).toBe(true);
  game.step();
  return game.takeEvents();
}

describe('新 2-5 校門口規則（上課鐘、備餐檯、攤位架、組裝檯、併發、存檔）', () => {
  it('地圖、星線、雙區、飲料機 M、備餐檯 N、攤位架 J、組裝檯 A 都照正本 2-5.json 解析', () => {
    const lv = levelById('2-5')!;
    const map = parseLevel(lv);
    expect(lv.name).toBe('校門口');
    expect([map.grid.w, map.grid.h]).toEqual([17, 8]);
    expect(lv.screens).toEqual([
      [0, 0, 10, 8],
      [9, 0, 8, 8],
    ]);
    expect(lv.stars).toEqual({
      '1': [120, 310, 470],
      '2': [325, 695, 1010],
      '3': [400, 880, 1150],
      '4': [820, 1245, 1605],
    });
    expect(lv.bell?.atSec).toEqual([140, 278]);
    expect(lv.bell?.countdownSec).toBe(40);
    expect(lv.bell?.wave).toEqual([3, 5, 7, 10]);
    expect(lv.bell?.stallCap).toBe(6);
    expect(lv.bell?.carryMax).toBe(3);
    expect(lv.bell?.queue).toHaveLength(10);
    expect(map.byCell.get(cellOf(map.grid, 4, 4))?.kind).toBe('prep');
    expect(map.byCell.get(cellOf(map.grid, 11, 3))?.kind).toBe('stall');
    expect(map.byCell.get(cellOf(map.grid, 12, 3))?.kind).toBe('stall');
    expect(map.byCell.get(cellOf(map.grid, 3, 4))?.kind).toBe('assemble');
    expect(map.byCell.get(cellOf(map.grid, 1, 7))?.kind).toBe('dispenser');
    expect(map.byCell.get(cellOf(map.grid, 1, 7))?.items).toEqual(['soy-milk']);
    // 2-5 的 M 改為紅茶機（dispenser），不影響其他關
    expect(map.byCell.get(cellOf(map.grid, 2, 7))?.kind).toBe('dispenser');
    expect(map.byCell.get(cellOf(map.grid, 2, 7))?.items).toEqual(['black-tea']);
    // 2-4 重設計後同樣改用即時飲料機（dispenser），不再使用 pour
    const lv24 = levelById('2-4')!;
    const map24 = parseLevel(lv24);
    expect(map24.stations.some((s) => s.kind === 'dispenser' && s.items?.includes('soy-milk'))).toBe(true);
    // 舊關卡蘿蔔糕維持原配方（chop + grill），2-5 未動到其他關
    expect(recipeOf('radish-cake').parts).toEqual(['grill(radish-cake+)']);
  });

  it('包飯糰（A 組裝檯）、豆漿／紅茶無限飲料機、三明治與蛋餅做法正確', () => {
    const game = new Game(levelById('2-5')!, 2, 123);
    game.addChef(0);
    const map = game.map;
    const soyId = map.byCell.get(cellOf(map.grid, 1, 7))!.id;
    const teaId = map.byCell.get(cellOf(map.grid, 2, 7))!.id;
    const riceBox = map.byCell.get(cellOf(map.grid, 5, 0))!.id;
    const asmId = map.byCell.get(cellOf(map.grid, 6, 0))!.id;
    const flossBox = map.byCell.get(cellOf(map.grid, 7, 0))!.id;
    const bagRack = map.byCell.get(cellOf(map.grid, 3, 7))!.id;

    tap(game, 0, soyId);
    expect(game.chefs.get(0)!.hold).toEqual({ t: 'food', p: 'soy-milk' });
    game.chefs.get(0)!.hold = null;
    tap(game, 0, teaId);
    expect(game.chefs.get(0)!.hold).toEqual({ t: 'food', p: 'black-tea' });
    game.chefs.get(0)!.hold = null;

    // 飯糰：白飯放上 A 組裝檯，自動包 3 秒成 rice~
    tap(game, 0, riceBox);
    tap(game, 0, asmId);
    runTicks(game, RULES.assembleTicks);
    expect(game.kitchen.at(asmId).i).toEqual({ t: 'food', p: 'rice~' });
    tap(game, 0, asmId);
    expect(game.chefs.get(0)!.hold).toEqual({ t: 'food', p: 'rice~' });
    tap(game, 0, bagRack);
    expect(game.chefs.get(0)!.hold).toEqual({ t: 'plate', c: ['rice~'] });
    tap(game, 0, flossBox);
    expect(game.chefs.get(0)!.hold).toEqual({ t: 'plate', c: ['pork-floss', 'rice~'] });
    expect(game.kitchen.dishIn(game.chefs.get(0)!.hold)).toBe('rice-ball');
  });

  it('備餐檯 N 只收攤位三樣品項，點一下最多端 3 份；放回 N 不會遺失', () => {
    const game = new Game(levelById('2-5')!, 2, 11);
    game.addChef(0);
    const prepId = game.map.byCell.get(cellOf(game.map.grid, 4, 4))!.id;

    // 非攤位品項（紅茶、蛋餅）被拒收
    game.chefs.get(0)!.hold = { t: 'food', p: 'black-tea' };
    const bad = tap(game, 0, prepId);
    expect(bad.some((e) => e.e === 'nope' && (e.x as { why: string }).why === 'wrong')).toBe(true);
    expect(game.chefs.get(0)!.hold).toEqual({ t: 'food', p: 'black-tea' });

    // 放 4 份攤位品項上去，用紙袋的要退回乾淨紙袋數
    const cleanBefore = game.kitchen.clean;
    const inputs: Item[] = [
      { t: 'food', p: 'soy-milk' },
      { t: 'plate', c: ['pork-floss', 'rice~'] },
      { t: 'plate', c: ['grill(toast)', 'lettuce+'] },
      { t: 'food', p: 'soy-milk' },
    ];
    for (const item of inputs) {
      game.chefs.get(0)!.hold = item;
      tap(game, 0, prepId);
    }
    expect(game.kitchen.clean).toBe(cleanBefore + 2);
    expect((game.entities().b as unknown as BellWire).prep).toEqual([
      'soy-milk',
      'rice-ball',
      'sandwich',
      'soy-milk',
    ]);

    // 空手點一下端起最多 3 份，剩 1 份留在 N
    tap(game, 0, prepId);
    expect(game.chefs.get(0)!.hold).toEqual({
      t: 'bundle',
      r: ['soy-milk', 'rice-ball', 'sandwich'],
    });
    expect((game.entities().b as unknown as BellWire).prep).toEqual(['soy-milk']);

    // 再點 N 把整疊放回去
    tap(game, 0, prepId);
    expect(game.chefs.get(0)!.hold).toBeNull();
    expect((game.entities().b as unknown as BellWire).prep).toHaveLength(4);
  });

  it('兩人同時端備餐檯 N：總數守恆，最多各拿走當下實際剩下的份數', () => {
    const game = new Game(levelById('2-5')!, 2, 12);
    game.addChef(0);
    game.addChef(1);
    const prepId = game.map.byCell.get(cellOf(game.map.grid, 4, 4))!.id;
    for (let i = 0; i < 3; i++) {
      game.chefs.get(0)!.hold = { t: 'food', p: 'soy-milk' };
      tap(game, 0, prepId);
    }
    // 兩人站在 N 旁同一 tick 互動
    moveChefNextTo(game, 0, prepId);
    moveChefNextTo(game, 1, prepId);
    game.interact(0, prepId, game.tick);
    game.interact(1, prepId, game.tick);
    game.step();
    const ev = game.takeEvents();
    const takes = ev.filter((e) => e.e === 'take');
    const nopes = ev.filter((e) => e.e === 'nope' && (e.x as { why: string }).why === 'taken');
    expect(takes).toHaveLength(1);
    expect(nopes).toHaveLength(1);
    const heldCount = [0, 1]
      .map((s) => game.chefs.get(s)!.hold)
      .filter((h): h is Extract<Item, { t: 'bundle' }> => h?.t === 'bundle')
      .reduce((sum, h) => sum + h.r.length, 0);
    expect(heldCount).toBe(3);
    expect((game.entities().b as unknown as BellWire).prep).toEqual([]);
  });

  it('兩人同時放攤位架 J 且接近上限 6：多的留在手上、滿了回 full、不丟失餐點', () => {
    const game = new Game(levelById('2-5')!, 2, 13);
    game.addChef(0);
    game.addChef(1);
    const stall0 = game.map.byCell.get(cellOf(game.map.grid, 11, 3))!.id;
    const stall1 = game.map.byCell.get(cellOf(game.map.grid, 12, 3))!.id;

    // 先放 4 份（共用兩格 J 的同一個容量 6）
    game.chefs.get(0)!.hold = { t: 'bundle', r: ['soy-milk', 'soy-milk', 'rice-ball'] };
    tap(game, 0, stall0);
    game.chefs.get(0)!.hold = { t: 'food', p: 'sandwich' };
    // 注意：單份食物要先包紙袋或直接用 bundle；直接給 rice-ball bundle
    game.chefs.get(0)!.hold = { t: 'bundle', r: ['sandwich'] };
    tap(game, 0, stall1);
    expect((game.entities().b as unknown as BellWire).stall).toHaveLength(4);

    // 兩人各拿 3 份同時放：一人放 2 份留 1 份，另一人回 nope('full') 留 3 份
    game.chefs.get(0)!.hold = { t: 'bundle', r: ['soy-milk', 'rice-ball', 'sandwich'] };
    game.chefs.get(1)!.hold = { t: 'bundle', r: ['soy-milk', 'soy-milk', 'soy-milk'] };
    moveChefNextTo(game, 0, stall0);
    moveChefNextTo(game, 1, stall1);
    game.interact(0, stall0, game.tick);
    game.interact(1, stall1, game.tick);
    game.step();
    const ev = game.takeEvents();
    expect((game.entities().b as unknown as BellWire).stall).toHaveLength(6);
    expect(ev.filter((e) => e.e === 'stock')).toHaveLength(1);
    expect(ev.filter((e) => e.e === 'nope' && (e.x as { why: string }).why === 'full')).toHaveLength(1);
    const leftInHands = [0, 1]
      .map((s) => game.chefs.get(s)!.hold)
      .filter((h): h is Extract<Item, { t: 'bundle' }> => h?.t === 'bundle')
      .reduce((sum, h) => sum + h.r.length, 0);
    expect(leftInHands).toBe(4);
  });

  it('上課鐘倒數前 40 秒湧入對應人數學生，走到攤位自取，打鐘時沒拿到全部離開算流失', () => {
    for (const [crew, expectedWave] of [
      [1, 3],
      [2, 5],
      [3, 7],
      [4, 10],
    ] as const) {
      const game = new Game(levelById('2-5')!, crew, 77);
      for (let s = 0; s < crew; s++) game.addChef(s);
      // 走到 100 秒（第 1 波倒數開始）
      const warnTick = (140 - 40) * TICK_HZ;
      const ev = runTicks(game, warnTick);
      expect(ev.some((e) => e.e === 'bell' && (e.x as { kind: string }).kind === 'warn')).toBe(true);
      const b = game.entities().b as unknown as BellWire;
      expect(b.active).toBe(true);
      expect(b.total).toBe(expectedWave);
      expect(b.students).toHaveLength(expectedWave);
    }

    // 測自取＋打鐘流失（1P 3 位學生，只供應 1 位想要的品項）
    const game = new Game(levelById('2-5')!, 1, 77);
    game.addChef(0);
    const stall0 = game.map.byCell.get(cellOf(game.map.grid, 11, 3))!.id;
    runTicks(game, (140 - 40) * TICK_HZ);
    const first = (game.entities().b as unknown as BellWire).students[0]!;
    game.chefs.get(0)!.hold = { t: 'bundle', r: [first.r] };
    tap(game, 0, stall0);
    const dishesBefore = game.summary().lines.dishes;
    const missedBefore = game.summary().missed;

    // 跑到打鐘 140s
    const ev = runTicks(game, 140 * TICK_HZ - game.tick);
    expect(ev.some((e) => e.e === 'pick' && (e.x as { r: string }).r === first.r)).toBe(true);
    expect(ev.some((e) => e.e === 'bell' && (e.x as { kind: string }).kind === 'ring')).toBe(true);
    expect(game.summary().lines.dishes - dishesBefore).toBe(priceOf(recipeOf(first.r)));
    expect(game.summary().missed - missedBefore).toBeGreaterThanOrEqual(2);
    const after = game.entities().b as unknown as BellWire;
    expect(after.active).toBe(false);
    expect(after.students).toEqual([]);
  });

  it('打鐘那一刻剛好放到攤位架：已到達排隊格的學生仍算拿到，不會被誤判流失', () => {
    const game = new Game(levelById('2-5')!, 1, 99);
    game.addChef(0);
    const stall0 = game.map.byCell.get(cellOf(game.map.grid, 11, 3))!.id;
    // 走到打鐘前 1 tick（140s - 1 tick）
    const bellTick = 140 * TICK_HZ;
    runTicks(game, bellTick - 1);
    const before = game.entities().b as unknown as BellWire;
    expect(before.active).toBe(true);
    const waiting = before.students;
    expect(waiting.length).toBeGreaterThan(0);
    // 確認所有人早已走到位
    expect(waiting.every((s) => s.k1 <= bellTick)).toBe(true);

    // 剛好在打鐘這個 tick 把所有人要的品項放上去
    const needed = waiting.map((s) => s.r);
    game.chefs.get(0)!.hold = { t: 'bundle', r: needed };
    moveChefNextTo(game, 0, stall0);
    game.interact(0, stall0, game.tick);
    game.step(); // tick === bellTick
    const ev = game.takeEvents();
    const picks = ev.filter((e) => e.e === 'pick');
    expect(picks).toHaveLength(needed.length);
    const ring = ev.find((e) => e.e === 'bell' && (e.x as { kind: string }).kind === 'ring');
    expect(ring).toBeTruthy();
    expect((ring!.x as { lost: number }).lost).toBe(0);
  });

  it('單人減壓：2-5 單人出客間隔 ×1.2、耐心 ×1.3；存檔讀檔後備餐、攤位與學生完全一致', () => {
    const solo = new Game(levelById('2-5')!, 1, 55);
    const duo = new Game(levelById('2-5')!, 2, 55);
    expect(solo.plan.at[2]! - solo.plan.at[1]!).toBeGreaterThan(duo.plan.at[2]! - duo.plan.at[1]!);

    solo.addChef(0);
    const prepId = solo.map.byCell.get(cellOf(solo.map.grid, 4, 4))!.id;
    const stall0 = solo.map.byCell.get(cellOf(solo.map.grid, 11, 3))!.id;
    solo.chefs.get(0)!.hold = { t: 'bundle', r: ['soy-milk', 'rice-ball'] };
    tap(solo, 0, prepId);
    solo.chefs.get(0)!.hold = { t: 'bundle', r: ['sandwich'] };
    tap(solo, 0, stall0);
    runTicks(solo, (110 - 35) * TICK_HZ - solo.tick);

    const saved = solo.save();
    const loaded = Game.load(levelById('2-5')!, saved);
    expect(loaded.entities().b).toEqual(solo.entities().b);
    expect(loaded.score).toBe(solo.score);
  });

  it('拿著已放肉鬆的盤子可以直接從組裝檯 A 收起完成的飯糰米，不會卡死；也能放生白飯進去包', () => {
    const game = new Game(levelById('2-5')!, 1, 101);
    game.addChef(0);
    const asmStation = game.map.stations.find((s) => s.kind === 'assemble')!;
    // 1) 手上拿著已放 pork-floss 的盤子，組裝檯已有完成的 rice~ → 點 A 直接合體成飯糰
    game.kitchen.at(asmStation.id).i = { t: 'food', p: 'rice~' };
    game.chefs.get(0)!.hold = { t: 'plate', c: ['pork-floss'] };
    tap(game, 0, asmStation.id);
    expect(game.chefs.get(0)!.hold).toEqual({ t: 'plate', c: ['pork-floss', 'rice~'] });
    expect(game.kitchen.dishIn(game.chefs.get(0)!.hold)).toBe('rice-ball');
    expect(game.kitchen.at(asmStation.id).i).toBeNull();

    // 2) 手上拿著只放生白飯的盤子 → 放上 A 會啟動 assemble 並在完成後變成 rice~
    game.chefs.get(0)!.hold = { t: 'plate', c: ['rice'] };
    tap(game, 0, asmStation.id);
    expect(game.kitchen.at(asmStation.id).w).toBeTruthy();
    runTicks(game, 70);
    expect(game.kitchen.at(asmStation.id).i).toEqual({ t: 'plate', c: ['rice~'] });
  });
});
