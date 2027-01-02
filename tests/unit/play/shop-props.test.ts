import { readdirSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { worldX, worldZ } from '../../../src/client/play/model/view.ts';
import { glbLoader, partsOf } from '../../../src/client/play/scene/assets.ts';
import type { Part } from '../../../src/client/play/scene/kit.ts';
import { type Book, withShopPropRepairs } from '../../../src/client/play/scene/theme-model.ts';
import { levelById } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';

/**
 * 店面模型裡的東西都不能互動：拿得到的食材箱是另外疊上去的工具模型（tools.glb）。
 * 所以店面模型裡不能有「木箱裝著食材色的東西」，玩家會去點卻拿不到（4-2 的番茄箱擺設）。
 */
const dir = new URL('../../../assets/glb/shops/', import.meta.url);
const shops = readdirSync(dir)
  .filter((f) => /^\d-\d\.json$/.test(f))
  .map((f) => f.slice(0, -5));

// 測的是玩家實際看到的模型：和 theme.ts 同一條載入修正（窯底／食材箱／飲料機，見 theme-model），斷言不放寬。
// Antigravity 重建 GLB 還原後，修正自動失效，這些斷言照樣要過。
const read = async (id: string): Promise<Part[]> => {
  const file = readFileSync(new URL(`${id}-lite.glb`, dir));
  const data = file.buffer.slice(file.byteOffset, file.byteOffset + file.byteLength) as ArrayBuffer;
  const book = JSON.parse(readFileSync(new URL(`${id}.json`, dir), 'utf8')) as Book;
  return withShopPropRepairs(id, partsOf((await glbLoader().parseAsync(data, '')).scene), book);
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

describe('店面的擺設不能看起來像拿得到的食材箱', () => {
  it.each(shops)('%s', async (id) => {
    const { slots } = JSON.parse(readFileSync(new URL(`${id}.json`, dir), 'utf8')) as { slots: string[] };
    const parts = await read(id);
    expect(parts.length).toBeGreaterThan(0);
    const full = parts.flatMap((p) =>
      crates(p, slots)
        .filter((c) => c.food > 12)
        .map((c) => `${p.name} ${c.at}`),
    );
    expect(full).toEqual([]);
  });
});

/**
 * 4-4 右側的裝飾披薩盒（高架、右牆層板）不能和拿得到盒子的那一格長得一樣：素牛皮紙色加綁繩，沒有紅色圖案。
 * 範圍是模型的世界座標 [x, y, z]。
 */
const DECOR_BOXES: [string, [number, number][]][] = [
  [
    '高架',
    [
      [4.4, 4.81],
      [0.06, 1.07],
      [-1.39, -0.98],
    ],
  ],
  [
    '右牆層板',
    [
      [4.64, 4.93],
      [1.13, 1.31],
      [1.57, 2.19],
    ],
  ],
];

describe('4-4 裝飾披薩盒是素的', () => {
  it.each(DECOR_BOXES)('%s', async (_, range) => {
    const { slots } = JSON.parse(readFileSync(new URL('4-4.json', dir), 'utf8')) as { slots: string[] };
    const used = new Set<string>();
    for (const part of await read('4-4'))
      for (const v of new Set(part.i))
        if (range.every(([lo, hi], k) => part.p[v * 3 + k]! >= lo && part.p[v * 3 + k]! <= hi))
          used.add(slots[Math.round((part.tag?.[v * 4 + 1] ?? 0) * 63)]!);
    expect(used).toContain('woodPale');
    expect(used).toContain('woodDark');
    expect([...used].filter((s) => s === 'red' || s === 'trim')).toEqual([]);
  });
});

/** 模型裡有用到（沒被壓成一點）的三角形：每個頂點的位置和顏色名稱 */
async function faces(id: string): Promise<{ p: number[][]; slot: string[] }[]> {
  const { slots } = JSON.parse(readFileSync(new URL(`${id}.json`, dir), 'utf8')) as { slots: string[] };
  const out: { p: number[][]; slot: string[] }[] = [];
  for (const part of await read(id))
    for (let t = 0; t < part.i.length; t += 3) {
      const tri = [part.i[t]!, part.i[t + 1]!, part.i[t + 2]!];
      if (new Set(tri).size < 3) continue;
      out.push({
        p: tri.map((v) => [part.p[v * 3]!, part.p[v * 3 + 1]!, part.p[v * 3 + 2]!]),
        slot: tri.map((v) => slots[Math.round((part.tag?.[v * 4 + 1] ?? 0) * 63)]!),
      });
    }
  return out;
}

describe('4-4 拿盒子的兩格', () => {
  // 盤架和盒子由遊戲畫，數量跟著遊戲走；店面模型再放一個就疊成兩層
  it.each([-4.5, 4.5])('x=%s 那一格的檯面上，店面模型沒有東西', async (x) => {
    const on = (await faces('4-4')).filter((f) =>
      f.p.every(
        ([px, py, pz]) =>
          Math.abs(px! - x) < 0.27 && Math.abs(pz! - 1.875) < 0.27 && py! > 0.521 && py! < 0.9,
      ),
    );
    expect(on).toEqual([]);
  });
});

// 淺色圓片看起來像窯裡已經有一片生餅（問題 34）
describe('披薩館每座空窯的窯底是深色', () => {
  it.each(['4-1', '4-2', '4-3', '4-4', '4-5', '4-6'])('%s', async (id) => {
    const map = parseLevel(levelById(id)!);
    const kilns = map.stations.filter((k) => k.kind === 'stove' && k.item === 'bake');
    expect(kilns.length).toBeGreaterThan(1);
    const all = await faces(id);
    for (const k of kilns) {
      const [cx, cz] = [worldX(map.grid.w, k.x), worldZ(map.grid.h, k.y)];
      const floor = all.filter((f) =>
        f.p.every(
          ([x, y, z]) => Math.abs(x! - cx) < 0.26 && Math.abs(z! - cz) < 0.26 && y! > 0.5215 && y! < 0.527,
        ),
      );
      // ember 是窯底外圈的炭火光
      const seen = floor.flatMap((f) => f.slot).filter((s) => s !== 'ember');
      expect(new Set(seen), `${id} ${k.x},${k.y}`).toEqual(new Set(['kick']));
    }
  });
});

describe('飲料機看得出是飲料機：和 4-4 同一台，出水口朝鏡頭（問題 36）', () => {
  /** 某一格檯面上的零件，紅色在 4-3 叫 cola。back：往後牆那邊收多少（4-2 的牆上層板在機器後面） */
  const machine = async (id: string, cx: number, cz: number, back = 0.36) =>
    (await faces(id))
      .filter((f) =>
        f.p.every(
          (p) =>
            Math.abs(p[0]! - cx) < 0.33 &&
            p[2]! > cz - back &&
            p[2]! < cz + 0.36 &&
            p[1]! > 0.515 &&
            p[1]! < 1.05,
        ),
      )
      .map((f) => ({ p: f.p, slot: f.slot[0] === 'cola' ? 'red' : f.slot[0]! }));
  const bySlot = (part: { slot: string }[]) =>
    Object.fromEntries(
      ['red', 'trim', 'metal', 'woodDark'].map((s) => [s, part.filter((f) => f.slot === s).length]),
    );
  const mid = (part: { p: number[][] }[], axis: number) =>
    part.flatMap((f) => f.p.map((p) => p[axis]!)).reduce((a, b) => a + b, 0) / (part.length * 3);

  it.each([
    ['4-2', -3, -3],
    ['4-3', 0, 3],
  ] as const)('%s', async (id, cx, cz) => {
    const mine = await machine(id, cx, cz, 0.27);
    expect(bySlot(mine)).toEqual(bySlot(await machine('4-4', 4.5, 0.375)));
    const spouts = mine.filter((f) => f.slot === 'woodDark');
    expect(
      mid(spouts, 2) -
        mid(
          mine.filter((f) => f.slot === 'red'),
          2,
        ),
    ).toBeGreaterThan(0.1);
    // 左右各一個出水口
    expect(spouts.some((f) => f.p.every((p) => p[0]! < cx - 0.05))).toBe(true);
    expect(spouts.some((f) => f.p.every((p) => p[0]! > cx + 0.05))).toBe(true);
  });
});

describe('4-4 地板那圈紅線框真的拿掉了（問題 50）', () => {
  const book = JSON.parse(readFileSync(new URL('4-4.json', dir), 'utf8')) as Book;
  /** 貼在地板高度、而且是紅布色的頂點數 */
  const framed = (parts: readonly Part[]) =>
    parts.reduce(
      (n, part) =>
        n +
        [...new Set(part.i)].filter(
          (v) =>
            part.p[v * 3 + 1]! < 0.01 &&
            book.slots[Math.round((part.tag?.[v * 4 + 1] ?? 0) * 63)] === 'cloth',
        ).length,
      0,
    );

  it('玩家看到的模型地板上沒有紅色（原始模型裡有，靠載入修正拿掉）', async () => {
    const file = readFileSync(new URL('4-4-lite.glb', dir));
    const data = file.buffer.slice(file.byteOffset, file.byteOffset + file.byteLength) as ArrayBuffer;
    const raw = partsOf((await glbLoader().parseAsync(data, '')).scene);
    expect(framed(await read('4-4'))).toBe(0);
    // 原始模型重建後如果已經沒有紅框，這一句會提醒：修正可以拿掉了
    expect(framed(raw)).toBeGreaterThan(0);
  });
});
