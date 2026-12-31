import { describe, expect, it } from 'vitest';
import { planBubbles, type Sight, takeoutSights } from '../../../src/client/play/model/bubble-plan.ts';
import { BUBBLE, CHIP, cover, framed } from '../../../src/client/play/model/bubbles.ts';
import { GuestTracker } from '../../../src/client/play/model/guests.ts';
import { cameraSafe } from '../../../src/client/play/model/hold.ts';
import { placesOf, standId, standsIn, wholeMap } from '../../../src/client/play/model/seats.ts';
import {
  fits,
  guestAt,
  guestStation,
  guestWins,
  windowSigns,
} from '../../../src/client/play/model/takeaway.ts';
import { fitScreen, project, SHOP_LEVELS, worldX, worldZ } from '../../../src/client/play/model/view.ts';
import { box, put } from '../../../src/client/play/scene/shape.ts';
import { carved, SERVE_CUTS, SERVE_SILL } from '../../../src/client/play/scene/theme-model.ts';
import { TICK_HZ } from '../../../src/shared/config.ts';
import type { Json } from '../../../src/shared/entities.ts';
import { levelById } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';
import { recipeOf } from '../../../src/shared/recipes.ts';
import type { Item, OrderWire } from '../../../src/shared/sim/types.ts';
import { play } from '../../helpers/play.ts';

/** 問題 86：外帶客人站在出餐口前面排隊、看得到、點他就走去交餐。 */
const TAKEOUT = ['2-1', '2-2', '2-3', '2-4', '2-5', '2-6'] as const;
const SIZES = [
  [667, 325],
  [844, 390],
] as const;

const of = (id: string) => {
  const level = levelById(id)!;
  return { level, map: parseLevel(level) };
};

/** 窗口在哪一區（2-5、2-6 有兩區） */
const shopScreen = (id: string) => {
  const { level, map } = of(id);
  const serve = map.stations.find((s) => s.kind === 'serve')!;
  const home = level.screens?.find(
    ([x, y, w, h]) => serve.x >= x && serve.x < x + w && serve.y >= y && serve.y < y + h,
  );
  return home ?? wholeMap(map);
};

const cameraFor = (id: string, width: number, height: number) => {
  const { level, map } = of(id);
  const rect = shopScreen(id);
  const u = Math.min(1.8, Math.max(0.9, Math.min(width / 667, height / 375)));
  const safe = { top: 0, right: 0, bottom: 0, left: 0 };
  return fitScreen(
    width,
    height,
    u,
    cameraSafe(level, width, height, u, safe),
    [map.grid.w, map.grid.h],
    rect,
    standsIn(level, rect),
    SHOP_LEVELS.has(id),
  ).world;
};

const order = (extra: Partial<OrderWire>): OrderWire => ({
  r: ['soy-milk'],
  got: 0,
  b: 1,
  d: 900,
  n: 900,
  ...extra,
});

const holding = (dish: string): Item => {
  const { container, parts } = recipeOf(dish);
  return container === null ? { t: 'food', p: parts[0]! } : { t: 'plate', c: parts };
};

describe('外帶站位（問題 86）', () => {
  it.each(TAKEOUT)('%s：排隊第一位就站在出餐口正前方', (id) => {
    const { level, map } = of(id);
    const windows = map.stations.filter((s) => s.kind === 'serve');
    const gap = ([x, y]: readonly [number, number]) =>
      Math.min(...windows.map((s) => Math.hypot(s.x - x, s.y - y)));
    expect(level.window?.length, '有窗口才會照排隊順序站').toBeGreaterThan(0);
    expect(gap(level.stand![0]!)).toBeLessThanOrEqual(1.3);
    expect(gap(level.stand![1]!)).toBeLessThanOrEqual(1.3);
  });

  it.each(TAKEOUT.flatMap((id) => [1, 4].map((crew) => [id, crew] as const)))(
    '%s，%i 人：前面的人走了，後面往前補，不插隊也不跳號',
    (id, crew) => {
      const { level } = of(id);
      let longest = 0;
      play(level, crew, {
        pause: 30,
        inspect: (g) => {
          const entities = g.entities() as unknown as Record<string, { stand?: number; id?: number }>;
          const taken: number[] = [];
          for (const [key, value] of Object.entries(entities)) {
            if ((key[0] === 'o' || key[0] === 'w') && value.stand !== undefined) taken.push(value.stand);
          }
          const paying = entities.n?.stand ?? entities.p?.stand;
          const all = [...taken, ...(paying !== undefined && !taken.includes(paying) ? [paying] : [])].sort(
            (a, b) => a - b,
          );
          longest = Math.max(longest, all.length);
          // 等結帳的客人留在原地，其他人一定排滿最前面的空位
          const free = level.stand!.map((_, i) => i).filter((i) => i !== paying);
          expect(taken.sort((a, b) => a - b)).toEqual(free.slice(0, taken.length));
        },
      });
      expect(longest).toBeGreaterThan(0);
    },
  );

  it.each(TAKEOUT)('%s：畫出來的朝向看得到臉，不是只有後腦勺', (id) => {
    const { level, map } = of(id);
    // 2-1、2-5 客人在鏡頭這一側，要轉回 45 度以內；其他關正面或側面就好
    const least = id === '2-1' || id === '2-5' ? 0.7 : -0.5;
    const places = placesOf(level, map).filter((p) => p.id.startsWith(standId(0).slice(0, -1)));
    expect(places.length).toBe(level.stand!.length);
    for (const p of places) expect(Math.cos(p.ry), p.id).toBeGreaterThan(least);
  });

  it('往前補是用走的，不是瞬移', () => {
    const { level, map } = of('2-4');
    const tracker = new GuestTracker(level, map);
    const at = (stand: number) => new Map<string, Json>([['o7', order({ stand }) as unknown as Json]]);
    const [from] = tracker.update(at(2), 10);
    expect([from!.x, from!.y]).toEqual(level.stand![2]);
    const [mid] = tracker.update(at(0), 12);
    expect(mid!.moving).toBe(true);
    expect(Math.abs(mid!.x - from!.x)).toBeCloseTo((2 / TICK_HZ) * 4, 3);
    const [done] = tracker.update(at(0), 12 + TICK_HZ * 2);
    expect([done!.x, done!.y]).toEqual(level.stand![0]);
    expect(done!.moving).toBe(false);
  });
});

