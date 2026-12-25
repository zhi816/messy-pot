import { describe, expect, it } from 'vitest';
import { CODE_ALPHABET, normalizeRoomCode, randomCode } from '../../src/shared/codes.ts';
import { ROOM } from '../../src/shared/config.ts';
import { LOGIN, loginKey, parseLogin } from '../../src/shared/login.ts';
import { parseName } from '../../src/shared/name.ts';

/**
 * DS3：暱稱、登入 ID、房號的輸入處理邊界（補 protocol.test.ts 沒測到的）。
 * 規則見 src/shared/name.ts、login.ts、codes.ts 的註解與 ADR-0024。
 * normalizeRoomCode 只收文字，依 DS3 說明不測非文字輸入。
 */

const notText: unknown[] = [undefined, null, 0, 42, true, {}, [], Symbol('input'), new String('abc')];

describe('暱稱 parseName', () => {
  it('正常輸入：清掉前後空白，中間多個空白收成一個（含全形空白）；控制字元直接移除；NFC 正規化', () => {
    expect(parseName('  小宇  ')).toBe('小宇');
    expect(parseName('小宇   Yu')).toBe('小宇 Yu');
    expect(parseName('小　宇  Yu')).toBe('小 宇 Yu');
    expect(parseName('小宇\tYu')).toBe('小宇Yu');
    expect(parseName('小宇\n\nYu')).toBe('小宇Yu');
    expect(parseName('  e\u0301  ')).toBe('é');
    expect(parseName('  小宇 Yu2  ')).toBe('小宇 Yu2');
  });

  it('長度上限：剛好 12 個字留下，13 個字截成前 12 個', () => {
    const max = ROOM.nameMaxLength;
    expect(max).toBe(12);
    expect(parseName('一'.repeat(max))).toBe('一'.repeat(max));
    expect(parseName('一'.repeat(max + 1))).toBe('一'.repeat(max));
    expect(parseName('a'.repeat(max))).toBe('a'.repeat(max));
    expect(parseName('a'.repeat(max + 1))).toBe('a'.repeat(max));
    expect(parseName('一二三四五六七八九十甲乙丙')).toBe('一二三四五六七八九十甲乙');
  });

  it('表情符號算一個看得到的字：一般 emoji、旗幟、ZWJ emoji 都一樣', () => {
    expect(parseName('😀'.repeat(12))).toBe('😀'.repeat(12));
    expect(parseName('😀'.repeat(13))).toBe('😀'.repeat(12));
    expect(parseName('🇹🇼'.repeat(12))).toBe('🇹🇼'.repeat(12));
    expect(parseName('👩‍💻'.repeat(12))).toBe('👩‍💻'.repeat(12));
    expect(parseName('🧑‍🍳'.repeat(3))).toBe('🧑‍🍳'.repeat(3));
  });

  it('家庭 ZWJ emoji 也是 12 個看得到的字以內，應該收（目前會失敗）', () => {
    const fam = '👨‍👩‍👧‍👦';
    // 8 個家庭 emoji 只有 8 個看得到的字，遠低於上限 12
    expect(parseName(fam.repeat(8))).toBe(fam.repeat(8));
    expect(parseName(fam.repeat(12))).toBe(fam.repeat(12));
  });

  it('看不見的控制字元、雙向控制、零寬空白拿掉；ZWJ 留著', () => {
    expect(parseName('小\u0007宇\u0085')).toBe('小宇');
    expect(parseName('小\u200b宇\u200e\u200f\u202a\u2060\ufeff')).toBe('小宇');
    expect(parseName('小\u202e宇\u2066\u2069')).toBe('小宇');
    expect(parseName('小\u200d宇')).toBe('小\u200d宇');
    expect(parseName('😀\u200d😀')).toBe('😀\u200d😀');
  });

  it('只在空白或控制字元中間的零寬不連接字元（U+200C）也應該拿掉（目前會失敗）', () => {
    expect(parseName('小\u200c明')).toBe('小明');
    expect(parseName('\u200c')).toBeNull();
  });

  it('空的、只有空白、非文字回傳 null', () => {
    for (const s of ['', ' ', '\n\t', '\u3000', '\u200b\u0000', ' \n\t　 ']) {
      expect(parseName(s), JSON.stringify(s)).toBeNull();
    }
    for (const v of notText) expect(parseName(v)).toBeNull();
  });
});

