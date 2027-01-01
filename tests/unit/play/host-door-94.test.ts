/**
 * 問題 94：要帶位的關看得到門口。客人的門那一格一定有畫出來的門，
 * 剛到的客人從門外走進門、再走到候位區。好不好看只能看畫面。
 */
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { arrivalRoute, JUST_ARRIVED_TICKS } from '../../../src/client/play/model/guests.ts';
import { createScreenLayout } from '../../../src/client/play/model/screens.ts';
import { TILE, worldX, worldZ } from '../../../src/client/play/model/view.ts';
import { cutawayDoor, type ShopPlan } from '../../../src/client/play/scene/theme-model.ts';
import { LEVELS } from '../../../src/shared/levels/index.ts';
import { Terrain } from '../../../src/shared/levels/terrain.ts';

const HOSTED = LEVELS.filter((l) => (l.seating?.host?.length ?? 0) > 0);
const planOf = (id: string): ShopPlan =>
  JSON.parse(readFileSync(new URL(`../../../assets/glb/shops/${id}.json`, import.meta.url), 'utf8')).shops[
    id
  ];

describe('帶位關的門口（問題 94）', () => {
  it('要帶位的是 1-4、1-5、1-6', () => {
    expect(HOSTED.map((l) => l.id)).toEqual(['1-4', '1-5', '1-6']);
  });

  for (const level of HOSTED) {
    const { map } = new Terrain(level);
    const door = planOf(level.id).door;
    const e = map.entrance!;

    it(`${level.id}：店面在客人的門那一格畫一扇門`, () => {
      expect(door?.cell).toEqual([e.x, e.y]);
      // 靠鏡頭那一排的門改畫剖面，整扇門會擋住店內
      expect(door?.front).toBe(e.y === map.grid.h - 1 ? 'cutaway' : 'door_alley');
      // 店面分成兩層模型時，門要放在看得到入口的那一層
      const layout = createScreenLayout(level, map);
      if (door?.zone !== undefined) {
        const [x, y, w, h] = layout.screens[door.zone]!;
        expect(e.x >= x && e.x < x + w && e.y >= y && e.y < y + h).toBe(true);
      }
    });

    it(`${level.id}：剛到的客人從門外走進來，走到候位區`, () => {
      const { grid } = map;
      const doorAt = [worldX(grid.w, e.x), worldZ(grid.h, e.y)];
      for (const host of level.seating!.host!) {
        const backs: number[] = [];
        for (const idx of [0, 1, 2]) {
          const route = arrivalRoute(map, { b: 100 }, 101, host, idx)!;
          const row = (route.from[1] - worldZ(grid.h, 0)) / TILE;
          expect(row < 0 || row > grid.h - 1, '起點在店外').toBe(true);
          expect(route.via[0]).toEqual(doorAt);
          const steps = [...route.via, [worldX(grid.w, host[0]), worldZ(grid.h, host[1])]];
          for (let i = 1; i < steps.length; i++) {
            const far = Math.hypot(steps[i]![0]! - steps[i - 1]![0]!, steps[i]![1]! - steps[i - 1]![1]!);
            expect(far, '一格一格走，不穿牆').toBeCloseTo(TILE);
          }
          backs.push(Math.abs(route.from[1] - doorAt[1]!));
        }
        // 同一組人前後排著進門，不疊在一起
        expect(backs).toEqual([...backs].sort((a, b) => a - b));
        expect(new Set(backs).size).toBe(3);
      }
    });

    it(`${level.id}：早就在等的、正被帶著走的客人不重走一次`, () => {
      const host = level.seating!.host![0]!;
      expect(arrivalRoute(map, { b: 100 }, 100 + JUST_ARRIVED_TICKS, host, 0)).toBeNull();
      expect(arrivalRoute(map, { b: 100, spots: [] }, 101, host, 0)).toBeNull();
    });
  }

  it('剖面門口的窗台只跟著牆走：旁邊不是牆就不畫', () => {
    const reach = (walls: readonly [number, number]) => {
      const { p } = cutawayDoor(walls).front;
      const xs = Array.from({ length: p.length / 3 }, (_, i) => p[i * 3]!);
      return [Math.min(...xs), Math.max(...xs)];
    };
    const [left, right] = reach([0, 0]);
    expect(right! - left!).toBeLessThan(TILE * 1.5);
    const [wideLeft, wideRight] = reach([2, 2]);
    expect(wideLeft!).toBeGreaterThanOrEqual(-TILE * 2.5);
    expect(wideRight!).toBeLessThanOrEqual(TILE * 2.5);
    expect(wideRight! - wideLeft!).toBeGreaterThan(TILE * 4);
  });
});
