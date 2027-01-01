import { describe, expect, it } from 'vitest';
import { TICK_HZ } from '../../src/shared/config.ts';
import { cellOf } from '../../src/shared/grid.ts';
import { levelById } from '../../src/shared/levels/index.ts';
import { parseLevel } from '../../src/shared/levels/parse.ts';
import { recipeOf } from '../../src/shared/recipes.ts';
import { tableStandCell } from '../../src/shared/sim/escort.ts';
import { Game } from '../../src/shared/sim/game.ts';
import { boxItem } from '../../src/shared/sim/kitchen.ts';
import { priceOfOrder, round5, simPatience, tipFor } from '../../src/shared/sim/orders.ts';
import { RULES } from '../../src/shared/sim/rules.ts';
import type {
  HostGroupWire,
  Item,
  OrderWire,
  SeatedGroupWire,
  StationWire,
} from '../../src/shared/sim/types.ts';
import { plateCount } from '../helpers/count.ts';
import { chefAt, escort, pickUp } from '../helpers/escort.ts';
import { Bench } from '../helpers/kitchen.ts';

const l14 = () => levelById('1-4')!;

const hostGroups = (g: Game): HostGroupWire[] =>
  Object.entries(g.entities())
    .filter(([k]) => /^h\d+$/.test(k))
    .map(([, v]) => v as unknown as HostGroupWire)
    .sort((a, b) => a.gid - b.gid);

const seatedGroupsOf = (g: Game): SeatedGroupWire[] =>
  Object.entries(g.entities())
    .filter(([k]) => /^q\d+$/.test(k))
    .map(([, v]) => v as unknown as SeatedGroupWire)
    .sort((a, b) => a.gid - b.gid);

const ordersOf = (g: Game): OrderWire[] =>
  Object.entries(g.entities())
    .filter(([k]) => /^o\d+$/.test(k))
    .map(([, v]) => v as unknown as OrderWire);

const dishItem = (id: string): Item => {
  const r = recipeOf(id);
  if (r.container === null) return { t: 'food', p: r.parts[0]! };
  return r.container === 'bowl'
    ? { t: 'plate', c: [...r.parts].sort(), k: 'bowl' }
    : { t: 'plate', c: [...r.parts].sort() };
};

/** 在遊戲狀態裡直接塞進一組候位客人（方便精準測並發、剛好坐滿、髒桌、坐不下、部分逾時） */
function pushHostGroup(b: Bench, gid: number, sz: number, slot = 0, dishes?: string[]): void {
  const g = b.game as unknown as {
    hostQueue: {
      gid: number;
      sz: number;
      slot: number;
      b: number;
      d: number;
      n: number;
      dishes: string[];
    }[];
    nextGroupId: number;
    tick: number;
  };
  const pat = Math.round(simPatience(b.game.level.sim?.patienceSec, 1, 105) * (sz === 1 ? 1.4 : 1) * TICK_HZ);
  g.hostQueue.push({
    gid,
    sz,
    slot,
    b: g.tick,
    d: g.tick + pat,
    n: pat,
    dishes: dishes ?? ['wonton-soup'],
  });
  // 自然進場的組號從很後面開始，走路接客人那段時間才不會撞號
  g.nextGroupId = Math.max(g.nextGroupId, gid + 1000);
}

/** 照現在的規則帶位（問題 85）：走過去接、走到桌邊、入座 */
const host = (b: Bench, gid: number, tid: number, seat = 0): boolean =>
  escort(b.game, seat, gid, tid, () => b.run(1));

