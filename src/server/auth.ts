import { PLAYER_ID, PLAYER_KEY } from '../shared/protocol.ts';

/** 匿名身分：ID 說「我是誰」，密鑰證明是本人。伺服器只存密鑰的雜湊。 */
export interface Credentials {
  id: string;
  key: string;
  keyHash: string;
}

const encoder = new TextEncoder();

export async function sha256(text: string): Promise<string> {
  const digest = await crypto.subtle.digest('SHA-256', encoder.encode(text));
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, '0')).join('');
}

/** 比對時間不隨「前面幾個字相同」而變，避免被逐字猜出來 */
export function sameSecret(a: string, b: string): boolean {
  const x = encoder.encode(a);
  const y = encoder.encode(b);
  return x.byteLength === y.byteLength && crypto.subtle.timingSafeEqual(x, y);
}

/** 32 個隨機位元組的 base64url，格式同客戶端產生的密鑰 */
export function randomSecret(): string {
  const bytes = crypto.getRandomValues(new Uint8Array(32));
  return btoa(String.fromCharCode(...bytes))
    .replaceAll('+', '-')
    .replaceAll('/', '_')
    .replaceAll('=', '');
}

/** Authorization: Bearer <id>.<key>；格式不對回傳 null */
export async function readCredentials(request: Request): Promise<Credentials | null> {
  const match = /^Bearer ([^.\s]{1,64})\.([^.\s]{1,64})$/.exec(request.headers.get('authorization') ?? '');
  const [, id = '', key = ''] = match ?? [];
  if (!PLAYER_ID.test(id) || !PLAYER_KEY.test(key)) return null;
  return { id, key, keyHash: await sha256(key) };
}
