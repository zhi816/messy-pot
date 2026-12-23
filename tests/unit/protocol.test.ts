import { describe, expect, it } from 'vitest';
import { CODE_ALPHABET, normalizeRoomCode, randomCode } from '../../src/shared/codes.ts';
import { LOGIN, loginKey, parseLogin } from '../../src/shared/login.ts';
import { DEFAULT_LOOK, parseLook } from '../../src/shared/look.ts';
import { parseName } from '../../src/shared/name.ts';
import { parseClientMsg } from '../../src/shared/protocol.ts';

describe('代碼', () => {
  it('沒有易混淆字元，長度正確，輸入寬鬆', () => {
    expect(CODE_ALPHABET).toHaveLength(31);
    expect(CODE_ALPHABET).not.toMatch(/[01ILO]/);
    for (let i = 0; i < 200; i++) expect(normalizeRoomCode(randomCode(4))).not.toBeNull();
    expect(normalizeRoomCode(' ab-c２ ')).toBe('ABC2');
    expect(normalizeRoomCode('AB0C')).toBeNull();
    expect(normalizeRoomCode('ABC')).toBeNull();
    expect(normalizeRoomCode('ABCDE')).toBeNull();
  });
});

describe('登入 ID', () => {
  it('大小寫、全形、前後空白都算同一個；一個字也行；空的、太長、中間有空白、有怪字元都不收', () => {
    expect(parseLogin(' Ａmy０1 ')).toBe('Amy01');
    expect(loginKey('Amy01')).toBe(loginKey('AMY01'));
    expect(parseLogin('小宇Yu2')).toBe('小宇Yu2');
    expect(parseLogin('小明')).toBe('小明');
    expect(parseLogin('a')).toBe('a');
    expect(parseLogin('一二三四五六七八九十甲乙')).toBe('一二三四五六七八九十甲乙');
    expect(parseLogin('  ')).toBeNull();
    expect(parseLogin('a'.repeat(LOGIN.max + 1))).toBeNull();
    for (const bad of [
      'a b',
      '小 明',
      'a/b',
      'a\u202eb',
      '<b>',
      '小明🍜',
      'a-b',
      'a_b',
      '小明！',
      'ㄒㄧㄠ',
      5,
      null,
    ])
      expect(parseLogin(bad as string), String(bad)).toBeNull();
  });
});

describe('暱稱', () => {
  it('清掉看不見的字元、依字形截斷', () => {
    expect(parseName('  小\u202e明\u0000 ')).toBe('小明');
    expect(parseName('👨‍👩‍👧'.repeat(3))).toBe('👨‍👩‍👧'.repeat(3));
    expect(parseName('一二三四五六七八九十一二三四')).toBe('一二三四五六七八九十一二');
    expect(parseName(' \n ')).toBeNull();
    expect(parseName(5)).toBeNull();
  });
});

describe('parseClientMsg', () => {
  const pid = '0f8fad5b-d9cb-469f-a165-70867728950e';
  const key = 'a'.repeat(43);
  it('接受正確訊息並清理內容', () => {
    const msg = parseClientMsg(
      JSON.stringify({ t: 'join', v: 1, pid, key, name: ' 宇 ', look: { hat: 99, skin: 2 }, junk: 1 }),
    );
    expect(msg).toEqual({ t: 'join', v: 1, pid, key, name: '宇', look: { ...DEFAULT_LOOK, skin: 2 } });
    expect(parseClientMsg('{"t":"mv","s":1,"k":0,"c":12}')).toEqual({ t: 'mv', s: 1, k: 0, c: 12 });
  });
  it('拒絕壞訊息，不丟例外', () => {
    for (const raw of [
      '',
      'null',
      '[]',
      '{',
      '{"t":"mv"}',
      '{"t":"mv","s":0,"k":0,"c":1}',
      '{"t":"mv","s":1.5,"k":0,"c":1}',
      '{"t":"mv","s":1,"k":0,"c":-1}',
      '{"t":"__proto__"}',
      '{"t":"join","v":1,"pid":"x","key":"y","name":"a"}',
      '{"t":"kick","seat":9}',
      `{"t":"pick","level":"${'x'.repeat(40)}"}`,
      `{"t":"start","x":"${'x'.repeat(5000)}"}`,
      new ArrayBuffer(4),
      undefined,
    ])
      expect(parseClientMsg(raw)).toBeNull();
  });
  it('外觀永遠完整且在範圍內', () => {
    expect(parseLook(null)).toEqual(DEFAULT_LOOK);
    expect(parseLook({ skin: -1, face: '1', hair: 2 })).toEqual({ ...DEFAULT_LOOK, hair: 2 });
  });
});
