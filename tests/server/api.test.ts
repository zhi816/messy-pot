import { env, exports } from 'cloudflare:workers';
import { beforeAll, describe, expect, it } from 'vitest';
import { lookFor } from '../../src/shared/look.ts';
import {
  api,
  type Client,
  migrate,
  newPlayer,
  newRoom,
  ORIGIN,
  Client as RoomClient,
  register,
  signIn,
  skip,
  until,
} from './helpers.ts';

beforeAll(migrate);

describe('玩家資料', () => {
  it('註冊、更新、讀取；重複送結果一樣', async () => {
    const p = newPlayer('小明');
    await register(p);
    await register(p);
    const look = { who: 5 };
    const put = await api('PUT', '/api/me', { as: p, body: { name: ' 大明 ', look: { ...look, hat: 99 } } });
    expect(put.body).toEqual({ name: '大明', look, login: null, records: [] });
    expect((await api('GET', '/api/me', { as: p })).body).toEqual(put.body);
    expect(put.headers.get('cache-control')).toBe('no-store');
  });

  it('資料庫裡還是舊角色的人：讀到時換成固定的新角色並存回去', async () => {
    const p = await register(newPlayer('老玩家'));
    const old = JSON.stringify({ skin: 2, hat: 4, apron: 5, who: 0 });
    await env.DB.prepare('UPDATE players SET look = ?2 WHERE id = ?1').bind(p.id, old).run();
    expect((await api('GET', '/api/me', { as: p })).body).toMatchObject({ look: lookFor(p.id) });
    const saved = await env.DB.prepare('SELECT look FROM players WHERE id = ?').bind(p.id).first('look');
    expect(JSON.parse(saved as string)).toEqual(lookFor(p.id));
  });

  it('舊版頁面上傳舊角色：存成固定的新角色', async () => {
    const p = newPlayer('舊頁面');
    const put = await api('PUT', '/api/me', { as: p, body: { name: p.name, look: { hat: 3, who: 0 } } });
    expect(put.body).toMatchObject({ look: lookFor(p.id) });
  });

  it('同時送兩次註冊也只有一個玩家', async () => {
    const p = newPlayer();
    await Promise.all([register(p), register(p), register(p)]);
    const n = await env.DB.prepare('SELECT COUNT(*) AS n FROM player_keys WHERE player_id = ?')
      .bind(p.id)
      .first('n');
    expect(n).toBe(1);
  });

  it('密鑰不對、沒註冊、格式錯都是 401；資料庫裡沒有密鑰原文', async () => {
    const p = await register();
    const thief = { ...newPlayer(), id: p.id };
    expect((await api('PUT', '/api/me', { as: thief, body: { name: 'x' } })).status).toBe(401);
    expect((await api('GET', '/api/me', { as: thief })).status).toBe(401);
    expect((await signIn(thief, '小偷')).status).toBe(401);
    expect((await api('GET', '/api/me', { as: newPlayer() })).status).toBe(401);
    expect((await api('GET', '/api/me')).status).toBe(401);
    expect((await api('GET', '/api/me', { headers: { authorization: 'Bearer x.y' } })).status).toBe(401);
    const { results } = await env.DB.prepare('SELECT * FROM player_keys').all();
    expect(JSON.stringify(results)).not.toContain(p.key);
  });

  it('擋掉壞的請求內容', async () => {
    const p = newPlayer();
    const put = (body: unknown) => api('PUT', '/api/me', { as: p, body });
    expect((await put('{')).status).toBe(400);
    expect((await put('[]')).status).toBe(400);
    expect((await put({ name: '  ' })).status).toBe(400);
    expect((await put({ name: 'a', junk: 'x'.repeat(5000) })).status).toBe(413);
    expect((await api('DELETE', '/api/me', { as: p })).status).toBe(405);
    expect((await api('GET', '/api/nothing')).status).toBe(404);
  });
});

describe('來源與限流', () => {
  it('別的網站不能呼叫 API 或開連線', async () => {
    const evil = { origin: 'https://evil.test' };
    expect((await api('POST', '/api/rooms', { headers: evil })).status).toBe(403);
    expect((await api('POST', '/api/rooms', { headers: { origin: 'null' } })).status).toBe(403);
    expect((await api('GET', '/api/me', { headers: { 'sec-fetch-site': 'cross-site' } })).status).toBe(403);
    const code = await newRoom();
    await expect(RoomClient.open(code, newPlayer(), '', evil)).rejects.toThrow('403');
    // 正式網域不接受本機來源
    expect((await api('POST', '/api/rooms', { headers: { origin: 'http://localhost:5173' } })).status).toBe(
      403,
    );
    expect((await api('POST', '/api/rooms', { headers: { origin: ORIGIN } })).status).toBe(201);
  });

  it('開發時 vite（5173）代理到 wrangler（8787）可以用', async () => {
    const res = await exports.default.fetch(
      new Request('http://127.0.0.1:8787/api/rooms', {
        method: 'POST',
        headers: { origin: 'http://localhost:5173' },
      }),
    );
    expect(res.status).toBe(201);
    expect(res.headers.get('access-control-allow-origin')).toBe('http://localhost:5173');
    await res.text();
  });

  it('開發時自訂 WEB_PORT / PORT 代理也可以用', async () => {
    const res = await exports.default.fetch(
      new Request('http://127.0.0.1:8797/api/rooms', {
        method: 'POST',
        headers: { origin: 'http://localhost:5179' },
      }),
    );
    expect(res.status).toBe(201);
    expect(res.headers.get('access-control-allow-origin')).toBe('http://localhost:5179');
    await res.text();
  });

  it('同一個 IP 一直猜房號會被擋，過一分鐘恢復', async () => {
    const headers = { 'cf-connecting-ip': '203.0.113.7' };
    const code = await newRoom();
    const guess = (c: string) => api('GET', `/api/rooms/${c}`, { headers });
    const seen: number[] = [];
    for (let i = 0; i < 14; i++) seen.push((await guess('ZZZZ')).status);
    expect(seen.slice(0, 10)).toEqual(Array(10).fill(200));
    expect(seen.at(-1)).toBe(429);
    // 猜中也看不到
    expect((await guess(code)).status).toBe(429);
    // 但同一個 Wi-Fi 上拿著對的代碼的朋友照樣進得去
    const friend: Client = await RoomClient.open(code, newPlayer(), '', headers);
    friend.hello();
    await until(() => friend.me === 0, 'welcome');
    // 別人不受影響
    expect(
      (await api('GET', `/api/rooms/${code}`, { headers: { 'cf-connecting-ip': '203.0.113.8' } })).status,
    ).toBe(200);
    skip(61_000);
    expect((await guess(code)).status).toBe(200);
  });

  it('一般請求用完額度不影響進房；進房自己也有上限', async () => {
    const headers = { 'cf-connecting-ip': '203.0.113.20' };
    const code = await newRoom();
    const me = newPlayer();
    // 計數每分鐘歸零，測試可能剛好跨過去，所以一直試到被擋為止
    const query = async () => (await api('GET', '/api/me', { as: me, headers })).status;
    let tries = 0;
    while ((await query()) !== 429) if (++tries > 130) throw new Error('一般請求沒有上限');
    const enter = async () => {
      const c = await RoomClient.open(code, me, '', headers);
      c.hello();
      await until(() => c.me === 0 || c.error, 'welcome');
      c.ws.close(1000, '');
      return c.error;
    };
    expect(await enter()).toBeNull();
    tries = 0;
    while ((await enter()) !== 'rate-limit') if (++tries > 130) throw new Error('進房沒有上限');
  }, 20_000);
});
