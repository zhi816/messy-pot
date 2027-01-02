import { describe, expect, it } from 'vitest';
import {
  areaOf,
  planBubbles,
  type Sight,
  takeoutSights,
} from '../../../src/client/play/model/bubble-plan.ts';
import {
  BUBBLE,
  cover,
  framed,
  hudBoxes,
  orderWidth,
  type Placed,
} from '../../../src/client/play/model/bubbles.ts';
import { cameraSafe } from '../../../src/client/play/model/hold.ts';
import { lessonStep } from '../../../src/client/play/model/lessons.ts';
import { createScreenLayout } from '../../../src/client/play/model/screens.ts';
import {
  curbsOf,
  SCOOTER_TOP,
  seatStations,
  standId,
  standsIn,
  wholeMap,
} from '../../../src/client/play/model/seats.ts';
import { tapStation } from '../../../src/client/play/model/takeaway.ts';
import { fitScreen, project, SHOP_LEVELS } from '../../../src/client/play/model/view.ts';
import type { Json } from '../../../src/shared/entities.ts';
import { LEVELS, levelById } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';
import { isSoon } from '../../../src/shared/levels/release.ts';
import type { LevelDef, ScreenRect } from '../../../src/shared/levels/types.ts';
import { recipeOf } from '../../../src/shared/recipes.ts';

/**
 * 問題 89：2-3 機車停在路邊等，畫面上卻看不出要送什麼（路邊停靠格沒有泡泡位置）。
 * 每一個已開放的關、每一種會點單的位置（座位、外帶站位、路邊停靠格）都要有畫得出來的泡泡。
 */
const SIZES = [
  [667, 325],
  [844, 390],
] as const;
const OPEN = LEVELS.filter((l) => !isSoon(l.id));

/** 和遊戲的泡泡用同一套鏡頭（局部畫面） */
function screens(level: LevelDef, width: number, height: number) {
  const map = parseLevel(level);
  const u = Math.min(1.8, Math.max(0.9, Math.min(width / 667, height / 375)));
  const safe = { top: 0, right: 0, bottom: 0, left: 0 };
  const layout = createScreenLayout(level, map);
  const rects: readonly ScreenRect[] = layout.screens.length > 0 ? layout.screens : [wholeMap(map)];
  return rects.map((rect) => {
    const { local } = fitScreen(
      width,
      height,
      u,
      cameraSafe(level, width, height, u, safe),
      [map.grid.w, map.grid.h],
      rect,
      standsIn(level, rect),
      SHOP_LEVELS.has(level.id),
    );
    const sight: Sight = { level, map, view: local, u, safe, rect };
    return { map, rect, u, safe, sight, plan: planBubbles(sight) };
  });
}

/** 這一關的單子可能掛在哪裡 */
const sourcesOf = (level: LevelDef): string[] => {
  const map = parseLevel(level);
  return [
    ...seatStations(map).map((s) => s.id),
    ...(level.stand ?? []).map((_, k) => standId(k)),
    ...map.stations.filter((s) => s.kind === 'curb').map((s) => s.id),
  ];
};

describe.each(SIZES)('每一種點單的位置都有泡泡（問題 89）%ix%i', (width, height) => {
  it.each(OPEN.map((l) => l.id))('%s', (id) => {
    const level = levelById(id)!;
    const planned = new Map<string, { b: Placed; sight: Sight }>();
    for (const { plan, sight } of screens(level, width, height))
      for (const [at, b] of plan.orders) planned.set(at, { b, sight });
    expect(sourcesOf(level).filter((at) => !planned.has(at))).toEqual([]);
    // 泡泡整顆在畫面可以放的範圍裡，沒有藏到分數、時間列或食譜欄後面
    const hidden = [...planned].filter(([, { b, sight }]) => {
      const area = areaOf(sight);
      const inside =
        b.x >= area.x - 0.5 &&
        b.y >= area.y - 0.5 &&
        b.x + b.w <= area.x + area.w + 0.5 &&
        b.y + b.h <= area.y + area.h + 0.5;
      return !inside || hudBoxes(sight.view.width, sight.u, sight.safe).some((k) => cover(b, k) > 0);
    });
    expect(hidden.map(([at]) => at)).toEqual([]);
  });
});

