import { describe, expect, it } from 'vitest';
import { CAST_SIZE, lookFor, parseLook, randomLook, shuffleLook } from '../../src/shared/look.ts';

const ID = '0f8fad5b-d9cb-469f-a165-70867728950e';
/** 0.1.3 存的樣子：自己搭配的小廚師 */
const OLD = { skin: 2, face: 1, hair: 3, hairColor: 0, hat: 4, hatColor: 1, apron: 5, extra: 1, who: 0 };
const everyone = Array.from({ length: CAST_SIZE }, (_, i) => i + 1);

describe('造型只剩八個角色', () => {
  it('舊的小廚師（who = 0 或沒有角色這一欄）和亂填的都不算數', () => {
    const { who: _, ...older } = OLD;
    for (const bad of [OLD, older, null, 'x', {}, { who: CAST_SIZE + 1 }, { who: 1.5 }, { who: '2' }])
      expect(parseLook(bad), JSON.stringify(bad)).toBeNull();
    expect(parseLook({ ...OLD, who: 3 })).toEqual({ who: 3 });
  });

  it('沒選過的人照玩家 ID 固定分到一個，八個都分得到', () => {
    expect(lookFor(ID)).toEqual(lookFor(ID));
    const got = new Set(Array.from({ length: 200 }, (_, i) => lookFor(`${ID}-${i}`).who));
    expect([...got].sort()).toEqual(everyone);
  });

  it('第一次來的人拿到八個裡的一個', () => {
    expect(new Set(everyone.map((_, i) => randomLook(() => i / CAST_SIZE).who)).size).toBe(CAST_SIZE);
    expect(randomLook(() => 0.999999).who).toBe(CAST_SIZE);
  });

  it('按隨機一定換到別的角色', () => {
    for (const who of everyone)
      for (let i = 0; i < 20; i++) {
        const next = shuffleLook({ who }, () => i / 20);
        expect(next.who).not.toBe(who);
        expect(parseLook(next)).toEqual(next);
      }
  });
});
