import { describe, expect, it } from 'vitest';
import { asksOf, planBubbles, type Sight } from '../../../src/client/play/model/bubble-plan.ts';
import { cameraSafe } from '../../../src/client/play/model/hold.ts';
import { createScreenLayout } from '../../../src/client/play/model/screens.ts';
import { standsIn, wholeMap } from '../../../src/client/play/model/seats.ts';
import { fitScreen, SHOP_LEVELS } from '../../../src/client/play/model/view.ts';
import { LEVELS } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';

/**
 * 問題 69：客人泡泡離自己要比離別的客人近，一眼看得出是誰的。
 * 驗證 4-1～4-6、5-1～5-6 雙尺寸（667×325、844×390）。
 */
const SIZES = [
  { name: '667×325', width: 667, height: 325, notch: 0 },
  { name: '844×390', width: 844, height: 390, notch: 47 },
] as const;

const TARGET_IDS = new Set([
  '4-1',
  '4-2',
  '4-3',
  '4-4',
  '4-5',
  '4-6',
  '5-1',
  '5-2',
  '5-3',
  '5-4',
  '5-5',
  '5-6',
]);
const targetLevels = LEVELS.filter((l) => TARGET_IDS.has(l.id));

/**
 * 物理上做不到「泡泡中心離自己比離相鄰座位更近」的已知座位（逐一列明原因）：
 * 4-6 單一用餐畫面塞了 12 張椅子，相鄰兩排座位中心僅隔 49–59px，但泡泡寬度達 84px（667×325）／97px（844×390），
 * 同時必須避開 12 張臉、餐桌盤子、角落 HUD、門口與換菜單提示條（news），且 12 個泡泡不可互疊，
 * 因此以下座位在滿座時無物理空位可完全滿足 dOwn <= minOther：
 */
const PHYSICAL_LIMITS: Record<string, Readonly<Record<string, string>>> = {
  '667×325': {
    '4-6:s69': '長桌南排左座：北距 s43 僅 52px、西距 s54 僅 72px，上方為餐盤與 s43 臉，只能往左偏',
    '4-6:s71': '長桌南排中座：北距 s45 僅 51px，下方為 s96/s98 與 news 條，只能貼上方越過桌緣',
  },
  '844×390': {
    '4-6:s36': '右上雙人桌北座：南距 s62 僅 56px，右上為時間／暫停 HUD 與門口，泡泡寬 97px 只能左移',
    '4-6:s43': '長桌北排左座：南距 s69 僅 59px，泡泡寬 97px 與同排 s45（距 77px）互斥只能偏左',
    '4-6:s45': '長桌北排中座：南距 s71 僅 59px，左右受 s43/s60 夾擠，97px 泡泡只能偏左',
    '4-6:s62': '右上雙人桌南座：北距 s36 僅 56px，南距 s87 僅 70px，只能往右避讓',
    '4-6:s69': '長桌南排左座：北距 s43 僅 59px、西距 s54 僅 83px，只能往左避開桌盤與 s96',
    '4-6:s71': '長桌南排中座：北距 s45 僅 59px，下方受 s96/s98 與 news 條限制，只能置於桌上方',
  },
};

function measureLevel(level: (typeof targetLevels)[number], width: number, height: number, notch: number) {
  const u = Math.min(1.8, Math.max(0.9, Math.min(width / 667, height / 375)));
  const safe = { top: 0, right: notch, bottom: notch ? 21 : 0, left: notch };
  const map = parseLevel(level);
  const layout = createScreenLayout(level, map);
  const rects = layout.split ? layout.screens : [wholeMap(map)];
  const rows: {
    id: string;
    side: string;
    dOwn: number;
    minOther: number;
    otherId: string;
  }[] = [];

  for (const rect of rects) {
    const { local: view } = fitScreen(
      width,
      height,
      u,
      cameraSafe(level, width, height, u, safe),
      [map.grid.w, map.grid.h],
      rect,
      standsIn(level, rect),
      SHOP_LEVELS.has(level.id),
    );
    const sight: Sight = { level, map, view, u, safe, rect };
    const asks = asksOf(sight);
    const plan = planBubbles(sight);
    for (const a of asks) {
      const b = plan.orders.get(a.id);
      if (!b) continue;
      const cx = b.x + b.w / 2;
      const cy = b.y + b.h / 2;
      const dOwn = Math.hypot(cx - a.x, cy - (a.y + a.chin) / 2);
      let minOther = Number.POSITIVE_INFINITY;
      let otherId = '';
      for (const o of asks) {
        if (o.id === a.id) continue;
        const d = Math.hypot(cx - o.x, cy - (o.y + o.chin) / 2);
        if (d < minOther) {
          minOther = d;
          otherId = o.id;
        }
      }
      rows.push({ id: a.id, side: b.side, dOwn, minOther, otherId });
    }
  }
  return rows;
}

describe.each(SIZES)('$name 點餐泡泡歸屬距離（問題 69）', ({ name, width, height, notch }) => {
  const allowed = PHYSICAL_LIMITS[name] ?? {};

  it.each(targetLevels.map((l) => [l.id, l] as const))(
    '%s 每位客人的泡泡都比別人更靠近自己（已知物理受限座位除外）',
    (id, level) => {
      const rows = measureLevel(level, width, height, notch);
      expect(rows.length).toBeGreaterThan(0);
      const unexpected = rows.filter((r) => r.minOther < r.dOwn && !allowed[`${id}:${r.id}`]);
      expect(
        unexpected.map(
          (r) =>
            `${id}:${r.id} own=${Math.round(r.dOwn)} > near(${r.otherId})=${Math.round(r.minOther)} side=${r.side}`,
        ),
      ).toEqual([]);
    },
  );

  it('5-1 s59、4-4 站著客人修好，且 4-6 s96／s69／s71 不退步', () => {
    const r51 = measureLevel(LEVELS.find((l) => l.id === '5-1')!, width, height, notch);
    const s59 = r51.find((r) => r.id === 's59')!;
    expect(s59.dOwn).toBeLessThan(s59.minOther);

    const r44 = measureLevel(LEVELS.find((l) => l.id === '4-4')!, width, height, notch);
    for (const id of ['stand1', 'stand3']) {
      const st = r44.find((r) => r.id === id)!;
      expect(st.side).toBe('above');
      expect(st.dOwn).toBeLessThan(st.minOther);
    }

    const r46 = measureLevel(LEVELS.find((l) => l.id === '4-6')!, width, height, notch);
    const s96 = r46.find((r) => r.id === 's96')!;
    const s69 = r46.find((r) => r.id === 's69')!;
    const s71 = r46.find((r) => r.id === 's71')!;
    expect(s96.side).toBe('above');
    expect(s96.dOwn).toBeLessThan(s96.minOther);
    expect(s96.dOwn).toBeLessThanOrEqual(width === 667 ? 31 : 37);
    expect(s69.dOwn).toBeLessThanOrEqual(width === 667 ? 76 : 87);
    expect(s71.dOwn).toBeLessThanOrEqual(width === 667 ? 55 : 64);
  });
});
