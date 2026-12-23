import { describe, expect, it } from 'vitest';
import { hardOf, menuOf } from '../../../src/client/play/model/hud.ts';
import { heldPic, levelPics, newDishes, signatureOf } from '../../../src/client/play/model/pictures.ts';
import { LEVELS, levelsOf, VENUES } from '../../../src/shared/levels/index.ts';
import { DEFAULT_LOOK } from '../../../src/shared/look.ts';
import { recipeOf } from '../../../src/shared/recipes.ts';

const level = (id: string) => LEVELS.find((l) => l.id === id)!;

describe('選關的圖和字', () => {
  it('第一次出現的菜只算一次，每道菜都有一關是第一次', () => {
    const all = LEVELS.flatMap(newDishes);
    expect(new Set(all).size).toBe(all.length);
    expect(new Set(all)).toEqual(new Set(LEVELS.flatMap(menuOf)));
  });
  it('每個場地的招牌是自己賣的菜，彼此不重複', () => {
    const signs = VENUES.map((v) => signatureOf(v.id));
    expect(new Set(signs).size).toBe(VENUES.length);
    VENUES.forEach((v, i) => {
      expect(levelsOf(v.id).flatMap(menuOf)).toContain(signs[i]);
    });
  });
  it('難度照場地裡第幾關，超過六關也有字', () => {
    expect(levelsOf('alley-diner').map(hardOf)).toEqual(['入門', '簡單', '普通', '普通', '困難', '困難']);
    expect(hardOf({ ...level('1-6'), index: 9 })).toBe('困難');
  });
});

describe('小圖', () => {
  it('手上的東西：食材、半成品、裝好的菜、空盤、髒盤、燒焦', () => {
    const at = level('1-4');
    expect(heldPic({ t: 'food', p: 'tomato' }, at)).toBe('raw:tomato');
    expect(heldPic({ t: 'food', p: 'boil(tomato+)' }, at)).toBe('raw:tomato');
    expect(heldPic({ t: 'food', p: 'burnt' }, at)).toBe('burnt');
    expect(heldPic({ t: 'plate', c: [] }, at)).toBe('ware:plate');
    expect(heldPic({ t: 'plate', c: [], d: 2 }, at)).toBe('ware:plate');
    expect(heldPic({ t: 'plate', c: ['boil(tomato+)'] }, at)).toBe('tomato-soup');
    // 組到一半的披薩：用餅皮的圖
    expect(heldPic({ t: 'food', p: 'dough&tomato+' }, at)).toBe('raw:dough');
    expect(heldPic({ t: 'food', p: 'bake(dough&tomato+)' }, at)).toBe('raw:dough');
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
