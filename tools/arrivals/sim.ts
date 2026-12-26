/** 用真的遊戲規則加真人模擬器，比較「現在的來客時間」和草案。不改遊戲本身。 */
import { writeFileSync } from 'node:fs';
import { HUMAN_PROFILES, type HumanProfileName, playHuman } from '../../tests/helpers/human.ts';
import { TICK_HZ } from '../../src/shared/config.ts';
import type { Json } from '../../src/shared/entities.ts';
import { levelById } from '../../src/shared/levels/index.ts';
import type { LevelDef } from '../../src/shared/levels/types.ts';
import { recipeOf } from '../../src/shared/recipes.ts';
import { Game } from '../../src/shared/sim/game.ts';
import { cycleOf, marksFor, planLevel, round5 } from '../../src/shared/sim/orders.ts';
import { RULES } from '../../src/shared/sim/rules.ts';
import { arrivalsOf, SCHEDULES, type Schedule } from './schedules.ts';

const RUNS = Number(process.env.RUNS ?? 200);
/** 第一批客人在備料結束前幾秒開始走進來（波次也是提早這麼久開始處理） */
const WALK_LEAD_SEC = 8;
/** 一波客人到之前這麼久內不補零散客人，讓大家喘口氣、收桌子 */
const QUIET_BEFORE_WAVE_SEC = 10;

/**
 * 模擬草案的兩條新規則：
 * 1. 備料時間：關卡時間加長 prep 秒、來客時間整個往後移，備料結束前不放客人進來。
 * 2. 後半場的波次照固定時間到，不會被「場上太空就提早來」往前拉；
 *    空檔改成另外補一位零散客人（波次前 10 秒不補）。
 * 只在這裡模擬，還沒改遊戲。
 */
export function withSchedule(schedule: Schedule) {
  const prep = schedule.prep * TICK_HZ;
  const lead = WALK_LEAD_SEC * TICK_HZ;
  const create = (level: LevelDef, crew: number): Game => {
    const planned = arrivalsOf(schedule);
    const before = planLevel(level, crew);
    if (planned.length !== before.planned) {
      throw new Error(`${level.id} ${crew} 人：客人數要和現在一樣（${before.planned}），寫了 ${planned.length}`);
    }
    const game = new Game({ ...level, seconds: level.seconds + schedule.prep }, crew);
    const inner = game as unknown as {
      plan: { at: number[] };
      orders: unknown[];
      arrivals: unknown[];
      queue: { next: number; shift: number; lowSince: number | null; taken: [number, number] };
      releaseOrders: () => void;
    };
    // 建構時已經放了開場的客人：清掉，照新名單重新開始
    inner.orders.length = 0;
    inner.queue.next = 0;
    inner.queue.shift = 0;
    inner.queue.taken = [0, 0];
    const gap = before.at[before.planned]! - before.at[before.planned - 1]!;
    const last = planned.at(-1)!;
    const at = [
      ...planned.map((s) => prep + s * TICK_HZ),
      ...before.at.slice(before.planned).map((_, i) => prep + last * TICK_HZ + gap * (i + 1)),
    ];
    const wave = at.map((_, i) => i >= schedule.first.length && i < planned.length);
    inner.plan.at = at;
    const release = inner.releaseOrders.bind(game);
    let lowSince: number | null = null;
    inner.releaseOrders = () => {
      const q = inner.queue;
      const now = game.tick;
      if (now < prep - lead) return;
      // 「場上太空」從營業開始才算
      if (now < prep) q.lowSince = prep;
      const waiting = inner.orders.length + inner.arrivals.length;
      if (waiting >= RULES.opening(crew) || now < prep) lowSince = null;
      else lowSince ??= now;

      if (wave[q.next]) {
        q.shift = 0;
        const due = at[q.next]!;
        const idle = lowSince !== null && now - lowSince >= RULES.refillTicks;
        if (idle && due - now > QUIET_BEFORE_WAVE_SEC * TICK_HZ) {
          at.splice(q.next, 0, now + lead);
          wave.splice(q.next, 0, false);
          lowSince = null;
        } else {
          if (now < due - lead) return;
          q.lowSince = due;
        }
      }
      // 這一次只放到下一波之前，波次才不會被一起帶出來
      const stop = wave.indexOf(true, q.next);
      inner.plan.at = wave[q.next] || stop < 0 ? at : at.slice(0, stop);
      release();
      inner.plan.at = at;
    };
    return game;
  };
  /** 備料時間照今日菜單先做：假裝已經有這幾張單。飲料一按就有，不用先做 */
  const view = (entities: Map<string, Json>, game: Game): void => {
    if (game.tick >= prep) return;
    const cycle = cycleOf(game.level, 0, game.crew);
    for (let i = 0; i < RULES.limit(game.crew); i++) {
      const r = cycle[i % cycle.length]!.filter((d) => !recipeOf(d).dispense);
      if (r.length > 0) entities.set(`o${9000 + i}`, { r, got: 0, b: 1e7 + i, d: null, n: 1e7 });
    }
  };
  return { create, view };
}

