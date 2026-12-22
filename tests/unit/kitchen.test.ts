import { describe, expect, it } from 'vitest';
import { cellOf } from '../../src/shared/grid.ts';
import { CAMPAIGN } from '../../src/shared/levels/campaign.ts';
import type { LevelDef } from '../../src/shared/levels/types.ts';
import { RULES } from '../../src/shared/sim/rules.ts';
import { Bench } from '../helpers/kitchen.ts';

const level = (id: string): LevelDef => CAMPAIGN.find((l) => l.id === id)!;
const why = (events: { e: string; x?: unknown }[]) =>
  events.filter((e) => e.e === 'nope').map((e) => (e.x as { why: string }).why);

/** 一張單人用的完整廚房：湯、沙拉、要洗盤、會著火 */
const FULL: LevelDef = {
  ...level('mind-the-fire'),
  id: 'test-full',
  menu: [
    { r: 'tomato-soup', w: 20 },
    { r: 'garden-salad', w: 20 },
  ],
};

function cutTomato(b: Bench, seat = 0): void {
  b.use(b.id('box', 'tomato'), seat);
  b.use(b.id('board'), seat);
  b.use(b.id('board'), seat);
}

describe('拿放切煮（BENCHMARK §2.2）', () => {
  it('從食材箱做到出餐：切、煮、裝盤、收錢', () => {
    const b = new Bench({ ...FULL, tier: 'intro' });
    b.use(b.id('box', 'tomato'));
    expect(b.hold()).toEqual({ t: 'food', p: 'tomato' });
    const cut = b.use(b.id('board'));
    expect(cut.map((e) => e.e)).toContain('cut');
    b.use(b.id('board'));
    expect(b.hold()).toEqual({ t: 'food', p: 'tomato+' });
    b.use(b.id('stove'));
    expect(b.hold()).toBeNull();
    b.use(b.id('plates'));
    b.run(RULES.cookTicks);
    b.use(b.id('stove'));
    expect(b.hold()).toEqual({ t: 'plate', c: ['pot(tomato+)'] });
    expect(b.item(b.id('stove'))).toEqual({ t: 'pot', c: [], b: 0 });
    const sold = b.use(b.id('serve')).find((e) => e.e === 'serve')!;
    expect(sold.x).toMatchObject({ r: 'tomato-soup', pay: 20, tip: 10, mood: 'green' });
    expect(b.game.score).toBe(30);
    expect(b.game.summary().lines).toEqual({ dishes: 20, tips: 10, left: 0, burnt: 0 });
  });

  it('沒切的番茄不能下鍋；同樣的東西可以放回箱子', () => {
    const b = new Bench(FULL);
    b.use(b.id('box', 'tomato'));
    expect(why(b.use(b.id('stove')))).toEqual(['wrong']);
    expect(why(b.use(b.id('box', 'lettuce')))).toEqual(['wrong']);
    b.use(b.id('box', 'tomato'));
    expect(b.hold()).toBeNull();
  });

  it('切到一半走開會保留進度，回來接著切', () => {
    const b = new Bench(FULL);
    b.use(b.id('box', 'tomato'));
    const board = b.id('board');
    b.game.interact(0, board, b.game.tick);
    while (!b.game.chefs.get(0)!.job) b.run(1);
    b.run(30);
    const [spawnX, spawnY] = [3, 5];
    b.game.move(0, cellOf(b.game.map.grid, spawnX, spawnY), b.game.tick);
    b.run(100);
    const half = b.game.kitchen.at(board).w!;
    expect(half.k).toBeUndefined();
    expect(half.d).toBeGreaterThanOrEqual(29);
    expect(half.d).toBeLessThan(RULES.cutTicks);
    const before = b.game.tick;
    b.use(board);
    expect(b.item(board)).toEqual({ t: 'food', p: 'tomato+' });
    expect(b.game.tick - before).toBeLessThan(RULES.cutTicks + 40);
  });

  it('送錯菜不扣分，菜還在手上', () => {
    const b = new Bench({
      ...FULL,
      menu: [
        { r: 'tomato-soup', w: 20 },
        { r: 'garden-salad', w: 20, share: 0.0001 },
      ],
    });
    b.game.score = 50;
    b.use(b.id('plates'));
    expect(why(b.use(b.id('serve')))).toEqual(['order']);
    expect(b.hold()?.t).toBe('plate');
    expect(b.game.score).toBe(50);
  });

  it('髒盤子：出餐後回到回收台，洗完回架上', () => {
    const b = new Bench(FULL);
    const rack = () => b.game.kitchen.at(b.id('plates')).n;
    const total = rack();
    cutTomato(b);
    b.use(b.id('stove'));
    b.use(b.id('plates'));
    b.run(RULES.cookTicks);
    b.use(b.id('stove'));
    b.use(b.id('serve'));
    expect(rack()).toBe(total - 1);
    b.run(RULES.plateReturnTicks);
    expect(b.game.kitchen.at(b.id('return')).n).toBe(1);
    b.use(b.id('return'));
    expect(b.hold()).toEqual({ t: 'plate', d: 1, c: [] });
    expect(why(b.use(b.id('plates')))).toEqual(['wrong']);
    b.use(b.id('sink'));
    expect(rack()).toBe(total);
  });

  it('兩個人同時搶同一樣東西：一個拿到，另一個收到「被拿走了」', () => {
    const b = new Bench(FULL, 2);
    const spot = b.id('counter', undefined, 1);
    b.use(b.id('box', 'tomato'));
    b.use(spot);
    b.game.interact(0, spot, b.game.tick);
    b.game.interact(1, spot, b.game.tick);
    const events = b.run(200);
    expect(events.filter((e) => e.e === 'take')).toHaveLength(1);
    expect(why(events)).toEqual(['taken']);
  });
});

