// 打包成一個點開就能聽的 HTML，並替每個角色匯出一段六句連播的音檔。
// node mockups/emotes/build.mjs          （只做 HTML）
// node mockups/emotes/build.mjs --audio  （再匯出 m4a；要有 Google Chrome 和 macOS 的 afconvert）
import { execFileSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { build } from 'vite';

const dir = dirname(fileURLToPath(import.meta.url));
const playtest = resolve(dir, '../../docs/playtest');
const page = join(playtest, 'emote-voices.html');

const result = await build({
  configFile: false,
  logLevel: 'warn',
  build: {
    write: false,
    lib: { entry: resolve(dir, 'main.ts'), formats: ['iife'], name: 'emotes', fileName: () => 'main.js' },
  },
});
const code = [result].flat()[0].output[0].code.replace(/<\/script/gi, '<\\/script');
const html = readFileSync(join(dir, 'index.html'), 'utf8').replace(
  '</body>',
  () => `<script>\n${code}</script>\n  </body>`,
);
writeFileSync(page, html);
console.log(`${page}（${(Buffer.byteLength(html) / 1024).toFixed(1)} KB）`);

if (process.argv.includes('--audio')) {
  const { chromium } = await import('@playwright/test');
  const browser = await chromium.launch({ channel: 'chrome' });
  const tab = await browser.newPage();
  await tab.goto(pathToFileURL(page).href);
  const ids = await tab.evaluate(() => window.emotePreview.ids);
  const takes = [];
  for (const [who, id] of ids) takes.push([id, await tab.evaluate((w) => window.emotePreview.render(w), who)]);
  takes.push(['chorus', await tab.evaluate(() => window.emotePreview.renderChorus())]);
  await browser.close();
  // 全部用同一個倍率放大，角色之間的大小聲比例不變
  const loudest = takes.reduce((m, [, samples]) => samples.reduce((n, s) => Math.max(n, Math.abs(s)), m), 0);
  const boost = 0.7 / loudest;
  const tmp = mkdtempSync(join(tmpdir(), 'emotes-'));
  const out = join(playtest, 'emote-voices');
  mkdirSync(out, { recursive: true });
  for (const [id, samples] of takes) {
    const data = Buffer.alloc(samples.length * 2);
    samples.forEach((s, i) => {
      data.writeInt16LE(Math.round(s * boost * 32767), i * 2);
    });
    const head = Buffer.alloc(44);
    head.write('RIFF', 0);
    head.writeUInt32LE(36 + data.length, 4);
    head.write('WAVEfmt ', 8);
    head.writeUInt32LE(16, 16);
    head.writeUInt16LE(1, 20);
    head.writeUInt16LE(1, 22);
    head.writeUInt32LE(32000, 24);
    head.writeUInt32LE(64000, 28);
    head.writeUInt16LE(2, 32);
    head.writeUInt16LE(16, 34);
    head.write('data', 36);
    head.writeUInt32LE(data.length, 40);
    const wav = join(tmp, `${id}.wav`);
    writeFileSync(wav, Buffer.concat([head, data]));
    execFileSync('afconvert', ['-f', 'm4af', '-d', 'aac', '-b', '64000', wav, join(out, `${id}.m4a`)]);
  }
  rmSync(tmp, { recursive: true, force: true });
  console.log(`音檔在 ${out}`);
}
