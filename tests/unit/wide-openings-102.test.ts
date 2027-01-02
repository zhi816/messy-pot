import { describe, expect, it } from 'vitest';
import { LEVELS } from '../../src/shared/levels/index.ts';
import type { LevelDef } from '../../src/shared/levels/types.ts';

/**
 * 問題 102：上下兩個畫面的關卡，上下之間的開口至少兩格寬，中島前面那一排不放座位。
 * 兩格是不是都點得過去由 tests/unit/play/mats.test.ts 逐格量，這裡不重複。
 */
const stacked = LEVELS.flatMap((level: LevelDef) => {
  const [a, b] = level.screens ?? [];
  return a && b && a[1] !== b[1] ? [[level.id, level, Math.max(a[1], b[1])] as const] : [];
});

describe('上下地圖的開口和中島（問題 102）', () => {
  it('上下兩個畫面的關卡有 7 間', () => {
    expect(stacked.map(([id]) => id).sort()).toEqual(['1-5', '1-6', '2-6', '4-5', '4-6', '5-5', '5-6']);
  });

  it.each(stacked)('%s：每個開口至少 2 格寬，每格都是門墊', (_, level, seam) => {
    const row = level.map[seam]!;
    const doors = (level.doors ?? []).filter(([, y]) => y === seam).map(([x]) => x);
    // 共用排上連在一起的門墊算一個開口
    const widths: number[] = [];
    for (const x of [...doors].sort((p, q) => p - q)) {
      if (doors.includes(x - 1)) widths[widths.length - 1]! += 1;
      else widths.push(1);
    }
    expect(widths.length).toBeGreaterThan(0);
    for (const width of widths) expect(width).toBeGreaterThanOrEqual(2);
    for (const [x, ch] of [...row].entries())
      if ('.,X'.includes(ch)) expect(doors, `(${x},${seam}) 走得過去卻不是門墊`).toContain(x);
  });

  it.each(stacked.filter(([, level, seam]) => level.map[seam]!.includes('=')))(
    '%s：中島靠客席那一排沒有桌椅',
    (_, level, seam) => {
      expect(level.map[seam - 1]).not.toMatch(/[ht]/);
    },
  );
});
