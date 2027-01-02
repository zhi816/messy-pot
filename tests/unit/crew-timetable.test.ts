import { describe, expect, it } from 'vitest';
import { TICK_HZ } from '../../src/shared/config.ts';
import { LEVELS } from '../../src/shared/levels/index.ts';
import { parseLevel } from '../../src/shared/levels/parse.ts';
import { batchSizes, planLevel, prepSeconds } from '../../src/shared/sim/orders.ts';

const byId = (id: string) => LEVELS.find((l) => l.id === id)!;
const seats = (id: string) => parseLevel(byId(id)).stations.filter((s) => s.kind === 'chair').length;
const stations = (id: string, kind: string) =>
  parseLevel(byId(id)).stations.filter((s) => s.kind === kind).length;

describe('客人時間表（問題 13、42、43；CREW_REPORT）', () => {
  it('開店先備料：照人數與難度分開，第一批客人在備料後才進門', () => {
    // 第 1–2 關 15/12/10/8、第 3–4 關 20/16/13/10、第 5–6 關與整桌關 25/20/16/12
    expect([1, 2, 3, 4].map((crew) => prepSeconds(byId('4-1'), crew))).toEqual([15, 12, 10, 8]);
    expect([1, 2, 3, 4].map((crew) => prepSeconds(byId('5-2'), crew))).toEqual([15, 12, 10, 8]);
    expect([1, 2, 3, 4].map((crew) => prepSeconds(byId('4-3'), crew))).toEqual([20, 16, 13, 10]);
    expect([1, 2, 3, 4].map((crew) => prepSeconds(byId('4-5'), crew))).toEqual([25, 20, 16, 12]);
    expect([1, 2, 3, 4].map((crew) => prepSeconds(byId('5-6'), crew))).toEqual([25, 20, 16, 12]);
    // 1-x（巷口小館）與 2-x（早安早餐店）已接上批次時間表與分難度備料
    expect([1, 2, 3, 4].map((crew) => prepSeconds(byId('1-1'), crew))).toEqual([15, 12, 10, 8]);
    expect([1, 2, 3, 4].map((crew) => prepSeconds(byId('2-1'), crew))).toEqual([15, 12, 10, 8]);
    expect([1, 2, 3, 4].map((crew) => prepSeconds(byId('1-3'), crew))).toEqual([20, 16, 13, 10]);
    expect([1, 2, 3, 4].map((crew) => prepSeconds(byId('2-4'), crew))).toEqual([20, 16, 13, 10]);
    expect([1, 2, 3, 4].map((crew) => prepSeconds(byId('1-5'), crew))).toEqual([25, 20, 16, 12]);
    expect([1, 2, 3, 4].map((crew) => prepSeconds(byId('1-6'), crew))).toEqual([25, 20, 16, 12]);
    expect([1, 2, 3, 4].map((crew) => prepSeconds(byId('2-6'), crew))).toEqual([25, 20, 16, 12]);
    // 3-x（阿嬤自助餐）維持關閉，不啟用備料
    for (const id of ['3-1', '3-2', '3-3', '3-4', '3-5', '3-6']) {
      for (const crew of [1, 2, 3, 4]) expect(prepSeconds(byId(id), crew), id).toBe(0);
    }
    for (const id of ['1-1', '1-5', '1-6', '2-1', '2-6', '4-1', '4-6', '5-1', '5-6']) {
      for (const crew of [1, 2, 3, 4]) {
        const plan = planLevel(byId(id), crew);
        expect(plan.at[0], `${id} ${crew} 人`).toBe(prepSeconds(byId(id), crew) * TICK_HZ);
        expect(plan.prepTicks).toBe(plan.at[0]);
      }
    }
  });

  it('1-x／2-x 特殊關卡機制維持正常（1-1/2-1 教學、4-5/4-6 整桌、1-6 換菜、2-6 雙區與尖峰）', () => {
    expect(byId('1-1').teach).toBe(true);
    expect(byId('2-1').teach).toBe(true);
    expect(byId('4-5').party?.length).toBeGreaterThan(0);
    expect(byId('4-6').party?.length).toBeGreaterThan(0);
    expect(byId('1-6').change).toBeDefined();
    expect(byId('2-6').rush?.length).toBe(2);
    expect(stations('2-6', 'serve')).toBeGreaterThanOrEqual(2);
  });

  it('一批一批來：人數與關卡決定一批幾位，同批隔 2 秒', () => {
    expect(batchSizes(byId('4-1'), 4)).toEqual([2]);
    expect(batchSizes(byId('4-3'), 4)).toEqual([2, 3]);
    expect(batchSizes(byId('5-3'), 3)).toEqual([2]);
    expect(batchSizes(byId('5-1'), 2)).toEqual([1]);
    const at = planLevel(byId('4-3'), 4)
      .at.slice(0, 3)
      .map((t) => t / TICK_HZ);
    expect(at).toEqual([10, 12, 14]); // 4-3 四人備料 10 秒，開場 3 位隔 2 秒進門
  });

  it('座位寧多勿少（問題 43）：排得到的都加上', () => {
    expect(seats('4-1')).toBe(5); // 提案可到 6，文字圖審核中
    expect(seats('4-2')).toBe(8);
    expect(seats('4-3')).toBe(5); // 提案可到 6，文字圖審核中
    expect(seats('4-5')).toBe(10);
    expect(seats('4-6')).toBe(12);
    expect(seats('5-1')).toBe(5); // 提案可到 6，文字圖審核中
    expect(seats('5-5')).toBe(6); // 提案可到 7，文字圖審核中
    // 排不到目標的維持現況，文字圖回報上限卡在哪（不默默當沒事）
    expect(seats('5-2')).toBe(6);
    expect(seats('5-3')).toBe(6);
    expect(seats('5-4')).toBe(6);
    expect(seats('5-6')).toBe(8);
  });

  it('設備不夠的各加一個（CREW_REPORT）：5-2 砧板與炸鍋、5-3 煎台', () => {
    const boards = parseLevel(byId('5-2')).stations.filter((s) => s.kind === 'board').length;
    const fryers = parseLevel(byId('5-2')).stations.filter(
      (s) => s.kind === 'stove' && s.item === 'fry',
    ).length;
    const griddles = parseLevel(byId('5-3')).stations.filter(
      (s) => s.kind === 'stove' && s.item === 'grill',
    ).length;
    expect(boards).toBe(2);
    expect(fryers).toBe(3);
    expect(griddles).toBe(3);
    expect(stations('5-1', 'chair')).toBe(5);
  });
});
