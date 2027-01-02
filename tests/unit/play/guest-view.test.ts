import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import dolls from '../../../assets/glb/characters/dolls.json' with { type: 'json' };
import dining from '../../../assets/glb/dining/dining.json' with { type: 'json' };
import guests from '../../../assets/glb/guests/guests.json' with { type: 'json' };
import foods from '../../../assets/glb/ingredients/foods.json' with { type: 'json' };
import manifest from '../../../assets/glb/manifest.json' with { type: 'json' };
import tools from '../../../assets/glb/shops/tools.json' with { type: 'json' };
import { hudBoxes } from '../../../src/client/play/model/bubbles.ts';
import { cameraSafe } from '../../../src/client/play/model/hold.ts';
import { standsIn, wholeMap } from '../../../src/client/play/model/seats.ts';
import {
  fitScreen,
  project,
  railHeight,
  SHOP_LEVELS,
  TILE,
  worldX,
  worldZ,
} from '../../../src/client/play/model/view.ts';
import { glbLoader, partsOf } from '../../../src/client/play/scene/assets.ts';
import { Cast, type DollBook } from '../../../src/client/play/scene/cast.ts';
import { type FoodBook, Kit, type Manifest, type Part } from '../../../src/client/play/scene/kit.ts';
import type { Shape } from '../../../src/client/play/scene/shape.ts';
import { type Book, type ShopPlan, type Sources, Theme } from '../../../src/client/play/scene/theme-model.ts';
import {
  guestPathToStand,
  guestWalkTicksForDistance,
  pathDistance,
} from '../../../src/shared/levels/guest-path.ts';
import { LEVELS } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';
import { isSoon } from '../../../src/shared/levels/release.ts';

/**
 * 問題 87、88：站在店外的客人，頭和上半身要整個看得到。
 * 用遊戲組出來的店面模型，從鏡頭往每個站位打視線：不能被牆、櫃檯、裝潢擋住，
 * 要在畫面內、在食譜欄上面、不被分數和時間牌蓋住。
 */
const read = async (path: string): Promise<Part[]> => {
  const file = readFileSync(new URL(`../../../assets/glb/${path}`, import.meta.url));
  const data = file.buffer.slice(file.byteOffset, file.byteOffset + file.byteLength) as ArrayBuffer;
  return partsOf((await glbLoader().parseAsync(data, '')).scene);
};
const json = (path: string) =>
  JSON.parse(readFileSync(new URL(`../../../assets/glb/${path}`, import.meta.url), 'utf8'));

/** 客人身上要看得到的點（公尺）：左右 ±0.17，從腰到頭頂 */
const BODY = [0.3, 0.46, 0.64, 0.82].flatMap((y) => [-0.17, 0, 0.17].map((x) => [x, y] as const));
const SCREENS = [
  { w: 667, h: 325, u: 0.9 },
  { w: 844, h: 390, u: 1.04 },
] as const;
const NONE = { top: 0, right: 0, bottom: 0, left: 0 };

type Vec = [number, number, number];
/** 線段 from→to 有沒有穿過任何三角形（Möller–Trumbore） */
function blocked(shapes: readonly Shape[], from: Vec, to: Vec): Vec | null {
  const d: Vec = [to[0] - from[0], to[1] - from[1], to[2] - from[2]];
  for (const s of shapes) {
    for (let k = 0; k < s.i.length; k += 3) {
      const [a, b, c] = [s.i[k]!, s.i[k + 1]!, s.i[k + 2]!];
      const p = s.p;
      const e1: Vec = [p[b * 3]! - p[a * 3]!, p[b * 3 + 1]! - p[a * 3 + 1]!, p[b * 3 + 2]! - p[a * 3 + 2]!];
      const e2: Vec = [p[c * 3]! - p[a * 3]!, p[c * 3 + 1]! - p[a * 3 + 1]!, p[c * 3 + 2]! - p[a * 3 + 2]!];
      const q: Vec = [d[1] * e2[2] - d[2] * e2[1], d[2] * e2[0] - d[0] * e2[2], d[0] * e2[1] - d[1] * e2[0]];
      const det = e1[0] * q[0] + e1[1] * q[1] + e1[2] * q[2];
      if (Math.abs(det) < 1e-12) continue;
      const t: Vec = [from[0] - p[a * 3]!, from[1] - p[a * 3 + 1]!, from[2] - p[a * 3 + 2]!];
      const u = (t[0] * q[0] + t[1] * q[1] + t[2] * q[2]) / det;
      if (u < 0 || u > 1) continue;
      const r: Vec = [t[1] * e1[2] - t[2] * e1[1], t[2] * e1[0] - t[0] * e1[2], t[0] * e1[1] - t[1] * e1[0]];
      const v = (d[0] * r[0] + d[1] * r[1] + d[2] * r[2]) / det;
      if (v < 0 || u + v > 1) continue;
      const along = (e2[0] * r[0] + e2[1] * r[1] + e2[2] * r[2]) / det;
      if (along > 0.001 && along < 0.999)
        return [from[0] + d[0] * along, from[1] + d[1] * along, from[2] + d[2] * along];
    }
  }
  return null;
}

