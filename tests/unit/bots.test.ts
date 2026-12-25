import { describe, expect, it } from 'vitest';
import type { Json } from '../../src/shared/entities.ts';
import { LEVELS } from '../../src/shared/levels/index.ts';
import { parseLevel } from '../../src/shared/levels/parse.ts';
import { Game } from '../../src/shared/sim/game.ts';
import { Bot } from '../helpers/bot.ts';
import { plateCount } from '../helpers/count.ts';
import { play } from '../helpers/play.ts';

const CREWS = [1, 2, 3, 4];

describe('機器人試玩每一關（BENCHMARK §6 驗收：1–4 人都至少一星）', () => {
  const cases = LEVELS.flatMap((l) => CREWS.map((crew) => [l.id, crew, l] as const));
  it.each(cases)('%s，%i 人', (_, crew, level) => {
    const { game, summary, events } = play(level, crew, {
      inspect: (g) => {
        const n = plateCount(g);
        if (n !== g.plan.plates) throw new Error(`tick ${g.tick}：容器從 ${g.plan.plates} 變成 ${n}`);
      },
    });
    expect(game.over).toBe(true);
    expect(summary.stars).toBeGreaterThanOrEqual(1);
    const { dishes, tips, left, burnt, late } = summary.lines;
    expect(dishes + tips - left - burnt - late).toBe(summary.score);
    expect(events.filter((e) => e.e === 'serve' && !(e.x as { more: number }).more)).toHaveLength(
      summary.served,
    );
    expect(events.filter((e) => e.e === 'end')).toHaveLength(1);
    expect(events.filter((e) => e.e === 'call').length > 0).toBe(level.index >= 4 && crew >= 2);
  });

  it('三顆星分得開：動作越慢星越少，慢吞吞拿不到三星', () => {
    let quick = 0;
    let slow = 0;
    for (const level of LEVELS) {
      quick += play(level, 2, { pause: 6 }).summary.stars;
      // W5 套用 STARS.md 新星線後新手團 2★ 率由 23% 提至 52%，pause: 70 均分 1.72★（0 關 3★）；改用 pause: 90（0.89★ < 1.5）
      slow += play(level, 2, { pause: 90 }).summary.stars;
    }
    expect(quick / LEVELS.length).toBeGreaterThan(2.5);
    expect(slow / LEVELS.length).toBeLessThan(1.5);
  }, 30_000);

  it('四個人全程不動也會正常結束，分數是 0', () => {
    for (const level of LEVELS) {
      const game = new Game(level, 4);
      for (let i = 0; i < 4; i++) game.addChef(i);
      for (let i = 0; i < 15_000 && !game.over; i++) game.step();
      expect(game.over, level.id).toBe(true);
      expect(game.score).toBe(0);
      expect(game.summary().stars).toBe(0);
    }
  });
});

