import { type Look, lookFor, parseLook } from '../../shared/look.ts';
import { type Credentials, sameSecret } from '../auth.ts';
import { time } from '../time.ts';

/** 個人紀錄對外的樣子。mates 只有暱稱，隊友的 ID 不送出去。 */
export interface RecordView {
  level: string;
  stars: number;
  score: number;
  crew: number;
  mates: string[];
}

export interface ProfileView {
  name: string;
  look: Look;
  /** 玩家自己取的登入 ID；訪客是 null。只給本人看 */
  login: string | null;
  records: RecordView[];
}

/** 每關的星數與失敗次數，用來算解鎖 */
export interface Progress {
  stars: Record<string, number>;
  fails: Record<string, number>;
}

/** ok：密鑰正確，since 是這個 ID 建立的時間；unknown：沒註冊過（離線時產生的 ID）；denied：ID 存在但密鑰不對 */
export type Check =
  { status: 'ok'; id: string; since: number } | { status: 'unknown' } | { status: 'denied' };

/** 合併過的 ID 一律換成合併後的那個 */
const CANONICAL = '(SELECT COALESCE(merged_into, id) FROM players WHERE id = ?1)';

/**
 * 一列也沒有 = 沒註冊；key_hash 是 null = 沒有這把鑰匙。
 * 只拿對得上的那一把，所以一個帳號登入過再多裝置，查詢都一樣快。
 */
const keyOf = (db: D1Database, who: Pick<Credentials, 'id' | 'keyHash'>) =>
  db
    .prepare(
      `SELECT p.id AS player_id, p.created_at, k.key_hash FROM players p
       LEFT JOIN player_keys k ON k.key_hash = ?2 AND k.player_id = p.id
       WHERE p.id = ${CANONICAL}`,
    )
    .bind(who.id, who.keyHash);

interface KeyRow {
  player_id: string;
  created_at: number;
  key_hash: string | null;
}

function judge(who: Pick<Credentials, 'keyHash'>, row: KeyRow | null | undefined): Check {
  if (!row) return { status: 'unknown' };
  const ok = row.key_hash !== null && sameSecret(row.key_hash, who.keyHash);
  return ok ? { status: 'ok', id: row.player_id, since: row.created_at } : { status: 'denied' };
}

export async function checkPlayer(db: D1Database, who: Credentials): Promise<Check> {
  return judge(who, await keyOf(db, who).first<KeyRow>());
}

/** 進房時用：一次來回同時驗身分與拿進度，重連才夠快 */
export async function loadMember(
  db: D1Database,
  who: Pick<Credentials, 'id' | 'keyHash'>,
): Promise<{ check: Check; progress: Progress }> {
  const [keys, records] = await db.batch([
    keyOf(db, who),
    db
      .prepare(`SELECT level_id, best_stars, fails FROM level_records WHERE player_id = ${CANONICAL}`)
      .bind(who.id),
  ]);
  const progress: Progress = { stars: {}, fails: {} };
  const check = judge(who, keys?.results[0] as KeyRow | undefined);
  if (check.status === 'ok') {
    for (const r of (records?.results ?? []) as { level_id: string; best_stars: number; fails: number }[]) {
      progress.stars[r.level_id] = r.best_stars;
      progress.fails[r.level_id] = r.fails;
    }
  }
  return { check, progress };
}

export async function loadProfile(db: D1Database, id: string): Promise<ProfileView | null> {
  const [players, records] = await db.batch([
    db
      .prepare(
        'SELECT name, look, shown AS login FROM players LEFT JOIN logins ON player_id = id WHERE id = ?1',
      )
      .bind(id),
    db
      .prepare(
        `SELECT level_id, best_stars, best_score, player_count, teammates
         FROM level_records WHERE player_id = ?1 ORDER BY level_id`,
      )
      .bind(id),
  ]);
  const player = players?.results[0] as { name: string; look: string; login: string | null } | undefined;
  if (!player) return null;
  let look = parseLook(JSON.parse(player.look));
  if (!look) {
    // 存的是拿掉的舊角色：換好就寫回去，之後角色數量變了也還是同一個。只改造型，不算玩家改過資料
    look = lookFor(id);
    await db.prepare('UPDATE players SET look = ?2 WHERE id = ?1').bind(id, JSON.stringify(look)).run();
  }
  return {
    name: player.name,
    look,
    login: player.login,
    records: (
      (records?.results ?? []) as {
        level_id: string;
        best_stars: number;
        best_score: number;
        player_count: number;
        teammates: string;
      }[]
    ).map((r) => ({
      level: r.level_id,
      stars: r.best_stars,
      score: r.best_score,
      crew: r.player_count,
      mates: (JSON.parse(r.teammates) as { name: string }[]).map((m) => m.name),
    })),
  };
}

/**
 * 註冊或更新。回傳玩家 ID；密鑰不對回傳 null。
 * 同一個 ID 可能同時送來兩次（重送、開兩個分頁），撞到時重新查一次就會走到「更新」。
 */
export async function savePlayer(
  db: D1Database,
  who: Credentials,
  name: string,
  look: Look,
): Promise<string | null> {
  for (let attempt = 0; ; attempt++) {
    const check = await checkPlayer(db, who);
    if (check.status === 'denied') return null;
    const now = time.now();
    if (check.status === 'ok') {
      await db
        .prepare('UPDATE players SET name = ?2, look = ?3, updated_at = ?4 WHERE id = ?1')
        .bind(check.id, name, JSON.stringify(look), now)
        .run();
      return check.id;
    }
    try {
      await db.batch([
        db
          .prepare('INSERT INTO players (id, name, look, created_at, updated_at) VALUES (?1, ?2, ?3, ?4, ?4)')
          .bind(who.id, name, JSON.stringify(look), now),
        db
          .prepare('INSERT INTO player_keys (key_hash, player_id, created_at) VALUES (?1, ?2, ?3)')
          .bind(who.keyHash, who.id, now),
      ]);
      return who.id;
    } catch (err) {
      if (attempt >= 3) throw err;
    }
  }
}
