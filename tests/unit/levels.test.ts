import { afterEach, describe, expect, it } from 'vitest';
import { boardView } from '../../src/client/play/model/hud.ts';
import { TICK_HZ } from '../../src/shared/config.ts';
import { standCells } from '../../src/shared/grid.ts';
import { RAW_LEVELS } from '../../src/shared/levels/data.ts';
import {
  isOpen,
  isUnlocked,
  LEVELS,
  levelById,
  levelsOf,
  nextAfter,
  nextLevel,
  VENUES,
} from '../../src/shared/levels/index.ts';
import { canReach, parseLevel } from '../../src/shared/levels/parse.ts';
import { isSoon, RELEASE } from '../../src/shared/levels/release.ts';
import type { LevelDef, StationKind } from '../../src/shared/levels/types.ts';
import { INGREDIENTS, ingredientOf, isCut, parsePart, recipeOf, splitMix } from '../../src/shared/recipes.ts';
import { Game } from '../../src/shared/sim/game.ts';

const CREWS = [1, 2, 3, 4];
/** 半場前後會點到的所有菜 */
const dishesOf = (l: LevelDef) => [...new Set([...l.cycle, ...(l.change?.orderCycle ?? [])].flat())];

const SOON = ['3-1', '3-2', '3-3', '3-4', '3-5', '3-6'];
const TEST_BUILD = { ...RELEASE };

describe('測試版先開哪些關（ADR-0048）', () => {
  afterEach(() => {
    Object.assign(RELEASE, TEST_BUILD);
  });
  const open = (stars: Record<string, number> = {}) =>
    LEVELS.filter((l) => isOpen(l, stars, {})).map((l) => l.id);

  it('鎖住的編號都是真的關卡；其餘 24 關新玩家直接能選（0.1.5.3 解鎖 1/2 主題）', () => {
    expect([...RELEASE.soon].sort()).toEqual(SOON);
    expect(RELEASE.soon.filter((id) => !levelById(id))).toEqual([]);
    expect(open()).toEqual([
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
      '1-1',
      '1-2',
      '1-3',
      '1-4',
      '1-5',
      '1-6',
      '2-1',
      '2-2',
      '2-3',
      '2-4',
      '2-5',
      '2-6',
    ]);
    expect(open()).toHaveLength(24);
  });

  it('以前過關的紀錄也打不開鎖住的關', () => {
    expect(open(Object.fromEntries(LEVELS.map((l) => [l.id, 3])))).toHaveLength(24);
  });

  it('下一關跳過鎖住的；後面都鎖住就沒有下一關', () => {
    expect(nextLevel('4-1')).toBe('4-2');
    expect(nextLevel('4-2')).toBe('4-3');
    expect(nextLevel('4-3')).toBe('4-4');
    expect(nextLevel('4-6')).toBeNull();
    expect(nextLevel('5-1')).toBe('5-2');
    expect(nextLevel('5-2')).toBe('5-3');
    expect(nextLevel('5-3')).toBe('5-4');
    expect(nextLevel('5-4')).toBe('5-5');
    expect(nextLevel('5-5')).toBe('5-6');
    expect(nextLevel('5-6')).toBeNull();
    expect(nextLevel('1-1')).toBe('1-2');
    expect(nextLevel('1-6')).toBeNull();
    expect(nextLevel('2-1')).toBe('2-2');
    expect(nextLevel('2-6')).toBeNull();
    expect(nextLevel('3-1')).toBeNull();
    Object.assign(RELEASE, { soon: ['2-3'] });
    expect(nextLevel('2-2')).toBe('2-4');
  });

  it('結算下一關只認緊接的下一號：最後一關沒有，下一關鎖著不跳關（問題 63）', () => {
    expect(nextAfter('4-1')).toBe('4-2');
    expect(nextAfter('4-5')).toBe('4-6');
    expect(nextAfter('4-6')).toBeNull();
    expect(nextAfter('5-5')).toBe('5-6');
    expect(nextAfter('5-6')).toBeNull();
    Object.assign(RELEASE, { soon: [...SOON, '4-2'] });
    expect(nextAfter('4-1')).toBeNull();
    expect(nextLevel('4-1')).toBe('4-3'); // 預載用的 nextLevel 照舊跳過鎖住的
  });

  it('做好一關就從名單拿掉，那一關馬上能選', () => {
    Object.assign(RELEASE, { soon: SOON.filter((id) => id !== '3-5') });
    expect(isSoon('3-5')).toBe(false);
    expect(open()).toContain('3-5');
    expect(open()).toHaveLength(25);
  });

  it('切回正式版：一關一關解鎖，下一關照順序', () => {
    Object.assign(RELEASE, { openAll: false, soon: [] });
    expect(open()).toEqual(['4-1']);
    expect(open({ '4-1': 1 })).toEqual(['4-1', '4-2']);
    for (const l of LEVELS) expect(nextLevel(l.id)).toBe(levelsOf(l.venue)[l.index]?.id ?? null);
  });
});

