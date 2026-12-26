import { describe, expect, it, vi } from 'vitest';
import type { PageEvent } from '../../../src/client/net/env.ts';
import type { ApiResult } from '../../../src/client/platform/api.ts';
import { createApi } from '../../../src/client/platform/api.ts';
import { type Store, safeStore } from '../../../src/client/platform/storage.ts';
import { createWebPlatform, SETTLE_MS, type WebParts } from '../../../src/client/platform/web.ts';
import { DEFAULT_LOOK } from '../../../src/shared/look.ts';
import { PLAYER_ID, PLAYER_KEY } from '../../../src/shared/protocol.ts';
import { World } from '../net/harness.ts';

const flush = async () => {
  for (let i = 0; i < 30; i++) await Promise.resolve();
};

const memoryStore = (): Store & { map: Map<string, string> } => {
  const map = new Map<string, string>();
  return { map, get: (k) => map.get(k) ?? null, set: (k, v) => void map.set(k, v) };
};

const record = (level: string, stars: number, score: number) => ({
  level,
  stars,
  score,
  crew: 2,
  mates: ['小明'],
});

const fail = (status: number, error = ''): ApiResult => ({ ok: false, status, error });
const ok = (body: Record<string, unknown>): ApiResult => ({ ok: true, body });

type Call = { method: string; path: string; who: string | null; body: unknown };

/** 假的 /api：記住呼叫，依照 answer 回應 */
interface FakeApi {
  online: boolean;
  me: Record<string, unknown> & { records: unknown[] };
  answer: ((c: Call) => ApiResult | Promise<ApiResult>) | null;
}

/** prepare：平台一建立就會登記，伺服器的狀況要先設好 */
function setup(over: Partial<WebParts> = {}, prepare: (server: FakeApi) => void = () => {}) {
  const world = new World();
  const calls: Call[] = [];
  const pageFns = new Set<(e: PageEvent) => void>();
  const server: FakeApi = {
    online: true,
    me: { name: '宇', look: DEFAULT_LOOK, login: null, records: [] },
    answer: null,
  };
  prepare(server);
  const store = memoryStore();
  let at = 'https://pot.test/';
  const parts: Partial<WebParts> = {
    store,
    bytes: (n) => crypto.getRandomValues(new Uint8Array(n)),
    timers: world.device(0, 0, 1),
    page: {
      hidden: () => false,
      listen: (fn) => {
        pageFns.add(fn);
        return () => pageFns.delete(fn);
      },
    },
    api: async (method, path, who, body) => {
      const call = { method, path, who: who ? `${who.id}.${who.key}` : null, body };
      calls.push(call);
      if (!server.online) return fail(0);
      if (server.answer) return server.answer(call);
      if (method === 'PUT') Object.assign(server.me, body);
      return { ok: true, body: structuredClone(server.me) };
    },
    invite: {
      location: () => new URL(at),
      replaceUrl: (url) => {
        at = new URL(url, at).href;
      },
      navigator: () => ({}),
      legacyCopy: () => false,
    },
    ...over,
  };
  const run = async (ms: number) => {
    await flush();
    world.run(ms);
    await flush();
  };
  return {
    platform: createWebPlatform(parts),
    again: () => createWebPlatform(parts),
    calls,
    server,
    store,
    run,
    fire: (e: PageEvent) => {
      for (const fn of pageFns) fn(e);
    },
    url: () => at,
  };
}

/** 改完名字或外觀，停手夠久、已經上傳了 */
const SETTLED = SETTLE_MS + 200;

