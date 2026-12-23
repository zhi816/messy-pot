import { describe, expect, it } from 'vitest';
import { faceDepth, fixFace } from '../../../src/client/play/scene/face-lines.ts';
import type { Part } from '../../../src/client/play/scene/kit.ts';

const part = (name: string, pivot: Part['pivot']): Part => ({
  name,
  p: new Float32Array(3),
  n: new Float32Array(3),
  i: new Uint32Array(0),
  extras: {},
  pivot,
});
const EYES = [0, 0.545, 0.24] as const;
const HEAD = [0, 0.36, 0] as const;

describe('臉上的線條', () => {
  it.each([
    ['eyes_happy', EYES, 0.105],
    ['eyes_sleepy', EYES, 0.105],
    ['brows', HEAD, 0.105],
    ['mouth_cat', HEAD, 0],
    ['mouth_smile', HEAD, 0],
  ] as const)('%s 左右對稱、貼在臉上、朝外', (name, pivot, center) => {
    const { p, n, i } = fixFace(part(name, pivot));
    const xs: number[] = [];
    for (let k = 0; k < p.length; k += 3) {
      const [x, y, z] = [p[k]! + pivot[0], p[k + 1]! + pivot[1], p[k + 2]! + pivot[2]];
      xs.push(x);
      const off = z - faceDepth(x, y);
      expect(off).toBeGreaterThan(-0.006);
      expect(off).toBeLessThan(0.02);
      expect(Math.hypot(n[k]!, n[k + 1]!, n[k + 2]!)).toBeCloseTo(1, 4);
    }
    expect(Math.max(...xs)).toBeCloseTo(-Math.min(...xs), 3);
    const right = xs.filter((x) => x > 0);
    if (center > 0) {
      expect((Math.max(...right) + Math.min(...right)) / 2).toBeCloseTo(center, 2);
      expect(Math.min(...right)).toBeGreaterThan(0.05);
    }
    // 三角形的正面要和法線同一邊，不然會看不見
    for (let k = 0; k < i.length; k += 3) {
      const [a, b, c] = [i[k]! * 3, i[k + 1]! * 3, i[k + 2]! * 3];
      const e = (q: number) => [p[q]! - p[a]!, p[q + 1]! - p[a + 1]!, p[q + 2]! - p[a + 2]!] as const;
      const [u, v] = [e(b), e(c)];
      const cross = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
      const facing = cross[0]! * n[a]! + cross[1]! * n[a + 1]! + cross[2]! * n[a + 2]!;
      expect(facing).toBeGreaterThan(-1e-9);
    }
  });

  it('其他零件不動', () => {
    const hat = part('hat_toque', HEAD);
    expect(fixFace(hat)).toBe(hat);
  });
});
