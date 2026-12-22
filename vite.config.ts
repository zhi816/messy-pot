import { existsSync } from 'node:fs';
import { defineConfig, type Plugin } from 'vite';

const api = 'http://127.0.0.1:8787';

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

export default defineConfig({
  plugins: [playAtRoot],
  build: {
    outDir: 'dist/client',
    target: ['es2022', 'safari16'],
    // 首次載入預算由 scripts/check-size.mjs 把關（ADR-0007：≤ 5 MB）
    chunkSizeWarningLimit: 900,
    rollupOptions: { input: hasIndex ? ['index.html', 'play.html'] : ['play.html'] },
  },
  server: {
    port: 5173,
    proxy: {
      '/api': api,
      '/room': { target: api, ws: true },
    },
  },
});
