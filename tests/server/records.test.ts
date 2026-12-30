import { abortAllDurableObjects, runDurableObjectAlarm } from 'cloudflare:test';
import { env } from 'cloudflare:workers';
import { beforeAll, describe, expect, it } from 'vitest';
import { sha256 } from '../../src/server/auth.ts';
import { type RunRecord, readOldBests, writeRun } from '../../src/server/db/runs.ts';
import { RULES } from '../../src/shared/sim/rules.ts';
import {
  api,
  Client,
  finish,
  HOME,
  inside,
  LEVEL,
  migrate,
  newPlayer,
  newRoom,
  OPEN,
  type Player,
  pass,
  play,
  register,
  signIn,
  sleep,
  stubOf,
  until,
} from './helpers.ts';

beforeAll(migrate);

interface RecordView {
  level: string;
  stars: number;
  score: number;
  crew: number;
  mates: string[];
}
const recordsOf = async (p: Player) => (await api('GET', '/api/me', { as: p })).body.records as RecordView[];

/** 這個人數的三顆星門檻 */
const marksOf = (code: string) => inside(code, (r) => r.flow!.game!.summary().marks);

/** 這些人一起玩完一關，拿到剛好第 n 顆星的分數（再加 extra） */
async function session(players: Player[], stars: number, extra = 0) {
  const code = await newRoom();
  const clients: Client[] = [];
  for (const p of players) clients.push(await Client.join(code, p));
  await play(code, clients);
  const marks = await marksOf(code);
  const score = (stars === 0 ? 0 : marks[stars - 1]!) + extra;
  await finish(code, clients, score);
  return { code, clients, score, result: clients[0]!.room!.result! };
}

const runOf = async (
  p: Player,
  stars: number,
  score: number,
  id = crypto.randomUUID(),
): Promise<RunRecord> => ({
  id,
  level: LEVEL,
  crew: 1,
  score: { stars, score },
  endedAt: 1000,
  players: [{ seat: 0, pid: p.id, keyHash: await sha256(p.key), mates: [] }],
});

