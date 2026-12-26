import { describe, expect, it } from 'vitest';
import { DEFAULT_LOOK, LOOK_OPTIONS, parseLook, randomLook, shuffleLook } from '../../src/shared/look.ts';

describe('造型裡的角色', () => {
  it('以前存的造型沒有角色這一欄：照舊是自己搭配的樣子，不會被換掉', () => {
    const { who: _, ...old } = { ...DEFAULT_LOOK, hat: 3 };
    expect(parseLook(old)).toEqual({ ...DEFAULT_LOOK, hat: 3, who: 0 });
    expect(parseLook({ ...DEFAULT_LOOK, who: LOOK_OPTIONS.who })?.who ?? 0).toBe(0);
  });
  it('第一次來的人拿到一個做好的公仔', () => {
    for (let i = 0; i < 40; i++) expect(randomLook(Math.random).who).toBeGreaterThan(0);
  });
  it('公仔按隨機一定換到別的公仔；自己搭配的按隨機還是自己搭配', () => {
    for (let who = 1; who < LOOK_OPTIONS.who; who++)
      for (let i = 0; i < 20; i++) {
        const next = shuffleLook({ ...DEFAULT_LOOK, who }, Math.random).who;
        expect(next).not.toBe(who);
        expect(next).toBeGreaterThan(0);
      }
    expect(shuffleLook(DEFAULT_LOOK, Math.random).who).toBe(0);
  });
});
