// 檢查 MD 文件有沒有照 project-docs skill 的規則寫。不用裝任何套件：node scripts/check-docs.mjs [資料夾]
// 規則寫在 .claude/skills/project-docs/SKILL.md，改規則時兩邊一起改。
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { dirname, join, relative, resolve } from 'node:path';

const root = resolve(process.argv[2] ?? '.');
const RULES_START = '2026-12-29 14:45'; // 這個時間以後的紀錄才照新格式，更早的舊文不改
const FIELDS = ['做了什麼', '為什麼這樣做', '怎麼確認的', '宇說了什麼', '還沒做完、卡在哪', '要 Claude 看的'];
const TABLE = ['工作', '誰在做', '分支、commit', '做到哪', '下一步、卡在哪'];
const CORE = ['LEAD_LOG', 'REQUIREMENTS', 'ISSUES', 'RELEASES', 'LEAD'];

const problems = [];
const has = (path) => existsSync(join(root, path));
const read = (path) => readFileSync(join(root, path), 'utf8').split(/\r?\n/);
const fail = (path, line, text) => problems.push(`${path}:${line} ${text}`);

/** 找出所有 MD，不看第三方 skill 和套件。 */
function markdownFiles(dir = root) {
  return readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
    const path = join(dir, entry.name);
    if (entry.isDirectory()) {
      return ['node_modules', '.git', 'dist', '.claude', '.agents', '.wrangler'].includes(entry.name)
        ? []
        : markdownFiles(path);
    }
    return entry.name.endsWith('.md') ? [relative(root, path)] : [];
  });
}

/** 程式碼區塊裡的內容是範例，換成空行，行號不變。 */
function withoutCode(lines) {
  let inside = false;
  return lines.map((line) => {
    if (/^\s*```/.test(line)) {
      inside = !inside;
      return '';
    }
    return inside ? '' : line;
  });
}

function checkLog(path) {
  const lines = withoutCode(read(path));
  const sections = lines.flatMap((line, i) =>
    line.startsWith('## ') ? [{ name: line.slice(3).trim(), i }] : [],
  );
  const names = sections.map((section) => section.name);
  const expected = ['現在進行中', '怎麼寫這份紀錄', '紀錄'];
  if (names.join('｜') !== expected.join('｜')) {
    fail(
      path,
      (sections[0]?.i ?? 0) + 1,
      `章節要剛好是「${expected.join('」「')}」，現在是「${names.join('」「')}」`,
    );
    return;
  }
  checkTable(path, lines.slice(0, sections[1].i), sections[0].i);
  checkEntries(path, lines, sections[2].i + 1);
}

function checkTable(path, lines, start) {
  if (!lines.slice(start).some((line) => /更新：\d{4}-\d{2}-\d{2} \d{2}:\d{2}，\S/.test(line))) {
    fail(path, start + 1, '「現在進行中」要有「更新：YYYY-MM-DD HH:MM，名字」');
  }
  const rows = lines.flatMap((line, i) => (i > start && line.startsWith('|') ? [{ line, i }] : []));
  const cells = (line) =>
    line
      .trim()
      .replace(/^\||\|$/g, '')
      .split(/(?<!\\)\|/)
      .map((cell) => cell.trim());
  if (!rows.length || cells(rows[0].line).join('｜') !== TABLE.join('｜')) {
    fail(path, (rows[0]?.i ?? start) + 1, `表頭要是「${TABLE.join('｜')}」`);
    return;
  }
  for (const { line, i } of rows.slice(2)) {
    const row = cells(line);
    if (row.length !== TABLE.length) fail(path, i + 1, `這列有 ${row.length} 欄，要 ${TABLE.length} 欄`);
    else if (row.some((cell) => !cell)) fail(path, i + 1, '五欄都要填，沒有就寫「無」');
  }
}

function checkEntries(path, lines, start) {
  const heads = lines.flatMap((line, i) => (i >= start && line.startsWith('### ') ? [{ line, i }] : []));
  let previous = '9999';
  let oldest = '';
  heads.forEach(({ line, i }, index) => {
    const when = line.match(/^### (\d{4}-\d{2}-\d{2} \d{2}:\d{2})｜/)?.[1];
    if (!when) {
      fail(path, i + 1, '標題要是「### YYYY-MM-DD HH:MM｜誰｜接班、完成、審查、決定或交班」');
      return;
    }
    if (when > previous) fail(path, i + 1, '最新的紀錄要放最上面');
    previous = when;
    if (!oldest) {
      const day = new Date(`${when.slice(0, 10)}T00:00:00Z`);
      day.setUTCDate(day.getUTCDate() - 1);
      oldest = day.toISOString().slice(0, 10);
    }
    if (when.slice(0, 10) < oldest) fail(path, i + 1, '超過 2 天，整筆搬到 LEAD_LOG.archive.md');
    if (when < RULES_START) return;
    if (!/^### [^｜]+｜[^｜]+｜(接班|完成|審查|決定|交班)(：.+)?$/.test(line)) {
      fail(path, i + 1, '標題第三段只能是：接班、完成、審查、決定、交班，後面可加「：說明」');
    }
    const body = lines.slice(i + 1, heads[index + 1]?.i);
    const found = body.flatMap((text, n) => {
      const field = text.match(/^- ([^：]+)：(.*)$/);
      return field ? [{ name: field[1], text: field[2].trim(), n }] : [];
    });
    if (found.map((field) => field.name).join('｜') !== FIELDS.join('｜')) {
      fail(path, i + 1, `要有六行，順序是：${FIELDS.join('、')}`);
      return;
    }
    for (const { name, text, n } of found) {
      if (!text && !/^\s+\S/.test(body[n + 1] ?? ''))
        fail(path, i + 2 + n, `「${name}」沒寫，沒有就寫「無」`);
    }
  });
}

function checkRequirements(path) {
  let current = false;
  withoutCode(read(path)).forEach((line, i) => {
    if (line.startsWith('## ')) current = (line.match(/^## (\d{4}-\d{2}-\d{2})/)?.[1] ?? '') >= '2026-12-29';
    else if (current && line.startsWith('- ') && !/^- 【(宇|定|未定)】/.test(line)) {
      fail(path, i + 1, '每一條要用【宇】、【定】或【未定】開頭');
    }
  });
}

function checkBoard(path) {
  withoutCode(read(path)).forEach((line, i) => {
    const when = line.startsWith('#') && line.match(/(\d{4}-\d{2}-\d{2})/)?.[1];
    if (when && when >= '2026-12-29') fail(path, i + 1, '協作板已停用，進度寫到 LEAD_LOG.md');
  });
}

function checkPrivate(path) {
  read(path).forEach((line, i) => {
    if (/[\w-]+\.[\w-]+\.workers\.dev/i.test(line)) fail(path, i + 1, '公開專案不能寫線上網址');
    if (/[\w.+-]+@(gmail|icloud|yahoo|hotmail|outlook)\./i.test(line))
      fail(path, i + 1, '公開專案不能寫個人信箱');
  });
}

function checkLinks(path) {
  withoutCode(read(path)).forEach((line, i) => {
    for (const [, target] of line.replace(/`[^`]*`/g, '').matchAll(/\]\(([^)\s]+)\)/g)) {
      const file = target.split('#')[0];
      // 圖片可能只放在程式分支，不檢查
      if (!file || /^[a-z]+:/i.test(file) || /\.(png|jpe?g|webp|gif)$/i.test(file)) continue;
      if (!existsSync(resolve(root, dirname(path), decodeURI(file))))
        fail(path, i + 1, `連結打不開：${target}`);
    }
  });
}