describe('個人紀錄（ADR-0009）', () => {
  it('同一局每個人各自比較、各自更新；附上人數與隊友暱稱', async () => {
    const [a, b, c] = [
      await register(newPlayer('甲')),
      await register(newPlayer('乙')),
      await register(newPlayer('丙')),
    ];
    const first = await session([a, b], 2);
    expect(first.result).toMatchObject({
      save: 'saved',
      stars: 2,
      crew: 2,
      best: { 0: { better: true, old: null }, 1: { better: true, old: null } },
    });
    expect(first.result.lines).toBeDefined();
    const view = { level: LEVEL, stars: 2, score: first.score, crew: 2 };
    expect(await recordsOf(a)).toEqual([{ ...view, mates: ['乙'] }]);
    expect(await recordsOf(b)).toEqual([{ ...view, mates: ['甲'] }]);

    // 甲和丙拿 3★：甲、丙更新，乙不變
    const second = await session([a, c], 3);
    expect(second.result.best).toEqual({
      0: { better: true, old: { stars: 2, score: first.score } },
      1: { better: true, old: null },
    });
    expect(await recordsOf(a)).toMatchObject([{ stars: 3, mates: ['丙'] }]);
    expect(await recordsOf(b)).toMatchObject([{ stars: 2, mates: ['甲'] }]);

    // 甲沒破、乙破：只有乙更新
    const third = await session([a, b], 2, 5);
    expect(third.result.best).toMatchObject({ 0: { better: false }, 1: { better: true } });
    expect(await recordsOf(a)).toMatchObject([{ stars: 3, mates: ['丙'] }]);
    expect(await recordsOf(b)).toMatchObject([{ stars: 2, score: third.score }]);
  });

  it('星數優先於分數；完全一樣保留舊的', async () => {
    const p = await register();
    const write = async (stars: number, score: number) => {
      const run = await runOf(p, stars, score);
      await readOldBests(env.DB, run);
      await writeRun(env.DB, run);
      return run.id;
    };
    const kept = async () => {
      const row = await env.DB.prepare('SELECT * FROM level_records WHERE player_id = ?').bind(p.id).first();
      return row!;
    };
    await write(2, 900);
    const better = await write(3, 400);
    expect(await kept()).toMatchObject({ best_stars: 3, best_score: 400, run_id: better });
    await write(2, 999);
    await write(3, 399);
    await write(3, 400);
    expect(await kept()).toMatchObject({ best_stars: 3, best_score: 400, run_id: better });
  });

  it('改計分規則（rulesVersion 升級）後，舊紀錄照樣在，星數只增不減', async () => {
    const p = await register();
    const old = { best_stars: 2, best_score: 385, run_id: 'old-rules', rules_version: RULES.version - 1 };
    await env.DB.prepare(
      `INSERT INTO level_records (player_id, level_id, best_stars, best_score, player_count, teammates, run_id, rules_version, achieved_at, fails)
       VALUES (?, ?, 2, 385, 1, '[]', 'old-rules', ?, 1, 0)`,
    )
      .bind(p.id, LEVEL, old.rules_version)
      .run();
    const write = async (stars: number, score: number) => {
      const run = await runOf(p, stars, score);
      await readOldBests(env.DB, run);
      await writeRun(env.DB, run);
    };
    const row = () => env.DB.prepare('SELECT * FROM level_records WHERE player_id = ?').bind(p.id).first();
    expect(await recordsOf(p)).toMatchObject([{ level: LEVEL, stars: 2, score: 385 }]);
    await write(1, 999);
    await write(2, 385);
    expect(await row()).toMatchObject(old);
    await write(3, 300);
    expect(await row()).toMatchObject({ best_stars: 3, best_score: 300, rules_version: RULES.version });
  });

  it('同一局送 10 次只記一次；失敗次數也不會重複加', async () => {
    const p = await register();
    const run = await runOf(p, 0, 30);
    await readOldBests(env.DB, run);
    await Promise.all(Array.from({ length: 10 }, () => writeRun(env.DB, run)));
    const rows = await env.DB.prepare('SELECT fails, best_score FROM level_records WHERE player_id = ?')
      .bind(p.id)
      .all();
    expect(rows.results).toEqual([{ fails: 1, best_score: 30 }]);
    const runs = await env.DB.prepare('SELECT COUNT(*) AS n FROM runs WHERE run_id = ?')
      .bind(run.id)
      .first('n');
    expect(runs).toBe(1);
  });

  it('1★ 解鎖下一關；失敗 2 次（不必連續）也解鎖，換一個房間仍然記得', async () => {
    const p = await register();
    await session([p], 0);
    const room = async () => (await Client.join(await newRoom(), p)).room!.unlocked;
    expect(await room()).toEqual(OPEN);
    await session([p], 0);
    const after = await room();
    // 沒打過第一關，所以第二關仍鎖著；第二關失敗兩次解開第三關
    expect(after).toContain(HOME[2]);
    expect(after).not.toContain(HOME[3]);
  });

  it('沒註冊的人可以玩，但不寫紀錄；同房註冊過的人照常保存', async () => {
    const guest = newPlayer('訪客');
    const alone = await session([guest], 1);
    expect(alone.result).toMatchObject({ save: 'none', best: {} });
    const member = await register();
    const mixed = await session([guest, member], 1);
    expect(mixed.result.save).toBe('saved');
    expect(Object.keys(mixed.result.best)).toEqual(['1']);
    expect(await recordsOf(member)).toMatchObject([{ mates: ['訪客'] }]);
    // 打完那一刻已經註冊好的就算
    const late = newPlayer();
    const code = await newRoom();
    const c = await Client.join(code, late);
    await play(code, [c]);
    await register(late);
    await finish(code, [c], 500);
    expect(c.room?.result?.save).toBe('saved');
  });

  it('參加的定義：開始時在場，而且結束時連著或連線夠久', async () => {
    const [a, b, c, d] = [await register(), await register(), await register(), await register()];
    const code = await newRoom();
    const [ca, cb, cc] = [await Client.join(code, a), await Client.join(code, b), await Client.join(code, c)];
    await play(code, [ca, cb, cc]);
    // 乙很早就斷線；丙玩了大半場、最後一刻斷線；丁中途才加入
    await cb.close();
    await inside(code, (r) => {
      const game = r.flow!.game!;
      const { starters } = r.data!.run!;
      while (game.tick < 3000) {
        game.step();
        starters[0]!.ticks++;
        starters[2]!.ticks++;
      }
    });
    const cd = await Client.join(code, d);
    await cc.close();
    await finish(code, [ca, cd], 500);
    expect(Object.keys(ca.room!.result!.best).sort()).toEqual(['0', '2']);
    expect(await recordsOf(a)).toHaveLength(1);
    expect(await recordsOf(b)).toHaveLength(0);
    expect(await recordsOf(c)).toHaveLength(1);
    expect(await recordsOf(d)).toHaveLength(0);
  });

  it('玩到一半把裝置併入另一個身分：紀錄記到新的身分', async () => {
    const [old, target] = [await register(), await register()];
    const code = await newRoom();
    const c = await Client.join(code, old);
    await play(code, [c]);
    await signIn(target, '另一個我');
    expect((await signIn(old, '另一個我', true)).status).toBe(200);
    await finish(code, [c], 500);
    expect(c.room?.result?.save).toBe('saved');
    expect(await recordsOf(target)).toMatchObject([{ level: LEVEL, score: 500 }]);
  });
});

