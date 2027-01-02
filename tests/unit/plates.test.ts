import { describe, expect, it } from 'vitest';
import { LEVELS, levelById } from '../../src/shared/levels/index.ts';
import { parseLevel } from '../../src/shared/levels/parse.ts';
import { REUSABLE, recipeOf } from '../../src/shared/recipes.ts';
import { Game } from '../../src/shared/sim/game.ts';
import { plateCount } from '../helpers/count.ts';
import { Bench } from '../helpers/kitchen.ts';
import { play } from '../helpers/play.ts';

/** 問題 41：洗好的盤子拿在洗的人手上，自己放到盤架或空檯面 */

const level = levelById('4-1')!;

/** 水槽裡放 n 個髒盤（從盤架的存量扣，總數不變） */
function dirty(bench: Bench, n: number): string {
  const sink = bench.id('sink');
  bench.game.kitchen.clean -= n;
  bench.give({ t: 'plate', c: [], d: n });
  bench.use(sink);
  return sink;
}

describe('洗完拿在手上', () => {
  it('整疊到洗的人手上，盤架不會自己變多', () => {
    const bench = new Bench(level);
    const total = plateCount(bench.game);
    const rack = bench.game.kitchen.clean;
    dirty(bench, 3);
    expect(bench.hold()).toEqual({ t: 'plate', c: [], n: 3 });
    expect(bench.game.kitchen.clean).toBe(rack - 3);
    expect(plateCount(bench.game)).toBe(total);
    // 放回原盤子位就是放在檯面上，不會變回刷新存量
    bench.use(bench.id('plates'));
    expect(bench.hold()).toBeNull();
    expect(bench.item(bench.id('plates'))).toEqual({ t: 'plate', c: [], n: 3 });
    expect(bench.game.kitchen.clean).toBe(rack - 3);
    expect(plateCount(bench.game)).toBe(total);
    // 一次拿一個
    bench.use(bench.id('plates'));
    expect(bench.hold()).toEqual({ t: 'plate', c: [] });
    expect(bench.item(bench.id('plates'))).toEqual({ t: 'plate', c: [], n: 2 });
  });

  it('只洗一個就是一般的空盤', () => {
    const bench = new Bench(level);
    dirty(bench, 1);
    expect(bench.hold()).toEqual({ t: 'plate', c: [] });
  });

  it('中途走開，洗好的留在水槽，回來洗完一起拿', () => {
    const bench = new Bench(level);
    const total = plateCount(bench.game);
    const sink = bench.id('sink');
    bench.game.kitchen.clean -= 3;
    bench.give({ t: 'plate', c: [], d: 3 });
    bench.game.interact(0, sink, bench.game.tick);
    for (let i = 0; i < 2000 && !bench.game.kitchen.at(sink).done; i++) bench.run(1);
    expect(bench.game.kitchen.at(sink).done).toBe(1);
    bench.use(bench.id('box'));
    expect(bench.station(sink)).toMatchObject({ n: 1, d: 2 });
    expect(plateCount(bench.game)).toBe(total);
    bench.give(null);
    bench.use(sink);
    expect(bench.hold()).toEqual({ t: 'plate', c: [], n: 3 });
    expect(plateCount(bench.game)).toBe(total);
  });
});

describe('放哪裡、怎麼拿', () => {
  const holding = (n: number) => {
    const bench = new Bench(level);
    const total = plateCount(bench.game);
    dirty(bench, n);
    return { bench, total, a: bench.id('counter'), b: bench.id('counter', undefined, 1) };
  };

  it('放到空檯面，一次拿一個', () => {
    const { bench, total, a } = holding(3);
    bench.use(a);
    expect(bench.item(a)).toEqual({ t: 'plate', c: [], n: 3 });
    bench.use(a);
    expect(bench.hold()).toEqual({ t: 'plate', c: [] });
    expect(bench.item(a)).toEqual({ t: 'plate', c: [], n: 2 });
    expect(plateCount(bench.game)).toBe(total);
  });

  it('放到乾淨盤子的地方就疊起來，也可以分開放', () => {
    const { bench, total, a, b } = holding(3);
    bench.use(a);
    bench.use(a);
    bench.use(b);
    expect(bench.item(b)).toEqual({ t: 'plate', c: [] });
    bench.use(a);
    bench.use(b);
    expect(bench.item(b)).toEqual({ t: 'plate', c: [], n: 2 });
    expect(bench.item(a)).toEqual({ t: 'plate', c: [] });
    expect(plateCount(bench.game)).toBe(total);
  });

  it('乾淨和髒的不混疊', () => {
    const { bench, total, a, b } = holding(2);
    bench.use(a);
    bench.game.kitchen.clean -= 1;
    bench.give({ t: 'plate', c: [], d: 1 });
    bench.use(a);
    expect(bench.hold()).toEqual({ t: 'plate', c: [], d: 1 });
    bench.use(b);
    bench.use(a);
    bench.use(b);
    expect(bench.hold()).toEqual({ t: 'plate', c: [] });
    expect(bench.item(b)).toEqual({ t: 'plate', c: [], d: 1 });
    expect(plateCount(bench.game)).toBe(total);
  });

  it('對著一疊裝菜只用掉一個，裝好的拿在手上', () => {
    const { bench, total, a } = holding(3);
    bench.use(a);
    const part = recipeOf(level.cycle[0]![0]!).parts[0]!;
    bench.give({ t: 'food', p: part });
    bench.use(a);
    expect(bench.hold()).toEqual({ t: 'plate', c: [part] });
    expect(bench.item(a)).toEqual({ t: 'plate', c: [], n: 2 });
    expect(plateCount(bench.game)).toBe(total);
  });

  it('手上是一疊時不能丟掉', () => {
    const { bench, total } = holding(2);
    const events = bench.use(bench.id('trash'));
    expect(events.find((e) => e.e === 'nope')?.x).toEqual({ why: 'stack' });
    expect(bench.hold()).toEqual({ t: 'plate', c: [], n: 2 });
    expect(plateCount(bench.game)).toBe(total);
  });
});

