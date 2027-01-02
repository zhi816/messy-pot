import { describe, expect, it } from 'vitest';
import {
  dirtyShape,
  dishBaseShape,
  dishFoodShape,
  eatFoodScale,
  itemShape,
  MIN_EAT_FOOD_SCALE,
  wareShape,
} from '../../../src/client/play/scene/food.ts';
import type { Kit } from '../../../src/client/play/scene/kit.ts';
import {
  COIN_RADIUS,
  DIRTY_PLATE_RADIUS,
  dirtyTipOffsets,
  MIN_DIRTY_SCALE,
  MIN_DIRTY_TIP_GAP,
} from '../../../src/client/play/scene/play-view.ts';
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

function avgColor(shape: Shape): [number, number, number] {
  const n = Math.floor(shape.c.length / 3);
  let r = 0;
  let g = 0;
  let b = 0;
  for (let i = 0; i < n; i++) {
    r += shape.c[i * 3]!;
    g += shape.c[i * 3 + 1]!;
    b += shape.c[i * 3 + 2]!;
  }
  return [r / n, g / n, b / n];
}

const luma = ([r, g, b]: [number, number, number]) => 0.2126 * r + 0.7152 * g + 0.0722 * b;
const colorDist = (a: [number, number, number], b: [number, number, number]) =>
  Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);

describe('W43／W49：在吃、吃完、收走三種狀態與髒盤辨識', () => {
  it('在吃：食物隨剩餘時間單調縮小，最小停在 0.45 倍，時間到直接變 0 換髒盤；重連一致', () => {
    const start = 100;
    const end = start + RULES.eatTicks;
    expect(eatFoodScale(undefined, start)).toBe(1);
    const s0 = eatFoodScale(end, start);
    const sHalf = eatFoodScale(end, start + RULES.eatTicks / 2);
    const sLate = eatFoodScale(end, end - 5);
    const sLast = eatFoodScale(end, end - 1);
    const sEdge = eatFoodScale(end, end - 0.001);
    const sDone = eatFoodScale(end, end);
    expect(s0).toBeCloseTo(1, 5);
    expect(sHalf).toBeLessThan(s0);
    expect(sHalf).toBeGreaterThan(0.7);
    expect(sLate).toBeLessThan(sHalf);
    expect(sLate).toBeGreaterThanOrEqual(MIN_EAT_FOOD_SCALE);
    expect(sLast).toBeGreaterThanOrEqual(0.45);
    expect(sEdge).toBeGreaterThanOrEqual(0.45);
    expect(sEdge).toBeCloseTo(0.45, 2);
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

  it('吃完：1–2 個髒盤盤身變灰褐、平均顏色與乾淨盤子差距明顯；手上／盤架／水槽共用同一外觀；3 個以上用 ware_plates_dirty', () => {
    const { kit, requested } = fakeKit();
    const clean = wareShape(kit, 'plate', []);
    const d1 = dirtyShape(kit, 'plate', 1);
    const d2 = dirtyShape(kit, 'plate', 2);
    expect(requested).not.toContain('ware_plates_dirty');
    expect(d1.p.length).toBeGreaterThan(clean.p.length);
    expect(d2.p.length).toBeGreaterThan(d1.p.length);

    // 乾淨盤子（奶白盤面＋咖啡色盤邊，問題 101）保持明亮，1–2 個髒盤平均顏色與亮度明顯拉開
    const cClean = avgColor(clean);
    const cD1 = avgColor(d1);
    const cD2 = avgColor(d2);
    expect(luma(cClean)).toBeGreaterThan(0.5);
    expect(colorDist(cClean, cD1)).toBeGreaterThanOrEqual(0.25);
    expect(luma(cClean) - luma(cD1)).toBeGreaterThanOrEqual(0.25);
    expect(colorDist(cClean, cD2)).toBeGreaterThanOrEqual(0.25);
    expect(luma(cClean) - luma(cD2)).toBeGreaterThanOrEqual(0.25);

    // 手上拿著髒盤（itemShape）也共用同一個外觀
    const inHand = itemShape(kit, 'plate', { t: 'plate', c: [], d: 1 });
    expect(inHand.c).toEqual(d1.c);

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

  it('收走與錯開：髒盤和硬幣同時在桌上兩中心至少離 0.34m 且不重疊；小桌會縮小但不低於 0.72 倍', () => {
    const plate = { x: 0.585, z: 0 };
    const both = dirtyTipOffsets(plate, true, true);
    const dist = Math.hypot(both.dirty.x - both.tip.x, both.dirty.z - both.tip.z);
    expect(dist).toBeGreaterThanOrEqual(MIN_DIRTY_TIP_GAP);
    expect(dist).toBeGreaterThan(DIRTY_PLATE_RADIUS * both.dirtyScale + COIN_RADIUS);
    expect(dirtyTipOffsets(plate, true, true)).toEqual(both);

    // 較窄的桌子：髒盤自動縮小以留在桌面內，但不得小於 0.72 倍，且兩中心仍 >= 0.34m
    const tight = dirtyTipOffsets(plate, true, true, { baseScale: 1, maxSpan: 0.62 });
    const tightDist = Math.hypot(tight.dirty.x - tight.tip.x, tight.dirty.z - tight.tip.z);
    expect(tight.dirtyScale).toBeLessThan(1);
    expect(tight.dirtyScale).toBeGreaterThanOrEqual(MIN_DIRTY_SCALE);
    expect(tightDist).toBeGreaterThanOrEqual(0.34);
    expect(tightDist).toBeGreaterThan(DIRTY_PLATE_RADIUS * tight.dirtyScale + COIN_RADIUS);

    const veryTight = dirtyTipOffsets(plate, true, true, { baseScale: 1, maxSpan: 0.5 });
    expect(veryTight.dirtyScale).toBe(MIN_DIRTY_SCALE);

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
