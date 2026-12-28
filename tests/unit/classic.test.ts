import { describe, expect, it } from 'vitest';
import { partName, partSteps, toastOf, wareName } from '../../src/client/play/model/hud.ts';
import type { LevelDef } from '../../src/shared/levels/types.ts';
import { mixParts, priceOf, REUSABLE, recipeOf } from '../../src/shared/recipes.ts';
import { Game } from '../../src/shared/sim/game.ts';
import { RULES } from '../../src/shared/sim/rules.ts';
import { BURNT } from '../../src/shared/sim/types.ts';
import { Bench } from '../helpers/kitchen.ts';
import { play } from '../helpers/play.ts';

const why = (events: { e: string; x?: unknown }[]) =>
  events.filter((e) => e.e === 'nope').map((e) => (e.x as { why: string }).why);

/** 內用披薩＋沙拉＋可樂測試場地（桌邊、要洗盤、有火） */
const DINE_IN: LevelDef = {
  id: 't-dine',
  venue: 'alley-diner',
  index: 1,
  name: '內用披薩測試',
  blurb: '經典菜單測試',
  seconds: 180,
  map: ['#1=2=3=4=5#', 'C.........L', 'C..t...t..O', '=.........O', '=.........=', '#==D=W=T==#'],
  crates: { '1': 'dough', '2': 'tomato', '3': 'mozzarella', '4': 'mushroom', '5': 'bacon' },
  spawns: [
    [2, 3],
    [4, 3],
    [6, 3],
    [8, 3],
  ],
  service: 'table',
  container: 'plate',
  wash: true,
  fire: true,
  cycle: [
    ['tomato-cheese-salad'],
    ['bacon-cheese-salad'],
    ['margherita'],
    ['mushroom-pizza'],
    ['bacon-pizza'],
    ['cola'],
  ],
  work: {
    'tomato-cheese-salad': 20,
    'bacon-cheese-salad': 20,
    margherita: 35,
    'mushroom-pizza': 45,
    'bacon-pizza': 45,
    cola: 8,
  },
};

/** 外帶披薩盒＋可樂測試場地（櫃檯、披薩盒免洗） */
const TAKEOUT: LevelDef = {
  id: 't-takeout',
  venue: 'breakfast-shop',
  index: 1,
  name: '外帶披薩測試',
  blurb: '披薩盒測試',
  seconds: 180,
  map: ['#1=2=3=4=5#', 'C.........L', 'C.........O', '=.........W', '#==D=P=T==#'],
  crates: { '1': 'dough', '2': 'tomato', '3': 'mozzarella', '4': 'mushroom', '5': 'bacon' },
  spawns: [
    [2, 2],
    [4, 2],
    [6, 2],
    [8, 2],
  ],
  service: 'counter',
  container: 'box',
  wash: true,
  fire: true,
  cycle: [['margherita', 'cola'], ['mushroom-pizza'], ['bacon-pizza']],
  work: { margherita: 30, 'mushroom-pizza': 40, 'bacon-pizza': 40, cola: 6 },
};

/** 自訂即時飲料測試（只改關卡 dispensers 資料，不改程式） */
const CUSTOM_DISPENSER: LevelDef = {
  ...TAKEOUT,
  id: 't-custom-disp',
  cycle: [['cola']],
  dispensers: { L: ['cola'] },
};

/** 把一種料從箱子拿到砧板切好，回傳切好的東西在手上 */
function chopFromCrate(b: Bench, item: string): void {
  b.use(b.id('box', item));
  const board = b.id('board');
  b.use(board);
  b.use(board);
}

/** 組合並烤好一張披薩，結束時披薩留在烤箱裡等拿 */
function bakePizza(b: Bench, toppings: string[], reverse = false): string {
  const counter = b.id('counter');
  b.use(b.id('box', 'dough'));
  b.use(counter);
  const order = reverse ? [...toppings].reverse() : toppings;
  for (const t of order) {
    chopFromCrate(b, t);
    b.use(counter);
  }
  const oven = b.id('stove', 'bake');
  b.use(counter);
  const cooked = b.use(oven);
  expect(cooked.some((e) => e.e === 'cook')).toBe(true);
  b.run(RULES.cookTicks);
  return oven;
}

