import { describe, expect, it } from 'vitest';
import { clearArea, keyboardOpen, pinned } from '../../../src/client/play/model/keyboard.ts';

const none = { top: 0, right: 0, bottom: 0, left: 0 };

describe('打字時看得到的那一塊', () => {
  it('橫的手機：鍵盤上面剩一條，左右讓開瀏海', () => {
    const phone = { w: 852, h: 393, turned: false, safe: { top: 0, right: 59, bottom: 21, left: 59 } };
    expect(clearArea({ x: 0, y: 0, w: 852, h: 150 }, phone)).toEqual({ x: 59, y: 0, w: 734, h: 150 });
    // iPhone 自己把頁面往上推過：跟著往下移，才會在看得到的地方
    expect(clearArea({ x: 0, y: 120, w: 852, h: 150 }, phone)).toMatchObject({ y: 120, h: 150 });
  });

  it('手機鎖直向、轉 90° 玩：鍵盤蓋住右半邊，剩下左邊那塊', () => {
    const phone = { w: 760, h: 393, turned: true, safe: { ...none, left: 59 } };
    expect(clearArea({ x: 0, y: 0, w: 393, h: 430 }, phone)).toEqual({ x: 59, y: 0, w: 371, h: 393 });
  });

  it('網址列收放不算鍵盤', () => {
    expect(keyboardOpen(340, 393)).toBe(false);
    expect(keyboardOpen(166, 393)).toBe(true);
  });

  it('搬過去的位置每一項都帶 px：少了單位，整列會縮在左上角、字被切掉', () => {
    expect(pinned({ x: 0, y: 12, w: 734, h: 143 })).toEqual({
      left: '0px',
      top: '12px',
      width: '734px',
      height: '143px',
    });
  });
});
