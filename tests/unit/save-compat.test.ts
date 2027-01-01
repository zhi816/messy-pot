import { describe, expect, it } from 'vitest';
import { levelById } from '../../src/shared/levels/index.ts';
import { Game } from '../../src/shared/sim/game.ts';
import type { GameSave } from '../../src/shared/sim/state.ts';
import feast from '../fixtures/saves/v14-1-6.json' with { type: 'json' };
import bell from '../fixtures/saves/v14-2-5.json' with { type: 'json' };
import buffet from '../fixtures/saves/v14-3-2.json' with { type: 'json' };

// 整理程式（REFACTOR_PLAN 第 6 項）不能讓進行中的房間讀不回來：這三份是拆 sim/game.ts 之前存的
describe('拆檔前的存檔讀得回來', () => {
  for (const [name, fixture] of Object.entries({
    '1-6 帶位辦桌': feast,
    '2-5 上課鐘': bell,
    '3-2 自助餐': buffet,
  }))
    it(name, () => {
      const save = fixture as unknown as GameSave;
      const game = Game.load(levelById(save.level)!, save);
      expect(game.save()).toMatchObject(save);
      for (let i = 0; i < 200; i++) game.step();
      expect(game.tick).toBe(save.tick + 200);
    });
});
