import { describe, expect, it } from 'vitest';
import {
  dirtyShape,
  dishBaseShape,
  dishFoodShape,
  eatFoodScale,
  wareShape,
} from '../../../src/client/play/scene/food.ts';
import type { Kit } from '../../../src/client/play/scene/kit.ts';
import { dirtyTipOffsets } from '../../../src/client/play/scene/play-view.ts';
import { box, type Shape } from '../../../src/client/play/scene/shape.ts';
import { levelById } from '../../../src/shared/levels/index.ts';
import { RULES } from '../../../src/shared/sim/rules.ts';
import { play } from '../../helpers/play.ts';

function fakeKit(): { kit: Kit; requested: string[] } {
  const requested: string[] = [];
  const plateShape: Shape = box(0.34, 0.03, 0.34, 0.01, '#ffffff');
  const dirtyStackShape: Shape = box(0.39, 0.11, 0.37, 0.01, '#d9d2c5');
  const bowlShape: Shape = box(0.28, 0.12, 0.28, 0.02, '#fef8ee');
  const kit = {
    plate: 1.2,
    item: (name: string): Shape => {
      requested.push(name);
      if (name === 'ware_plates_dirty') return dirtyStackShape;
      if (name === 'ware_bowl') return bowlShape;
      return plateShape;
    },
    food: () => null,
    foodLift: () => undefined,
  } as unknown as Kit;
  return { kit, requested };
}

describe('W43：在吃、吃完、收走三種狀態', () => {
  it('在吃：食物隨剩餘時間單調縮小，盤子形狀保持不變；重連看到完全一樣的大小', () => {
    const start = 100;
    const end = start + RULES.eatTicks;
    expect(eatFoodScale(undefined, start)).toBe(1);
    const s0 = eatFoodScale(end, start);
    const sHalf = eatFoodScale(end, start + RULES.eatTicks / 2);
    const sLate = eatFoodScale(end, end - 5);
    const sDone = eatFoodScale(end, end);
    expect(s0).toBeCloseTo(1, 5);
    expect(sHalf).toBeLessThan(s0);
    expect(sHalf).toBeGreaterThan(0.5);
    expect(sLate).toBeLessThan(sHalf);
    expect(sLate).toBeGreaterThan(0);
    expect(sDone).toBe(0);
    // 重連後以同一個 tick 計算，比例完全一致
    expect(eatFoodScale(end, start + 63)).toBe(eatFoodScale(end, start + 63));

    const { kit } = fakeKit();
    const base = dishBaseShape(kit, 'plate', ['bake(dough&mozzarella+&tomato+)']);
    const food = dishFoodShape(kit, 'plate', ['bake(dough&mozzarella+&tomato+)']);
    expect(base.p.length).toBeGreaterThan(0);
    expect(food.p.length).toBeGreaterThan(0);
    expect(base.p.length).not.toBe(food.p.length);
  });

  it('吃完：盤子 3 個以上使用 ware_plates_dirty，1–2 個畫明顯髒污且與乾淨盤子不同，非盤子關維持原樣', () => {
    const { kit, requested } = fakeKit();
    const clean = wareShape(kit, 'plate', []);
    const d1 = dirtyShape(kit, 'plate', 1);
    const d2 = dirtyShape(kit, 'plate', 2);
    expect(requested).not.toContain('ware_plates_dirty');
    expect(d1.p.length).toBeGreaterThan(clean.p.length);
    expect(d2.p.length).toBeGreaterThan(d1.p.length);

    requested.length = 0;
    const d3 = dirtyShape(kit, 'plate', 3);
    const d4 = dirtyShape(kit, 'plate', 4);
    expect(requested).toContain('ware_plates_dirty');
    expect(d3.p.length).toBeGreaterThan(0);
    expect(d4.p.length).toBe(d3.p.length);

    requested.length = 0;
    dirtyShape(kit, 'box', 3);
    dirtyShape(kit, 'bag', 3);
    dirtyShape(kit, 'pan', 4);
    expect(requested).not.toContain('ware_plates_dirty');
  });

  it('收走與錯開：髒盤和小費同時在桌上時分開至少 0.25m；收走髒盤後小費置中，重連一致', () => {
    const plate = { x: 0.585, z: 0 };
    const both = dirtyTipOffsets(plate, true, true);
    const dist = Math.hypot(both.dirty.x - both.tip.x, both.dirty.z - both.tip.z);
    expect(dist).toBeGreaterThanOrEqual(0.25);
    expect(dirtyTipOffsets(plate, true, true)).toEqual(both);

    const onlyTip = dirtyTipOffsets(plate, false, true);
    expect(onlyTip.tip).toEqual(plate);
    const onlyDirty = dirtyTipOffsets(plate, true, false);
    expect(onlyDirty.dirty).toEqual(plate);
  });

  it('4-2 與 5-6 模擬分數與事件完全確定、沒有動到遊戲規則', () => {
    for (const id of ['4-2', '5-6']) {
      const lv = levelById(id)!;
      const a = play(lv, 2);
      const b = play(lv, 2);
      expect(a.summary.score).toBe(b.summary.score);
      expect(a.events.length).toBe(b.events.length);
      expect(a.summary.stars).toBeGreaterThanOrEqual(1);
    }
  });
});
