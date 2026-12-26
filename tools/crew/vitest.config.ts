import { defineConfig } from 'vitest/config';

/** 只跑這個資料夾裡的模擬，不屬於 npm run check */
export default defineConfig({
  root: new URL('../..', import.meta.url).pathname,
  test: { include: ['tools/crew/*.run.ts'], environment: 'node', testTimeout: 14_400_000 },
});
