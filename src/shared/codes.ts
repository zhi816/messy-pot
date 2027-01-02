import { ROOM } from './config.ts';

/** 避開易混淆字元 0/O、1/I/L（docs/tech/ARCHITECTURE.md §2） */
export const CODE_ALPHABET = '23456789ABCDEFGHJKMNPQRSTUVWXYZ';

/** 產生隨機代碼。用 crypto 並捨棄會造成偏差的位元組。 */
export function randomCode(length: number): string {
  const limit = 256 - (256 % CODE_ALPHABET.length);
  let out = '';
  while (out.length < length) {
    for (const byte of crypto.getRandomValues(new Uint8Array(length * 2))) {
      if (byte < limit && out.length < length) out += CODE_ALPHABET[byte % CODE_ALPHABET.length];
    }
  }
  return out;
}

/** 使用者輸入 → 標準房號：去空白與連字號、轉大寫；逐字檢查，拒絕會展開成多個字元的輸入。不合法回傳 null。 */
export function normalizeRoomCode(input: string): string | null {
  let code = '';
  for (const raw of input) {
    const norm = raw.normalize('NFKC').toUpperCase();
    if (/^[\s-]+$/.test(norm)) continue;
    if (norm.length !== 1 || !CODE_ALPHABET.includes(norm)) return null;
    code += norm;
  }
  return code.length === ROOM.codeLength ? code : null;
}
