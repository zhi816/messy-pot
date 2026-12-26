import { readFileSync } from 'node:fs';
import { beforeAll, describe, expect, it } from 'vitest';
import { planBubbles, sceneryOf } from '../../../src/client/play/model/bubble-plan.ts';
import { BUBBLE, cover, framed } from '../../../src/client/play/model/bubbles.ts';
import { placesOf, standsIn, wholeMap } from '../../../src/client/play/model/seats.ts';
import { fitKitchen, project, railHeight } from '../../../src/client/play/model/view.ts';
import { glbLoader, partsOf } from '../../../src/client/play/scene/assets.ts';
import { levelById } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';

/**
 * 4-4 外帶窗口：客人站在鏡頭這一側的窗口外，臉要看得到。
 * 從鏡頭往每位客人的頭上打一片點，數有幾點沒被店面模型、訂單泡泡、食譜欄擋住
 */
const level = levelById('4-4')!;
const map = parseLevel(level);
/** 客人的臉和頭頂（公尺）。客人模型高 0.81、身體前緣在站位前 0.23；臉取 0.35–0.75 高的那一塊 */
const FACE = { y: 0.55, r: 0.2, front: 0.2 };
const POINTS = [-1, -0.5, 0, 0.5, 1].flatMap((dx) =>
  [-1, -0.5, 0, 0.5, 1].flatMap((dy) =>
    dx * dx + dy * dy <= 1.3 ? [[dx * FACE.r, FACE.y + dy * FACE.r] as const] : [],
  ),
);

type V = [number, number, number];
let triangles: [V, V, V][] = [];
beforeAll(async () => {
  const file = readFileSync(new URL('../../../assets/glb/shops/4-4-lite.glb', import.meta.url));
  const data = file.buffer.slice(file.byteOffset, file.byteOffset + file.byteLength) as ArrayBuffer;
  for (const part of partsOf((await glbLoader().parseAsync(data, '')).scene))
    for (let t = 0; t < part.i.length; t += 3)
      triangles.push(
        [0, 1, 2].map((k) => {
          const v = part.i[t + k]!;
          return [part.p[v * 3]!, part.p[v * 3 + 1]!, part.p[v * 3 + 2]!];
        }) as [V, V, V],
      );
  triangles = triangles.filter((t) => t.some((p) => p[2] > 2.5 && p[1] > 0.3));
});

const sub = (a: V, b: V): V => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const cross = (a: V, b: V): V => [
  a[1] * b[2] - a[2] * b[1],
  a[2] * b[0] - a[0] * b[2],
  a[0] * b[1] - a[1] * b[0],
];
const dot = (a: V, b: V): number => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
/** 從 from 走到 to 的路上有沒有穿過這個三角形 */
function blocks([a, b, c]: [V, V, V], from: V, to: V): boolean {
  const [d, e1, e2] = [sub(to, from), sub(b, a), sub(c, a)];
  const p = cross(d, e2);
  const det = dot(e1, p);
  if (Math.abs(det) < 1e-12) return false;
  const s = sub(from, a);
  const u = dot(s, p) / det;
  const q = cross(s, e1);
  const v = dot(d, q) / det;
  const t = dot(e2, q) / det;
  return u >= 0 && v >= 0 && u + v <= 1 && t > 1e-4 && t < 1;
}

describe.each([
  [667, 325],
  [844, 390],
])('4-4 窗口客人 %i×%i', (width, height) => {
  const u = Math.min(1.8, Math.max(0.9, Math.min(width / 667, height / 375)));
  const safe = { top: 0, right: 0, bottom: 0, left: 0 };
  const rect = wholeMap(map);

  it('五個站位的客人同時在時，每個人的臉都露出九成以上', () => {
    const view = fitKitchen(width, height, u, safe, [rect[2], rect[3]], standsIn(level, rect));
    const plan = planBubbles({ level, map, view, u, safe, rect });
    const bubbles = [...plan.orders.values()].map((b) => framed(b, BUBBLE.edge * u));
    const guests = placesOf(level, map, rect).filter((p) => p.id.startsWith('stand'));
    expect(guests).toHaveLength(5);
    const eye: V = [view.eye.x, view.eye.y, view.eye.z];
    const seen = guests.map((g) => {
      const open = POINTS.filter(([dx, y]) => {
        const at: V = [g.x + dx, y, g.z + FACE.front];
        const s = project(view, ...at);
        // 食譜欄的盤子和菜名再凸出 7（styles.css 的 .dome）
        if (s.x < 0 || s.x > width || s.y < 0 || s.y > height - railHeight(u) - 7 * u) return false;
        if (bubbles.some((b) => s.x >= b.x && s.x <= b.x + b.w && s.y >= b.y && s.y <= b.y + b.h))
          return false;
        return !triangles.some((t) => blocks(t, at, eye));
      });
      return [g.id, +(open.length / POINTS.length).toFixed(2)] as const;
    });
    expect(seen.filter(([, part]) => part < 0.9)).toEqual([]);
  });

  it('客人的泡泡不蓋出餐窗口', () => {
    const view = fitKitchen(width, height, u, safe, [rect[2], rect[3]], standsIn(level, rect));
    const sight = { level, map, view, u, safe, rect };
    const { plates } = sceneryOf(sight);
    const on = [...planBubbles(sight).orders.values()].filter((b) =>
      plates.some((p) => cover(framed(b, BUBBLE.edge * u), p.box) > 0),
    );
    expect(on.map((b) => b.id)).toEqual([]);
  });
});
