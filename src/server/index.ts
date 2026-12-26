import { normalizeRoomCode, randomCode } from '../shared/codes.ts';
import { ROOM } from '../shared/config.ts';
import { parseLogin } from '../shared/login.ts';
import { lookFor, parseLook } from '../shared/look.ts';
import { parseName } from '../shared/name.ts';
import type { ErrorCode } from '../shared/protocol.ts';
import { type Credentials, readCredentials } from './auth.ts';
import { SERVER } from './config.ts';
import { signIn } from './db/logins.ts';
import { checkPlayer, loadProfile, savePlayer } from './db/players.ts';
import { checkOrigin, corsHeaders, HttpError, json, readBody } from './http.ts';
import { Limits, tooMany } from './limits.ts';
import { errorText, log } from './log.ts';
import { CLOSE_CODE, MISSING_HEADER } from './room/conn.ts';

export { GameRoom } from './room.ts';

/** 靜態檔由 assets 直接送出；只有 /api/* 與 /room/* 會進到這裡（wrangler.jsonc 的 run_worker_first） */
export default {
  async fetch(request, env): Promise<Response> {
    const url = new URL(request.url);
    const origin = checkOrigin(request, url, env);
    if (origin === 'deny') return json({ error: 'forbidden-origin' }, 403);
    const cors = origin === 'cross' ? corsHeaders(request) : undefined;
    if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: cors ?? {} });

    let response: Response;
    try {
      response = await route(request, env, url);
    } catch (err) {
      if (err instanceof HttpError)
        response = json({ ...err.detail, error: err.code }, err.status, err.headers);
      else {
        log('error', 'request-failed', { method: request.method, message: errorText(err) });
        response = json({ error: 'unavailable' }, 503);
      }
    }
    // 101 帶著 WebSocket，不能重新包裝；瀏覽器對 WebSocket 也不看 CORS 標頭
    if (cors && response.status !== 101) {
      for (const [name, value] of Object.entries(cors)) response.headers.set(name, value);
    }
    return response;
  },
} satisfies ExportedHandler<Env>;

async function route(request: Request, env: Env, url: URL): Promise<Response> {
  const limits = new Limits(env, request, url);
  const parts = url.pathname.split('/').filter(Boolean);
  if (parts[0] === 'room' && parts.length === 2) return joinRoom(request, env, url, limits, parts[1]!);
  if (parts[0] !== 'api') throw new HttpError(404, 'not-found');

  if (!(await limits.api())) throw tooMany();
  const path = parts.slice(1).join('/');
  switch (path) {
    case 'rooms':
      only(request, 'POST');
      return createRoom(env);
    case 'me':
      only(request, 'GET', 'PUT');
      return request.method === 'PUT' ? putMe(request, env) : getMe(request, env);
    case 'login':
      only(request, 'POST');
      return logIn(request, env, limits);
  }
  if (parts[1] === 'rooms' && parts.length === 3) {
    only(request, 'GET');
    return lookUpRoom(env, limits, parts[2]!);
  }
  throw new HttpError(404, 'not-found');
}

function only(request: Request, ...methods: string[]): void {
  if (!methods.includes(request.method)) throw new HttpError(405, 'method', { allow: methods.join(', ') });
}

// ───────── 房間 ─────────
const roomStub = (env: Env, code: string) => env.ROOMS.getByName(code, { locationHint: SERVER.region });

/** 網址裡的房號：寬鬆接受大小寫與全形，不合法回傳 null */
function roomCode(part: string): string | null {
  try {
    return normalizeRoomCode(decodeURIComponent(part));
  } catch {
    return null;
  }
}

async function createRoom(env: Env): Promise<Response> {
  for (let i = 0; i < SERVER.codeAttempts; i++) {
    const code = randomCode(ROOM.codeLength);
    if (await roomStub(env, code).claim(code)) return json({ code }, 201);
  }
  log('error', 'room-codes-exhausted');
  throw new HttpError(503, 'unavailable');
}

