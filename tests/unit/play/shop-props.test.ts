import { readdirSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { glbLoader, partsOf } from '../../../src/client/play/scene/assets.ts';
import type { Part } from '../../../src/client/play/scene/kit.ts';

/**
 * 店面模型裡的東西都不能互動：拿得到的食材箱是另外疊上去的工具模型（tools.glb）。
 * 所以店面模型裡不能有「木箱裝著食材色的東西」，玩家會去點卻拿不到（4-2 的番茄箱擺設）。
 */
const dir = new URL('../../../assets/glb/shops/', import.meta.url);
const shops = readdirSync(dir)
  .filter((f) => /^\d-\d\.json$/.test(f))
  .map((f) => f.slice(0, -5));

const read = async (name: string): Promise<Part[]> => {
  const file = readFileSync(new URL(name, dir));
  const data = file.buffer.slice(file.byteOffset, file.byteOffset + file.byteLength) as ArrayBuffer;
  return partsOf((await glbLoader().parseAsync(data, '')).scene);
};

/** 像食材的顏色：番茄、青菜、起司。瓶子（leafDark、crisp）是瓶箱，看得出不是食材 */
const FOOD = ['red', 'leaf', 'leafB', 'gold'];

interface Box {
  lo: [number, number, number];
  hi: [number, number, number];
}

/** 模型裡每個「敞口小木箱」的範圍，和裡面食材色的頂點數 */
function crates(part: Part, slots: readonly string[]): { at: string; food: number }[] {
  const slot = (v: number) => slots[Math.round((part.tag?.[v * 4 + 1] ?? 0) * 63)]!;
  const at = (v: number) => [part.p[v * 3]!, part.p[v * 3 + 1]!, part.p[v * 3 + 2]!] as const;
  const key = (v: number) =>
    at(v)
      .map((n) => n.toFixed(3))
      .join();
  // 相連的木頭三角形併成一塊
  const parent = new Map<string, string>();
  const find = (k: string): string => {
    let top = k;
    while (parent.get(top) !== top) top = parent.get(top)!;
    parent.set(k, top);
    return top;
  };
  const wood: number[] = [];
  for (let t = 0; t < part.i.length; t += 3) {
    const tri = [part.i[t]!, part.i[t + 1]!, part.i[t + 2]!];
    if (new Set(tri).size < 3 || !tri.every((v) => slot(v) === 'wood')) continue;
    const keys = tri.map(key);
    for (const k of keys) if (!parent.has(k)) parent.set(k, k);
    for (const k of keys.slice(1)) parent.set(find(k), find(keys[0]!));
    wood.push(...tri);
  }
  const boxes = new Map<string, Box>();
  for (const v of wood) {
    const root = find(key(v));
    const p = at(v);
    const box = boxes.get(root) ?? { lo: [...p], hi: [...p] };
    for (let k = 0; k < 3; k++) {
      box.lo[k] = Math.min(box.lo[k]!, p[k]!);
      box.hi[k] = Math.max(box.hi[k]!, p[k]!);
    }
    boxes.set(root, box);
  }
  const size = (b: Box, k: number) => b.hi[k]! - b.lo[k]!;
  return [...boxes.values()]
    .filter((b) => [0, 2].every((k) => size(b, k) > 0.15 && size(b, k) < 0.55))
    .filter((b) => size(b, 1) > 0.08 && size(b, 1) < 0.22)
    .map((b) => {
      // 往內縮一點，箱子旁邊的東西不算
      const inside = (v: number) => {
        const p = at(v);
        const inset = (k: number) =>
          p[k]! > b.lo[k]! + size(b, k) * 0.15 && p[k]! < b.hi[k]! - size(b, k) * 0.15;
        return inset(0) && inset(2) && p[1] > b.lo[1] + 0.03 && p[1] < b.hi[1] + 0.08;
      };
      const food = new Set([...part.i].filter((v) => FOOD.includes(slot(v)) && inside(v))).size;
      return { at: `${((b.lo[0] + b.hi[0]) / 2).toFixed(2)},${((b.lo[2] + b.hi[2]) / 2).toFixed(2)}`, food };
    });
}

/**
 * 還沒改的：4-6 也有同一個番茄箱零件（廚房那一區的凹角），另一處是兩區交界牆邊的紅色擺設。
 * 4-6 還鎖著，已回報在 PR #6；改掉後把這一行刪掉（清單不一致測試就會失敗，不會默默放過）。
 */
const PENDING: Record<string, string[]> = {
  '4-6': ['shop_4-6_a 4.49,0.16', 'shop_4-6_b 4.49,0.16', 'shop_4-6_b 1.48,5.11'],
};

describe('店面的擺設不能看起來像拿得到的食材箱', () => {
  it.each(shops)('%s', async (id) => {
    const { slots } = JSON.parse(readFileSync(new URL(`${id}.json`, dir), 'utf8')) as { slots: string[] };
    const parts = await read(`${id}-lite.glb`);
    expect(parts.length).toBeGreaterThan(0);
    const full = parts.flatMap((p) =>
      crates(p, slots)
        .filter((c) => c.food > 12)
        .map((c) => `${p.name} ${c.at}`),
    );
    expect(full).toEqual(PENDING[id] ?? []);
  });
});
