import { SERVER } from './config.ts';

/** 帶 HTTP 狀態碼的錯誤；路由最外層會轉成 { error } */
export class HttpError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    readonly headers: Record<string, string> = {},
    /** 畫面要一起顯示的內容 */
    readonly detail: Record<string, unknown> = {},
  ) {
    super(code);
  }
}

export function json(body: unknown, status = 200, headers: Record<string, string> = {}): Response {
  return Response.json(body, {
    status,
    headers: { 'cache-control': 'no-store', 'x-content-type-options': 'nosniff', ...headers },
  });
}

/** 讀取 JSON 物件。邊讀邊算大小，超過上限就停，不把整包讀進記憶體 */
export async function readBody(request: Request): Promise<Record<string, unknown>> {
  const declared = Number(request.headers.get('content-length') ?? 0);
  if (declared > SERVER.maxBodyBytes) throw new HttpError(413, 'too-large');
  const chunks: Uint8Array[] = [];
  let size = 0;
  if (request.body) {
    for await (const chunk of request.body as ReadableStream<Uint8Array>) {
      size += chunk.byteLength;
      if (size > SERVER.maxBodyBytes) throw new HttpError(413, 'too-large');
      chunks.push(chunk);
    }
  }
  const bytes = new Uint8Array(size);
  let at = 0;
  for (const chunk of chunks) {
    bytes.set(chunk, at);
    at += chunk.byteLength;
  }
  try {
    const value: unknown = JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(bytes));
    if (typeof value === 'object' && value !== null && !Array.isArray(value)) {
      return value as Record<string, unknown>;
    }
  } catch {
    // 落到下面一起回報
  }
  throw new HttpError(400, 'bad-json');
}

// ───────── 來源檢查 ─────────
const isLoopback = (host: string) =>
  host === 'localhost' || host.endsWith('.localhost') || host === '127.0.0.1' || host === '[::1]';
/** 開發時用手機連同一個區網的 vite */
const isPrivate = (host: string) =>
  /^(10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)/.test(host) || host.endsWith('.local');

export const isLocal = (url: URL): boolean => isLoopback(url.hostname);

function parseUrl(text: string): URL | null {
  try {
    return new URL(text);
  } catch {
    return null;
  }
}

/** 其他允許的前端網址（以後前端搬到 Cloudflare Pages 時用），逗號分隔。沒設定就是空的 */
function extraOrigins(env: Env): string[] {
  const raw = (env as { ALLOWED_ORIGINS?: unknown }).ALLOWED_ORIGINS;
  return typeof raw === 'string'
    ? raw
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean)
    : [];
}

/**
 * 別的網站不能拿玩家的瀏覽器來連我們的房間或呼叫 API。
 * 回傳 same：同源或非瀏覽器；cross：允許的跨來源（要加 CORS 標頭）；deny：拒絕。
 */
export function checkOrigin(request: Request, url: URL, env: Env): 'same' | 'cross' | 'deny' {
  const header = request.headers.get('origin');
  if (header === null) return request.headers.get('sec-fetch-site') === 'cross-site' ? 'deny' : 'same';
  const origin = parseUrl(header);
  if (!origin) return 'deny'; // 例如 'null'（沙盒 iframe）
  if (origin.host === url.host) return 'same';
  if (extraOrigins(env).includes(origin.origin)) return 'cross';
  // vite 開發伺服器（5173）代理到 wrangler（8787）。正式網域不會進到這裡
  if (isLocal(url) && (isLoopback(origin.hostname) || isPrivate(origin.hostname))) return 'cross';
  return 'deny';
}

export const corsHeaders = (request: Request): Record<string, string> => ({
  'access-control-allow-origin': request.headers.get('origin') ?? '',
  'access-control-allow-methods': 'GET, PUT, POST',
  'access-control-allow-headers': 'authorization, content-type',
  'access-control-max-age': '86400',
  vary: 'origin',
});
