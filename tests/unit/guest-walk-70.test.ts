import { describe, expect, it } from 'vitest';
import { Walkers } from '../../src/client/play/model/walkers.ts';
import { TICK_HZ } from '../../src/shared/config.ts';
import type { Json } from '../../src/shared/entities.ts';
import { levelById } from '../../src/shared/levels/index.ts';
import { Game } from '../../src/shared/sim/game.ts';
import type { OrderWire } from '../../src/shared/sim/types.ts';
import { play } from '../helpers/play.ts';

type LegKind = 'to-counter' | 'switch-counter' | 'back-to-seat';

interface LegStat {
  kind: LegKind;
  level: string;
  crew: number;
  orderKey: string;
  from: string;
  to: string;
  ticks: number;
  totalDist: number;
  avgSpeed: number;
  maxTickSpeed: number;
  crowded: boolean;
}

const BUFFET_LEVELS = ['5-1', '5-2', '5-3', '5-4', '5-5', '5-6'] as const;
const MAX_AVG_SPEED = 4.4;
const MAX_TICK_SPEED = 5.0;

function measureLevel(
  levelId: string,
  crew: number,
): {
  legs: LegStat[];
  maxAvgByKind: Record<LegKind, number>;
  maxTickByKind: Record<LegKind, number>;
  transitionJumps: string[];
  crowdedCount: number;
} {
  const level = levelById(levelId)!;
  const walkers = new Walkers();
  const legs: LegStat[] = [];
  const transitionJumps: string[] = [];

  interface ActiveLeg {
    sig: string;
    kind: LegKind;
    from: string;
    to: string;
    lastX: number;
    lastY: number;
    lastTick: number;
    startTick: number;
    totalDist: number;
    maxTickSpeed: number;
    crowded: boolean;
  }
  const active = new Map<string, ActiveLeg>();
  const lastPos = new Map<string, { x: number; y: number; tick: number; stage: string }>();
  let crowdedCount = 0;

  const finalize = (key: string, leg: ActiveLeg) => {
    const dtTicks = Math.max(1, leg.lastTick - leg.startTick);
    const avgSpeed = (leg.totalDist / dtTicks) * TICK_HZ;
    if (leg.totalDist > 0.05) {
      legs.push({
        kind: leg.kind,
        level: levelId,
        crew,
        orderKey: key,
        from: leg.from,
        to: leg.to,
        ticks: dtTicks,
        totalDist: leg.totalDist,
        avgSpeed,
        maxTickSpeed: leg.maxTickSpeed,
        crowded: leg.crowded,
      });
    }
  };

  play(level, crew, {
    pause: 6,
    inspect: (game) => {
      const ents = new Map<string, Json>(Object.entries(game.entities()));
      const ws = walkers.update(game.map, ents, game.tick);

      // 確認跨階段（walk→wait、wait→walk、wait→back）無瞬間跳位
      for (const [key, w] of ws) {
        const o = ents.get(key) as unknown as OrderWire | undefined;
        const stage = o?.buf?.s ?? '';
        const prev = lastPos.get(key);
        if (prev && game.tick > prev.tick) {
          const dt = game.tick - prev.tick;
          const stepDist = Math.hypot(w.x - prev.x, w.y - prev.y);
          const stepSpeed = (stepDist / dt) * TICK_HZ;
          if (stepSpeed > MAX_TICK_SPEED) {
            transitionJumps.push(
              `${levelId} ${crew}P ${key} ${prev.stage}->${stage} tick=${game.tick} dist=${stepDist.toFixed(2)} speed=${stepSpeed.toFixed(2)}`,
            );
          }
        }
        lastPos.set(key, { x: w.x, y: w.y, tick: game.tick, stage });
      }
      for (const key of [...lastPos.keys()]) {
        if (!ws.has(key)) lastPos.delete(key);
      }

      // 統計每個餐檯目前同時有幾位客人（walk 或 wait）
      const perCounter = new Map<string, number>();
      for (const [key, val] of ents) {
        if (key[0] !== 'o') continue;
        const o = val as unknown as OrderWire;
        if ((o.buf?.s === 'walk' || o.buf?.s === 'wait') && o.buf.to) {
          perCounter.set(o.buf.to, (perCounter.get(o.buf.to) ?? 0) + 1);
        }
      }

      // 收掉已結束或已換段的移動
      for (const [key, leg] of [...active]) {
        const o = ents.get(key) as unknown as OrderWire | undefined;
        const w = ws.get(key);
        const buf = o?.buf;
        if (!o || !w || !buf || (buf.s !== 'walk' && buf.s !== 'back')) {
          finalize(key, leg);
          active.delete(key);
          continue;
        }
        const sig = `${buf.s}:${buf.at0 ?? ''}:${buf.to ?? ''}:${buf.k0 ?? ''}:${buf.k1 ?? ''}`;
        if (sig !== leg.sig) {
          finalize(key, leg);
          active.delete(key);
        }
      }

      // 記錄目前所有移動中客人的 tick 位置
      for (const [key, w] of ws) {
        const o = ents.get(key) as unknown as OrderWire | undefined;
        const buf = o?.buf;
        if (!o || !buf || (buf.s !== 'walk' && buf.s !== 'back')) continue;
        const sig = `${buf.s}:${buf.at0 ?? ''}:${buf.to ?? ''}:${buf.k0 ?? ''}:${buf.k1 ?? ''}`;
        const kind: LegKind =
          buf.s === 'back' ? 'back-to-seat' : buf.at0 === o.at ? 'to-counter' : 'switch-counter';
        const crowded =
          (buf.to ? (perCounter.get(buf.to) ?? 0) >= 2 : false) ||
          (buf.at0 ? (perCounter.get(buf.at0) ?? 0) >= 2 : false);
        if (crowded) crowdedCount += 1;

        const cur = active.get(key);
        if (!cur) {
          active.set(key, {
            sig,
            kind,
            from: buf.at0 ?? '',
            to: buf.to ?? '',
            lastX: w.x,
            lastY: w.y,
            lastTick: game.tick,
            startTick: game.tick,
            totalDist: 0,
            maxTickSpeed: 0,
            crowded,
          });
        } else if (game.tick > cur.lastTick) {
          const stepDist = Math.hypot(w.x - cur.lastX, w.y - cur.lastY);
          const stepSpeed = (stepDist / (game.tick - cur.lastTick)) * TICK_HZ;
          cur.totalDist += stepDist;
          if (stepSpeed > cur.maxTickSpeed) cur.maxTickSpeed = stepSpeed;
          if (crowded) cur.crowded = true;
          cur.lastX = w.x;
          cur.lastY = w.y;
          cur.lastTick = game.tick;
        }
      }
    },
  });

  for (const [key, leg] of active) finalize(key, leg);

  const maxAvgByKind: Record<LegKind, number> = {
    'to-counter': 0,
    'switch-counter': 0,
    'back-to-seat': 0,
  };
  const maxTickByKind: Record<LegKind, number> = {
    'to-counter': 0,
    'switch-counter': 0,
    'back-to-seat': 0,
  };
  for (const leg of legs) {
    if (leg.avgSpeed > maxAvgByKind[leg.kind]) maxAvgByKind[leg.kind] = leg.avgSpeed;
    if (leg.maxTickSpeed > maxTickByKind[leg.kind]) maxTickByKind[leg.kind] = leg.maxTickSpeed;
  }

  return { legs, maxAvgByKind, maxTickByKind, transitionJumps, crowdedCount };
}