describe('登入 ID parseLogin 與 loginKey', () => {
  it('正常輸入：全形轉半形、前後空白（含全形）忽略，大小寫照原樣；loginKey 不分大小寫', () => {
    expect(parseLogin('  小明Yu2  ')).toBe('小明Yu2');
    expect(parseLogin('　ＡＢＣ１２３　')).toBe('ABC123');
    expect(parseLogin('aBc')).toBe('aBc');
    expect(loginKey('aBc')).toBe('abc');
    expect(loginKey(parseLogin('ＡＢＣ')!)).toBe(loginKey('abc'));
  });

  it('長度：1 個字可以，12 個字剛好，超過 13 個字不收', () => {
    expect(LOGIN).toEqual({ min: 1, max: 12 });
    expect(parseLogin('A')).toBe('A');
    expect(parseLogin('Ａ'.repeat(12))).toBe('A'.repeat(12));
    expect(parseLogin('Ａ'.repeat(13))).toBeNull();
    expect(parseLogin('一'.repeat(12))).toBe('一'.repeat(12));
    expect(parseLogin('一'.repeat(13))).toBeNull();
    expect(parseLogin('A1'.repeat(6))).toBe('A1'.repeat(6));
    expect(parseLogin('1234567890123')).toBeNull();
  });

  it('中間有空白、符號、表情、注音或不是中英數的字都不收', () => {
    for (const bad of [
      'A B',
      '小明\u3000Yu',
      '小明\tYu',
      'A+B',
      'A.B',
      'A＝B',
      'A-B',
      'A_B',
      'A!B',
      'A😀',
      '😀A',
      'かなA',
      '한글A',
      'ㄅA',
      'café',
    ]) {
      expect(parseLogin(bad), bad).toBeNull();
    }
  });

  it('繁體和簡體算不同的 ID', () => {
    expect(parseLogin('臺灣')).toBe('臺灣');
    expect(parseLogin('台湾')).toBe('台湾');
    expect(loginKey('臺灣')).not.toBe(loginKey('台湾'));
    expect(loginKey('臺灣')).not.toBe(loginKey('台灣'));
  });

  it('空的、只有空白、非文字回傳 null', () => {
    for (const s of ['', ' ', '　', '\n\t', '\u200b', ' \u3000 ']) {
      expect(parseLogin(s), JSON.stringify(s)).toBeNull();
    }
    for (const v of notText) expect(parseLogin(v)).toBeNull();
  });
});

describe('房號 normalizeRoomCode 與 randomCode', () => {
  it('小寫、空白、連字號、全形都認得，回傳標準大寫房號', () => {
    expect(normalizeRoomCode('k7qm')).toBe('K7QM');
    expect(normalizeRoomCode(' k7-qm ')).toBe('K7QM');
    expect(normalizeRoomCode('K 7-Q M')).toBe('K7QM');
    expect(normalizeRoomCode('ｋ７－ｑｍ')).toBe('K7QM');
    expect(normalizeRoomCode('K7QM')).toBe('K7QM');
    expect(normalizeRoomCode('  K-7-Q-M  ')).toBe('K7QM');
  });

  it('長度一定要 4：剛好 4 個字可以，少一個或多一個都不收', () => {
    expect(ROOM.codeLength).toBe(4);
    expect(normalizeRoomCode('K7QM')).toBe('K7QM');
    expect(normalizeRoomCode('A B C 2')).toBe('ABC2');
    expect(normalizeRoomCode('K7Q')).toBeNull();
    expect(normalizeRoomCode('K7QMX')).toBeNull();
    expect(normalizeRoomCode('K-7-Q')).toBeNull();
    expect(normalizeRoomCode('K 7 Q M X')).toBeNull();
  });

  it('容易看錯的 0、O、1、I、L 和其他不在字母表的字元不收', () => {
    for (const bad of [
      'AB0C',
      'ABOC',
      'AB1C',
      'ABIC',
      'ABLC',
      'ab0c',
      'aboc',
      'ab1c',
      'abic',
      'ablc',
      'AB#C',
      'AB@C',
      'AB!C',
      'ABéC',
      'AB😂',
    ]) {
      expect(normalizeRoomCode(bad), bad).toBeNull();
    }
  });

  it('不在字母表、但大寫或 NFKC 會展開成字母的字元也不應該被收成合法房號（目前會失敗）', () => {
    expect(normalizeRoomCode('ß23')).toBeNull();
    expect(normalizeRoomCode('ﬆ23')).toBeNull();
  });

  it('空的、只有空白或連字號回傳 null', () => {
    for (const s of ['', ' ', '　', '\n\t', '-', ' - -- ']) {
      expect(normalizeRoomCode(s), JSON.stringify(s)).toBeNull();
    }
  });

  it('randomCode：長度正確、每個字都在字母表裡、沒有易混淆字元', () => {
    for (const len of [0, 1, 4, 7, ROOM.codeLength, 12]) {
      for (let i = 0; i < 80; i++) {
        const code = randomCode(len);
        expect(code).toHaveLength(len);
        for (const ch of code) {
          expect(CODE_ALPHABET.includes(ch), ch).toBe(true);
          expect(/[01ILO]/.test(ch), ch).toBe(false);
        }
      }
    }
    expect(randomCode(0)).toBe('');
  });
});
