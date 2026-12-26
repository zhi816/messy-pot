import { defineConfig } from 'vitest/config';

/** 只跑這個資料夾裡的模擬，不屬於 npm run check */
export default defineConfig({
  root: new URL('../..', import.meta.url).pathname,
  test: { include: ['tools/arrivals/*.run.ts'], environment: 'node', testTimeout: 1_800_000 },
});