describe('關卡資料', () => {
  it('五個場地各六關，編號維持既定場地編號', () => {
    expect(LEVELS).toHaveLength(30);
    expect(VENUES.map((v) => v.id)).toEqual([
      'corner-pizza',
      'bay-buffet',
      'alley-diner',
      'breakfast-shop',
      'granny-buffet',
    ]);
    const prefix = {
      'corner-pizza': 4,
      'bay-buffet': 5,
      'alley-diner': 1,
      'breakfast-shop': 2,
      'granny-buffet': 3,
    } as const;
    for (const v of VENUES) {
      const levels = levelsOf(v.id);
      expect(levels.map((l) => l.id)).toEqual([1, 2, 3, 4, 5, 6].map((i) => `${prefix[v.id]}-${i}`));
      levels.forEach((l, i) => {
        expect(levelById(l.id)).toBe(l);
        expect(l.index).toBe(i + 1);
      });
    }
  });

  it('解鎖：過一星或失敗兩次開下一關；下一個場地要先過前一個場地的第 2 關；已有紀錄保持開啟', () => {
    const open = (stars: Record<string, number>, fails: Record<string, number> = {}) =>
      LEVELS.filter((l) => isUnlocked(l, stars, fails)).map((l) => l.id);
    expect(open({})).toEqual(['4-1']);
    expect(open({ '4-1': 1 })).toEqual(['4-1', '4-2']);
    expect(open({}, { '4-1': 1 })).toEqual(['4-1']);
    expect(open({}, { '4-1': 2 })).toEqual(['4-1', '4-2']);
    expect(open({ '4-1': 1, '4-2': 1 })).toEqual(['4-1', '4-2', '4-3', '5-1']);
    expect(open({ '5-2': 1 })).toContain('1-1');
    expect(open({ '1-2': 1 })).toContain('2-1');
    expect(open({ '2-2': 1 })).toContain('3-1');
    // 老玩家已過關的關卡不能被鎖住；未過關只在朋友房間失敗 1 次也不會提前解鎖
    expect(open({ '1-1': 1 })).toEqual(expect.arrayContaining(['4-1', '1-1', '1-2']));
    expect(open({}, { '4-2': 1 })).toEqual(['4-1']);
  });

  describe.each(LEVELS.map((l, i) => [l.id, l, RAW_LEVELS[i]!] as const))('%s', (_, level, raw) => {
    const map = parseLevel(level);
    const has = (kind: StationKind, item?: string) =>
      map.stations.filter((s) => s.kind === kind && (!item || s.item === item));

    it('地圖大小和關卡檔一致，每個畫面不超過限制（一般 13×9、1-x／2-x 重設計新圖 16×9），時間是 3 或 4 分鐘，第 5 關 5 分、第 6 關 5 分半', () => {
      expect([map.grid.w, map.grid.h]).toEqual(raw.size);
      const maxW = /^(1|2)-/.test(level.id) ? 16 : 13;
      const screens = level.screens ?? [[0, 0, map.grid.w, map.grid.h]];
      for (const [, , sw, sh] of screens) {
        expect(sw).toBeLessThanOrEqual(maxW);
        expect(sh).toBeLessThanOrEqual(9);
      }
      // 問題 105：每家店第 5 關 300 秒、第 6 關 330 秒，第 1～4 關不變
      const long = { 5: 300, 6: 330 }[level.index];
      if (long) expect(level.seconds).toBe(long);
      else expect([180, 240]).toContain(level.seconds);
      expect(map.spawns).toHaveLength(4);
    });

    it('開場出生點不在同一直排的相鄰兩格，前面的人不蓋住後面的人（問題 47）', () => {
      for (const crew of CREWS) {
        const spawns = level.spawns.slice(0, crew);
        expect(new Set(spawns.map(([x, y]) => `${x},${y}`)).size).toBe(crew);
        for (let i = 0; i < spawns.length; i++) {
          for (let j = i + 1; j < spawns.length; j++) {
            const [ax, ay] = spawns[i]!;
            const [bx, by] = spawns[j]!;
            expect(
              ax === bx && Math.abs(ay - by) === 1,
              `${level.id} 第 ${i + 1}、${j + 1} 位出生點同直排相鄰`,
            ).toBe(false);
          }
        }
      }
    });

    it('每道菜需要的食材、工作站都有', () => {
      const needsPlates = dishesOf(level).some((r) => {
        const c = recipeOf(r).container;
        return c !== null && c !== 'bowl';
      });
      for (const kind of needsPlates
        ? (['trash', 'counter', 'plates'] as const)
        : (['trash', 'counter'] as const))
        expect(has(kind).length, `${level.id} ${kind}`).toBeGreaterThan(0);
      if (level.service === 'table' || level.service === 'buffet') {
        expect(has('table').length).toBeGreaterThan(0);
        expect(has('chair').length).toBeGreaterThan(0);
        expect(map.entrance).toBeDefined();
      } else {
        expect(has('serve').length).toBeGreaterThan(0);
        expect(level.lane?.length ?? 0).toBeGreaterThanOrEqual(2);
        expect(level.stand?.length).toBe(5);
      }
      if (level.service === 'buffet') {
        const offered = new Set([
          ...Object.values(level.buffet ?? {}).map((b) => b.dish),
          ...Object.values(level.change?.buffet ?? {}).map((b) => b.dish),
        ]);
        for (const r of dishesOf(level)) {
          if (recipeOf(r).dispense) continue;
          expect(offered.has(r), `${r} 要有 buffet 餐檯`).toBe(true);
        }
      }
      // 要洗的關卡要有水槽
      if (level.wash) expect(has('sink').length).toBeGreaterThan(0);
      for (const r of dishesOf(level)) {
        const def = recipeOf(r);
        expect(level.work[r], `${r} 要有工作量`).toBeGreaterThan(0);
        if (def.dispense) {
          expect(
            has('dispenser').some((s) => (s.items?.includes(r) ?? false) || s.item === r),
            `${r} 要有 dispenser`,
          ).toBe(true);
          continue;
        }
        for (const part of def.parts) {
          const { process, item } = parsePart(part);
          if (process) expect(has('stove', process).length, `${r} 要有 ${process}`).toBeGreaterThan(0);
          const inCooler =
            (level.stock?.pairs.some((p) => p.item === r) ?? false) && has('cooler').length > 0;
          if (def.container === 'bowl') expect(has('bowls').length, `${r} 要有碗架`).toBeGreaterThan(0);
          for (const piece of splitMix(item)) {
            if (!inCooler)
              expect(has('box', ingredientOf(piece)).length, `${r} 要有 ${piece}`).toBeGreaterThan(0);
            expect(INGREDIENTS[ingredientOf(piece)]).toBeTruthy();
            if (isCut(piece)) expect(has('board').length).toBeGreaterThan(0);
          }
        }
      }
    });

    it('箱子裡的食材菜單都用得到', () => {
      const used = dishesOf(level).flatMap((r) => {
        const def = recipeOf(r);
        if (def.dispense) return [];
        return def.parts.flatMap((p) => splitMix(parsePart(p).item).map(ingredientOf));
      });
      for (const box of has('box')) expect(used).toContain(box.item);
    });

    it.each(CREWS)('%i 人開場：每個工作站都有人走得到', (crew) => {
      const game = new Game(level, crew);
      const spawns = Array.from({ length: crew }, (_v, i) => game.map.spawns[i]!);
      for (const s of game.map.stations) {
        if (s.kind === 'entrance' || standCells(game.map.grid, s.cell).length === 0) continue;
        expect(
          spawns.some((c) => canReach(game.map, c, s)),
          `${s.kind} ${s.x},${s.y}`,
        ).toBe(true);
      }
    });
  });
});

