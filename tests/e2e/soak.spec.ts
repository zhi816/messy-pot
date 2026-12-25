/**
 * W35：四個人同一間房連玩六關（1-1 → 4-1 → 5-4 → 3-5 → 2-6 → 1-1）壓力測試。
 * 平常不隨 `npm run test:e2e` 執行；需設定 `E2E_SOAK=1` 才跑：
 *   E2E_SOAK=1 E2E_PORT=8798 E2E_WORKERS=1 npx playwright test tests/e2e/soak.spec.ts
 *
 * 量測重點：
 * - 每關進入 playing 後約第 60 秒量測「廚師1」（持續連線）與「廚師2」（第 3 關重新整理一次）。
 * - 先用 CDP `HeapProfiler.collectGarbage` 清兩次，再讀 `performance.memory.usedJSHeapSize`（另記 CDP `Runtime.getHeapUsage` 對照）。
 * - 同步記錄 2 秒 FPS、`<canvas>` 數量、累計 `webglcontextlost` 次數、目前活躍 WebSocket 數量。
 * - 門檻：第 6 輪（第二次 1-1）記憶體不超過第 1 輪（第一次 1-1）的 120%；canvas、WS 不增加；contextlost 為 0；FPS >= 15；無錯誤。
 */
import { type CDPSession, expect, test, type WebSocket } from '@playwright/test';
import { levelById } from '../../src/shared/levels/index.ts';
import { Cook, closeAll, gather, startLevel } from './cook.ts';

const SOAK_LEVELS = ['1-1', '4-1', '5-4', '3-5', '2-6', '1-1'] as const;
const RELOAD_ROUND_INDEX = 2; // 第 3 輪（5-4）：廚師2 重新整理一次
const RELOAD_AFTER_MS = 25_000;
const PROBE_AT_MS = 60_000;
const FPS_WINDOW_MS = 2_000;
const MIN_FPS = 15;
const MAX_HEAP_RATIO = 1.2;

interface WsTracker {
  open: Set<WebSocket>;
  opened: number;
}

interface Sample {
  round: number;
  level: string;
  tab: string;
  heapBytes: number;
  totalHeapBytes: number;
  cdpHeapBytes: number;
  fps: number;
  canvasCount: number;
  contextLost: number;
  wsOpen: number;
  pwWsOpen: number;
  wsOpened: number;
}

const mb = (bytes: number): string => (bytes / (1024 * 1024)).toFixed(2);

function trackWebSockets(cook: Cook): WsTracker {
  const tracker: WsTracker = { open: new Set(), opened: 0 };
  cook.page.on('websocket', (ws) => {
    tracker.opened += 1;
    tracker.open.add(ws);
    ws.on('close', () => {
      tracker.open.delete(ws);
    });
  });
  return tracker;
}

async function trackPageSensors(cook: Cook): Promise<{ countLost: () => number }> {
  let count = 0;
  await cook.page.exposeFunction('__soakContextLost', () => {
    count += 1;
  });
  await cook.page.addInitScript(() => {
    const win = window as unknown as {
      __soakLost?: number;
      __soakContextLost?: () => void;
      __soakSockets?: Set<globalThis.WebSocket>;
    };
    win.__soakLost = 0;
    document.addEventListener(
      'webglcontextlost',
      () => {
        win.__soakLost = (win.__soakLost ?? 0) + 1;
        win.__soakContextLost?.();
      },
      true,
    );

    const sockets = new Set<globalThis.WebSocket>();
    win.__soakSockets = sockets;
    const NativeWS = window.WebSocket;
    class TrackedWS extends NativeWS {
      constructor(url: string | URL, protocols?: string | string[]) {
        super(url, protocols);
        sockets.add(this);
        this.addEventListener('close', () => {
          sockets.delete(this);
        });
      }
    }
    window.WebSocket = TrackedWS;
  });
  return { countLost: () => count };
}

