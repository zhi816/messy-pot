import { describe, expect, it } from 'vitest';
import { levelById } from '../../src/shared/levels/index.ts';
import type { LevelDef } from '../../src/shared/levels/types.ts';
import { priceOf, recipeOf } from '../../src/shared/recipes.ts';
import { Game } from '../../src/shared/sim/game.ts';
import { RULES } from '../../src/shared/sim/rules.ts';
import type { Item } from '../../src/shared/sim/types.ts';
import { Bench } from '../helpers/kitchen.ts';

const level = (id: string): LevelDef => levelById(id)!;
/** 裝好的一道菜 */
const dish = (r: string): Item => {
  const { container, parts } = recipeOf(r);
  return container ? { t: 'plate', c: [...parts].sort() } : { t: 'food', p: parts[0]! };
};
const IGNORED = new Set(['order', 'call', 'rush']);
const names = (events: { e: string }[]) => events.map((e) => e.e).filter((e) => !IGNORED.has(e));
const why = (events: { e: string; x?: unknown }[]) =>
  events.filter((e) => e.e === 'nope').map((e) => (e.x as { why: string }).why);

describe('桌邊模式（BENCHMARK §2.4）', () => {
  it('入座 → 點餐 → 上菜 → 吃完留下小費和髒盤 → 收走', () => {
    const b = new Bench({ ...level('4-5'), teach: false, party: [] });
    b.waitGuest();
    const guest = b.orders[0]!;
    const table = guest.at!;
    expect(guest.ask).toBe(1);
    expect(names(b.use(table))).toEqual(['ask']);
    expect(b.orders[0]!.ask).toBeUndefined();

    b.give(dish(guest.r[0]!));
    const serve = b.use(table).find((e) => e.e === 'serve');
    const pay = priceOf(recipeOf(guest.r[0]!));
    expect(serve).toMatchObject({ id: table, x: { pay, tip: 0, mood: 'green', more: 0 } });
    expect(b.hold()).toBeNull();
    expect(b.game.score).toBe(pay); // 小費還沒收
    expect(b.station(table).on).toEqual(guest.r);

    expect(why(b.use(table))).toEqual(['wrong']); // 還在吃
    b.run(RULES.eatTicks);
    expect(b.station(table)).toMatchObject({ d: 1 });
    const tip = b.station(table).tip!.pay;
    expect(tip).toBeGreaterThan(0);
    expect(names(b.use(table))).toEqual(['tip', 'take']);
    expect(b.game.score).toBe(pay + tip);
    expect(b.hold()).toEqual({ t: 'plate', c: [], d: 1 });
  });

  it('端著對的菜去沒點過餐的桌子：順便點餐並上菜；送錯桌不收', () => {
    const b = new Bench({ ...level('4-5'), teach: false, party: [] }, 2);
    b.waitGuest();
    const guest = b.orders[0]!;
    const other = guest.r[0] === 'margherita' ? 'bacon-pizza' : 'margherita';
    b.give(dish(other));
    expect(names(b.use(guest.at!))).toEqual(['ask']);
    expect(why(b.use(guest.at!))).toEqual(['order']);
    expect(b.hold()).toEqual(dish(other));

    const c = new Bench({ ...level('4-5'), teach: false, party: [] });
    c.waitGuest();
    c.give(dish(c.orders[0]!.r[0]!));
    expect(names(c.use(c.orders[0]!.at!))).toEqual(['ask', 'serve']);
  });

  it('小費過期就沒了；手上拿著東西也能收小費，但盤子要空手收', () => {
    const b = new Bench({ ...level('4-5'), teach: false, party: [] });
    b.waitGuest();
    const guest = b.orders[0]!;
    b.give(dish(guest.r[0]!));
    b.use(guest.at!);
    b.run(RULES.eatTicks);
    b.give({ t: 'food', p: 'tomato' });
    expect(names(b.use(guest.at!))).toEqual(['tip']);
    expect(b.station(guest.at!).d).toBe(1);

    const c = new Bench({ ...level('4-5'), teach: false, party: [] });
    c.waitGuest();
    c.give(dish(guest.r[0]!));
    c.use(guest.at!);
    c.run(RULES.eatTicks + RULES.tipStaysTicks + 2);
    expect(c.station(guest.at!).tip).toBeUndefined();
    expect(c.station(guest.at!).d).toBe(1);
  });

  it('盤子沒收走，那張桌子不會有新客人；等不到的客人離開扣分', () => {
    const b = new Bench({ ...level('4-5'), teach: false, party: [] }, 4);
    const chairs = b.game.map.stations.filter((s) => s.kind === 'chair');
    const seats = chairs.length > 0 ? chairs : b.game.map.stations.filter((s) => s.kind === 'table');
    for (const t of seats) b.game.kitchen.at(t.id).dirty = 1;
    const before = b.orders.length;
    b.run(1000);
    expect(b.orders.length).toBeLessThanOrEqual(before);

    const c = new Bench({ ...level('4-5'), teach: false, party: [] });
    c.waitGuest();
    c.game.score = 50;
    const guest = c.orders[0]!;
    const gone = c.run(guest.n + 20).find((e) => e.e === 'miss');
    expect(gone).toMatchObject({ id: guest.at, x: { pay: -RULES.leavePenalty } });
    expect(c.game.score).toBeLessThan(50);
  });

  it('續點的客人吃完留在原位，下一張單是他的', () => {
    // 改用單層桌邊關 4-2 測續點（4-5 為上下兩區，Bench 預設單人可能在不同樓層）
    const b = new Bench({ ...level('4-2'), secondRoundEvery: 1, party: [] }, 1);
    b.waitGuest();
    let guest = b.orders.find((o) => o.again);
    for (let i = 0; i < 20 && !guest; i++) {
      const next = b.orders[0];
      if (next) {
        for (const r of next.r) {
          b.give(dish(r));
          b.use(next.at!);
        }
        b.run(RULES.eatTicks + 1);
        b.use(next.at!);
        b.give(null);
      } else b.run(20);
      guest = b.orders.find((o) => o.again);
    }
    expect(guest).toBeTruthy();
    for (const r of guest!.r) {
      b.give(dish(r));
      b.use(guest!.at!);
    }
    b.run(RULES.eatTicks + 1);
    let back = b.orders.find((o) => o.at === guest!.at);
    for (let i = 0; i < 900 && !back; i++) {
      // 4-2 單人同時上限為 1：先送掉別桌正在等的單，續點客人的下一張單才會立即排到原位
      const other = b.orders.find((o) => o.at !== guest!.at);
      if (other) {
        for (const r of other.r) {
          b.give(dish(r));
          b.use(other.at!);
        }
        b.give(null);
      } else b.run(1);
      back = b.orders.find((o) => o.at === guest!.at);
    }
    expect(back).toBeTruthy();
  });
});