const [kitchen, items, oldGuests, shared, cast, hall, crowd, kitchenTools, tables] = await Promise.all(
  [
    'kitchen/kitchen-kit-lite.glb',
    'ingredients/items.glb',
    'guests/old-guests.glb',
    'ingredients/foods-lite.glb',
    'characters/dolls-lite.glb',
    'dining/dining-lite.glb',
    'guests/guests-lite.glb',
    'shops/tools.glb',
    'shops/tables-lite.glb',
  ].map(read),
);
const kit = new Kit([
  kitchen!,
  items!,
  oldGuests!,
  manifest as unknown as Manifest,
  { parts: shared!, book: foods as unknown as FoodBook },
  new Cast({ parts: cast!, book: dolls as unknown as DollBook }),
]);

/** 這一關遊戲裡組出來的店面（和 theme.ts 用一樣的材料） */
async function shopOf(id: string) {
  const level = LEVELS.find((l) => l.id === id)!;
  const raw = json(`shops/${id}.json`) as Book & { shops: Record<string, ShopPlan> };
  const plan = raw.shops[id]!;
  const sources = {
    shop: { parts: await read(`shops/${id}-lite.glb`), book: raw },
    dining: { parts: hall!, book: dining },
    guests: { parts: crowd!, book: guests },
    ...(plan.zones
      ? { tables: { parts: tables!, book: json('shops/tables.json') } }
      : { tools: { parts: kitchenTools!, book: tools } }),
  } as unknown as Sources;
  return { plan, model: new Theme(kit, id, plan, sources).build(level, parseLevel(level)) };
}

/** 有站位又有新店面的關卡。3-1～3-5 還鎖著、沒有店面模型，不在這裡 */
const STANDS = LEVELS.filter((l) => (l.stand?.length ?? 0) > 0 && SHOP_LEVELS.has(l.id));

/**
 * 量到還被店面模型擋住、這次沒有改的站位（畫面座標的站位序號）。修好的人把那一行拿掉。
 * 這裡只放過「被模型擋住」，出畫面、被食譜欄或牌子蓋住一樣會失敗
 */
const WAITING: Readonly<Record<string, readonly number[]>> = {
  // 4-4 站位 4 腰部左側被一個約半公尺高的東西擋住 3/12 點，問題 87 之前就這樣
  '4-4': [4],
};

describe('站在店外的客人看得到（問題 87、88）', () => {
  it('沒有店面模型的站位關卡只有還沒開放的 3-x', () => {
    const skipped = LEVELS.filter((l) => (l.stand?.length ?? 0) > 0 && !SHOP_LEVELS.has(l.id));
    expect(skipped.filter((l) => !isSoon(l.id)).map((l) => l.id)).toEqual([]);
  });

  it.each(STANDS.map((l) => [l.id, l] as const))('%s 每個站位的頭和上半身', async (id, level) => {
    const map = parseLevel(level);
    const { w, h } = map.grid;
    const { plan, model } = await shopOf(id);
    const problems: string[] = [];
    let seen = 0;
    for (const rect of level.screens ?? [wholeMap(map)]) {
      const stands = standsIn(level, rect);
      if (stands.length === 0) continue;
      // 分區的店：畫面 k 用 zones[k]（theme.build 已照 screens 排好）
      const zone = model.zones[plan.zones ? (level.screens ?? []).indexOf(rect) : 0]!;
      const solid = [zone.walls, zone.still];
      for (const { w: width, h: height, u } of SCREENS) {
        const { world } = fitScreen(
          width,
          height,
          u,
          cameraSafe(level, width, height, u, NONE),
          [w, h],
          rect,
          stands,
          SHOP_LEVELS.has(id),
        );
        const eye: Vec = [world.eye.x, world.eye.y, world.eye.z];
        const huds = hudBoxes(width, u, NONE);
        for (const { k, x, y } of stands) {
          seen++;
          const [gx, gz] = [worldX(w, x + rect[0]), worldZ(h, y + rect[1])];
          const bad: Record<string, string[]> = {};
          const note = (why: string, detail: string) => {
            bad[why] ??= [];
            bad[why].push(detail);
          };
          for (const [dx, up] of BODY) {
            const at: Vec = [gx + dx, up, gz];
            const p = project(world, ...at);
            if (p.x < 0 || p.x > width || p.y < 0 || p.y > height - railHeight(u))
              note('出畫面或被食譜欄蓋住', `${up}/${dx} 在畫面 ${p.x.toFixed(0)},${p.y.toFixed(0)}`);
            if (huds.some((b) => p.x > b.x && p.x < b.x + b.w && p.y > b.y && p.y < b.y + b.h))
              note('被畫面上的牌子蓋住', `${up}/${dx}`);
            const hit = blocked(solid, eye, at);
            if (hit) note('被模型擋住', `${up}/${dx} 擋點 ${hit.map((v) => v.toFixed(2)).join(',')}`);
          }
          if (WAITING[id]?.includes(k)) delete bad['被模型擋住'];
          for (const [why, list] of Object.entries(bad))
            problems.push(
              `${width}×${height} 站位 ${k} (${x},${y}) ${why} ${list.length}/${BODY.length} 點（高/偏 ${list[0]}；${list.at(-1)}）`,
            );
        }
      }
    }
    expect(seen).toBeGreaterThan(0);
    expect(problems).toEqual([]);
  });
});

