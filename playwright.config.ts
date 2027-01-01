import { existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { defineConfig } from '@playwright/test';

/**
 * 兩個真的 Chrome 連到本機的正式建置（`npm run test:e2e`）。
 * 用電腦上已安裝的 Google Chrome，不另外下載瀏覽器；資料庫放在自己的資料夾，不影響平常試玩的紀錄。
 */
const port = Number(process.env.E2E_PORT ?? 8790);
/** macOS 走轉接腳本，避免開瀏覽器偶爾卡住（原因寫在腳本裡） */
const macChrome =
  process.platform === 'darwin' && existsSync('/Applications/Google Chrome.app')
    ? fileURLToPath(new URL('tests/e2e/chrome-mac.sh', import.meta.url))
    : undefined;

export default defineConfig({
  testDir: 'tests/e2e',
  outputDir: 'test-results',
  // 一局 2–4 分鐘，用真的時間跑
  timeout: 8 * 60_000,
  expect: { timeout: 15_000 },
  workers: Number(process.env.E2E_WORKERS ?? 3),
  fullyParallel: true,
  reporter: [['list']],
  use: {
    baseURL: `http://localhost:${port}`,
    channel: 'chrome',
    launchOptions: { args: ['--enable-gpu', '--mute-audio'], executablePath: macChrome },
    viewport: { width: 667, height: 375 },
    deviceScaleFactor: 2,
    isMobile: true,
    hasTouch: true,
    locale: 'zh-TW',
    // 點不到就早點說是哪一個，不要等整個測試逾時
    actionTimeout: 30_000,
    navigationTimeout: 30_000,
  },
  webServer: {
    command: `node tests/e2e/serve.mjs ${port}`,
    url: `http://localhost:${port}`,
    timeout: 120_000,
    reuseExistingServer: false,
    gracefulShutdown: { signal: 'SIGTERM', timeout: 5000 },
  },
});
