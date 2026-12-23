import { describe, expect, it } from 'vitest';
import { LEVELS } from '../../src/shared/levels/index.ts';
import { Game } from '../../src/shared/sim/game.ts';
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
