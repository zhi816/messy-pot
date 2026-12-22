import { describe, expect, it } from 'vitest';
import { levelById } from '../../src/shared/levels/index.ts';
import type { LevelDef } from '../../src/shared/levels/types.ts';
import { Game } from '../../src/shared/sim/game.ts';
import { orderInterval, planLevel, priceOfId } from '../../src/shared/sim/orders.ts';
import { RULES } from '../../src/shared/sim/rules.ts';
import type { Item, OrderWire, StationWire } from '../../src/shared/sim/types.ts';
import { Bench } from '../helpers/kitchen.ts';

const level = (id: string): LevelDef => levelById(id)!;
const plate = (...c: string[]): Item => ({ t: 'plate', c: [...c].sort() });
const give = (b: Bench, item: Item | null, seat = 0) => {
  b.game.chefs.get(seat)!.hold = item;
};
const wire = (b: Bench, id: string) => (b.game.entities()[id] ?? {}) as StationWire;
const orders = (b: Bench) => b.orders as unknown as OrderWire[];
const names = (events: { e: string }[]) => events.map((e) => e.e);

const PARTS: Record<string, string[]> = {
  'tomato-noodle': ['pot(noodle)', 'tomato+'],
  'tomato-cheese': ['cheese', 'tomato+'],
};

describe('桌邊模式（番茄小館第 3 關起，BENCHMARK §2.4）', () => {
  it('入座 → 點餐 → 上菜 → 吃完留下小費和髒盤 → 收走', () => {
    const b = new Bench(level('take-a-seat'));
    const guest = orders(b)[0]!;
    const table = guest.at!;
    expect(guest.ask).toBe(1);

    expect(names(b.use(table))).toEqual(['ask']);
    expect(orders(b)[0]!.ask).toBeUndefined();

    give(b, plate(...PARTS[guest.r]!));
    const [serve] = b.use(table);
    const pay = priceOfId(guest.r);
    expect(serve).toMatchObject({ e: 'serve', id: table, x: { pay, tip: 0, mood: 'green' } });
    expect(b.hold()).toBeNull();
    expect(b.game.score).toBe(pay); // 小費還沒收
    expect(orders(b).some((o) => o.at === table)).toBe(false);

    // 還在吃：收不到小費，也不能收盤子
    expect(names(b.use(table)).filter((e) => e !== 'order')).toEqual(['nope']);
    b.run(RULES.eatTicks);
    expect(b.item(table)).toEqual({ t: 'plate', d: 1, c: [] });
    const tip = wire(b, table).tip!.pay;
    expect(tip).toBeGreaterThan(0);

    expect(names(b.use(table)).filter((e) => e !== 'order')).toEqual(['tip', 'take']);
    expect(b.game.score).toBe(pay + tip);
    expect(b.hold()).toMatchObject({ t: 'plate', d: 1 });
    expect(wire(b, table)).toEqual({});
  });

  it('端著對的菜去沒點過餐的桌子：順便點餐並上菜；送錯桌不收', () => {
    const b = new Bench(level('take-a-seat'), 2);
    const [first, second] = orders(b);
    const other = first!.r === 'tomato-noodle' ? 'tomato-cheese' : 'tomato-noodle';
    give(b, plate(...PARTS[other]!));
    expect(names(b.use(first!.at!)).filter((e) => e !== 'order')).toEqual(['ask']);
    expect(b.hold()).toEqual(plate(...PARTS[other]!));
    expect(names(b.use(first!.at!)).filter((e) => e !== 'order')).toEqual(['nope']);

    give(b, plate(...PARTS[second!.r]!));
    expect(names(b.use(second!.at!)).filter((e) => e !== 'order')).toEqual(['ask', 'serve']);
  });

  it('小費過期就沒了；手上拿著東西也能收小費，但盤子要空手收', () => {
    const b = new Bench(level('take-a-seat'));
    const guest = orders(b)[0]!;
    const serve = () => {
      give(b, plate(...PARTS[guest.r]!));
      b.use(guest.at!);
      b.run(RULES.eatTicks);
    };
    serve();
    give(b, { t: 'food', p: 'tomato' });
    expect(names(b.use(guest.at!)).filter((e) => e !== 'order')).toEqual(['tip']);
    expect(b.item(guest.at!)).toMatchObject({ d: 1 });

    const again = new Bench(level('take-a-seat'));
    give(again, plate(...PARTS[guest.r]!));
    again.use(guest.at!);
    again.run(RULES.eatTicks + RULES.tipStaysTicks + 2);
    expect(wire(again, guest.at!).tip).toBeUndefined();
    expect(again.item(guest.at!)).toMatchObject({ d: 1 });
  });

  it('盤子沒收走，那張桌子不會有新客人；客人等不到離開後桌子就空出來', () => {
    const b = new Bench(level('take-a-seat'), 4);
    const tables = b.game.map.stations.filter((s) => s.kind === 'table');
    for (const t of tables) b.game.kitchen.at(t.id).i = { t: 'plate', d: 1, c: [] };
    const before = orders(b).length;
    b.run(1200);
    expect(orders(b).length).toBeLessThanOrEqual(before);
    const seated = orders(b).map((o) => o.at);
    expect(new Set(seated).size).toBe(seated.length);

    const alone = new Bench(level('take-a-seat'));
    const guest = orders(alone)[0]!;
    const gone = alone.run(guest.n + 20).find((e) => e.e === 'miss');
    expect(gone).toMatchObject({ id: guest.at, x: { pay: -RULES.leavePenalty } });
  });

  it('時間到的時候，桌上沒過期的小費自動入帳', () => {
    const b = new Bench(level('take-a-seat'));
    b.run(4800 - 60);
    const guest = orders(b)[0];
    const table = guest?.at ?? b.id('table');
    b.game.kitchen.at(table).tip = { pay: 15, d: 99_999 };
    const before = b.game.score;
    b.run(200);
    expect(b.game.over).toBe(true);
    expect(b.game.score).toBe(before + 15);
  });
});

