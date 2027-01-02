/**
 * 問題 77、78：照遊戲鏡頭打視線，12 間店的每個可走格，牆不能擋住角色的頭和工作檯；
 * 相鄰兩個可走格中間不能有東西（走過去會穿牆）。用的是和遊戲同一套 Theme.build。
 */
import { readFileSync } from 'node:fs';
import { beforeAll, describe, expect, it } from 'vitest';
import dolls from '../../../assets/glb/characters/dolls.json' with { type: 'json' };
import dining from '../../../assets/glb/dining/dining.json' with { type: 'json' };
import guests from '../../../assets/glb/guests/guests.json' with { type: 'json' };
import foods from '../../../assets/glb/ingredients/foods.json' with { type: 'json' };
import manifest from '../../../assets/glb/manifest.json' with { type: 'json' };
import tables from '../../../assets/glb/shops/tables.json' with { type: 'json' };
import tools from '../../../assets/glb/shops/tools.json' with { type: 'json' };
import { cameraSafe } from '../../../src/client/play/model/hold.ts';
import { createScreenLayout } from '../../../src/client/play/model/screens.ts';
import { standsIn, wholeMap } from '../../../src/client/play/model/seats.ts';
import { fitScreen, SHOP_LEVELS, worldX, worldZ } from '../../../src/client/play/model/view.ts';
import { glbLoader, partsOf } from '../../../src/client/play/scene/assets.ts';
import { Cast } from '../../../src/client/play/scene/cast.ts';
import { type FoodBook, Kit, type Manifest, type Part } from '../../../src/client/play/scene/kit.ts';
import type { Shape } from '../../../src/client/play/scene/shape.ts';
import {
  type ShopModel,
  type ShopPlan,
  type Sources,
  Theme,
  withShopPropRepairs,
} from '../../../src/client/play/scene/theme-model.ts';
import { levelById } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';
import { Terrain } from '../../../src/shared/levels/terrain.ts';

const IDS = ['1-1', '1-2', '1-3', '1-4', '1-5', '1-6', '2-1', '2-2', '2-3', '2-4', '2-5', '2-6'];
/** 雙層店用大桌模型，其他用共用廚具（和 theme.ts 一樣） */
const BIG_TABLES = new Set(['1-5', '1-6', '2-6']);
const SIZES = [
  [667, 325],
  [844, 390],
] as const;

const read = async (path: string): Promise<Part[]> => {
  const file = readFileSync(new URL(`../../../assets/glb/${path}`, import.meta.url));
  const data = file.buffer.slice(file.byteOffset, file.byteOffset + file.byteLength) as ArrayBuffer;
  return partsOf((await glbLoader().parseAsync(data, '')).scene);
};

type V = readonly [number, number, number];
type Tri = { a: V; b: V; c: V; min: V; max: V };

function trianglesOf(shape: Shape): Tri[] {
  const at = (k: number): V => {
    const v = shape.i[k]! * 3;
    return [shape.p[v]!, shape.p[v + 1]!, shape.p[v + 2]!];
  };
  // 所有視線都在 0.25 公尺以上：地板和貼地的東西不用算
  const tris = Array.from({ length: shape.i.length / 3 }, (_, k) => {
    const [a, b, c] = [at(k * 3), at(k * 3 + 1), at(k * 3 + 2)];
    const edge = (pick: (...n: number[]) => number): V => [
      pick(a[0], b[0], c[0]),
      pick(a[1], b[1], c[1]),
      pick(a[2], b[2], c[2]),
    ];
    return { a, b, c, min: edge(Math.min), max: edge(Math.max) };
  });
  return tris.filter((t) => t.max[1] > 0.25);
}

/** 照地面位置分格，一條視線只查它經過那幾格裡的三角形 */
const BUCKET = 0.75;
type Grid2 = Map<string, Tri[]>;
function cellsOf(min: V, max: V): string[] {
  const out: string[] = [];
  for (let x = Math.floor(min[0] / BUCKET); x <= Math.floor(max[0] / BUCKET); x++)
    for (let z = Math.floor(min[2] / BUCKET); z <= Math.floor(max[2] / BUCKET); z++) out.push(`${x},${z}`);
  return out;
}
function indexed(tris: readonly Tri[]): Grid2 {
  const grid: Grid2 = new Map();
  for (const t of tris)
    for (const key of cellsOf(t.min, t.max)) {
      const list = grid.get(key);
      if (list) list.push(t);
      else grid.set(key, [t]);
    }
  return grid;
}

