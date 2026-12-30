import { describe, expect, it } from 'vitest';
import { cellOf } from '../../src/shared/grid.ts';
import { levelById } from '../../src/shared/levels/index.ts';
import type { LevelDef } from '../../src/shared/levels/types.ts';
import { RULES } from '../../src/shared/sim/rules.ts';
import { Bench } from '../helpers/kitchen.ts';

const why = (events: { e: string; x?: unknown }[]) =>
  events.filter((e) => e.e === 'nope').map((e) => (e.x as { why: string }).why);

/** 測試用小廚房：湯、炒青菜、要洗盤、會著火，送到出餐口 */
const FULL: LevelDef = {
  ...levelById('1-2')!,
  id: 'test-full',
  stock: undefined,
  map: ['#1=2=SKM#', '=.......C', '=.......C', 'P.......W', '=.......=', '#=T=D=P=#'],
  crates: { '1': 'tomato', '2': 'greens' },
  spawns: [
    [2, 2],
    [6, 2],
    [2, 4],
    [6, 4],
  ],
  cycle: [['tomato-soup'], ['stir-fried-greens']],
  work: { 'tomato-soup': 16, 'stir-fried-greens': 16 },
  wash: true,
  fire: true,
};
const SOUP: LevelDef = { ...FULL, cycle: [['tomato-soup']], work: { 'tomato-soup': 16 } };

function cutTomato(b: Bench, seat = 0): void {
  b.use(b.id('box', 'tomato'), seat);
  b.use(b.id('board'), seat);
  b.use(b.id('board'), seat);
}

/** 開始煮一份番茄，回傳爐子 id */
function cookTomato(b: Bench): string {
  cutTomato(b);
  const stove = b.id('stove', 'boil');
  b.use(stove);
  return stove;
}

function serveSoup(b: Bench) {
  const stove = cookTomato(b);
  b.use(b.id('plates'));
  b.run(RULES.cookTicks);
  b.use(stove);
  return b.use(b.id('serve'));
}