describe('爐火', () => {
  const cooking = () => {
    const b = new Bench(FULL);
    cutTomato(b);
    const stove = b.id('stove');
    b.use(stove);
    return { b, stove };
  };

  it('煮好 → 警告 → 燒焦 → 著火，時間照設定；燒焦當下扣 5', () => {
    const { b, stove } = cooking();
    b.game.score = 100;
    const start = (b.item(stove) as { k: number }).k;
    b.run(RULES.cookTicks + RULES.burnTicks + RULES.fireTicks + 5);
    const at = (e: string) => b.events.find((x) => x.e === e)!.k - start;
    expect(at('cooked')).toBe(RULES.cookTicks);
    expect(at('warn')).toBe(RULES.cookTicks + RULES.warnTicks);
    expect(at('burnt')).toBe(RULES.cookTicks + RULES.burnTicks);
    expect(at('fire')).toBe(RULES.cookTicks + RULES.burnTicks + RULES.fireTicks);
    expect(b.game.score).toBe(95);
  });

  it('著火要先滅火，燒焦的鍋子要拿去倒掉', () => {
    const { b, stove } = cooking();
    b.run(RULES.cookTicks + RULES.burnTicks + RULES.fireTicks + 5);
    expect(b.use(stove).map((e) => e.e)).toContain('out');
    b.use(stove);
    expect(b.hold()).toMatchObject({ t: 'pot', c: ['tomato+'] });
    b.use(b.id('trash'));
    expect(b.hold()).toEqual({ t: 'pot', c: [], b: 0 });
    b.use(stove);
    expect(b.item(stove)).toEqual({ t: 'pot', c: [], b: 0 });
  });

  it('沒有火災的關卡燒焦後不會著火', () => {
    const b = new Bench({ ...FULL, fire: false });
    cutTomato(b);
    b.use(b.id('stove'));
    b.run(2000);
    expect(b.events.some((e) => e.e === 'fire')).toBe(false);
  });

  it('同一個失誤最多扣 10：燒焦扣 5，等它的客人離開再扣 5，下一位離開扣 10', () => {
    const { b } = cooking();
    b.game.score = 100;
    b.run(4000);
    const left = b.events.filter((e) => e.e === 'miss').map((e) => e.x as { r: string; pay: number });
    const soups = left.filter((x) => x.r === 'tomato-soup').map((x) => x.pay);
    expect(soups[0]).toBe(-5);
    expect(soups.slice(1).every((p) => p === -10)).toBe(true);
  });
});

describe('分數與計時', () => {
  it('總分不低於 0，結算逐行加起來等於總分', () => {
    const b = new Bench(FULL);
    b.game.score = 7;
    b.run(6000);
    expect(b.game.over).toBe(true);
    expect(b.game.score).toBe(0);
    expect(b.game.summary().lines.left).toBe(7);
  });

  it('教學關送出第一道菜才開始計時，在那之前客人不會不耐煩', () => {
    const b = new Bench(level('first-soup'));
    b.run(400);
    expect(b.wire.g.end).toBeNull();
    expect(b.orders).toHaveLength(1);
    cutTomato(b);
    b.use(b.id('stove'));
    b.use(b.id('plates'));
    b.run(RULES.cookTicks);
    b.use(b.id('stove'));
    b.use(b.id('serve'));
    expect(b.wire.g.end).toBeGreaterThan(b.game.tick);
    expect(b.game.score).toBe(30);
  });

  it('教學關太久沒送出第一道菜，也會開始計時', () => {
    const b = new Bench(level('first-soup'));
    b.run(RULES.teachStartTicks + 1);
    expect(b.wire.g.end).toBeGreaterThan(b.game.tick);
    expect(b.orders[0]!.d).toBeGreaterThan(b.game.tick);
  });

  it('時間到還沒過期的訂單不扣分', () => {
    const b = new Bench({ ...FULL, seconds: 60, menu: [{ r: 'tomato-soup', w: 30 }] });
    b.game.score = 100;
    b.run(1200);
    expect(b.game.over).toBe(true);
    expect(b.game.score).toBe(100);
  });

  it('場上訂單太少滿 3 秒，下一張提早來', () => {
    const b = new Bench(FULL);
    b.run(20);
    expect(b.orders).toHaveLength(1);
    cutTomato(b);
    b.use(b.id('stove'));
    b.use(b.id('plates'));
    b.run(RULES.cookTicks);
    b.use(b.id('stove'));
    b.use(b.id('serve'));
    const sold = b.events.filter((e) => e.e === 'serve').at(-1)!.k;
    if (b.orders.length === 0) {
      b.run(RULES.refillTicks + 1);
      expect(b.orders.length).toBeGreaterThan(0);
    }
    const next = b.events.filter((e) => e.e === 'order' && e.k >= sold)[0];
    if (next) expect(next.k - sold).toBeLessThanOrEqual(RULES.refillTicks + 1);
  });
});