describe('外帶窗口看得到客人（問題 86）', () => {
  // 2-1、2-5 的窗口在鏡頭這一側，客人前面沒有牆
  it.each(['2-2', '2-3', '2-4', '2-6'])('%s：擋住客人的那段牆有切開', (id) => {
    const { level } = of(id);
    const cut = SERVE_CUTS[id]!;
    for (const [x, y] of level.stand!) {
      const along = cut.along === 'x' ? x : y;
      const [lo, hi] = cut.along === 'x' ? cut.cols : cut.rows;
      // 建築外面（2-3 左邊人行道）本來就沒有牆
      if (id === '2-3' && x < lo) continue;
      expect(along, `${id} 站位 (${x}, ${y})`).toBeGreaterThanOrEqual(lo);
      expect(along).toBeLessThanOrEqual(hi);
    }
  });

  it('切牆只拿掉窗台以上、窗口範圍裡的部分', () => {
    const [w, h] = [16, 8];
    const wall = put(box(16, 2, 0.1, 0, '#888888'), { x: 0, y: 1, z: worldZ(h, -0.5) });
    const out = carved(wall, SERVE_CUTS['2-4']!, w, h);
    const [x0, x1] = SERVE_CUTS['2-4']!.cols.map((c) => worldX(w, c));
    let above = 0;
    let beside = 0;
    for (let k = 0; k < out.i.length; k += 3) {
      const v = [out.i[k]!, out.i[k + 1]!, out.i[k + 2]!];
      const xs = v.map((i) => out.p[i * 3]!);
      const ys = v.map((i) => out.p[i * 3 + 1]!);
      const mid = xs.reduce((a, b) => a + b, 0) / 3;
      const inHatch = mid > x0! + 1e-4 && mid < x1! - 1e-4;
      if (inHatch && ys.some((y) => y > SERVE_SILL + 1e-4)) above++;
      if (!inHatch && ys.some((y) => y > 1.5)) beside++;
    }
    expect(above).toBe(0);
    expect(beside).toBeGreaterThan(0);
  });
});

