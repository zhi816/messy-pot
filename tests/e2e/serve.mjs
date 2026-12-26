import { execFileSync, spawn } from 'node:child_process';
import { mkdirSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { seedSql } from './players.mjs';

/** 建置 → 全新的本機資料庫 → 放進測試玩家 → 開本機伺服器。全部在這台電腦上，不碰 Cloudflare 帳號 */
const port = process.argv[2] ?? '8790';
const state = '.wrangler/e2e';
process.env.WRANGLER_HIDE_BANNER = 'true';
const run = (...args) => execFileSync('npx', args, { stdio: ['ignore', 'ignore', 'inherit'] });

rmSync(state, { recursive: true, force: true });
mkdirSync(state, { recursive: true });
if (!process.env.E2E_NO_BUILD) run('vite', 'build');
const levels = readdirSync('docs/levels/data')
  .filter((f) => /^\d-\d\.json$/.test(f))
  .map((f) => f.slice(0, 3));
writeFileSync(`${state}/seed.sql`, seedSql(levels));
run('wrangler', 'd1', 'migrations', 'apply', 'messy-pot', '--local', '--persist-to', state);
run(
  'wrangler',
  'd1',
  'execute',
  'messy-pot',
  '--local',
  '--persist-to',
  state,
  '--file',
  `${state}/seed.sql`,
);

// 測試版鎖住的關卡（src/shared/levels/release.ts）在這裡全部打開，照樣實測
const server = spawn(
  'npx',
  ['wrangler', 'dev', '--port', port, '--persist-to', state, '--define', '__SOON_LEVELS__:[]'],
  { stdio: 'inherit' },
);
for (const signal of ['SIGTERM', 'SIGINT']) process.on(signal, () => server.kill(signal));
server.on('exit', (code) => process.exit(code ?? 0));
