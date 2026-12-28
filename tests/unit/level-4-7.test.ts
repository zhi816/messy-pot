import { describe, expect, it } from 'vitest';
import scoring from '../../docs/design/scoring.v1.json' with { type: 'json' };
import catalog from '../../docs/levels/data/catalog.json' with { type: 'json' };
import { coachLine, partName, partSteps } from '../../src/client/play/model/hud.ts';
import { heldPic, levelPics } from '../../src/client/play/model/pictures.ts';
import { TICK_HZ } from '../../src/shared/config.ts';
import type { Json } from '../../src/shared/entities.ts';
import { isOpen, levelById } from '../../src/shared/levels/index.ts';
import { isSoon } from '../../src/shared/levels/release.ts';
import {
  ingredientOf,
  isBreaded,
  isCut,
  mixParts,
  parsePart,
  priceOf,
  pricePart,
  recipeOf,
  splitMix,
} from '../../src/shared/recipes.ts';
import { cookTicks, heatState, Menu } from '../../src/shared/sim/cooking.ts';
import { Game } from '../../src/shared/sim/game.ts';
import { RULES } from '../../src/shared/sim/rules.ts';
import { play } from '../helpers/play.ts';

const lv47 = levelById('4-7')!;

describe('樣品關 4-7：鎖定狀態與 4-1～4-6 零變動隔離', () => {
  it('4-7 存在且在預設測試版維持鎖定（RELEASE.soon）', () => {
    expect(lv47).toBeDefined();
    expect(lv47.name).toBe('金黃雙烤爐');
    expect(lv47.seconds).toBe(180);
    expect(isSoon('4-7')).toBe(true);
    expect(isOpen(lv47, {}, {})).toBe(false);
    expect(isOpen(lv47, { '4-6': 3 }, {})).toBe(false);
  });

  it('4-1～4-6 玩法、合成規則、烤爐秒數與單價完全不受影響', () => {
    expect(priceOf(recipeOf('margherita'))).toBe(45);
    expect(priceOf(recipeOf('mushroom-pizza'))).toBe(60);
    expect(priceOf(recipeOf('bacon-pizza'))).toBe(60);
    expect(priceOf(recipeOf('cola'))).toBe(10);
    expect(cookTicks('bake', 'dough&mozzarella+&tomato+')).toBe(10 * TICK_HZ);

    for (const id of ['4-1', '4-2', '4-3', '4-4', '4-5', '4-6']) {
      const lv = levelById(id)!;
      const menu = new Menu(lv);
      // 4-1～4-6 生麵糰直接放料，不可空烤生麵糰，也不接受預烤餅底
      expect(menu.canCombine('dough', 'tomato+'), id).toBe('dough&tomato+');
      expect(menu.canCombine('dough&tomato+', 'mozzarella+'), id).toBe('dough&mozzarella+&tomato+');
      expect(menu.canCombine('bake(dough)', 'tomato+'), id).toBeNull();
      expect(menu.canCook('bake', 'dough'), id).toBe(0);
      expect(menu.isIncomplete('bake', 'dough'), id).toBe(true);
      expect(menu.canCook('bake', 'dough&mozzarella+&tomato+'), id).toBe(1);
    }
  });
});

describe('§5 必補 #1：recipes.ts 與 levels.py 雙端計價完全一致（含預烤 +5）', () => {
  it('雙烤披薩定價正確（瑪格麗特 50、蘑菇 65）', () => {
    expect(priceOf(recipeOf('parbaked-margherita'))).toBe(50);
    expect(priceOf(recipeOf('parbaked-mushroom-pizza'))).toBe(65);
    expect(pricePart('bake(bake(dough)&mozzarella+&tomato+)')).toBe(50);
    expect(pricePart('bake(bake(dough)&mozzarella+&mushroom+&tomato+)')).toBe(65);
  });

  it('catalog.json 全部食譜與 levels.py price(r) 公式價差為 0', () => {
    const pyPrice = (r: { parts: { steps: string[] }[]; cook?: string }) =>
      r.parts.reduce((s, p) => s + scoring.price.perIngredient + scoring.price.perStep * p.steps.length, 0) +
      (r.cook ? scoring.price.perStep : 0);

    for (const [id, raw] of Object.entries(catalog.recipes)) {
      expect(priceOf(recipeOf(id)), id).toBe(pyPrice(raw as { parts: { steps: string[] }[]; cook?: string }));
    }
  });
});

