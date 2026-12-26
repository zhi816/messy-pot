import { expect, test } from 'vitest';
import { homeSet } from '../../../src/client/play/scene/home-set.ts';

const { solid, flat } = homeSet();

test('首頁的小場景不超過一間廚房的預算：4 萬個三角形', () => {
  expect((solid.i.length + flat.i.length) / 3).toBeLessThanOrEqual(40_000);
});

test('每個頂點、法線、顏色都是正常的數字，三角形都指到存在的頂點', () => {
  for (const s of [solid, flat]) {
    for (const all of [s.p, s.n, s.c]) expect(all.every(Number.isFinite)).toBe(true);
    expect(s.i.reduce((most, v) => Math.max(most, v), 0)).toBeLessThan(s.p.length / 3);
  }
});

test('公仔站的地方和前面沒有擺設，背景不會蓋到公仔', () => {
  const inFront: number[][] = [];
  for (const { p } of [solid, flat])
    for (let k = 0; k < p.length; k += 3) {
      const [x, y, z] = [p[k]!, p[k + 1]!, p[k + 2]!];
      // 地板和地毯以上、公仔背後那條線往鏡頭這邊、公仔左右各多留一點
      if (y > 0.06 && z > -0.3 && Math.abs(x) < 0.6) inFront.push([x, y, z]);
    }
  expect(inFront).toEqual([]);
});
