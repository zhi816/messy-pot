import { describe, expect, it } from 'vitest';
import { howTo } from '../../src/client/play/model/hud.ts';
import { LEVELS } from '../../src/shared/levels/index.ts';
import { recipeOf } from '../../src/shared/recipes.ts';
import { Bench } from '../helpers/kitchen.ts';

/**
 * 問題 60：自助餐補菜統一——煮好的菜拿手上直接點餐檯就能補，不需要盤子；
 * 裝在盤子上也照樣能補。補一次加 3 份、不超過上限；滿了／菜不對拒絕，菜留在手上。
 * 5-1～5-6 六關逐關實際走過去操作（Bench.use 走路＋動手），不是只呼叫函式。
 */
const BAY = LEVELS.filter((l) => l.venue === 'bay-buffet');

const why = (events: { e: string; x?: unknown }[]) =>
  events.filter((e) => e.e === 'nope').map((e) => (e.x as { why: string }).why);

describe('問題 60：自助餐補菜徒手直補、一次三份（5-1～5-6）', () => {
  it('六關都在，今日菜單明說不用盤子、一次補 3 份', () => {
    expect(BAY.map((l) => l.id)).toEqual(['5-1', '5-2', '5-3', '5-4', '5-5', '5-6']);
    for (const lv of BAY) {
      const how = howTo(lv).join('');
      expect(how, lv.id).toContain('直接點餐檯補');
      expect(how, lv.id).toContain('不用盤子');
      expect(how, lv.id).toContain('一次補3份');
    }
  });

  for (const lv of BAY) {
    describe(lv.id, () => {
      const slots = () => new Bench(lv, 1).game.map.stations.filter((s) => s.kind === 'buffet');

      it('每一格：空手拿煮好的菜直接補，一次加 3 份（不超過上限）', () => {
        for (const s of slots()) {
          const b = new Bench(lv, 1);
          const buf = b.game.kitchen.at(s.id).buf!;
          const part = recipeOf(buf.dish).parts[0]!;
          buf.stock = 0;
          b.give({ t: 'food', p: part });
          const ev = b.use(s.id);
          expect(
            ev.some((e) => e.e === 'stock'),
            `${lv.id} ${s.slot}`,
          ).toBe(true);
          expect(buf.stock, `${lv.id} ${s.slot}`).toBe(Math.min(buf.cap, 3));
          expect(b.hold(), `${lv.id} ${s.slot}`).toBeNull();
        }
      });

      it('加 3 份的例子：上限 5 現有 1→4、上限 3 現有 1→3（截斷）', () => {
        for (const s of slots()) {
          const b = new Bench(lv, 1);
          const buf = b.game.kitchen.at(s.id).buf!;
          buf.stock = 1;
          b.give({ t: 'food', p: recipeOf(buf.dish).parts[0]! });
          b.use(s.id);
          expect(buf.stock, `${lv.id} ${s.slot} cap=${buf.cap}`).toBe(Math.min(buf.cap, 4));
        }
      });

      it('超過上限截斷：只剩 1 格空位時補滿就停，不溢出', () => {
        for (const s of slots()) {
          const b = new Bench(lv, 1);
          const buf = b.game.kitchen.at(s.id).buf!;
          buf.stock = buf.cap - 1;
          b.give({ t: 'food', p: recipeOf(buf.dish).parts[0]! });
          const ev = b.use(s.id);
          expect(
            ev.some((e) => e.e === 'stock'),
            `${lv.id} ${s.slot}`,
          ).toBe(true);
          expect(buf.stock, `${lv.id} ${s.slot}`).toBe(buf.cap);
          expect(b.hold(), `${lv.id} ${s.slot}`).toBeNull();
        }
      });

      it('裝盤上也照樣能補，一次加 3 份，空盤留在手上', () => {
        const s = slots()[0]!;
        const b = new Bench(lv, 1);
        const buf = b.game.kitchen.at(s.id).buf!;
        buf.stock = 0;
        b.give({ t: 'plate', c: [recipeOf(buf.dish).parts[0]!] });
        const ev = b.use(s.id);
        expect(
          ev.some((e) => e.e === 'stock'),
          lv.id,
        ).toBe(true);
        expect(buf.stock, lv.id).toBe(Math.min(buf.cap, 3));
        expect(b.hold(), lv.id).toEqual({ t: 'plate', c: [] });
      });

      it('滿了不能補：拒絕 full，菜留在手上，存量不變', () => {
        const s = slots()[0]!;
        const b = new Bench(lv, 1);
        const buf = b.game.kitchen.at(s.id).buf!;
        const part = recipeOf(buf.dish).parts[0]!;
        buf.stock = buf.cap;
        b.give({ t: 'food', p: part });
        expect(why(b.use(s.id)), lv.id).toEqual(['full']);
        expect(buf.stock, lv.id).toBe(buf.cap);
        expect(b.hold(), lv.id).toEqual({ t: 'food', p: part });
      });

      it('菜不對不能補：拒絕，菜留在手上，存量不變', () => {
        const all = slots();
        const s = all[0]!;
        const b = new Bench(lv, 1);
        const buf = b.game.kitchen.at(s.id).buf!;
        const other =
          all.map((x) => b.game.kitchen.at(x.id).buf!.dish).find((d) => d !== buf.dish) ?? 'fries';
        const wrongPart = recipeOf(other).parts[0]!;
        const before = buf.stock;
        b.give({ t: 'food', p: wrongPart });
        expect(why(b.use(s.id)), lv.id).toEqual(['wrong']);
        expect(buf.stock, lv.id).toBe(before);
        expect(b.hold(), lv.id).toEqual({ t: 'food', p: wrongPart });
      });
    });
  }
});