describe('§5 必補 #2：bake(dough) 四階段半成品全函式拆解與圖示／教學驗證', () => {
  const S1 = 'dough';
  const S2 = 'bake(dough)';
  const S3 = 'bake(dough)&mozzarella+&tomato+';
  const S4 = 'bake(bake(dough)&mozzarella+&tomato+)';

  it('recipes.ts：parsePart / ingredientOf / isCut / isBreaded / splitMix / mixParts', () => {
    expect(parsePart(S1)).toEqual({ process: null, item: 'dough' });
    expect(parsePart(S2)).toEqual({ process: 'bake', item: 'dough' });
    expect(parsePart(S3)).toEqual({ process: null, item: S3 });
    expect(parsePart(S4)).toEqual({ process: 'bake', item: S3 });

    expect(ingredientOf(S1)).toBe('dough');
    expect(ingredientOf(S2)).toBe('dough');
    expect(isCut(S2)).toBe(false);
    expect(isBreaded(S2)).toBe(false);
    expect(splitMix(S3)).toEqual(['bake(dough)', 'mozzarella+', 'tomato+']);
    expect(mixParts('bake(dough)', ['tomato+', 'mozzarella+'])).toBe(S3);
  });

  it('cooking.ts Menu：4-7 生麵糰不可直接鋪料，預烤後才可鋪料並二烤', () => {
    const menu = new Menu(lv47);
    expect(menu.canCook('bake', S1)).toBe(1);
    expect(menu.isIncomplete('bake', S1)).toBe(false);
    expect(menu.canCombine(S1, 'tomato+')).toBeNull();

    expect(menu.canCook('bake', S2)).toBe(0);
    expect(menu.isIncomplete('bake', S2)).toBe(true);
    expect(menu.canCombine(S2, 'tomato+')).toBe('bake(dough)&tomato+');
    expect(menu.canCombine('bake(dough)&tomato+', 'mozzarella+')).toBe(S3);
    expect(menu.isIncomplete('bake', 'bake(dough)&tomato+')).toBe(true);

    expect(menu.canCook('bake', S3)).toBe(1);
    expect(menu.canCombine(S4, 'mushroom+')).toBeNull();
    expect(menu.dishOf([S4])).toBe('parbaked-margherita');
  });

  it('pictures.ts：heldPic 區分生麵糰／預烤餅底／成品，且全部預先收錄於 levelPics', () => {
    const ready = new Set(levelPics(lv47, [{ who: 1 }]));
    const pic1 = heldPic({ t: 'food', p: S1 }, lv47);
    const pic2 = heldPic({ t: 'food', p: S2 }, lv47);
    const pic3 = heldPic({ t: 'food', p: S3 }, lv47);
    const pic4 = heldPic({ t: 'food', p: S4 }, lv47);

    expect(pic1).toBe('raw:dough');
    expect(pic2).toBe('raw:bake(dough)');
    expect(pic3).toBe('raw:bake(dough)');
    expect(pic4).toBe('parbaked-margherita');
    for (const pic of [pic1, pic2, pic3, pic4]) {
      expect(ready, pic).toContain(pic);
    }
  });

  it('hud.ts：partName / partSteps / coachLine 不會露出原始 bake(dough) 字串', () => {
    expect(partName(S2)).toBe('預烤餅底');
    expect(partName(S3)).toBe('預烤餅底＋切好的莫札瑞拉＋切好的番茄');
    expect(partName(S4)).toContain('預烤餅底');

    const steps = partSteps('parbaked-margherita');
    expect(steps[0]).toEqual({ item: 'dough', name: '麵團', steps: ['烤'] });
    expect(steps[1]).toEqual({ item: 'tomato', name: '番茄', steps: ['切'] });
    expect(steps[2]).toEqual({ item: 'mozzarella', name: '莫札瑞拉', steps: ['切', '烤'] });

    const teach47 = { ...lv47, teach: true };
    const mkEnts = (held?: Json): ReadonlyMap<string, Json> =>
      new Map<string, Json>([
        ['g', { t: 0, s: 0, n: 0, served: 0 } as unknown as Json],
        ['c0', { x: 512, y: 512, ...(held ? { h: held } : {}) } as unknown as Json],
      ]);
    const lineEmpty = coachLine(mkEnts(), teach47, 0);
    const lineRaw = coachLine(mkEnts({ t: 'food', p: 'dough' }), teach47, 0);
    const linePar = coachLine(mkEnts({ t: 'food', p: 'bake(dough)' }), teach47, 0);
    for (const line of [lineEmpty, lineRaw, linePar]) {
      expect(line).toBeTruthy();
      expect(line).not.toContain('bake(dough)');
    }
    expect(lineRaw).toContain('烤箱');
  });
});