describe('資料庫出問題', () => {
  const broken = {
    prepare: () => ({ bind: () => ({}) }),
    batch: () => Promise.reject(new Error('D1 down')),
  } as unknown as D1Database;
  const setDb = (code: string, db: D1Database) =>
    inside(code, (r) => {
      Object.assign((r as unknown as { saver: object }).saver, { db });
    });

  it('寫不進去時顯示保存中並重試；全員斷線、房間重啟後仍然寫得進去', async () => {
    const p = await register();
    const code = await newRoom();
    const c = await Client.join(code, p);
    await play(code, [c]);
    await setDb(code, broken);
    await inside(code, (r) => {
      const game = r.flow!.game!;
      while (!game.over) game.step();
      Object.assign(game, { score: 500 });
      r.commit();
    });
    await c.phase('result');
    await sleep(50);
    expect(c.room?.result?.save).toBe('saving');
    await c.close();
    await abortAllDurableObjects(); // 重啟後拿到正常的資料庫
    expect(await runDurableObjectAlarm(stubOf(code))).toBe(true);
    await sleep(2100); // 第一次重試的間隔
    await runDurableObjectAlarm(stubOf(code));
    expect(await recordsOf(p)).toMatchObject([{ level: LEVEL, score: 500 }]);
    const back = await Client.join(code, p);
    expect(back.room?.result).toMatchObject({ save: 'saved', best: { 0: { better: true, old: null } } });
  });

  it('資料庫連不上也能進房、開始、玩完；這個房間記得剛解鎖的關卡', async () => {
    const code = await newRoom();
    await inside(code, (r) => Object.assign(r, { env: { ...env, DB: broken } }));
    await setDb(code, broken);
    const c = await Client.join(code, newPlayer());
    expect(c.room?.unlocked).toEqual(OPEN);
    c.send({ t: 'pick', level: HOME[0]! });
    c.send({ t: 'start' });
    await c.phase('loading');
    c.send({ t: 'loaded' });
    await c.phase('playing');
    await inside(code, (r) => {
      const game = r.flow!.game!;
      while (!game.over) game.step();
      Object.assign(game, { score: 500 });
      r.commit();
    });
    await c.phase('result');
    c.send({ t: 'quit' });
    await c.phase('lobby');
    await until(() => c.room?.unlocked.includes(LEVEL), '解鎖下一關');
  });

  it('進房時資料庫連不上，之後好了：自己補上星數，不用重新進房', async () => {
    const p = await register();
    const first = await newRoom();
    const c = await Client.join(first, p);
    await play(first, [c]);
    await finish(first, [c], 500);

    const code = await newRoom();
    await inside(code, (r) => Object.assign(r, { env: { ...env, DB: broken } }));
    const again = await Client.join(code, p);
    const before = again.room!.unlocked.length;
    await inside(code, (r) => Object.assign(r, { env }));
    await again.ping();
    expect(again.room!.unlocked).toHaveLength(before); // 不會一直去敲
    await pass(20_000, [again]);
    await until(() => again.room!.unlocked.length > before, '補上進度');
  });
});

