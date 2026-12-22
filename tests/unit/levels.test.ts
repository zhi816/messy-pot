import { describe, expect, it } from 'vitest';
import type { Json } from '../../src/shared/entities.ts';
import { cellOf, standCells } from '../../src/shared/grid.ts';
import {
  isUnlocked,
  LEVELS,
  levelById,
  levelNumber,
  levelsOf,
  nextLevel,
  VENUES,
} from '../../src/shared/levels/index.ts';
import { canReach, parseLevel } from '../../src/shared/levels/parse.ts';
import type { LevelDef, StationKind } from '../../src/shared/levels/types.ts';
import {
  INGREDIENTS,
  type IngredientId,
  ingredientOf,
  isCut,
  parsePart,
  recipeById,
} from '../../src/shared/recipes.ts';
import { isWare } from '../../src/shared/sim/cooking.ts';
import { Game } from '../../src/shared/sim/game.ts';
import { RULES, TIER_NAMES } from '../../src/shared/sim/rules.ts';
import type { Item } from '../../src/shared/sim/types.ts';
import { play } from '../helpers/play.ts';

const CREWS = [1, 2, 3, 4];

describe('關卡資料', () => {
  it('編號不重複，每一關都屬於一個場地，數量不超過預定', () => {
    expect(new Set(LEVELS.map((l) => l.id)).size).toBe(LEVELS.length);
    for (const l of LEVELS) {
      expect(levelById(l.id)).toBe(l);
      expect(l.id).toMatch(/^[a-z]+(-[a-z]+)*$/);
    }
    for (const v of VENUES) {
      const levels = levelsOf(v.id);
      expect(levels.length).toBeGreaterThan(0);
      expect(levels.length).toBeLessThanOrEqual(v.slots);
      expect(v.slots).toBeGreaterThanOrEqual(6);
      levels.forEach((l, i) => {
        expect(levelNumber(l)).toBe(i + 1);
        expect(nextLevel(l.id)).toBe(levels[i + 1]?.id ?? null);
      });
    }
  });

  it('每個場地第 1 關都開著；拿到一星或失敗兩次才開下一關，不影響別的場地', () => {
    const open = (stars: Record<string, number>, fails: Record<string, number> = {}) =>
      LEVELS.filter((l) => isUnlocked(l, stars, fails)).map((l) => l.id);
    const first = VENUES.map((v) => levelsOf(v.id)[0]!.id);
    expect(open({})).toEqual(first);
    const [a, b] = levelsOf('bistro') as [LevelDef, LevelDef];
    expect(open({ [a.id]: 1 }).filter((id) => !first.includes(id))).toEqual([b.id]);
    expect(open({}, { [a.id]: 1 })).toEqual(first);
    expect(open({}, { [a.id]: 2 })).toContain(b.id);
  });

  describe.each(LEVELS.map((l) => [l.id, l] as const))('%s', (_, level) => {
    const map = parseLevel(level);
    const has = (kind: StationKind, item?: string) =>
      map.stations.filter((s) => s.kind === kind && (!item || s.item === item));

    it('大小適合手機橫向，時間與難度分級合理', () => {
      expect(map.grid.w).toBeLessThanOrEqual(14);
      expect(map.grid.h).toBeLessThanOrEqual(8);
      expect(TIER_NAMES[level.tier]).toBeTruthy();
      expect([180, 240]).toContain(level.seconds);
      for (const m of level.menu) expect(m.w).toBeGreaterThanOrEqual(level.batch ? 6 : 15);
    });

    it('每道菜需要的食材、工作站都有', () => {
      const trays = has('serve').filter((s) => s.item);
      for (const kind of ['trash', 'counter', trays.length > 0 ? 'serve' : 'plates'] as const)
        expect(has(kind).length).toBeGreaterThan(0);
      if (trays.length > 0) {
        // 自助餐：每道菜一格餐檯，不用盤子，所以一道菜只能有一份料
        const now = level.menu.filter((m) => m.share !== 0);
        expect(trays.map((s) => s.item).sort()).toEqual(now.map((m) => m.r).sort());
        for (const m of level.menu) expect(recipeById(m.r)!.parts).toHaveLength(1);
      } else expect(has('serve').length + has('table').length).toBeGreaterThan(0);
      // 桌子要夠四個人玩時的客人坐
      if (has('table').length > 0) expect(has('table').length).toBeGreaterThanOrEqual(RULES.limit(4));
      if (level.dirty) {
        expect(has('return')).toHaveLength(1);
        expect(has('sink').length).toBeGreaterThan(0);
      }
      for (const m of level.menu) {
        const recipe = recipeById(m.r)!;
        for (const part of recipe.parts) {
          const { ware, items } = parsePart(part);
          if (ware) expect(has('stove', ware).length, `${m.r} 要有 ${ware}`).toBeGreaterThan(0);
          for (const item of items) {
            expect(has('box', ingredientOf(item)).length, `${m.r} 要有 ${item}`).toBeGreaterThan(0);
            if (isCut(item)) {
              expect(has('board').length).toBeGreaterThan(0);
              expect(INGREDIENTS[ingredientOf(item) as IngredientId].cut).toBe(true);
            }
          }
        }
      }
    });

    it('箱子裡的食材菜單都用得到', () => {
      const used = level.menu.flatMap((m) =>
        recipeById(m.r)!.parts.flatMap((p) => parsePart(p).items.map(ingredientOf)),
      );
      for (const box of has('box')) expect(used).toContain(box.item);
    });

    it('一鍋的料不會是另一鍋的一部分（不然不知道什麼時候算料齊）', () => {
      const pots = [...new Set(level.menu.flatMap((m) => recipeById(m.r)!.parts))]
        .map(parsePart)
        .filter((p) => p.ware);
      for (const a of pots) {
        for (const b of pots) {
          if (a === b || a.ware !== b.ware) continue;
          expect(
            a.items.every((i) => b.items.includes(i)),
            `${a.items} ⊂ ${b.items}`,
          ).toBe(false);
        }
      }
    });

    it.each(CREWS)('%i 人開場：每個工作站都有人走得到', (crew) => {
      const game = new Game(level, crew);
      const spawns = Array.from({ length: crew }, (_v, i) => game.map.spawns[i]!);
      for (const s of game.map.stations) {
        if (s.kind === 'door' || standCells(game.map.grid, s.cell).length === 0) continue;
        expect(
          spawns.some((c) => canReach(game.map, c, s)),
          `${s.kind} ${s.x},${s.y}`,
        ).toBe(true);
      }
    });

    it('有爐子的那一側要有垃圾桶和檯面，燒焦了才清得掉', () => {
      const game = new Game(level, 2);
      for (const stove of game.map.stations.filter((s) => s.kind === 'stove')) {
        for (const { cell } of standCells(game.map.grid, stove.cell)) {
          for (const kind of ['trash', 'counter']) {
            const near = game.map.stations.some((s) => s.kind === kind && canReach(game.map, cell, s));
            expect(near, `爐子 ${stove.x},${stove.y} 旁要有 ${kind}`).toBe(true);
          }
        }
      }
    });
  });
});