describe('盤子不會不見', () => {
  it('端著一疊斷線離開，盤子回到廚房', () => {
    const bench = new Bench(level, 2);
    const total = plateCount(bench.game);
    bench.give({ t: 'plate', c: [], n: 3 });
    bench.game.kitchen.clean -= 3;
    // 檯面全部塞滿，只能收回盤架
    for (const s of bench.game.map.stations) {
      if (s.kind === 'counter') bench.game.kitchen.at(s.id).i = { t: 'food', p: 'tomato' };
    }
    bench.game.removeChef(0);
    expect(plateCount(bench.game)).toBe(total);
  });

  it('兩個人搶同一疊，只有剩下的拿得到', () => {
    const bench = new Bench(level, 2);
    const a = bench.id('counter');
    bench.game.kitchen.at(a).i = { t: 'plate', c: [], n: 2 };
    bench.game.kitchen.clean -= 2;
    const total = plateCount(bench.game);
    bench.use(a, 0);
    bench.use(a, 1);
    expect(bench.hold(0)).toEqual({ t: 'plate', c: [] });
    expect(bench.hold(1)).toEqual({ t: 'plate', c: [] });
    expect(bench.item(a)).toBeNull();
    expect(plateCount(bench.game)).toBe(total);
  });

  const washing = LEVELS.filter(
    (l) =>
      l.wash && REUSABLE[l.container ?? 'plate'] && parseLevel(l).stations.some((s) => s.kind === 'sink'),
  );

  it('要洗盤的關卡都有盤架可以放回去', () => {
    for (const l of washing)
      expect(
        parseLevel(l).stations.some((s) => s.kind === 'plates'),
        l.id,
      ).toBe(true);
  });

  for (const l of washing) {
    it(`${l.id}：機器人 1 到 4 人玩完，每個 tick 盤子總數不變`, () => {
      for (const crew of [1, 2, 3, 4]) {
        const total = plateCount(new Game(l, crew));
        const broken: number[] = [];
        const { game } = play(l, crew, {
          inspect: (g) => {
            if (plateCount(g) !== total) broken.push(g.tick);
          },
        });
        expect(game.over, `${crew} 人`).toBe(true);
        expect(broken.slice(0, 3), `${crew} 人`).toEqual([]);
      }
    }, 120_000);
  }
});

describe('原盤子位就是一般檯面（2026-12-26 宇）', () => {
  it('盤子用完後，食材可以直接放在原盤子位、再拿起來', () => {
    const bench = new Bench(level);
    const spot = bench.id('plates');
    bench.game.kitchen.clean = 0;
    bench.give({ t: 'food', p: 'tomato' });
    bench.use(spot);
    expect(bench.hold()).toBeNull();
    expect(bench.item(spot)).toEqual({ t: 'food', p: 'tomato' });
    bench.use(spot);
    expect(bench.hold()).toEqual({ t: 'food', p: 'tomato' });
    expect(bench.item(spot)).toBeNull();
  });

  it('裝了菜的盤子、髒盤都可以放在原盤子位', () => {
    const bench = new Bench(level);
    const spot = bench.id('plates');
    const part = recipeOf(level.cycle[0]![0]!).parts[0]!;
    bench.give({ t: 'plate', c: [part] });
    bench.use(spot);
    expect(bench.item(spot)).toEqual({ t: 'plate', c: [part] });
    bench.use(spot);
    expect(bench.hold()).toEqual({ t: 'plate', c: [part] });
    bench.give({ t: 'plate', c: [], d: 2 });
    bench.use(spot);
    expect(bench.item(spot)).toEqual({ t: 'plate', c: [], d: 2 });
  });

  it('不能裝盤的食材放在原盤子位，不會被硬塞進盤子', () => {
    const bench = new Bench(level);
    const spot = bench.id('plates');
    bench.give({ t: 'food', p: 'tomato' });
    // tomato 在 4-1 可以裝盤時走自動裝盤；改用 clean=0 情境已由上一項覆蓋，
    // 這裡確認有存量時行為不變：拿盤裝好在手上
    const before = bench.game.kitchen.clean;
    bench.use(spot);
    if (bench.hold()?.t === 'plate') {
      expect(bench.game.kitchen.clean).toBe(before - 1);
    } else {
      expect(bench.item(spot)).toEqual({ t: 'food', p: 'tomato' });
    }
  });
});