describe('開放中的關卡，開工後時間會走、客人會來（問題 21）', () => {
  const cases = LEVELS.filter((l) => !isSoon(l.id)).flatMap((l) =>
    CREWS.map((crew) => [l.id, crew, l] as const),
  );
  it('二十四關都有測到（0.1.5.3）', () => {
    expect(cases).toHaveLength(24 * CREWS.length);
  });
  it.each(cases)('%s，%i 人：什麼都不做，時間照走、新客人照來', (_, crew, level) => {
    const game = new Game(level, crew);
    for (let seat = 0; seat < crew; seat++) game.addChef(seat);
    const clock = () => boardView(new Map(Object.entries(game.entities())), game.tick, level)?.seconds;
    expect(clock()).toBe(level.seconds);
    // 披薩館/自助餐開店先備料（問題 13）：備料結束前沒有客人，之後才進門
    expect(Object.keys(game.entities()).some((k) => /^o\d/.test(k))).toBe(false);
    let guests = 0;
    let queued = 0;
    for (let sec = 1; sec <= 90; sec++) {
      for (let n = 0; n < TICK_HZ; n++) {
        game.step();
        guests += game.takeEvents().filter((e) => e.e === 'order').length;
      }
      queued = Math.max(queued, Object.keys(game.entities()).filter((k) => /^h\d+$/.test(k)).length);
      expect(clock()).toBe(level.seconds - sec);
    }
    expect(guests + queued).toBeGreaterThanOrEqual(1);
  });
});
