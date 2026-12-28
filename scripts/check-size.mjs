// 檢查首次載入大小（gzip 後）。上限來自 ADR-0007：5 MB；目標 3 MB。
// 背景音樂（ADR-0052）與各關卡店面模型（ADR-0062）都是按需下載，不算首次載入，另外設上限。
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, relative } from 'node:path';
import { gzipSync } from 'node:zlib';

const root = 'dist/client';
const LIMIT = 5 * 1024 * 1024;
const TARGET = 3 * 1024 * 1024;
const MUSIC_EACH = 1024 * 1024;
const MUSIC_ALL = 8 * 1024 * 1024;
const SHOP_EACH = 200 * 1024;
const SHOP_ALL = 3 * 1024 * 1024;

const walk = (dir) =>
  readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    return statSync(path).isDirectory() ? walk(path) : [path];
  });

const isMusic = (r) => r.file.endsWith('.m4a');
const isShop = (r) => /^assets\/\d+-\d+-lite-.*\.glb$/.test(r.file);
const all = walk(root)
  .filter((f) => !f.endsWith('.map'))
  .map((f) => ({ file: relative(root, f), gzip: gzipSync(readFileSync(f)).length }))
  .sort((a, b) => b.gzip - a.gzip);
const rows = all.filter((r) => !isMusic(r) && !isShop(r));
const shops = all.filter(isShop);
const music = all.filter(isMusic);
const sum = (list) => list.reduce((n, r) => n + r.gzip, 0);
const total = sum(rows);
const kb = (n) => `${(n / 1024).toFixed(1)} KB`;

for (const r of rows.slice(0, 12)) console.log(`${kb(r.gzip).padStart(10)}  ${r.file}`);
console.log(`全部檔案合計（最壞情況的首次載入）：${kb(total)} / 上限 ${kb(LIMIT)}`);
if (total > LIMIT) {
  console.error('超過 5 MB 上限（ADR-0007）');
  process.exit(1);
}
if (total > TARGET) console.warn('超過 3 MB 目標，請檢查素材');

const shopTotal = sum(shops);
console.log(`店面模型 ${shops.length} 間（按需下載，不算首次載入）：${kb(shopTotal)} / 上限 ${kb(SHOP_ALL)}`);
const bigShops = shops.filter((r) => r.gzip > SHOP_EACH);
for (const r of bigShops) console.error(`單間店面超過 ${kb(SHOP_EACH)}：${r.file} ${kb(r.gzip)}`);
if (bigShops.length > 0 || shopTotal > SHOP_ALL) process.exit(1);

const songs = kb(sum(music));
console.log(`背景音樂 ${music.length} 首（不算首次載入）：${songs} / 上限 ${kb(MUSIC_ALL)}`);
const big = music.filter((r) => r.gzip > MUSIC_EACH);
for (const r of big) console.error(`單首超過 ${kb(MUSIC_EACH)}：${r.file} ${kb(r.gzip)}`);
if (big.length > 0 || sum(music) > MUSIC_ALL) process.exit(1);