describe('點客人就走去他那裡（問題 86）', () => {
  it.each(SIZES)('%i×%i：點窗外客人的頭和身體，走到最近的出餐口', (width, height) => {
    for (const id of TAKEOUT) {
      const { level, map } = of(id);
      const view = cameraFor(id, width, height);
      const rect = shopScreen(id);
      for (const stand of [0, 1]) {
        const o = order({ stand });
        const want = guestStation(level, map, o);
        expect(map.byId.get(want!)?.kind).toBe('serve');
        const [x, y] = level.stand![stand]!;
        for (const height3d of [1, 0.7]) {
          const at = project(view, worldX(map.grid.w, x), height3d, worldZ(map.grid.h, y));
          expect(
            guestAt(view, level, map, rect, new Map([['o1', o as unknown as Json]]), at),
            `${id} 站位 ${stand} 高 ${height3d}`,
          ).toBe(want);
        }
      }
    }
  });

  it.each(SIZES)('%i×%i：點坐著的客人頭，不會變成走到後面的地板', (width, height) => {
    const { level, map } = of('2-4');
    const view = cameraFor('2-4', width, height);
    for (const chair of map.stations.filter((s) => s.kind === 'chair')) {
      const o = order({ at: chair.id });
      const at = project(view, worldX(map.grid.w, chair.x), 1, worldZ(map.grid.h, chair.y));
      expect(guestAt(view, level, map, wholeMap(map), new Map([['o1', o as unknown as Json]]), at)).toBe(
        chair.id,
      );
    }
  });

  it('等結帳的客人（沒有訂單了）也點得到', () => {
    const { level, map } = of('2-4');
    const view = cameraFor('2-4', 667, 325);
    const [x, y] = level.stand![0]!;
    const at = project(view, worldX(map.grid.w, x), 0.9, worldZ(map.grid.h, y));
    const call = new Map<string, Json>([['n', { id: 3, seat: 0, stand: 0 }]]);
    expect(map.byId.get(guestAt(view, level, map, wholeMap(map), call, at)!)?.kind).toBe('serve');
  });

  it('泡泡蓋在機器上時，點機器還是點機器', () => {
    for (const kind of ['dispenser', 'stove', 'board', 'counter', 'plates'] as const) {
      expect(guestWins(kind), kind).toBe(false);
    }
    for (const kind of [undefined, 'chair', 'table', 'serve'] as const) expect(guestWins(kind)).toBe(true);
  });

  it('旁邊沒有客人的地方照舊是一般點擊', () => {
    const { level, map } = of('2-4');
    const view = cameraFor('2-4', 844, 390);
    const at = project(view, worldX(map.grid.w, 3), 0, worldZ(map.grid.h, 6));
    const o = order({ stand: 0 });
    expect(guestAt(view, level, map, wholeMap(map), new Map([['o1', o as unknown as Json]]), at)).toBeNull();
  });
});

describe('出餐口提示（問題 86）', () => {
  const { level, map } = of('2-4');
  const entities = new Map<string, Json>([['o1', order({ stand: 0 }) as unknown as Json]]);

  it('沒有外帶客人就不掛牌子', () => {
    expect(windowSigns(level, map, new Map(), undefined)).toEqual([]);
  });

  it('有外帶客人時每個出餐口都掛牌子，手上東西符合才叫你交這裡', () => {
    const serve = map.stations.filter((s) => s.kind === 'serve');
    expect(windowSigns(level, map, entities, undefined).map((s) => [s.station.id, s.ready])).toEqual(
      serve.map((s) => [s.id, false]),
    );
    expect(windowSigns(level, map, entities, holding('soy-milk')).every((s) => s.ready)).toBe(true);
    expect(windowSigns(level, map, entities, holding('black-tea')).some((s) => s.ready)).toBe(false);
  });

  it('送過的那一樣不再算', () => {
    expect(fits(holding('soy-milk'), order({ got: 1 }))).toBe(false);
    expect(fits(undefined, order({}))).toBe(false);
  });

  it('內用桌的單不掛外帶牌', () => {
    const chair = map.stations.find((s) => s.kind === 'chair')!;
    const dine = new Map<string, Json>([['o2', order({ at: chair.id }) as unknown as Json]]);
    expect(windowSigns(level, map, dine, holding('soy-milk'))).toEqual([]);
  });
});

describe('泡泡不蓋客人和窗口（問題 86 審查）', () => {
  for (const id of TAKEOUT)
    for (const [width, height] of SIZES)
      it(`${id} ${width}×${height} 全部站位和座位都有人`, () => {
        const { level, map } = of(id);
        const rect = shopScreen(id);
        const u = Math.min(1.8, Math.max(0.9, Math.min(width / 667, height / 375)));
        const safe = { top: 0, right: 0, bottom: 0, left: 0 };
        const sight: Sight = { level, map, view: cameraFor(id, width, height), u, safe, rect };
        const plan = planBubbles(sight);
        const sights = takeoutSights(sight);
        // 5 位客人加上出餐口和它的牌子
        expect(sights.length).toBeGreaterThanOrEqual(7);
        const chips = [...plan.orders].map(([at, b]) => ({ at, b, box: framed(b, BUBBLE.edge * u) }));
        for (const { at, box } of chips)
          expect(
            sights.reduce((sum, k) => sum + cover(box, k), 0),
            `${at} 的泡泡蓋到客人或窗口`,
          ).toBe(0);
        for (const [i, a] of chips.entries())
          for (const b of chips.slice(i + 1)) expect(cover(a.box, b.box), `${a.at}×${b.at}`).toBe(0);
        const takeout = chips.filter((c) => c.at.startsWith('stand'));
        expect(takeout).toHaveLength(5);
        for (const { b } of takeout) expect(b.w).toBeCloseTo(CHIP * u);
      });
});
