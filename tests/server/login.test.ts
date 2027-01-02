import { env } from 'cloudflare:workers';
import { beforeAll, describe, expect, it } from 'vitest';
import { sha256 } from '../../src/server/auth.ts';
import { signIn as storeSignIn } from '../../src/server/db/logins.ts';
import { api, Client, migrate, newPlayer, newRoom, type Player, register, signIn } from './helpers.ts';

beforeAll(migrate);

const me = async (as: Player) => (await api('GET', '/api/me', { as })).body;

/** 直接寫一筆紀錄，省得真的玩一局 */
const putRecord = (id: string, level: string, stars: number, score: number, fails = 0) =>
  env.DB.prepare(
    `INSERT INTO level_records VALUES (?1, ?2, ?3, ?4, 2, '[{"id":"secret-id","name":"小華"}]', ?5, 1, 1, ?6)`,
  )
    .bind(id, level, stars, score, crypto.randomUUID(), fails)
    .run();

const bests = (body: Record<string, unknown>) =>
  (body.records as { level: string; stars: number; score: number }[]).map((r) => [r.level, r.stars, r.score]);

/** 登入後，這台裝置改用伺服器給的身分 */
const become = (body: Record<string, unknown>, name = '新裝置'): Player => ({
  id: body.id as string,
  key: body.key as string,
  name,
});

