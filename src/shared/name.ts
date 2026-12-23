import { ROOM } from './config.ts';

/** 暱稱：去掉控制字元與前後空白，依「看得到的字」截斷。空的回傳 null。 */
export function parseName(input: unknown): string | null {
  if (typeof input !== 'string') return null;
  const clean = input
    .slice(0, 200)
    .normalize('NFC')
    // 控制字元、雙向控制、零寬空白（保留 ZWJ 以免拆壞 emoji）
    .replace(/[\p{Cc}\u200b\u200e\u200f\u202a-\u202e\u2060-\u2069\ufeff]/gu, '')
    .replace(/\s+/g, ' ')
    .trim();
  const chars = [...new Intl.Segmenter('zh-Hant', { granularity: 'grapheme' }).segment(clean)];
  const name = chars
    .slice(0, ROOM.nameMaxLength)
    .map((s) => s.segment)
    .join('')
    .trim();
  return name.length > 0 && name.length <= 80 ? name : null;
}
