/**
 * 30 關 × 1 到 4 人：現在的樣子、一個人扛全場、新的客人時間表。結果一關一個 JSON。
 * PART=0/3 之類的可以分成幾份同時跑。
 */
import { existsSync, mkdirSync, writeFileSync } from 'node:fs';
import { it } from 'vitest';
import { LEVELS } from '../../src/shared/levels/index.ts';
import type { LevelDef } from '../../src/shared/levels/types.ts';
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

/** 1 人照原本的量；2 人以上挑第一個每個人都閒不超過 25% 的，都不行就挑最不閒的（差 1% 以內取客人少的） */
function choose(level: LevelDef, crew: number): { load: number; m: Measure } {
  const tried: { load: number; m: Measure }[] = [];
  for (const load of crew === 1 ? [1] : LOADS) {
    const m = measure(level, crew, { profile: 'casual', runs: RUNS, create: createWith(load) });
    // 太趕（走掉的客人太多）就不再往上加
    if (tried.length && m.left > LEFT_MAX * (m.served + m.left)) break;
    tried.push({ load, m });
    if (Math.max(...m.idle) <= IDLE_MAX) return tried.at(-1)!;
  }
  const best = Math.min(...tried.map((t) => Math.max(...t.m.idle)));
  return tried.find((t) => Math.max(...t.m.idle) <= best + 1)!;
}

it('忙碌、單人扛、客人時間表', () => {
  mkdirSync(OUT, { recursive: true });
  for (const [i, level] of LEVELS.entries()) {
    if (i % parts !== part || existsSync(`${OUT}/${level.id}.json`)) continue;
    const rows = [1, 2, 3, 4].map((crew) => {
      const casual = measure(level, crew, { profile: 'casual', runs: RUNS });
      const skilled = measure(level, crew, { profile: 'skilled', runs: RUNS });
      const solo = crew > 1 ? measure(level, crew, { profile: 'skilled', runs: RUNS, active: 1 }) : null;

      const pick = choose(level, crew);
      const create = createWith(pick.load);
      const nextSkilled = measure(level, crew, { profile: 'skilled', runs: RUNS, create });
      const nextSolo =
        crew > 1 ? measure(level, crew, { profile: 'skilled', runs: RUNS, create, active: 1 }) : null;
      const table = timetable(level, crew, pick.load);
      const now = planLevel(level, crew);
      return {
        crew,
        now: { casual, skilled, solo, guests: now.planned, every: (now.at[now.planned - 1]! - now.at[0]!) },
        next: { load: pick.load, casual: pick.m, skilled: nextSkilled, solo: nextSolo, table },
      };
    });
    writeFileSync(`${OUT}/${level.id}.json`, JSON.stringify(rows));
    process.stdout.write(`${level.id} done\n`);
  }
});
