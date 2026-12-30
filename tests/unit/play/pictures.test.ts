import { describe, expect, it } from 'vitest';
import { cover } from '../../../src/client/play/model/bubbles.ts';
import { hardOf, menuOf } from '../../../src/client/play/model/hud.ts';
import {
  heldPic,
  layOut,
  levelPics,
  newDishes,
  PhotoQueue,
  photoSize,
  scenePic,
  signatureOf,
} from '../../../src/client/play/model/pictures.ts';
import { LEVELS, levelsOf, VENUES } from '../../../src/shared/levels/index.ts';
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

describe('小圖拍的順序', () => {
  const all = (q: PhotoQueue) => q.next(99);
  it('等在畫面上的先拍，再來是下一關要用的，選關縮圖最後', () => {
    const q = new PhotoQueue();
    for (const k of ['scene:4-1', 'star:on', 'scene:4-2', 'body:2']) q.want(k);
    q.want('tomato-soup', true);
    q.want('face:3');
    expect(all(q)).toEqual(['star:on', 'body:2', 'face:3', 'tomato-soup', 'scene:4-1', 'scene:4-2']);
    expect(q.take()).toBe('star:on');
    expect(q.size).toBe(5);
  });
  it('排隊中又被要一次就移到前面；只是先準備的不會插隊，也不會重複', () => {
    const q = new PhotoQueue();
    for (const k of ['scene:4-1', 'scene:4-2', 'coin']) q.want(k);
    q.want('scene:4-2', true);
    expect(all(q)).toEqual(['coin', 'scene:4-1', 'scene:4-2']);
    q.want('scene:4-2');
    expect(all(q)).toEqual(['coin', 'scene:4-2', 'scene:4-1']);
  });
  it('拍過的不再拍，換了模型才重拍', () => {
    const q = new PhotoQueue();
    q.want('coin');
    q.take();
    q.want('coin');
    q.want('coin', true);
    expect(q.size).toBe(0);
    q.retake('coin');
    q.retake('coin');
    expect(all(q)).toEqual(['coin']);
  });
});

describe('小圖', () => {
  it('手上的東西：食材、半成品、裝好的菜、空盤、髒盤、燒焦', () => {
    // 1-5 重設計後改為 bowl 為主容器，改用盤裝的 4-1 測空盤與髒盤
    const at = level('4-1');
    expect(heldPic({ t: 'food', p: 'tomato' }, at)).toBe('raw:tomato');
    expect(heldPic({ t: 'food', p: 'boil(tomato+)' }, at)).toBe('raw:tomato');
    expect(heldPic({ t: 'food', p: 'burnt' }, at)).toBe('burnt');
    expect(heldPic({ t: 'plate', c: [] }, at)).toBe('ware:plate');
    expect(heldPic({ t: 'plate', c: [], d: 2 }, at)).toBe('dirty:plate');
    expect(heldPic({ t: 'plate', c: [], d: 2 }, at)).not.toBe(heldPic({ t: 'plate', c: [] }, at));
    expect(heldPic({ t: 'plate', c: ['boil(tomato+)'] }, { ...at, cycle: [['tomato-soup']] })).toBe(
      'tomato-soup',
    );
    expect(heldPic({ t: 'plate', c: [], k: 'bowl' }, level('1-4'))).toBe('ware:bowl');
    expect(heldPic({ t: 'plate', c: [], d: 1, k: 'bowl' }, level('1-4'))).toBe('dirty:bowl');
    // 組到一半的披薩：用餅皮的圖
    expect(heldPic({ t: 'food', p: 'dough&tomato+' }, at)).toBe('raw:dough');
    expect(heldPic({ t: 'food', p: 'bake(dough&tomato+)' }, at)).toBe('raw:dough');
  });
  it.each(LEVELS.map((l) => [l.id, l] as const))('%s 手上拿得到的東西都在開局前拍好', (_, l) => {
    const ready = new Set(levelPics(l, [{ who: 1 }]));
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

describe('幾張小圖一起拍', () => {
  const sizes = levelPics(LEVELS[5]!, []).map(photoSize);
  it('排在畫布裡，互不重疊，照順序', () => {
    const boxes = layOut(sizes, 667, 375);
    expect(boxes.length).toBeGreaterThanOrEqual(2);
    for (const [i, a] of boxes.entries()) {
      expect([a.w, a.h]).toEqual(sizes[i]);
      expect(a.x + a.w).toBeLessThanOrEqual(667);
      expect(a.y + a.h).toBeLessThanOrEqual(375);
      for (const b of boxes.slice(i + 1)) expect(cover(a, b)).toBe(0);
    }
  });
  it('畫布連一張都放不下就先不拍', () => {
    expect(layOut([[300, 200]], 200, 100)).toEqual([]);
    expect(layOut([], 667, 375)).toEqual([]);
  });
  it('關卡縮圖是橫的', () => {
    const [w, h] = photoSize(scenePic(LEVELS[0]!));
    expect(w / h).toBe(1.5);
  });
});