describe('隊友斷線（BENCHMARK §5.3、NETWORK §8）', () => {
  it('不到 10 秒當作沒發生', () => {
    const b = new Bench(FULL, 2);
    const marks = b.wire.g.marks;
    b.game.halt(1);
    b.run(RULES.compensateTicks - 2);
    b.game.resume(1);
    b.run(400);
    expect(b.wire.g.marks).toEqual(marks);
    expect(b.wire.g.easy).toBeUndefined();
  });

  it('超過 10 秒門檻慢慢下降；回來後停止，不加回去', () => {
    const b = new Bench(FULL, 2);
    const before = b.wire.g.marks[2]!;
    b.game.halt(1);
    b.run(RULES.compensateTicks + 1200);
    expect(b.wire.g.easy).toBe(1);
    const lowered = b.wire.g.marks[2]!;
    expect(lowered).toBeLessThan(before);
    b.game.resume(1);
    b.run(400);
    expect(b.wire.g.easy).toBeUndefined();
    expect(b.wire.g.marks[2]).toBe(lowered);
  });

  it('從頭斷到尾，門檻也不會低於少一個人的程度', () => {
    const b = new Bench({ ...FULL, seconds: 240 }, 2);
    const full = b.game.plan.max;
    b.game.halt(1);
    b.run(6000);
    const ratio = b.game.marks[2] / (RULES.starRatio(FULL.tier, 2)[2]! * full);
    expect(ratio).toBeGreaterThan(RULES.power(1) / RULES.power(2) - 0.02);
  });

  it('多出來的客人先離開，不扣分', () => {
    const b = new Bench({ ...FULL, menu: [{ r: 'tomato-soup', w: 44 }] }, 4);
    b.game.score = 100;
    b.run(700);
    expect(b.orders.length).toBeGreaterThan(RULES.limit(1));
    for (const seat of [1, 2, 3]) b.game.halt(seat);
    b.run(RULES.compensateTicks + 2);
    expect(b.orders.length).toBeLessThanOrEqual(RULES.limit(1));
    expect(b.events.some((e) => e.e === 'leave')).toBe(true);
    expect(b.game.score).toBe(100);
  });

  it('手上的東西 10 秒後放到檯面，切到一半的進度保留給隊友', () => {
    const b = new Bench(FULL, 2);
    b.use(b.id('box', 'tomato'), 1);
    b.game.halt(1);
    b.run(RULES.dropHeldTicks - 1);
    expect(b.hold(1)).not.toBeNull();
    b.run(2);
    expect(b.hold(1)).toBeNull();
    const dropped = [...b.game.kitchen.state.values()].filter((s) => s.i?.t === 'food');
    expect(dropped).toHaveLength(1);
  });
});

describe('會動的廚房', () => {
  it('兩邊都有人時小門關著；一邊的人都離線夠久就打開', () => {
    const b = new Bench(level('over-the-wall'), 2);
    const door = () => (b.wire as unknown as { m: { door: number } }).m.door;
    expect(door()).toBe(0);
    b.game.halt(1);
    b.run(RULES.dropHeldTicks + 1);
    expect(door()).toBe(1);
    expect(new Bench(level('over-the-wall'), 1).game.entities()).toMatchObject({ m: { door: 1 } });
  });

  it('輸送帶把東西送到底，末端滿了就排隊，不會疊在一起或消失', () => {
    const b = new Bench(level('belt-express'));
    const belts = b.game.map.stations.filter((s) => s.kind === 'belt');
    for (let i = 0; i < 4; i++) {
      b.use(b.id('box', 'fish'));
      b.use(belts[0]!.id);
      b.run(RULES.beltTicks);
    }
    b.run(RULES.beltTicks * 12);
    const load = belts.map((s) => (b.item(s.id) ? 1 : 0)).join('');
    expect(load).toBe('00000111');
    const everywhere = [...b.game.kitchen.state.values()].filter((s) => s.i?.t === 'food').length;
    expect(everywhere).toBe(4);
  });
});