describe('經典菜單第一批（W2）：價錢與資料定義', () => {
  it('現有公式算出六道菜價錢，披薩盒標記免洗', () => {
    expect(priceOf(recipeOf('tomato-cheese-salad'))).toBe(30);
    expect(priceOf(recipeOf('bacon-cheese-salad'))).toBe(30);
    expect(priceOf(recipeOf('margherita'))).toBe(45);
    expect(priceOf(recipeOf('mushroom-pizza'))).toBe(60);
    expect(priceOf(recipeOf('bacon-pizza'))).toBe(60);
    expect(priceOf(recipeOf('cola'))).toBe(10);
    expect(REUSABLE.plate).toBe(true);
    expect(REUSABLE.pan).toBe(true);
    expect(REUSABLE.bag).toBe(false);
    expect(REUSABLE.box).toBe(false);
    expect(recipeOf('margherita').containers).toEqual(['plate', 'box']);
    expect(recipeOf('margherita').parts).toEqual([`bake(${mixParts('dough', ['tomato+', 'mozzarella+'])})`]);
  });

  it('HUD 文字與步驟正確，沒有殘留英文代號', () => {
    for (const id of [
      'tomato-cheese-salad',
      'bacon-cheese-salad',
      'margherita',
      'mushroom-pizza',
      'bacon-pizza',
      'cola',
    ]) {
      expect(partSteps(id).length).toBeGreaterThan(0);
      for (const s of partSteps(id)) expect(s.name).not.toMatch(/[a-z]/);
    }
    expect(partSteps('margherita').at(-1)!.steps).toContain('烤');
    expect(partName('dough&mozzarella+&tomato+')).toBe('麵團＋切好的莫札瑞拉＋切好的番茄');
    expect(partName('bake(dough&mozzarella+&tomato+)')).toBe('烤好的麵團＋切好的莫札瑞拉＋切好的番茄');
    expect(wareName('margherita')).toBe('盤子');
    expect(wareName('margherita', 'box')).toBe('披薩盒');
    expect(toastOf({ k: 1, e: 'nope', seat: 0, x: { why: 'incomplete' } }, 0, () => 'x')).toMatch(/組齊/);
  });
});

