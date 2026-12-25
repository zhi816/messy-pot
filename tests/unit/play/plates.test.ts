import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import {
  circleInsideTable,
  DIRTY_PLATE_DIAMETER,
  layoutFullTableExtras,
  layoutFullTablePlates,
  layoutTableExtras,
  layoutTablePlates,
  MIN_TABLE_PLATE_SCALE,
  PLATE_DIAMETER,
  seatPlateBounds,
  TIP_RADIUS,
  tableSurface,
} from '../../../src/client/play/model/plates.ts';
import { TILE } from '../../../src/client/play/model/view.ts';
import { LEVELS } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';
import type { LevelDef, LevelMap, Station } from '../../../src/shared/levels/types.ts';
import { cycleOf } from '../../../src/shared/sim/orders.ts';

interface FoodsJson {
  items: Record<string, { size: [number, number, number] }>;
}

function maxOrderLength(level: LevelDef): number {
  let max = 0;
  for (const half of [0, 1] as const) {
    for (const crew of [1, 2, 3, 4]) {
      for (const order of cycleOf(level, half, crew)) {
        if (order.length > max) max = order.length;
      }
    }
  }
  return max;
}

function tableChairs(map: LevelMap, tableIndex: number): Station[] {
  return map.stations
    .filter((s) => s.kind === 'chair' && s.table === tableIndex)
    .sort((a, b) => a.id.localeCompare(b.id));
}

const EPS = 1e-4;

