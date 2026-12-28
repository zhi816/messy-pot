import { appendFileSync, existsSync, mkdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { expect, test } from '@playwright/test';
import type { CallWire } from '../../src/shared/sim/types.ts';
import { Cook, closeAll, gather } from './cook.ts';

test.skip(process.env.R2_PLAYTEST !== '1', '設定 R2_PLAYTEST=1 才執行 0.1.5.2 R2 32 場真玩測試');
test.afterEach(closeAll);

interface GamePlan {
  level: string;
  crew: number;
  shots: boolean;
}

const LEVELS = ['4-1', '4-2', '4-3', '4-4', '4-5', '4-6', '5-1', '5-2', '5-3', '5-4', '5-5', '5-6'] as const;
const EXTRA_CREWS = new Set(['4-1', '4-6', '5-1', '5-6']);

const ALL_PLANS: GamePlan[] = [];
for (const level of LEVELS) {
  ALL_PLANS.push({ level, crew: 4, shots: true });
  ALL_PLANS.push({ level, crew: 1, shots: false });
  if (EXTRA_CREWS.has(level)) {
    ALL_PLANS.push({ level, crew: 2, shots: false });
    ALL_PLANS.push({ level, crew: 3, shots: false });
  }
}

const CREW_FILTER = process.env.R2_CREW_FILTER
  ? new Set(process.env.R2_CREW_FILTER.split(',').map((s) => Number(s.trim())))
  : null;
const LEVEL_FILTER = process.env.R2_LEVEL_FILTER
  ? new Set(process.env.R2_LEVEL_FILTER.split(',').map((s) => s.trim()))
  : null;

const PLANS = ALL_PLANS.filter((p) => {
  if (CREW_FILTER && !CREW_FILTER.has(p.crew)) return false;
  if (LEVEL_FILTER && !LEVEL_FILTER.has(p.level)) return false;
  return true;
});

const SHOT_DIR = process.env.R2_SHOT_DIR ?? 'docs/playtest/2026-12-28-grok-0152-r2';
const LOG_FILE = process.env.R2_LOG_FILE ?? '/tmp/playtest-0152-r2-results.jsonl';
const RESUME = process.env.R2_RESUME === '1';
const NAMES = ['測試A', '測試B', '測試C', '測試D'] as const;

function alreadyPassed(level: string, crew: number): boolean {
  if (!RESUME || !existsSync(LOG_FILE)) return false;
  const lines = readFileSync(LOG_FILE, 'utf8').split('\n').filter(Boolean);
  for (const line of lines) {
    try {
      const r = JSON.parse(line) as { level?: string; crew?: number; portions?: number; errors?: unknown[] };
      if (r.level === level && r.crew === crew && (r.portions ?? 0) > 0 && (r.errors?.length ?? 0) === 0) {
        return true;
      }
    } catch {
      // ignore malformed line
    }
  }
  return false;
}

/** 並行按「看好了」，避免多頁 3D GLB 載入時串行排隊逾時 */
async function startLevelParallel(cooks: Cook[]): Promise<void> {
  await cooks[0]!.button(/^開始/).tap({ timeout: 60_000 });
  await Promise.all(cooks.map((c) => c.button(/^看好了/).tap({ timeout: 90_000 })));
  await Promise.all(cooks.map((c) => c.phase('playing', 90_000)));
}

for (const plan of PLANS) {
  test(`R2 ${plan.level} ${plan.crew}P 完整跑完`, async ({ browser }) => {
    test.skip(alreadyPassed(plan.level, plan.crew), 'already passed in log');
    test.setTimeout(10 * 60_000);

    const cooks: Cook[] = [];
    for (let i = 0; i < plan.crew; i += 1) {
      // 4P 場：測試A=667x325、測試B=844x390，deviceScaleFactor=1 確保實際像素 === 檔名尺寸
      const viewport = plan.shots && i === 0 ? { width: 667, height: 325 } : { width: 844, height: 390 };
      const ctx = await browser.newContext({ viewport, deviceScaleFactor: 1 });
      cooks.push(await Cook.open(ctx, NAMES[i]!, i));
    }

    await gather(cooks, plan.level);
    await startLevelParallel(cooks);

    const startWall = Date.now();
    let midShotTaken = false;
    let payShotPairTaken = false;
    // 防止同刻多位 Bot 互搶同一個工作站（保留 400ms 錯開）
    const claimed = new Map<string, { seat: number; until: number }>();

    const chefTrack = cooks.map((c) => ({
      seat: c.me,
      lastX: -1,
      lastY: -1,
      lastScreen: c.screenIndex(),
      moves: 0,
      zoneSwitches: 0,
      switchedAt: 0,
      movedAfterSwitch: true,
      tapsAfterSwitchWithoutMove: 0,
      stuckAfterSwitch: 0,
      maxIdleStreakTicks: 0,
      idleStreak: 0,
      payCallSeen: 0,
      payCallCleared: 0,
      payCallShots: [] as string[],
      lastHadMyCall: false,
    }));

    const loops = cooks.map(async (c, idx) => {
      const tr = chefTrack[idx]!;
      // 錯開起始相位，避免 2P/3P/4P 同時同 tick 點同一張砧板或鍋子
      if (idx > 0) await c.page.waitForTimeout(idx * 90);

      while (c.room && c.room.phase === 'playing') {
        const now = Date.now();
        const prevTaps = c.taps;
        const chosen = await c.cook((id) => {
          const hit = claimed.get(id);
          return Boolean(hit && hit.seat !== c.me && hit.until > now);
        });
        const tapped = c.taps > prevTaps;
        if (chosen && tapped) {
          claimed.set(chosen, { seat: c.me, until: Date.now() + 450 });
        }

        const wire = c.entity(`c${c.me}`) as { x?: number; y?: number } | undefined;
        const x = wire?.x ?? -1;
        const y = wire?.y ?? -1;
        const scr = c.screenIndex();

        if (scr !== tr.lastScreen) {
          tr.zoneSwitches += 1;
          tr.switchedAt = Date.now();
          tr.movedAfterSwitch = false;
          tr.tapsAfterSwitchWithoutMove = 0;
          tr.lastScreen = scr;
        }

        if (x !== -1 && (x !== tr.lastX || y !== tr.lastY)) {
          if (tr.lastX !== -1) {
            tr.moves += 1;
            tr.movedAfterSwitch = true;
            tr.tapsAfterSwitchWithoutMove = 0;
          }
          tr.idleStreak = 0;
          tr.lastX = x;
          tr.lastY = y;
        } else {
          tr.idleStreak += 1;
          if (tr.idleStreak > tr.maxIdleStreakTicks) tr.maxIdleStreakTicks = tr.idleStreak;
          if (!tr.movedAfterSwitch && tapped) {
            tr.tapsAfterSwitchWithoutMove += 1;
            if (tr.tapsAfterSwitchWithoutMove === 8 && Date.now() - tr.switchedAt > 4_000) {
              tr.stuckAfterSwitch += 1;
            }
          }
        }

        // 問題 65 檢查：「客人叫你收錢」畫在 canvas 上，記錄叫號狀態並於 4P 場實拍收前／收後截圖
        const call = c.entity('n') as unknown as CallWire | undefined;
        const hasMyCall = call?.seat === c.me;
        if (hasMyCall && !tr.lastHadMyCall) {
          tr.payCallSeen += 1;
          if (plan.shots && !payShotPairTaken && idx > 0) {
            mkdirSync(SHOT_DIR, { recursive: true });
            const beforeName = `${plan.level}-paycall-before-844x390.jpg`;
            await c.page
              .screenshot({ path: join(SHOT_DIR, beforeName), type: 'jpeg', quality: 85, timeout: 30_000 })
              .then(() => tr.payCallShots.push(beforeName))
              .catch(() => {});
          }
        }
        if (!hasMyCall && tr.lastHadMyCall) {
          tr.payCallCleared += 1;
          if (plan.shots && !payShotPairTaken && tr.payCallShots.length === 1 && idx > 0) {
            payShotPairTaken = true;
            await c.page.waitForTimeout(350);
            const afterName = `${plan.level}-paycall-after-844x390.jpg`;
            await c.page
              .screenshot({ path: join(SHOT_DIR, afterName), type: 'jpeg', quality: 85, timeout: 30_000 })
              .then(() => tr.payCallShots.push(afterName))
              .catch(() => {});
          }
        }
        tr.lastHadMyCall = hasMyCall;

        // 4P 場中段雙尺寸截圖（開局 45 秒後且已得分，或 60 秒強制拍）
        if (
          plan.shots &&
          idx === 0 &&
          !midShotTaken &&
          Date.now() - startWall >= 45_000 &&
          (c.score() > 0 || Date.now() - startWall >= 60_000)
        ) {
          midShotTaken = true;
          mkdirSync(SHOT_DIR, { recursive: true });
          await Promise.all([
            cooks[0]!.page.screenshot({
              path: join(SHOT_DIR, `${plan.level}-mid-667x325.jpg`),
              type: 'jpeg',
              quality: 85,
              timeout: 60_000,
            }),
            cooks[1]!.page.screenshot({
              path: join(SHOT_DIR, `${plan.level}-mid-844x390.jpg`),
              type: 'jpeg',
              quality: 85,
              timeout: 60_000,
            }),
          ]);
        }

        await c.page.waitForTimeout(450 + idx * 70);
      }
    });

    await Promise.all(loops);
    await Promise.all(cooks.map((c) => c.phase('result', 45_000)));

    if (plan.shots) {
      await cooks[0]!.page.waitForTimeout(1_000);
      mkdirSync(SHOT_DIR, { recursive: true });
      await Promise.all([
        cooks[0]!.page.screenshot({
          path: join(SHOT_DIR, `${plan.level}-result-667x325.jpg`),
          type: 'jpeg',
          quality: 85,
          timeout: 60_000,
        }),
        cooks[1]!.page.screenshot({
          path: join(SHOT_DIR, `${plan.level}-result-844x390.jpg`),
          type: 'jpeg',
          quality: 85,
          timeout: 60_000,
        }),
      ]);
    }

    const res = cooks[0]!.room?.result;
    const errors = cooks.flatMap((c) => c.errors);
    const serverErrors = cooks.flatMap((c) => c.serverErrors);

    const record = {
      level: plan.level,
      crew: plan.crew,
      wallSec: Math.round((Date.now() - startWall) / 1000),
      served: res?.served ?? 0,
      portions: res?.portions ?? 0,
      missed: res?.missed ?? 0,
      score: res?.score ?? 0,
      stars: res?.stars ?? 0,
      marks: res?.marks ?? [0, 0, 0],
      lines: res?.lines ?? null,
      stats: res?.stats ?? {},
      chefs: chefTrack.map((tr, i) => ({
        name: NAMES[i],
        seat: tr.seat,
        taps: cooks[i]!.taps,
        moves: tr.moves,
        zoneSwitches: tr.zoneSwitches,
        stuckAfterSwitch: tr.stuckAfterSwitch,
        maxIdleStreak: tr.maxIdleStreakTicks,
        payCallSeen: tr.payCallSeen,
        payCallCleared: tr.payCallCleared,
        payCallShots: tr.payCallShots,
      })),
      errors,
      serverErrors,
    };

    appendFileSync(LOG_FILE, `${JSON.stringify(record)}\n`);
    console.log(
      `[R2] ${plan.level} ${plan.crew}P portions=${record.portions} served=${record.served} missed=${record.missed} score=${record.score} stars=${record.stars} wall=${record.wallSec}s err=${errors.length}`,
    );

    expect(errors).toEqual([]);
    expect(record.portions).toBeGreaterThan(0);
  });
}
