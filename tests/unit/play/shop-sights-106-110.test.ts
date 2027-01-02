import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import dolls from '../../../assets/glb/characters/dolls.json' with { type: 'json' };
import dining from '../../../assets/glb/dining/dining.json' with { type: 'json' };
import guests from '../../../assets/glb/guests/guests.json' with { type: 'json' };
import foods from '../../../assets/glb/ingredients/foods.json' with { type: 'json' };
import manifest from '../../../assets/glb/manifest.json' with { type: 'json' };
import { cameraSafe } from '../../../src/client/play/model/hold.ts';
import { standsIn } from '../../../src/client/play/model/seats.ts';
import { fitScreen, TILE, worldX, worldZ } from '../../../src/client/play/model/view.ts';
import { glbLoader, partsOf } from '../../../src/client/play/scene/assets.ts';
import { Cast, type DollBook } from '../../../src/client/play/scene/cast.ts';
import { type FoodBook, Kit, type Manifest, type Part } from '../../../src/client/play/scene/kit.ts';
import type { Shape } from '../../../src/client/play/scene/shape.ts';
import { type Book, type ShopPlan, type Sources, Theme } from '../../../src/client/play/scene/theme-model.ts';
import { levelById } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';
import type { ScreenRect } from '../../../src/shared/levels/types.ts';

const read = async (path: string): Promise<Part[]> => {
  const file = readFileSync(new URL(`../../../assets/glb/${path}`, import.meta.url));
  const data = file.buffer.slice(file.byteOffset, file.byteOffset + file.byteLength) as ArrayBuffer;
  return partsOf((await glbLoader().parseAsync(data, '')).scene);
};
const book = <T>(path: string): T =>
  JSON.parse(readFileSync(new URL(`../../../assets/glb/${path}`, import.meta.url), 'utf8')) as T;

async function themed(id: string) {
  const level = levelById(id)!;
  const map = parseLevel(level);
  const shop = book<Book & { shops: Record<string, ShopPlan> }>(`shops/${id}.json`);
  const [kitchen, items, chef, f, c, d, g, tables, parts] = await Promise.all(
    [
      'kitchen/kitchen-kit-lite.glb',
      'ingredients/items.glb',
      'guests/old-guests.glb',
      'ingredients/foods-lite.glb',
      'characters/dolls-lite.glb',
      'dining/dining-lite.glb',
      'guests/guests-lite.glb',
      'shops/tables-lite.glb',
      `shops/${id}-lite.glb`,
    ].map(read),
  );
  const tools = id.startsWith('4')
    ? { parts: await read('shops/tools.glb'), book: book('shops/tools.json') }
    : null;
  const kit = new Kit([
    kitchen!,
    items!,
    chef!,
    manifest as unknown as Manifest,
    { parts: f!, book: foods as unknown as FoodBook },
    new Cast({ parts: c!, book: dolls as unknown as DollBook }),
  ]);
  const theme = new Theme(kit, level.id, shop.shops[level.id]!, {
    shop: { parts: parts!, book: shop },
    dining: { parts: d!, book: dining },
    ...(tools ? { tools } : { tables: { parts: tables!, book: book('shops/tables.json') } }),
    guests: { parts: g!, book: guests },
  } as unknown as Sources);
  return { level, map, zones: theme.build(level, map).zones };
}

type Vec = [number, number, number];
/** 線段 from→to 有沒有穿過任何三角形（Möller–Trumbore） */
function blocked({ p, i }: Shape, from: Vec, to: Vec): boolean {
  const d: Vec = [to[0] - from[0], to[1] - from[1], to[2] - from[2]];
  for (let k = 0; k < i.length; k += 3) {
    const [a, b, c] = [i[k]! * 3, i[k + 1]! * 3, i[k + 2]! * 3];
    const e1: Vec = [p[b]! - p[a]!, p[b + 1]! - p[a + 1]!, p[b + 2]! - p[a + 2]!];
    const e2: Vec = [p[c]! - p[a]!, p[c + 1]! - p[a + 1]!, p[c + 2]! - p[a + 2]!];
    const q: Vec = [d[1] * e2[2] - d[2] * e2[1], d[2] * e2[0] - d[0] * e2[2], d[0] * e2[1] - d[1] * e2[0]];
    const det = e1[0] * q[0] + e1[1] * q[1] + e1[2] * q[2];
    if (Math.abs(det) < 1e-12) continue;
    const t: Vec = [from[0] - p[a]!, from[1] - p[a + 1]!, from[2] - p[a + 2]!];
    const u = (t[0] * q[0] + t[1] * q[1] + t[2] * q[2]) / det;
    if (u < 0 || u > 1) continue;
    const r: Vec = [t[1] * e1[2] - t[2] * e1[1], t[2] * e1[0] - t[0] * e1[2], t[0] * e1[1] - t[1] * e1[0]];
    const v = (d[0] * r[0] + d[1] * r[1] + d[2] * r[2]) / det;
    if (v < 0 || u + v > 1) continue;
    const along = (e2[0] * r[0] + e2[1] * r[1] + e2[2] * r[2]) / det;
    if (along > 0.001 && along < 0.999) return true;
  }
  return false;
}

