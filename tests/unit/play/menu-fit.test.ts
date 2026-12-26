import { describe, expect, it } from 'vitest';
import { menuOf } from '../../../src/client/play/model/hud.ts';
import {
  cardHeight,
  MENU,
  menuFit,
  nameWidth,
  roomFor,
  stepLines,
} from '../../../src/client/play/model/menu-fit.ts';
import { LEVELS } from '../../../src/shared/levels/index.ts';

/** 問題 14：步驟太多時內容跑出牌子外面 */
describe('今日菜單的牌子放得下內容', () => {
  it.each(LEVELS.map((l) => [l.id, menuOf(l)] as const))('%s', (_, dishes) => {
    const fit = menuFit(dishes);
    const room = roomFor(fit) + 0.001;
    for (const d of dishes) {
      expect(stepLines(d, fit.icon, room).widest).toBeLessThanOrEqual(room);
      expect(nameWidth(d, fit.name)).toBeLessThanOrEqual(room);
    }
    expect(fit.cols * fit.card + (fit.cols - 1) * MENU.gap).toBeLessThanOrEqual(MENU.width + 0.001);
    const tall = Math.max(...dishes.map((d) => cardHeight(d, fit)));
    expect(tall * fit.rows + (fit.rows - 1) * MENU.gap).toBeLessThanOrEqual(MENU.height + 0.001);
    expect(fit.cols * fit.rows).toBeGreaterThanOrEqual(dishes.length);
    // 小圖不能縮到看不出是什麼：1.9 rem 在最小的手機上是 17 px
    expect(fit.icon).toBeGreaterThanOrEqual(1.9);
  });

  it('菜少的關卡小圖不縮，菜多才排兩行', () => {
    const at = (id: string) => menuFit(menuOf(LEVELS.find((l) => l.id === id)!));
    expect(at('4-1')).toMatchObject({ rows: 1, icon: 3.1 });
    expect(at('5-6')).toMatchObject({ rows: 2, cols: 4 });
  });
});