describe('經典菜單第一批（W2）：六道菜從拿食材到出餐', () => {
  it('番茄起司沙拉與培根起司沙拉：切完裝盤上桌', () => {
    const b = new Bench({ ...DINE_IN, cycle: [['tomato-cheese-salad'], ['bacon-cheese-salad']] });
    b.waitGuest();
    const t0 = b.orders[0]!.at!;
    b.use(t0); // 點餐
    chopFromCrate(b, 'tomato');
    b.use(b.id('plates'));
    const c = b.id('counter');
    b.use(c);
    chopFromCrate(b, 'mozzarella');
    b.use(c);
    b.use(c);
    expect(b.hold()).toEqual({ t: 'plate', c: ['mozzarella+', 'tomato+'] });
    const served1 = b.use(t0);
    expect(served1.some((e) => e.e === 'serve' && (e.x as { pay: number }).pay === 30)).toBe(true);

    // 下一位：培根起司沙拉
    b.run(400);
    const o2 = b.orders.find((o) => o.r[0] === 'bacon-cheese-salad');
    expect(o2).toBeDefined();
    b.use(o2!.at!);
    chopFromCrate(b, 'mozzarella');
    b.use(b.id('plates'));
    b.use(c);
    chopFromCrate(b, 'bacon');
    b.use(c);
    b.use(c);
    expect(b.hold()).toEqual({ t: 'plate', c: ['bacon+', 'mozzarella+'] });
    const served2 = b.use(o2!.at!);
    expect(served2.some((e) => e.e === 'serve' && (e.x as { pay: number }).pay === 30)).toBe(true);
  });

  it('瑪格麗特披薩：內用裝盤（吃完變髒盤）', () => {
    const b = new Bench({ ...DINE_IN, cycle: [['margherita']] });
    b.waitGuest();
    const table = b.orders[0]!.at!;
    b.use(table);
    const oven = bakePizza(b, ['tomato', 'mozzarella']);
    b.use(b.id('plates'));
    b.use(oven);
    expect(b.hold()).toEqual({ t: 'plate', c: ['bake(dough&mozzarella+&tomato+)'] });
    const served = b.use(table);
    expect(served.some((e) => e.e === 'serve' && (e.x as { pay: number }).pay === 45)).toBe(true);
    b.run(RULES.eatTicks + 5);
    expect(b.station(table).d).toBe(1);
  });

  it('瑪格麗特披薩：外帶裝披薩盒（用完即丟，不進水槽）', () => {
    const b = new Bench({ ...TAKEOUT, cycle: [['margherita']] });
    const startClean = b.game.kitchen.clean;
    const oven = bakePizza(b, ['tomato', 'mozzarella']);
    b.use(b.id('plates'));
    expect(b.game.kitchen.clean).toBe(startClean - 1);
    b.use(oven);
    const served = b.use(b.id('serve'));
    expect(served.some((e) => e.e === 'serve' && (e.x as { pay: number }).pay === 45)).toBe(true);
    expect(b.game.kitchen.clean).toBe(startClean);
    b.run(RULES.returnTicks + 20);
    expect(b.station(b.id('sink')).d ?? 0).toBe(0);
  });

  it('蘑菇披薩：配料順序不拘（先放蘑菇或先放番茄結果相同）', () => {
    const b1 = new Bench({ ...TAKEOUT, cycle: [['mushroom-pizza']] });
    const c1 = b1.id('counter');
    b1.use(b1.id('box', 'dough'));
    b1.use(c1);
    for (const t of ['tomato', 'mozzarella', 'mushroom']) {
      chopFromCrate(b1, t);
      b1.use(c1);
    }
    const built1 = b1.item(c1);

    const b2 = new Bench({ ...TAKEOUT, cycle: [['mushroom-pizza']] });
    const oven2 = bakePizza(b2, ['tomato', 'mozzarella', 'mushroom'], true);
    b2.use(b2.id('plates'));
    b2.use(oven2);
    expect(b2.hold()).toEqual({ t: 'plate', c: ['bake(dough&mozzarella+&mushroom+&tomato+)'] });
    expect(built1).toEqual({ t: 'food', p: 'dough&mozzarella+&mushroom+&tomato+' });
    const served = b2.use(b2.id('serve'));
    expect(served.some((e) => e.e === 'serve' && (e.x as { pay: number }).pay === 60)).toBe(true);
  });

  it('培根披薩：手上拿麵團去點砧板上的切料也能組合並完成出餐', () => {
    const b = new Bench({ ...TAKEOUT, cycle: [['bacon-pizza']] });
    const board = b.id('board');
    const c = b.id('counter');
    chopFromCrate(b, 'bacon');
    b.use(c);
    b.use(b.id('box', 'tomato'));
    b.use(board); // 切完留在砧板
    b.use(b.id('box', 'dough'));
    b.use(board); // 手上拿麵團直接疊起砧板上的番茄
    expect(b.hold()).toEqual({ t: 'food', p: 'dough&tomato+' });
    b.use(c); // 手上拿著 dough&tomato+ 點檯面上的培根，合成後留在手上
    expect(b.hold()).toEqual({ t: 'food', p: 'dough&bacon+&tomato+' });
    b.use(c); // 放回檯面
    chopFromCrate(b, 'mozzarella');
    b.use(c);
    expect(b.item(c)).toEqual({ t: 'food', p: 'dough&bacon+&mozzarella+&tomato+' });
    b.use(c);
    const oven = b.id('stove', 'bake');
    b.use(oven);
    b.run(RULES.cookTicks);
    b.use(b.id('plates'));
    b.use(oven);
    const served = b.use(b.id('serve'));
    expect(served.some((e) => e.e === 'serve' && (e.x as { pay: number }).pay === 60)).toBe(true);
  });

  it('可樂機點一下立即拿到並出餐，不影響現有 M 4 秒飲料機', () => {
    const b = new Bench({ ...CUSTOM_DISPENSER });
    b.waitGuest();
    const dispenser = b.id('dispenser');
    const take = b.use(dispenser);
    expect(take.some((e) => e.e === 'take' && (e.x as { p?: string }).p === 'cola')).toBe(true);
    expect(b.hold()).toEqual({ t: 'food', p: 'cola' });
    const served = b.use(b.id('serve'));
    expect(served.some((e) => e.e === 'serve' && (e.x as { pay: number }).pay === 10)).toBe(true);
    // 確認舊的 M 飲料機時間仍是 4 秒
    expect(RULES.pourTicks).toBe(4 * 20);
  });
});