describe('一張單要好幾樣', () => {
  const COMBO: LevelDef = {
    ...level('2-3'),
    teach: false,
    cycle: [['egg-pancake', 'milk-tea']],
    work: { ...level('2-3').work, 'egg-pancake': 15, 'milk-tea': 8 },
  };

  it('一樣一樣送，菜價先入帳，齊了才有小費；同一樣不會收兩次', () => {
    const b = new Bench(COMBO);
    b.waitGuest();
    const hatch = b.id('serve');
    b.give(dish('milk-tea'));
    const first = b.use(hatch).find((e) => e.e === 'serve')!;
    expect(first.x).toMatchObject({ r: 'milk-tea', pay: 15, tip: 0, more: 1 });
    expect(b.game.score).toBe(15);
    expect(b.orders[0]!.got).toBe(0b10);
    b.give(dish('egg-pancake'));
    const second = b.use(hatch).find((e) => e.e === 'serve')!;
    expect(second.x).toMatchObject({ pay: 30, tip: 25, more: 0 }); // 小費照整張單的 45 元算
    expect(b.game.score).toBe(70);
  });

  it('「一起上」的單拖太久才送齊就沒有小費', () => {
    const b = new Bench({ ...COMBO, serveTogether: true });
    b.waitGuest();
    b.give(dish('milk-tea'));
    b.use(b.id('serve'));
    b.run(RULES.togetherTicks + 1);
    b.give(dish('egg-pancake'));
    const last = b.use(b.id('serve')).find((e) => e.e === 'serve')!;
    expect(last.x).toMatchObject({ tip: 0, more: 0 });
  });
});