describe('自助餐檯（吃到飽大廳）', () => {
  it('切好直接補上餐檯；先給等著的客人，多的當存貨，客人來了自己拿', () => {
    const b = new Bench(level('melon-refill'));
    const tray = b.id('serve');
    give(b, { t: 'food', p: 'melon+' });
    expect(names(b.use(tray)).filter((e) => e !== 'order')).toEqual(['serve']);
    const paid = b.game.score;
    expect(paid).toBeGreaterThan(0);

    give(b, { t: 'food', p: 'melon+' });
    const stocked = b.use(tray);
    if (orders(b).length === 0) expect(names(stocked)).toContain('stock');
    b.run(1200);
    expect(b.game.score).toBeGreaterThan(paid); // 之後來的客人自己拿走
    expect(wire(b, tray).n ?? 0).toBe(0);
  });

  it('整鍋端去補三份；滿了就留在鍋裡；只收自己那一格的菜', () => {
    const b = new Bench(level('hot-trays'));
    const tray = b.id('serve', 'mushroom-stir');
    const pan = (): Item => ({ t: 'pan', c: ['mushroom+'], b: RULES.cookTicks, s: 3 });
    give(b, pan());
    expect(names(b.use(b.id('serve', 'cool-melon'))).filter((e) => e !== 'order')).toEqual(['nope']);
    b.use(tray);
    expect(b.hold()).toEqual({ t: 'pan', c: [], b: 0 });

    b.game.kitchen.at(tray).n = RULES.traySize - 1;
    give(b, pan());
    b.use(tray);
    const left = (b.hold() as { s?: number }).s ?? 0;
    expect(left).toBeGreaterThan(0);
    expect(left).toBeLessThan(3);
    expect(wire(b, tray).n).toBeLessThanOrEqual(RULES.traySize);
  });

  it('沒煮好的鍋子不能倒；煮好一次有三份，用盤子盛一份還剩兩份', () => {
    const b = new Bench(level('hot-trays'));
    const tray = b.id('serve', 'mushroom-stir');
    give(b, { t: 'food', p: 'mushroom+' });
    const stove = b.id('stove', 'pan');
    b.use(stove);
    expect(b.item(stove)).toMatchObject({ c: ['mushroom+'], s: 3 });
    give(b, { t: 'pan', c: ['mushroom+'], b: 20, s: 3 });
    expect(names(b.use(tray)).filter((e) => e !== 'order')).toEqual(['nope']);
  });
});

describe('套餐（趕時間快餐第 3 關）', () => {
  it('主餐、薯條、飲料一樣一樣放上盤，湊齊才能出', () => {
    const b = new Bench(level('combo-meal'));
    b.game.kitchen.at(b.id('stove', 'pan')).i = { t: 'pan', c: ['patty'], b: RULES.cookTicks };
    b.game.kitchen.at(b.id('stove', 'fry')).i = { t: 'fry', c: ['potato+'], b: RULES.cookTicks };
    b.use(b.id('plates'));
    for (const id of [b.id('box', 'bread'), b.id('stove', 'pan'), b.id('box', 'soda')]) {
      expect(names(b.use(id))).toContain('plate');
    }
    expect(names(b.use(b.id('serve')))).toContain('nope');
    const last = b.use(b.id('stove', 'fry')).find((e) => e.e === 'plate');
    expect(last).toMatchObject({ x: { dish: 'burger-set' } });
    expect(b.hold()).toEqual(plate('bread', 'pan(patty)', 'fry(potato+)', 'soda'));
  });
});

