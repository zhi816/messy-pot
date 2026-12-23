import { describe, expect, it } from 'vitest';
import { ball, put } from '../../../src/client/play/scene/shape.ts';
import { tuck } from '../../../src/client/play/scene/tuck.ts';

const CENTER = 0.24;
/** 只有上半顆的帽子 */
const dome = (r: number) => {
  const { p, i } = put(ball(r, '#ffffff', 32), { y: CENTER });
  const keep: number[] = [];
  for (let k = 0; k < i.length; k += 3) {
    const t = [i[k]!, i[k + 1]!, i[k + 2]!];
    if (t.every((v) => p[v * 3 + 1]! >= CENTER - 1e-6)) keep.push(...t);
  }
  return { p, i: new Uint32Array(keep) };
};

describe('戴帽子時的頭髮', () => {
  it('帽子裡的頭髮不會超出帽子，帽子外的原封不動', () => {
    const hair = put(ball(0.35, '#000000', 32), { y: CENTER }).p;
    const { p, inside } = tuck(hair, [dome(0.3)], CENTER);
    let [covered, free] = [0, 0];
    for (let k = 0; k < p.length; k += 3) {
      const up = hair[k + 1]! - CENTER;
      const r = Math.hypot(p[k]!, p[k + 1]! - CENTER, p[k + 2]!);
      if (up > 0.06) {
        expect(r).toBeLessThan(0.3);
        // 靠近帽簷的不塗，免得顏色漏到帽子外面
        if (up > 0.1) expect(inside[k / 3]).toBe(1);
        covered++;
      } else if (up < -0.03) {
        expect(p[k + 1]).toBe(hair[k + 1]);
        expect(inside[k / 3]).toBe(0);
        free++;
      }
    }
    expect(Math.min(covered, free)).toBeGreaterThan(20);
  });

  it('本來就在帽子裡的頭髮不動', () => {
    const hair = put(ball(0.2, '#000000', 24), { y: CENTER }).p;
    expect(tuck(hair, [dome(0.3)], CENTER).p).toEqual(hair);
  });
});
