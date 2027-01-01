// 把有新店面的關卡縮圖重新拍一次（問題 25）：
// 用測試伺服器（tests/e2e/serve.mjs，鎖住的關卡也開）逐關進去，
// 在今日菜單那一刻把介面藏起來，拍下新店面本身，縮成 webp 放進 assets/thumbs/。
// 店面模型改了就重跑這一支：node tools/thumbs/make-thumbs.mjs
// 只拍 SHOP_LEVELS（src/client/play/model/view.ts）裡的關卡。名單直接匯入那一份，不從原始碼裡抓：
// 用正規表示式抓會漏掉展開（...）進去的關卡，1-x、2-x 就這樣漏拍過。
// 只想看會拍哪幾關：node tools/thumbs/make-thumbs.mjs --list
import { spawn } from 'node:child_process';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { chromium } from 'playwright-core';
import { SHOP_LEVELS } from '../../src/client/play/model/view.ts';
import { PLAYERS } from '../../tests/e2e/players.mjs';

const PORT = 8797;
const OUT = 'assets/thumbs';
const W = 450;
const H = 300;

const levels = [...SHOP_LEVELS];
if (process.argv.includes('--list')) {
  console.log(levels.join(' '));
  process.exit(0);
}
const nameOf = (id) => JSON.parse(readFileSync(`docs/levels/data/${id}.json`, 'utf8')).name;
console.log('要拍的店面：', levels.join(' '));

const server = spawn('node', ['tests/e2e/serve.mjs', String(PORT)], { stdio: 'inherit' });
const stop = () => server.kill('SIGTERM');
process.on('SIGINT', () => {
  stop();
  process.exit(1);
});
try {
  for (let i = 0; ; i++) {
    try {
      const r = await fetch(`http://localhost:${PORT}/`);
      if (r.ok) break;
    } catch {}
    if (i > 120) throw new Error('測試伺服器起不來');
    await new Promise((d) => setTimeout(d, 1000));
  }
  const browser = await chromium.launch({
    channel: 'chrome',
    args: ['--enable-gpu', '--mute-audio'],
  });
  const context = await browser.newContext({
    viewport: { width: 960, height: 640 },
    deviceScaleFactor: 1,
    isMobile: true,
    hasTouch: true,
    locale: 'zh-TW',
  });
  const page = await context.newPage();
  const saved = {
    profile: { ...PLAYERS[0], name: '拍縮圖', look: { who: 1 } },
    named: true,
    dirty: true,
  };
  await page.addInitScript((text) => {
    if (!localStorage.getItem('messy-pot.profile'))
      localStorage.setItem('messy-pot.profile', text);
  }, JSON.stringify(saved));
  await page.goto(`http://localhost:${PORT}/`);
  await page.getByRole('button', { name: '開房間' }).tap();
  await page.getByRole('button', { name: /^開始/ }).waitFor({ timeout: 30_000 });
  mkdirSync(OUT, { recursive: true });
  for (const id of levels) {
    await page.getByRole('button', { name: new RegExp(`^${nameOf(id)}，`) }).tap();
    // 店面載好「開始」才按得下去；按下去進今日菜單，廚房就在後面
    await page.getByRole('button', { name: /^開始/ }).tap({ timeout: 30_000 });
    await page.getByRole('button', { name: /^看好了/ }).waitFor({ timeout: 60_000 });
    await page.waitForTimeout(900);
    const png = await page.screenshot({
      style: '#ui, #paper { visibility: hidden !important; }',
    });
    const webp = await page.evaluate(
      async ([b64, w, h]) => {
        const img = new Image();
        img.src = `data:image/png;base64,${b64}`;
        await img.decode();
        const canvas = document.createElement('canvas');
        canvas.width = w;
        canvas.height = h;
        // 上下各裁一點背景，店面在縮圖裡大一點；裁完還是 3:2
        const cropH = img.height * 0.92;
        const cropW = cropH * (w / h);
        canvas
          .getContext('2d')
          .drawImage(
            img,
            (img.width - cropW) / 2,
            (img.height - cropH) / 2,
            cropW,
            cropH,
            0,
            0,
            w,
            h,
          );
        return canvas.toDataURL('image/webp', 0.72);
      },
      [png.toString('base64'), W, H],
    );
    const bytes = Buffer.from(webp.split(',')[1], 'base64');
    writeFileSync(`${OUT}/${id}.webp`, bytes);
    console.log(id, nameOf(id), `${(bytes.length / 1024).toFixed(1)} KB`);
    await page.getByRole('button', { name: '回選關' }).tap();
    await page.getByRole('button', { name: /^開始/ }).waitFor({ timeout: 30_000 });
  }
  await browser.close();
} finally {
  stop();
}
