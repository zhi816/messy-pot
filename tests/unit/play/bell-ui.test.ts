import { describe, expect, it } from 'vitest';
import { cover, hudBoxes } from '../../../src/client/play/model/bubbles.ts';
import { coachSlot } from '../../../src/client/play/model/coach.ts';
import { GuestTracker } from '../../../src/client/play/model/guests.ts';
import { alertPlaces } from '../../../src/client/play/model/hints.ts';
import { bellBarBox, cameraSafe, holdBox, holdShape } from '../../../src/client/play/model/hold.ts';
import { bellView, howTo, itemName, toastOf } from '../../../src/client/play/model/hud.ts';
import { heldPic } from '../../../src/client/play/model/pictures.ts';
import { createScreenLayout, offScreenAlerts } from '../../../src/client/play/model/screens.ts';
import { standsIn } from '../../../src/client/play/model/seats.ts';
import {
  fitScreen,
  project,
  SHOP_LEVELS,
  TILE,
  TOP,
  worldX,
  worldZ,
} from '../../../src/client/play/model/view.ts';
import type { Json } from '../../../src/shared/entities.ts';
import { levelById } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';
import type { BellWire } from '../../../src/shared/sim/types.ts';

const level25 = levelById('2-5')!;

describe('新 2-5 校門口畫面模型（上課鐘倒數、跨區提示、學生動畫、名稱／圖示）', () => {
  it('bellView 正確換算倒數、急迫狀態（≤10 秒）、打鐘閃示與份數', () => {
    const wire: BellWire = {
      wave: 0,
      warn: 1400,
      at: 2200,
      active: true,
      total: 10,
      got: 3,
      lost: 0,
      prep: ['soy-milk', 'rice-ball'],
      stall: ['sandwich'],
      cap: 6,
      students: [{ id: 1, r: 'soy-milk', slot: 0, k0: 1400, k1: 1420, wave: 0 }],
    };
    const e = new Map<string, Json>([['b', wire as unknown as Json]]);
    const v1 = bellView(e, 1800)!;
    expect(v1.active).toBe(true);
    expect(v1.seconds).toBe(20);
    expect(v1.urgent).toBe(false);
    expect(v1.prep).toBe(2);
    expect(v1.stall).toBe(1);
    expect(v1.cap).toBe(6);

    const v2 = bellView(e, 2100)!;
    expect(v2.seconds).toBe(5);
    expect(v2.urgent).toBe(true);

    const ringWire: BellWire = { ...wire, active: false, ring: 2200, students: [] };
    const v3 = bellView(new Map([['b', ringWire as unknown as Json]]), 2220)!;
    expect(v3.ringing).toBe(true);
  });

  it('跨區提示：店面看得到學生來了、校門口看得到備餐好了', () => {
    const map = parseLevel(level25);
    const layout = createScreenLayout(level25, map);
    const wire: BellWire = {
      wave: 0,
      warn: 1400,
      at: 2200,
      active: true,
      total: 5,
      got: 0,
      lost: 0,
      prep: ['soy-milk', 'rice-ball'],
      stall: [],
      cap: 6,
      students: [
        { id: 1, r: 'soy-milk', slot: 0, k0: 1400, k1: 1420, wave: 0 },
        { id: 2, r: 'rice-ball', slot: 1, k0: 1408, k1: 1428, wave: 0 },
      ],
    };
    const entities = new Map<string, Json>([['b', wire as unknown as Json]]);
    const shopAlerts = offScreenAlerts(layout, entities, 2080, 0, 0);
    expect(shopAlerts.some((a) => a.label.includes('學生來了') && a.urgent)).toBe(true);
    const gateAlerts = offScreenAlerts(layout, entities, 2080, 0, 1);
    expect(gateAlerts.some((a) => a.label.includes('備餐 ×2'))).toBe(true);
  });

  it('學生從校門 bell.gate 走進排隊格並面朝攤位 J', () => {
    const map = parseLevel(level25);
    const tracker = new GuestTracker(level25, map);
    const wire: BellWire = {
      wave: 0,
      warn: 1400,
      at: 2200,
      active: true,
      total: 1,
      got: 0,
      lost: 0,
      prep: [],
      stall: [],
      cap: 6,
      students: [{ id: 1, r: 'rice-ball', slot: 0, k0: 1400, k1: 1440, wave: 0 }],
    };
    const entities = new Map<string, Json>([['b', wire as unknown as Json]]);
    const start = tracker.update(entities, 1400);
    expect(start).toHaveLength(1);
    expect(start[0]!.x).toBeCloseTo(level25.bell!.gate[0], 2);
    expect(start[0]!.moving).toBe(true);
    const arrived = tracker.update(entities, 1440);
    expect(arrived[0]!.x).toBeCloseTo(level25.bell!.queue[0]![0], 2);
    expect(arrived[0]!.y).toBeCloseTo(level25.bell!.queue[0]![1], 2);
    expect(arrived[0]!.moving).toBe(false);
    expect(arrived[0]!.yaw).toBeCloseTo(-Math.PI / 2, 2);
  });

  it('bundle 名稱／小圖、今日菜單說明與上課鐘提示文字正確', () => {
    expect(itemName({ t: 'bundle', r: ['soy-milk', 'rice-ball', 'sandwich'] })).toBe('備餐 ×3');
    expect(itemName({ t: 'bundle', r: ['soy-milk'] })).toBe('豆漿');
    expect(heldPic({ t: 'bundle', r: ['rice-ball', 'soy-milk'] }, level25)).toBe('rice-ball');
    expect(howTo(level25).join('')).toContain('備餐檯');
    expect(toastOf({ k: 1400, e: 'bell', x: { wave: 0, kind: 'warn' } }, 0, () => '')).toContain('上課鐘');
  });

  it('上課鐘倒數條位於右上時間牌正下方：667×325 與 844×390、店面與校門口都不蓋住任何可互動格子、HUD 或邊緣提示', () => {
    const map = parseLevel(level25);
    const layout = createScreenLayout(level25, map);
    const none = { top: 0, right: 0, bottom: 0, left: 0 };
    const half = TILE * 0.45;
    for (const [w, h] of [
      [667, 325],
      [844, 390],
    ] as const) {
      const u = Math.min(1.8, Math.max(0.9, Math.min(w / 667, h / 375)));
      const safe = cameraSafe(level25, w, h, u, none);
      const bell = bellBarBox(w, u, none);
      const [score, hands, clock, pause] = hudBoxes(w, u, none);
      const shape = holdShape(level25, w, h, u, none);
      const hold = holdBox(w, u, none, shape);
      // 位於時間牌正下方且不蓋分數、喊話、時間、暫停、放下
      expect(bell.y).toBeGreaterThanOrEqual(clock!.y + clock!.h);
      expect(bell.x + bell.w).toBeCloseTo(clock!.x + clock!.w, 2);
      for (const box of [score!, hands!, clock!, pause!, hold]) {
        expect(cover(bell, box), `${w}x${h} bell vs HUD`).toBe(0);
      }
      // 兩個畫面所有可互動格子（不含牆）都不與倒數條重疊
      for (const [si, rect] of layout.screens.entries()) {
        const [ox, oy, rw, rh] = rect;
        const { world } = fitScreen(
          w,
          h,
          u,
          safe,
          [map.grid.w, map.grid.h],
          rect,
          standsIn(level25, rect),
          SHOP_LEVELS.has(level25.id),
        );
        const interactable = map.stations.filter(
          (s) => s.x >= ox && s.x < ox + rw && s.y >= oy && s.y < oy + rh,
        );
        for (const s of interactable) {
          const [x, z] = [worldX(map.grid.w, s.x), worldZ(map.grid.h, s.y)];
          const a = project(world, x - half, TOP, z - half);
          const b = project(world, x + half, TOP, z + half);
          const cellBox = { x: a.x, y: a.y, w: b.x - a.x, h: b.y - a.y };
          expect(cover(bell, cellBox), `${w}x${h} screen${si} ${s.kind}(${s.x},${s.y})`).toBe(0);
        }
        // 右側邊緣提示（如店面看到的「校門口 學生來了」）不與倒數條重疊
        const edge = si === 0 ? 'right' : 'left';
        const alerts = alertPlaces(
          [120 * u],
          edge,
          { view: { width: w, height: h }, u, safe: none, hold, bell },
          null,
        );
        for (const ab of alerts) expect(cover(bell, ab), `${w}x${h} screen${si} alert`).toBe(0);
      }
      expect(cover(bell, coachSlot(level25, w, h, u, none)), `${w}x${h} bell vs coach`).toBe(0);
    }
  });
});