/** 廚房裡所有盤子（含手上、髒的、還沒送回來的） */
function plateCount(game: Game): number {
  let n = 0;
  const add = (i: Item | null) => {
    if (i?.t === 'plate') n++;
  };
  for (const chef of game.chefs.values()) add(chef.hold);
  for (const s of game.map.stations) {
    const st = game.kitchen.at(s.id);
    add(st.i);
    if (s.kind === 'plates' || s.kind === 'return' || s.kind === 'sink') n += st.n;
  }
  return n + game.save().returning.length;
}

function wareCount(game: Game): number {
  let n = 0;
  for (const chef of game.chefs.values()) if (isWare(chef.hold)) n++;
  for (const st of game.kitchen.state.values()) if (isWare(st.i)) n++;
  return n;
}

describe('機器人試玩每一關（BENCHMARK §6 驗收：1–4 人都至少一星）', () => {
  const cases = LEVELS.flatMap((l) => CREWS.map((crew) => [l.id, crew, l] as const));
  it.each(cases)('%s，%i 人', (_, crew, level) => {
    let plates = -1;
    let wares = -1;
    const { game, summary, events } = play(level, crew, {
      inspect: (g) => {
        if (plates < 0) {
          plates = level.map.join('').includes('D') ? g.plan.plates : 0;
          wares = wareCount(g);
        }
        if (plateCount(g) !== plates)
          throw new Error(`tick ${g.tick}：盤子從 ${plates} 變成 ${plateCount(g)}`);
        if (wareCount(g) !== wares) throw new Error(`tick ${g.tick}：鍋子數量變了`);
      },
    });
    expect(game.over).toBe(true);
    expect(summary.stars).toBeGreaterThanOrEqual(1);
    const { dishes, tips, left, burnt } = summary.lines;
    expect(dishes + tips - left - burnt).toBe(summary.score);
    expect(events.filter((e) => e.e === 'serve')).toHaveLength(summary.served);
    expect(events.filter((e) => e.e === 'end')).toHaveLength(1);
  });

  it('四個人全程不動也會正常結束，分數是 0', () => {
    for (const level of LEVELS) {
      const game = new Game(level, 4);
      for (let i = 0; i < 4; i++) game.addChef(i);
      for (let i = 0; i < 15_000 && !game.over; i++) game.step();
      expect(game.over, level.id).toBe(true);
      expect(game.score).toBe(0);
      expect(game.summary().stars).toBe(0);
    }
  });
});