describe('舊星星照舊算（關卡重設計沿用原編號與紀錄欄位）', () => {
  const seedOld = async (
    p: Player,
    levelId: string,
    stars: number,
    score: number,
    runId: string,
    rulesVersion = RULES.version - 1,
  ) => {
    await env.DB.prepare(
      `INSERT INTO level_records
         (player_id, level_id, best_stars, best_score, player_count, teammates, run_id, rules_version, achieved_at, fails)
       VALUES (?1, ?2, ?3, ?4, 2, '[]', ?5, ?6, 100, 0)`,
    )
      .bind(p.id, levelId, stars, score, runId, rulesVersion)
      .run();
  };
  const writeLevel = async (p: Player, levelId: string, stars: number, score: number) => {
    const run: RunRecord = {
      id: crypto.randomUUID(),
      level: levelId,
      crew: 2,
      score: { stars, score },
      endedAt: 2000,
      players: [{ seat: 0, pid: p.id, keyHash: await sha256(p.key), mates: [] }],
    };
    await readOldBests(env.DB, run);
    await writeRun(env.DB, run);
    return run.id;
  };
  const rowOf = (p: Player, levelId: string) =>
    env.DB.prepare('SELECT * FROM level_records WHERE player_id = ?1 AND level_id = ?2')
      .bind(p.id, levelId)
      .first();

  it('改版前的紀錄照樣顯示，星星總數不變', async () => {
    const p = await register();
    await seedOld(p, '1-4', 2, 310, 'pre-1-4');
    await seedOld(p, '2-5', 3, 520, 'pre-2-5');
    const recs = await recordsOf(p);
    expect(recs).toEqual([
      { level: '1-4', stars: 2, score: 310, crew: 2, mates: [] },
      { level: '2-5', stars: 3, score: 520, crew: 2, mates: [] },
    ]);
    const totalStars = recs.reduce((sum, r) => sum + r.stars, 0);
    expect(totalStars).toBe(5);
  });

  it('新成績較差（星數較低，或同星分數較低），舊紀錄不變', async () => {
    const p = await register();
    await seedOld(p, '2-5', 2, 420, 'old-2-5');
    await writeLevel(p, '2-5', 1, 999);
    await writeLevel(p, '2-5', 2, 419);
    await writeLevel(p, '2-5', 2, 420);
    expect(await rowOf(p, '2-5')).toMatchObject({
      level_id: '2-5',
      best_stars: 2,
      best_score: 420,
      run_id: 'old-2-5',
      rules_version: RULES.version - 1,
    });
  });

  it('新成績較好（星數更高，或同星分數更高），紀錄更新且沿用同一個關卡編號', async () => {
    const p = await register();
    await seedOld(p, '2-5', 2, 420, 'old-2-5');
    const higherScoreRun = await writeLevel(p, '2-5', 2, 460);
    expect(await rowOf(p, '2-5')).toMatchObject({
      level_id: '2-5',
      best_stars: 2,
      best_score: 460,
      run_id: higherScoreRun,
      rules_version: RULES.version,
    });
    const higherStarRun = await writeLevel(p, '2-5', 3, 410);
    expect(await rowOf(p, '2-5')).toMatchObject({
      level_id: '2-5',
      best_stars: 3,
      best_score: 410,
      run_id: higherStarRun,
      rules_version: RULES.version,
    });
    expect((await recordsOf(p)).map((r) => r.level)).toEqual(['2-5']);
  });

  it('訪客紀錄登入合併，每關保留最好的那筆', async () => {
    const member = await register();
    const guest = await register();
    // 成員：1-4 較強（3★ 400）、2-5 較弱（1★ 250）
    await seedOld(member, '1-4', 3, 400, 'm-1-4');
    await seedOld(member, '2-5', 1, 250, 'm-2-5');
    // 訪客：1-4 較弱（2★ 600）、2-5 較強（2★ 380）、另有 1-1（2★ 180）
    await seedOld(guest, '1-4', 2, 600, 'g-1-4');
    await seedOld(guest, '2-5', 2, 380, 'g-2-5');
    await seedOld(guest, '1-1', 2, 180, 'g-1-1');

    expect((await signIn(member, '舊星合併測試')).status).toBe(200);
    expect((await signIn(guest, '舊星合併測試', true)).status).toBe(200);

    const merged = await recordsOf(member);
    expect(merged).toEqual([
      { level: '1-1', stars: 2, score: 180, crew: 2, mates: [] },
      { level: '1-4', stars: 3, score: 400, crew: 2, mates: [] },
      { level: '2-5', stars: 2, score: 380, crew: 2, mates: [] },
    ]);
    expect(merged.reduce((sum, r) => sum + r.stars, 0)).toBe(7);
  });
});
