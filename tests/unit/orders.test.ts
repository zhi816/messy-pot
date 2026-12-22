import { describe, expect, it } from 'vitest';
import scoring from '../../docs/design/scoring.v1.json';
import { CAMPAIGN } from '../../src/shared/levels/campaign.ts';
import { levelById } from '../../src/shared/levels/index.ts';
import type { LevelDef } from '../../src/shared/levels/types.ts';
import {
  marksFor,
  orderInterval,
  patienceSeconds,
  planLevel,
  priceOfId,
  round5,
  starsFor,
  tipFor,
} from '../../src/shared/sim/orders.ts';

const firstSoup = levelById('first-soup')!;

describe('計分公式（BENCHMARK §4）', () => {
  it('菜價 = 10 × 食材數 + 5 × 加工次數', () => {
    expect(priceOfId('tomato-soup')).toBe(20);
    expect(priceOfId('garden-salad')).toBe(30);
    expect(priceOfId('mushroom-soup')).toBe(35);
    expect(priceOfId('fish-bowl')).toBe(35);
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
  it('重算 §6.3 入門那一列：間隔、訂單數、M', () => {
    const rows = [1, 2, 3, 4].map((crew) => {
      const plan = planLevel(firstSoup, crew);
      return [plan.planned, plan.max];
    });
    expect(rows).toEqual([
      [5, 150],
      [10, 300],
      [12, 360],
      [15, 450],
    ]);
    expect(orderInterval(firstSoup, 1)).toBeCloseTo(33.3, 1);
    expect(patienceSeconds(20, firstSoup)).toBe(60);
  });

  it('同一關、同人數每次出單都一樣；人數不同可以不同', () => {
    for (const level of CAMPAIGN) {
      expect(planLevel(level, 3)).toEqual(planLevel(level, 3));
    }
  });

  it('菜單上每道菜在預定名單裡都會出現，同一道不會連三張', () => {
    for (const level of CAMPAIGN) {
      for (const crew of [1, 2, 3, 4]) {
        const plan = planLevel(level, crew);
        const dishes = plan.orders.slice(0, plan.planned).map((o) => o.r);
        const menu = level.menu.filter((m) => m.share !== 0);
        expect(new Set(dishes).size, `${level.id}/${crew}`).toBe(menu.length);
        if (menu.length === 1) continue;
        dishes.forEach((d, i) => {
          expect(i >= 2 && d === dishes[i - 1] && d === dishes[i - 2], `${level.id}/${crew}`).toBe(false);
        });
      }
    }
  });

  it('來不及做完的單不算進 M', () => {
    const level: LevelDef = { ...firstSoup, seconds: 60, menu: [{ r: 'tomato-soup', w: 45 }] };
    const plan = planLevel(level, 1);
    for (const o of plan.orders.slice(0, plan.planned)) expect(o.at / 20).toBeLessThanOrEqual(15);
  });

  it('人數超過設定表時用最後一格', () => {
    expect(planLevel(firstSoup, 6).max).toBe(planLevel(firstSoup, 4).max);
    expect(marksFor(1000, firstSoup, 6)).toEqual(marksFor(1000, firstSoup, 4));
  });

  it('星線遞增，剛好到線就給星', () => {
    expect(starsFor(29, [30, 75, 130])).toBe(0);
    expect(starsFor(30, [30, 75, 130])).toBe(1);
    expect(starsFor(9999, [30, 75, 130])).toBe(3);
    expect(marksFor(300, firstSoup, 2)).toEqual([60, 195, 300]);
    for (const tier of Object.keys(scoring.stages) as (keyof typeof scoring.stages)[]) {
      for (const [a, b, c] of Object.values(scoring.starRatioByStage[tier]) as number[][]) {
        expect(a! < b! && b! < c!).toBe(true);
      }
    }
  });
});