describe('指名結帳（BENCHMARK §4.5）', () => {
  /** 一直送餐，直到有客人開口叫人 */
  const untilCalled = (id: string, crew = 2) => {
    const { hurryEvery: _, ...calm } = level(id);
    const b = new Bench(calm, crew);
    for (let i = 0; i < 400 && !b.call; i++) {
      const o = b.orders[0];
      if (!o) {
        b.run(10);
        continue;
      }
      const where = o.at ?? b.id('serve');
      o.r.forEach((r, k) => {
        if (o.got & (1 << k)) return;
        b.give(dish(r));
        b.use(where);
      });
      b.give(null);
      for (const s of b.game.kitchen.state.values()) s.dirty = 0;
    }
    expect(b.call).toBeTruthy();
    return b;
  };

  it('第 4 關起、兩個人以上才有；一個人玩不會被叫', () => {
    expect(() => untilCalled('4-5', 1)).toThrow();
    expect(() => untilCalled('1-3', 2)).toThrow();
    untilCalled('4-5', 2);
    untilCalled('4-4', 2);
  });

  it('只有被叫到的人能收；準時收就全拿', () => {
    const b = untilCalled('4-5');
    const call = b.call!;
    const other = 1 - call.seat!;
    const before = b.game.score;
    b.game.kitchen.at(call.at).dirty = 0;
    expect(why(b.use(call.at, other))).toEqual(['call']);
    expect(b.game.score).toBe(before);
    const paid = b.use(call.at, call.seat!).find((e) => e.e === 'collect');
    expect(paid?.x).toEqual({ pay: call.pay + call.tip, late: 0 });
    expect(b.call).toBeUndefined();
    expect(b.game.summary().lines.late).toBe(0);
  });

  it('太慢會少收，但不低於菜價的一半；久了誰都可以收，結算分開列', () => {
    const b = untilCalled('4-5');
    const call = b.call!;
    b.run(RULES.named.anyoneTicks + 1);
    expect(b.call!.seat).toBeNull();
    const before = b.game.score;
    const paid = b.use(call.at, 1 - call.seat!).find((e) => e.e === 'collect')!;
    const { pay, late } = paid.x as { pay: number; late: number };
    expect(late).toBeGreaterThan(0);
    expect(pay + late).toBe(call.pay + call.tip);
    expect(pay).toBeGreaterThanOrEqual(Math.floor(call.pay * RULES.named.floorRatio));
    expect(b.game.score).toBe(before + pay);
    expect(b.game.summary().lines.late).toBe(late);
  });

  it('被叫到的人斷線：改叫下一位，重新計時', () => {
    const b = untilCalled('4-5');
    const { seat } = b.call!;
    b.run(60);
    b.game.halt(seat!);
    b.run(1);
    expect(b.call!.seat).toBe(1 - seat!);
    expect(b.game.tick - b.call!.k).toBeLessThanOrEqual(1);
  });

  it('窗口的客人還沒付錢，那個窗口不能出餐；存檔再載入一樣', () => {
    const b = untilCalled('4-4');
    const { at, seat } = b.call!;
    b.give(dish('margherita'), 1 - seat!);
    expect(why(b.use(at, 1 - seat!))).toEqual(['call']);
    const copy = Game.load(b.game.level, JSON.parse(JSON.stringify(b.game.save())));
    expect(copy.entities()).toEqual(b.game.entities());
    expect(names(b.use(at, seat!))).toContain('collect');
  });
});

describe('半場變化', () => {
  const toHalf = (b: Bench) => b.run(b.board.half! - b.game.tick - 1);

  it('晚開的桌子半場前不能用、沒有客人，半場後開放並換菜單', () => {
    // 借 4-6 的地圖讓其中一張桌子的三張椅子半場才開
    const base = level('4-6');
    const lv: LevelDef = {
      ...base,
      party: undefined,
      change: {
        ...base.change!,
        opens: [
          [4, 3],
          [6, 3],
          [2, 4],
        ],
      },
    };
    const b = new Bench(lv, 4);
    const late = b.game.map.stations.filter((s) => s.late);
    expect(late).toHaveLength(3);
    expect(b.station(late[0]!.id).off).toBe(1);
    expect(why(b.use(late[0]!.id))).toEqual(['closed']);
    toHalf(b);
    expect(b.orders.some((o) => late.some((s) => s.id === o.at))).toBe(false);
    const before = b.events.flatMap((e) => (e.e === 'order' ? (e.x as { r: string[] }).r : []));
    expect(before).not.toContain('bacon-pizza');
    expect(names(b.run(1))).toContain('half');
    expect(b.station(late[0]!.id).off).toBeUndefined();
    // 上半場不送餐會把同時單量佔滿到停單線，先出掉一單讓下半場新客進門
    const first = b.orders[0]!;
    for (const r of first.r) {
      b.give(dish(r));
      b.use(first.at!);
    }
    const mark = b.events.length;
    for (let i = 0; i < 6; i++) {
      b.run(300);
      for (const o of [...b.orders]) {
        for (const r of o.r) {
          b.give(dish(r));
          b.use(o.at!);
        }
      }
    }
    b.run(300);
    const after = b.events.slice(mark).flatMap((e) => (e.e === 'order' ? (e.x as { r: string[] }).r : []));
    expect(after).toContain('bacon-pizza');
    expect(after).not.toContain('mushroom-pizza');
  });
});