/** 往鏡頭看的視線只要算到比牆還高的地方就好，不用一路算到鏡頭 */
function toward(eye: V, p: V): V {
  const t = (3.2 - p[1]) / (eye[1] - p[1]);
  return [p[0] + (eye[0] - p[0]) * t, 3.2, p[2] + (eye[2] - p[2]) * t];
}

/** 線段 from→to 中途有沒有撞到任何三角形 */
function blocked(from: V, to: V, index: Grid2): boolean {
  const d: V = [to[0] - from[0], to[1] - from[1], to[2] - from[2]];
  const lo = [0, 1, 2].map((k) => Math.min(from[k]!, to[k]!));
  const hi = [0, 1, 2].map((k) => Math.max(from[k]!, to[k]!));
  const hits = (t: Tri): boolean => {
    for (let k = 0; k < 3; k++) if (t.min[k]! > hi[k]! || t.max[k]! < lo[k]!) return false;
    const e1: V = [t.b[0] - t.a[0], t.b[1] - t.a[1], t.b[2] - t.a[2]];
    const e2: V = [t.c[0] - t.a[0], t.c[1] - t.a[1], t.c[2] - t.a[2]];
    const h: V = [d[1] * e2[2] - d[2] * e2[1], d[2] * e2[0] - d[0] * e2[2], d[0] * e2[1] - d[1] * e2[0]];
    const det = e1[0] * h[0] + e1[1] * h[1] + e1[2] * h[2];
    if (Math.abs(det) < 1e-12) return false;
    const s: V = [from[0] - t.a[0], from[1] - t.a[1], from[2] - t.a[2]];
    const u = (s[0] * h[0] + s[1] * h[1] + s[2] * h[2]) / det;
    if (u < 0 || u > 1) return false;
    const q: V = [s[1] * e1[2] - s[2] * e1[1], s[2] * e1[0] - s[0] * e1[2], s[0] * e1[1] - s[1] * e1[0]];
    const v = (d[0] * q[0] + d[1] * q[1] + d[2] * q[2]) / det;
    if (v < 0 || u + v > 1) return false;
    const along = (e2[0] * q[0] + e2[1] * q[1] + e2[2] * q[2]) / det;
    return along > 0.02 && along < 0.985;
  };
  return cellsOf(lo as unknown as V, hi as unknown as V).some((key) => index.get(key)?.some(hits));
}

let kit: Kit;
let shared: Part[][];
beforeAll(async () => {
  const [kitchen, items, oldGuests, f, c] = await Promise.all(
    [
      'kitchen/kitchen-kit-lite.glb',
      'ingredients/items.glb',
      'guests/old-guests.glb',
      'ingredients/foods-lite.glb',
      'characters/dolls-lite.glb',
    ].map(read),
  );
  kit = new Kit([
    kitchen!,
    items!,
    oldGuests!,
    manifest as unknown as Manifest,
    { parts: f!, book: foods as unknown as FoodBook },
    new Cast({ parts: c!, book: dolls as never }),
  ]);
  shared = await Promise.all(
    ['dining/dining-lite.glb', 'guests/guests-lite.glb', 'shops/tools.glb', 'shops/tables-lite.glb'].map(
      read,
    ),
  );
});

async function shopOf(id: string): Promise<ShopModel> {
  const book = JSON.parse(
    readFileSync(new URL(`../../../assets/glb/shops/${id}.json`, import.meta.url), 'utf8'),
  );
  const parts = withShopPropRepairs(id, await read(`shops/${id}-lite.glb`), book);
  const level = levelById(id)!;
  const theme = new Theme(
    kit,
    id,
    book.shops[id] as ShopPlan,
    {
      shop: { parts, book },
      ...(BIG_TABLES.has(id)
        ? { tables: { parts: shared[3]!, book: tables } }
        : { tools: { parts: shared[2]!, book: tools } }),
      dining: { parts: shared[0]!, book: dining },
      guests: { parts: shared[1]!, book: guests },
    } as unknown as Sources,
  );
  return theme.build(level, parseLevel(level));
}

