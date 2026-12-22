// 檢查首次載入大小（gzip 後）。上限來自 ADR-0007：5 MB；目標 3 MB。
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, relative } from 'node:path';
import { gzipSync } from 'node:zlib';

const root = 'dist/client';
const LIMIT = 5 * 1024 * 1024;
const TARGET = 3 * 1024 * 1024;

const walk = (dir) =>
  readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    return statSync(path).isDirectory() ? walk(path) : [path];
  });

const rows = walk(root)
  .filter((f) => !f.endsWith('.map'))
  .map((f) => ({ file: relative(root, f), gzip: gzipSync(readFileSync(f)).length }))
  .sort((a, b) => b.gzip - a.gzip);
const total = rows.reduce((sum, r) => sum + r.gzip, 0);
const kb = (n) => `${(n / 1024).toFixed(1)} KB`;

for (const r of rows.slice(0, 12)) console.log(`${kb(r.gzip).padStart(10)}  ${r.file}`);
console.log(`全部檔案合計（最壞情況的首次載入）：${kb(total)} / 上限 ${kb(LIMIT)}`);
if (total > LIMIT) {
  console.error('超過 5 MB 上限（ADR-0007）');
  process.exit(1);
}
if (total > TARGET) console.warn('超過 3 MB 目標，請檢查素材');