describe('身分', () => {
  it('第一次開啟就有合格的身分，馬上能用；背景登記成訪客，成績才有地方存', async () => {
    const t = setup();
    const me = t.platform.identity.profile.value;
    expect(me.id).toMatch(PLAYER_ID);
    expect(me.id[14]).toBe('4');
    expect(me.key).toMatch(PLAYER_KEY);
    expect(t.platform.identity.named.value).toBe(false);
    await t.run(100_000);
    expect(t.calls).toMatchObject([{ method: 'PUT', path: '/api/me', who: `${me.id}.${me.key}` }]);
    expect(t.platform.saves.login.value).toBeNull();
    expect(t.again().identity.profile.value).toEqual(me);
  });

  it('改名立刻生效，停手後才上傳一次；重新載入後沒有改動就只下載', async () => {
    const t = setup();
    await t.run(0);
    t.platform.identity.update({ name: ' 宇 ' });
    t.platform.identity.update({ look: { ...DEFAULT_LOOK, hat: 3 } });
    expect(t.platform.identity.profile.value).toMatchObject({ name: '宇', look: { hat: 3 } });
    expect(t.platform.identity.named.value).toBe(true);
    await t.run(SETTLED);
    expect(t.calls).toHaveLength(2);
    expect(t.calls[1]).toMatchObject({ method: 'PUT', body: { name: '宇', look: { hat: 3 } } });
    t.again();
    await t.run(0);
    expect(t.calls.at(-1)!.method).toBe('GET');
  });

  it('空白名字不算取名', () => {
    const t = setup();
    t.platform.identity.update({ name: '  ' });
    expect(t.platform.identity.named.value).toBe(false);
  });

  it('儲存空間讀寫都丟錯時，照樣能玩、這次開啟期間記得住', async () => {
    const boom = () => {
      throw new Error('SecurityError');
    };
    const store = safeStore(boom);
    const t = setup({ store });
    t.platform.identity.update({ name: '阿宇' });
    await t.run(SETTLED);
    expect(t.server.me.name).toBe('阿宇');
    expect(store.get('profile')).toContain('阿宇');
  });

  it('存檔內容壞掉時重新產生，不當掉', () => {
    const t = setup();
    for (const bad of ['{', '5', 'null', '{"profile":{"id":"x"}}']) {
      for (const key of ['profile', 'records', 'login']) t.store.map.set(key, bad);
      expect(t.again().identity.profile.value.id).toMatch(PLAYER_ID);
    }
  });
});

describe('背景同步', () => {
  it('離線時退避重試，網路恢復立刻補上', async () => {
    const t = setup({}, (server) => {
      server.online = false;
    });
    await t.run(1000);
    expect(t.calls).toHaveLength(1);
    await t.run(2000);
    expect(t.calls).toHaveLength(2);
    await t.run(2500);
    expect(t.calls).toHaveLength(2); // 第二次要等 5 秒左右
    t.server.online = true;
    t.fire('online');
    await t.run(0);
    expect(t.calls).toHaveLength(3);
    await t.run(200_000);
    expect(t.calls).toHaveLength(3);
  });

  it('上傳途中又改名：不會漏掉後面那次', async () => {
    const t = setup();
    await t.run(0);
    let release: (r: ApiResult) => void = () => {};
    t.server.answer = () => new Promise((done) => (release = done));
    t.platform.identity.update({ name: '甲' });
    await t.run(SETTLED);
    t.platform.identity.update({ name: '乙' });
    t.server.answer = null;
    release(ok({ ...t.server.me, name: '甲' }));
    await t.run(SETTLED);
    expect(t.platform.identity.profile.value.name).toBe('乙');
    expect(t.server.me.name).toBe('乙');
  });

  it('下載時伺服器不認得我：重新登記，身分不變', async () => {
    const t = setup();
    await t.run(0);
    const { id } = t.platform.identity.profile.value;
    t.server.answer = (c) => (c.method === 'GET' ? fail(401, 'unauthorized') : ok({ ...t.server.me }));
    await t.platform.saves.refresh();
    expect(t.calls.map((c) => c.method)).toEqual(['PUT', 'GET', 'PUT']);
    expect(t.platform.identity.profile.value.id).toBe(id);
  });

  it('密鑰和伺服器記錄的不符：換成新的訪客繼續玩，只換一次', async () => {
    const t = setup({}, (server) => {
      server.answer = () => fail(401, 'unauthorized');
    });
    const before = t.platform.identity.profile.value;
    await t.run(100_000);
    const after = t.platform.identity.profile.value;
    expect(after).toMatchObject({ name: before.name, look: before.look });
    expect(after.id).not.toBe(before.id);
    expect(new Set(t.calls.map((c) => c.who)).size).toBe(2);
  });
});