async function lookUpRoom(env: Env, limits: Limits, part: string): Promise<Response> {
  const code = roomCode(part);
  if (!code) throw new HttpError(400, 'bad-code');
  const status = await roomStub(env, code).status();
  if (!status.exists && !(await limits.guess())) throw tooMany();
  return json(status);
}

async function joinRoom(
  request: Request,
  env: Env,
  url: URL,
  limits: Limits,
  part: string,
): Promise<Response> {
  only(request, 'GET');
  if (request.headers.get('upgrade')?.toLowerCase() !== 'websocket') {
    throw new HttpError(426, 'websocket-only', { upgrade: 'websocket' });
  }
  if (!(await limits.join())) return refuse('rate-limit');
  const code = roomCode(part);
  if (!code) return (await limits.guess()) ? refuse('not-found') : refuse('rate-limit');
  const room = new URL(`/room/${code}`, url);
  const headers = new Headers(request.headers);
  headers.delete('x-try-open');
  const stub = roomStub(env, code);
  let response: Response;
  if (url.searchParams.get('open') === '1') {
    // 先直接試連既有房間（不經 status() 也不扣 API_LIMIT）；確定不存在（404）才扣開房額度並帶 ?open=1
    const probe = new Headers(headers);
    probe.set('x-try-open', '1');
    const first = await stub.fetch(new Request(room, { headers: probe }));
    if (first.status !== 404) response = first;
    else if (!(await limits.api())) return refuse('rate-limit');
    else {
      room.searchParams.set('open', '1');
      response = await stub.fetch(new Request(room, { headers }));
    }
  } else {
    response = await stub.fetch(new Request(room, { headers }));
  }
  if (response.headers.has(MISSING_HEADER)) await limits.guess();
  return response;
}

/** 瀏覽器讀不到 WebSocket 握手失敗的原因，所以先接受、說明、再關閉 */
function refuse(code: ErrorCode): Response {
  const { 0: client, 1: server } = new WebSocketPair();
  server.accept();
  server.send(JSON.stringify({ t: 'err', code }));
  server.close(CLOSE_CODE[code], code);
  return new Response(null, { status: 101, webSocket: client });
}

// ───────── 玩家 ─────────
async function credentials(request: Request): Promise<Credentials> {
  const who = await readCredentials(request);
  if (!who) throw new HttpError(401, 'unauthorized');
  return who;
}

async function authorize(request: Request, env: Env): Promise<string> {
  const check = await checkPlayer(env.DB, await credentials(request));
  if (check.status !== 'ok') throw new HttpError(401, 'unauthorized');
  return check.id;
}

async function profile(env: Env, id: string) {
  const found = await loadProfile(env.DB, id);
  if (!found) throw new HttpError(401, 'unauthorized');
  return found;
}

async function getMe(request: Request, env: Env): Promise<Response> {
  return json(await profile(env, await authorize(request, env)));
}

async function putMe(request: Request, env: Env): Promise<Response> {
  const who = await credentials(request);
  const body = await readBody(request);
  const name = parseName(body.name);
  if (!name) throw new HttpError(400, 'bad-name');
  const id = await savePlayer(env.DB, who, name, parseLook(body.look) ?? lookFor(who.id));
  if (!id) throw new HttpError(401, 'unauthorized');
  return json(await profile(env, id));
}

async function logIn(request: Request, env: Env, limits: Limits): Promise<Response> {
  const who = await credentials(request);
  const body = await readBody(request);
  const login = parseLogin(body.login);
  if (!login) throw new HttpError(400, 'bad-login');
  // 只有真的要換成別人的 ID 才算次數；問「有沒有人用」和重送自己的都不算
  const sure = { mine: body.mine === true, create: body.create === true };
  const result = await signIn(env.DB, who, login, sure, () => limits.guess());
  switch (result.status) {
    case 'ok':
      return json({ id: result.id, key: result.key, ...(await profile(env, result.id)) });
    case 'denied':
      throw new HttpError(401, 'unauthorized');
    case 'rate-limit':
      throw tooMany();
    case 'taken':
      throw new HttpError(409, 'taken', {}, { login: result.login, stars: result.stars });
    default:
      throw new HttpError(409, result.status);
  }
}
