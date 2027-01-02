import { describe, expect, it } from 'vitest';
import { praise, resultLines } from '../../../src/client/play/model/hud.ts';
import { levelById } from '../../../src/shared/levels/index.ts';
import type { ResultInfo } from '../../../src/shared/protocol.ts';
import { Game } from '../../../src/shared/sim/game.ts';
import { play } from '../../helpers/play.ts';

/** 結帳單要用的欄位，和伺服器一樣從 summary 攤開 */
const resultOf = (level: string, crew: number) => {
  const run = play(levelById(level)!, crew);
  return { ...run, r: { level, crew, ...run.summary } as unknown as ResultInfo };
};
const served = (r: ResultInfo) => Object.values(r.stats).reduce((sum, s) => sum + s.served, 0);
const top = (r: ResultInfo) => resultLines(r)[0]!.label;

describe('結帳單上下算的是同一種數（試玩問題 24）', () => {
  it.each(['4-1', '4-2', '4-3'].flatMap((id) => [1, 2, 4].map((crew) => [id, crew] as const)))(
    '%s %i 人：上面的份數＝每個人送出的份數加起來，飲料也算',
    (id, crew) => {
      const { r, events } = resultOf(id, crew);
      const delivered = events.filter((e) => e.e === 'serve').length;
      expect(top(r)).toBe(`出餐 ${delivered} 份`);
      expect(served(r)).toBe(delivered);
    },
  );

  it('4-2 一張單有披薩加可樂：份數比做完的單多', () => {
    const { r, summary } = resultOf('4-2', 1);
    expect(summary.portions).toBeGreaterThan(summary.served);
    expect(praise(r, 0)).not.toContain(`送出 ${summary.served} 份`);
  });

  it.each(['5-1', '5-2'])('%s 自助餐：客人自己夾的菜也算份數；送空盤不說成「份餐」', (id) => {
    const { r, summary, events } = resultOf(id, 2);
    // 客人夾走的和我們端過去的飲料。最後沒吃到就走的客人不算，所以只會少不會多
    const moved = events.filter((e) => e.e === 'pick' || e.e === 'serve').length;
    expect(summary.portions).toBeGreaterThanOrEqual(summary.served);
    expect(summary.portions).toBeLessThanOrEqual(moved);
    expect(top(r)).toBe(`出餐 ${summary.portions} 份`);
    const server = { ...r, stats: { 0: { cut: 0, cooked: 0, plated: 0, served: 9, washed: 0, fires: 0 } } };
    expect(praise(server, 0)).toBe('送盤子飲料 9 次');
  });

  it('房間存檔再讀回來，份數不會歸零；舊存檔沒有這一欄就用單數墊著', () => {
    const { game, summary } = resultOf('4-2', 2);
    const save = game.save();
    expect(Game.load(levelById('4-2')!, save).summary().portions).toBe(summary.portions);
    const { portions: _, ...old } = save;
    expect(Game.load(levelById('4-2')!, old as typeof save).summary().portions).toBe(summary.served);
  });
});
