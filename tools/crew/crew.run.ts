/**
 * 30 關 × 1 到 4 人：現在的樣子、一個人扛全場、新的客人時間表。結果一關一個 JSON。
 * PART=0/3 之類的可以分成幾份同時跑。
 */
import { existsSync, mkdirSync, writeFileSync } from 'node:fs';
import { it } from 'vitest';
import { LEVELS } from '../../src/shared/levels/index.ts';
import { planLevel } from '../../src/shared/sim/orders.ts';
import { createWith, timetable } from './arrivals.ts';
import { type Measure, measure } from './sim.ts';

const RUNS = Number(process.env.RUNS ?? 40);
const [part, parts] = (process.env.PART ?? '0/1').split('/').map(Number) as [number, number];
const OUT = process.env.OUT ?? 'test-results/crew';
/** 忙碌程度從原本的量往上試，取第一個讓每個人閒置都不超過 25% 的 */
const LOADS = [1, 1.15, 1.3, 1.5, 1.75, 2];
const IDLE_MAX = 25;
/** 新手走掉的客人超過這個比例就算太趕 */
const LEFT_MAX = 0.1;

it('忙碌、單人扛、客人時間表', () => {
  mkdirSync(OUT, { recursive: true });
  for (const [i, level] of LEVELS.entries()) {
    if (i % parts !== part || existsSync(`${OUT}/${level.id}.json`)) continue;
    const rows = [1, 2, 3, 4].map((crew) => {
      const casual = measure(level, crew, { profile: 'casual', runs: RUNS });
      const skilled = measure(level, crew, { profile: 'skilled', runs: RUNS });
      const solo = crew > 1 ? measure(level, crew, { profile: 'skilled', runs: RUNS, active: 1 }) : null;

      // 1 人照原本的量，只有 2 人以上往上調
      let pick: { load: number; m: Measure } | null = null;
      for (const load of crew === 1 ? [1] : LOADS) {
        const m = measure(level, crew, { profile: 'casual', runs: RUNS, create: createWith(load) });
        const tooRushed = m.left > LEFT_MAX * (m.served + m.left);
        if (pick && tooRushed) break;
        // 加量沒有讓人更忙（座位或同時客人上限卡住了）就停
        if (pick && Math.max(...m.idle) >= Math.max(...pick.m.idle) - 1) break;
        pick = { load, m };
        if (Math.max(...m.idle) <= IDLE_MAX) break;
      }
      const create = createWith(pick!.load);
      const nextSkilled = measure(level, crew, { profile: 'skilled', runs: RUNS, create });
      const nextSolo =
        crew > 1 ? measure(level, crew, { profile: 'skilled', runs: RUNS, create, active: 1 }) : null;
      const table = timetable(level, crew, pick!.load);
      const now = planLevel(level, crew);
      return {
        crew,
        now: { casual, skilled, solo, guests: now.planned, every: (now.at[now.planned - 1]! - now.at[0]!) },
        next: { load: pick!.load, casual: pick!.m, skilled: nextSkilled, solo: nextSolo, table },
      };
    });
    writeFileSync(`${OUT}/${level.id}.json`, JSON.stringify(rows));
    process.stdout.write(`${level.id} done\n`);
  }
});
