// 分階段跑測試：同一件事不在兩個階段重跑。用法和各階段跑什麼見 docs/REGRESSION.md「各階段跑什麼」。
//   node scripts/test-stage.mjs level 2-3     改單一關卡
//   node scripts/test-stage.mjs merge [2-3]   合併
//   node scripts/test-stage.mjs full          完整檢查，全部通過且工作區乾淨就記下來
//   node scripts/test-stage.mjs deploy        部署前：這份程式通過過就不重跑，沒有紀錄就跑 full
//   加 --dry-run 只列出會跑什麼
import { execFileSync, spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { homedir, tmpdir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

const BASE = 'origin/mac/browser-test';

/** 合併時一定跑的瀏覽器測試：好幾塊接在一起才會壞的流程 */
export const MERGE_SPECS = ['play', 'next-level', 'pause-quit', 'shop-load', 'update'];

/** 不是程式：改了不會讓遊戲或測試結果不同（RELEASES.md 例外，它會建置進遊戲） */
export function isProse(path) {
  if (path === 'docs/RELEASES.md') return false;
  return path.endsWith('.md') || (path.startsWith('docs/') && /\.(jpe?g|png|webp)$/.test(path));
}

/** `git ls-files -s -z` 的輸出 → 這份程式的指紋 */
export function fingerprint(lsFiles, node) {
  const lines = lsFiles.split('\0').filter((line) => line && !isProse(line.slice(line.indexOf('\t') + 1)));
  return createHash('sha256')
    .update([node, ...lines].join('\n'))
    .digest('hex');
}

/** 只動到這些，才算「改單一關卡」；其他的（共用程式、伺服器、測試工具）要跑合併階段 */
export function isLevelOnly(path) {
  return (
    isProse(path) ||
    path.startsWith('art/') ||
    path.startsWith('assets/glb/shops/') ||
    path.startsWith('docs/levels/') ||
    path === 'src/shared/levels/data.ts' ||
    /^tests\/(unit|server)\/.*\.test\.ts$/.test(path) ||
    /^tests\/e2e\/.*\.spec\.ts$/.test(path)
  );
}

/** 檔名裡帶關卡編號的（art/redesign/maps/2-3.json、assets/glb/shops/2-3-lite.glb） */
export function touchedLevels(paths) {
  const ids = new Set();
  for (const path of paths) {
    const id = /(?:maps|shops|levels\/data)\/([1-6]-[1-6])(?![0-9])/.exec(path)?.[1];
    if (id) ids.add(id);
  }
  return [...ids].sort();
}

/** playwright --grep：指定的測試檔，加上名稱裡有這些關卡的測試。一次跑完，不會重複 */
export function grepFor(levels, specs = []) {
  const parts = specs.map((name) => `(^|[ /])${name}\\.spec\\.ts`);
  if (levels.length) parts.push(`(?<![0-9-])(${levels.join('|')})(?![0-9-])`);
  return parts.join('|');
}

const OPEN_BROWSER = /(browserType\.launch|browser\.newContext|browser\.newPage|context\.newPage):/;

/** 讀 playwright 的 JSON 報告：失敗的測試裡，哪些只是瀏覽器沒開起來 */
export function classifyFailures(report) {
  const openFailures = [];
  const realFailures = [...(report.errors ?? []).map((e) => e.message ?? String(e))];
  const walk = (suite) => {
    for (const spec of suite.specs ?? [])
      for (const t of spec.tests) {
        if (t.status !== 'unexpected') continue;
        const text = t.results
          .flatMap((r) => r.errors ?? (r.error ? [r.error] : []))
          .map((e) => e.message ?? '')
          .join('\n');
        const onlyOpen = OPEN_BROWSER.test(text) && !text.includes('expect(');
        (onlyOpen ? openFailures : realFailures).push(spec.title);
      }
    for (const child of suite.suites ?? []) walk(child);
  };
  for (const suite of report.suites ?? []) walk(suite);
  return { openFailures, realFailures };
}

const git = (...args) => execFileSync('git', args, { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 });
const clean = () => git('status', '--porcelain').trim() === '';
const recordPath = (key) => join(homedir(), '.cache', 'messy-pot', 'passed', `${key}.json`);

function changedFiles() {
  const base = git('merge-base', 'HEAD', BASE).trim();
  const committed = git('diff', '--name-only', '-z', base);
  const untracked = git('ls-files', '--others', '--exclude-standard', '-z');
  return [...new Set(`${committed}${untracked}`.split('\0').filter(Boolean))];
}

let dryRun = false;

function run(command, args, env = {}) {
  console.log(`\n▶ ${[command, ...args].join(' ')}`);
  if (dryRun) return 0;
  const done = spawnSync(command, args, { stdio: 'inherit', env: { ...process.env, ...env } });
  return done.status ?? 1;
}

function must(command, args, env) {
  if (run(command, args, env) !== 0) process.exit(1);
}

/** 瀏覽器沒開起來的只重跑那一個；真的測試失敗不能靠重跑放行 */
function e2e(args, env) {
  const report = join(tmpdir(), `messy-pot-e2e-${process.pid}.json`);
  const full = ['playwright', 'test', ...args, '--trace', 'off', '--reporter=list,json'];
  const vars = { ...env, PLAYWRIGHT_JSON_OUTPUT_NAME: report };
  if (run('npx', full, vars) === 0) return [];
  if (!existsSync(report)) process.exit(1);
  const { openFailures, realFailures } = classifyFailures(JSON.parse(readFileSync(report, 'utf8')));
  if (realFailures.length || !openFailures.length) process.exit(1);
  console.log(`\n瀏覽器沒開起來，只重跑這 ${openFailures.length} 個：${openFailures.join('、')}`);
  must('npx', [...full, '--last-failed'], vars);
  return openFailures;
}

function fullCheck() {
  const key = fingerprint(git('ls-files', '-s', '-z'), process.versions.node.split('.')[0]);
  const wasClean = clean();
  const started = Date.now();
  // 從外面帶進來的篩選不能算進「完整通過」
  for (const name of ['E2E_LEVELS', 'E2E_SCREENS', 'E2E_CREWS']) delete process.env[name];
  must('npm', ['run', 'check']);
  const reopened = e2e([]);
  if (dryRun) return;
  if (!wasClean || !clean()) {
    console.log('\n通過，但工作區有沒提交的改動，不留紀錄。');
    return;
  }
  const record = {
    commit: git('rev-parse', 'HEAD').trim(),
    at: new Date().toISOString(),
    seconds: Math.round((Date.now() - started) / 1000),
    reopened,
  };
  mkdirSync(join(recordPath(key), '..'), { recursive: true });
  writeFileSync(recordPath(key), `${JSON.stringify(record, null, 2)}\n`);
  console.log(`\n完整檢查通過（${record.seconds} 秒），紀錄：${recordPath(key)}`);
}

function levelStage(levels, changed) {
  must('node', ['scripts/check-docs.mjs']);
  must('npm', ['run', 'lint']);
  must('npm', ['run', 'typecheck']);
  must('npx', ['vitest', 'run', '--project', 'unit']);
  const server = changed.filter((p) => /^tests\/server\/.*\.test\.ts$/.test(p) && existsSync(p));
  if (server.length) must('npx', ['vitest', 'run', '--project', 'server', ...server]);
  must('npm', ['run', 'build']);
  const specs = changed
    .filter((p) => /^tests\/e2e\/.*\.spec\.ts$/.test(p) && existsSync(p))
    .map((p) => p.slice('tests/e2e/'.length, -'.spec.ts'.length));
  e2e(['--grep', grepFor(levels, specs)], { E2E_LEVELS: levels.join(',') });
}

function mergeStage(levels) {
  must('npm', ['run', 'check']);
  e2e(['--grep', grepFor(levels, MERGE_SPECS)], { E2E_LEVELS: levels.join(',') });
}

function main(argv) {
  dryRun = argv.includes('--dry-run');
  const [stage, ...ids] = argv.filter((a) => a !== '--dry-run');
  const bad = ids.filter((id) => !/^[1-6]-[1-6]$/.test(id));
  if (bad.length) throw new Error(`看不懂的關卡編號：${bad.join('、')}`);

  if (stage === 'level') {
    if (!ids.length) throw new Error('要指定關卡，例如 npm run check:level -- 2-3');
    const changed = changedFiles();
    const shared = changed.filter((p) => !isLevelOnly(p));
    if (!shared.length) return levelStage(ids, changed);
    console.log(`改到共用的部分，不算單一關卡，改跑合併階段：\n  ${shared.join('\n  ')}`);
    return mergeStage(ids);
  }
  if (stage === 'merge') return mergeStage(ids.length ? ids : touchedLevels(changedFiles()));
  if (stage === 'full') return fullCheck();
  if (stage === 'deploy') {
    if (!clean()) throw new Error('工作區要是乾淨的');
    const key = fingerprint(git('ls-files', '-s', '-z'), process.versions.node.split('.')[0]);
    if (!existsSync(recordPath(key))) {
      console.log('這份程式沒有完整通過的紀錄，跑完整檢查。');
      return fullCheck();
    }
    const record = JSON.parse(readFileSync(recordPath(key), 'utf8'));
    console.log(
      `這份程式已經完整通過（${record.at}，commit ${record.commit.slice(0, 7)}，${record.seconds} 秒）。不重跑，只做線上檢查和玩家紀錄比對。`,
    );
    return;
  }
  throw new Error('用法：test-stage.mjs level|merge|full|deploy [關卡…] [--dry-run]');
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    main(process.argv.slice(2));
  } catch (error) {
    console.error(error.message);
    process.exit(1);
  }
}
