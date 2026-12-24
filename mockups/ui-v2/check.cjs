/**
 * 樣張的自動檢查（要先開 npx vite --port 5199）：node mockups/ui-v2/check.cjs [只跑含這段字的，例如 667x375 或 screen=play]
 * 觸控 ≥44、字有沒有被切、泡泡有沒有互相蓋住或壓到分數／時間／食譜欄／臉、牆頂有沒有被切、時間和暫停的距離、顏色對比。另外列出靠太近的位子。
 */
const { chromium } = require('playwright');
const SIZES = [
  { name: '667x375', w: 667, h: 375, q: '' },
  { name: '852x393', w: 852, h: 393, q: '&sl=59&sr=59&sb=21' },
  // 瀏覽器工具列還在的小手機
  { name: '667x325', w: 667, h: 325, q: '' },
];
const pages = [];
for (const s of SIZES) {
  for (const screen of ['lobby', 'menu', 'result']) pages.push([s, `screen=${screen}`]);
  pages.push([s, 'screen=menu&level=1-6'], [s, 'screen=menu&level=2-6']);
  for (const level of ['1-4', '1-6', '2-6']) for (const at of [0, 2, 4]) pages.push([s, `screen=play&level=${level}&at=${at}`]);
}
const only = process.argv[2];
if (only) pages.splice(0, pages.length, ...pages.filter(([s, q]) => `${s.name} ${q}`.includes(only)));
(async () => {
  const b = await chromium.launch({ executablePath: process.env.CHROMIUM || (require('node:fs').existsSync('/opt/pw-browsers/chromium') ? '/opt/pw-browsers/chromium' : undefined), args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  let bad = 0;
  const cells = {};
  const crowded = {};
  await Promise.all([0, 1, 2].map(async (lane) => {
    for (const [s, q] of pages.filter((_, k) => k % 3 === lane)) {
      const p = await b.newPage({ viewport: { width: s.w, height: s.h } });
      const errors = [];
      p.on('pageerror', (e) => errors.push(e.message));
      await p.goto(`http://localhost:5199/mockups/ui-v2/index.html?${q}${s.q}`);
      await p.waitForFunction('window.done === true', null, { timeout: 40000 }).catch(() => errors.push('沒有畫完'));
      const found = await p.evaluate(([w, h]) => {
        const out = [];
        const root = document.getElementById('ui');
        for (const el of root.querySelectorAll('button')) {
          const r = el.getBoundingClientRect();
          if (r.top >= document.querySelector('.scroll')?.getBoundingClientRect().bottom) continue;
          if (r.width < 43.9 || r.height < 43.9) out.push(`觸控太小 ${el.className || el.textContent} ${r.width.toFixed(0)}×${r.height.toFixed(0)}`);
          if (!el.closest('.scroll') && (r.left < 0 || r.right > w + 0.5 || r.bottom > h + 0.5)) out.push(`超出畫面 ${el.className} ${r.left.toFixed(0)}–${r.right.toFixed(0)}`);
        }
        for (const el of root.querySelectorAll('b,small,h1,h2,p,em,span')) {
          if (!el.childNodes.length || [...el.childNodes].some((n) => n.nodeType !== 3)) continue;
          const px = Number.parseFloat(getComputedStyle(el).fontSize);
          const min = 10 * (Number.parseFloat(getComputedStyle(document.documentElement).fontSize) / 10);
          if (px < min) out.push(`字太小 ${el.textContent} ${px}`);
          const box = el.closest('button,li,.card')?.getBoundingClientRect();
          const r = el.getBoundingClientRect();
          if (box && el.className !== 'stand-in' && !el.closest('.bubble,.tray') && r.right > box.right + 1) out.push(`字被切 ${el.textContent}`);
        }
        const time = root.querySelector('.time')?.getBoundingClientRect();
        const pause = root.querySelector('.pause')?.getBoundingClientRect();
        if (time && pause) {
          const gap = Math.max(pause.top - time.bottom, pause.left - time.right);
          if (gap < 8) out.push(`時間和暫停太近 ${gap.toFixed(1)}`);
        }
        const rep = window.report;
        if (rep) {
          const hit = (a, c, g = 0) => a.x + g < c.x + c.w && c.x + g < a.x + a.w && a.y + g < c.y + c.h && c.y + g < a.y + a.h;
          const share = (a, c) => (Math.max(0, Math.min(a.x + a.w, c.x + c.w) - Math.max(a.x, c.x)) * Math.max(0, Math.min(a.y + a.h, c.y + c.h) - Math.max(a.y, c.y))) / (c.w * c.h);
          rep.placed.forEach((a, k) => {
            for (const c of rep.placed.slice(k + 1)) if (hit(a, c, 1)) out.push(`泡泡互相蓋住 ${a.id} ${c.id}`);
            for (const c of rep.hud) if (hit(a, c, 1)) out.push(`泡泡壓到資訊 ${a.id}`);
            for (const c of rep.faces) if (share(a, c) > 0.34) out.push(`泡泡蓋到臉 ${a.id} ${(share(a, c) * 100).toFixed(0)}%`);
            const rail = root.querySelector('.rail').getBoundingClientRect().top;
            if (a.y + a.h > rail || a.y < 0 || a.x < 0 || a.x + a.w > w) out.push(`泡泡出界 ${a.id}`);
          });
          if (rep.asks.length !== rep.placed.length) out.push('有客人沒有泡泡');
          // 只有結帳的泡泡可以寫名字（BENCHMARK §4.5）
          for (const el of root.querySelectorAll('.bubble:not(.pay)')) if (/指名|阿明|小宇|小美|阿華/.test(el.textContent)) out.push(`還沒結帳就指名 ${el.textContent}`);
          // 尖角離自己的客人最近，才不會看成別人的單
          for (const b of rep.placed) {
            const tip = { above: [b.x + b.tail, b.y + b.h + 6], below: [b.x + b.tail, b.y - 6], right: [b.x - 6, b.y + b.h / 2], left: [b.x + b.w + 6, b.y + b.h / 2] }[b.side];
            const far = (g) => Math.hypot(g.x - tip[0], g.y - tip[1]);
            const own = far(rep.guests.find((g) => g.id === b.id));
            const other = rep.guests.find((g) => g.id !== b.id && far(g) < own - 1);
            if (other) out.push(`泡泡指到別的客人 ${b.id} → ${other.id}`);
          }
          if (!!rep.call !== !!root.querySelector('.bubble.pay')) out.push('結帳的客人沒有泡泡');
          rep.names.forEach((n, k) => {
            for (const c of rep.solid) if (share(c, n) > 0.12) out.push(`名牌被泡泡擋到 ${n.seat} ${(share(c, n) * 100).toFixed(0)}%`);
            for (const c of rep.names.slice(k + 1)) if (share(c, n) > 0.12) out.push(`名牌疊在一起 ${n.seat} ${c.seat}`);
          });
          if (rep.wallTop < 0) out.push(`牆被切 ${rep.wallTop}`);
          if (rep.cell < 40) out.push(`格子太小 ${rep.cell}`);
        }
        // 泡泡放得開的最小距離（UI_V2_SPEC「客人泡泡的尺寸」）；太近的位子只列出來，不算問題
        const near = [];
        rep?.seats.forEach((a, k) => {
          for (const c of rep.seats.slice(k + 1)) {
            const [dx, dy] = [Math.abs(a.x - c.x) / rep.u, Math.abs(a.y - c.y) / rep.u];
            if (dx < 71 && dy < 41) near.push(`${a.id}-${c.id} ${dx.toFixed(0)}×${dy.toFixed(0)}`);
          }
        });
        return { out, near, cell: rep?.cell, wall: rep?.wallTop };
      }, [s.w, s.h]);
      if (found.cell) cells[`${s.name} ${q.match(/level=([\d-]+)/)[1]}`] = `格 ${found.cell.toFixed(1)}、牆頂離畫面上緣 ${found.wall.toFixed(1)}`;
      if (s.name === '667x375' && found.near?.length) crowded[q.match(/level=([\d-]+)/)[1]] = found.near.join('、');
      for (const line of [...errors, ...found.out]) { bad++; console.log(s.name, q, '→', line); }
      await p.close();
    }
  }));
  await b.close();
  // 對比（WCAG：一般字 4.5，大字和圖示 3）
  const css = require('node:fs').readFileSync(`${__dirname}/../../src/client/play/theme.css`, 'utf8');
  const v = (n) => { const m = css.match(new RegExp(`--${n}: ([^;]+);`))[1]; return m.startsWith('var') ? v(m.slice(6, -1)) : m; };
  const lum = (hex) => [1, 3, 5].map((k) => Number.parseInt(hex.slice(k, k + 2), 16) / 255).map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4)).reduce((t, c, k) => t + c * [0.2126, 0.7152, 0.0722][k], 0);
  const ratio = (a, c) => { const [x, y] = [lum(a), lum(c)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
  for (const [name, fg, bg, need] of [
    ['內文／紙', v('ink'), v('cream'), 4.5], ['次要字／紙', v('ink-2'), v('cream-2'), 4.5], ['主按鈕白字', '#ffffff', v('main'), 3], ['主按鈕小字', '#ffffff', v('main'), 3.9],
    ['霧藍標籤白字', '#ffffff', v('mist-deep'), 4.5], ['難度綠字', v('sage-deep'), v('enamel'), 4.5], ['難度藍字', v('mist-deep'), v('enamel'), 4.5], ['難度紅褐字', '#a8502e', v('enamel'), 4.5],
    ['扣分', v('tomato'), v('enamel'), 4.5], ['收入', v('main-deep'), v('enamel'), 4.5], ['門檻', v('yolk-deep'), v('enamel'), 4.5], ['招牌字／木頭', '#3b2414', v('wood'), 4.5], ['次要字／底部綠', v('ink-2'), v('sage-light'), 4.5],
  ]) {
    const r = ratio(fg, bg);
    if (r < need) { bad++; console.log(`對比不夠 ${name} ${r.toFixed(2)} < ${need}`); }
  }
  console.log(`${pages.length} 個畫面，問題 ${bad} 個`, cells);
  if (Object.keys(crowded).length) console.log('靠太近、泡泡放不開的位子', crowded);
})();