describe.each(SIZES)('2-3 路邊機車的泡泡（問題 89）%ix%i', (width, height) => {
  const level = levelById('2-3')!;
  const [screen] = screens(level, width, height);
  const { map, rect, u, sight, plan } = screen!;
  const curbs = curbsOf(map, rect);
  const view = sight.view;

  it('兩格都放得下兩樣菜，貼著自己的車，不蓋車、客人、出餐口和別顆泡泡', () => {
    expect(curbs).toHaveLength(2);
    const sights = takeoutSights(sight);
    for (const p of curbs) {
      const b = plan.orders.get(p.id)!;
      expect(b.w).toBeGreaterThanOrEqual(orderWidth(level.curb!.items[1]) * u);
      const top = project(view, p.x, SCOOTER_TOP, p.z);
      const gap = Math.hypot(
        Math.max(b.x - top.x, top.x - b.x - b.w, 0),
        Math.max(b.y - top.y - 24 * u, top.y - b.y - b.h, 0),
      );
      expect(gap, `${p.id} 泡泡離車多遠`).toBeLessThanOrEqual(24 * u);
      const box = framed(b, BUBBLE.edge * u);
      expect(
        sights.reduce((sum, k) => sum + cover(box, k), 0),
        `${p.id} 蓋到要看的東西`,
      ).toBe(0);
      for (const [other, o] of plan.orders) {
        if (other === p.id) continue;
        expect(cover(box, framed(o, BUBBLE.edge * u)), `${p.id} 和 ${other} 疊在一起`).toBe(0);
      }
    }
  });

  it('點機車的泡泡就走去那一格，泡泡下面是檯面也一樣', () => {
    const counter = map.stations.find((s) => s.kind === 'counter')!;
    for (const p of curbs) {
      const entities = new Map<string, Json>([
        ['o1', { r: ['soy-milk'], got: 0, b: 1, d: 900, n: 900, curb: 1, at: p.id }],
      ]);
      const b = plan.orders.get(p.id)!;
      const at = { x: b.x + b.w / 2, y: b.y + b.h / 2 };
      for (const under of [undefined, counter])
        expect(tapStation(view, level, map, rect, entities, at, under, 'o1')).toBe(p.id);
    }
  });

  it('點車上的騎士也是走去那一格（問題 110）', () => {
    for (const p of curbs) {
      const entities = new Map<string, Json>([
        ['o1', { r: ['soy-milk'], got: 0, b: 1, d: 900, n: 900, curb: 1, at: p.id }],
      ]);
      // 騎士的身體和頭
      for (const high of [0.6, 0.9]) {
        const at = project(view, p.x, high, p.z);
        expect(tapStation(view, level, map, rect, entities, at, undefined, null), `${p.id} ${high}`).toBe(
          p.id,
        );
      }
    }
  });

  it('教學講出要送什麼、看哪裡；兩台都在時講最急的那一台', () => {
    const [far, near] = curbs.map((p) => p.id) as [string, string];
    const rider = (at: string, r: string[], d: number) =>
      ({ r, got: 0, b: 1, d, n: 900, curb: 1, at }) as unknown as Json;
    const step = (h: Json | undefined, orders: [string, Json][]) =>
      lessonStep({
        level,
        map,
        me: 0,
        entities: new Map<string, Json>([
          ['c0', { x: 0, y: 0, f: 0, ...(h ? { h } : {}) }],
          ['g', { score: 0, served: 0 }],
          ...orders,
        ]),
        events: [],
        learned: new Set(),
        selected: null,
      } as unknown as Parameters<typeof lessonStep>[0]);
    const both: [string, Json][] = [
      ['o1', rider(far, ['black-tea'], 900)],
      ['o2', rider(near, ['sandwich', 'soy-milk'], 500)],
    ];
    const ask = step(undefined, both);
    expect(ask?.text).toBe('機車要三明治和豆漿，看車上泡泡');
    const car = map.byId.get(near)!;
    expect(ask?.marks).toEqual([{ x: car.x, y: car.y }]);
    const cup: Json = { t: 'food', p: recipeOf('soy-milk').parts[0]! };
    expect(step(cup, [['o1', rider(far, ['soy-milk'], 900)]])?.text).toBe('點路邊機車，把餐交給他');
  });
});