describe('拿放切煮（BENCHMARK §2.2）', () => {
  it('從食材箱做到出餐：切、煮、裝盤、收錢', () => {
    const b = new Bench(SOUP);
    b.use(b.id('box', 'tomato'));
    expect(b.hold()).toEqual({ t: 'food', p: 'tomato' });
    expect(b.use(b.id('board')).map((e) => e.e)).toContain('cut');
    b.use(b.id('board'));
    expect(b.hold()).toEqual({ t: 'food', p: 'tomato+' });
    const stove = b.id('stove', 'boil');
    expect(b.use(stove).map((e) => e.e)).toContain('cook');
    expect(b.hold()).toBeNull();
    b.use(b.id('plates'));
    b.run(RULES.cookTicks);
    b.use(stove);
    expect(b.hold()).toEqual({ t: 'plate', c: ['boil(tomato+)'] });
    expect(b.station(stove)).toEqual({});
    const sold = b.use(b.id('serve')).find((e) => e.e === 'serve')!;
    expect(sold.x).toMatchObject({ r: 'tomato-soup', pay: 20, tip: 10, mood: 'green', more: 0 });
    expect(b.game.score).toBe(30);
    expect(b.game.summary().lines).toEqual({ dishes: 20, tips: 10, left: 0, burnt: 0, late: 0 });
  });

  it('先盛到手上再去拿盤子也可以', () => {
    const b = new Bench(SOUP);
    const stove = cookTomato(b);
    b.run(RULES.cookTicks);
    b.use(stove);
    expect(b.hold()).toEqual({ t: 'food', p: 'boil(tomato+)' });
    b.use(b.id('plates'));
    expect(b.hold()).toEqual({ t: 'plate', c: ['boil(tomato+)'] });
  });

  it('沒切的番茄不能下鍋、不能進錯設備；同樣的東西可以放回箱子', () => {
    const b = new Bench(FULL);
    b.use(b.id('box', 'tomato'));
    expect(why(b.use(b.id('stove', 'boil')))).toEqual(['wrong']);
    expect(why(b.use(b.id('box', 'greens')))).toEqual(['wrong']);
    b.use(b.id('box', 'tomato'));
    expect(b.hold()).toBeNull();
    cutTomato(b);
    expect(why(b.use(b.id('stove', 'stirfry')))).toEqual(['wrong']);
  });

  it('還在煮的時候去盛：說還沒好', () => {
    const b = new Bench(SOUP);
    const stove = cookTomato(b);
    expect(why(b.use(stove))).toEqual(['busy']);
    expect(b.station(stove).cook).toMatchObject({ p: 'tomato+', s: 1 });
  });

  it('切到一半走開會保留進度，回來接著切', () => {
    const b = new Bench(FULL);
    b.use(b.id('box', 'tomato'));
    const board = b.id('board');
    b.game.interact(0, board, b.game.tick);
    while (!b.game.chefs.get(0)!.job) b.run(1);
    const part = Math.floor(RULES.cutTicks / 2);
    b.run(part);
    b.game.move(0, cellOf(b.game.map.grid, 3, 4), b.game.tick);
    b.run(100);
    const half = b.game.kitchen.at(board).w!;
    expect(half.k).toBeUndefined();
    expect(half.d).toBeGreaterThanOrEqual(part - 1);
    expect(half.d).toBeLessThan(RULES.cutTicks);
    b.use(board);
    expect(b.item(board)).toEqual({ t: 'food', p: 'tomato+' });
  });

  it('送錯菜不扣分，菜還在手上', () => {
    const b = new Bench(SOUP);
    b.game.score = 50;
    b.give({ t: 'plate', c: [] });
    expect(why(b.use(b.id('serve')))).toEqual(['order']);
    expect(b.hold()).toEqual({ t: 'plate', c: [] });
    expect(b.game.score).toBe(50);
  });

  it('髒盤子：出餐後過一下回到水槽，洗完又能用；乾淨的盤子全部拿完就說沒有了', () => {
    const b = new Bench(SOUP);
    const clean = () => b.station(b.id('plates')).n ?? 0;
    const total = clean();
    serveSoup(b);
    expect(clean()).toBe(total - 1);
    b.run(RULES.returnTicks);
    const sink = b.id('sink');
    expect(b.station(sink).d).toBe(1);
    b.use(sink);
    // 洗好的在手上，不會自己回到原盤子位（問題 41）；放回去是放在檯面上
    expect(b.hold()).toEqual({ t: 'plate', c: [] });
    expect(clean()).toBe(total - 1);
    b.use(b.id('plates'));
    expect(clean()).toBe(total - 1);
    expect(b.item(b.id('plates'))).toEqual({ t: 'plate', c: [] });
    b.use(b.id('plates'));
    expect(b.hold()).toEqual({ t: 'plate', c: [] });
    b.give(null);
    b.game.kitchen.clean = 0;
    expect(why(b.use(b.id('plates')))).toEqual(['none']);
  });

  it('不用洗的關卡：容器馬上回到架上', () => {
    const b = new Bench({ ...SOUP, wash: false });
    const total = b.game.kitchen.clean;
    serveSoup(b);
    expect(b.game.kitchen.clean).toBe(total);
  });

  it('用過的盤子會疊在一起，一次拿去洗', () => {
    const b = new Bench(SOUP);
    const spot = b.id('counter');
    for (let i = 0; i < 2; i++) {
      b.give({ t: 'plate', c: [], d: 1 });
      b.use(spot);
    }
    b.use(spot);
    expect(b.hold()).toEqual({ t: 'plate', c: [], d: 2 });
    // 髒盤也可以暫放在原盤子位，再拿起來去洗
    b.use(b.id('plates'));
    expect(b.item(b.id('plates'))).toEqual({ t: 'plate', c: [], d: 2 });
    b.use(b.id('plates'));
    expect(b.hold()).toEqual({ t: 'plate', c: [], d: 2 });
    const before = b.game.kitchen.clean;
    b.use(b.id('sink'));
    expect(b.game.kitchen.clean).toBe(before);
    expect(b.hold()).toEqual({ t: 'plate', c: [], n: 2 });
    b.use(b.id('plates'));
    expect(b.game.kitchen.clean).toBe(before);
    expect(b.item(b.id('plates'))).toEqual({ t: 'plate', c: [], n: 2 });
  });

  it('兩個人同時搶同一樣東西：一個拿到，另一個收到「被拿走了」', () => {
    const b = new Bench(FULL, 2);
    const spot = b.id('counter', undefined, 1);
    b.give({ t: 'food', p: 'tomato' });
    b.use(spot);
    b.game.interact(0, spot, b.game.tick);
    b.game.interact(1, spot, b.game.tick);
    const events = b.run(200);
    expect(events.filter((e) => e.e === 'take')).toHaveLength(1);
    expect(why(events)).toEqual(['taken']);
  });

  it('一鍋兩份：盛走第一份就關火，剩下的不會燒焦', () => {
    const b = new Bench(levelById('3-1')!);
    const pan = b.id('stove', 'stirfry');
    b.give({ t: 'food', p: 'cabbage+' });
    b.use(pan);
    expect(b.station(pan).cook?.s).toBe(2);
    b.run(RULES.cookTicks);
    b.use(pan);
    expect(b.station(pan).cook).toEqual({ p: 'cabbage+', s: 1 });
    b.run(RULES.burnTicks * 3);
    expect(b.events.some((e) => e.e === 'burnt')).toBe(false);
  });

  it('飲料機倒好就停，放再久也不會壞，拿了直接出餐', () => {
    // 所有正式 2-x 已改為即時 dispenser；以合成地圖保留 stove pour 規則測試
    const base = levelById('2-3')!;
    const b = new Bench({
      ...base,
      dispensers: undefined,
      service: 'counter',
      map: ['##E##', 'M...P', '#####'],
      spawns: [
        [1, 1],
        [2, 1],
        [3, 1],
        [2, 1],
      ],
      cycle: [['milk-tea']],
      work: { 'milk-tea': 15 },
    });
    const machine = b.id('stove', 'pour');
    b.give({ t: 'food', p: 'cup' });
    b.use(machine);
    b.run(1500);
    expect(b.events.some((e) => e.e === 'warn' || e.e === 'burnt')).toBe(false);
    b.use(machine);
    expect(b.use(b.id('serve')).map((e) => e.e)).toContain('serve');
  });
});

