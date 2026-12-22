import { defineConfig } from 'vite';

const api = 'http://127.0.0.1:8787';

export default defineConfig({
  build: {
    outDir: 'dist/client',
    target: ['es2022', 'safari16'],
    // 首次載入預算由 scripts/check-size.mjs 把關（ADR-0007：≤ 5 MB）
    chunkSizeWarningLimit: 900,
  },
  server: {
    port: 5173,
    proxy: {
      '/api': api,
      '/room': { target: api, ws: true },
    },
  },
});
