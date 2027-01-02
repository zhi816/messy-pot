import { describe, expect, it } from 'vitest';
import { lessonStep } from '../../src/client/play/model/lessons.ts';
import { preorderOf } from '../../src/client/play/model/preorder.ts';
import { TICK_HZ } from '../../src/shared/config.ts';
import type { Json } from '../../src/shared/entities.ts';
import { levelById } from '../../src/shared/levels/index.ts';
import { Game } from '../../src/shared/sim/game.ts';
import type { BellWire } from '../../src/shared/sim/types.ts';

// 問題 104：學生要什麼先公布，來的學生照公布的點
const level = levelById('2-5')!;
const bellOf = (game: Game) => game.entities().b as unknown as BellWire;
const runTo = (game: Game, sec: number) => {
  while (game.tick < sec * TICK_HZ) game.step();
};
const start = (crew: number, seed: number) => {
  const game = new Game(level, crew, seed);
  for (let seat = 0; seat < crew; seat++) game.addChef(seat);
  return game;
};
const dishes = (b: BellWire) => b.students.map((s) => s.r);

describe('2-5 學生預訂單', () => {
  it('兩波都在學生走進來前 40 秒才公布，之前手機拿不到，來的學生一樣不差', () => {
    for (const [crew, size] of [
      [1, 3],
      [2, 5],
      [3, 7],
      [4, 10],
    ] as const) {
      const game = start(crew, 7 + crew);
      // 第 1 波：打鐘 140 秒、100 秒走進來、60 秒公布；第 2 波：278、238、198
      const waves = [
        [60, 100],
        [198, 238],
      ] as const;
      for (const [shown, arrive] of waves) {
        runTo(game, shown - 1);
        expect(bellOf(game).order).toBeUndefined();
        expect(game.save().bellOrder ?? null).toBeNull();
        runTo(game, shown);
        const order = bellOf(game).order!;
        expect(order).toHaveLength(size);
        runTo(game, arrive - 1);
        expect(bellOf(game).order).toEqual(order);
        runTo(game, arrive);
        expect(dishes(bellOf(game))).toEqual(order);
        expect(bellOf(game).order).toBeUndefined();
      }
      runTo(game, 279);
      expect(bellOf(game).order).toBeUndefined();
    }
  });

  it('公布後存檔讀回來內容不變；沒有這一欄的舊存檔補抽一份照樣開打', () => {
    const game = start(4, 31);
    runTo(game, 70);
    const order = bellOf(game).order!;
    const save = game.save();
    expect(bellOf(Game.load(level, save)).order).toEqual(order);

    delete save.bellOrder;
    const old = Game.load(level, save);
    runTo(old, 71);
    const drawn = bellOf(old).order!;
    expect(drawn).toHaveLength(10);
    runTo(old, 101);
    expect(dishes(bellOf(old))).toEqual(drawn);
  });

  it('還差幾份：扣掉備餐檯、攤位和端在手上的；打鐘倒數中只算這一波還在等的人', () => {
    const base: BellWire = {
      wave: 0,
      warn: 1400,
      at: 2200,
      active: false,
      total: 0,
      got: 0,
      lost: 0,
      prep: ['soy-milk'],
      stall: ['sandwich'],
      cap: 6,
      students: [],
      order: ['soy-milk', 'sandwich', 'soy-milk', 'rice-ball', 'soy-milk'],
    };
    const hands = new Map<string, Json>([['c1', { h: { t: 'bundle', r: ['soy-milk', 'sandwich'] } }]]);
    expect(preorderOf(hands, base)).toEqual([
      { id: 'rice-ball', want: 1, short: 1 },
      { id: 'sandwich', want: 1, short: 0 },
      { id: 'soy-milk', want: 3, short: 1 },
    ]);
    const waiting = { id: 2, r: 'rice-ball', slot: 0, k0: 1400, k1: 1420, wave: 1 };
    const active: BellWire = { ...base, wave: 1, active: true, order: undefined, students: [waiting] };
    expect(preorderOf(new Map(), active)).toEqual([{ id: 'rice-ball', want: 1, short: 1 }]);
  });

  it('教學照順序帶：等公布、看預訂單備餐，備好了再搬去攤位', () => {
    const game = start(1, 3);
    const say = (g: Game) =>
      lessonStep({
        entities: new Map<string, Json>(Object.entries(g.entities())),
        level,
        map: g.map,
        me: 0,
        learned: new Set(),
      })?.text;
    expect(say(game)).toBe('等右上出現學生預訂單');
    runTo(game, 61);
    expect(say(game)).toBe('看預訂單，把要的份數放備餐檯');

    const save = game.save();
    save.prepItems = [...save.bellOrder!];
    expect(say(Game.load(level, save))).toBe('點備餐檯端餐，搬去攤位');
  });
});
