import { describe, expect, it } from 'vitest';
import { GuestTracker } from '../../src/client/play/model/guests.ts';
import { MOTION, TICK_HZ } from '../../src/shared/config.ts';
import {
  GUEST_WALK_SPEED,
  guestPathBetween,
  guestPathToChair,
  guestPathToStand,
  guestWalkTicksForDistance,
  pathDistance,
} from '../../src/shared/levels/guest-path.ts';
import { LEVELS, levelById } from '../../src/shared/levels/index.ts';
import { parseLevel } from '../../src/shared/levels/parse.ts';
import { isSoon } from '../../src/shared/levels/release.ts';
import type { OrderWire } from '../../src/shared/sim/types.ts';
import { Bench } from '../helpers/kitchen.ts';

/**
 * 問題 61：客人走太快。
 * 客人固定 4 格/秒（玩家 4.2），拿掉「整段最久 2.5 秒」的壓縮上限：
 * 路多長就走多久，進門、去餐檯、回座位、離開四段都一樣。
 * 走路變久不能偷吃耐心：進門耐心入座才起算（開門提早）、回座本來就不扣、
 * 去餐檯超過舊上限 2.5 秒的那一段把耐心截止往後延同樣長度。
 */

/** 開放 24 關每關最長客人路線（格）：進門/離開、座位↔餐檯、餐檯→餐檯取最大（1/2 關 0.1.5.3 解鎖時量測） */
const LONGEST: Record<string, number> = {
  '4-1': 6,
  '4-2': 11,
  '4-3': 10,
  '4-4': 12,
  '4-5': 10,
  '4-6': 15, // 問題 102 改座位後（原 12）
  '5-1': 9,
  '5-2': 10,
  '5-3': 7,
  '5-4': 13,
  '5-5': 16,
  '5-6': 19,
  '1-1': 6,
  '1-2': 10,
  '1-3': 11,
  '1-4': 21,
  '1-5': 24,
  '1-6': 23,
  '2-1': 9,
  '2-2': 7,
  '2-3': 9,
  '2-4': 8,
  '2-5': 7,
  '2-6': 20,
};

function longestRoute(levelId: string): number {
  const lv = levelById(levelId)!;
  const map = parseLevel(lv);
  let best = 0;
  const chairs = map.stations.filter((s) => s.kind === 'chair' || s.kind === 'table');
  const counters = map.stations.filter((s) => s.kind === 'buffet');
  for (const c of chairs) best = Math.max(best, pathDistance(guestPathToChair(map, c)));
  for (const a of chairs)
    for (const b of counters) best = Math.max(best, pathDistance(guestPathBetween(map, a, b)));
  for (const a of counters)
    for (const b of counters)
      if (a.id !== b.id) best = Math.max(best, pathDistance(guestPathBetween(map, a, b)));
  if (lv.lane && lv.stand)
    for (const [k, st] of lv.stand.entries())
      best = Math.max(best, pathDistance(guestPathToStand(lv.lane, st, lv.standFrom?.[k])));
  return best;
}