describe('登入 ID', () => {
  it('訪客取一個 ID：身分不變，寫法不同也是同一個；重送沒有副作用', async () => {
    const p = await register(newPlayer('小明'));
    expect((await me(p)).login).toBeNull();
    const first = await signIn(p, ' Ming123 ');
    expect(first.status).toBe(200);
    expect(first.body).toMatchObject({ id: p.id, key: p.key, name: '小明', login: 'Ming123', records: [] });
    expect((await signIn(p, 'ＭＩＮＧ１２３')).body).toEqual(first.body);
    expect((await signIn(p, 'ming123', true)).body).toEqual(first.body);
    // 畫面上一直是當初打的寫法，資料庫裡只有一筆
    expect((await me(p)).login).toBe('Ming123');
    const rows = await env.DB.prepare("SELECT login, shown FROM logins WHERE lower(shown) = 'ming123'").all();
    expect(rows.results).toEqual([{ login: 'ming123', shown: 'Ming123' }]);
    const other = await register();
    expect((await signIn(other, 'MING123')).body).toMatchObject({ error: 'taken', login: 'Ming123' });
  });

  it('不合規則的 ID 是 400；還沒註冊、密鑰不對是 401', async () => {
    const p = await register();
    for (const bad of [
      '',
      ' ',
      'Ming 123',
      'x'.repeat(13),
      'a@b.c',
      'a-b',
      'a_b',
      '<b>',
      '😀😀',
      '小明😀',
      'ㄒㄧㄠ',
      5,
      null,
      undefined,
    ]) {
      expect(await signIn(p, bad)).toMatchObject({ status: 400, body: { error: 'bad-login' } });
    }
    expect((await signIn(newPlayer(), '沒註冊')).status).toBe(401);
    expect((await signIn({ ...newPlayer(), id: p.id }, '密鑰不對')).status).toBe(401);
    expect((await signIn(p, '小廚師Amy一二三四五6')).status).toBe(200);
  });

  it('沒有人用過的 ID 先問要不要建立：沒確認就不寫進資料庫', async () => {
    const p = await register();
    const ask = (body: object) => api('POST', '/api/login', { as: p, body });
    for (const create of [undefined, false, 'true', 1]) {
      const res = await ask({ login: '打錯字', create });
      expect(res).toMatchObject({ status: 409, body: { error: 'new' } });
    }
    // 說「這是我」也不會順便建立
    expect(await ask({ login: '打錯字', mine: true })).toMatchObject({ status: 409, body: { error: 'new' } });
    const rows = () => env.DB.prepare('SELECT count(*) AS n FROM logins').first<number>('n');
    const before = (await rows())!;
    await ask({ login: '打錯字' });
    expect((await me(p)).login).toBeNull();
    expect(await rows()).toBe(before);
    // 連按兩下「建立」也只有一筆
    const twice = await Promise.all([1, 2].map(() => ask({ login: '打錯字', create: true })));
    expect(twice.map((r) => r.status)).toEqual([200, 200]);
    expect((await me(p)).login).toBe('打錯字');
    expect(await rows()).toBe(before + 1);
  });

  it('另一台裝置輸入同一個 ID：先回 taken，說「這是我」才換過去；舊裝置照常可用', async () => {
    const p = await register(newPlayer('本人'));
    await signIn(p, 'sameid');
    const other = await register(newPlayer('新手機'));
    expect(await signIn(other, 'SameID')).toMatchObject({ status: 409, body: { error: 'taken' } });
    expect((await me(other)).login).toBeNull();
    await putRecord(p.id, '1-1', 3, 100);
    await putRecord(p.id, '1-2', 2, 100);
    expect((await signIn(other, 'sameid')).body.stars).toBe(5);
    const { status, body } = await signIn(other, 'SameID', true);
    expect(status).toBe(200);
    expect(body).toMatchObject({ id: p.id, name: '本人', login: 'sameid' });
    expect(body.key).not.toBe(p.key);
    expect((await me(become(body))).login).toBe('sameid');
    expect((await me(p)).login).toBe('sameid');
    // 還沒註冊過的裝置也能直接登入
    const fresh = await signIn(newPlayer(), 'sameid', true);
    expect(await me(become(fresh.body))).toEqual(await me(p));
    // 沒說「這是我」的不算
    for (const mine of ['true', 1, 'yes']) {
      const res = await api('POST', '/api/login', { as: await register(), body: { login: 'sameid', mine } });
      expect(res.status).toBe(409);
    }
  });

  it('訪客的紀錄併進去：每關留較好的，較差的蓋不掉，失敗次數相加', async () => {
    const keep = await register(newPlayer('主要'));
    await signIn(keep, 'keeper');
    const guest = await register(newPlayer('訪客'));
    await putRecord(keep.id, 'a', 2, 500, 1);
    await putRecord(guest.id, 'a', 3, 100, 1);
    await putRecord(keep.id, 'b', 2, 300);
    await putRecord(guest.id, 'b', 2, 200);
    await putRecord(guest.id, 'c', 1, 50);
    const { body } = await signIn(guest, 'keeper', true);
    expect(bests(body)).toEqual([
      ['a', 3, 100],
      ['b', 2, 300],
      ['c', 1, 50],
    ]);
    // 隊友只有暱稱，不送出 ID
    expect((body.records as unknown[])[0]).toEqual({
      level: 'a',
      stars: 3,
      score: 100,
      crew: 2,
      mates: ['小華'],
    });
    expect(JSON.stringify(body)).not.toContain('secret-id');
    const fails = await env.DB.prepare(
      "SELECT fails FROM level_records WHERE player_id = ? AND level_id = 'a'",
    )
      .bind(keep.id)
      .first('fails');
    expect(fails).toBe(2);
    // 還沒更新的分頁仍拿著訪客的 ID 與密鑰：看到的是同一個人
    expect(await me(guest)).toEqual(await me(keep));
    // 再登入一次不會重複相加
    await signIn(guest, 'keeper', true);
    expect((await me(keep)).records).toEqual(body.records);
  });

  it('已經有自己 ID 的人換到別的 ID：原本的帳號與紀錄原封不動', async () => {
    const [a, b] = [await register(newPlayer('甲')), await register(newPlayer('乙'))];
    await signIn(a, 'aaa');
    await signIn(b, 'bbb');
    await putRecord(a.id, 'x', 3, 900);
    await putRecord(b.id, 'x', 1, 10);
    const before = [await me(a), await me(b)];
    expect(await signIn(a, 'bbb')).toMatchObject({ status: 409, body: { error: 'taken' } });
    const { status, body } = await signIn(a, 'bbb', true);
    expect(status).toBe(200);
    expect(bests(body)).toEqual([['x', 1, 10]]);
    expect([await me(a), await me(b)]).toEqual(before);
    // 要再取一個新的 ID，得先登出（變成新訪客）
    expect(await signIn(a, 'ccc')).toMatchObject({ status: 409, body: { error: 'signed-in' } });
    // 之後仍然登得回來
    const back = await signIn(become(body), 'aaa', true);
    expect(bests(back.body)).toEqual([['x', 3, 900]]);
  });

  it('兩個人同時取同一個 ID 只有一個成功；同一人同時取兩個也只留一個', async () => {
    const crowd = await Promise.all(Array.from({ length: 6 }, () => register()));
    const all = await Promise.all(crowd.map((p) => signIn(p, 'popular')));
    expect(all.map((r) => r.status).sort()).toEqual([200, 409, 409, 409, 409, 409]);
    expect(new Set(all.filter((r) => r.status === 409).map((r) => r.body.error))).toEqual(new Set(['taken']));
    const winner = all.findIndex((r) => r.status === 200);
    expect((await me(crowd[winner]!)).login).toBe('popular');

    const p = await register();
    const both = await Promise.all([signIn(p, 'one1'), signIn(p, 'two2')]);
    expect(both.map((r) => r.status).sort()).toEqual([200, 409]);
    expect(both.find((r) => r.status === 409)!.body.error).toBe('signed-in');
  });

  it('同一位訪客同時登入兩個 ID：紀錄只併進其中一個，不會消失也不會變兩份', async () => {
    const [a, b, guest] = [await register(), await register(), await register()];
    await signIn(a, 'left1');
    await signIn(b, 'right1');
    await putRecord(guest.id, 'x', 2, 200);
    const both = await Promise.all([signIn(guest, 'left1', true), signIn(guest, 'right1', true)]);
    expect(both.map((r) => r.status)).toEqual([200, 200]);
    const found = [bests(await me(a)), bests(await me(b))].filter((r) => r.length > 0);
    expect(found).toEqual([[['x', 2, 200]]]);
  });

  it('查完身分到寫入之間，這位訪客在別的分頁取了 ID 或被併走：不會把有 ID 的人併掉', async () => {
    const [owner, a, b, rival] = [await register(), await register(), await register(), await register()];
    await signIn(owner, 'raceowner');
    await signIn(rival, 'racerival');
    await putRecord(a.id, 'x', 2, 200);
    await putRecord(b.id, 'x', 3, 300);
    const credentials = async (p: Player) => ({ ...p, keyHash: await sha256(p.key) });
    /** 在最不巧的時間點插進另一件事 */
    const during = async (p: Player, meanwhile: () => Promise<unknown>) =>
      storeSignIn(env.DB, await credentials(p), 'raceowner', { mine: true, create: false }, async () => {
        await meanwhile();
        return true;
      });

    expect(await during(a, () => signIn(a, 'racea'))).toMatchObject({ status: 'ok', id: owner.id });
    expect(await me(a)).toMatchObject({ login: 'racea', records: [{ stars: 2 }] });

    expect(await during(b, () => signIn(b, 'racerival', true))).toMatchObject({
      status: 'ok',
      id: owner.id,
    });
    expect(await me(b)).toMatchObject({ login: 'racerival', records: [{ stars: 3 }] });
    expect((await me(owner)).records).toEqual([]);
  });

  it('登入 ID 不會出現在房間裡', async () => {
    const p = await register(newPlayer('暱稱'));
    await signIn(p, 'privateid');
    const code = await newRoom();
    const [a, b] = [await Client.join(code, p), await Client.join(code)];
    await a.ping();
    await b.ping();
    expect(JSON.stringify([a.log, b.log])).not.toContain('privateid');
  });

  it('存檔代碼的舊網址已經不在', async () => {
    const p = await register();
    expect((await api('POST', '/api/link', { as: p, body: { code: 'ABCDEF' } })).status).toBe(404);
    expect((await api('POST', '/api/me/code', { as: p })).status).toBe(404);
  });

  it('只有換成別人的 ID 才算次數；上限只擋來源，不擋本人', async () => {
    const owner = await register();
    await signIn(owner, 'target');
    const headers = { 'cf-connecting-ip': '203.0.113.20' };
    const from = (ip: Record<string, string>, body: object) =>
      api('POST', '/api/login', { as: newPlayer(), body, headers: ip });
    for (let i = 0; i < 15; i++) expect((await from(headers, { login: 'target' })).status).toBe(409);
    const seen: number[] = [];
    for (let i = 0; i < 12; i++) seen.push((await from(headers, { login: 'target', mine: true })).status);
    expect(seen.slice(0, 10)).toEqual(Array(10).fill(200));
    expect(seen.at(-1)).toBe(429);
    const elsewhere = { 'cf-connecting-ip': '203.0.113.21' };
    expect((await from(elsewhere, { login: 'target', mine: true })).status).toBe(200);
    expect((await me(owner)).login).toBe('target');
  });
});
