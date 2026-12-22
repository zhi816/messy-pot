import { describe, expect, it } from 'vitest';
import { MOTION, Q, TICK_HZ } from '../../src/shared/config.ts';
import { cellOf, walkable } from '../../src/shared/grid.ts';
import { parseLevel } from '../../src/shared/levels/parse.ts';
import { SANDBOX } from '../../src/shared/levels/sandbox.ts';
import {
  arrivalTick,
  type Motion,
  motionAtCell,
  planInteract,
  planMove,
  poseAt,
  settle,
} from '../../src/shared/motion.ts';

const map = parseLevel(SANDBOX);
const g = map.grid;
const rng = (seed: number) => () => {
  seed = (seed * 1664525 + 1013904223) >>> 0;
  return seed / 2 ** 32;
};

/** 角色圓形範圍內不能碰到擋住的格子（容許量化誤差） */
function insideFloor(x: number, y: number): boolean {
  const r = MOTION.radius - 0.03;
  for (let cy = Math.floor(y - 1); cy <= Math.ceil(y + 1); cy++)
    for (let cx = Math.floor(x - 1); cx <= Math.ceil(x + 1); cx++) {
      if (walkable(g, cx, cy)) continue;
      const dx = Math.max(Math.abs(x - cx) - 0.5, 0);
      const dy = Math.max(Math.abs(y - cy) - 0.5, 0);
      if (dx * dx + dy * dy < r * r) return false;
    }
  return true;
}

describe('移動', () => {
  it('直線走路的時間符合速度', () => {
    const m = planMove(g, motionAtCell(g, cellOf(g, 1, 1)), cellOf(g, 9, 1), 100)!;
    expect(m.w!.p).toEqual([1 * Q, 1 * Q, 9 * Q, 1 * Q]);
    expect(arrivalTick(m.w!)).toBe(100 + Math.ceil((8 / MOTION.speed) * TICK_HZ));
    expect(settle(m, arrivalTick(m.w!))).toMatchObject({ x: 9 * Q, y: Q, w: null });
  });

  it('隨機連點、中途改道：永遠不穿桌、位置連續、不超速', () => {
    const random = rng(42);
    let m: Motion = motionAtCell(g, map.spawns[0]!);
    let last = poseAt(m, 0);
    const maxStep = ((MOTION.speed * Q) / TICK_HZ) * 1.0001 + 1; // +1：改道時量化一單位
    for (let tick = 1; tick < 4000; tick++) {
      m = settle(m, tick);
      const now = poseAt(m, tick);
      expect(insideFloor(now.x / Q, now.y / Q)).toBe(true);
      expect(Math.hypot(now.x - last.x, now.y - last.y)).toBeLessThanOrEqual(maxStep);
      last = now;
      if (random() < 0.15) {
        if (random() < 0.5) m = planMove(g, m, Math.floor(random() * g.w * g.h), tick) ?? m;
        else {
          const s = map.stations[Math.floor(random() * map.stations.length)]!;
          m = planInteract(g, m, s.cell, tick)?.m ?? m;
        }
      }
    }
  });

  it('點工作站：停在旁邊並面向它', () => {
    const board = map.stations.find((s) => s.kind === 'board')!;
    const plan = planInteract(g, motionAtCell(g, map.spawns[3]!), board.cell, 10)!;
    const end = settle(plan.m, plan.arrive);
    expect(end.w).toBeNull();
    expect(end.y).toBe((board.y + 1) * Q);
    expect(end.x).toBe(board.x * Q);
    expect(end.f).toBe(0);
  });

  it('已經在旁邊：不用走，立刻可以動手', () => {
    const board = map.stations.find((s) => s.kind === 'board')!;
    const plan = planInteract(g, motionAtCell(g, cellOf(g, board.x, board.y + 1)), board.cell, 10)!;
    expect(plan.arrive).toBe(10);
    expect(plan.m.w).toBeNull();
  });
});