describe('紀錄', () => {
  it('先比星數再比分數，只會變好；離線也看得到', async () => {
    const t = setup({}, (server) => {
      server.me.records = [record('a', 2, 100), record('b', 1, 50), { level: 'bad' }, null];
    });
    await t.run(SETTLED);
    t.server.me.records = [record('a', 1, 999), record('b', 1, 60), record('c', 0, 10)];
    await t.platform.saves.refresh();
    const got = (p = t.platform) =>
      [...p.saves.records.value.values()].map((r) => [r.level, r.stars, r.score]);
    const want = [
      ['a', 2, 100],
      ['b', 1, 60],
      ['c', 0, 10],
    ];
    expect(got()).toEqual(want);
    t.server.online = false;
    expect(got(t.again())).toEqual(want);
    const before = t.platform.saves.records.value;
    await t.platform.saves.refresh();
    expect(t.platform.saves.records.value).toBe(before);
  });
});

describe('登入 ID', () => {
  const other = { id: '11111111-1111-4111-8111-111111111111', key: 'k'.repeat(43), name: '老帳號' };
  const account = {
    ...other,
    look: DEFAULT_LOOK,
    login: 'yu',
    records: [record('a', 1, 10), record('b', 2, 20)],
  };
  const levels = (t: ReturnType<typeof setup>) =>
    [...t.platform.saves.records.value.values()].map((r) => `${r.level}${r.stars}`).sort();

  /** 照伺服器的規則回答 /api/login：沒登記 401、已登入 409、被用走 409 */
  function accounts(server: FakeApi) {
    const registered = new Set<string>();
    const logins = new Map<string, string>(); // 身分 → 登入 ID
    server.answer = (c) => {
      const who = c.who!;
      const [id, key] = who.split('.') as [string, string];
      const body = c.body as { login?: string; mine?: boolean; name?: string };
      if (c.path === '/api/me') {
        if (c.method === 'PUT') registered.add(who);
        if (!registered.has(who)) return fail(401, 'unauthorized');
        const mine = id === other.id ? account : { ...server.me, name: body?.name ?? server.me.name };
        return ok({ ...mine, login: logins.get(who) ?? null });
      }
      if (!registered.has(who)) return fail(401, 'unauthorized');
      const now = logins.get(who);
      if (body.login?.toLowerCase() === 'yu' && now !== 'yu') {
        if (!body.mine) return { ...fail(409, 'taken'), body: { login: 'Yu', stars: 5 } };
        registered.add(`${other.id}.${other.key}`);
        logins.set(`${other.id}.${other.key}`, 'yu');
        return ok(structuredClone(account));
      }
      if (now && now !== body.login) return fail(409, 'signed-in');
      logins.set(who, body.login!);
      return ok({ ...server.me, id, key, login: body.login });
    };
  }

  it('取一個沒人用的 ID：身分不變，剛改的名字不會被蓋掉', async () => {
    const t = setup({}, accounts);
    await t.run(0);
    const { id } = t.platform.identity.profile.value;
    t.platform.identity.update({ name: '新名字' });
    expect(await t.platform.saves.signIn(' NewId ')).toBe('ok');
    expect(t.calls.at(-1)).toMatchObject({ path: '/api/login', body: { login: 'NewId' } });
    expect(t.platform.identity.profile.value).toMatchObject({ id, name: '新名字' });
    expect(t.platform.saves.login.value).toBe('NewId');
    await t.run(SETTLED);
    expect(t.calls.at(-1)).toMatchObject({ method: 'PUT', body: { name: '新名字' } });
    t.server.online = false;
    expect(t.again().saves.login.value).toBe('NewId');
  });

  it('沒有人用過：先問要不要建立，確認後帶 create 再送一次', async () => {
    const t = setup();
    await t.run(0);
    t.server.answer = (c) =>
      (c.body as { create?: boolean }).create
        ? ok({ ...t.server.me, id: other.id, key: other.key, login: 'typo' })
        : fail(409, 'new');
    expect(await t.platform.saves.signIn('Typo')).toEqual({ ask: 'new' });
    expect(t.calls.at(-1)!.body).toEqual({ login: 'Typo' });
    expect(t.platform.saves.login.value).toBeNull();
    expect(await t.platform.saves.signIn('Typo', 'new')).toBe('ok');
    expect(t.calls.at(-1)!.body).toEqual({ login: 'Typo', create: true });
  });

  it('還沒登記的訪客：先登記再登入', async () => {
    const t = setup({}, (server) => {
      server.online = false;
    });
    await t.run(0);
    t.server.online = true;
    accounts(t.server);
    expect(await t.platform.saves.signIn('newid')).toBe('ok');
    expect(t.calls.slice(1).map((c) => c.path)).toEqual(['/api/login', '/api/me', '/api/login']);
  });

  it('有人用了：先問；選「是我」就換過去，兩邊紀錄每關留較好的', async () => {
    const t = setup({}, (server) => {
      server.me.records = [record('a', 3, 300)];
      accounts(server);
    });
    await t.run(0);
    const guest = t.platform.identity.profile.value;
    expect(await t.platform.saves.signIn('yu')).toEqual({ ask: 'mine', login: 'Yu', stars: 5 });
    expect(t.platform.identity.profile.value).toBe(guest);
    expect(t.platform.saves.login.value).toBeNull();
    expect(await t.platform.saves.signIn('YU', 'mine')).toBe('ok');
    expect(t.calls.at(-1)!.body).toEqual({ login: 'YU', mine: true });
    expect(t.platform.identity.profile.value).toMatchObject(other);
    expect(t.platform.identity.named.value).toBe(true);
    expect(levels(t)).toEqual(['a3', 'b2']);
    expect(t.again().identity.profile.value.id).toBe(other.id);
  });

  it('已登入時換另一個 ID：成功才換，而且不把原本那個 ID 的紀錄帶過去', async () => {
    const t = setup({}, (server) => {
      server.me.records = [record('a', 3, 300)];
      accounts(server);
    });
    await t.run(0);
    expect(await t.platform.saves.signIn('first')).toBe('ok');
    const first = t.platform.identity.profile.value;
    expect(await t.platform.saves.signIn('yu')).toEqual({ ask: 'mine', login: 'Yu', stars: 5 });
    // 玩家按了「不是我」：什麼都沒變
    expect(t.platform.identity.profile.value).toBe(first);
    expect(t.platform.saves.login.value).toBe('first');
    expect(levels(t)).toEqual(['a3']);
    expect(await t.platform.saves.signIn('yu', 'mine')).toBe('ok');
    expect(t.platform.saves.login.value).toBe('yu');
    expect(levels(t)).toEqual(['a1', 'b2']);
  });

  it('已登入時想取一個新的 ID：用新訪客去取，原本的帳號原封不動', async () => {
    const t = setup({}, (server) => {
      server.me.records = [record('a', 3, 300)];
      accounts(server);
    });
    await t.run(0);
    expect(await t.platform.saves.signIn('first')).toBe('ok');
    const first = t.platform.identity.profile.value;
    t.server.me.records = [];
    expect(await t.platform.saves.signIn('second')).toBe('ok');
    const second = t.platform.identity.profile.value;
    expect(second.id).not.toBe(first.id);
    expect(second).toMatchObject({ name: first.name, look: first.look });
    expect(t.platform.saves.login.value).toBe('second');
    expect(levels(t)).toEqual([]);
  });

  it('沒取過暱稱的人建了 ID：直接拿 ID 當暱稱，也告訴伺服器', async () => {
    const t = setup({}, (server) => {
      server.me.name = '小廚師';
      accounts(server);
    });
    await t.run(0);
    expect(await t.platform.saves.signIn('小新')).toBe('ok');
    expect(t.platform.identity.profile.value.name).toBe('小新');
    expect(t.platform.identity.named.value).toBe(true);
    await t.run(SETTLED);
    expect(t.calls.at(-1)).toMatchObject({ method: 'PUT', body: { name: '小新' } });
    // 換別的 ID：借來的暱稱跟著走，下一個 ID 再換一次
    t.platform.saves.signOut();
    expect(t.platform.identity.profile.value.name).toBe('小廚師');
    expect(t.platform.identity.named.value).toBe(false);
  });

  it('登入以前建的 ID，那個帳號還叫小廚師：也換成 ID', async () => {
    const t = setup({}, (server) => {
      accounts(server);
      const rules = server.answer!;
      server.answer = async (c) => {
        const res = await rules(c);
        return res.ok && c.path === '/api/login' ? ok({ ...res.body, name: '小廚師' }) : res;
      };
    });
    await t.run(0);
    expect(await t.platform.saves.signIn('yu', 'mine')).toBe('ok');
    expect(t.platform.identity.profile.value).toMatchObject({ id: other.id, name: 'yu' });
  });

  it('這一版以前就建好 ID 的手機：打開就補上；自己打的小廚師不動', async () => {
    const t = setup({}, accounts);
    await t.run(0);
    const saved = JSON.parse(t.store.map.get('profile')!);
    t.store.map.set('login', '小新');
    t.store.map.set('profile', JSON.stringify({ profile: saved.profile, named: true, dirty: false }));
    expect(t.again().identity.profile.value.name).toBe('小新');
    t.store.map.set('profile', JSON.stringify({ ...saved, named: true, dirty: false }));
    const mine = t.again();
    mine.identity.update({ name: '小廚師' });
    expect(t.again().identity.profile.value.name).toBe('小廚師');
  });

  it('登出：全新的訪客，名字外觀留著，紀錄與登入清空，並在背景登記', async () => {
    const t = setup({}, accounts);
    await t.run(0);
    await t.platform.saves.signIn('yu', 'mine');
    const before = t.platform.identity.profile.value;
    t.platform.saves.signOut();
    const after = t.platform.identity.profile.value;
    expect(after).toMatchObject({ name: before.name, look: before.look });
    expect(after.id).not.toBe(before.id);
    expect(after.key).not.toBe(before.key);
    expect(t.platform.saves.login.value).toBeNull();
    expect(levels(t)).toEqual([]);
    t.server.me.records = [];
    await t.run(10);
    expect(t.calls.at(-1)).toMatchObject({ method: 'PUT', who: `${after.id}.${after.key}` });
    expect(t.again().identity.profile.value.id).toBe(after.id);
  });

  it('登入期間不送舊身分的登記；舊身分晚到的回應不採用', async () => {
    const t = setup();
    await t.run(0);
    let release: (r: ApiResult) => void = () => {};
    t.server.answer = (c) =>
      c.path === '/api/login'
        ? new Promise((done) => (release = done))
        : ok(c.who?.startsWith(other.id) ? structuredClone(account) : { ...t.server.me });
    const count = t.calls.length;
    const signing = t.platform.saves.signIn('yu', 'mine');
    t.platform.identity.update({ name: '訪客' });
    await t.run(5000);
    expect(t.calls).toHaveLength(count + 1);
    release(ok(structuredClone(account)));
    expect(await signing).toBe('ok');
    await t.run(5000);
    expect(t.platform.identity.profile.value).toMatchObject(other);
    expect(t.calls.slice(count + 1).every((c) => c.who === `${other.id}.${other.key}`)).toBe(true);
    expect(t.calls.some((c) => (c.body as { name?: string })?.name === '訪客')).toBe(false);
  });

  it('錯誤對應到畫面要說的話', async () => {
    const t = setup();
    await t.run(0);
    const count = t.calls.length;
    expect(await t.platform.saves.signIn(' ')).toBe('invalid');
    expect(await t.platform.saves.signIn('a b!c')).toBe('invalid');
    expect(t.calls).toHaveLength(count);
    const answer = async (status: number, error = '') => {
      t.server.answer = () => fail(status, error);
      return t.platform.saves.signIn('newid');
    };
    expect(await answer(400, 'bad-login')).toBe('invalid');
    expect(await answer(409, 'taken')).toEqual({ ask: 'mine', login: 'newid', stars: 0 });
    expect(await answer(409, 'new')).toEqual({ ask: 'new' });
    expect(await answer(429, 'rate-limit')).toBe('rate-limit');
    expect(await answer(503, 'unavailable')).toBe('offline');
    expect(await answer(0)).toBe('offline');
    expect(await answer(401)).toBe('offline'); // 一直不認得：不會無限重試
    expect(await answer(409, 'signed-in')).toBe('offline');
    t.server.answer = () => ok({ login: 'newid' }); // 少了身分的回應不採用
    expect(await t.platform.saves.signIn('newid')).toBe('offline');
  });
});