describe('爐火', () => {
  const cooking = () => {
    const b = new Bench(SOUP);
    return { b, stove: cookTomato(b) };
  };

  it('煮好 → 警告 → 燒焦 → 著火，時間照設定；燒焦當下扣 5', () => {
    const { b, stove } = cooking();
    b.game.score = 100;
    const start = b.station(stove).cook!.k!;
    let after = 0;
    for (let i = 0; i < RULES.cookTicks + RULES.burnTicks + RULES.fireTicks + 5; i++) {
      if (b.run(1).some((e) => e.e === 'burnt')) after = b.game.score;
    }
    const at = (e: string) => b.events.find((x) => x.e === e)!.k - start;
    expect(at('cooked')).toBe(RULES.cookTicks);
    expect(at('warn')).toBe(RULES.cookTicks + RULES.warnTicks);
    expect(at('burnt')).toBe(RULES.cookTicks + RULES.burnTicks);
    expect(at('fire')).toBe(RULES.cookTicks + RULES.burnTicks + RULES.fireTicks);
    expect(after).toBe(100 - RULES.burntPenalty);
  });

  it('燒焦的拿起來是焦的，只能丟掉；爐子馬上可以再用', () => {
    const { b, stove } = cooking();
    b.run(RULES.cookTicks + RULES.burnTicks + 1);
    b.use(stove);
    expect(b.hold()).toEqual({ t: 'food', p: 'burnt' });
    expect(b.station(stove)).toEqual({});
    expect(why(b.use(b.id('serve')))).toEqual(['order']);
    b.use(b.id('trash'));
    expect(b.hold()).toBeNull();
  });

  it('著火要先滅火，手上拿著東西也能滅；滅完爐子是空的', () => {
    const { b, stove } = cooking();
    b.run(RULES.cookTicks + RULES.burnTicks + RULES.fireTicks + 5);
    expect(b.station(stove).fire).toBe(1);
    b.give({ t: 'food', p: 'tomato' });
    expect(b.use(stove).map((e) => e.e)).toContain('out');
    expect(b.station(stove)).toEqual({});
    expect(b.hold()).toEqual({ t: 'food', p: 'tomato' });
  });

  it('沒有火災的關卡燒焦後不會著火', () => {
    const b = new Bench({ ...SOUP, fire: false });
    cookTomato(b);
    b.run(2000);
    expect(b.events.some((e) => e.e === 'burnt')).toBe(true);
    expect(b.events.some((e) => e.e === 'fire')).toBe(false);
  });

  it('同一個失誤只扣一次：燒焦扣過了，等它的客人離開不再扣，下一位離開才扣', () => {
    const { b } = cooking();
    b.game.score = 100;
    b.run(3000);
    const left = b.events.filter((e) => e.e === 'miss').map((e) => (e.x as { pay: number }).pay);
    expect(left[0]).toBe(RULES.burntPenalty - RULES.maxPenaltyPerMistake || 0);
    expect(left.slice(1).every((p) => p === -RULES.leavePenalty)).toBe(true);
  });
});

