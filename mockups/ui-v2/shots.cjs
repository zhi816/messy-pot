/**
 * 重拍 docs/design/ui-v2/shots/（要先開 npx vite --port 5199）：node mockups/ui-v2/shots.cjs
 * 新模型到了就先跑 fetch-models.sh 再跑這個。圖的下方會標明哪些模型是暫用的。
 */
const { chromium } = require('playwright');
const { existsSync, mkdirSync, readFileSync, writeFileSync } = require('node:fs');
const path = require('node:path');
const root = path.join(__dirname, '../..');
const out = path.join(root, 'docs/design/ui-v2/shots');
const grok = path.join(root, 'docs/review-screenshots/a6-mobile-ui-layout');
const NOTE = '模型暫用：廚房、廚具、食材、菜色會重做；角色是新版，還沒定稿。請先看版面。';
const SHOTS = {
  lobby: ['screen=lobby'],
  menu: ['screen=menu'],
  play: ['screen=play&tense'],
  result: ['screen=result'],
  lobbyLow: ['screen=lobby', 667, 325],
  big: ['screen=play&tense&level=1-6'],
  resultLow: ['screen=result', 667, 325],
  now: ['screen=play&tense&kitchen=now'],
  mist: ['screen=lobby&theme=mist'],
  yolk: ['screen=lobby&theme=yolk'],
};
/** 三種泡泡各拍一張近照：[標題, 哪個時刻, 哪個泡泡] */
const CLOSE = [
  ['1. 點餐：不指名', 'screen=play&at=ASK', '.bubble.asking'],
  ['2. 等菜：不指名', 'screen=play&at=ASK', '.bubble:not(.asking):not(.pay)'],
  ['3. 吃完結帳：叫到誰，誰去收', 'screen=play&at=0', '.bubble.pay'],
];
const uri = (buf, type) => `data:image/${type};base64,${buf.toString('base64')}`;

(async () => {
  const exe = '/opt/pw-browsers/chromium';
  const b = await chromium.launch({
    executablePath: process.env.CHROMIUM || (existsSync(exe) ? exe : undefined),
    args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
  });
  const pic = {};
  const jobs = Object.entries(SHOTS);
  await Promise.all([0, 1, 2].map(async (lane) => {
    for (const [name, [q, w = 667, h = 375]] of jobs.filter((_, k) => k % 3 === lane)) {
      const p = await b.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: 2 });
      p.on('pageerror', (e) => { console.error(name, e.message); process.exit(1); });
      await p.goto(`http://localhost:5199/mockups/ui-v2/index.html?${q}`);
      await p.waitForFunction('window.done === true', null, { timeout: 40000 });
      await p.waitForTimeout(200);
      pic[name] = uri(await p.screenshot(), 'png');
      await p.close();
    }
  }));

  const moments = JSON.parse(readFileSync(path.join(__dirname, 'state/1-4-4.json'), 'utf8')).shots;
  const ask = moments.findIndex((s) => Object.values(s.entities).some((o) => o?.ask));
  const close = await Promise.all(CLOSE.map(async ([title, q, find]) => {
    const p = await b.newPage({ viewport: { width: 667, height: 375 }, deviceScaleFactor: 4 });
    await p.goto(`http://localhost:5199/mockups/ui-v2/index.html?${q.replace('ASK', ask)}`);
    await p.waitForFunction('window.done === true', null, { timeout: 40000 });
    await p.waitForTimeout(200);
    const r = await p.locator(find).first().boundingBox();
    const [w, h] = [160, 100];
    const clip = { x: Math.min(667 - w, Math.max(0, r.x + r.width / 2 - w / 2)), y: Math.min(375 - h, Math.max(0, r.y + r.height / 2 - h / 2)), width: w, height: h };
    const src = uri(await p.screenshot({ clip }), 'png');
    await p.close();
    return `<div><h4>${title}</h4><img src="${src}"></div>`;
  }));

  mkdirSync(out, { recursive: true });
  const save = async (file, width, scale, body) => {
    const p = await b.newPage({ viewport: { width, height: 100 }, deviceScaleFactor: scale });
    await p.setContent(`<style>
      body{margin:0;background:#fff;font:700 13px/1.5 'Noto Sans TC','Noto Sans CJK TC',sans-serif;color:#45311f}
      img{display:block;width:100%} p{margin:0;padding:6px 10px;background:#fff3c9}
      .two{display:grid;grid-template-columns:1fr 1fr;gap:8px} h4{margin:0;padding:4px 10px;font-size:14px}
      .three{display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px}
      .crop{height:80px;overflow:hidden;position:relative} .crop img{position:absolute;bottom:0;right:0;width:667px}
    </style>${body}`);
    await p.waitForFunction(() => [...document.images].every((i) => i.complete && i.naturalWidth));
    writeFileSync(path.join(out, file), await p.screenshot({ type: 'jpeg', quality: 88, fullPage: true }));
    await p.close();
  };
  const note = `<p>${NOTE}</p>`;
  const img = (src) => `<img src="${src}">`;
  const old = (f) => uri(readFileSync(path.join(grok, f)), 'jpeg');
  for (const [file, name] of [['1-lobby', 'lobby'], ['2-menu', 'menu'], ['3-play', 'play'], ['4-result', 'result']])
    await save(`${file}.jpg`, 667, 2, img(pic[name]) + note);
  await save('compare.jpg', 1000, 1.8, `<div class="two"><h4>現在（Grok 版）</h4><h4>樣張</h4>${[
    ['lobby-4p-667x325.jpg', 'lobbyLow'], ['play-1-6-667x375.jpg', 'big'], ['result-4p-667x325.jpg', 'resultLow'],
  ].map(([f, n]) => img(old(f)) + img(pic[n])).join('')}</div>${note}`);
  await save('bubbles.jpg', 900, 1.6, `<div class="three">${close.join('')}</div>`);
  await save('kitchen-colors.jpg', 1000, 1.8, `<div class="two"><h4>現在的廚房顏色</h4><h4>樣張：灰綠地磚、霧藍櫃子</h4>${img(pic.now)}${img(pic.play)}</div>${note}`);
  await save('button-colors.jpg', 400, 2, [['蔥綠（樣張）', 'lobby'], ['霧藍', 'mist'], ['蛋黃', 'yolk']].map(([t, n]) => `<h4>${t}</h4><div class="crop">${img(pic[n])}</div>`).join(''));
  await b.close();
})();
