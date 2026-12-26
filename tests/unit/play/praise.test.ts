import { describe, expect, it } from 'vitest';
import { cookedLine, praise } from '../../../src/client/play/model/hud.ts';
import { levelById } from '../../../src/shared/levels/index.ts';
import type { ResultInfo } from '../../../src/shared/protocol.ts';

describe('結算照這家店的做法說（試玩問題 39）', () => {
  it.each([
    ['4-2', '烤好 3 個披薩'],
    ['1-1', '煮好 3 鍋'],
    ['5-2', '炸好 3 份'],
    ['2-1', '煎好 3 份'],
    // 兩種以上的做法就不指哪一種
    ['5-3', '下廚 3 次'],
    ['3-1', '下廚 3 次'],
  ])('%s：%s', (id, said) => {
    expect(cookedLine(levelById(id), 3)).toBe(said);
  });

  it('結帳單上每個人的誇獎用的是這一句', () => {
    const stats = { 0: { cut: 0, cooked: 3, plated: 0, served: 0, washed: 0, fires: 0 } };
    expect(praise({ level: '4-2', crew: 4, stats } as unknown as ResultInfo, 0)).toBe('烤好 3 個披薩');
  });
});