describe('建房', () => {
  it('成功、太頻繁、離線', async () => {
    const t = setup();
    t.server.answer = () => ({ ok: true, body: { code: 'AB2C' } });
    expect(await t.platform.rooms.create()).toEqual({ ok: true, code: 'AB2C' });
    t.server.answer = () => fail(429);
    expect(await t.platform.rooms.create()).toEqual({ ok: false, why: 'rate-limit' });
    t.server.answer = () => ({ ok: true, body: {} });
    expect(await t.platform.rooms.create()).toEqual({ ok: false, why: 'offline' });
  });
});

describe('createApi', () => {
  const who = { id: 'id', key: 'secret-key' };
  it('密鑰只在標頭，不在網址；錯誤與壞內容都不丟例外', async () => {
    const send = vi.fn<typeof fetch>(async () => Response.json({ a: 1 }));
    const api = createApi(() => 'https://api.test', send);
    expect(await api('PUT', '/api/me', who, { name: 'x' })).toEqual({ ok: true, body: { a: 1 } });
    const [url, init] = send.mock.calls[0]!;
    expect(url).toBe('https://api.test/api/me');
    expect(init!.headers).toEqual({
      authorization: 'Bearer id.secret-key',
      'content-type': 'application/json',
    });
    send.mockResolvedValueOnce(new Response('nope', { status: 503 }));
    expect(await api('GET', '/api/me', who)).toEqual({ ok: false, status: 503, error: '' });
    send.mockResolvedValueOnce(Response.json({ error: 'taken' }, { status: 409 }));
    expect(await api('GET', '/api/me', who)).toMatchObject({ ok: false, status: 409, error: 'taken' });
    send.mockResolvedValueOnce(new Response('<html>'));
    expect(await api('GET', '/api/me', who)).toEqual({ ok: false, status: 0, error: '' });
    send.mockRejectedValueOnce(new TypeError('Failed to fetch'));
    expect(await api('GET', '/api/me', who)).toEqual({ ok: false, status: 0, error: '' });
  });

  it('太久沒回應就放棄', async () => {
    vi.useFakeTimers();
    try {
      const api = createApi(
        () => 'https://api.test',
        (_url, init) =>
          new Promise((_ok, fail) => init!.signal!.addEventListener('abort', () => fail(new Error('abort')))),
      );
      const waiting = api('GET', '/api/me', who);
      await vi.advanceTimersByTimeAsync(9000);
      expect(await waiting).toEqual({ ok: false, status: 0, error: '' });
    } finally {
      vi.useRealTimers();
    }
  });
});
