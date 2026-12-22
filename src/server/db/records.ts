export interface Score {
  stars: number;
  score: number;
}

/** 先比星數再比分數；都一樣不算更好（ADR-0009）。第一次就 0 星 0 分不算破紀錄 */
export function isBetter(now: Score, old: Score | null): boolean {
  if (old === null) return now.stars > 0 || now.score > 0;
  return now.stars !== old.stars ? now.stars > old.stars : now.score > old.score;
}

const BETTER =
  '(excluded.best_stars, excluded.best_score) > (level_records.best_stars, level_records.best_score)';

const RUN_COLUMNS = [
  'best_stars',
  'best_score',
  'player_count',
  'teammates',
  'run_id',
  'rules_version',
  'achieved_at',
];

/** 接在 INSERT INTO level_records 後面：較好才整筆換掉，不混用兩局的內容；失敗次數累加 */
export const KEEP_BETTER = `ON CONFLICT (player_id, level_id) DO UPDATE SET
  ${RUN_COLUMNS.map((c) => `${c} = CASE WHEN ${BETTER} THEN excluded.${c} ELSE level_records.${c} END`).join(',\n  ')},
  fails = level_records.fails + excluded.fails`;
