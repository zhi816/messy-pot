/**
 * W39：開放關卡真實顯示卡順暢度與下載大小量測腳本（可重跑）。
 *
 * 用法（先確認無其他 playwright / wrangler / workerd 行程且連接埠空閒）：
 *   E2E_PORT=8798 node docs/playtest/measure-perf.mjs
 *
 * 選用環境變數：
 *   E2E_PORT=8798             本機測試伺服器連接埠（預設 8798）
 *   E2E_NO_BUILD=1            略過 serve.mjs 裡的 vite build（前提是 dist/client 已建置）
 *   PERF_LEVELS=4-1,5-4,2-6   指定要量測的關卡（預設 4-1,5-4,2-6）
 *   PERF_OUT=path/to/out.json 額外將完整 JSON 寫到檔案
 *   PERF_MIN_GUESTS=5         至少幾位客人在場才開始取樣（預設 5，對應四人局 maxOrders=5）
 */
import { spawn } from 'node:child_process';
import { readdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { brotliCompressSync, gzipSync } from 'node:zlib';
import { chromium } from '@playwright/test';
import { PLAYERS } from '../../tests/e2e/players.mjs';

const PORT = Number(process.env.E2E_PORT ?? 8798);
const BASE_URL = `http://localhost:${PORT}`;
const LEVELS = (process.env.PERF_LEVELS ?? '4-1,5-4,2-6').split(',').filter(Boolean);
const MIN_GUESTS = Number(process.env.PERF_MIN_GUESTS ?? 5);
const WAIT_FULL_MS = 105_000;
const WARMUP_MS = 1_500;
const SAMPLE_MS = 20_000;
const CPU_RATES = [1, 4, 6];
const OUT_FILE = process.env.PERF_OUT ?? '';

const DEFAULT_LOOK = { body: 0, hair: 0, hat: 0, face: 0, apron: 0, glass: 0 };

function sleep(ms) {
  return new Promise((r) => setTimeout(r, ms));
}

function walkFiles(dir) {
  const out = [];
  for (const name of readdirSync(dir)) {
    const full = join(dir, name);
    const st = statSync(full);
    if (st.isDirectory()) out.push(...walkFiles(full));
    else out.push({ path: full, rel: full.replace(/^dist\/client\//, ''), raw: st.size });
  }
  return out;
}

function measureDistSize() {
  const files = walkFiles('dist/client').map((f) => {
    const buf = readFileSync(f.path);
    return {
      rel: f.rel,
      raw: f.raw,
      gzip: gzipSync(buf, { level: 9 }).length,
      brotli: brotliCompressSync(buf).length,
    };
  });
  const total = files.reduce(
    (acc, f) => ({ raw: acc.raw + f.raw, gzip: acc.gzip + f.gzip, brotli: acc.brotli + f.brotli }),
    { raw: 0, gzip: 0, brotli: 0 },
  );
  const top12 = [...files].sort((a, b) => b.gzip - a.gzip).slice(0, 12);
  return { count: files.length, total, top12 };
}

async function waitForServer(url, timeoutMs = 120_000) {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    try {
      const res = await fetch(url);
      if (res.ok) return;
    } catch {
      // 尚未啟動
    }
    await sleep(500);
  }
  throw new Error(`伺服器 ${url} 在 ${timeoutMs}ms 內沒有啟動`);
}

function loadLevelMeta(id) {
  const data = JSON.parse(readFileSync(`docs/levels/data/${id}.json`, 'utf8'));
  return { id: data.id, name: data.name, service: data.service, size: data.size };
}

function attachEntityTracker(page) {
  const state = {
    phase: 'boot',
    roomLevel: '',
    orders: new Set(),
    walks: new Set(),
    eatingSeats: new Set(),
    lastTick: 0,
  };
  page.on('websocket', (ws) => {
    ws.on('framereceived', (frame) => {
      let msg;
      try {
        msg = JSON.parse(String(frame.payload));
      } catch {
        return;
      }
      if (msg.t === 'welcome' || msg.t === 'room') {
        state.phase = msg.room.phase;
        state.roomLevel = msg.room.level;
        if (msg.room.phase === 'loading') {
          state.orders.clear();
          state.walks.clear();
          state.eatingSeats.clear();
        }
      } else if (msg.t === 'snap') {
        state.lastTick = msg.k;
        if (msg.f === 1) {
          state.orders.clear();
          state.walks.clear();
          state.eatingSeats.clear();
        }
        const delta = msg.d ?? {};
        for (const [k, v] of Object.entries(delta)) {
          if (k[0] === 'o') {
            if (v === null) state.orders.delete(k);
            else state.orders.add(k);
          } else if (k[0] === 'w') {
            if (v === null) state.walks.delete(k);
            else state.walks.add(k);
          } else if (k[0] === 's') {
            if (v === null) {
              state.eatingSeats.delete(k);
            } else if (typeof v === 'object') {
              if ('eat' in v || 'again' in v) {
                if (v.eat != null || v.again === 1) state.eatingSeats.add(k);
                else state.eatingSeats.delete(k);
              }
            }
          }
        }
      }
    });
  });
  return state;
}

const PERF_INIT_SCRIPT = () => {
  const win = window;
  win.__gpu = { renderer: 'unknown', vendor: 'unknown' };
  const frameStats = { calls: 0, tris: 0 };
  let active = false;
  let deltas = [];
  let drawCalls = [];
  let triangles = [];
  let longTasks = [];
  let lastT = 0;

  try {
    const obs = new PerformanceObserver((list) => {
      if (!active) return;
      for (const e of list.getEntries()) longTasks.push(e.duration);
    });
    obs.observe({ entryTypes: ['longtask'] });
  } catch {
    // 某些環境不支援 longtask
  }

  function triCount(mode, count) {
    // TRIANGLES=4, TRIANGLE_STRIP=5, TRIANGLE_FAN=6
    if (mode === 4) return count / 3;
    if (mode === 5 || mode === 6) return Math.max(0, count - 2);
    return 0;
  }

  function patchProto(proto) {
    if (!proto || proto.__perfPatched) return;
    proto.__perfPatched = true;
    const origGetExt = proto.getExtension;
    proto.getExtension = function (name) {
      const ext = origGetExt.call(this, name);
      if (name === 'WEBGL_debug_renderer_info' && ext && win.__gpu.renderer === 'unknown') {
        try {
          win.__gpu = {
            renderer: String(this.getParameter(ext.UNMASKED_RENDERER_WEBGL)),
            vendor: String(this.getParameter(ext.UNMASKED_VENDOR_WEBGL)),
          };
        } catch {
          // 忽略
        }
      }
      return ext;
    };
    const origDE = proto.drawElements;
    if (origDE) {
      proto.drawElements = function (mode, count, type, offset) {
        if (active) {
          frameStats.calls += 1;
          frameStats.tris += triCount(mode, count);
        }
        return origDE.call(this, mode, count, type, offset);
      };
    }
    const origDA = proto.drawArrays;
    if (origDA) {
      proto.drawArrays = function (mode, first, count) {
        if (active) {
          frameStats.calls += 1;
          frameStats.tris += triCount(mode, count);
        }
        return origDA.call(this, mode, first, count);
      };
    }
    const origDEI = proto.drawElementsInstanced;
    if (origDEI) {
      proto.drawElementsInstanced = function (mode, count, type, offset, instanceCount) {
        if (active) {
          frameStats.calls += 1;
          frameStats.tris += triCount(mode, count) * instanceCount;
        }
        return origDEI.call(this, mode, count, type, offset, instanceCount);
      };
    }
    const origDAI = proto.drawArraysInstanced;
    if (origDAI) {
      proto.drawArraysInstanced = function (mode, first, count, instanceCount) {
        if (active) {
          frameStats.calls += 1;
          frameStats.tris += triCount(mode, count) * instanceCount;
        }
        return origDAI.call(this, mode, first, count, instanceCount);
      };
    }
    const origGetCtx = HTMLCanvasElement.prototype.getContext;
    if (!origGetCtx.__perfGpuHooked) {
      const wrapped = function (type, attrs) {
        const ctx = origGetCtx.call(this, type, attrs);
        if (ctx && (type === 'webgl' || type === 'webgl2') && win.__gpu.renderer === 'unknown') {
          try {
            const dbg = ctx.getExtension('WEBGL_debug_renderer_info');
            if (dbg) {
              win.__gpu = {
                renderer: String(ctx.getParameter(dbg.UNMASKED_RENDERER_WEBGL)),
                vendor: String(ctx.getParameter(dbg.UNMASKED_VENDOR_WEBGL)),
              };
            }
          } catch {
            // 忽略
          }
        }
        return ctx;
      };
      wrapped.__perfGpuHooked = true;
      HTMLCanvasElement.prototype.getContext = wrapped;
    }
  }

  patchProto(window.WebGLRenderingContext?.prototype);
  patchProto(window.WebGL2RenderingContext?.prototype);

  function loop(now) {
    if (active) {
      if (lastT > 0) {
        deltas.push(now - lastT);
        drawCalls.push(frameStats.calls);
        triangles.push(Math.round(frameStats.tris));
      }
      lastT = now;
      frameStats.calls = 0;
      frameStats.tris = 0;
    }
    requestAnimationFrame(loop);
  }
  requestAnimationFrame(loop);

  win.__perfStart = () => {
    deltas = [];
    drawCalls = [];
    triangles = [];
    longTasks = [];
    frameStats.calls = 0;
    frameStats.tris = 0;
    lastT = 0;
    active = true;
  };
  win.__perfStop = () => {
    active = false;
    const sorted = [...deltas].sort((a, b) => a - b);
    const avg = (arr) => (arr.length ? arr.reduce((a, b) => a + b, 0) / arr.length : 0);
    const pct = (p) => (sorted.length ? sorted[Math.min(sorted.length - 1, Math.floor(sorted.length * p))] : 0);
    const totalMs = deltas.reduce((a, b) => a + b, 0);
    const worst1PctCount = Math.max(1, Math.floor(sorted.length * 0.01));
    const worst1PctAvg = avg(sorted.slice(sorted.length - worst1PctCount));
    return {
      frames: deltas.length,
      avgFps: totalMs > 0 ? (deltas.length * 1000) / totalMs : 0,
      low1Fps: worst1PctAvg > 0 ? 1000 / worst1PctAvg : 0,
      p50: pct(0.5),
      p95: pct(0.95),
      maxMs: sorted[sorted.length - 1] ?? 0,
      over33: deltas.filter((d) => d > 33.3).length,
      over50: deltas.filter((d) => d > 50).length,
      over100: deltas.filter((d) => d > 100).length,
      maxLongTask: longTasks.length ? Math.max(...longTasks) : 0,
      drawAvg: avg(drawCalls),
      drawMax: drawCalls.length ? Math.max(...drawCalls) : 0,
      triAvg: avg(triangles),
      triMax: triangles.length ? Math.max(...triangles) : 0,
    };
  };
};

async function openSeededPage(browser, idx, withPerfHook = false) {
  const ctx = await browser.newContext({
    viewport: { width: 667, height: 375 },
    deviceScaleFactor: 2,
    isMobile: true,
    hasTouch: true,
    locale: 'zh-TW',
  });
  const page = await ctx.newPage();
  const saved = {
    profile: {
      ...PLAYERS[idx],
      name: `廚師${idx + 1}`,
      look: { ...DEFAULT_LOOK, hat: idx % 4, hair: idx % 3, apron: idx % 5 },
    },
    named: true,
    dirty: true,
  };
  await page.addInitScript((text) => {
    if (!localStorage.getItem('messy-pot.profile')) localStorage.setItem('messy-pot.profile', text);
  }, JSON.stringify(saved));
  if (withPerfHook) await page.addInitScript(PERF_INIT_SCRIPT);
  return { ctx, page };
}

async function measureLevel(browser, levelId) {
  const meta = loadLevelMeta(levelId);
  console.log(`\n=== 量測 ${meta.id} ${meta.name}（${meta.size[0]}×${meta.size[1]}，${meta.service}）===`);
  const tabs = [];
  for (let i = 0; i < 4; i += 1) tabs.push(await openSeededPage(browser, i, i === 0));
  const host = tabs[0].page;
  const hostState = attachEntityTracker(host);

  try {
    await host.goto(BASE_URL);
    await host.getByRole('button', { name: '開房間' }).tap();
    const waitLobby = async (st, label) => {
      const t0 = Date.now();
      while (st.phase !== 'lobby') {
        if (Date.now() - t0 > 30_000) throw new Error(`${label} 未進入 lobby`);
        await sleep(100);
      }
    };
    await waitLobby(hostState, 'host');
    const code = host.url().match(/\/r\/([2-9A-HJ-NP-Z]{4})/)?.[1];
    if (!code) throw new Error(`無法從網址讀取房號：${host.url()}`);

    const guestStates = tabs.slice(1).map((t) => attachEntityTracker(t.page));
    for (let i = 0; i < 3; i += 1) {
      await tabs[i + 1].page.goto(`${BASE_URL}/r/${code}`);
      await waitLobby(guestStates[i], `guest${i + 2}`);
    }

    await host.getByRole('button', { name: new RegExp(`^${meta.name}，`) }).tap();
    await sleep(300);
    for (const t of tabs.slice(1)) {
      await t.page.getByRole('button', { name: '準備', exact: true }).tap();
    }
    await sleep(400);

    const startAt = Date.now();
    await host.getByRole('button', { name: /^開始/ }).tap();
    const states = [hostState, ...guestStates];
    while (!states.every((s) => s.phase === 'playing')) {
      if (Date.now() - startAt > 45_000) throw new Error(`${levelId} 進入 playing 逾時`);
      await sleep(100);
    }
    await host.locator('canvas').first().waitFor({ state: 'visible', timeout: 15_000 });
    const enterSec = (Date.now() - startAt) / 1000;

    // 等客人坐滿（至少 MIN_GUESTS 位且沒有客人正在走進門）
    const waitStart = Date.now();
    let seated = 0;
    let walks = 0;
    let orders = 0;
    let eating = 0;
    while (Date.now() - waitStart < WAIT_FULL_MS) {
      orders = hostState.orders.size;
      eating = hostState.eatingSeats.size;
      walks = hostState.walks.size;
      seated = orders + eating;
      if (seated >= MIN_GUESTS && walks === 0) break;
      await sleep(500);
    }
    const waitedSec = (Date.now() - waitStart) / 1000;
    console.log(
      `進關 ${enterSec.toFixed(2)}s | 等待 ${waitedSec.toFixed(1)}s 後開始取樣：orders=${orders} eating=${eating} walks=${walks} totalSeated=${seated}`,
    );

    const gpu = await host.evaluate(() => window.__gpu);
    console.log(`GPU: ${gpu.renderer} (${gpu.vendor})`);
    if (/swiftshader/i.test(gpu.renderer)) {
      throw new Error(`偵測到軟體繪圖 (${gpu.renderer})，請確認 Chrome 硬體加速可用`);
    }

    const resources = await host.evaluate(() => {
      const entries = performance.getEntriesByType('resource');
      let transfer = 0;
      let decoded = 0;
      for (const e of entries) {
        if (typeof e.transferSize === 'number') transfer += e.transferSize;
        if (typeof e.decodedBodySize === 'number') decoded += e.decodedBodySize;
      }
      return { requests: entries.length, transferKB: transfer / 1024, decodedKB: decoded / 1024 };
    });
    console.log(
      `ResourceTiming: requests=${resources.requests} transfer=${resources.transferKB.toFixed(1)}KB decoded=${resources.decodedKB.toFixed(1)}KB`,
    );

    const cdp = await tabs[0].ctx.newCDPSession(host);
    const results = [];
    let tapStep = 0;
    const tapCoords = [
      [250, 190],
      [330, 190],
      [410, 190],
      [300, 235],
    ];

    for (const rate of CPU_RATES) {
      await cdp.send('Emulation.setCPUThrottlingRate', { rate });
      await sleep(WARMUP_MS);
      await host.evaluate(() => window.__perfStart());
      const endAt = Date.now() + SAMPLE_MS;
      while (Date.now() < endAt) {
        const [x, y] = tapCoords[tapStep % tapCoords.length];
        tapStep += 1;
        await tabs[(tapStep % 3) + 1].page.touchscreen.tap(x, y).catch(() => {});
        await sleep(1_800);
      }
      const m = await host.evaluate(() => window.__perfStop());
      results.push({ rate, ...m });
      console.log(
        `  CPU ${rate}× | FPS=${m.avgFps.toFixed(1)} low1=${m.low1Fps.toFixed(1)} p50=${m.p50.toFixed(1)} p95=${m.p95.toFixed(1)} max=${m.maxMs.toFixed(1)}ms | LT=${m.maxLongTask.toFixed(0)}ms | DC=${m.drawAvg.toFixed(1)}/${m.drawMax} | tris=${Math.round(m.triAvg)}/${m.triMax} | >33=${m.over33}`,
      );
    }
    await cdp.send('Emulation.setCPUThrottlingRate', { rate: 1 });
    await cdp.detach();

    return {
      level: meta.id,
      name: meta.name,
      size: meta.size,
      service: meta.service,
      enterSec,
      waitedSec,
      snapshotGuests: { orders, eating, walks, totalSeated: seated },
      gpu,
      resources,
      results,
    };
  } finally {
    for (const t of tabs) await t.ctx.close();
  }
}

async function main() {
  console.log(`啟動測試伺服器：node tests/e2e/serve.mjs ${PORT}`);
  const server = spawn('node', ['tests/e2e/serve.mjs', String(PORT)], {
    stdio: ['ignore', 'pipe', 'pipe'],
    env: process.env,
  });
  server.stderr.on('data', (d) => process.stderr.write(d));

  try {
    await waitForServer(BASE_URL);
    const dist = measureDistSize();
    console.log(
      `dist/client: ${dist.count} 檔 | raw=${(dist.total.raw / 1024).toFixed(1)}KB | gzip=${(dist.total.gzip / 1024).toFixed(1)}KB | brotli=${(dist.total.brotli / 1024).toFixed(1)}KB`,
    );

    const browser = await chromium.launch({
      channel: 'chrome',
      args: ['--enable-gpu', '--mute-audio'],
    });
    const levelReports = [];
    try {
      for (const lid of LEVELS) {
        levelReports.push(await measureLevel(browser, lid));
      }
    } finally {
      await browser.close();
    }

    const report = {
      timestamp: new Date().toISOString(),
      port: PORT,
      minGuests: MIN_GUESTS,
      sampleMs: SAMPLE_MS,
      dist,
      levels: levelReports,
    };
    if (OUT_FILE) {
      writeFileSync(OUT_FILE, JSON.stringify(report, null, 2), 'utf8');
      console.log(`完整 JSON 已寫入 ${OUT_FILE}`);
    } else {
      console.log('\n---PERF_JSON---');
      console.log(JSON.stringify(report));
    }
  } finally {
    server.kill('SIGTERM');
    await sleep(800);
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