describe('分數與計時', () => {
  it('總分不低於 0，結算逐行加起來等於總分', () => {
    const b = new Bench(SOUP);
    b.game.score = 7;
    b.run(6000);
    expect(b.game.over).toBe(true);
    expect(b.game.score).toBe(0);
    expect(b.game.summary().lines.left).toBe(7);
  });

  it('教學關也是開工就倒數，客人照樣會等不及', () => {
    const b = new Bench({ ...SOUP, teach: true });
    b.run(20);
    expect(b.board.end).toBe(b.board.len);
    expect(b.orders.every((o) => o.d! > b.game.tick)).toBe(true);
    const plain = new Bench({ ...SOUP, teach: false });
    plain.run(20);
    expect(b.game.entities()).toEqual(plain.game.entities());
  });

  it('場上訂單太少滿一段時間，下一張提早來', () => {
    const b = new Bench({ ...SOUP, work: { 'tomato-soup': 60 } });
    b.run(1);
    serveSoup(b);
    const sold = b.events.filter((e) => e.e === 'serve').at(-1)!.k;
    b.run(RULES.refillTicks + 2);
    expect(b.orders.length).toBeGreaterThan(0);
    const next = b.events.find((e) => e.e === 'order' && e.k >= sold);
    if (next) expect(next.k - sold).toBeLessThanOrEqual(RULES.refillTicks + 1);
  });
});

describe('隊友斷線（BENCHMARK §5.3、NETWORK §8）', () => {
  it('不到 10 秒當作沒發生', () => {
    const b = new Bench(FULL, 2);
    const { marks } = b.board;
    b.game.halt(1);
    b.run(RULES.compensateTicks - 2);
    b.game.resume(1);
    b.run(400);
    expect(b.board.marks).toEqual(marks);
    expect(b.board.easy).toBeUndefined();
  });

  it('超過 10 秒門檻慢慢下降；回來後停止，不加回去', () => {
    const b = new Bench(FULL, 2);
    const before = b.board.marks[2];
    b.game.halt(1);
    b.run(RULES.compensateTicks + 1200);
    expect(b.board.easy).toBe(1);
    const lowered = b.board.marks[2];
    expect(lowered).toBeLessThan(before);
    b.game.resume(1);
    b.run(400);
    expect(b.board.easy).toBeUndefined();
    expect(b.board.marks[2]).toBe(lowered);
  });

  it('從頭斷到尾，門檻也不會低於少一個人的程度', () => {
    const solo = new Bench(FULL, 1).board.marks;
    const b = new Bench(FULL, 2);
    const before = b.board.marks[2];
    b.game.halt(1);
    b.run(6000);
    expect(b.game.marks[2]).toBeLessThan(before);
    for (let i = 0; i < 3; i++) expect(b.game.marks[i]).toBeGreaterThanOrEqual(solo[i]!);
  });

  it('多出來的客人先離開，不扣分', () => {
    const b = new Bench({ ...SOUP, work: { 'tomato-soup': 40 } }, 4);
    b.game.score = 100;
    while (b.orders.length <= RULES.limit(1)) b.run(1);
    for (const seat of [1, 2, 3]) b.game.halt(seat);
    b.run(RULES.compensateTicks + 2);
    expect(b.orders.length).toBeLessThanOrEqual(RULES.limit(1));
    expect(b.events.some((e) => e.e === 'leave')).toBe(true);
    expect(b.game.score).toBe(100);
  });

  it('手上的東西 10 秒後放到檯面', () => {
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

  it('人被移出房間、又沒有檯面可放：盤子回到架上，不會從廚房消失', () => {
    const b = new Bench(FULL, 2);
    for (const s of b.game.map.stations) {
      if (s.kind === 'counter') b.game.kitchen.at(s.id).i = { t: 'food', p: 'tomato' };
    }
    const total = b.game.kitchen.clean;
    b.use(b.id('plates'));
    b.game.removeChef(0);
    expect(b.game.kitchen.clean).toBe(total);
  });
});

describe('輸送帶', () => {
  it('東西送到底，末端滿了就排隊，不會疊在一起或消失', () => {
    const b = new Bench({
      ...SOUP,
      map: ['#1=2=SKM#', '=.......C', '>.......C', '^.......W', '^.......=', '#=T=D=P=#'],
    });
    const belts = b.game.map.stations.filter((s) => s.kind === 'belt');
    const start = belts.at(-1)!.id;
    for (let i = 0; i < 3; i++) {
      b.give({ t: 'food', p: 'tomato' });
      b.use(start);
      b.run(RULES.beltTicks);
    }
    b.run(RULES.beltTicks * 8);
    expect(belts.map((s) => (b.item(s.id) ? 1 : 0)).join('')).toBe('111');
  });
});
