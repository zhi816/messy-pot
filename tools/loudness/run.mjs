// 量遊戲實際輸出的響度：node tools/loudness/run.mjs [音樂%] [音效%]（不給就用預設值 45、60）
// 需要 Google Chrome。
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { chromium } from '@playwright/test';
import { build } from 'vite';

const dir = dirname(fileURLToPath(import.meta.url));
const volumes = {
  music: Number(process.argv[2] ?? 45) / 100,
  sfx: Number(process.argv[3] ?? 60) / 100,
};

const result = await build({
  configFile: false,
  logLevel: 'warn',
  build: {
    write: false,
    lib: { entry: resolve(dir, 'main.ts'), formats: ['iife'], name: 'loudness', fileName: () => 'main.js' },
  },
});
const code = [result].flat()[0].output[0].code.replace(/<\/script/gi, '<\\/script');
const tmp = mkdtempSync(join(tmpdir(), 'loudness-'));
const page = join(tmp, 'index.html');
writeFileSync(page, `<!doctype html><meta charset="utf-8"><script>\n${code}</script>`);

const browser = await chromium.launch({ channel: 'chrome' });
try {
  const tab = await browser.newPage();
  const errors = [];
  tab.on('pageerror', (e) => errors.push(e.message));
  await tab.goto(pathToFileURL(page).href);
  const show = (name, r) =>
    console.log(
      `${name.padEnd(22)} 積分 ${r.integrated.toFixed(1).padStart(6)}  瞬時最大 ${r.momentary.toFixed(1).padStart(6)}  真實峰值 ${r.truePeak.toFixed(1).padStart(6)}`,
    );
  console.log(`音樂 ${volumes.music * 100}%、音效 ${volumes.sfx * 100}%（LUFS / dBTP）`);
  for (const which of ['lobby', 'kitchen', 'rush']) {
    for (const [label, v] of [
      ['混合', volumes],
      ['只有音樂', { music: volumes.music, sfx: 0 }],
      ['只有音效', { music: 0, sfx: volumes.sfx }],
    ]) {
      show(`${which} ${label}`, await tab.evaluate(([w, x]) => window.loudness.segment(w, x), [which, v]));
    }
  }
  for (const name of ['door', 'warn', 'burnt', 'fire', 'rush', 'call', 'serveGreen', 'order', 'cooked', 'take']) {
    show(name, await tab.evaluate(([n, x]) => window.loudness.single(n, x), [name, { music: 0, sfx: volumes.sfx }]));
  }
  show('rush 兩個滑桿全滿', await tab.evaluate(() => window.loudness.segment('rush', { music: 1, sfx: 1 })));
  if (errors.length) throw new Error(errors.join('\n'));
} finally {
  await browser.close();
  rmSync(tmp, { recursive: true, force: true });
}
