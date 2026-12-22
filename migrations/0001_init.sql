-- 匿名玩家（ADR-0002）。merged_into：這位訪客已併入另一個玩家，查詢一律看合併後的那個。
-- 只有訪客會被併走、而且只會併入有登入 ID 的玩家，所以永遠只有一層。
CREATE TABLE players (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  look TEXT NOT NULL,
  merged_into TEXT REFERENCES players (id),
  created_at INTEGER NOT NULL,
  updated_at INTEGER NOT NULL
);

-- 每台裝置一把鑰匙，只存 SHA-256；同一個玩家可以有好幾把
CREATE TABLE player_keys (
  key_hash TEXT PRIMARY KEY,
  player_id TEXT NOT NULL REFERENCES players (id),
  created_at INTEGER NOT NULL
);
CREATE INDEX player_keys_player ON player_keys (player_id);

-- 玩家自己取的登入 ID（標準寫法見 src/shared/login.ts），沒有密碼（ADR-0024）。每人一個；
-- 沒有列在這裡的玩家是訪客。只有訪客會被併入別人，有登入 ID 的玩家不會
CREATE TABLE logins (
  login TEXT PRIMARY KEY,
  player_id TEXT NOT NULL UNIQUE REFERENCES players (id),
  created_at INTEGER NOT NULL
);

-- 每人、每關只留一筆最佳（ADR-0009）：先比星數再比分數，都一樣保留舊的。
-- teammates = 當時隊友的 [{id, name}]，id 只留在伺服器；fails = 這關失敗過幾次，滿 2 次也解鎖下一關
CREATE TABLE level_records (
  player_id TEXT NOT NULL REFERENCES players (id),
  level_id TEXT NOT NULL,
  best_stars INTEGER NOT NULL,
  best_score INTEGER NOT NULL,
  player_count INTEGER NOT NULL,
  teammates TEXT NOT NULL,
  run_id TEXT NOT NULL,
  rules_version INTEGER NOT NULL,
  achieved_at INTEGER NOT NULL,
  fails INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (player_id, level_id)
) WITHOUT ROWID;

-- 已寫入的局，防止重送時重複計算；過期的會在寫新紀錄時順便清掉
CREATE TABLE runs (
  run_id TEXT PRIMARY KEY,
  created_at INTEGER NOT NULL
) WITHOUT ROWID;
CREATE INDEX runs_created ON runs (created_at);
