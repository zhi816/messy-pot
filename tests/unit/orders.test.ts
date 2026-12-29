import { describe, expect, it } from 'vitest';
import scoring from '../../docs/design/scoring.v1.json' with { type: 'json' };
import { RAW_LEVELS } from '../../src/shared/levels/data.ts';
import { LEVELS, levelById } from '../../src/shared/levels/index.ts';
import { priceOf, recipeOf } from '../../src/shared/recipes.ts';
import {
  marksFor,
  orderInterval,
  planLevel,
  priceOfOrder,
  round5,
  starsFor,
  tipFor,
} from '../../src/shared/sim/orders.ts';

const CREWS = [1, 2, 3, 4];

describe('計分公式（BENCHMARK §4）', () => {
  it('菜價 = 10 × 食材數 + 5 × 加工次數', () => {
    const price = (r: string) => priceOf(recipeOf(r));
    expect(price('tomato-soup')).toBe(20);
    expect(price('plain-noodles')).toBe(30);
    expect(price('milk-tea')).toBe(15);
    expect(price('beef-noodles')).toBe(50);
    expect(priceOfOrder(['egg-pancake', 'milk-tea'])).toBe(45);
  });

  it('小費看剩餘耐心：綠 50%、黃 25%、紅沒有', () => {
    expect(tipFor(20, 1)).toEqual({ tip: 10, mood: 'green' });
    expect(tipFor(20, 0.61).mood).toBe('green');
    expect(tipFor(20, 0.6)).toEqual({ tip: 5, mood: 'yellow' });
    expect(tipFor(20, 0.3)).toEqual({ tip: 0, mood: 'red' });
    expect(tipFor(20, -1).mood).toBe('red');
  });

  it('四捨五入到 5，不受浮點誤差影響', () => {
    expect([12.4, 12.5, 7.5, 0, 0.85 * 150].map(round5)).toEqual([10, 15, 10, 0, 130]);
  });
});

describe('出單排程（BENCHMARK §6）', () => {
  it('和關卡檔算好的單數、滿分、間隔、星線一致：程式和試算用同一套規則', () => {
    for (const [i, level] of LEVELS.entries()) {
      for (const crew of CREWS) {
        const want = RAW_LEVELS[i]!.generated.players[String(crew)]!;
        const plan = planLevel(level, crew);
        const name = `${level.id}／${crew} 人`;
        if (level.seating?.mode === 'player' || level.bell) {
          expect(marksFor(level, crew, want.fullScore), name).toEqual(want.stars);
          continue;
        }
        expect(plan.planned, name).toBe(want.orders);
        expect(plan.max, name).toBe(want.fullScore);
        expect(Math.abs(orderInterval(level, crew) - want.intervalSec), name).toBeLessThan(0.11);
        expect(marksFor(level, crew, plan.max), name).toEqual(want.stars);
      }
    }
  });

  it('同一關、同人數每次出單都一樣', () => {
    for (const level of LEVELS) expect(planLevel(level, 3)).toEqual(planLevel(level, 3));
  });

  it('人數超過設定表時用最後一格（之後要開 6 人不用改程式）', () => {
    const level = levelById('1-1')!;
    const { max } = planLevel(level, 4);
    expect(planLevel(level, 6).max).toBe(max);
    expect(marksFor(level, 6, max)).toEqual(marksFor(level, 4, max));
  });

  it('星線遞增，剛好到線就給星', () => {
    expect(starsFor(29, [30, 75, 130])).toBe(0);
    expect(starsFor(30, [30, 75, 130])).toBe(1);
    expect(starsFor(9999, [30, 75, 130])).toBe(3);
    for (const level of LEVELS) {
      for (const crew of CREWS) {
        const [a, b, c] = marksFor(level, crew, planLevel(level, crew).max);
        expect(0 < a && a < b && b < c, `${level.id}/${crew}`).toBe(true);
      }
    }
    for (const [a, b, c] of Object.values(scoring.starRatio) as number[][]) {
      expect(a! < b! && b! < c!).toBe(true);
    }
  });
});
