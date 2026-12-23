import type { Profile } from '../contract.ts';

const TIMEOUT_MS = 8000;

export type ApiResult =
  | { ok: true; body: Record<string, unknown> }
  /** status 0 = 沒連上（離線、逾時、回應不是 JSON）；error = 伺服器給的錯誤代碼，沒有就是空字串 */
  | { ok: false; status: number; error: string; body?: Record<string, unknown> };

export type Api = (
  method: 'GET' | 'PUT' | 'POST',
  path: string,
  who: Pick<Profile, 'id' | 'key'> | null,
  body?: unknown,
) => Promise<ApiResult>;

/** 呼叫伺服器。永遠不丟例外：離線是正常狀況，由呼叫端決定要不要重試 */
export function createApi(origin: () => string, send: typeof fetch): Api {
  return async (method, path, who, body) => {
    const stop = new AbortController();
    const timer = setTimeout(() => stop.abort(), TIMEOUT_MS);
    try {
      const headers: Record<string, string> = {};
      // 密鑰只放在標頭，不進網址，才不會留在瀏覽紀錄與伺服器紀錄
      if (who) headers.authorization = `Bearer ${who.id}.${who.key}`;
      if (body !== undefined) headers['content-type'] = 'application/json';
      const res = await send(origin() + path, {
        method,
        headers,
        signal: stop.signal,
        cache: 'no-store',
        ...(body === undefined ? {} : { body: JSON.stringify(body) }),
      });
      const data = (await res.json().catch(() => null)) as Record<string, unknown> | null;
      const reply = typeof data === 'object' ? data : null;
      if (!res.ok) {
        const error = typeof reply?.error === 'string' ? reply.error : '';
        return { ok: false, status: res.status, error, ...(reply ? { body: reply } : {}) };
      }
      return reply ? { ok: true, body: reply } : { ok: false, status: 0, error: '' };
    } catch {
      return { ok: false, status: 0, error: '' };
    } finally {
      clearTimeout(timer);
    }
  };
}