describe('W21：模擬玩家從最近的水槽或盤架拿洗好的盤子', () => {
  const makeView = (
    entities: Record<string, Json>,
    chefAt: [number, number],
    mates: Record<string, Json> = {},
  ) => {
    const level = {
      ...LEVELS.find((l) => l.id === '1-3')!,
      service: 'counter' as const,
      menu: ['tomato-cheese-salad'],
      grid: ['########', '#W.=.=D#', '#......#', '#T..@..#', '########'],
      legend: {
        W: { kind: 'sink' },
        D: { kind: 'plates' },
        '=': { kind: 'counter' },
        T: { kind: 'box', item: 'tomato' },
        '@': { kind: 'serve' },
      },
    };
    const map = parseLevel(level as never);
    const sink = map.stations.find((s) => s.kind === 'sink')!;
    const plates = map.stations.find((s) => s.kind === 'plates')!;
    const counters = map.stations.filter((s) => s.kind === 'counter');
    const c1 = counters[0]!;
    const c2 = counters[1]!;
    const mapEntities = new Map<string, Json>(
      Object.entries({
        c1: { x: chefAt[0] * 256, y: chefAt[1] * 256, f: 0 },
        ...mates,
        ...entities,
      }),
    );
    return {
      bot: new Bot(1, level as never),
      sink,
      plates,
      c1,
      c2,
      view: { level: level as never, map, tick: 100, entities: mapEntities },
    };
  };

  it('空手時水槽更近且沒有髒盤：直接去水槽拿乾淨盤子', () => {
    const base = makeView({}, [1, 2]);
    const order: Json = { r: ['tomato-cheese-salad'], got: 0, b: 0, d: 2000, n: 2000 };
    const { bot, sink, view } = makeView(
      {
        o1: order,
        [base.sink.id]: { n: 2 },
        [base.plates.id]: { n: 2 },
        [base.c1.id]: { i: { t: 'food', p: 'tomato+' } },
        [base.c2.id]: { i: { t: 'food', p: 'mozzarella+' } },
      },
      [1, 2],
    );
    expect(bot.think(view)).toBe(sink.id);
  });

  it('空手時水槽還有髒盤：不去水槽搶洗盤，改去盤架拿乾淨盤子', () => {
    const base = makeView({}, [1, 2]);
    const order: Json = { r: ['tomato-cheese-salad'], got: 0, b: 0, d: 2000, n: 2000 };
    const { bot, plates, view } = makeView(
      {
        o1: order,
        [base.sink.id]: { n: 2, d: 1 },
        [base.plates.id]: { n: 2 },
        [base.c1.id]: { i: { t: 'food', p: 'tomato+' } },
        [base.c2.id]: { i: { t: 'food', p: 'mozzarella+' } },
      },
      [1, 2],
    );
    expect(bot.think(view)).toBe(plates.id);
  });

  it('手上拿著熟料／切好的料：就算水槽有髒盤，只要更近且有乾淨盤子就直接去水槽裝盤', () => {
    const base = makeView({}, [1, 2]);
    const order: Json = { r: ['tomato-cheese-salad'], got: 0, b: 0, d: 2000, n: 2000 };
    const { bot, sink, view } = makeView(
      {
        c1: { x: 256, y: 512, f: 0, h: { t: 'food', p: 'tomato+' } },
        o1: order,
        [base.sink.id]: { n: 1, d: 2 },
        [base.plates.id]: { n: 1 },
      },
      [1, 2],
    );
    expect(bot.think(view)).toBe(sink.id);
  });

  it('乾淨盤子不會重複計算：盤架和水槽都顯示 n=1，隊友已去水槽拿空盤時不再去盤架空跑', () => {
    const base = makeView({}, [5, 2]);
    const order: Json = { r: ['tomato-cheese-salad'], got: 0, b: 0, d: 2000, n: 2000 };
    const { bot, plates, sink, view } = makeView(
      {
        o1: order,
        [base.sink.id]: { n: 1 },
        [base.plates.id]: { n: 1 },
        [base.c1.id]: { i: { t: 'food', p: 'tomato+' } },
        [base.c2.id]: { i: { t: 'food', p: 'mozzarella+' } },
      },
      [5, 2],
      {
        c0: { x: 256, y: 512, f: 0, g: base.sink.id },
      },
    );
    const pick = bot.think(view);
    expect(pick).not.toBe(plates.id);
    expect(pick).not.toBe(sink.id);
  });

  it('freeClean：隊友前往 n=0 的盤架／水槽不會多扣一份乾淨盤子', () => {
    const base = makeView({}, [5, 2]);
    const order: Json = { r: ['tomato-cheese-salad'], got: 0, b: 0, d: 2000, n: 2000 };
    const { bot, sink, view } = makeView(
      {
        o1: order,
        [base.sink.id]: { n: 1 },
        [base.plates.id]: { n: 0 },
        [base.c1.id]: { i: { t: 'food', p: 'tomato+' } },
        [base.c2.id]: { i: { t: 'food', p: 'mozzarella+' } },
      },
      [5, 2],
      {
        c0: { x: 256, y: 512, f: 0, g: base.plates.id },
      },
    );
    expect(bot.think(view)).toBe(sink.id);
  });

  it('歸還空盤（nearestPlateReturn）：水槽較近就還水槽，盤架較近就還盤架', () => {
    const nearSink = makeView(
      {
        c1: { x: 1 * 256, y: 5 * 256, f: 0, h: { t: 'plate', c: [] } },
      },
      [1, 5],
    );
    expect(nearSink.bot.think(nearSink.view)).toBe(nearSink.sink.id);

    const nearPlates = makeView(
      {
        c1: { x: 9 * 256, y: 5 * 256, f: 0, h: { t: 'plate', c: [] } },
      },
      [9, 5],
    );
    expect(nearPlates.bot.think(nearPlates.view)).toBe(nearPlates.plates.id);
  });
});
