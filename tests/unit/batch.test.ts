import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { describe, expect, it } from 'vitest';
import { groupDishes, orderSlots, orderWidth } from '../../src/client/play/model/bubbles.ts';
import { orderViews } from '../../src/client/play/model/hud.ts';
import type { Json } from '../../src/shared/entities.ts';
import { LEVELS, levelById } from '../../src/shared/levels/index.ts';
import type { LevelDef } from '../../src/shared/levels/types.ts';
import { priceOf, recipeOf } from '../../src/shared/recipes.ts';
import { averageWork, cycleOf, orderWork } from '../../src/shared/sim/orders.ts';
import type { Item, OrderWire } from '../../src/shared/sim/types.ts';
import { Bench } from '../helpers/kitchen.ts';

/** 一批訂單（docs/design/BENCHMARK.md §4.7）：一張單點好幾份一樣的便當 */
const ROOT = path.resolve(import.meta.dirname, '../..');
const EGG = 'tray-egg';
const L36 = levelById('3-6')!;
const dish = (r: string): Item => ({ t: 'plate', c: [...recipeOf(r).parts].sort() });

describe('一批訂單', () => {
  it('份數跟著人數：1、2 人一批 2 份，3 人 3 份，4 人 4 份，其他訂單照舊', () => {
    const sizes = [1, 2, 3, 4].map((crew) => cycleOf(L36, 1, crew)[0]!.length);
    expect(sizes).toEqual([2, 2, 3, 4]);
    expect(cycleOf(L36, 1, 1).slice(1)).toEqual(L36.change!.orderCycle.slice(1));
    // 工作量跟著份數走，出單間隔和耐心都用同一個數字
    expect(averageWork(L36, 1, 1)).toBeLessThan(averageWork(L36, 1, 4));
    expect(orderWork(L36, [EGG, EGG, EGG, EGG])).toBeCloseTo(4 * orderWork(L36, [EGG]));
  });

  it('只有 3-6 用到；其他關卡每張單在每種人數都原封不動', () => {
    const batches = (l: LevelDef) =>
      [l.cycle, l.change?.orderCycle ?? []]
        .flat()
        .some((o) => o.some((d) => o.filter((x) => x === d).length > 2));
    expect(LEVELS.filter(batches).map((l) => l.id)).toEqual(['3-6']);
    for (const l of LEVELS.filter((x) => !batches(x))) {
      for (const crew of [1, 2, 3, 4]) expect(cycleOf(l, 0, crew), l.id).toEqual(l.cycle);
    }
  });

  it('送一份收一份的錢，整批到齊才給小費，客人才離開', () => {
    const { change: _, ...rest } = L36;
    const b = new Bench({ ...rest, cycle: [[EGG, EGG, EGG, EGG]], teach: false }, 4);
    const serve = b.id('serve');
    const price = priceOf(recipeOf(EGG));
    const events = [1, 2, 3, 4].map(() => {
      b.give(dish(EGG));
      return b.use(serve).find((e) => e.e === 'serve')!.x as { pay: number; tip: number; more: number };
    });
    expect(events.map((e) => e.pay)).toEqual([price, price, price, price]);
    expect(events.map((e) => e.more)).toEqual([3, 2, 1, 0]);
    expect(events.slice(0, 3).every((e) => e.tip === 0)).toBe(true);
    expect(events[3]!.tip).toBeGreaterThan(0);
  });

  it('關卡檢查：桌邊關不能用一批，一批最多 4 份', () => {
    const raw = (id: string) =>
      JSON.parse(fs.readFileSync(path.join(ROOT, `docs/levels/data/${id}.json`), 'utf-8')) as {
        orderCycle: string[][];
      };
    const table = raw('1-3');
    const three = Array.from({ length: 3 }, () => table.orderCycle[0]![0]!);
    const counter = { ...raw('3-6'), orderCycle: [Array.from({ length: 5 }, () => EGG)] };
    const script = `
import json, sys
sys.path.insert(0, ${JSON.stringify(path.join(ROOT, 'docs/levels/tools'))})
import levels as L
print(json.dumps([L.check(lv) for lv in json.loads(sys.stdin.read())], ensure_ascii=False))
`;
    const out = execFileSync('python3', ['-I', '-c', script], {
      input: JSON.stringify([{ ...table, orderCycle: [three] }, counter]),
      encoding: 'utf-8',
    });
    const [a, b] = JSON.parse(out) as string[][];
    expect(a!.join('\n')).toMatch(/只能用在櫃檯關/);
    expect(b!.join('\n')).toMatch(/最多 4 份/);
  });
});

describe('一批訂單的泡泡', () => {
  it('三份以上一樣的合成一張圖加「×幾」，只佔兩格；兩份以內照舊一份一格', () => {
    expect(groupDishes([EGG, EGG, EGG, EGG])).toEqual([{ id: EGG, at: [0, 1, 2, 3] }]);
    expect(groupDishes([EGG, EGG])).toEqual([
      { id: EGG, at: [0] },
      { id: EGG, at: [1] },
    ]);
    expect(orderSlots([EGG, EGG, EGG, EGG])).toBe(2);
    expect(orderSlots([EGG, EGG, EGG, 'tray-fish'])).toBe(3);
    expect(orderWidth(orderSlots([EGG, EGG, EGG, EGG]))).toBe(orderWidth(2));
  });

  it('「×幾」寫的是還差幾份，全部送到就打勾', () => {
    const view = (got: number) => {
      const o: OrderWire = { r: [EGG, EGG, EGG, EGG], got, b: 0, d: 1000, n: 1000, stand: 0 };
      return orderViews(new Map([['o1', o as unknown as Json]]), 0)[0]!.dishes;
    };
    expect(view(0)).toMatchObject([{ id: EGG, done: false, more: 4 }]);
    expect(view(0b0101)).toMatchObject([{ done: false, more: 2 }]);
    expect(view(0b1111)).toMatchObject([{ done: true, more: 0 }]);
  });
});
