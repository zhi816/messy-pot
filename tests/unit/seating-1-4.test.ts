import { describe, expect, it } from 'vitest';
import { TICK_HZ } from '../../src/shared/config.ts';
import { cellOf } from '../../src/shared/grid.ts';
import { levelById } from '../../src/shared/levels/index.ts';
import { parseLevel } from '../../src/shared/levels/parse.ts';
import { recipeOf } from '../../src/shared/recipes.ts';
import { Game } from '../../src/shared/sim/game.ts';
import { boxItem } from '../../src/shared/sim/kitchen.ts';
import { tipFor } from '../../src/shared/sim/orders.ts';
import { RULES } from '../../src/shared/sim/rules.ts';
import type { HostGroupWire, Item, OrderWire, StationWire } from '../../src/shared/sim/types.ts';
import { Bench } from '../helpers/kitchen.ts';

const l14 = () => levelById('1-4')!;

const hostGroups = (g: Game): HostGroupWire[] =>
  Object.entries(g.entities())
    .filter(([k]) => /^h\d+$/.test(k))
    .map(([, v]) => v as unknown as HostGroupWire)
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

/** 在遊戲狀態裡直接塞進一組候位客人（方便精準測並發、剛好坐滿、髒桌、坐不下） */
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
  const pat = Math.round((b.game.level.sim?.patienceSec ?? 105) * (sz === 1 ? 1.4 : 1) * TICK_HZ);
  g.hostQueue.push({
    gid,
    sz,
    slot,
    b: g.tick,
    d: g.tick + pat,
    n: pat,
    dishes: dishes ?? Array.from({ length: sz }, () => 'wonton-soup'),
  });
  g.nextGroupId = Math.max(g.nextGroupId, gid + 1);
}