describe('§5 必補 #3：cookTicks 與 game.ts stepHeat 共用兩段秒數（5s / 6s / 10s）', () => {
  it('cookTicks 與 heatState 依內容精準切換 done / warn / burnt', () => {
    expect(cookTicks('bake', 'dough')).toBe(5 * TICK_HZ);
    expect(cookTicks('bake', 'bake(dough)&mozzarella+&tomato+')).toBe(6 * TICK_HZ);
    expect(cookTicks('bake', 'dough&mozzarella+&tomato+')).toBe(10 * TICK_HZ);
    expect(cookTicks('pour', 'cup')).toBe(4 * TICK_HZ);

    // 空餅底 5s
    expect(heatState('bake', { p: 'dough', s: 1, k: 0 }, 5 * TICK_HZ - 1)).toBe('cooking');
    expect(heatState('bake', { p: 'dough', s: 1, k: 0 }, 5 * TICK_HZ)).toBe('done');
    expect(heatState('bake', { p: 'dough', s: 1, k: 0 }, 5 * TICK_HZ + RULES.warnTicks)).toBe('warn');
    expect(heatState('bake', { p: 'dough', s: 1, k: 0 }, 5 * TICK_HZ + RULES.burnTicks)).toBe('burnt');

    // 鋪料回爐 6s
    const topped = 'bake(dough)&mozzarella+&tomato+';
    expect(heatState('bake', { p: topped, s: 1, k: 0 }, 6 * TICK_HZ - 1)).toBe('cooking');
    expect(heatState('bake', { p: topped, s: 1, k: 0 }, 6 * TICK_HZ)).toBe('done');
    expect(heatState('bake', { p: topped, s: 1, k: 0 }, 6 * TICK_HZ + RULES.warnTicks)).toBe('warn');
    expect(heatState('bake', { p: topped, s: 1, k: 0 }, 6 * TICK_HZ + RULES.burnTicks)).toBe('burnt');
  });

  it('Game.stepHeat() 在精準的 5s 與 6s 觸發 cooked 與 warn 事件', () => {
    const game = new Game(lv47, 1);
    game.addChef(0);
    const oven = game.map.stations.find((s) => s.kind === 'stove' && s.item === 'bake')!;

    // 第 1 烤：空餅底 5s
    const st = game.kitchen.at(oven.id);
    const start1 = game.tick;
    st.cook = { p: 'dough', s: 1, k: start1 };
    let cooked1 = -1;
    let warn1 = -1;
    for (let i = 0; i < 12 * TICK_HZ; i++) {
      game.step();
      for (const e of game.takeEvents()) {
        if (e.e === 'cooked') cooked1 = game.tick - start1;
        if (e.e === 'warn') warn1 = game.tick - start1;
      }
    }
    expect(cooked1).toBe(5 * TICK_HZ);
    expect(warn1).toBe(5 * TICK_HZ + RULES.warnTicks);

    // 第 2 烤：鋪料回爐 6s
    const start2 = game.tick;
    st.cook = { p: 'bake(dough)&mozzarella+&tomato+', s: 1, k: start2 };
    let cooked2 = -1;
    let warn2 = -1;
    for (let i = 0; i < 13 * TICK_HZ; i++) {
      game.step();
      for (const e of game.takeEvents()) {
        if (e.e === 'cooked') cooked2 = game.tick - start2;
        if (e.e === 'warn') warn2 = game.tick - start2;
      }
    }
    expect(cooked2).toBe(6 * TICK_HZ);
    expect(warn2).toBe(6 * TICK_HZ + RULES.warnTicks);
  });
});

describe('§5 必補 #4：Bot 完整兩段烤流程模擬（1P / 2P 可穩定拿 3★）', () => {
  it('1P 與 2P 熟練停頓（p20）皆能完成兩段烤並達 3★', { timeout: 20_000 }, () => {
    for (const crew of [1, 2]) {
      const res = play(lv47, crew, { pause: 20 });
      const s3 = lv47.stars![String(crew)]![2]!;
      expect(res.summary.score, `${crew}P score`).toBeGreaterThanOrEqual(s3);
      expect(res.events.filter((e) => e.e === 'serve').length, `${crew}P served`).toBeGreaterThan(0);
    }
  });
});