describe('問題 61：客人走路拿掉 2.5 秒上限', () => {
  it('速度跟玩家差不多（4 vs 4.2 格/秒），長路不加速：20 格走 5 秒、19 格走 4.75 秒', () => {
    expect(GUEST_WALK_SPEED).toBe(4);
    expect(Math.abs(GUEST_WALK_SPEED - MOTION.speed)).toBeCloseTo(0.2, 5);
    expect(guestWalkTicksForDistance(10)).toBe(Math.round(2.5 * TICK_HZ));
    expect(guestWalkTicksForDistance(16)).toBe(Math.round(4 * TICK_HZ));
    expect(guestWalkTicksForDistance(19)).toBe(Math.round(4.75 * TICK_HZ));
    expect(guestWalkTicksForDistance(20)).toBe(Math.round(5 * TICK_HZ));
    expect(guestWalkTicksForDistance(40)).toBe(Math.round(10 * TICK_HZ));
    expect(guestWalkTicksForDistance(0)).toBe(1);
    // 每一格距離換算的速度都不超過 4 格/秒（取整誤差內）
    for (let cells = 1; cells <= 40; cells++) {
      const sec = guestWalkTicksForDistance(cells) / TICK_HZ;
      expect(cells / sec, `${cells} 格`).toBeLessThanOrEqual(GUEST_WALK_SPEED + 0.1);
    }
  });

  it('開放 24 關最長路線：改前被壓到 2.5 秒的，改後照 4 格/秒走完', () => {
    const open = LEVELS.filter((l) => !isSoon(l.id)).map((l) => l.id);
    expect(open).toEqual(Object.keys(LONGEST));
    for (const id of open) {
      const cells = longestRoute(id);
      expect(cells, id).toBe(LONGEST[id]);
      const afterSec = guestWalkTicksForDistance(cells) / TICK_HZ;
      expect(afterSec, id).toBeCloseTo(cells / GUEST_WALK_SPEED, 5);
      // 改前秒數 = min(2.5, cells/4)；改後不能比改前短
      expect(afterSec, id).toBeGreaterThanOrEqual(Math.min(2.5, cells / 4));
    }
  });

  it('5-6 去餐檯走超過 2.5 秒：耐心截止往後延超過的那段，不提早生氣、不卡住', () => {
    const lv = levelById('5-6')!;
    const b = new Bench(lv, 2);
    const oldCap = Math.round(2.5 * TICK_HZ);
    // 餐檯保持補滿，客人走到就能夾，不會因為等菜混淆耐心；
    // 持續給空盤，直到抓到一位去餐檯要走超過舊上限 2.5 秒的客人
    let target: OrderWire | undefined;
    for (let i = 0; i < 12000 && !target; i++) {
      for (const s of b.game.map.stations.filter((s) => s.kind === 'buffet')) {
        const buf = b.game.kitchen.at(s.id).buf!;
        buf.stock = buf.cap;
      }
      const plate = b.orders.find((o) => o.buf?.s === 'plate');
      if (plate) {
        b.give({ t: 'plate', c: [] });
        b.use(plate.at!);
        continue;
      }
      b.run(1);
      target = b.orders.find(
        (o) => o.buf?.s === 'walk' && o.buf.k1! - o.buf.k0! > oldCap && o.buf.k0 === o.b,
      );
    }
    expect(target).toBeDefined();
    const walkTicks = target!.buf!.k1! - target!.buf!.k0!;
    // 起身那一刻 refill：b 是起身 tick，截止 = b + n + 超過舊上限的那段，
    // 所以走到餐檯時耐心只扣掉舊上限 2.5 秒，跟改前一樣，不會提早生氣
    expect(target!.d).toBe(target!.b + target!.n + (walkTicks - oldCap));

    // 走完整段：客人到餐檯夾到菜（不卡住），之後不是去下一格就是回座位
    b.run(target!.buf!.k1! - b.game.tick + 2);
    const after = b.orders.find((o) => o.at === target!.at && o.b === target!.b);
    expect(after?.buf?.s === 'walk' || after?.buf?.s === 'back' || after === undefined).toBe(true);
    expect(after).toBeDefined();
  });

  it('開場客人進門也照距離走：5-6 最遠的椅子走超過 2.5 秒才坐下，不再固定 2 秒衝刺', () => {
    const lv = levelById('5-6')!;
    const map = parseLevel(lv);
    const chairs = map.stations.filter((s) => s.kind === 'chair' || s.kind === 'table');
    const far = chairs.reduce((a, c) =>
      pathDistance(guestPathToChair(map, c)) > pathDistance(guestPathToChair(map, a)) ? c : a,
    );
    const dist = pathDistance(guestPathToChair(map, far));
    const walkTicks = guestWalkTicksForDistance(dist);
    expect(walkTicks).toBeGreaterThan(Math.round(2.5 * TICK_HZ));
    const tracker = new GuestTracker(lv, map);
    const ent = new Map();
    ent.set('o0', { r: ['fries'], got: 0, b: 0, d: null, n: 600, at: far.id });
    // 舊的固定 2 秒（40 tick）時還在路上
    const mid = tracker.update(ent, 40)[0]!;
    expect(mid.phase).toBe('entering');
    expect(mid.moving).toBe(true);
    const seated = tracker.update(ent, walkTicks)[0]!;
    expect(seated.phase).toBe('seated');
    expect(seated.x).toBeCloseTo(far.x, 5);
    expect(seated.y).toBeCloseTo(far.y, 5);
  });
});