describe('經典菜單第一批（W2）：錯誤與邊界', () => {
  it('疊錯料一律拒絕（未切、重複、非菜單、非底料）', () => {
    const b = new Bench({ ...TAKEOUT, cycle: [['margherita']] });
    const c = b.id('counter');
    b.use(b.id('box', 'dough'));
    b.use(c);

    // 1. 未切番茄放麵團上
    b.use(b.id('box', 'tomato'));
    expect(why(b.use(c))).toEqual(['wrong']);
    b.use(b.id('trash'));

    // 2. 非菜單料（培根不在只有瑪格麗特的菜單）
    chopFromCrate(b, 'bacon'); // 菜單沒有培根，連切都會被拒
    expect(b.hold()).toEqual({ t: 'food', p: 'bacon' });
    expect(why(b.use(c))).toEqual(['wrong']);
    b.use(b.id('trash'));

    // 3. 重複放番茄
    chopFromCrate(b, 'tomato');
    b.use(c);
    expect(b.item(c)).toEqual({ t: 'food', p: 'dough&tomato+' });
    chopFromCrate(b, 'tomato');
    expect(why(b.use(c))).toEqual(['wrong']);
    b.use(b.id('trash'));

    // 4. 沒有麵團，切好的番茄和起司不能直接疊
    const c2 = b.id('counter', undefined, 1);
    chopFromCrate(b, 'mozzarella');
    b.use(c2);
    chopFromCrate(b, 'tomato');
    expect(why(b.use(c2))).toEqual(['wrong']);
  });

  it('沒湊齊就放進烤箱：回傳 incomplete 並保留手上材料', () => {
    const b = new Bench({ ...TAKEOUT, cycle: [['margherita']] });
    const oven = b.id('stove', 'bake');
    const c = b.id('counter');

    // 只有麵團
    b.use(b.id('box', 'dough'));
    expect(why(b.use(oven))).toEqual(['incomplete']);
    expect(b.hold()).toEqual({ t: 'food', p: 'dough' });
    expect(b.station(oven).cook).toBeUndefined();

    // 只有麵團＋番茄
    b.use(c);
    chopFromCrate(b, 'tomato');
    b.use(c);
    b.use(c);
    expect(why(b.use(oven))).toEqual(['incomplete']);
    expect(b.hold()).toEqual({ t: 'food', p: 'dough&tomato+' });
    expect(b.station(oven).cook).toBeUndefined();

    // 湊齊但沒烤不能裝盒；放原盤子位只是放在檯面上，不會裝盒
    b.use(c);
    chopFromCrate(b, 'mozzarella');
    b.use(c);
    b.use(c);
    b.use(b.id('plates'));
    expect(b.item(b.id('plates'))).toEqual({ t: 'food', p: 'dough&mozzarella+&tomato+' });
    b.use(b.id('plates'));
    expect(b.hold()).toEqual({ t: 'food', p: 'dough&mozzarella+&tomato+' });
    b.use(oven);
    b.run(RULES.cookTicks);
    b.use(oven); // 裸拿烤好的披薩
    expect(why(b.use(b.id('serve')))).toEqual(['order']);
  });

  it('蘑菇披薩上不能再多放培根', () => {
    const b = new Bench({ ...TAKEOUT, cycle: [['mushroom-pizza'], ['bacon-pizza']] });
    const c = b.id('counter');
    b.use(b.id('box', 'dough'));
    b.use(c);
    for (const t of ['tomato', 'mozzarella', 'mushroom']) {
      chopFromCrate(b, t);
      b.use(c);
    }
    chopFromCrate(b, 'bacon');
    expect(why(b.use(c))).toEqual(['wrong']);
  });

  it('披薩烤焦扣分、不能裝盤、只能丟垃圾桶；會著火的關卡能滅火', () => {
    const b = new Bench({ ...TAKEOUT, cycle: [['margherita']] });
    const oven = bakePizza(b, ['tomato', 'mozzarella']);
    const ev = b.run(RULES.burnTicks);
    expect(ev.some((e) => e.e === 'warn')).toBe(true);
    expect(ev.some((e) => e.e === 'burnt')).toBe(true);
    expect(b.game.summary().lines.burnt).toBe(0); // 初始分數 0，不低於 0

    // 拿盤子盛焦披薩會被拒
    b.use(b.id('plates'));
    expect(why(b.use(oven))).toEqual(['wrong']);
    b.use(b.id('plates')); // 放回空盤

    // 空手拿出來是焦炭，不能出餐，丟垃圾桶清掉
    b.use(oven);
    expect(b.hold()).toEqual({ t: 'food', p: BURNT });
    expect(why(b.use(b.id('serve')))).toEqual(['order']);
    b.use(b.id('trash'));
    expect(b.hold()).toBeNull();

    // 著火後能滅火
    const oven2 = bakePizza(b, ['tomato', 'mozzarella']);
    const fireEv = b.run(RULES.burnTicks + RULES.fireTicks);
    expect(fireEv.some((e) => e.e === 'fire')).toBe(true);
    expect(b.station(oven2).fire).toBe(1);
    b.use(oven2);
    expect(b.station(oven2).fire).toBeUndefined();
  });

  it('手上拿著任何東西去點可樂機 L 都回傳 wrong 並保留手上物品', () => {
    const b = new Bench({ ...DINE_IN });
    const disp = b.id('dispenser');
    const items = [
      { t: 'food' as const, p: 'tomato' },
      { t: 'food' as const, p: 'tomato+' },
      { t: 'food' as const, p: 'dough' },
      { t: 'food' as const, p: 'dough&tomato+' },
      { t: 'food' as const, p: 'cola' },
      { t: 'plate' as const, c: [] },
      { t: 'plate' as const, c: [], d: 1 },
    ];
    for (const item of items) {
      b.give(item);
      expect(why(b.use(disp))).toEqual(['wrong']);
      expect(b.hold()).toEqual(item);
    }
  });

  it('中途斷線與存檔還原：烤箱裡的披薩照常烤熟並可取出出餐', () => {
    const b = new Bench({ ...TAKEOUT, cycle: [['margherita']] });
    const c = b.id('counter');
    b.use(b.id('box', 'dough'));
    b.use(c);
    for (const t of ['tomato', 'mozzarella']) {
      chopFromCrate(b, t);
      b.use(c);
    }
    b.use(c);
    const oven = b.id('stove', 'bake');
    b.use(oven);

    // 烤到一半斷線＋存檔還原
    b.run(Math.floor(RULES.cookTicks / 2));
    b.game.halt(0);
    const saved = b.game.save();
    const restored = Game.load(TAKEOUT, saved);
    restored.resume(0);
    for (let i = 0; i < Math.ceil(RULES.cookTicks / 2) + 5; i++) restored.step();
    const st = restored.entities()[oven] as { cook?: { p: string; k?: number } };
    expect(st.cook?.p).toBe('dough&mozzarella+&tomato+');

    // 原局恢復後同樣能取出出餐
    b.game.resume(0);
    b.run(Math.ceil(RULES.cookTicks / 2) + 5);
    b.use(b.id('plates'));
    b.use(oven);
    expect(b.hold()).toEqual({ t: 'plate', c: ['bake(dough&mozzarella+&tomato+)'] });
    const served = b.use(b.id('serve'));
    expect(served.some((e) => e.e === 'serve' && (e.x as { pay: number }).pay === 45)).toBe(true);
  });
});

describe('經典菜單第一批（W2）：機器人可完整遊玩', () => {
  it('內用披薩＋沙拉＋可樂，機器人兩人局能拿到至少一星', () => {
    const { summary } = play(DINE_IN, 2);
    expect(summary.served).toBeGreaterThan(0);
    expect(summary.stars).toBeGreaterThanOrEqual(1);
  });

  it('外帶披薩盒＋可樂，機器人兩人局能拿到至少一星', () => {
    const { summary } = play(TAKEOUT, 2);
    expect(summary.served).toBeGreaterThan(0);
    expect(summary.stars).toBeGreaterThanOrEqual(1);
  });
});
