import { existsSync } from 'node:fs';
import { defineConfig, type Plugin } from 'vite';
import { readNotes, readVersion } from './scripts/release-notes.mjs';

const parsePort = (raw: string | undefined, fallback: number, name: string): number => {
  if (!raw) return fallback;
  const n = Number(raw);
  if (!Number.isInteger(n) || n < 1 || n > 65535) throw new Error(`Invalid ${name}: ${raw}`);
  return n;
};

const apiPort = parsePort(process.env.PORT, 8787, 'PORT');
const webPort = parsePort(process.env.WEB_PORT, 5173, 'WEB_PORT');
const api = `http://127.0.0.1:${apiPort}`;

const hasIndex = existsSync('index.html');

/**
 * 首頁暫時由 play.html 提供。另一份畫面（index.html）還沒進版控，兩份挑好之後留一份，
 * 這個外掛就可以拿掉；在那之前，只要 index.html 出現，根網址就自動讓給它。
 */
const playAtRoot: Plugin = {
  name: 'play-at-root',
  configureServer(server) {
    if (hasIndex) return;
    server.middlewares.use((req, _res, next) => {
      const path = req.url?.split('?')[0] ?? '';
      if (path === '/' || path.startsWith('/r/')) req.url = '/play.html';
      next();
    });
  },
  generateBundle: {
    order: 'post',
    handler(_options, bundle) {
      const page = bundle['play.html'];
      // wrangler 對不認得的網址（/r/房號）一律回 index.html
      if (hasIndex || page?.type !== 'asset') return;
      this.emitFile({ type: 'asset', fileName: 'index.html', source: page.source });
    },
  },
};

/**
 * 樣式表不擋第一個畫面（問題 99）：打包後只先下載，main.tsx 執行時才套上，
 * 寫在 play.html 的載入畫面一到就看得到。
 */
const styleAfterBoot: Plugin = {
  name: 'style-after-boot',
  transformIndexHtml: {
    order: 'post',
    handler: (html) =>
      html.replace(
        /<link rel="stylesheet"( crossorigin)? href="(\/assets\/[^"]+\.css)">/g,
        '<link rel="preload" as="style"$1 href="$2" data-app-css>',
      ),
  },
};

/** 網站現在是哪一版。開著舊頁面的人靠它知道更新了（src/client/play/update.ts） */
const versionFile: Plugin = {
  name: 'version-file',
  configureServer(server) {
    server.middlewares.use('/version.json', (_req, res) => {
      res.setHeader('content-type', 'application/json');
      res.end(JSON.stringify({ version: readVersion() }));
    });
  },
  generateBundle() {
    this.emitFile({
      type: 'asset',
      fileName: 'version.json',
      source: JSON.stringify({ version: readVersion() }),
    });
  },
};

export default defineConfig({
  plugins: [styleAfterBoot, playAtRoot, versionFile],
  define: { __VERSION__: JSON.stringify(readVersion()), __NOTES__: JSON.stringify(readNotes()) },
  build: {
    outDir: 'dist/client',
    target: ['es2022', 'safari16'],
    // 首次載入預算由 scripts/check-size.mjs 把關（ADR-0007：≤ 5 MB）
    chunkSizeWarningLimit: 900,
    rollupOptions: { input: hasIndex ? ['index.html', 'play.html'] : ['play.html'] },
  },
  server: {
    port: webPort,
    strictPort: true,
    proxy: {
      '/api': api,
      '/room': { target: api, ws: true },
    },
  },
});
