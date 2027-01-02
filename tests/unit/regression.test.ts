import { existsSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { isOpen, LEVELS } from '../../src/shared/levels/index.ts';
import { isSoon } from '../../src/shared/levels/release.ts';

/**
 * 回歸防線守門（regression-guard）：docs/REGRESSION.md 對照表不能有缺。
 * 問題編號漏列、登記的測試檔不存在、待補沒寫原因，這裡就失敗，
 * npm run check 過不了，不能部署。修好問題要加測試並登記，見對照表規則。
 */
const table = readFileSync(new URL('../../docs/REGRESSION.md', import.meta.url), 'utf8');

interface Row {
  id: number;
  tests: string[];
  status: string;
}

const rows: Row[] = table
  .split('\n')
  .map((line) => line.match(/^\|\s*(\d+)\s*\|[^|]*\|([^|]*)\|[^|]*\|([^|]*)\|/))
  .filter((m): m is RegExpMatchArray => m !== null)
  .map((m) => ({
    id: Number(m[1]),
    tests: [...(m[2] ?? '').matchAll(/`(tests\/[^`]+)`/g)].map((t) => t[1] as string),
    status: (m[3] ?? '').trim(),
  }));

describe('回歸防線對照表（docs/REGRESSION.md）', () => {
  it('問題 1–111 每個編號都登記一次，不漏不重', () => {
    const ids = rows.map((r) => r.id).sort((a, b) => a - b);
    // 103～105 登記在還沒合併的其他分支
    const all = Array.from({ length: 111 }, (_, i) => i + 1).filter((id) => id < 103 || id > 105);
    expect(ids).toEqual(all);
  });

  it('登記的防復發測試檔都真的存在', () => {
    for (const row of rows) {
      for (const file of row.tests) {
        if (row.status.includes('合併後')) continue;
        expect(existsSync(new URL(`../../${file}`, import.meta.url)), `問題 ${row.id}：${file}`).toBe(true);
      }
    }
  });

  it('還沒有測試的問題，狀態欄要寫明原因', () => {
    for (const row of rows) {
      if (row.tests.length === 0) {
        expect(row.status, `問題 ${row.id}`).toMatch(/待補/);
        expect(row.status.length, `問題 ${row.id}`).toBeGreaterThan(10);
      }
    }
  });

  it('每個開放關卡都自動納入檢查，鎖住的顯示即將開放', () => {
    const open = LEVELS.filter((l) => isOpen(l, {}, {}));
    expect(open.length).toBeGreaterThan(0);
    for (const level of LEVELS) {
      // 開放或鎖住二選一，不能兩邊都不是（新關卡漏登記會在這裡爆）
      expect(isOpen(level, {}, {}) !== isSoon(level.id), level.id).toBe(true);
    }
  });
});
