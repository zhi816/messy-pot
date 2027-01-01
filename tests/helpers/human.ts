import type { Json } from '../../src/shared/entities.ts';
import { cellOf } from '../../src/shared/grid.ts';
import { canReach } from '../../src/shared/levels/parse.ts';
import type { LevelDef } from '../../src/shared/levels/types.ts';
import type { GameEvent } from '../../src/shared/protocol.ts';
import { cookTicks } from '../../src/shared/sim/cooking.ts';
import { Game, type GameSummary } from '../../src/shared/sim/game.ts';
import type { CallWire, ChefWire, Process, StationWire } from '../../src/shared/sim/types.ts';
import { Bot } from './bot.ts';
import { doHost, walking } from './escort.ts';

/**
 * 真人模擬器：包住既有的 `Bot`，在不改 `src/shared/sim/` 的前提下模擬四種常見人類失誤
 * （猶豫發呆、拿錯東西、忘記顧鍋、兩人做同一件事撞工）與指名結帳反應延遲，
 * 用來在「真的規則」上評估 18 關 × 1–4 人的星數分布。
 */

export interface HumanProfile {
  label: string;
  /** 每次決定之間的基礎反應停頓（ticks，20 ticks = 1 秒） */
  thinkMinTicks: number;
  thinkMaxTicks: number;
  /** 偶發猶豫／看食譜／發呆的機率與額外停頓（ticks） */
  hesitateChance: number;
  hesitateExtraMin: number;
  hesitateExtraMax: number;
  /** 走路中途突然改念頭停一下的機率（每 20 ticks 檢查一次） */
  rethinkChance: number;
  /** 空手要拿食材箱時，不小心點錯成另一種食材的機率 */
  wrongItemChance: number;
  /** 鍋具開煮後忘記顧鍋的機率，以及忘記持續到「煮好後幾 ticks」 */
  forgetPotChance: number;
  forgetPotMinTicks: number;
  forgetPotMaxTicks: number;
  /** 多人局忽略隊友動向與手持物、導致撞工的機率與盲區長度（ticks） */
  overlapChance: number;
  overlapWindowTicks: number;
  /** 第 4–6 關多人指名結帳時沒第一時間看到的機率與延遲（ticks） */
  callMissChance: number;
  callMissMinTicks: number;
  callMissMaxTicks: number;
  /** 同隊不同人的反應速度倍率浮動（±teamSpread） */
  teamSpread: number;
}

export const HUMAN_PROFILES = {
  novice: {
    label: '新手團',
    thinkMinTicks: 28,
    thinkMaxTicks: 48,
    hesitateChance: 0.16,
    hesitateExtraMin: 40,
    hesitateExtraMax: 80,
    rethinkChance: 0.06,
    wrongItemChance: 0.13,
    forgetPotChance: 0.28,
    forgetPotMinTicks: 300,
    forgetPotMaxTicks: 520,
    overlapChance: 0.45,
    overlapWindowTicks: 100,
    callMissChance: 0.35,
    callMissMinTicks: 80,
    callMissMaxTicks: 160,
    teamSpread: 0.15,
  },
  casual: {
    label: '一般首次',
    thinkMinTicks: 16,
    thinkMaxTicks: 30,
    hesitateChance: 0.09,
    hesitateExtraMin: 30,
    hesitateExtraMax: 60,
    rethinkChance: 0.03,
    wrongItemChance: 0.06,
    forgetPotChance: 0.14,
    forgetPotMinTicks: 280,
    forgetPotMaxTicks: 440,
    overlapChance: 0.25,
    overlapWindowTicks: 80,
    callMissChance: 0.2,
    callMissMinTicks: 60,
    callMissMaxTicks: 120,
    teamSpread: 0.12,
  },
  skilled: {
    label: '練過的團',
    thinkMinTicks: 8,
    thinkMaxTicks: 16,
    hesitateChance: 0.03,
    hesitateExtraMin: 20,
    hesitateExtraMax: 40,
    rethinkChance: 0.01,
    wrongItemChance: 0.02,
    forgetPotChance: 0.05,
    forgetPotMinTicks: 240,
    forgetPotMaxTicks: 340,
    overlapChance: 0.1,
    overlapWindowTicks: 60,
    callMissChance: 0.08,
    callMissMinTicks: 40,
    callMissMaxTicks: 80,
    teamSpread: 0.08,
  },
} as const satisfies Record<string, HumanProfile>;