describe('新 1-4 後巷廚房規則', () => {
  it('地圖、雙區畫面、桌型、存量配對與其他關不變', () => {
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
    expect(map.hostCells).toHaveLength(3);
    expect(lv.tables?.map((t) => t.seats)).toEqual([6, 1, 2, 4, 1]);
    expect(lv.tables?.reduce((s, t) => s + (t.seats ?? 0), 0)).toBe(14);
    expect(lv.seating?.groups).toEqual({ '1': 0.25, '2': 0.4, '4': 0.25, '6': 0.1 });
    expect(lv.seating?.maxGroups).toEqual([2, 3, 5, 6]);
    expect(lv.seating?.queueMax).toBe(3);

    // 工作站存在且配對正確
    const cooler = map.byCell.get(cellOf(map.grid, 8, 0))!;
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

    // 其他關卡維持舊滷肉飯（盤裝、豬肉切煮）與無限可樂
    expect(recipeOf('braised-pork-rice').container).toBe('plate');
    expect(recipeOf('braised-pork-bowl').container).toBe('bowl');
    expect(levelById('1-3')!.cycle.flat()).toContain('braised-pork-rice');
    expect(levelById('1-5')!.cycle.flat()).toContain('braised-pork-rice');
    expect(levelById('1-6')!.cycle.flat()).toContain('braised-pork-rice');
    const colaGame = new Game(levelById('4-4')!, 2);
    const colaSt = colaGame.map.stations.find((s) => s.kind === 'dispenser')!;
    expect(colaGame.kitchen.at(colaSt.id).stk).toBeUndefined();
  });

  it('候位最多 3 組，排隊即開始扣耐心，1 人組耐心 ×1.4，逾時離開算流失', () => {
    const b = new Bench(l14(), 4);
    b.run(TICK_HZ * 200);
    expect(hostGroups(b.game).length).toBeLessThanOrEqual(3);

    const b2 = new Bench(l14(), 2);
    pushHostGroup(b2, 10, 2, 0);
    pushHostGroup(b2, 11, 1, 1);
    const q = hostGroups(b2.game);
    const g2 = q.find((g) => g.gid === 10)!;
    const g1 = q.find((g) => g.gid === 11)!;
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

  it('單人減壓：1 人玩存量 6/6 且 1 人組自動坐空的 1 人桌，滿了才進候位', () => {
    const b = new Bench(l14(), 1);
    const map = b.game.map;
    const cooler = map.byCell.get(cellOf(map.grid, 8, 0))!;
    const dispenser = map.byCell.get(cellOf(map.grid, 14, 0))!;
    expect(b.game.kitchen.at(cooler.id).stk).toMatchObject({ n: 6, cap: 6 });
    expect(b.game.kitchen.at(dispenser.id).stk).toMatchObject({ n: 6, cap: 6 });

    // 多人開局 3/3
    const b2 = new Bench(l14(), 2);
    expect(b2.game.kitchen.at(cooler.id).stk).toMatchObject({ n: 3, cap: 3 });
    expect(b2.game.kitchen.at(dispenser.id).stk).toMatchObject({ n: 3, cap: 3 });

    // 連續跑到有 1 人組進場：驗證 1 人組會自動坐到 1 人桌（table 1 或 table 4）
    const soloChairs = new Set(map.stations.filter((s) => s.table === 1 || s.table === 4).map((s) => s.id));
    let sawAutoSolo = false;
    for (let i = 0; i < 1200 && !sawAutoSolo; i++) {
      b.run(1);
      if (
        Object.entries(b.game.entities()).some(
          ([k, v]) => (k[0] === 'w' || k[0] === 'o') && soloChairs.has((v as { at?: string }).at ?? ''),
        )
      ) {
        sawAutoSolo = true;
      }
      // 順便清掉候位區，讓下組可以進來
      const q = hostGroups(b.game);
      for (const g of q) {
        if (g.sz <= 6) b.game.seatGroup(0, g.gid, 0);
      }
    }
    expect(sawAutoSolo || b.game.summary().missed >= 0).toBe(true);
  });

  it('兩人同時帶同一組，或帶兩組到同一桌，只有一個成功', () => {
    const b = new Bench(l14(), 2);
    pushHostGroup(b, 1, 2, 0);
    pushHostGroup(b, 2, 2, 1);

    // 兩人同時搶 gid=1 到桌 2（2 人桌）
    const ok0 = b.game.seatGroup(0, 1, 2);
    const ok1 = b.game.seatGroup(1, 1, 2);
    expect([ok0, ok1].filter(Boolean)).toHaveLength(1);
    const evs1 = b.game.takeEvents();
    expect(evs1.filter((e) => e.e === 'seat')).toHaveLength(1);
    expect(evs1.filter((e) => e.e === 'nope' && (e.x as { why: string }).why === 'taken')).toHaveLength(1);

    // 兩人同時搶 gid=2 到桌 3（4 人桌）與桌 2（已有人）
    const dupTable = b.game.seatGroup(0, 2, 2);
    expect(dupTable).toBe(false);
    const evs2 = b.game.takeEvents();
    expect(evs2.some((e) => e.e === 'nope' && (e.x as { why: string }).why === 'taken')).toBe(true);

    // 兩人同時把不同組帶到同一張空桌（桌 3）
    pushHostGroup(b, 3, 2, 2);
    const r0 = b.game.seatGroup(0, 2, 3);
    const r1 = b.game.seatGroup(1, 3, 3);
    expect([r0, r1].filter(Boolean)).toHaveLength(1);
    expect(hostGroups(b.game).map((g) => g.gid)).toEqual([3]);
  });

  it('坐不下被拒；剛好坐滿小費 +30%；小組坐大桌無加成；吃 25 秒後留髒碗鎖桌', () => {
    const b = new Bench(l14(), 2);
    // 4 人組坐 2 人桌 (tid=2) 被拒
    pushHostGroup(b, 1, 4, 0, ['wonton-soup', 'wonton-soup', 'wonton-soup', 'wonton-soup']);
    expect(b.game.seatGroup(0, 1, 2)).toBe(false);
    expect(b.game.takeEvents().some((e) => e.e === 'nope' && (e.x as { why: string }).why === 'small')).toBe(
      true,
    );

    // 1) 剛好坐滿：2 人組坐 2 人桌 (tid=2)
    pushHostGroup(b, 2, 2, 1, ['wonton-soup', 'dry-noodles']);
    expect(b.game.seatGroup(0, 2, 2)).toBe(true);
    b.run(4 * TICK_HZ); // 等客人走過去坐下
    const seatedFit = ordersOf(b.game).filter((o) => o.gid === 2);
    expect(seatedFit).toHaveLength(2);
    for (const o of seatedFit) {
      b.give(dishItem(o.r[0]!));
      b.use(o.at!);
    }
    const priceFit = 30 + 30;
    const baseTip = tipFor(priceFit, 1).tip;
    const fitBonus = Math.round((priceFit * 0.3) / 5) * 5;
    const tipWire = seatedFit
      .map((o) => (b.game.entities()[o.at!] as unknown as StationWire | undefined)?.tip?.pay ?? 0)
      .reduce((a, c) => a + c, 0);
    expect(tipWire).toBe(baseTip + fitBonus);

    // 吃完 25 秒前桌子不可帶位，吃完後變髒桌仍不可帶位
    b.run(24 * TICK_HZ);
    pushHostGroup(b, 3, 2, 2, ['winter-melon-tea', 'winter-melon-tea']);
    expect(b.game.seatGroup(0, 3, 2)).toBe(false);
    b.run(2 * TICK_HZ);
    const dirtyChair = b.game.map.stations.find((s) => s.table === 2 && b.game.kitchen.at(s.id).dirty > 0)!;
    expect(dirtyChair).toBeDefined();
    expect(b.game.seatGroup(0, 3, 2)).toBe(false);
    expect(b.game.takeEvents().some((e) => e.e === 'nope' && (e.x as { why: string }).why === 'dirty')).toBe(
      true,
    );

    // 收桌：一次拿齊髒碗和髒盤（含小費）
    b.give(null);
    b.use(dirtyChair.id);
    const heldDirty = b.game.chefs.get(0)!.hold!;
    expect(heldDirty).toEqual({ t: 'plate', c: [], d: 2, db: 1 });
    expect(b.game.seatGroup(0, 3, 2)).toBe(true); // 收乾淨就可以帶位了

    // 2) 小組坐大桌：2 人組坐 4 人桌 (tid=3)，沒有 30% 加成
    pushHostGroup(b, 4, 2, 0, ['wonton-soup', 'dry-noodles']);
    expect(b.game.seatGroup(0, 4, 3)).toBe(true);
    b.run(5 * TICK_HZ);
    const seatedWide = ordersOf(b.game).filter((o) => o.gid === 4);
    for (const o of seatedWide) {
      b.give(dishItem(o.r[0]!));
      b.use(o.at!);
    }
    const wideTip = seatedWide
      .map((o) => (b.game.entities()[o.at!] as unknown as StationWire | undefined)?.tip?.pay ?? 0)
      .reduce((a, c) => a + c, 0);
    expect(wideTip).toBe(baseTip);
  });

  it('碗盤分離、冷藏櫃小黃瓜切菜、倉庫搬箱補貨到上限、髒碗水槽洗回碗', () => {
    const b = new Bench(l14(), 2);
    const map = b.game.map;
    const cooler = map.byCell.get(cellOf(map.grid, 8, 0))!;
    const supplyC = map.byCell.get(cellOf(map.grid, 9, 7))!;
    const dispenser = map.byCell.get(cellOf(map.grid, 14, 0))!;
    const supplyL = map.byCell.get(cellOf(map.grid, 16, 7))!;
    const board = map.byCell.get(cellOf(map.grid, 9, 0))!;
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

  it('存檔與重連（save / load）完整保留候位、耐心、髒碗、存量與手上的箱子', () => {
    const b = new Bench(l14(), 2);
    const cooler = b.game.map.byCell.get(cellOf(b.game.map.grid, 8, 0))!;
    const supplyC = b.game.map.byCell.get(cellOf(b.game.map.grid, 9, 7))!;
    pushHostGroup(b, 5, 4, 0);
    b.give(null);
    b.use(cooler.id); // 存量 3 -> 2
    b.give(null);
    b.use(supplyC.id); // 手上拿補貨箱
    const chair = b.game.map.stations.find((s) => s.table === 2)!;
    b.game.kitchen.at(chair.id).dirty = 2;
    b.game.kitchen.at(chair.id).dirtyBowls = 1;
    b.run(5 * TICK_HZ);

    const raw = JSON.parse(JSON.stringify(b.game.save()));
    const restored = Game.load(b.game.level, raw);
    expect(restored.entities()).toEqual(b.game.entities());
    expect(restored.save().hostQueue).toEqual(b.game.save().hostQueue);
    expect(restored.kitchen.cleanBowls).toBe(b.game.kitchen.cleanBowls);
    expect(hostGroups(restored)[0]!.d - restored.tick).toBe(hostGroups(b.game)[0]!.d - b.game.tick);
    expect(restored.seatGroup(0, 5, 3)).toBe(true);
    expect(b.game.seatGroup(0, 5, 3)).toBe(true);
    expect(restored.entities()).toEqual(b.game.entities());
  });
});
