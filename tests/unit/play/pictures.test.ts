import { describe, expect, it } from 'vitest';
import { heldPic, levelPics } from '../../../src/client/play/model/pictures.ts';
import { LEVELS } from '../../../src/shared/levels/index.ts';
import { DEFAULT_LOOK } from '../../../src/shared/look.ts';
import { recipeOf } from '../../../src/shared/recipes.ts';

const level = (id: string) => LEVELS.find((l) => l.id === id)!;

describe('小圖', () => {
  it('手上的東西：食材、半成品、裝好的菜、空盤、髒盤、燒焦', () => {
    const at = level('1-4');
    expect(heldPic({ t: 'food', p: 'tomato' }, at)).toBe('raw:tomato');
    expect(heldPic({ t: 'food', p: 'boil(tomato+)' }, at)).toBe('raw:tomato');
    expect(heldPic({ t: 'food', p: 'burnt' }, at)).toBe('burnt');
    expect(heldPic({ t: 'plate', c: [] }, at)).toBe('ware:plate');
    expect(heldPic({ t: 'plate', c: [], d: 2 }, at)).toBe('ware:plate');
    expect(heldPic({ t: 'plate', c: ['boil(tomato+)'] }, at)).toBe('tomato-soup');
  });
  it.each(LEVELS.map((l) => [l.id, l] as const))('%s 手上拿得到的東西都在開局前拍好', (_, l) => {
    const ready = new Set(levelPics(l, [DEFAULT_LOOK]));
    for (const key of ready) {
      if (key.includes(':') || key === 'burnt' || key === 'coin') continue;
      const { parts } = recipeOf(key);
      for (const p of parts) {
        expect(ready).toContain(heldPic({ t: 'food', p }, l));
        expect(ready).toContain(heldPic({ t: 'plate', c: [p] }, l));
      }
    }
    expect(ready).toContain(heldPic({ t: 'plate', c: [], d: 1 }, l));
  });
});
