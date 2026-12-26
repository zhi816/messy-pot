/** 問題 42：每個人忙多少、設備夠不夠。用真的遊戲規則加真人模擬器，不改遊戲本身。 */
import type { LevelDef, Station } from '../../src/shared/levels/types.ts';
import type { Game } from '../../src/shared/sim/game.ts';
import { marksFor, planLevel, round5 } from '../../src/shared/sim/orders.ts';
import { type HumanProfileName, playHuman } from '../../tests/helpers/human.ts';

/** 設備的名字；檯面和水槽也算，洗好的盤子和半成品要有地方放 */
export function gearOf(s: Station): string | null {
  if (s.kind === 'board' || s.kind === 'sink' || s.kind === 'counter' || s.kind === 'breading') return s.kind;
  if (s.kind === 'stove') return s.item!;
  return null;
}

export interface Measure {
  /** 各座位找不到事做的時間（占整局百分比） */
  idle: number[];
  /** 最忙的人「走路＋動手」占大家總和的百分比 */
  busiest: number;
  /** 每種設備：幾個、平均幾成有東西、幾成時間全部占滿 */
  gear: Record<string, { n: number; used: number; full: number }>;
  served: number;
  left: number;
  /** 在現在的星星線下拿到 2、3 星的百分比 */
  two: number;
  three: number;
  marks: [number, number, number];
  /** 讓大約四分之一的局拿得到的分數 */
  q75: number;
  median: number;
}

export interface MeasureOptions {
  profile: HumanProfileName;
  runs: number;
  create?: (level: LevelDef, crew: number) => Game;
  active?: number;
}

export function measure(level: LevelDef, crew: number, options: MeasureOptions): Measure {
  const { profile, runs, create, active } = options;
  const idle = Array<number>(crew).fill(0);
  let busiest = 0;
  let served = 0;
  let left = 0;
  let ticks = 0;
  const gear: Measure['gear'] = {};
  const scores: number[] = [];
  const marks = marksFor(level, crew, planLevel(level, crew).max);

  for (let run = 0; run < runs; run++) {
    const mine = Array<number>(crew).fill(0);
    const rest = Array<number>(crew).fill(0);
    let length = 0;
    const res = playHuman(level, crew, {
      profile,
      seed: 500_000 + run * 17 + crew,
      ...(create ? { create } : {}),
      ...(active ? { active } : {}),
      idle: (seat, from, until) => {
        rest[seat]! += until - from;
      },
      inspect: (game) => {
        length++;
        for (const chef of game.chefs.values()) if (chef.goal || chef.job) mine[chef.seat]!++;
        const now: Record<string, { n: number; used: number }> = {};
        for (const s of game.map.stations) {
          const kind = gearOf(s);
          if (!kind || game.kitchen.closed(s)) continue;
          const st = game.kitchen.at(s.id);
          const used =
            kind === 'sink' ? st.dirty > 0 || Boolean(st.done) : st.i !== null || st.cook !== null;
          now[kind] ??= { n: 0, used: 0 };
          const g = now[kind]!;
          g.n++;
          if (used) g.used++;
        }
        for (const [kind, g] of Object.entries(now)) {
          gear[kind] ??= { n: g.n, used: 0, full: 0 };
          const total = gear[kind]!;
          total.n = Math.max(total.n, g.n);
          total.used += g.used / g.n;
          if (g.used === g.n) total.full++;
        }
      },
    });
    ticks += length;
    const sum = mine.reduce((a, b) => a + b, 0);
    busiest += sum > 0 ? Math.max(...mine) / sum : 0;
    for (let seat = 0; seat < crew; seat++) idle[seat]! += Math.min(rest[seat]!, length - mine[seat]!) / length;
    served += res.summary.served;
    left += res.summary.missed;
    scores.push(res.summary.score);
  }
  const pct = (x: number) => Math.round((100 * x) / runs);
  for (const g of Object.values(gear)) {
    g.used = Math.round((100 * g.used) / ticks);
    g.full = Math.round((100 * g.full) / ticks);
  }
  scores.sort((a, b) => a - b);
  const q = (p: number) => scores[Math.min(runs - 1, Math.floor(runs * p))]!;
  return {
    idle: idle.map(pct),
    busiest: pct(busiest),
    gear,
    served: Math.round((10 * served) / runs) / 10,
    left: Math.round((10 * left) / runs) / 10,
    two: pct(scores.filter((s) => s >= marks[1]).length / 1),
    three: pct(scores.filter((s) => s >= marks[2]).length / 1),
    marks,
    q75: round5(q(0.75)),
    median: q(0.5),
  };
}
