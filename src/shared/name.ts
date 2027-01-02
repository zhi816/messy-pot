import { ROOM } from './config.ts';

/** 最長 12 個家庭 ZWJ 表情符號（👨‍👩‍👧‍👦，每個 11 UTF-16 code units） */
const MAX_UTF16_LENGTH = 132;

/** 暱稱：去掉控制字元與前後空白，依「看得到的字」截斷。空的回傳 null。 */
export function parseName(input: unknown): string | null {
  if (typeof input !== 'string') return null;
  const clean = input
    .slice(0, 512)
    .normalize('NFC')
    // 控制字元、軟連字號、雙向控制、零寬空白／不連接（保留 U+200D ZWJ 以免拆壞 emoji）
    .replace(/[\p{Cc}\u00ad\u200b\u200c\u200e\u200f\u202a-\u202e\u2060-\u2069\ufeff]/gu, '')
    .replace(/\s+/g, ' ')
    .trim();
  const kept = [...new Intl.Segmenter('zh-Hant', { granularity: 'grapheme' }).segment(clean)]
    .slice(0, ROOM.nameMaxLength)
    .map((s) => s.segment);
  // 若超過 UTF-16 上限就從尾巴少留幾個字，不要整串拒絕
  let name = kept.join('').trim();
  while (name.length > MAX_UTF16_LENGTH && kept.length > 0) {
    kept.pop();
    name = kept.join('').trim();
  }
  return name.length > 0 ? name : null;
}
