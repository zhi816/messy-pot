/**
 * 問題 96：要帶位的關看得到門口。客人的門那一格一定有畫出來的門，
 * 剛到的客人從門外走進門、再走到候位區。好不好看只能看畫面。
 */
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { arrivalRoute, JUST_ARRIVED_TICKS } from '../../../src/client/play/model/guests.ts';
import { createScreenLayout } from '../../../src/client/play/model/screens.ts';
import { TILE, worldX, worldZ } from '../../../src/client/play/model/view.ts';
import { box, put, rgb } from '../../../src/client/play/scene/shape.ts';
import { cutawayDoor, gateway, type ShopPlan } from '../../../src/client/play/scene/theme-model.ts';
import { LEVELS } from '../../../src/shared/levels/index.ts';
import { Terrain } from '../../../src/shared/levels/terrain.ts';

const HOSTED = LEVELS.filter((l) => (l.seating?.host?.length ?? 0) > 0);
const planOf = (id: string): ShopPlan =>
  JSON.parse(readFileSync(new URL(`../../../assets/glb/shops/${id}.json`, import.meta.url), 'utf8')).shops[
    id
  ];

describe('帶位關的門口（問題 96）', () => {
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

  it('靠鏡頭的門口是接在前緣上的矮門，跟著各店的顏色，不擋後面一排', () => {
    const colors = { wain: '#123456', cap: '#654321', red: '#aa3535', lamp: '#c99c3c' };
    const { front, leaf } = cutawayDoor(colors);
    const points = (shape: typeof front) =>
      Array.from({ length: shape.p.length / 3 }, (_, i) => [
        shape.p[i * 3]!,
        shape.p[i * 3 + 1]!,
        shape.p[i * 3 + 2]!,
      ]);
    // 門片的座標從門軸算起
    const swung = points(leaf.shape).map(([x, y, z]) => [x! + leaf.hinge[0]!, y!, z!]);
    for (const [x, y, z] of [...points(front), ...swung]) {
      expect(Math.abs(x!), '不往旁邊的格子伸').toBeLessThan(TILE);
      expect(y!, '矮，不擋候位的客人').toBeLessThanOrEqual(0.75);
      expect(z!, '不伸到後面一排').toBeGreaterThan(-TILE);
    }
    // 門口中間只有貼地的門檻和腳踏墊，客人走得過
    for (const [x, y] of points(front)) if (Math.abs(x!) < 0.35) expect(y!).toBeLessThan(0.05);
    const painted = new Set(
      Array.from({ length: front.c.length / 3 }, (_, i) => front.c.slice(i * 3, i * 3 + 3).join()),
    );
    for (const hex of [colors.wain, colors.cap])
      expect(painted.has(Float32Array.from(rgb(hex)).join()), hex).toBe(true);
  });

  it('前緣矮牆在門口斷開，門口以外和地面不動', () => {
    const { w, h } = new Terrain(LEVELS.find((l) => l.id === '1-6')!).map.grid;
    const cell = planOf('1-6').door!.cell;
    const railZ = worldZ(h, cell[1]) + 0.48;
    const rail = put(box(6, 0.38, 0.2, 0.01, '#5e2d2e'), { x: worldX(w, cell[0]), y: 0.19, z: railZ });
    const { p, i } = gateway(rail, cell, w, h);
    const middles = Array.from({ length: i.length / 3 }, (_, t) =>
      [0, 1].map(
        (axis) =>
          (p[i[t * 3]! * 3 + axis]! + p[i[t * 3 + 1]! * 3 + axis]! + p[i[t * 3 + 2]! * 3 + axis]!) / 3,
      ),
    );
    const doorX = worldX(w, cell[0]);
    for (const [x, y] of middles) if (Math.abs(x! - doorX) < 0.4) expect(y!).toBeLessThan(0.05);
    const xs = middles.map(([x]) => x!);
    expect(Math.min(...xs)).toBeLessThan(doorX - 1);
    expect(Math.max(...xs)).toBeGreaterThan(doorX + 1);
  });
});
