/** 座位提案真的放進遊戲跑：客人坐得下、廚師端得到。SEATS=座位提案.json OUT=結果.json */
import { readFileSync, writeFileSync } from 'node:fs';
import { it } from 'vitest';
import { type RawLevel, toLevel } from '../../src/shared/levels/data.ts';
import { levelById } from '../../src/shared/levels/index.ts';
import { createWith } from './arrivals.ts';
import { measure } from './sim.ts';

const RUNS = Number(process.env.RUNS ?? 30);

it('座位提案跑得起來', () => {
  const list = JSON.parse(readFileSync(process.env.SEATS!, 'utf8')) as { id: string; level?: RawLevel }[];
  const loads = JSON.parse(readFileSync(process.env.LOADS!, 'utf8')) as Record<string, number[]>;
  const out: Record<string, unknown> = {};
  for (const { id, level } of list) {
    if (!level) continue;
    const before = levelById(id)!;
    const after = toLevel(level);
    out[id] = [1, 4].map((crew) => {
      const options = { profile: 'casual' as const, runs: RUNS, create: createWith(loads[id]![crew - 1]!) };
      return { crew, before: measure(before, crew, options), after: measure(after, crew, options) };
    });
  }
  writeFileSync(process.env.OUT!, JSON.stringify(out));
});
