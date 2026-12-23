import type { D1Migration } from 'cloudflare:test';

declare global {
  namespace Cloudflare {
    interface Env {
      /** vitest.config.ts 讀入的 migrations */
      TEST_MIGRATIONS: D1Migration[];
    }
  }
}
