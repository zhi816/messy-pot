import { createHash } from 'node:crypto';

/** 測試用的假玩家：每一關都已解鎖。只寫進 test:e2e 自己的本機資料庫，沒有任何真的帳號 */
export const PLAYERS = Array.from({ length: 24 }, (_, i) => ({
  id: `00000000-0000-4000-8000-${String(i + 1).padStart(12, '0')}`,
  key: `e2e-player-${i + 1}-`.padEnd(43, 'x'),
}));

const quote = (s) => `'${s.replaceAll("'", "''")}'`;

/** 建立這些玩家，並讓指定的關卡都「失敗過兩次」，下一關就會解鎖 */
export function seedSql(levels) {
  const now = Date.now();
  return PLAYERS.flatMap(({ id, key }) => [
    `INSERT INTO players (id, name, look, created_at, updated_at) VALUES (${quote(id)}, '測試', '{}', ${now}, ${now});`,
    `INSERT INTO player_keys (key_hash, player_id, created_at) VALUES (${quote(createHash('sha256').update(key).digest('hex'))}, ${quote(id)}, ${now});`,
    ...levels.map(
      (level) =>
        `INSERT INTO level_records (player_id, level_id, best_stars, best_score, player_count, teammates, run_id, rules_version, achieved_at, fails) VALUES (${quote(id)}, ${quote(level)}, 0, 0, 1, '[]', 'seed', 1, ${now}, 2);`,
    ),
  ]).join('\n');
}