describe('半場變化', () => {
  /** 開始計時後走到半場前一刻 */
  const toHalf = (b: Bench) => {
    const at = b.wire.g as unknown as { half: number };
    b.run(at.half - b.game.tick - 1);
  };

  it('第二區的桌子半場前沒有客人、不能用，半場後開放', () => {
    const b = new Bench(level('second-room'), 4);
    const late = b.game.map.stations.filter((s) => s.late);
    expect(late.length).toBeGreaterThan(0);
    expect(wire(b, late[0]!.id).off).toBe(1);
    expect(b.use(late[0]!.id).find((e) => e.e === 'nope')).toMatchObject({ x: { why: 'closed' } });
    toHalf(b);
    expect(orders(b).some((o) => late.some((s) => s.id === o.at))).toBe(false);
    expect(names(b.run(1))).toContain('half');
    expect(wire(b, late[0]!.id).off).toBeUndefined();
  });

  it('自助餐換菜：剩的撤掉、等的客人改點新菜並重算耐心；存檔再載入一樣', () => {
    const b = new Bench(level('lunch-to-dinner'), 4);
    const tray = b.id('serve', 'plain-rice');
    toHalf(b);
    const waiting = orders(b).filter((o) => o.r === 'plain-rice').length;
    b.game.kitchen.at(tray).n = waiting > 0 ? 0 : 2;
    b.run(1);
    expect(orders(b).some((o) => o.r === 'plain-rice')).toBe(false);
    expect(wire(b, tray)).toEqual({ r: 'mushroom-stir' });
    const again = Game.load(b.game.level, JSON.parse(JSON.stringify(b.game.save())));
    expect(again.entities()).toEqual(b.game.entities());
    // 新菜收、舊菜不收
    give(b, { t: 'pot', c: ['rice'], b: RULES.cookTicks, s: 3 });
    expect(names(b.use(tray))).toContain('nope');
    give(b, { t: 'pan', c: ['mushroom+'], b: RULES.cookTicks, s: 3 });
    expect(names(b.use(tray)).some((e) => e === 'serve' || e === 'stock')).toBe(true);
  });

  it('半場後出的單才是新主打，門檻用換菜後的價錢算', () => {
    const b = new Bench(level('new-window'), 2);
    expect(planLevel(level('new-window'), 2).orders[0]).toMatchObject({
      r: 'burger-set',
      late: { r: 'chicken-set' },
    });
    const before: string[] = [];
    const at = (b.wire.g as unknown as { half: number }).half;
    while (b.game.tick < at)
      before.push(...b.run(1).flatMap((e) => (e.e === 'order' ? [(e.x as { r: string }).r] : [])));
    const after: string[] = [];
    while (!b.game.over)
      after.push(...b.run(1).flatMap((e) => (e.e === 'order' ? [(e.x as { r: string }).r] : [])));
    expect(before).not.toContain('chicken-set');
    expect(after).toContain('chicken-set');
    expect(after).not.toContain('burger-set');
  });
});

describe('窗口與尖峰', () => {
  it('內用和外帶要送對窗口', () => {
    const b = new Bench(level('eat-in-take-out'), 4);
    const out = orders(b).find((o) => b.game.map.byId.get(o.at!)!.tag === 'out')!;
    const inside = b.game.map.stations.find((s) => s.tag === 'in')!.id;
    expect(out).toBeTruthy();
    const parts = {
      'burger-set': ['bread', 'fry(potato+)', 'pan(patty)', 'soda'],
      'sandwich-set': ['bread', 'cheese', 'lettuce+', 'soda'],
    };
    const same = orders(b).filter((o) => o.r === out.r && o.at === inside).length;
    give(b, plate(...parts[out.r as keyof typeof parts]));
    expect(names(b.use(same > 0 ? out.at! : inside))).toContain(same > 0 ? 'serve' : 'nope');
  });

  it('客人一批一批來，但平均速度和不分批時差不多', () => {
    const l = level('tour-bus');
    const { orders: plan, planned } = planLevel(l, 2);
    const flat = planLevel({ ...l, burst: 1 }, 2);
    expect(Math.abs(planned - flat.planned)).toBeLessThanOrEqual(3);
    const later = plan.slice(2, 2 + 9).map((o) => o.at);
    expect(new Set(later).size).toBe(3);
    expect((later[3]! - later[0]!) / 20).toBeCloseTo(orderInterval(l, 2) * 3, 0);
  });
});

describe('人被移出房間', () => {
  it('沒有空檯面時，鍋子回到爐子、盤子送回回收處，不會從廚房消失', () => {
    for (const held of ['pan', 'plate'] as const) {
      const b = new Bench(level('combo-meal'), 2);
      for (const s of b.game.map.stations) {
        if (s.kind === 'counter') b.game.kitchen.at(s.id).i = { t: 'food', p: 'bread' };
      }
      const stove = b.game.kitchen.at(b.id('stove', 'pan'));
      const rack = b.game.kitchen.at(b.id('plates'));
      if (held === 'pan') {
        give(b, stove.i);
        stove.i = null;
      } else {
        rack.n--;
        give(b, plate());
      }
      const total = rack.n;
      b.game.removeChef(0);
      b.run(RULES.plateReturnTicks + 1);
      if (held === 'pan') expect(stove.i).toMatchObject({ t: 'pan' });
      else expect(b.game.kitchen.firstOf('return')!.n + rack.n).toBe(total + 1);
    }
  });
});