export interface Cell {
  crew: number;
  max: number;
  official: [number, number, number];
  now: Result;
  next: Result;
  /** 草案時間表，但備料時間什麼都沒做（下限） */
  idle: Result;
}
export interface Result {
  /** 在現在的星星線下，新手／第一次玩／練過拿到 1、2、3 星的比例 */
  atOfficial: Record<HumanProfileName, number[]>;
  /** 照同一套規則重算的星星線 */
  marks: [number, number, number];
  atMarks: Record<HumanProfileName, number[]>;
  served: Record<HumanProfileName, number>;
  left: Record<HumanProfileName, number>;
  /** 每一場的分數，由低到高 */
  scores: Record<HumanProfileName, number[]>;
}

function measure(level: LevelDef, crew: number, max: number, schedule: Schedule | null, prepares = true): Result {
  const official = marksFor(level, crew, max);
  const scores = {} as Record<HumanProfileName, number[]>;
  const served = {} as Record<HumanProfileName, number>;
  const left = {} as Record<HumanProfileName, number>;
  for (const profile of Object.keys(HUMAN_PROFILES) as HumanProfileName[]) {
    scores[profile] = [];
    served[profile] = 0;
    left[profile] = 0;
    for (let i = 0; i < RUNS; i++) {
      const res = playHuman(level, crew, {
        profile,
        seed: 900_000 + i * 17 + crew,
        ...(schedule ? { create: withSchedule(schedule).create } : {}),
        ...(schedule && prepares ? { view: withSchedule(schedule).view } : {}),
      });
      if (!res.game.over) throw new Error(`${level.id} ${crew} 人沒跑完`);
      scores[profile].push(res.summary.score);
      served[profile] += res.summary.served / RUNS;
      left[profile] += res.summary.missed / RUNS;
    }
    scores[profile].sort((a, b) => a - b);
  }
  // docs/design/scoring.v1.json 的 starRule，和 levels.py tune 一樣
  const q = (p: HumanProfileName, percent: number) =>
    scores[p][Math.min(RUNS - 1, Math.floor((RUNS * percent) / 100))]!;
  const one = Math.min(0.35 * max, Math.max(0.1 * max, q('novice', 5)));
  const three = round5(Math.max(Math.min((q('casual', 80) + q('skilled', 30)) / 2, q('skilled', 40)), one + 0.3 * max));
  const two = round5(Math.max(0.5 * three, Math.min(0.65 * three, q('novice', 45))));
  const marks: [number, number, number] = [Math.min(round5(one), round5(three / 3)), two, three];
  const rates = (lines: readonly number[]) =>
    Object.fromEntries(
      Object.entries(scores).map(([p, list]) => [
        p,
        lines.map((line) => Math.round((100 * list.filter((s) => s >= line).length) / RUNS)),
      ]),
    ) as Record<HumanProfileName, number[]>;
  return { atOfficial: rates(official), marks, atMarks: rates(marks), served, left, scores };
}

export function report(id: string): void {
  const level = levelById(id)!;
  const cells: Cell[] = [1, 2, 3, 4].map((crew) => {
    const max = planLevel(level, crew).max;
    return {
      crew,
      max,
      official: marksFor(level, crew, max),
      now: measure(level, crew, max, null),
      next: measure(level, crew, max, SCHEDULES[id]![crew]!),
      idle: measure(level, crew, max, SCHEDULES[id]![crew]!, false),
    };
  });
  writeFileSync(`${process.env.OUT ?? '.'}/arrivals-${id}.json`, JSON.stringify(cells));
}
