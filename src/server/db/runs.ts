import { RULES } from '../../shared/sim/rules.ts';
import { SERVER } from '../config.ts';
import { time } from '../time.ts';
import { KEEP_BETTER, type Score } from './records.ts';

/** 一局結束後要寫進資料庫的內容。寫成功之前一直留在房間的儲存空間裡。 */
export interface RunRecord {
  id: string;
  level: string;
  crew: number;
  score: Score;
  /** 真實時間（毫秒），資料庫用 */
  endedAt: number;
  /** 有參加這局的人（ADR-0009），各自比較、各自更新 */
  players: {
    seat: number;
    pid: string;
    keyHash: string;
    mates: { id: string; name: string }[];
    /** 寫入前的最佳；undefined = 還沒查過，null = 沒有紀錄或沒註冊 */
    old?: Score | null;
    registered?: boolean;
  }[];
}

/** 玩家已註冊，而且密鑰就是當初進房用的那一把 */
const OWNER = `FROM players p JOIN player_keys k ON k.player_id = COALESCE(p.merged_into, p.id)
  WHERE p.id = ?1 AND k.key_hash = ?2`;

/** 記下每個人原本的最佳。要在寫入前做，而且只做一次：重試時資料庫裡可能已經是這一局了 */
export async function readOldBests(db: D1Database, run: RunRecord): Promise<void> {
  const rows = await db.batch<{ best_stars: number | null; best_score: number | null }>(
    run.players.map((p) =>
      db
        .prepare(
          `SELECT r.best_stars, r.best_score
           FROM (SELECT k.player_id ${OWNER}) me
           LEFT JOIN level_records r ON r.player_id = me.player_id AND r.level_id = ?3`,
        )
        .bind(p.pid, p.keyHash, run.level),
    ),
  );
  run.players.forEach((p, i) => {
    const row = rows[i]?.results[0];
    p.registered = row !== undefined;
    p.old = row && row.best_stars !== null ? { stars: row.best_stars, score: row.best_score ?? 0 } : null;
  });
}

/** 整局一次寫完（同一個交易）。同一個 run id 送幾次都只算一次。 */
export async function writeRun(db: D1Database, run: RunRecord): Promise<void> {
  const now = time.now();
  await db.batch([
    ...run.players
      .filter((p) => p.registered)
      .map((p) =>
        db
          .prepare(
            `INSERT INTO level_records
               (player_id, level_id, best_stars, best_score, player_count, teammates, run_id, rules_version, achieved_at, fails)
             SELECT k.player_id, ?3, ?4, ?5, ?6, ?7, ?8, ?9, ?10, ?11
             ${OWNER} AND NOT EXISTS (SELECT 1 FROM runs WHERE run_id = ?8)
             ${KEEP_BETTER}`,
          )
          .bind(
            p.pid,
            p.keyHash,
            run.level,
            run.score.stars,
            run.score.score,
            run.crew,
            JSON.stringify(p.mates),
            run.id,
            RULES.version,
            run.endedAt,
            run.score.stars === 0 ? 1 : 0,
          ),
      ),
    db.prepare('INSERT OR IGNORE INTO runs (run_id, created_at) VALUES (?1, ?2)').bind(run.id, now),
    db.prepare('DELETE FROM runs WHERE created_at < ?1').bind(now - SERVER.runKeepMs),
  ]);
}