function checkArchive(path) {
  const main = path.replace(/\.archive\.md$/, '.md');
  if (!has(main)) return; // 整份封存，本來就沒有主檔
  const name = path.split('/').at(-1);
  if (!read(main).some((line) => line.includes(`](${name})`))) fail(main, 1, `開頭要有封存檔 ${name} 的連結`);
}

const files = markdownFiles();
files.forEach(checkPrivate);
files.filter((path) => path.endsWith('.archive.md')).forEach(checkArchive);

if (has('package.json')) {
  // 程式分支：交接文件只有 claude/multi-ai-handoff 有，這裡不能另外長一份
  for (const name of ['LEAD_LOG', 'LEAD_LOG.archive', 'LEAD', 'AI_BOARD']) {
    if (has(`docs/${name}.md`))
      fail(`docs/${name}.md`, 1, '這份只放在 claude/multi-ai-handoff 分支，不要放進程式分支');
  }
} else {
  for (const name of CORE) {
    if (has(`docs/${name}.md`)) checkLinks(`docs/${name}.md`);
    else fail(`docs/${name}.md`, 1, '這份文件不見了');
  }
  if (has('docs/LEAD_LOG.md')) checkLog('docs/LEAD_LOG.md');
  if (has('docs/REQUIREMENTS.md')) checkRequirements('docs/REQUIREMENTS.md');
  if (has('docs/AI_BOARD.md')) checkBoard('docs/AI_BOARD.md');
  files.filter((path) => path.endsWith('-WORK_ORDER.md')).forEach(checkLinks);
}

if (problems.length) {
  console.error(`文件檢查：${problems.length} 個地方要改。規則看 .claude/skills/project-docs/SKILL.md`);
  for (const problem of problems) console.error(`  ${problem}`);
  process.exit(1);
}
console.log(`文件檢查通過（${files.length} 份 MD）`);
