import { normalizeRoomCode } from '../../../shared/codes.ts';
import { ROOM } from '../../../shared/config.ts';

/**
 * 房號欄裡打的或貼上的東西 → 格子裡要亮的字，最多四個；空白和連字號不算。
 * 貼上邀請網址就取裡面的房號；別的網址不收，不然會剩下 HTTP，變成一間不存在的房。
 */
export function roomField(raw: string): string {
  const invite = /\/r\/([^/?#\s]+)/.exec(raw);
  if (invite) return normalizeRoomCode(invite[1]!) ?? '';
  if (raw.includes('://')) return '';
  return [...raw.toUpperCase()]
    .filter((c) => !/^[\s-]+$/.test(c.normalize('NFKC')))
    .slice(0, ROOM.codeLength)
    .join('');
}