describe('問題 70：自助餐客人站位與走路速度一致（5-1～5-6 1P 與 4P）', () => {
  it('5-1～5-6 1P/4P 去餐檯、換餐檯、回座位皆均速 ≤ 4.4 格/秒、單 tick ≤ 5 格/秒、無瞬移，且涵蓋多人同擠一檯', () => {
    const violations: string[] = [];
    const jumps: string[] = [];
    let totalCrowdedLegs = 0;

    for (const id of BUFFET_LEVELS) {
      for (const crew of [1, 4] as const) {
        const res = measureLevel(id, crew);
        const crowdedLegs = res.legs.filter((l) => l.crowded).length;
        totalCrowdedLegs += crowdedLegs;
        jumps.push(...res.transitionJumps);
        console.log(
          `[WALK-70] ${id} ${crew}P legs=${res.legs.length} crowdedLegs=${crowdedLegs} ` +
            `maxAvg(to=${res.maxAvgByKind['to-counter'].toFixed(2)}, sw=${res.maxAvgByKind['switch-counter'].toFixed(2)}, back=${res.maxAvgByKind['back-to-seat'].toFixed(2)}) ` +
            `maxTick(to=${res.maxTickByKind['to-counter'].toFixed(2)}, sw=${res.maxTickByKind['switch-counter'].toFixed(2)}, back=${res.maxTickByKind['back-to-seat'].toFixed(2)})`,
        );

        for (const leg of res.legs) {
          if (leg.avgSpeed > MAX_AVG_SPEED || leg.maxTickSpeed > MAX_TICK_SPEED) {
            violations.push(
              `${id} ${crew}P ${leg.orderKey} ${leg.kind} (${leg.from}->${leg.to}) ` +
                `avg=${leg.avgSpeed.toFixed(2)} maxTick=${leg.maxTickSpeed.toFixed(2)} dist=${leg.totalDist.toFixed(2)} ticks=${leg.ticks}`,
            );
          }
        }
      }
    }

    expect(totalCrowdedLegs).toBeGreaterThan(0);
    expect(jumps, `跨階段跳位 ${jumps.length}：\n${jumps.slice(0, 10).join('\n')}`).toEqual([]);
    expect(
      violations,
      `超速／瞬移段數 ${violations.length}：\n${violations.slice(0, 15).join('\n')}`,
    ).toEqual([]);
  });

  it('斷線重連：全新 Walkers 吃伺服器快照 entities()，畫面座標與持續連線者 100% 一致', () => {
    const level = levelById('5-5')!;
    const liveWalkers = new Walkers();
    let checked = 0;

    play(level, 4, {
      pause: 6,
      inspect: (game) => {
        const ents = new Map<string, Json>(Object.entries(game.entities()));
        const live = liveWalkers.update(game.map, ents, game.tick);
        if (live.size < 2 || game.tick % 20 !== 0) return;

        // 模擬玩家斷線後重連：建立全新 Walkers，只拿當下快照
        const reconnected = new Walkers().update(game.map, ents, game.tick);
        expect(reconnected.size).toBe(live.size);
        for (const [key, lw] of live) {
          const rw = reconnected.get(key);
          expect(rw).toBeDefined();
          expect(rw!.x).toBeCloseTo(lw.x, 6);
          expect(rw!.y).toBeCloseTo(lw.y, 6);
          expect(rw!.moving).toBe(lw.moving);
          checked++;
        }
      },
    });

    expect(checked).toBeGreaterThan(20);
  });

  it('舊存檔／舊快照向下相容：buf 未帶 at 與 c0 時，Walkers 仍可正常計算站位與路徑不壞', () => {
    const level = levelById('5-5')!;
    const legacyWalkers = new Walkers();
    let rendered = 0;

    play(level, 4, {
      pause: 6,
      inspect: (game) => {
        if (game.tick > 600) return;
        const raw = game.entities();
        const stripped = new Map<string, Json>();
        for (const [k, v] of Object.entries(raw)) {
          if (
            k[0] === 'o' &&
            v &&
            typeof v === 'object' &&
            'buf' in v &&
            v.buf &&
            typeof v.buf === 'object'
          ) {
            const { at: _at, c0: _c0, ...restBuf } = v.buf as Record<string, unknown>;
            stripped.set(k, { ...(v as Record<string, unknown>), buf: restBuf } as Json);
          } else {
            stripped.set(k, v);
          }
        }
        const ws = legacyWalkers.update(game.map, stripped, game.tick);
        for (const w of ws.values()) {
          expect(Number.isFinite(w.x)).toBe(true);
          expect(Number.isFinite(w.y)).toBe(true);
          expect(Number.isFinite(w.yaw)).toBe(true);
          rendered++;
        }
      },
    });

    expect(rendered).toBeGreaterThan(50);
  });

  it('客人等餐生氣離開後立即讓出站位格，後續客人可站進原格', () => {
    const level = { ...levelById('5-1')!, guestPlate: false };
    const game = new Game(level, 1);

    // 不補菜，讓第一位客人走到餐檯前等到生氣離開
    let firstOrderKey: string | undefined;
    let firstSpot: number | undefined;
    let firstCounter: string | undefined;
    let leftTick = -1;
    let reusedSpot = false;

    for (let t = 0; t < 2500; t++) {
      game.step();
      const ents = game.entities();
      if (!firstOrderKey) {
        for (const [k, v] of Object.entries(ents)) {
          if (k[0] !== 'o') continue;
          const o = v as unknown as OrderWire;
          if (o.buf?.s === 'wait' && o.buf.at !== undefined && o.buf.to) {
            firstOrderKey = k;
            firstSpot = o.buf.at;
            firstCounter = o.buf.to;
            break;
          }
        }
      } else if (leftTick < 0) {
        if (!(firstOrderKey in ents)) {
          leftTick = game.tick;
        }
      } else {
        for (const [k, v] of Object.entries(ents)) {
          if (k[0] !== 'o' || k === firstOrderKey) continue;
          const o = v as unknown as OrderWire;
          if (
            (o.buf?.s === 'walk' || o.buf?.s === 'wait') &&
            o.buf.to === firstCounter &&
            o.buf.at === firstSpot
          ) {
            reusedSpot = true;
            break;
          }
        }
        if (reusedSpot) break;
      }
    }

    expect(firstOrderKey).toBeDefined();
    expect(firstSpot).toBeDefined();
    expect(leftTick).toBeGreaterThan(0);
    expect(reusedSpot).toBe(true);
  });
});