describe('新 1-4 後巷廚房規則（8 桌 22 位、整桌點菜與舊問題修復）', () => {
  it('地圖、雙區畫面、8 桌 22 位、候位 4 組、新星線、存量配對與其他關不變', () => {
    const lv = l14();
    const map = parseLevel(lv);
    expect([map.grid.w, map.grid.h]).toEqual([23, 8]);
    expect(lv.screens).toEqual([
      [0, 0, 8, 8],
      [7, 0, 16, 8],
    ]);
    expect(lv.fire).toBe(false);
    expect(lv.wash).toBe(true);
    expect(lv.soloRelief).toBe(true);
    expect(map.hostCells).toHaveLength(4);
    expect(lv.seating?.host).toEqual([
      [21, 1],
      [21, 2],
      [21, 3],
      [21, 4],
    ]);
    expect(lv.tables?.map((t) => t.seats)).toEqual([6, 4, 4, 2, 2, 2, 1, 1]);
    expect(lv.tables?.reduce((s, t) => s + (t.seats ?? 0), 0)).toBe(22);
    expect(lv.seating?.groups).toEqual({ '1': 0.25, '2': 0.4, '4': 0.25, '6': 0.1 });
    expect(lv.seating?.groupsByCrew).toEqual({
      '1': { '1': 0.6, '2': 0.4 },
      '2': { '1': 0.45, '2': 0.55 },
      '3': { '1': 0.35, '2': 0.45, '4': 0.2 },
      '4': { '1': 0.25, '2': 0.4, '4': 0.25, '6': 0.1 },
    });
    expect(lv.seating?.maxGroups).toEqual([6, 8, 11, 12]);
    expect(lv.seating?.queueMax).toBe(4);
    expect(lv.seating?.fitTipBonus).toBe(0.6);
    expect(lv.seating?.ordersPerTable).toEqual({
      '1': [1],
      '2': [1, 1, 2],
      '4': [2, 2, 3],
      '6': [3, 3, 4],
    });
    expect(lv.sim).toEqual({
      levelSec: 240,
      arrivalIntervalSec: { '1': 26, '2': 20, '3': 14, '4': 9.5 },
      patienceSec: 105,
      eatSec: 65,
    });
    expect(lv.stars).toEqual({
      '1': [70, 150, 285],
      '2': [135, 335, 525],
      '3': [320, 575, 785],
      '4': [445, 780, 1000],
    });

    // 工作站存在且配對正確（新地圖冷藏櫃移到 [9,0]）
    const cooler = map.byCell.get(cellOf(map.grid, 9, 0))!;
    const supplyC = map.byCell.get(cellOf(map.grid, 9, 7))!;
    const dispenser = map.byCell.get(cellOf(map.grid, 14, 0))!;
    const supplyL = map.byCell.get(cellOf(map.grid, 16, 7))!;
    const bowls = map.byCell.get(cellOf(map.grid, 0, 6))!;
    expect(cooler.kind).toBe('cooler');
    expect(cooler.stock?.item).toBe('cucumber-salad');
    expect(supplyC.kind).toBe('supply');
    expect(supplyC.stock?.targetId).toBe(cooler.id);
    expect(dispenser.kind).toBe('dispenser');
    expect(dispenser.stock?.item).toBe('winter-melon-tea');
    expect(supplyL.kind).toBe('supply');
    expect(supplyL.stock?.targetId).toBe(dispenser.id);
    expect(bowls.kind).toBe('bowls');

    // 其他舊關卡維持 braised-pork-rice（盤裝）定義，1-5／1-6 重設計後改用 braised-pork-bowl（碗裝）
    expect(recipeOf('braised-pork-rice').container).toBe('plate');
    expect(recipeOf('braised-pork-bowl').container).toBe('bowl');
    expect(levelById('1-5')!.cycle.flat()).toContain('braised-pork-bowl');
    expect(levelById('1-6')!.cycle.flat()).toContain('braised-pork-bowl');
    const colaGame = new Game(levelById('4-4')!, 2);
    const colaSt = colaGame.map.stations.find((s) => s.kind === 'dispenser')!;
    expect(colaGame.kitchen.at(colaSt.id).stk).toBeUndefined();
  });

  it('候位最多 4 組，排隊即開始扣耐心，1 人組耐心 ×1.4，逾時離開算流失', () => {
    const b = new Bench(l14(), 4, 42);
    b.run(TICK_HZ * 200);
    expect(hostGroups(b.game).length).toBeLessThanOrEqual(4);

    const b2 = new Bench(l14(), 2, 42);
    pushHostGroup(b2, 10, 2, 0);
    pushHostGroup(b2, 11, 1, 1);
    pushHostGroup(b2, 12, 4, 2);
    pushHostGroup(b2, 13, 2, 3);
    expect(hostGroups(b2.game)).toHaveLength(4);
    const g2 = hostGroups(b2.game).find((g) => g.gid === 10)!;
    const g1 = hostGroups(b2.game).find((g) => g.gid === 11)!;
    expect(g2.n).toBe(Math.round(105 * TICK_HZ));
    expect(g1.n).toBe(Math.round(105 * 1.4 * TICK_HZ));

    // 排隊期間耐心開始扣，超過期限就流失
    const startTick = b2.game.tick;
    b2.run(10 * TICK_HZ);
    expect(hostGroups(b2.game).find((g) => g.gid === 10)!.d - b2.game.tick).toBe(
      g2.d - (startTick + 10 * TICK_HZ),
    );
    b2.run(96 * TICK_HZ);
    expect(hostGroups(b2.game).find((g) => g.gid === 10)).toBeUndefined();
    expect(b2.game.summary().missed).toBeGreaterThanOrEqual(1);
    expect(hostGroups(b2.game).find((g) => g.gid === 11)).toBeDefined();
  });

  it('單人減壓：真的拉長出客間隔、提高耐心、降低 6 人組機率、存量 6/6 且 1 人組自動入座', () => {
    const lvRelief = l14();
    const lvNormal = { ...lvRelief, soloRelief: false };
    const map = parseLevel(lvRelief);
    const cooler = map.byCell.get(cellOf(map.grid, 9, 0))!;
    const dispenser = map.byCell.get(cellOf(map.grid, 14, 0))!;

    const gSolo = new Game(lvRelief, 1, 777);
    const gPair = new Game(lvRelief, 2, 777);
    expect(gSolo.kitchen.at(cooler.id).stk).toMatchObject({ n: 6, cap: 6 });
    expect(gSolo.kitchen.at(dispenser.id).stk).toMatchObject({ n: 6, cap: 6 });
    expect(gPair.kitchen.at(cooler.id).stk).toMatchObject({ n: 3, cap: 3 });
    expect(gPair.kitchen.at(dispenser.id).stk).toMatchObject({ n: 3, cap: 3 });

    // 1. 比較同種子下 soloRelief=true 與 false 的耐心與出客間隔
    const reliefG = new Game(lvRelief, 1, 1001);
    const normalG = new Game(lvNormal, 1, 1001);
    reliefG.addChef(0);
    normalG.addChef(0);
    const measureNextArrival = (g: Game) => {
      const target = (g as unknown as { nextArrivalTick: number }).nextArrivalTick;
      while (g.tick < target + 2) g.step();
      return g.save();
    };
    const sRelief = measureNextArrival(reliefG);
    const sNormal = measureNextArrival(normalG);
    const gapRelief = (sRelief.nextArrivalTick ?? 0) - reliefG.tick;
    const gapNormal = (sNormal.nextArrivalTick ?? 0) - normalG.tick;
    expect(gapRelief).toBeGreaterThan(gapNormal);

    // 確認單人減壓耐心倍數：非 1 人組 105 * 1.3；1 人組 105 * 1.3 * 1.4
    const getPatience = (g: Game, sz: number) => {
      const save = g.save();
      save.hostQueue = [];
      save.seatedGroups = [];
      save.orders = [];
      save.arrivals = [];
      save.nextArrivalTick = save.tick + 1;
      const loaded = Game.load(g.level, save);
      // 直接觸發一次 stepSeating 驗證剛產生的群組耐心
      (loaded as unknown as { drawGroupSize: () => number }).drawGroupSize = () => sz;
      loaded.step();
      const q = loaded.save().hostQueue?.[0];
      const arr = loaded.save().arrivals[0];
      return q?.n ?? arr?.group?.n ?? 0;
    };
    expect(getPatience(new Game(lvRelief, 1, 55), 2)).toBe(Math.round(105 * 1.3 * TICK_HZ));
    expect(getPatience(new Game(lvNormal, 1, 55), 2)).toBe(Math.round(105 * TICK_HZ));
    expect(getPatience(new Game(lvRelief, 1, 55), 1)).toBe(Math.round(105 * 1.3 * 1.4 * TICK_HZ));

    // 2. 6 人組機率：重複抽選 4000 次，soloRelief=true 的 6 人比例要明顯低於 false
    const drawSixRate = (lv: typeof lvRelief) => {
      const g = new Game(lv, 1, 909);
      const draw = (
        g as unknown as { drawGroupSize: (w: Record<string, number>, r: boolean) => number }
      ).drawGroupSize.bind(g);
      let six = 0;
      const total = 4000;
      for (let i = 0; i < total; i++) {
        if (draw(lv.seating!.groups!, Boolean(lv.soloRelief)) === 6) six++;
      }
      return six / total;
    };
    const sixRelief = drawSixRate(lvRelief);
    const sixNormal = drawSixRate(lvNormal);
    expect(sixRelief).toBeLessThan(sixNormal * 0.75);

    // 3. 1 人組在有空 1 人桌時自動入座（tid=6 或 tid=7），兩張 1 人桌都滿了才進候位區
    const soloGame = new Game(lvRelief, 1, 321);
    soloGame.addChef(0);
    (soloGame as unknown as { drawGroupSize: () => number }).drawGroupSize = () => 1;
    soloGame.step();
    while (soloGame.save().arrivals.length === 0 && hostGroups(soloGame).length === 0) soloGame.step();
    const firstSeated = seatedGroupsOf(soloGame)[0];
    expect(firstSeated).toBeDefined();
    expect([6, 7]).toContain(firstSeated!.tid);
    expect(hostGroups(soloGame)).toHaveLength(0);

    // 再來一位 1 人組：自動坐另一張 1 人桌
    const s2 = soloGame.save();
    s2.nextArrivalTick = s2.tick + 1;
    const solo2 = Game.load(lvRelief, s2);
    (solo2 as unknown as { drawGroupSize: () => number }).drawGroupSize = () => 1;
    solo2.step();
    expect(
      seatedGroupsOf(solo2)
        .map((x) => x.tid)
        .sort(),
    ).toEqual([6, 7]);
    expect(hostGroups(solo2)).toHaveLength(0);

    // 第三位 1 人組：兩張 1 人桌都滿了 → 進入候位區
    const s3 = solo2.save();
    s3.nextArrivalTick = s3.tick + 1;
    const solo3 = Game.load(lvRelief, s3);
    (solo3 as unknown as { drawGroupSize: () => number }).drawGroupSize = () => 1;
    solo3.step();
    expect(hostGroups(solo3)).toHaveLength(1);
    expect(hostGroups(solo3)[0]!.sz).toBe(1);
  });

  it('每局客人順序隨機：不同種子順序不同、同種子重現一致、save/load 保留 seed 與 rng', () => {
    const sampleSeq = (seed: number) => {
      const g = new Game(l14(), 4, seed);
      g.addChef(0);
      const seq: string[] = [];
      for (let i = 0; i < TICK_HZ * 120; i++) {
        g.step();
        const save = g.save();
        for (const q of save.hostQueue ?? []) {
          if (!seq.some((x) => x.startsWith(`${q.gid}:`))) {
            seq.push(`${q.gid}:${q.sz}:${q.dishes.join(',')}`);
          }
        }
        // 把候位客清掉以免塞滿
        for (const h of hostGroups(g)) {
          g.seatGroup(0, h.gid, 0);
          g.seatGroup(0, h.gid, 1);
          g.seatGroup(0, h.gid, 2);
          g.seatGroup(0, h.gid, 3);
          g.seatGroup(0, h.gid, 4);
          g.seatGroup(0, h.gid, 5);
        }
      }
      return seq;
    };
    const a1 = sampleSeq(11111);
    const a2 = sampleSeq(11111);
    const b = sampleSeq(22222);
    expect(a1.length).toBeGreaterThanOrEqual(4);
    expect(a1).toEqual(a2);
    expect(a1).not.toEqual(b);

    // save/load 保留 seed 與 rng
    const g1 = new Game(l14(), 2, 98765);
    g1.addChef(0);
    for (let i = 0; i < TICK_HZ * 15; i++) g1.step();
    const raw = JSON.parse(JSON.stringify(g1.save()));
    const g2 = Game.load(l14(), raw);
    expect(g2.save().seed).toBe(98765);
    expect(g2.save().rng).toBe(g1.save().rng);
    for (let i = 0; i < TICK_HZ * 40; i++) {
      g1.step();
      g2.step();
    }
    expect(g2.entities()).toEqual(g1.entities());
  });

  it('兩人同時帶同一組，或帶兩組到同一桌，只有一個成功', () => {
    const b = new Bench(l14(), 2, 42);
    pushHostGroup(b, 1, 2, 0);
    pushHostGroup(b, 2, 2, 1);

    // 兩人搶 gid=1：先認到的帶走，另一人收到「別人正在帶」
    expect(pickUp(b.game, 0, 1, () => b.run(1))).toBe(true);
    b.game.takeEvents();
    expect(b.game.lead(1, 1, true)).toBe(false);
    expect(b.game.takeEvents().some((e) => e.e === 'nope' && (e.x as { why: string }).why === 'led')).toBe(
      true,
    );
    expect(host(b, 1, 3)).toBe(true);
    expect(b.game.seatGroup(1, 1, 3)).toBe(false);
    expect(b.game.takeEvents().some((e) => e.e === 'nope' && (e.x as { why: string }).why === 'taken')).toBe(
      true,
    );

    // 帶另一組到已有人坐的桌 tid=3 → taken
    expect(host(b, 2, 3)).toBe(false);
    expect(b.game.takeEvents().some((e) => e.e === 'nope' && (e.x as { why: string }).why === 'taken')).toBe(
      true,
    );

    // 兩人各帶一組到同一張空桌（tid=1, 4 人桌）：先到先坐，另一組還跟著原本的人
    pushHostGroup(b, 3, 2, 2);
    expect(pickUp(b.game, 1, 3, () => b.run(1))).toBe(true);
    expect(host(b, 2, 1)).toBe(true);
    expect(b.game.seatGroup(1, 3, 1)).toBe(false);
    expect(hostGroups(b.game).find((g) => g.gid === 3)).toMatchObject({ by: 1 });
    expect(hostGroups(b.game).find((g) => g.gid === 2)).toBeUndefined();
  });

  it('整桌一起點菜：一份訂單、點桌子任何一格都能上菜、菜上齊才吃 65 秒、剛好坐滿小費 +60%', () => {
    const lv = l14();
    const b = new Bench(lv, 2, 42);

    // 驗證 ordersPerTable 機率區間
    const counts: Record<number, Set<number>> = { 1: new Set(), 2: new Set(), 4: new Set(), 6: new Set() };
    for (const sz of [1, 2, 4, 6]) {
      let rngState = (300 + sz) >>> 0;
      for (let i = 0; i < 60; i++) {
        const g = new Game(lv, 4, rngState);
        const save = g.save();
        save.hostQueue = [];
        save.seatedGroups = [];
        save.orders = [];
        save.arrivals = [];
        save.nextArrivalTick = save.tick + 1;
        const loaded = Game.load(lv, save);
        (loaded as unknown as { drawGroupSize: () => number }).drawGroupSize = () => sz;
        loaded.step();
        const after = loaded.save();
        const dishes = after.hostQueue?.[0]?.dishes ?? after.arrivals[0]?.group?.dishes;
        if (dishes) counts[sz]!.add(dishes.length);
        rngState = ((after.rng ?? rngState) + 0x9e3779b9) >>> 0;
      }
      const allowed = new Set(lv.seating!.ordersPerTable![String(sz)]!);
      expect([...counts[sz]!].every((n) => allowed.has(n))).toBe(true);
    }
    expect(counts[1]).toEqual(new Set([1]));
    expect(counts[2]).toEqual(new Set([1, 2]));
    expect(counts[4]).toEqual(new Set([2, 3]));
    expect(counts[6]).toEqual(new Set([3, 4]));

    // 4 人組坐 2 人桌 (tid=3) 被拒（用高 gid 並保持不與 stepSeating() 自然進場的組號撞號）
    pushHostGroup(b, 501, 4, 0, ['wonton-soup', 'dry-noodles', 'winter-melon-tea']);
    expect(b.game.seatGroup(0, 501, 3)).toBe(false);
    expect(b.game.takeEvents().some((e) => e.e === 'nope' && (e.x as { why: string }).why === 'small')).toBe(
      true,
    );

    // 1) 剛好坐滿：4 人組坐 4 人桌 (tid=1, [13,4] size [2,1])，整桌只產生 1 張訂單（3 份菜）
    const menuFit = ['wonton-soup', 'dry-noodles', 'winter-melon-tea'];
    pushHostGroup(b, 502, 4, 1, menuFit);
    expect(host(b, 502, 1)).toBe(true);
    const sg = seatedGroupsOf(b.game).find((x) => x.gid === 502)!;
    expect(sg.chairs).toHaveLength(4);
    expect(sg.ids).toHaveLength(4);
    b.run(6 * TICK_HZ); // 全員走入坐定
    const tableOrders = ordersOf(b.game).filter((o) => o.gid === 502);
    expect(tableOrders).toHaveLength(1);
    expect(tableOrders[0]!.r).toEqual(menuFit);

    // 點「別張椅子」與「桌面另一格」都能上菜；前兩道上完還不能開始吃
    const otherChair = sg.chairs.find((cid) => cid !== tableOrders[0]!.at)!;
    const secondTableTile = b.game.map.byCell.get(cellOf(b.game.map.grid, 14, 4))!;
    b.give(dishItem('wonton-soup'));
    b.use(otherChair);
    expect(ordersOf(b.game).find((o) => o.gid === 502)?.got).toBe(0b001);
    expect(sg.chairs.every((cid) => b.game.kitchen.at(cid).eat === undefined)).toBe(true);

    b.give(dishItem('dry-noodles'));
    b.use(secondTableTile.id);
    expect(ordersOf(b.game).find((o) => o.gid === 502)?.got).toBe(0b011);
    expect(sg.chairs.every((cid) => b.game.kitchen.at(cid).eat === undefined)).toBe(true);

    // 最後一道送達：整桌同時開始吃 65 秒
    b.give(dishItem('winter-melon-tea'));
    b.use(tableOrders[0]!.at!);
    expect(ordersOf(b.game).filter((o) => o.gid === 502)).toHaveLength(0);
    expect(sg.chairs.every((cid) => b.game.kitchen.at(cid).eat !== undefined)).toBe(true);

    const priceFit = priceOfOrder(menuFit);
    const baseTip = tipFor(priceFit, 1).tip;
    const fitBonus = round5(priceFit * 0.6);
    const tipWire = sg.chairs
      .map((cid) => (b.game.entities()[cid] as unknown as StationWire | undefined)?.tip?.pay ?? 0)
      .reduce((a, c) => a + c, 0);
    expect(tipWire).toBe(baseTip + fitBonus);

    // 吃滿 65 秒前（第 64 秒）仍不可帶位；第 65 秒後變髒桌鎖桌
    b.run(64 * TICK_HZ);
    pushHostGroup(b, 503, 2, 2, ['winter-melon-tea']);
    expect(b.game.seatGroup(0, 503, 1)).toBe(false);
    b.run(2 * TICK_HZ);
    const dirtyChair = b.game.map.stations.find((s) => s.table === 1 && b.game.kitchen.at(s.id).dirty > 0)!;
    expect(dirtyChair).toBeDefined();
    expect(b.game.kitchen.at(dirtyChair.id).dirty).toBe(2); // 1 碗 + 1 盤（冬瓜茶免洗）
    expect(b.game.kitchen.at(dirtyChair.id).dirtyBowls).toBe(1);
    expect(b.game.seatGroup(0, 503, 1)).toBe(false);
    expect(b.game.takeEvents().some((e) => e.e === 'nope' && (e.x as { why: string }).why === 'dirty')).toBe(
      true,
    );

    // 從桌子任一格收桌：一次拿齊髒碗和髒盤（含小費）
    b.give(null);
    b.use(secondTableTile.id);
    expect(b.game.chefs.get(0)!.hold).toEqual({ t: 'plate', c: [], d: 2, db: 1 });
    expect(host(b, 503, 1)).toBe(true);

    // 2) 小組坐大桌：2 人組坐 4 人桌 (tid=2)，沒有 +60% 加成
    const menuWide = ['wonton-soup', 'dry-noodles'];
    pushHostGroup(b, 604, 2, 0, menuWide);
    expect(host(b, 604, 2)).toBe(true);
    b.run(6 * TICK_HZ);
    const wideOrder = ordersOf(b.game).find((o) => o.gid === 604)!;
    for (const d of menuWide) {
      b.give(dishItem(d));
      b.use(wideOrder.at!);
    }
    const wideTip = b.game.map.stations
      .filter((s) => s.table === 2)
      .map((s) => (b.game.entities()[s.id] as unknown as StationWire | undefined)?.tip?.pay ?? 0)
      .reduce((a, c) => a + c, 0);
    expect(wideTip).toBe(tipFor(priceOfOrder(menuWide), 1).tip);
  });

  it('只上部分餐點就逾時：已上的菜變髒碗盤鎖桌，碗盤總數嚴格守恆', () => {
    const b = new Bench(l14(), 2, 42);
    const menu = ['wonton-soup', 'dry-noodles', 'winter-melon-tea'];
    pushHostGroup(b, 7, 4, 0, menu);
    expect(host(b, 7, 1)).toBe(true);
    b.run(6 * TICK_HZ);

    const before = plateCount(b.game);
    const order = ordersOf(b.game).find((o) => o.gid === 7)!;

    // 從真的碗架／盤架扣容器後端出 1 碗湯＋1 盤乾麵，故意不上最後一杯冬瓜茶
    b.game.kitchen.cleanBowls--;
    b.give(dishItem('wonton-soup'));
    b.use(order.at!);
    b.game.kitchen.clean--;
    b.give(dishItem('dry-noodles'));
    b.use(order.at!);
    expect(plateCount(b.game)).toBe(before);

    // 等到耐心逾時
    const wait = (order.d ?? b.game.tick) + RULES.tipGraceTicks + 2 - b.game.tick;
    b.run(wait);

    expect(ordersOf(b.game).find((o) => o.gid === 7)).toBeUndefined();
    expect(seatedGroupsOf(b.game).find((x) => x.gid === 7)).toBeUndefined();
    const dirtyChair = b.game.map.stations.find((s) => s.table === 1 && b.game.kitchen.at(s.id).dirty > 0)!;
    expect(dirtyChair).toBeDefined();
    expect(b.game.kitchen.at(dirtyChair.id).dirty).toBe(2);
    expect(b.game.kitchen.at(dirtyChair.id).dirtyBowls).toBe(1);
    expect(plateCount(b.game)).toBe(before);

    // 髒桌不可帶新組
    pushHostGroup(b, 8, 2, 1, ['winter-melon-tea']);
    expect(b.game.seatGroup(0, 8, 1)).toBe(false);
    expect(b.game.takeEvents().some((e) => e.e === 'nope' && (e.x as { why: string }).why === 'dirty')).toBe(
      true,
    );
  });

  it('碗盤分離、冷藏櫃小黃瓜切菜、倉庫搬箱補貨到上限、髒碗水槽洗回碗', () => {
    const b = new Bench(l14(), 2, 42);
    const map = b.game.map;
    const cooler = map.byCell.get(cellOf(map.grid, 9, 0))!;
    const supplyC = map.byCell.get(cellOf(map.grid, 9, 7))!;
    const dispenser = map.byCell.get(cellOf(map.grid, 14, 0))!;
    const supplyL = map.byCell.get(cellOf(map.grid, 16, 7))!;
    const board = map.byCell.get(cellOf(map.grid, 10, 0))!;
    const bowls = map.byCell.get(cellOf(map.grid, 0, 6))!;
    const plates = map.byCell.get(cellOf(map.grid, 1, 7))!;
    const sink = map.byCell.get(cellOf(map.grid, 5, 7))!;

    // 碗與盤不可混裝
    b.give({ t: 'food', p: 'boil(wonton)' });
    expect(b.use(plates.id).some((e) => e.e === 'nope' && (e.x as { why: string }).why === 'need-bowl')).toBe(
      true,
    );
    b.give({ t: 'food', p: 'boil(noodle)' });
    expect(b.use(bowls.id).some((e) => e.e === 'nope' && (e.x as { why: string }).why === 'need-plate')).toBe(
      true,
    );
    b.give({ t: 'food', p: 'boil(wonton)' });
    b.use(bowls.id);
    expect(b.game.chefs.get(0)!.hold).toEqual({ t: 'plate', c: ['boil(wonton)'], k: 'bowl' });

    // 冷藏櫃拿已裝盤小黃瓜 → 砧板切 → 變涼拌小黃瓜
    b.give(null);
    b.use(cooler.id);
    expect(b.game.chefs.get(0)!.hold).toEqual({ t: 'plate', c: ['cucumber'] });
    expect(b.game.kitchen.at(cooler.id).stk!.n).toBe(2);
    b.use(board.id);
    b.run(RULES.cutTicks + 1);
    expect(b.game.kitchen.at(board.id).i).toEqual({ t: 'plate', c: ['cucumber+'] });
    b.use(board.id);
    expect(b.game.kitchen.dishIn(b.game.chefs.get(0)!.hold)).toBe('cucumber-salad');

    // 拿到空 → 缺貨被拒 → 補貨箱不可拿去錯的站或當菜出
    b.give(null);
    b.use(cooler.id);
    b.give(null);
    b.use(cooler.id);
    expect(b.game.kitchen.at(cooler.id).stk!.n).toBe(0);
    b.give(null);
    expect(b.use(cooler.id).some((e) => e.e === 'nope' && (e.x as { why: string }).why === 'empty')).toBe(
      true,
    );

    // 搬箱補貨（含配對錯誤被拒與滿了被拒）
    b.give(null);
    b.use(supplyC.id);
    expect(b.game.chefs.get(0)!.hold).toEqual({ t: 'food', p: boxItem('cucumber-salad') });
    expect(b.game.kitchen.dishIn(b.game.chefs.get(0)!.hold)).toBeNull();
    expect(b.use(dispenser.id).some((e) => e.e === 'nope' && (e.x as { why: string }).why === 'wrong')).toBe(
      true,
    );
    b.use(cooler.id);
    expect(b.game.kitchen.at(cooler.id).stk!.n).toBe(3);

    // 已滿再補 → full 拒絕
    b.give(null);
    b.use(supplyC.id);
    expect(b.use(cooler.id).some((e) => e.e === 'nope' && (e.x as { why: string }).why === 'full')).toBe(
      true,
    );

    // 冬瓜茶取 2 份剩 1，補 1 箱（+3）→ 上限卡在 3
    b.give(null);
    b.use(dispenser.id);
    b.give(null);
    b.use(dispenser.id);
    expect(b.game.kitchen.at(dispenser.id).stk!.n).toBe(1);
    b.give(null);
    b.use(supplyL.id);
    b.use(dispenser.id);
    expect(b.game.kitchen.at(dispenser.id).stk!.n).toBe(3);

    // 髒碗放到水槽洗 → 出來是乾淨碗
    b.give({ t: 'plate', c: [], d: 1, db: 1 });
    b.use(sink.id);
    b.run(RULES.washTicks + 1);
    expect(b.game.chefs.get(0)!.hold).toEqual({ t: 'plate', c: [], k: 'bowl' });
  });

  it('存檔與重連（save / load）完整保留候位、整桌入座、耐心、髒碗、存量與手上的箱子', () => {
    const b = new Bench(l14(), 2, 42);
    const cooler = b.game.map.byCell.get(cellOf(b.game.map.grid, 9, 0))!;
    const supplyC = b.game.map.byCell.get(cellOf(b.game.map.grid, 9, 7))!;
    pushHostGroup(b, 5, 4, 0, ['wonton-soup', 'dry-noodles']);
    pushHostGroup(b, 6, 2, 1, ['winter-melon-tea']);
    expect(host(b, 6, 3)).toBe(true);
    b.give(null);
    b.use(cooler.id); // 存量 3 -> 2
    b.give(null);
    b.use(supplyC.id); // 手上拿補貨箱
    const chair = b.game.map.stations.find((s) => s.table === 4)!;
    b.game.kitchen.at(chair.id).dirty = 2;
    b.game.kitchen.at(chair.id).dirtyBowls = 1;
    b.run(5 * TICK_HZ);
    // 帶著 gid=5 走到 4 人桌邊才存檔：跟隨狀態也要能還原
    expect(pickUp(b.game, 0, 5, () => b.run(1))).toBe(true);
    b.game.move(0, tableStandCell(b.game.map, chefAt(b.game, 0), 1)!, b.game.tick);
    b.run(5 * TICK_HZ);

    const raw = JSON.parse(JSON.stringify(b.game.save()));
    const restored = Game.load(b.game.level, raw);
    expect(restored.entities()).toEqual(b.game.entities());
    expect(hostGroups(restored).find((g) => g.gid === 5)?.tr?.length).toBeGreaterThan(1);
    expect(restored.save().hostQueue).toEqual(b.game.save().hostQueue);
    expect(restored.save().seatedGroups).toEqual(b.game.save().seatedGroups);
    expect(restored.kitchen.cleanBowls).toBe(b.game.kitchen.cleanBowls);
    expect(hostGroups(restored)[0]!.d - restored.tick).toBe(hostGroups(b.game)[0]!.d - b.game.tick);
    expect(restored.seatGroup(0, 5, 1)).toBe(true);
    expect(b.game.seatGroup(0, 5, 1)).toBe(true);
    expect(restored.entities()).toEqual(b.game.entities());
  });
});
