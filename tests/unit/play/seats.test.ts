import { describe, expect, it } from 'vitest';
import { layoutTablePlates } from '../../../src/client/play/model/plates.ts';
import {
  isStand,
  placeId,
  placesOf,
  seatOf,
  seatStations,
  shifted,
  standId,
  wholeMap,
} from '../../../src/client/play/model/seats.ts';
import { TILE, worldX, worldZ } from '../../../src/client/play/model/view.ts';
import { LEVELS } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';

const cases = LEVELS.map((level) => [level.id, { level, map: parseLevel(level) }] as const);

describe('客人在哪裡', () => {
  it('單子寫站位就用站位，寫椅子就用椅子', () => {
    expect(placeId('s12', undefined)).toBe('s12');
    expect(placeId('s12', 0)).toBe(standId(0));
    expect(isStand(standId(3))).toBe(true);
    expect(isStand('s3')).toBe(false);
  });

  it.each(cases)('%s：站位和關卡資料的 stand 完全相同，椅子一張不少', (_, { level, map }) => {
    const places = placesOf(level, map);
    const standing = places.filter((p) => isStand(p.id));
    expect(standing.map((p) => p.id)).toEqual((level.stand ?? []).map((_, k) => standId(k)));
    for (const [k, [x, y]] of (level.stand ?? []).entries()) {
      expect(standing[k]!.x).toBeCloseTo(worldX(map.grid.w, x));
      expect(standing[k]!.z).toBeCloseTo(worldZ(map.grid.h, y));
    }
    expect(places.filter((p) => !isStand(p.id)).map((p) => p.id)).toEqual(seatStations(map).map((s) => s.id));
  });

  it.each(cases.filter(([, c]) => c.level.screens))(
    '%s 分成兩個畫面：每位客人剛好出現在其中一個',
    (_, { level, map }) => {
      const parts = level.screens!.flatMap((rect) => placesOf(level, map, rect).map((p) => p.id));
      const whole = placesOf(level, map, wholeMap(map)).map((p) => p.id);
      expect([...parts].sort()).toEqual([...whole].sort());
    },
  );
});

describe('菜放在哪裡', () => {
  it.each(cases)('%s：有桌子的椅子，菜落在桌子那一格，人面向桌子', (_, { level, map }) => {
    for (const s of map.stations) {
      if (s.kind !== 'chair' || s.tableCell === undefined) continue;
      const plate = layoutTablePlates(level, map, s, 1)[0]!;
      const [x, y] = [s.x + plate.x / TILE, s.y + plate.z / TILE];
      expect(Math.round(y) * map.grid.w + Math.round(x)).toBe(s.tableCell);
      const { ry } = seatOf(map, s);
      expect(Math.sin(ry) * plate.x + Math.cos(ry) * plate.z).toBeGreaterThan(0);
    }
  });

  it.each(cases)('%s：同一張桌子坐幾個人，菜都不會放在同一處', (_, { level, map }) => {
    const at = map.stations
      .filter((s) => s.kind === 'chair' && s.tableCell !== undefined)
      .map((s) => {
        const p = layoutTablePlates(level, map, s, 1)[0]!;
        return { x: s.x * TILE + p.x, z: s.y * TILE + p.z };
      });
    for (const [i, a] of at.entries())
      for (const b of at.slice(i + 1)) expect(Math.hypot(a.x - b.x, a.z - b.z)).toBeGreaterThan(0.2);
  });
});

it('兩個人站同一處：等結帳的往旁邊讓，還是面向出餐口', () => {
  const { level, map } = cases.find(([id]) => id === '3-6')![1];
  for (const p of placesOf(level, map).filter((q) => isStand(q.id))) {
    const q = shifted(p);
    expect(Math.hypot(q.x - p.x, q.z - p.z)).toBeCloseTo(0.45 * TILE);
    expect(q.ry).toBe(p.ry);
  }
});