describe('2-3 騎樓和門完整（問題 93）', () => {
  /** 模型裡有沒有頂點落在這一塊（col、row 是地圖格，y 是公尺） */
  const has = (
    shape: Shape,
    [w, h]: readonly [number, number],
    cols: readonly [number, number],
    rows: readonly [number, number],
    y: readonly [number, number],
  ) => {
    for (const v of shape.i) {
      const col = shape.p[v * 3]! / TILE + (w - 1) / 2;
      const row = shape.p[v * 3 + 2]! / TILE + (h - 1) / 2;
      const up = shape.p[v * 3 + 1]!;
      if (col >= cols[0] && col <= cols[1] && row >= rows[0] && row <= rows[1] && up >= y[0] && up <= y[1])
        return true;
    }
    return false;
  };

  it('門和騎樓柱子整個留著，客人站的那頭沒有盆栽', async () => {
    const level = LEVELS.find((l) => l.id === '2-3')!;
    const { w, h } = parseLevel(level).grid;
    const { model } = await shopOf('2-3');
    const [zone] = model.zones;
    const grid = [w, h] as const;
    // 門：左右門框和門楣
    expect(has(zone!.walls, grid, [7.7, 7.9], [-0.8, -0.35], [1.1, 1.5])).toBe(true);
    expect(has(zone!.walls, grid, [9.1, 9.3], [-0.8, -0.35], [1.1, 1.5])).toBe(true);
    // 騎樓柱子：柱腳到柱身
    expect(has(zone!.walls, grid, [0.45, 0.9], [-0.45, 0], [0.04, 0.66])).toBe(true);
    expect(has(zone!.walls, grid, [0.45, 0.9], [-0.45, 0], [1.6, 1.8])).toBe(true);
    // 盆栽：一點都不剩
    expect(has(zone!.still, grid, [0.25, 1.15], [-1.4, -0.55], [0.08, 0.8])).toBe(false);
  });
});

