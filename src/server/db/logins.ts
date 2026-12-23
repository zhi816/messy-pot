import { loginKey } from '../../shared/login.ts';
import { type Credentials, randomSecret, sha256 } from '../auth.ts';
import { time } from '../time.ts';
import { checkPlayer } from './players.ts';
import { KEEP_BETTER } from './records.ts';

/**
 * ok：現在是這個 ID 了，key 是這台裝置要用的鑰匙；new：還沒有人用過，要玩家確認「建立新的」；
 * taken：有人在用，要玩家確認「這是我」，附上總星數好認人；
 * signed-in：這台已經用別的 ID 登入，要先登出；denied：密鑰不對或還沒註冊。
 */
export type SignIn =
  | { status: 'ok'; id: string; key: string }
  | { status: 'taken'; login: string; stars: number }
  | { status: 'new' | 'signed-in' | 'denied' | 'rate-limit' };

const ownerOf = (db: D1Database, login: string) =>
  db
    .prepare('SELECT player_id AS id, shown FROM logins WHERE login = ?1')
    .bind(loginKey(login))
    .first<{ id: string; shown: string }>();

const starsOf = async (db: D1Database, id: string) =>
  (await db
    .prepare('SELECT SUM(best_stars) AS stars FROM level_records WHERE player_id = ?1')
    .bind(id)
    .first<number>('stars')) ?? 0;

const loginOf = (db: D1Database, id: string) =>
  db.prepare('SELECT login FROM logins WHERE player_id = ?1').bind(id).first<string>('login');

/**
 * 設定登入 ID，或用它登入。沒有密碼（ADR-0024）：說「這是我」就能進去，
 * 所以任何人能做的事都只會讓紀錄變好，也不會讓原本的裝置失效。
 * sure：玩家在畫面上確認過什麼。沒確認「建立新的」就不寫資料庫，打錯字才不會多出一堆 ID。
 * allow：要發新鑰匙之前問一聲，用來擋大量亂試。
 */
export async function signIn(
  db: D1Database,
  who: Credentials,
  login: string,
  sure: { mine: boolean; create: boolean },
  allow: () => Promise<boolean>,
): Promise<SignIn> {
  let allowed = false;
  for (let attempt = 0; ; attempt++) {
    const check = await checkPlayer(db, who);
    if (check.status === 'denied') return { status: 'denied' };
    const me = check.status === 'ok' ? check.id : null;
    const found = await ownerOf(db, login);
    const owner = found?.id ?? null;

    if (owner !== null && owner === me) return { status: 'ok', id: me, key: who.key };
    if (found && !sure.mine)
      return { status: 'taken', login: found.shown, stars: await starsOf(db, found.id) };
    if (owner === null && !sure.create) return { status: 'new' };
    if (owner === null && me === null) return { status: 'denied' };

    const current = me === null ? null : await loginOf(db, me);
    if (owner === null && current !== null) return { status: 'signed-in' };

    try {
      if (owner === null) {
        if (await create(db, login, me!)) return { status: 'ok', id: me!, key: who.key };
      } else {
        allowed ||= await allow();
        if (!allowed) return { status: 'rate-limit' };
        // 有自己登入 ID 的人只是換個身分，原本的帳號原封不動；訪客的紀錄才併過去
        const key = randomSecret();
        const guest = current === null ? me : null;
        await db.batch([
          ...(guest === null ? [] : merge(db, guest, owner)),
          db
            .prepare('INSERT INTO player_keys (key_hash, player_id, created_at) VALUES (?1, ?2, ?3)')
            .bind(await sha256(key), owner, time.now()),
        ]);
        return { status: 'ok', id: owner, key };
      }
    } catch (err) {
      if (attempt >= 3) throw err;
    }
    // 同時有人搶先了一步（同一個 ID、或這位玩家的另一個分頁）：重新查一次再決定
    if (attempt >= 5) throw new Error('login conflict');
  }
}

/** 兩個人同時取同一個 ID 時，資料庫的唯一限制只讓一個成功。回傳 false = 沒寫進去 */
async function create(db: D1Database, login: string, id: string): Promise<boolean> {
  const { meta } = await db
    .prepare(
      `INSERT INTO logins (login, shown, player_id, created_at)
       SELECT ?1, ?4, id, ?3 FROM players WHERE id = ?2 AND merged_into IS NULL
       ON CONFLICT DO NOTHING`,
    )
    .bind(loginKey(login), id, time.now(), login)
    .run();
  return meta.changes > 0;
}

/** 訪客併入有登入 ID 的玩家。只有訪客會被併走，所以 merged_into 永遠只有一層 */
function merge(db: D1Database, guest: string, into: string): D1PreparedStatement[] {
  return [
    // D1 的 batch 要有一句失敗才會整批取消。查完到現在，這位訪客可能已經取了 ID 或被併走
    db
      .prepare(
        `SELECT CASE WHEN EXISTS (SELECT 1 FROM players WHERE id = ?1 AND merged_into IS NULL)
                      AND NOT EXISTS (SELECT 1 FROM logins WHERE player_id = ?1)
                THEN 1 ELSE json('merge conflict') END`,
      )
      .bind(guest),
    db
      .prepare(
        `INSERT INTO level_records
           (player_id, level_id, best_stars, best_score, player_count, teammates, run_id, rules_version, achieved_at, fails)
         SELECT ?2, level_id, best_stars, best_score, player_count, teammates, run_id, rules_version, achieved_at, fails
         FROM level_records WHERE player_id = ?1
         ${KEEP_BETTER}`,
      )
      .bind(guest, into),
    db.prepare('DELETE FROM level_records WHERE player_id = ?1').bind(guest),
    db.prepare('UPDATE player_keys SET player_id = ?2 WHERE player_id = ?1').bind(guest, into),
    db.prepare('UPDATE players SET merged_into = ?2 WHERE id = ?1').bind(guest, into),
  ];
}