export type HumanProfileName = keyof typeof HUMAN_PROFILES;

export interface HumanStats {
  hesitations: number;
  wrongItems: number;
  forgottenPots: number;
  overlaps: number;
  burns: number;
  fires: number;
}

export interface HumanRunOptions {
  profile: HumanProfileName | HumanProfile;
  seed: number;
  inspect?: (game: Game) => void;
  /** 換一種開局（例如試排別的來客時間）；不給就是正常的關卡 */
  create?: (level: LevelDef, crew: number) => Game;
  /** 這個人找不到事做，到 until 之前都閒著 */
  idle?: (seat: number, from: number, until: number) => void;
  /** 只有前幾位會動手，其他人站著；用來看一個人能不能扛全場 */
  active?: number;
}

export interface HumanRunResult {
  game: Game;
  summary: GameSummary;
  stats: HumanStats;
  events: GameEvent[];
}

export interface LevelEvaluation {
  level: string;
  crew: number;
  runs: number;
  starRate: [number, number, number, number];
  atLeast: [number, number, number];
  avgScore: number;
  avgStars: number;
  avgServed: number;
  avgMissed: number;
  avgBurns: number;
  avgFires: number;
  avgStats: HumanStats;
}

/** 固定種子的亂數（mulberry32），保證同一組種子結果完全可重現 */
function mulberry32(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const randInt = (rng: () => number, min: number, max: number) =>
  min + Math.floor(rng() * (Math.max(min, max) - min + 1));

interface Actor {
  seat: number;
  bot: Bot;
  speed: number;
  ready: number;
  wasBusy: boolean;
  blindUntil: number;
  blind: boolean;
  rethinkAt: number;
  /** 'station@startTick' → 忘記顧鍋直到哪個 tick（null = 沒忘記） */
  potMemory: Map<string, number | null>;
  /** 'callAt@startTick' → 延遲到哪個 tick 才注意到指名結帳 */
  callMemory: Map<string, number>;
}

/** 以單一團隊程度與固定種子，在真實 `Game` 上跑完一整關 */
export function playHuman(level: LevelDef, crew: number, options: HumanRunOptions): HumanRunResult {
  const profile = typeof options.profile === 'string' ? HUMAN_PROFILES[options.profile] : options.profile;
  const rng = mulberry32(options.seed);
  const game = options.create?.(level, crew) ?? new Game(level, crew);
  const stats: HumanStats = {
    hesitations: 0,
    wrongItems: 0,
    forgottenPots: 0,
    overlaps: 0,
    burns: 0,
    fires: 0,
  };

  const actors: Actor[] = Array.from({ length: crew }, (_, seat) => {
    game.addChef(seat);
    const spread = (rng() * 2 - 1) * profile.teamSpread;
    return {
      seat,
      bot: new Bot(seat, level),
      speed: Math.max(0.5, 1 + spread),
      ready: randInt(rng, 2, 12) + seat * 3,
      wasBusy: false,
      blindUntil: -1,
      blind: false,
      rethinkAt: 20,
      potMemory: new Map(),
      callMemory: new Map(),
    };
  });

  const events: GameEvent[] = [];
  const nextPause = () => {
    let wait = Math.round(randInt(rng, profile.thinkMinTicks, profile.thinkMaxTicks) / 1);
    if (rng() < profile.hesitateChance) {
      wait += randInt(rng, profile.hesitateExtraMin, profile.hesitateExtraMax);
      stats.hesitations++;
    }
    return wait;
  };

  for (let n = 0; n < 20_000 && !game.over; n++) {
    const rawEntities = new Map<string, Json>(Object.entries(game.entities()));
    let dirty = false;

    for (const actor of actors) {
      if (actor.seat >= (options.active ?? crew)) continue;
      const chef = game.chefs.get(actor.seat)!;
      const tick = game.tick;

      // 走路中偶發猶豫停頓一下（不改目的地，模擬手指停頓／重看食譜）
      if (chef.goal && tick >= actor.rethinkAt) {
        actor.rethinkAt = tick + 20;
        if (rng() < profile.rethinkChance) {
          actor.ready = Math.max(actor.ready, tick + randInt(rng, 10, 25));
          stats.hesitations++;
        }
      }

      if (chef.goal || chef.job || walking(game, actor.seat)) {
        actor.wasBusy = true;
        continue;
      }
      if (actor.wasBusy) {
        actor.wasBusy = false;
        actor.ready = Math.max(actor.ready, tick + Math.round(nextPause() * actor.speed));
      }
      if (tick < actor.ready) continue;

      if (dirty) {
        rawEntities.clear();
        for (const [k, v] of Object.entries(game.entities())) rawEntities.set(k, v);
        dirty = false;
      }

      // 更新「忽略隊友」盲區視窗（2–4 人局才會撞工）
      if (crew > 1 && tick >= actor.blindUntil) {
        actor.blind = rng() < profile.overlapChance;
        actor.blindUntil = tick + profile.overlapWindowTicks;
      }

      // 建構這位玩家「主觀看到」的畫面（只複製有被遮罩的欄位）
      const viewEntities = new Map(rawEntities);
      if (actor.blind) {
        for (const other of actors) {
          if (other.seat === actor.seat) continue;
          const id = `c${other.seat}`;
          const wire = rawEntities.get(id) as unknown as ChefWire | undefined;
          if (!wire) continue;
          const masked: Record<string, unknown> = { ...wire };
          delete masked.g;
          delete masked.j;
          delete masked.h;
          viewEntities.set(id, masked as unknown as Json);
        }
      }

      // 忘記顧鍋：把煮到一半或快燒焦的鍋具在這個玩家眼裡暫時遮成「還在煮」
      for (const s of game.map.stations) {
        if (s.kind !== 'stove' || s.item === 'pour') continue;
        const st = rawEntities.get(s.id) as unknown as StationWire | undefined;
        if (!st?.cook || st.cook.k === undefined || st.fire === 1) continue;
        const key = `${s.id}@${st.cook.k}`;
        let until = actor.potMemory.get(key);
        if (until === undefined) {
          if (rng() < profile.forgetPotChance) {
            until =
              st.cook.k +
              cookTicks(s.item as Process) +
              randInt(rng, profile.forgetPotMinTicks, profile.forgetPotMaxTicks);
            stats.forgottenPots++;
          } else {
            until = null;
          }
          actor.potMemory.set(key, until);
        }
        if (until !== null && tick < until) {
          viewEntities.set(s.id, { ...st, cook: { ...st.cook, k: tick } } as unknown as Json);
        }
      }

      // 指名結帳反應延遲
      const call = rawEntities.get('n') as unknown as CallWire | undefined;
      if (call && call.seat === actor.seat) {
        const key = `${call.at}@${call.k}`;
        let noticeAt = actor.callMemory.get(key);
        if (noticeAt === undefined) {
          noticeAt =
            rng() < profile.callMissChance
              ? tick + randInt(rng, profile.callMissMinTicks, profile.callMissMaxTicks)
              : tick;
          actor.callMemory.set(key, noticeAt);
        }
        if (tick < noticeAt) viewEntities.delete('n');
      }

      const host = actor.bot.thinkSeat({ level, map: game.map, tick, entities: viewEntities });
      if (host) {
        doHost(game, actor.seat, host);
        dirty = true;
        actor.wasBusy = false;
        actor.ready = tick + Math.round(nextPause() * actor.speed);
        continue;
      }
      let pick = actor.bot.think({ level, map: game.map, tick, entities: viewEntities });
      if (!pick) {
        actor.ready = tick + randInt(rng, 4, 10);
        options.idle?.(actor.seat, tick, actor.ready);
        continue;
      }

      // 拿錯東西：空手點食材箱時，以機率改點其他可達食材箱或錯誤工作站
      const station = game.map.byId.get(pick);
      if (!chef.hold && station?.kind === 'box' && rng() < profile.wrongItemChance) {
        const here = cellOf(game.map.grid, Math.round(chef.m.x / 256), Math.round(chef.m.y / 256));
        const otherBoxes = game.map.stations.filter(
          (s) => s.kind === 'box' && s.item !== station.item && canReach(game.map, here, s),
        );
        if (otherBoxes.length > 0) {
          pick = otherBoxes[Math.floor(rng() * otherBoxes.length)]!.id;
          stats.wrongItems++;
        } else {
          const fallback = game.map.stations.filter(
            (s) =>
              s.id !== pick && (s.kind === 'plates' || s.kind === 'counter') && canReach(game.map, here, s),
          );
          if (fallback.length > 0) {
            pick = fallback[Math.floor(rng() * fallback.length)]!.id;
            stats.wrongItems++;
          }
        }
      }

      // 記錄是否實際發生「兩人做同一件事」（撞工）
      if (crew > 1) {
        const chosen = game.map.byId.get(pick);
        const collided = actors.some((other) => {
          if (other.seat === actor.seat) return false;
          const mate = game.chefs.get(other.seat)!;
          if (mate.goal?.id === pick || mate.job === pick) return true;
          if (chosen?.kind === 'box') {
            const mateBox = mate.goal ? game.map.byId.get(mate.goal.id) : undefined;
            if (mateBox?.kind === 'box' && mateBox.item === chosen.item) return true;
            if (mate.hold?.t === 'food' && mate.hold.p === chosen.item) return true;
          }
          return false;
        });
        if (collided) stats.overlaps++;
      }

      game.interact(actor.seat, pick, tick);
      actor.wasBusy = false;
      actor.ready = tick + Math.round(nextPause() * actor.speed);
      dirty = true;
    }

    game.step();
    const stepEvents = game.takeEvents();
    for (const e of stepEvents) {
      if (e.e === 'burnt') stats.burns++;
      else if (e.e === 'fire') stats.fires++;
    }
    events.push(...stepEvents);
    options.inspect?.(game);
  }

  return { game, summary: game.summary(), stats, events };
}

/** 針對單一關卡＋人數＋玩家程度批次跑多個種子，回傳星數比例與平均統計 */
export function evaluateLevel(
  level: LevelDef,
  crew: number,
  profile: HumanProfileName | HumanProfile,
  seeds: readonly number[],
): LevelEvaluation {
  const starCounts: [number, number, number, number] = [0, 0, 0, 0];
  let score = 0;
  let stars = 0;
  let served = 0;
  let missed = 0;
  const totalStats: HumanStats = {
    hesitations: 0,
    wrongItems: 0,
    forgottenPots: 0,
    overlaps: 0,
    burns: 0,
    fires: 0,
  };

  for (const seed of seeds) {
    const res = playHuman(level, crew, { profile, seed });
    const s = Math.min(3, Math.max(0, res.summary.stars)) as 0 | 1 | 2 | 3;
    starCounts[s]++;
    score += res.summary.score;
    stars += res.summary.stars;
    served += res.summary.served;
    missed += res.summary.missed;
    totalStats.hesitations += res.stats.hesitations;
    totalStats.wrongItems += res.stats.wrongItems;
    totalStats.forgottenPots += res.stats.forgottenPots;
    totalStats.overlaps += res.stats.overlaps;
    totalStats.burns += res.stats.burns;
    totalStats.fires += res.stats.fires;
  }

  const runs = Math.max(1, seeds.length);
  const starRate: [number, number, number, number] = [
    starCounts[0] / runs,
    starCounts[1] / runs,
    starCounts[2] / runs,
    starCounts[3] / runs,
  ];
  return {
    level: level.id,
    crew,
    runs,
    starRate,
    atLeast: [
      (starCounts[1] + starCounts[2] + starCounts[3]) / runs,
      (starCounts[2] + starCounts[3]) / runs,
      starCounts[3] / runs,
    ],
    avgScore: score / runs,
    avgStars: stars / runs,
    avgServed: served / runs,
    avgMissed: missed / runs,
    avgBurns: totalStats.burns / runs,
    avgFires: totalStats.fires / runs,
    avgStats: {
      hesitations: totalStats.hesitations / runs,
      wrongItems: totalStats.wrongItems / runs,
      forgottenPots: totalStats.forgottenPots / runs,
      overlaps: totalStats.overlaps / runs,
      burns: totalStats.burns / runs,
      fires: totalStats.fires / runs,
    },
  };
}