describe('牆不擋人、不穿牆（問題 77、78）', () => {
  for (const id of IDS) {
    it(`${id}`, async () => {
      const shop = await shopOf(id);
      const level = levelById(id)!;
      const { map } = new Terrain(level);
      const { grid } = map;
      const layout = createScreenLayout(level, map);
      const hidden: string[] = [];
      const through: string[] = [];
      for (const [zi, rect] of (layout.split ? layout.screens : [wholeMap(map)]).entries()) {
        const zone = shop.zones[zi] ?? shop.zones[0]!;
        const wallTris = trianglesOf(zone.walls);
        const walls = indexed(wallTris);
        const all = indexed([...wallTris, ...trianglesOf(zone.still)]);
        const [ox, oy, rw, rh] = rect;
        const here = (x: number, y: number) => x >= ox && x < ox + rw && y >= oy && y < oy + rh;
        const walk = (x: number, y: number) => x < grid.w && y < grid.h && grid.walk[y * grid.w + x] === 1;
        const cells: [number, number][] = [];
        for (let y = oy; y < oy + rh; y++)
          for (let x = ox; x < ox + rw; x++) if (walk(x, y)) cells.push([x, y]);

        for (const [x, y] of cells)
          for (const [ax, ay] of [
            [1, 0],
            [0, 1],
          ] as const) {
            if (!here(x + ax, y + ay) || !walk(x + ax, y + ay)) continue;
            // 樓梯（X）是一階一階的模型，人只是走上去經過，不算穿牆
            if (level.map[y]![x] === 'X' || level.map[y + ay]![x + ax] === 'X') continue;
            const cx = worldX(grid.w, x + ax / 2);
            const cz = worldZ(grid.h, y + ay / 2);
            const hit = [0.3, 0.5, 0.7, 0.85].some((py) =>
              [-0.1, 0, 0.1].some((off) => {
                const a: V = [cx - ax * 0.37 + ay * off, py, cz - ay * 0.37 + ax * off];
                const b: V = [cx + ax * 0.37 + ay * off, py, cz + ay * 0.37 + ax * off];
                return blocked(a, b, all) || blocked(b, a, all);
              }),
            );
            if (hit) through.push(`(${x},${y})-(${x + ax},${y + ay})`);
          }

        for (const [width, height] of SIZES) {
          const u = Math.min(1.8, Math.max(0.9, Math.min(width / 667, height / 375)));
          const safe = cameraSafe(level, width, height, u, { top: 0, right: 0, bottom: 0, left: 0 });
          const { world } = fitScreen(
            width,
            height,
            u,
            safe,
            [grid.w, grid.h],
            rect,
            standsIn(level, rect),
            SHOP_LEVELS.has(id),
          );
          const eye: V = [world.eye.x, world.eye.y, world.eye.z];
          // 角色的頭：左中右 × 兩個高度，最多只准擋一點
          for (const [x, y] of cells) {
            let n = 0;
            for (const py of [0.7, 0.92])
              for (const dx of [-0.17, 0, 0.17])
                if (
                  blocked(
                    toward(eye, [worldX(grid.w, x) + dx, py, worldZ(grid.h, y)]),
                    [worldX(grid.w, x) + dx, py, worldZ(grid.h, y)],
                    walls,
                  )
                )
                  n++;
            if (n > 1) hidden.push(`${width} 角色(${x},${y}) ${n}/6`);
          }
          // 工作檯和椅子：上面九個點，被牆蓋掉的不能過半
          for (const s of map.stations) {
            if (!here(s.x, s.y)) continue;
            const py = s.kind === 'chair' ? 0.8 : 0.6;
            let n = 0;
            for (const dx of [-0.2, 0, 0.2])
              for (const dz of [-0.2, 0, 0.2])
                if (
                  blocked(
                    toward(eye, [worldX(grid.w, s.x) + dx, py, worldZ(grid.h, s.y) + dz]),
                    [worldX(grid.w, s.x) + dx, py, worldZ(grid.h, s.y) + dz],
                    walls,
                  )
                )
                  n++;
            if (n > 4) hidden.push(`${width} ${s.kind}(${s.x},${s.y}) ${n}/9`);
          }
        }
      }
      expect(hidden).toEqual([]);
      expect(through).toEqual([]);
    }, 60_000);
  }
});

// 問題 97：窗子開到「壓矮」的那條線上時，一側的牆被壓掉，窗框像浮在外面
it('1-2 左牆的窗整扇在高牆上，兩側都還有牆', async () => {
  const zone = (await shopOf('1-2')).zones[0]!;
  const { w, h } = parseLevel(levelById('1-2')!).grid;
  const panes = trianglesOf(zone.glass).filter((t) => t.max[0] < worldX(w, -0.3) && t.max[1] > 0.6);
  expect(panes.length).toBeGreaterThan(0);
  const walls = indexed(trianglesOf(zone.walls));
  const beside = (worldZ(h, 1) - worldZ(h, 0)) * 0.25;
  for (const z of [
    Math.min(...panes.map((t) => t.min[2])) - beside,
    Math.max(...panes.map((t) => t.max[2])) + beside,
  ])
    expect(blocked([worldX(w, 0.5), 1.2, z], [worldX(w, -1.5), 1.2, z], walls), `z=${z}`).toBe(true);
});