describe('外帶窗口是牆上的一扇窗（問題 100）', () => {
  // 2-1、2-5 的出餐口在鏡頭這一側，前面沒有牆
  it.each(['2-2', '2-3', '2-4', '2-6'])('%s：2 到 3 格寬，兩邊、上面、下面都有牆', async (id) => {
    const level = LEVELS.find((l) => l.id === id)!;
    const map = parseLevel(level);
    const { w, h } = map.grid;
    const serve = map.stations.filter((s) => s.kind === 'serve');
    const side = serve.every((s) => s.x === 0);
    const { model } = await shopOf(id);
    const zone =
      model.zones[
        Math.max(
          0,
          (level.screens ?? []).findIndex(([, y, , d]) => serve[0]!.y >= y && serve[0]!.y < y + d),
        )
      ]!;
    /** 沿牆第 at 格、離地 up 公尺的地方，從店內往外看是不是實心的 */
    const solid = (at: number, up: number) => {
      const [x, z] = side ? [-0.35, at] : [at, -0.35];
      const [ox, oz] = side ? [-0.95, at] : [at, -0.95];
      return (
        blocked(
          [zone.walls, zone.still],
          [worldX(w, x), up, worldZ(h, z)],
          [worldX(w, ox), up, worldZ(h, oz)],
        ) !== null
      );
    };
    const spots = serve.map((s) => (side ? s.y : s.x));
    const STEP = 0.05;
    const edge = (from: number, way: 1 | -1) => {
      let at = from;
      while (!solid(at + way * STEP, 1) && Math.abs(at - from) < 8) at += way * STEP;
      return at;
    };
    const [lo, hi] = [edge(Math.min(...spots), -1), edge(Math.max(...spots), 1)];
    expect(hi - lo, '窗寬（格）').toBeGreaterThan(2);
    expect(hi - lo, '窗寬（格）').toBeLessThanOrEqual(3.1);
    for (let at = lo; at <= hi; at += STEP * 4) {
      expect(solid(at, 0.25), `窗台 ${at.toFixed(2)}`).toBe(true);
      expect(solid(at, 1), `窗口 ${at.toFixed(2)}`).toBe(false);
      expect(solid(at, 1.95), `窗頂 ${at.toFixed(2)}`).toBe(true);
    }
    for (const at of [lo - 0.1, lo - 0.3, hi + 0.1, hi + 0.3])
      for (const up of [0.25, 1, 1.95])
        expect(solid(at, up), `旁邊的牆 ${at.toFixed(2)} 高 ${up}`).toBe(true);
  });

  it.each([
    ['2-2', [11, 4, 19, 25, 1]],
    ['2-3', [30, 20, 38, 14, 45]],
    ['2-4', [16, 9, 24, 2, 31]],
    ['2-6', [16, 13, 9, 5, 20]],
  ])('%s：站位往窗口靠，客人走到各站位的時間和改之前一樣', (id, ticks) => {
    const { lane, stand, standFrom } = LEVELS.find((l) => l.id === id)!;
    const walk = stand!.map((at, k) => pathDistance(guestPathToStand(lane!, at, standFrom![k])));
    expect(walk.map(guestWalkTicksForDistance)).toEqual(ticks);
  });

  /** 看起來空、但不能開的格子：開了角色會穿牆或被牆擋住（shop-walls.test.ts 會抓） */
  const KEEP: Readonly<Record<string, readonly string[]>> = {
    '1-5': ['10,0'], // 人被牆擋住
    '2-3': ['3,1', '3,3', '3,4'], // 靠騎樓那側是牆
    '2-5': ['13,7', '16,1', '16,2', '16,6'], // 和 (12,7) 之間有東西、右邊外牆
    '5-2': ['1,7', '2,7'], // 前緣矮欄杆外面
    '5-3': ['11,7'], // 前緣矮欄杆外面
    '5-5': ['8,0', '0,3'], // 後牆柱子、弧形外牆穿過這格
  };

  it.each([...SHOP_LEVELS])('%s：旁邊走得到的空地板，地圖上都走得到（問題 108）', async (id) => {
    const level = LEVELS.find((l) => l.id === id)!;
    const map = parseLevel(level);
    const { w, h } = map.grid;
    const { plan, model } = await shopOf(id);
    const screens = level.screens ?? [wholeMap(map)];
    const inside = ([x, y, sw, sh]: readonly number[], cx: number, cy: number) =>
      cx >= x! && cx < x! + sw! && cy >= y! && cy < y! + sh!;
    const near = [-0.15, 0, 0.15];
    const bare = level.map.flatMap((row, y) =>
      [...row].flatMap((cell, x) => {
        // 兩個畫面共用的那一排是兩區之間的隔牆，不能開
        const zones = screens.flatMap((rect, k) => (inside(rect, x, y) ? [k] : []));
        if (cell !== '#' || zones.length !== 1) return [];
        const { walls, still } = model.zones[plan.zones ? zones[0]! : 0]!;
        const at = (cx: number, cy: number, up: number): Vec => [worldX(w, cx), up, worldZ(h, cy)];
        const open = [
          [x + 1, y],
          [x - 1, y],
          [x, y + 1],
          [x, y - 1],
        ].some(
          ([nx, ny]) =>
            nx! >= 0 &&
            nx! < w &&
            ny! >= 0 &&
            ny! < h &&
            map.grid.walk[ny! * w + nx!] === 1 &&
            !blocked([walls, still], at(nx!, ny!, 0.3), at(x, y, 0.3)),
        );
        if (!open) return [];
        const hit = near.some((dx) =>
          near.some((dz) => {
            const [px, pz] = [worldX(w, x) + dx, worldZ(h, y) + dz];
            return blocked([walls, still], [px, 1, pz], [px, 0.05, pz]);
          }),
        );
        return hit ? [] : [`${x},${y}`];
      }),
    );
    expect(bare.filter((c) => !KEEP[id]?.includes(c))).toEqual([]);
  });
});