/** 固定種子的亂數，失敗時可以重現 */
function rng(seed: number): () => number {
  let s = seed;
  return () => {
    s = (Math.imul(s, 1103515245) + 12345) & 0x7fffffff;
    return s / 0x7fffffff;
  };
}

function mash(level: LevelDef, seed: number, ticks: number, reload: boolean): { game: Game; log: Json[] } {
  const random = rng(seed);
  let game = new Game(level, 4);
  for (let i = 0; i < 4; i++) game.addChef(i);
  const log: Json[] = [];
  const total = plateCount(game);
  for (let t = 0; t < ticks && !game.over; t++) {
    const seat = Math.floor(random() * 4);
    const pick = random();
    const back = Math.floor(random() * 12);
    if (pick < 0.12) {
      const s = game.map.stations[Math.floor(random() * game.map.stations.length)]!;
      game.interact(seat, s.id, game.tick - back);
    } else if (pick < 0.16) {
      const g = game.map.grid;
      game.move(seat, cellOf(g, Math.floor(random() * g.w), Math.floor(random() * g.h)), game.tick - back);
    } else if (pick < 0.165) game.halt(seat);
    else if (pick < 0.18) game.resume(seat);
    game.step();
    log.push(...(game.takeEvents() as unknown as Json[]));
    if (plateCount(game) !== total)
      throw new Error(`${level.id} seed ${seed} tick ${game.tick}：盤子數量變了`);
    for (const chef of game.chefs.values()) {
      if (!Number.isInteger(chef.m.x) || !Number.isInteger(chef.m.y)) throw new Error('位置不是整數');
    }
    if (reload && t % 97 === 0) game = Game.load(level, JSON.parse(JSON.stringify(game.save())));
  }
  return { game, log };
}

describe('亂按也不會壞', () => {
  it.each(LEVELS.map((l) => [l.id, l] as const))(
    '%s：四人亂點 4 分鐘，東西不會變多變少；中途存檔再載入結果相同',
    (_, level) => {
      for (const seed of [1, 2]) {
        const a = mash(level, seed, 4800, false);
        const b = mash(level, seed, 4800, true);
        expect(b.log).toEqual(a.log);
        expect(b.game.entities()).toEqual(a.game.entities());
      }
    },
  );
});
