import { describe, expect, it } from 'vitest';
import { standCells } from '../../src/shared/grid.ts';
import { RAW_LEVELS } from '../../src/shared/levels/data.ts';
import { isUnlocked, LEVELS, levelById, levelsOf, nextLevel, VENUES } from '../../src/shared/levels/index.ts';
import { canReach, parseLevel } from '../../src/shared/levels/parse.ts';
import type { LevelDef, StationKind } from '../../src/shared/levels/types.ts';
import { INGREDIENTS, ingredientOf, isCut, parsePart, recipeOf } from '../../src/shared/recipes.ts';
import { Game } from '../../src/shared/sim/game.ts';

const CREWS = [1, 2, 3, 4];
/** 半場前後會點到的所有菜 */
const dishesOf = (l: LevelDef) => [...new Set([...l.cycle, ...(l.change?.orderCycle ?? [])].flat())];

describe('關卡資料', () => {
  it('三個場地各六關，編號就是「場地-第幾關」', () => {
    expect(LEVELS).toHaveLength(18);
    VENUES.forEach((v, n) => {
      const levels = levelsOf(v.id);
      expect(levels.map((l) => l.id)).toEqual([1, 2, 3, 4, 5, 6].map((i) => `${n + 1}-${i}`));
      levels.forEach((l, i) => {
        expect(levelById(l.id)).toBe(l);
        expect(l.index).toBe(i + 1);
        expect(nextLevel(l.id)).toBe(levels[i + 1]?.id ?? null);
      });
    });
  });

  it('解鎖：過一星或失敗兩次開下一關；下一個場地要先過前一個場地的第 2 關', () => {
    const open = (stars: Record<string, number>, fails: Record<string, number> = {}) =>
      LEVELS.filter((l) => isUnlocked(l, stars, fails)).map((l) => l.id);
    expect(open({})).toEqual(['1-1']);
    expect(open({ '1-1': 1 })).toEqual(['1-1', '1-2']);
    expect(open({}, { '1-1': 1 })).toEqual(['1-1']);
    expect(open({}, { '1-1': 2 })).toEqual(['1-1', '1-2']);
    expect(open({ '1-1': 1, '1-2': 1 })).toEqual(['1-1', '1-2', '1-3', '2-1']);
    expect(open({ '2-2': 1 })).toContain('3-1');
  });

  describe.each(LEVELS.map((l, i) => [l.id, l, RAW_LEVELS[i]!] as const))('%s', (_, level, raw) => {
    const map = parseLevel(level);
    const has = (kind: StationKind, item?: string) =>
      map.stations.filter((s) => s.kind === kind && (!item || s.item === item));

    it('地圖大小和關卡檔一致，每個畫面不超過 13×8，時間是 3 或 4 分鐘', () => {
      expect([map.grid.w, map.grid.h]).toEqual(raw.size);
      const screens = level.screens ?? [[0, 0, map.grid.w, map.grid.h]];
      for (const [, , sw, sh] of screens) {
        expect(sw).toBeLessThanOrEqual(13);
        expect(sh).toBeLessThanOrEqual(8);
      }
      expect([180, 240]).toContain(level.seconds);
      expect(map.spawns).toHaveLength(4);
    });

    it('每道菜需要的食材、工作站都有', () => {
      for (const kind of ['trash', 'counter', 'plates'] as const) expect(has(kind).length).toBeGreaterThan(0);
      if (level.service === 'table') {
        expect(has('table').length).toBeGreaterThan(0);
        expect(has('chair').length).toBeGreaterThan(0);
        expect(map.entrance).toBeDefined();
      } else {
        expect(has('serve').length).toBeGreaterThan(0);
        expect(level.lane?.length ?? 0).toBeGreaterThanOrEqual(2);
        expect(level.stand?.length).toBe(5);
      }
      // 要洗的關卡要有水槽
      if (level.wash) expect(has('sink').length).toBeGreaterThan(0);
      for (const r of dishesOf(level)) {
        expect(level.work[r], `${r} 要有工作量`).toBeGreaterThan(0);
        for (const part of recipeOf(r).parts) {
          const { process, item } = parsePart(part);
          if (process) expect(has('stove', process).length, `${r} 要有 ${process}`).toBeGreaterThan(0);
          expect(has('box', ingredientOf(item)).length, `${r} 要有 ${item}`).toBeGreaterThan(0);
          expect(INGREDIENTS[ingredientOf(item)]).toBeTruthy();
          if (isCut(item)) expect(has('board').length).toBeGreaterThan(0);
        }
      }
    });

    it('箱子裡的食材菜單都用得到', () => {
      const used = dishesOf(level).flatMap((r) =>
        recipeOf(r).parts.map((p) => ingredientOf(parsePart(p).item)),
      );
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