const SIZES = [
  [667, 325, 0.9],
  [844, 390, 1.04],
] as const;

describe('爐子不被店裡的東西擋住（問題 106）', () => {
  it.each(['1-4', '1-5', '5-4'])(
    '%s',
    async (id) => {
      const { level, map, zones } = await themed(id);
      const { w, h } = map.grid;
      const rects: readonly ScreenRect[] = level.screens ?? [[0, 0, w, h]];
      const hidden: string[] = [];
      for (const [k, rect] of rects.entries()) {
        const zone = zones[zones.length > 1 ? k : 0]!;
        const [ox, oy, rw, rh] = rect;
        for (const [width, height, u] of SIZES) {
          const safe = cameraSafe(level, width, height, u, { top: 0, right: 0, bottom: 0, left: 0 });
          const { world } = fitScreen(width, height, u, safe, [w, h], rect, standsIn(level, rect), false);
          const eye: Vec = [world.eye.x, world.eye.y, world.eye.z];
          for (const s of map.stations) {
            if (s.kind !== 'stove' || s.x < ox || s.x >= ox + rw || s.y < oy || s.y >= oy + rh) continue;
            const [cx, cz] = [worldX(w, s.x), worldZ(h, s.y)];
            // 只看比爐面高、在鏡頭那一側、不是自己這一格的面
            const others = [zone.still, zone.walls].map((shape) => {
              const keep: number[] = [];
              for (let n = 0; n < shape.i.length; n += 3) {
                const tri = [shape.i[n]!, shape.i[n + 1]!, shape.i[n + 2]!];
                const own = tri.every(
                  (j) =>
                    Math.abs(shape.p[j * 3]! - cx) < TILE / 2 + 0.02 &&
                    Math.abs(shape.p[j * 3 + 2]! - cz) < TILE / 2 + 0.02,
                );
                const high = tri.some((j) => shape.p[j * 3 + 1]! > 0.5);
                const near = tri.some((j) => shape.p[j * 3 + 2]! > cz - 0.3);
                if (!own && high && near) keep.push(...tri);
              }
              return { ...shape, i: keep } as unknown as Shape;
            });
            // 爐面上 5×5 個點往鏡頭看
            let n = 0;
            for (let a = -2; a <= 2; a++)
              for (let b = -2; b <= 2; b++)
                if (others.some((o) => blocked(o, [cx + a * 0.13, 0.56, cz + b * 0.13], eye))) n++;
            if (n >= 5) hidden.push(`(${s.x},${s.y}) ${width}：${n * 4}%`);
          }
        }
      }
      expect(hidden).toEqual([]);
    },
    60_000,
  );
});

describe('2-5 的早餐攤和內外分隔（問題 107）', () => {
  /** 某個範圍（格子座標，左上角是格子邊）裡、高度在 low～high 的頂點數 */
  const inside = async () => {
    const { map, zones } = await themed('2-5');
    const { w, h } = map.grid;
    return (x0: number, x1: number, y0: number, y1: number, low: number, high: number) => {
      let n = 0;
      for (const { still } of zones)
        for (let k = 0; k < still.p.length; k += 3) {
          const x = still.p[k]! / TILE + w / 2;
          const y = still.p[k + 2]! / TILE + h / 2;
          if (x > x0 && x < x1 && y > y0 && y < y1 && still.p[k + 1]! > low && still.p[k + 1]! < high) n++;
        }
      return n;
    };
  };

  it('攤位下面有車身，菜架前半沒有東西蓋著，分隔格有矮牆', async () => {
    const count = await inside();
    // 車身：菜架（高 0.52）下面
    expect(count(11.02, 12.98, 3.05, 4, 0.15, 0.5)).toBeGreaterThan(50);
    // 菜架前半上方沒有棚子、板子
    expect(count(11.1, 12.9, 3.55, 4, 0.65, 1.8)).toBe(0);
    // (9,3)～(9,5) 走不到：要看得出是牆，不是地板
    for (const y of [3, 4, 5]) expect(count(9.05, 9.95, y, y + 1, 0.4, 1), `(9,${y})`).toBeGreaterThan(3);
  }, 60_000);
});

describe('2-3 機車上有騎士（問題 110）', () => {
  it('每一台停靠格上面都坐著人，比車高', async () => {
    const { map, zones } = await themed('2-3');
    const { w, h } = map.grid;
    const curbs = map.stations.filter((s) => s.kind === 'curb');
    expect(curbs).toHaveLength(2);
    for (const s of curbs) {
      // 機車最高的龍頭放大後約 0.73 公尺；更高的是騎士的頭
      const head = zones.some(({ still }) => {
        for (let k = 0; k < still.p.length; k += 3)
          if (
            Math.abs(still.p[k]! - worldX(w, s.x)) < TILE / 2 &&
            Math.abs(still.p[k + 2]! - worldZ(h, s.y)) < TILE / 2 &&
            still.p[k + 1]! > 0.85
          )
            return true;
        return false;
      });
      expect(head, s.id).toBe(true);
    }
  }, 60_000);
});