describe('餐桌盤子擺放 model/plates.ts', () => {
  it('盤子與髒盤直徑對齊 foods.json 實測模型尺寸', () => {
    const raw = readFileSync(resolve('assets/glb/ingredients/foods.json'), 'utf8');
    const foods = JSON.parse(raw) as FoodsJson;
    expect(PLATE_DIAMETER).toBe(foods.items.ware_plate!.size[0]);
    expect(DIRTY_PLATE_DIAMETER).toBe(foods.items.ware_plates_dirty!.size[0]);
  });

  const tableLevels = LEVELS.filter((lv) => (lv.tables?.length ?? 0) > 0);

  it('有桌子的每一關（全部 40 張桌）坐滿且每人都點最多道菜時，不重疊、不超桌、不低於 0.72 倍、離主人最近', () => {
    let checkedTables = 0;
    const failures: string[] = [];

    for (const lv of tableLevels) {
      const map = parseLevel(lv);
      const maxDishes = maxOrderLength(lv);

      for (let ti = 0; ti < lv.tables!.length; ti++) {
        const def = lv.tables![ti]!;
        const chairs = tableChairs(map, ti);
        expect(chairs.length, `${lv.id}#${ti}`).toBeGreaterThan(0);
        const surface = tableSurface(lv, map, chairs[0]!);
        const layout = layoutFullTablePlates(lv, map, chairs[0]!, maxDishes);
        checkedTables++;

        const placed: { seat: Station; wx: number; wz: number; r: number; scale: number }[] = [];
        for (const c of chairs) {
          const spots = layout.get(c.id) ?? [];
          if (spots.length !== maxDishes) {
            failures.push(
              `${lv.id}#${ti}(${def.kind}) seat ${c.id}: expected ${maxDishes} spots, got ${spots.length}`,
            );
            continue;
          }
          for (const p of spots) {
            const wx = c.x * TILE + p.x;
            const wz = c.y * TILE + p.z;
            const r = (PLATE_DIAMETER * p.scale) / 2;
            if (p.scale < MIN_TABLE_PLATE_SCALE - EPS) {
              failures.push(
                `${lv.id}#${ti}(${def.kind}) seat ${c.id}: scale ${p.scale} < ${MIN_TABLE_PLATE_SCALE}`,
              );
            }
            if (!circleInsideTable(surface, wx, wz, r, EPS)) {
              failures.push(
                `${lv.id}#${ti}(${def.kind}) seat ${c.id}: outside table (${wx.toFixed(3)}, ${wz.toFixed(3)}) r=${r.toFixed(3)}`,
              );
            }
            const ownDist = Math.hypot(wx - c.x * TILE, wz - c.y * TILE);
            for (const other of chairs) {
              if (other.id === c.id) continue;
              const otherDist = Math.hypot(wx - other.x * TILE, wz - other.y * TILE);
              if (otherDist < ownDist - EPS) {
                failures.push(
                  `${lv.id}#${ti}(${def.kind}) seat ${c.id}: closer to ${other.id} (${otherDist.toFixed(3)} < ${ownDist.toFixed(3)})`,
                );
              }
            }
            placed.push({ seat: c, wx, wz, r, scale: p.scale });
          }
        }

        for (let i = 0; i < placed.length; i++) {
          for (let j = i + 1; j < placed.length; j++) {
            const a = placed[i]!;
            const b = placed[j]!;
            const dist = Math.hypot(a.wx - b.wx, a.wz - b.wz);
            const need = a.r + b.r;
            if (dist < need - EPS) {
              failures.push(
                `${lv.id}#${ti}(${def.kind}) overlap ${a.seat.id}/${b.seat.id}: dist=${dist.toFixed(4)} < need=${need.toFixed(4)}`,
              );
            }
          }
        }
      }
    }

    expect(checkedTables).toBe(40);
    expect(failures, failures.join('\n')).toEqual([]);
  });

  it('單一位客人點 1 道菜或最多道菜時，都能取得合理位置與外框（給 bubble-plan 避讓）', () => {
    for (const lv of tableLevels) {
      const map = parseLevel(lv);
      const maxDishes = maxOrderLength(lv);
      for (let ti = 0; ti < lv.tables!.length; ti++) {
        const chairs = tableChairs(map, ti);
        const surface = tableSurface(lv, map, chairs[0]!);
        for (const count of new Set([1, maxDishes])) {
          const placed: { id: string; wx: number; wz: number; r: number }[] = [];
          for (const c of chairs) {
            const spots = layoutTablePlates(lv, map, c, count);
            expect(spots).toHaveLength(count);
            for (const p of spots) {
              expect(p.scale).toBeGreaterThanOrEqual(MIN_TABLE_PLATE_SCALE - EPS);
              const wx = c.x * TILE + p.x;
              const wz = c.y * TILE + p.z;
              const r = (PLATE_DIAMETER * p.scale) / 2;
              expect(
                circleInsideTable(surface, wx, wz, r, EPS),
                `${lv.id}#${ti} ${c.id} count=${count}`,
              ).toBe(true);
              placed.push({ id: c.id, wx, wz, r });
            }
            const bounds = seatPlateBounds(lv, map, c, count);
            expect(bounds.rx).toBeGreaterThan(0);
            expect(bounds.rz).toBeGreaterThan(0);
          }
          for (let i = 0; i < placed.length; i++) {
            for (let j = i + 1; j < placed.length; j++) {
              const a = placed[i]!;
              const b = placed[j]!;
              const dist = Math.hypot(a.wx - b.wx, a.wz - b.wz);
              expect(dist, `${lv.id}#${ti} count=${count} ${a.id}/${b.id}`).toBeGreaterThanOrEqual(
                a.r + b.r - EPS,
              );
            }
          }
        }
      }
    }
  });

  it('全部 40 張桌的髒盤與小費互不重疊，也都落在桌內', () => {
    const failures: string[] = [];

    for (const lv of tableLevels) {
      const map = parseLevel(lv);
      for (let ti = 0; ti < lv.tables!.length; ti++) {
        const def = lv.tables![ti]!;
        const chairs = tableChairs(map, ti);
        const surface = tableSurface(lv, map, chairs[0]!);
        const extras = layoutFullTableExtras(lv, map, chairs[0]!);

        const disks: { label: string; wx: number; wz: number; r: number }[] = [];
        for (const c of chairs) {
          const ex = extras.get(c.id)!;
          expect(ex, `${lv.id}#${ti} ${c.id}`).toBeDefined();
          const dirtyR = (DIRTY_PLATE_DIAMETER * ex.dirty.scale) / 2;
          const dwx = c.x * TILE + ex.dirty.x;
          const dwz = c.y * TILE + ex.dirty.z;
          const twx = c.x * TILE + ex.tip.x;
          const twz = c.y * TILE + ex.tip.z;

          if (ex.dirty.scale < MIN_TABLE_PLATE_SCALE - EPS) {
            failures.push(
              `${lv.id}#${ti}(${def.kind}) ${c.id}: dirty scale ${ex.dirty.scale} < ${MIN_TABLE_PLATE_SCALE}`,
            );
          }
          if (!circleInsideTable(surface, dwx, dwz, dirtyR, EPS)) {
            failures.push(`${lv.id}#${ti}(${def.kind}) ${c.id}: dirty outside table`);
          }
          if (!circleInsideTable(surface, twx, twz, TIP_RADIUS, EPS)) {
            failures.push(`${lv.id}#${ti}(${def.kind}) ${c.id}: tip outside table`);
          }
          disks.push({ label: `${c.id}:dirty`, wx: dwx, wz: dwz, r: dirtyR });
          disks.push({ label: `${c.id}:tip`, wx: twx, wz: twz, r: TIP_RADIUS });
        }

        for (let i = 0; i < disks.length; i++) {
          for (let j = i + 1; j < disks.length; j++) {
            const a = disks[i]!;
            const b = disks[j]!;
            const dist = Math.hypot(a.wx - b.wx, a.wz - b.wz);
            const need = a.r + b.r;
            if (dist < need - EPS) {
              failures.push(
                `${lv.id}#${ti}(${def.kind}) overlap ${a.label}/${b.label}: dist=${dist.toFixed(4)} < need=${need.toFixed(4)}`,
              );
            }
          }
        }
      }
    }

    expect(failures, failures.join('\n')).toEqual([]);
  });

  it('5-2#2 相鄰兩邊客人各兩道菜，各自都在主人那一側不重疊', () => {
    const lv = LEVELS.find((l) => l.id === '5-2')!;
    const map = parseLevel(lv);
    const chairs = tableChairs(map, 2);
    const layout = layoutFullTablePlates(lv, map, chairs[0]!, 2);
    expect(chairs).toHaveLength(2);
    const all = chairs.flatMap((c) =>
      layout.get(c.id)!.map((p) => ({
        id: c.id,
        wx: c.x * TILE + p.x,
        wz: c.y * TILE + p.z,
        r: (PLATE_DIAMETER * p.scale) / 2,
        scale: p.scale,
      })),
    );
    expect(all).toHaveLength(4);
    for (const p of all) expect(p.scale).toBeGreaterThanOrEqual(MIN_TABLE_PLATE_SCALE);
    for (let i = 0; i < all.length; i++) {
      for (let j = i + 1; j < all.length; j++) {
        expect(Math.hypot(all[i]!.wx - all[j]!.wx, all[i]!.wz - all[j]!.wz)).toBeGreaterThanOrEqual(
          all[i]!.r + all[j]!.r - EPS,
        );
      }
    }
  });

  // 逐張桌子檢查所有混合狀態組合（每座各取：1 道、2 道（若該關有）、髒盤＋小費）
  function checkMixedStates(lv: LevelDef, labelPrefix: string): string[] {
    const map = parseLevel(lv);
    const maxDishes = maxOrderLength(lv);
    const states: ('one' | 'two' | 'extras')[] =
      maxDishes >= 2 ? ['one', 'two', 'extras'] : ['one', 'extras'];
    const failures: string[] = [];

    for (let ti = 0; ti < lv.tables!.length; ti++) {
      const def = lv.tables![ti]!;
      const chairs = tableChairs(map, ti);
      const surface = tableSurface(lv, map, chairs[0]!);
      // 先預算出每個座位各狀態的圓盤集合（固定分區下各座只算一次）
      const perChair = chairs.map((c) => {
        const mapState = (st: 'one' | 'two' | 'extras') => {
          if (st === 'one' || st === 'two') {
            const count = st === 'one' ? 1 : 2;
            return layoutTablePlates(lv, map, c, count).map((p) => ({
              label: `${c.id}:${st}`,
              wx: c.x * TILE + p.x,
              wz: c.y * TILE + p.z,
              r: (PLATE_DIAMETER * p.scale) / 2,
              scale: p.scale,
              isPlate: true,
              owner: c,
            }));
          }
          const ex = layoutTableExtras(lv, map, c);
          return [
            {
              label: `${c.id}:dirty`,
              wx: c.x * TILE + ex.dirty.x,
              wz: c.y * TILE + ex.dirty.z,
              r: (DIRTY_PLATE_DIAMETER * ex.dirty.scale) / 2,
              scale: ex.dirty.scale,
              isPlate: false,
              owner: c,
            },
            {
              label: `${c.id}:tip`,
              wx: c.x * TILE + ex.tip.x,
              wz: c.y * TILE + ex.tip.z,
              r: TIP_RADIUS,
              scale: 1,
              isPlate: false,
              owner: c,
            },
          ];
        };
        return states.map((st) => ({ st, disks: mapState(st) }));
      });

      // 先檢查每個座位自己的每一種狀態都在桌內、>= 0.72×、離主人最近
      for (const list of perChair) {
        for (const { st, disks } of list) {
          for (const d of disks) {
            if (d.scale < MIN_TABLE_PLATE_SCALE - EPS) {
              failures.push(`${labelPrefix}${lv.id}#${ti}(${def.kind}) ${d.label}: scale ${d.scale} < 0.72`);
            }
            if (!circleInsideTable(surface, d.wx, d.wz, d.r, EPS)) {
              failures.push(`${labelPrefix}${lv.id}#${ti}(${def.kind}) ${d.label}: outside table (${st})`);
            }
            if (d.isPlate) {
              const ownDist = Math.hypot(d.wx - d.owner.x * TILE, d.wz - d.owner.y * TILE);
              for (const other of chairs) {
                if (other.id === d.owner.id) continue;
                const od = Math.hypot(d.wx - other.x * TILE, d.wz - other.y * TILE);
                if (od < ownDist - EPS) {
                  failures.push(
                    `${labelPrefix}${lv.id}#${ti}(${def.kind}) ${d.label}: closer to ${other.id}`,
                  );
                }
              }
            }
          }
        }
      }

      // 窮舉所有座位狀態組合（最多 3^6 = 729 組），檢查所有圓盤不重疊
      const totalCombos = states.length ** chairs.length;
      const reported = new Set<string>();
      for (let combo = 0; combo < totalCombos; combo++) {
        let code = combo;
        const disks = [];
        const desc: string[] = [];
        for (let ci = 0; ci < chairs.length; ci++) {
          const pick = perChair[ci]![code % states.length]!;
          code = Math.floor(code / states.length);
          desc.push(pick.st);
          for (const d of pick.disks) disks.push(d);
        }
        for (let i = 0; i < disks.length; i++) {
          for (let j = i + 1; j < disks.length; j++) {
            const a = disks[i]!;
            const b = disks[j]!;
            const dist = Math.hypot(a.wx - b.wx, a.wz - b.wz);
            const need = a.r + b.r;
            if (dist < need - EPS) {
              const key = `${lv.id}#${ti}:${a.label}/${b.label}`;
              if (!reported.has(key)) {
                reported.add(key);
                failures.push(
                  `${labelPrefix}${lv.id}#${ti}(${def.kind}) [${desc.join(',')}] overlap ${a.label}/${b.label}: dist=${dist.toFixed(4)} < need=${need.toFixed(4)}`,
                );
              }
            }
          }
        }
      }
    }
    return failures;
  }

  it('全部 40 張桌：同桌每位客人各自任取 1 道、2 道、髒盤＋小費，所有組合都不重疊、不超桌、不低於 0.72 倍', () => {
    const failures = tableLevels.flatMap((lv) => checkMixedStates(lv, ''));
    expect(failures, failures.join('\n')).toEqual([]);
  });

  it('5-2 新地圖提案（claude/shop-spaces-v1:docs/art/shops-v1/5-2_map.json）全部 3 張桌混合狀態都通過', () => {
    const base52 = LEVELS.find((l) => l.id === '5-2')!;
    // 來自 origin/claude/shop-spaces-v1:docs/art/shops-v1/5-2_map.json
    const proposedGrid = [
      '####E#D2=1###',
      '###,,,....3##',
      '#hth,,,....C#',
      '#,,,,h,a.=..F',
      '#,th,t,b.=..F',
      'L,h,,h,c....Y',
      '#,,,,,,W....=',
      '########=T==#',
    ];
    const proposed52: LevelDef = {
      ...base52,
      map: proposedGrid,
      tables: [
        { kind: 'cafe', at: [2, 2], size: [1, 1] },
        { kind: 'cafe', at: [5, 4], size: [1, 1] },
        { kind: 'cafe', at: [2, 4], size: [1, 1] },
      ],
      spawns: [
        [9, 1],
        [9, 2],
        [10, 4],
        [9, 5],
      ],
    };
    const failures = checkMixedStates(proposed52, '[5-2_map] ');
    expect(failures, failures.join('\n')).toEqual([]);
  });
});