async function probeTab(
  round: number,
  level: string,
  tab: string,
  cook: Cook,
  cdp: CDPSession,
  ws: WsTracker,
  sensors: { countLost: () => number },
): Promise<Sample> {
  const fps = await cook.page.evaluate(async (ms) => {
    return await new Promise<number>((resolve) => {
      let frames = 0;
      const start = performance.now();
      const tick = () => {
        frames += 1;
        const elapsed = performance.now() - start;
        if (elapsed >= ms) {
          resolve((frames * 1000) / elapsed);
          return;
        }
        requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
    });
  }, FPS_WINDOW_MS);

  await cdp.send('HeapProfiler.collectGarbage');
  await cook.page.waitForTimeout(150);
  await cdp.send('HeapProfiler.collectGarbage');

  const cdpHeap = await cdp.send('Runtime.getHeapUsage');
  const pageStats = await cook.page.evaluate(() => {
    const mem = (performance as unknown as { memory?: { usedJSHeapSize: number; totalJSHeapSize: number } })
      .memory;
    const win = window as unknown as {
      __soakLost?: number;
      __soakSockets?: Set<globalThis.WebSocket>;
    };
    let liveWs = 0;
    for (const s of win.__soakSockets ?? []) {
      if (s.readyState === 0 || s.readyState === 1) liveWs += 1;
    }
    return {
      usedJSHeapSize: mem?.usedJSHeapSize ?? null,
      totalJSHeapSize: mem?.totalJSHeapSize ?? null,
      canvasCount: document.querySelectorAll('canvas').length,
      pageLost: win.__soakLost ?? 0,
      liveWs,
    };
  });

  const heapBytes = pageStats.usedJSHeapSize ?? cdpHeap.usedSize;
  const totalHeapBytes = pageStats.totalJSHeapSize ?? cdpHeap.totalSize;
  const contextLost = Math.max(sensors.countLost(), pageStats.pageLost);
  const pwWsOpen = [...ws.open].filter((w) => !w.isClosed()).length;

  const sample: Sample = {
    round,
    level,
    tab,
    heapBytes,
    totalHeapBytes,
    cdpHeapBytes: cdpHeap.usedSize,
    fps,
    canvasCount: pageStats.canvasCount,
    contextLost,
    wsOpen: pageStats.liveWs,
    pwWsOpen,
    wsOpened: ws.opened,
  };

  console.log(
    `[SOAK] round=${round} level=${level} tab=${tab} heap=${mb(heapBytes)}MB cdpHeap=${mb(cdpHeap.usedSize)}MB totalHeap=${mb(totalHeapBytes)}MB fps=${fps.toFixed(1)} canvas=${sample.canvasCount} lost=${contextLost} wsOpen=${sample.wsOpen} pwWsOpen=${sample.pwWsOpen} wsOpened=${sample.wsOpened}`,
  );
  return sample;
}

test.describe('W35 連玩六關壓力測試', () => {
  test.skip(process.env.E2E_SOAK !== '1', '設定 E2E_SOAK=1 才執行 W35 連玩六關壓力測試');
  test.afterEach(closeAll);

  test('四人同一間房連玩六關（含第 3 關重新整理），記憶體與資源不洩漏', async ({ browser }) => {
    test.setTimeout(35 * 60_000);

    const cooks: Cook[] = [];
    for (let i = 0; i < 4; i += 1) {
      cooks.push(await Cook.open(await browser.newContext(), `廚師${i + 1}`, i));
    }
    const host = cooks[0]!;
    const guest = cooks[1]!;

    const hostWs = trackWebSockets(host);
    const guestWs = trackWebSockets(guest);
    const hostSensors = await trackPageSensors(host);
    const guestSensors = await trackPageSensors(guest);
    const hostCdp = await host.page.context().newCDPSession(host.page);
    const guestCdp = await guest.page.context().newCDPSession(guest.page);
    await hostCdp.send('HeapProfiler.enable');
    await guestCdp.send('HeapProfiler.enable');

    const hostSamples: Sample[] = [];
    const guestSamples: Sample[] = [];

    for (let i = 0; i < SOAK_LEVELS.length; i += 1) {
      const round = i + 1;
      const level = SOAK_LEVELS[i]!;

      if (i === 0) {
        await gather(cooks, level);
      } else {
        await host.button('回選關').tap();
        for (const c of cooks) await c.phase('lobby', 20_000);
        const def = levelById(level)!;
        await host.button(new RegExp(`^${def.name}，`)).tap();
        await expect.poll(() => host.room!.level).toBe(level);
        for (const g of cooks.slice(1)) {
          const mine = g.room!.seats.find((s) => s.i === g.me);
          if (!mine?.ready) {
            await g.page.getByRole('button', { name: '準備', exact: true }).tap();
          }
        }
        await expect
          .poll(() => cooks.slice(1).every((g) => host.room!.seats.find((s) => s.i === g.me)?.ready === true))
          .toBe(true);
      }

      await startLevel(cooks);
      const roundStart = Date.now();

      let guestDone: Promise<void>;
      const othersDone = [cooks[0]!, cooks[2]!, cooks[3]!].map((c) => c.cookUntil());

      if (i === RELOAD_ROUND_INDEX) {
        let stopGuestForReload = false;
        const beforeReload = guest.cookUntil(() => stopGuestForReload);
        guestDone = (async () => {
          await guest.page.waitForTimeout(RELOAD_AFTER_MS);
          stopGuestForReload = true;
          await beforeReload;
          const reloadStart = Date.now();
          const wsBefore = guestWs.opened;
          await guest.page.reload();
          await expect.poll(() => guestWs.opened, { timeout: 20_000 }).toBeGreaterThan(wsBefore);
          await guest.phase('playing', 40_000);
          await expect(guest.page.locator('canvas').first()).toBeVisible({ timeout: 20_000 });
          await expect
            .poll(() => host.room!.seats.find((s) => s.i === guest.me)?.on, { timeout: 20_000 })
            .toBe(true);
          console.log(`[SOAK-RELOAD] round=${round} level=${level} tab=廚師2 ms=${Date.now() - reloadStart}`);
          await guest.cookUntil();
        })();
      } else {
        guestDone = guest.cookUntil();
      }

      // 等到開局第 60 秒依序量測兩個分頁（避免 GC 互相干擾 FPS）
      const waitMs = Math.max(0, PROBE_AT_MS - (Date.now() - roundStart));
      if (waitMs > 0) await host.page.waitForTimeout(waitMs);
      expect(host.room?.phase, `第 ${round} 輪 ${level} 量測時仍在進行中`).toBe('playing');

      const hs = await probeTab(round, level, '廚師1', host, hostCdp, hostWs, hostSensors);
      const gs = await probeTab(round, level, '廚師2', guest, guestCdp, guestWs, guestSensors);
      hostSamples.push(hs);
      guestSamples.push(gs);

      await Promise.all([...othersDone, guestDone]);
      for (const c of cooks) await c.phase('result', 40_000);
      await host.page.waitForTimeout(1_500);

      const r = host.room!.result!;
      console.log(
        `[SOAK-RESULT] round=${round} level=${level} score=${r.score} stars=${r.stars} served=${r.served} missed=${r.missed}`,
      );
      expect(r.stars, `第 ${round} 輪 ${level} 至少 1 星`).toBeGreaterThanOrEqual(1);
    }

    await hostCdp.detach();
    await guestCdp.detach();

    // 先印出兩個分頁的完整前後對照，再跑所有門檻斷言
    for (const [label, samples] of [
      ['廚師1', hostSamples],
      ['廚師2', guestSamples],
    ] as const) {
      const first = samples[0]!;
      const last = samples[samples.length - 1]!;
      const ratio = last.heapBytes / first.heapBytes;
      const cdpRatio = last.cdpHeapBytes / first.cdpHeapBytes;
      console.log(
        `[SOAK-COMPARE] tab=${label} first=${mb(first.heapBytes)}MB last=${mb(last.heapBytes)}MB delta=${mb(last.heapBytes - first.heapBytes)}MB ratio=${(ratio * 100).toFixed(1)}% cdpFirst=${mb(first.cdpHeapBytes)}MB cdpLast=${mb(last.cdpHeapBytes)}MB cdpRatio=${(cdpRatio * 100).toFixed(1)}%`,
      );
    }

    // 錯誤檢查：4 位玩家整個流程不應有 pageerror / console.error
    expect(cooks.flatMap((c) => c.errors)).toEqual([]);

    // 資源與記憶體門檻（不可只印數字）
    for (const [label, samples] of [
      ['廚師1', hostSamples],
      ['廚師2', guestSamples],
    ] as const) {
      const first = samples[0]!;
      const last = samples[samples.length - 1]!;

      for (const s of samples) {
        expect(s.contextLost, `${label} 第 ${s.round} 輪 (${s.level}) webglcontextlost`).toBe(0);
        expect(s.wsOpen, `${label} 第 ${s.round} 輪 (${s.level}) 活躍 WebSocket 數量`).toBe(1);
        expect(s.canvasCount, `${label} 第 ${s.round} 輪 (${s.level}) canvas 數量`).toBe(first.canvasCount);
        expect(s.fps, `${label} 第 ${s.round} 輪 (${s.level}) FPS`).toBeGreaterThanOrEqual(MIN_FPS);
      }

      expect(
        last.heapBytes,
        `${label} 第 6 輪 (1-1) 記憶體不得超過第 1 輪 (1-1) 的 120%`,
      ).toBeLessThanOrEqual(first.heapBytes * MAX_HEAP_RATIO);
    }
  });
});
