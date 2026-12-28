import { describe, expect, it } from 'vitest';
import { partName, partSteps, toastOf } from '../../src/client/play/model/hud.ts';
import { TICK_HZ } from '../../src/shared/config.ts';
import { LEVELS } from '../../src/shared/levels/index.ts';
import type { LevelDef } from '../../src/shared/levels/types.ts';
import { priceOf, recipeOf } from '../../src/shared/recipes.ts';
import { Game } from '../../src/shared/sim/game.ts';
import { orderWork, patienceSeconds } from '../../src/shared/sim/orders.ts';
import { RULES } from '../../src/shared/sim/rules.ts';
import type { OrderWire, StationWire } from '../../src/shared/sim/types.ts';
import { plateCount } from '../helpers/count.ts';
import { Bench } from '../helpers/kitchen.ts';
import { play } from '../helpers/play.ts';

const why = (events: { e: string; x?: unknown }[]) =>
  events.filter((e) => e.e === 'nope').map((e) => (e.x as { why: string }).why);

/** 櫃檯模式測試場地：驗證所有 W4 新菜與沾粉碗、冰淇淋櫃 */
const W4_COUNTER: LevelDef = {
  id: 't-w4-counter',
  venue: 'alley-diner',
  index: 1,
  name: 'W4 菜色測試',
  blurb: '沾粉、炸鍋、平底鍋、冰淇淋櫃',
  seconds: 180,
  map: ['#1=2=3=4=5#', '6.........I', '7...C.Y...=', '=..D....P.T', '#==W=F=G==#'],
  crates: {
    '1': 'potato',
    '2': 'drumstick',
    '3': 'shrimp',
    '4': 'tomato',
    '5': 'meatball',
    '6': 'greens',
    '7': 'edamame',
  },
  spawns: [
    [2, 1],
    [3, 1],
    [5, 1],
    [6, 1],
  ],
  service: 'counter',
  container: 'plate',
  wash: true,
  fire: true,
  cycle: [
    ['fries'],
    ['fried-drumstick'],
    ['fried-shrimp'],
    ['grilled-tomato'],
    ['seared-meatballs'],
    ['sauteed-greens'],
    ['seared-edamame'],
    ['ice-cream'],
  ],
  work: {
    fries: 22,
    'fried-drumstick': 22,
    'fried-shrimp': 28,
    'grilled-tomato': 22,
    'seared-meatballs': 22,
    'sauteed-greens': 18,
    'seared-edamame': 18,
    'ice-cream': 8,
  },
};

/** 自助餐測試場地：含餐檯上限、可樂、冰淇淋、洗盤 */
const BUFFET_LEVEL: LevelDef = {
  id: 't-buffet',
  venue: 'granny-buffet',
  index: 1,
  name: '自助餐測試',
  blurb: '送空盤、補餐檯、客人自取',
  seconds: 180,
  map: ['#1=2=3==L=I#', '=..........=', '=..t..t..t.=', '=..........=', 'C..a..b..c.D', '#=Y=F=F=W=T#'],
  crates: { '1': 'potato', '2': 'drumstick', '3': 'shrimp' },
  buffet: {
    a: { dish: 'fries', cap: 2 },
    b: { dish: 'fried-drumstick', cap: 2 },
    c: { dish: 'fried-shrimp', cap: 2 },
  },
  spawns: [
    [1, 3],
    [2, 3],
    [4, 3],
    [5, 3],
  ],
  service: 'buffet',
  guestPlate: true,
  container: 'plate',
  wash: true,
  fire: true,
  cycle: [
    ['fries', 'ice-cream'],
    ['fried-drumstick', 'cola'],
    ['fried-shrimp', 'fries'],
  ],
  work: {
    fries: 22,
    'fried-drumstick': 22,
    'fried-shrimp': 28,
    cola: 6,
    'ice-cream': 6,
  },
};

/** 半場換菜＋指名結帳自助餐測試場地 */
const BUFFET_SWAP: LevelDef = {
  ...BUFFET_LEVEL,
  id: 't-buffet-swap',
  index: 4,
  change: {
    atSec: 40,
    warnSec: 10,
    buffet: { a: { dish: 'fried-shrimp', cap: 3 } },
    orderCycle: [['fried-shrimp']],
    opens: [],
    text: '薯條換炸蝦',
  },
};

function makeBench(level: LevelDef, crew = 1): Bench {
  return new Bench(level, crew);
}

function stationOf(b: Bench, slot: string) {
  return b.game.map.stations.find((s) => s.slot === slot)!;
}

function ordersOf(b: Bench): [string, OrderWire][] {
  return [...Object.entries(b.game.entities())].filter(([k]) => /^o\d+$/.test(k)) as unknown as [
    string,
    OrderWire,
  ][];
}

function bufWire(b: Bench, id: string): StationWire['buf'] {
  return (b.game.entities()[id] as unknown as StationWire | undefined)?.buf;
}

/** 計算目前全場盤子總數（架上＋玩家手上＋檯面＋水槽＋桌上髒盤＋使用中空盤＋回水槽途中） */
function countPlates(game: Game): number {
  let n = game.kitchen.clean;
  for (const c of game.chefs.values()) {
    if (c.hold?.t === 'plate') n += c.hold.d ?? c.hold.n ?? 1;
  }
  for (const s of game.map.stations) {
    const st = game.kitchen.at(s.id);
    if (st.i?.t === 'plate') n += st.i.d ?? st.i.n ?? 1;
    n += st.dirty + (st.done ?? 0);
    if (st.on && s.kind === 'table' && game.level.service === 'buffet') {
      if (st.on.some((r) => recipeOf(r).container !== null)) n += 1;
    }
  }
  const ent = game.entities();
  for (const [k, v] of Object.entries(ent)) {
    if (/^o\d+$/.test(k)) {
      const o = v as unknown as OrderWire;
      if (o.buf?.p && o.r.some((r) => recipeOf(r).container !== null)) n += 1;
    }
  }
  const save = game.save();
  n += save.returning.length;
  return n;
}

function cookDish(b: Bench, dish: string, seat = 0): void {
  if (dish === 'fries') {
    b.use(b.id('box', 'potato'), seat);
    const board = b.id('board');
    b.use(board, seat);
    b.use(board, seat);
    const fryer = b.id('stove', 'fry');
    b.use(fryer, seat);
    b.run(RULES.cookTicks);
    b.use(fryer, seat);
    return;
  }
  if (dish === 'fried-drumstick') {
    b.use(b.id('box', 'drumstick'), seat);
    b.use(b.id('breading'), seat);
    const fryer = b.id('stove', 'fry');
    b.use(fryer, seat);
    b.run(RULES.cookTicks);
    b.use(fryer, seat);
    return;
  }
  if (dish === 'fried-shrimp') {
    b.use(b.id('box', 'shrimp'), seat);
    const board = b.id('board');
    b.use(board, seat);
    b.use(board, seat);
    b.use(b.id('breading'), seat);
    const fryer = b.id('stove', 'fry');
    b.use(fryer, seat);
    b.run(RULES.cookTicks);
    b.use(fryer, seat);
    return;
  }
  throw new Error(`未支援 ${dish}`);
}

describe('經典菜單第二批（W4）：價錢與資料定義', () => {
  it('現有公式算出八道新菜價錢，符合 classic.md 與 W4 規格', () => {
    expect(priceOf(recipeOf('ice-cream'))).toBe(10);
    expect(priceOf(recipeOf('sauteed-greens'))).toBe(15);
    expect(priceOf(recipeOf('seared-edamame'))).toBe(15);
    expect(priceOf(recipeOf('fries'))).toBe(20);
    expect(priceOf(recipeOf('fried-drumstick'))).toBe(20);
    expect(priceOf(recipeOf('grilled-tomato'))).toBe(20);
    expect(priceOf(recipeOf('seared-meatballs'))).toBe(20);
    expect(priceOf(recipeOf('fried-shrimp'))).toBe(25);
  });

  it('HUD 文字與步驟正確，包含沾粉與餐檯滿提示', () => {
    expect(partName('drumstick^')).toBe('裹粉的雞腿');
    expect(partName('shrimp+^')).toBe('裹粉的切好的蝦子');
    expect(partName('fry(shrimp+^)')).toBe('炸好的蝦子');
    expect(partSteps('fries')[0]?.steps).toEqual(['切', '炸']);
    expect(partSteps('fried-drumstick')[0]?.steps).toEqual(['沾粉', '炸']);
    expect(partSteps('fried-shrimp')[0]?.steps).toEqual(['切', '沾粉', '炸']);
    expect(partSteps('grilled-tomato')[0]?.steps).toEqual(['切', '煎']);
    expect(partSteps('seared-meatballs')[0]?.steps).toEqual(['切', '煎']);
    expect(partSteps('sauteed-greens')[0]?.steps).toEqual(['煎']);
    expect(partSteps('seared-edamame')[0]?.steps).toEqual(['煎']);
    expect(toastOf({ k: 1, e: 'nope', seat: 0, x: { why: 'full' } }, 0, () => '')).toBe('餐檯已經滿了');
  });

  it('現有 30 關與阿嬤自助餐（3-1～3-6）規則未變', () => {
    expect(LEVELS).toHaveLength(30);
    for (const v of ['alley-diner', 'breakfast-shop', 'granny-buffet'] as const) {
      expect(LEVELS.filter((l) => l.venue === v)).toHaveLength(6);
    }
    const granny = LEVELS.filter((l) => l.venue === 'granny-buffet');
    expect(granny).toHaveLength(6);
    for (const lv of granny) {
      expect(lv.service).toBe('counter');
      expect(lv.buffet).toBeUndefined();
      expect(lv.cycle.flat().some((id) => recipeOf(id).batch >= 2)).toBe(true);
    }
  });
});

describe('經典菜單第二批（W4）：八道菜流程與沾粉／冰淇淋櫃邊界', () => {
  it('每道菜皆能從拿食材完成至出餐', () => {
    const dishes = [
      'fries',
      'fried-drumstick',
      'fried-shrimp',
      'grilled-tomato',
      'seared-meatballs',
      'sauteed-greens',
      'seared-edamame',
      'ice-cream',
    ] as const;

    for (const dish of dishes) {
      const single = makeBench({ ...W4_COUNTER, id: `t-${dish}`, cycle: [[dish]] });
      const prev = single.game.score;
      if (dish === 'fries') {
        single.use(single.id('box', 'potato'));
        single.use(single.id('board'));
        single.use(single.id('board'));
        single.use(single.id('stove', 'fry'));
        single.run(RULES.cookTicks);
        single.use(single.id('plates'));
        single.use(single.id('stove', 'fry'));
      } else if (dish === 'fried-drumstick') {
        single.use(single.id('box', 'drumstick'));
        single.use(single.id('breading'));
        single.use(single.id('stove', 'fry'));
        single.run(RULES.cookTicks);
        single.use(single.id('plates'));
        single.use(single.id('stove', 'fry'));
      } else if (dish === 'fried-shrimp') {
        single.use(single.id('box', 'shrimp'));
        single.use(single.id('board'));
        single.use(single.id('board'));
        single.use(single.id('breading'));
        single.use(single.id('stove', 'fry'));
        single.run(RULES.cookTicks);
        single.use(single.id('plates'));
        single.use(single.id('stove', 'fry'));
      } else if (dish === 'grilled-tomato') {
        single.use(single.id('box', 'tomato'));
        single.use(single.id('board'));
        single.use(single.id('board'));
        single.use(single.id('stove', 'grill'));
        single.run(RULES.cookTicks);
        single.use(single.id('plates'));
        single.use(single.id('stove', 'grill'));
      } else if (dish === 'seared-meatballs') {
        single.use(single.id('box', 'meatball'));
        single.use(single.id('board'));
        single.use(single.id('board'));
        single.use(single.id('stove', 'grill'));
        single.run(RULES.cookTicks);
        single.use(single.id('plates'));
        single.use(single.id('stove', 'grill'));
      } else if (dish === 'sauteed-greens') {
        single.use(single.id('box', 'greens'));
        single.use(single.id('stove', 'grill'));
        single.run(RULES.cookTicks);
        single.use(single.id('plates'));
        single.use(single.id('stove', 'grill'));
      } else if (dish === 'seared-edamame') {
        single.use(single.id('box', 'edamame'));
        single.use(single.id('stove', 'grill'));
        single.run(RULES.cookTicks);
        single.use(single.id('plates'));
        single.use(single.id('stove', 'grill'));
      } else {
        single.use(single.id('dispenser', 'ice-cream'));
      }
      single.waitGuest();
      const ev = single.use(single.id('serve'));
      expect(ev.some((e) => e.e === 'serve' && (e.x as { r: string }).r === dish)).toBe(true);
      expect(single.game.score).toBeGreaterThan(prev);
    }
  });

  it('沾粉碗邊界：未切蝦、已沾粉、非沾粉料、空手、空盤、未沾粉直接下油鍋皆拒絕', () => {
    const b = makeBench(W4_COUNTER);
    const bowl = b.id('breading');
    const fryer = b.id('stove', 'fry');
    // 空手
    expect(why(b.use(bowl))).toEqual(['wrong']);
    // 拿空盤
    b.use(b.id('plates'));
    expect(why(b.use(bowl))).toEqual(['wrong']);
    b.use(b.id('plates'));
    // 未切的蝦：拒絕，並說下一步（試玩問題 23）
    b.use(b.id('box', 'shrimp'));
    expect(why(b.use(bowl))).toEqual(['cut']);
    expect(b.game.chefs.get(0)!.hold).toEqual({ t: 'food', p: 'shrimp' });
    b.use(b.id('trash'));
    // 馬鈴薯不用沾粉
    b.use(b.id('box', 'potato'));
    expect(why(b.use(bowl))).toEqual(['wrong']);
    b.use(b.id('trash'));
    // 雞腿沒沾粉不能下油鍋
    b.use(b.id('box', 'drumstick'));
    expect(why(b.use(fryer))).toEqual(['bread']);
    // 沾粉立即完成、再沾一次被拒
    const ev = b.use(bowl);
    expect(ev.some((e) => e.e === 'bread' && (e.x as { p: string }).p === 'drumstick^')).toBe(true);
    expect(b.game.chefs.get(0)!.hold).toEqual({ t: 'food', p: 'drumstick^' });
    expect(why(b.use(bowl))).toEqual(['wrong']);
  });

  it('冰淇淋櫃點一下拿到，手上拿著任何東西都拒絕並保留物品', () => {
    const b = makeBench(W4_COUNTER);
    const ice = b.id('dispenser', 'ice-cream');
    b.use(b.id('box', 'potato'));
    expect(why(b.use(ice))).toEqual(['wrong']);
    expect(b.game.chefs.get(0)!.hold).toEqual({ t: 'food', p: 'potato' });
    b.use(b.id('trash'));
    b.use(ice);
    expect(b.game.chefs.get(0)!.hold).toEqual({ t: 'food', p: 'ice-cream' });
    expect(why(b.use(ice))).toEqual(['wrong']);
    expect(b.game.chefs.get(0)!.hold).toEqual({ t: 'food', p: 'ice-cream' });
  });
});

describe('經典菜單第二批（W4）：自助餐檯與完整服務流程', () => {
  it('餐檯初始 0/cap，可徒手或從盤子補菜（留空盤），錯菜與滿格皆拒絕', () => {
    const b = makeBench(BUFFET_LEVEL);
    const slotA = stationOf(b, 'a').id;
    expect(bufWire(b, slotA)).toEqual({ dish: 'fries', stock: 0, cap: 2 });

    // 放錯菜（炸雞腿放到薯條餐檯）
    cookDish(b, 'fried-drumstick');
    expect(why(b.use(slotA))).toEqual(['wrong']);
    expect(bufWire(b, slotA)!.stock).toBe(0);
    b.use(b.id('trash'));

    // 徒手補薯條（問題 60：不用盤子、一次補 3 份）→ 上限 2 截斷成 2/2
    cookDish(b, 'fries');
    const s1 = b.use(slotA);
    expect(s1.some((e) => e.e === 'stock')).toBe(true);
    expect(bufWire(b, slotA)).toEqual({ dish: 'fries', stock: 2, cap: 2 });
    expect(b.game.chefs.get(0)!.hold).toBeNull();

    // 模擬客人夾完歸 0，再驗證從盤子倒進餐檯也照樣補（一次 3 份截斷 2/2），空盤留在手上
    b.game.kitchen.at(slotA).buf!.stock = 0;
    b.use(b.id('box', 'potato'));
    b.use(b.id('board'));
    b.use(b.id('board'));
    b.use(b.id('stove', 'fry'));
    b.run(RULES.cookTicks);
    b.use(b.id('plates'));
    b.use(b.id('stove', 'fry'));
    b.use(slotA);
    expect(bufWire(b, slotA)).toEqual({ dish: 'fries', stock: 2, cap: 2 });
    expect(b.game.chefs.get(0)!.hold).toEqual({ t: 'plate', c: [] });
    b.use(b.id('plates'));

    // 第 3 份：滿了拒絕並回傳 full
    cookDish(b, 'fries');
    expect(why(b.use(slotA))).toEqual(['full']);
    expect(bufWire(b, slotA)!.stock).toBe(2);
  });

  it('自助餐完整流程：送空盤＋冰淇淋（不限順序）→ 走去夾菜（沒菜就等並重算耐心）→ 吃 8 秒 → 結帳與 1 個髒盤', () => {
    const level: LevelDef = {
      ...BUFFET_LEVEL,
      id: 't-bf-flow',
      cycle: [['fries', 'ice-cream']],
      index: 1,
    };
    const b = makeBench(level);
    const platesStart = countPlates(b.game);
    const slotA = stationOf(b, 'a').id;

    // 確保只有第 0 位客人坐下
    const [ok, order0] = ordersOf(b)[0]!;
    expect(ok).toBe('o0');
    expect(order0.ask).toBeUndefined();
    expect(order0.buf?.s).toBe('plate');
    expect(order0.buf?.p).toBeUndefined();
    const tableId = order0.at!;
    const expectedStep1N = Math.round(30 * RULES.stage(1).patienceFactor * TICK_HZ);
    expect(order0.n).toBe(expectedStep1N);

    // 還沒給盤子：端菜過去不收
    b.use(b.id('dispenser', 'ice-cream'));
    expect(why(b.use(tableId))).toEqual(['plate']);
    expect(b.hold()).not.toBeNull();
    b.use(b.id('trash'));

    // 給空盤 → 想一下，不扣耐心，也還不收菜
    b.use(b.id('plates'));
    b.use(tableId);
    const thinking = ordersOf(b).find(([k]) => k === 'o0')![1];
    expect(thinking.buf?.s).toBe('think');
    expect(thinking.buf?.p).toBe(1);
    expect(thinking.d).toBeNull();
    const thinkLeft = thinking.buf!.k1! - b.game.tick;
    expect(thinkLeft).toBeGreaterThan(0);
    expect(thinking.buf!.k1! - thinking.buf!.k0!).toBe(RULES.selfServe.thinkTicks);
    b.run(thinkLeft - 1);
    expect(ordersOf(b).find(([k]) => k === 'o0')![1].buf?.s).toBe('think');

    // 想好了：冒出要的菜，耐心從滿的開始算，起身走去餐檯
    const asked = b.run(1);
    expect(asked.some((e) => e.e === 'ask')).toBe(true);
    const walking = ordersOf(b).find(([k]) => k === 'o0')![1];
    expect(walking.buf?.s).toBe('walk');
    const expectedStep2N = Math.round(
      patienceSeconds(orderWork(level, ['fries', 'ice-cream']), level) * TICK_HZ,
    );
    expect(walking.n).toBe(expectedStep2N);
    expect(walking.d).toBe(b.game.tick + expectedStep2N);
    const walkDur = walking.buf!.k1! - walking.buf!.k0!;
    expect(walkDur).toBeGreaterThanOrEqual(1);
    expect(walkDur).toBeLessThanOrEqual(Math.round(2.5 * TICK_HZ));

    // 走到空餐檯 → 站著等
    b.run(walkDur + 1);
    const waiting = ordersOf(b).find(([k]) => k === 'o0')![1];
    expect(waiting.buf?.s).toBe('wait');
    expect(waiting.buf?.to).toBe(slotA);
    expect(waiting.d).toBe(walking.d);

    // 客人走開了，飲料一樣放得到他的桌上
    b.use(b.id('dispenser', 'ice-cream'));
    b.use(tableId);
    expect(b.hold()).toBeNull();
    expect(ordersOf(b).find(([k]) => k === 'o0')![1].got & 2).toBeTruthy();
    expect(b.game.kitchen.at(tableId).on).toEqual(['ice-cream']);

    // 補薯條（一次 3 份、上限 2 截斷）→ 客人立刻夾走 1 份並走回座位，餐檯剩 1 份
    cookDish(b, 'fries');
    const stockEv = b.use(slotA);
    expect(stockEv.some((e) => e.e === 'stock')).toBe(true);
    const pickEv = [...stockEv, ...b.run(1)];
    expect(pickEv.some((e) => e.e === 'pick' && (e.x as { r: string }).r === 'fries')).toBe(true);
    expect(bufWire(b, slotA)!.stock).toBe(1);
    const walkingBack = ordersOf(b).find(([k]) => k === 'o0')![1];
    expect(walkingBack.buf?.s).toBe('back');

    // 走回座位開始吃 8 秒，總價 20 + 10 = 30
    const backDur = walkingBack.buf!.k1! - walkingBack.buf!.k0!;
    const serveBack = b.run(backDur);
    expect(serveBack.some((e) => e.e === 'serve')).toBe(true);
    expect(b.game.score).toBe(30);
    expect(b.game.kitchen.at(tableId).eat).toBeDefined();
    expect(countPlates(b.game)).toBe(platesStart);

    // 吃完 8 秒後：只產生 1 個髒盤（不是 2 個），可收小費與髒盤
    b.run(RULES.eatTicks);
    expect(b.game.kitchen.at(tableId).dirty).toBe(1);
    expect(b.game.kitchen.at(tableId).tip?.pay).toBeGreaterThan(0);
    expect(countPlates(b.game)).toBe(platesStart);
  });

  it('小費取兩段耐心較低者：第一段綠第二段黃 → 黃色小費；第一段紅第二段綠 → 無小費', () => {
    const level: LevelDef = { ...BUFFET_LEVEL, id: 't-bf-tip', cycle: [['fries']], index: 1 };

    // 案例 A：第 1 段綠（馬上送盤）、第 2 段黃（先做好菜放檯面，等菜到剩 45% 再補）
    const a = makeBench(level);
    const oa = ordersOf(a)[0]![1];
    const tableA = oa.at!;
    const slotA = stationOf(a, 'a').id;
    cookDish(a, 'fries');
    const holdCounter = a.id('counter');
    a.use(holdCounter);
    a.use(a.id('plates'));
    a.use(tableA);
    a.run(RULES.selfServe.thinkTicks + Math.round(2.5 * TICK_HZ) + 1);
    const wa = ordersOf(a).find(([, o]) => o.at === tableA)![1];
    expect(wa.buf?.s).toBe('wait');
    // 消耗 55% 耐心（剩 45% → yellow，rate 0.1）
    const leftTicks = wa.d! - a.game.tick;
    a.run(Math.round(wa.n * 0.55) - (wa.n - leftTicks));
    a.use(holdCounter);
    a.use(slotA);
    a.run(Math.round(2.5 * TICK_HZ) + 5);
    expect(a.game.kitchen.at(tableA).tip?.pay).toBe(5); // round5(20 * 0.1) = 5

    // 案例 B：第 1 段紅（等空盤到剩 15%）、第 2 段綠（餐檯已經補滿直接夾）
    const c = makeBench(level);
    const oc = ordersOf(c)[0]![1];
    const tableC = oc.at!;
    const slotC = stationOf(c, 'a').id;
    cookDish(c, 'fries');
    c.use(slotC);
    const wait1 = Math.round(oc.n * 0.85);
    c.run(wait1);
    c.use(c.id('plates'));
    c.use(tableC);
    c.run(RULES.selfServe.thinkTicks + Math.round(5.5 * TICK_HZ));
    expect(c.game.kitchen.at(tableC).tip).toBeUndefined(); // 紅色 rate = 0
  });

  it('兩段耐心用完都會生氣離開扣 5 分且盤子守恆（不遺失不重複）', () => {
    const level: LevelDef = { ...BUFFET_LEVEL, id: 't-bf-miss', cycle: [['fries']], index: 1 };
    const b = makeBench(level);
    const totalPlates = countPlates(b.game);
    b.game.score = 50;

    // 第 1 位：等空盤超時
    const o0 = ordersOf(b)[0]![1];
    const ev1 = b.run(o0.n + RULES.tipGraceTicks + 1);
    expect(ev1.some((e) => e.e === 'miss' && (e.x as { pay: number }).pay === -5)).toBe(true);
    expect(countPlates(b.game)).toBe(totalPlates);

    // 第 2 位：拿到空盤後，等菜超時 → 盤子必須變成桌上髒盤
    const next = ordersOf(b)[0]![1];
    const tableId = next.at!;
    b.use(b.id('plates'));
    b.use(tableId);
    b.run(RULES.selfServe.thinkTicks + Math.round(2.5 * TICK_HZ) + 1);
    const waiting = ordersOf(b).find(([, o]) => o.at === tableId)![1];
    expect(waiting.buf?.s).toBe('wait');
    const ev2 = b.run(waiting.n + RULES.tipGraceTicks + 1);
    expect(ev2.some((e) => e.e === 'miss' && (e.x as { pay: number }).pay === -5)).toBe(true);
    expect(b.game.kitchen.at(tableId).dirty).toBe(1);
    expect(countPlates(b.game)).toBe(totalPlates);
  });

  it('半場換菜：舊菜存量 > 0 時拒收舊菜，夾完歸 0 立即切換新菜並改寫未夾訂單', () => {
    const level: LevelDef = {
      ...BUFFET_SWAP,
      id: 't-bf-swap-1',
      index: 1,
      cycle: [['fries']],
      change: { ...BUFFET_SWAP.change!, atSec: 80 },
    };
    const b = makeBench(level, 3);
    const slotA = stationOf(b, 'a').id;
    const counters = b.game.map.stations.filter((s) => s.kind === 'counter');
    const c1 = counters[0]!.id;
    const c2 = counters[1]!.id;

    // 半場前備妥：餐檯剩 1 份薯條（補一次 3 份截斷 2/2，模擬已被夾走 1 份）、檯面 c1 一份薯條、檯面 c2 一份炸蝦
    cookDish(b, 'fries');
    b.use(slotA);
    b.game.kitchen.at(slotA).buf!.stock = 1;
    cookDish(b, 'fries');
    b.use(c1);
    cookDish(b, 'fried-shrimp');
    b.use(c2);
    expect(bufWire(b, slotA)).toEqual({ dish: 'fries', stock: 1, cap: 2 });

    // 推進到半場（第 80 秒）
    const left = Math.max(0, 80 * TICK_HZ - b.game.tick);
    b.run(left);
    expect(b.game.kitchen.halved).toBe(true);
    expect(bufWire(b, slotA)).toEqual({ dish: 'fries', stock: 1, cap: 2, next: 'fried-shrimp' });

    // 舊菜不再收，新菜要等舊菜清空（先用 seat 1 把 c2 放手，縮短檢查時間）
    b.use(c1, 0);
    expect(why(b.use(slotA, 0))).toEqual(['wrong']);
    b.use(b.id('trash'), 0);
    b.use(c2, 1);
    expect(why(b.use(slotA, 1))).toEqual(['busy']);
    b.use(c2, 1);

    // 挑選兩位還在等薯條且耐心充足的客人：第一位夾走最後一份 → 餐檯立刻切炸蝦，第二位改要炸蝦
    const friesOrders = ordersOf(b)
      .map(([, o]) => o)
      .filter((o) => o.r[0] === 'fries' && (o.d ?? 0) > b.game.tick + 120);
    expect(friesOrders.length).toBeGreaterThanOrEqual(2);
    const [o1, o2] = friesOrders;
    b.use(b.id('plates'), 0);
    b.use(o1!.at!, 0);
    b.use(b.id('plates'), 1);
    b.use(o2!.at!, 1);
    b.run(Math.round(3 * TICK_HZ));
    expect(bufWire(b, slotA)).toEqual({ dish: 'fried-shrimp', stock: 0, cap: 3 });
    const updated = ordersOf(b).find(([, o]) => o.at === o2!.at!);
    expect(updated?.[1].r).toEqual(['fried-shrimp']);

    // 補進炸蝦 → 第二位客人夾走並完成
    b.use(c2, 0);
    const stockEv = b.use(slotA, 0);
    const pickEv = [...stockEv, ...b.run(1)];
    expect(pickEv.some((e) => e.e === 'pick' && (e.x as { r: string }).r === 'fried-shrimp')).toBe(true);
  });

  it('單格半場換菜剩 2 份舊菜：後 3 位依序改點舊菜、舊菜、新菜，絕不能沒夾菜就拿分', () => {
    const singleLevel: LevelDef = {
      id: 't-bf-single-swap',
      venue: 'granny-buffet',
      index: 1,
      name: '單格換菜',
      blurb: '單格餐檯剩 2 份薯條後換炸蝦',
      seconds: 240,
      map: ['#1=3===L=I#', '=.........=', '=..t.t.t..=', '=.........=', 'C....a....D', '#=Y=F=W=T=#'],
      crates: { '1': 'potato', '3': 'shrimp' },
      buffet: { a: { dish: 'fries', cap: 2 } },
      spawns: [
        [1, 3],
        [2, 3],
        [4, 3],
        [5, 3],
      ],
      service: 'buffet',
      guestPlate: true,
      container: 'plate',
      wash: true,
      fire: true,
      cycle: [['ice-cream']],
      work: { fries: 22, 'fried-shrimp': 28, 'ice-cream': 6 },
      change: {
        atSec: 40,
        warnSec: 10,
        buffet: { a: { dish: 'fried-shrimp', cap: 3 } },
        orderCycle: [['fried-shrimp']],
        opens: [],
        text: '薯條換炸蝦',
      },
    };
    const b = makeBench(singleLevel, 3);
    const slotA = stationOf(b, 'a').id;

    // 半場前餐檯 a 留 2 份薯條存量（直接設定存量以精準測試半場單格清空規則）
    b.game.kitchen.at(slotA).buf!.stock = 2;
    expect(bufWire(b, slotA)).toEqual({ dish: 'fries', stock: 2, cap: 2 });

    // 先清掉開場客人，等推進到半場（第 40 秒）
    const left = Math.max(0, 40 * TICK_HZ - b.game.tick);
    b.run(left);
    expect(b.game.kitchen.halved).toBe(true);
    expect(bufWire(b, slotA)).toEqual({ dish: 'fries', stock: 2, cap: 2, next: 'fried-shrimp' });

    // 把半場前的舊單送完並清桌，再等 3 位新客人入座
    for (const [, o] of ordersOf(b)) {
      if (o.r[0] === 'ice-cream') {
        b.use(b.id('dispenser', 'ice-cream'), 0);
        b.use(o.at!, 0);
      }
    }
    b.run(RULES.eatTicks + 5);
    for (const s of b.game.map.stations) {
      if (s.kind === 'table') {
        const st = b.game.kitchen.at(s.id);
        st.dirty = 0;
        delete st.tip;
      }
    }
    b.run(Math.round(40 * TICK_HZ));
    const postHalf = ordersOf(b)
      .map(([, o]) => o)
      .filter((o) => o.r[0] !== 'ice-cream')
      .sort((a, b2) => a.b - b2.b);
    expect(postHalf.length).toBe(3);
    expect(postHalf.map((o) => o.r[0])).toEqual(['fries', 'fries', 'fried-shrimp']);

    // 依序給前兩位送盤：各夾 1 份薯條（存量 2 → 1 → 0，歸 0 後切炸蝦）
    const beforeScore = b.game.score;
    b.use(b.id('plates'), 0);
    b.use(postHalf[0]!.at!, 0);
    b.run(Math.round(5 * TICK_HZ));
    expect(bufWire(b, slotA)).toEqual({ dish: 'fries', stock: 1, cap: 2, next: 'fried-shrimp' });
    const after1 = b.game.score;
    expect(after1 - beforeScore).toBe(20);

    b.use(b.id('plates'), 0);
    b.use(postHalf[1]!.at!, 0);
    b.run(Math.round(5 * TICK_HZ));
    expect(bufWire(b, slotA)).toEqual({ dish: 'fried-shrimp', stock: 0, cap: 3 });
    const after2 = b.game.score;
    expect(after2 - after1).toBe(20);

    // 第三位送空盤：餐檯沒炸蝦前必須站著等（絕不能白拿 25 分）
    b.use(b.id('plates'), 0);
    b.use(postHalf[2]!.at!, 0);
    b.run(Math.round(5 * TICK_HZ));
    expect(b.game.score).toBe(after2);
    const waiting3 = ordersOf(b).find(([, o]) => o.at === postHalf[2]!.at!);
    expect(waiting3?.[1].buf?.s).toBe('wait');

    // 補炸蝦（一次 3 份）→ 第三位夾走 1 份，存量剩 2，走回座位拿到炸蝦 25 分
    cookDish(b, 'fried-shrimp');
    b.use(slotA, 0);
    b.run(Math.round(5 * TICK_HZ));
    expect(bufWire(b, slotA)).toEqual({ dish: 'fried-shrimp', stock: 2, cap: 3 });
    expect(b.game.score - after2).toBe(25);
  });

  it('單格半場換菜：點新菜的客人若先走到仍有舊菜的餐檯，改夾舊菜並照舊菜計價', () => {
    const singleLevel: LevelDef = {
      id: 't-bf-single-early',
      venue: 'granny-buffet',
      index: 1,
      name: '先走搶舊菜',
      blurb: '點炸蝦的客人搶先走到還有薯條的餐檯',
      seconds: 240,
      map: ['#1=3===L=I#', '=.........=', '=..t.t.t..=', '=.........=', 'C....a....D', '#=Y=F=W=T=#'],
      crates: { '1': 'potato', '3': 'shrimp' },
      buffet: { a: { dish: 'fries', cap: 2 } },
      spawns: [
        [1, 3],
        [2, 3],
        [4, 3],
        [5, 3],
      ],
      service: 'buffet',
      guestPlate: true,
      container: 'plate',
      wash: true,
      fire: true,
      cycle: [['ice-cream']],
      work: { fries: 22, 'fried-shrimp': 28, 'ice-cream': 6 },
      change: {
        atSec: 40,
        warnSec: 10,
        buffet: { a: { dish: 'fried-shrimp', cap: 3 } },
        orderCycle: [['fried-shrimp']],
        opens: [],
        text: '薯條換炸蝦',
      },
    };
    const b = makeBench(singleLevel, 3);
    const slotA = stationOf(b, 'a').id;
    b.game.kitchen.at(slotA).buf!.stock = 1;
    b.run(Math.max(0, 40 * TICK_HZ - b.game.tick));
    for (const [, o] of ordersOf(b)) {
      if (o.r[0] === 'ice-cream') {
        b.use(b.id('dispenser', 'ice-cream'), 0);
        b.use(o.at!, 0);
      }
    }
    b.run(RULES.eatTicks + 5);
    for (const s of b.game.map.stations) {
      if (s.kind === 'table') {
        const st = b.game.kitchen.at(s.id);
        st.dirty = 0;
        delete st.tip;
      }
    }
    b.run(Math.round(30 * TICK_HZ));
    const postHalf = ordersOf(b)
      .map(([, o]) => o)
      .filter((o) => o.r[0] !== 'ice-cream')
      .sort((a, b2) => a.b - b2.b);
    expect(postHalf.length).toBeGreaterThanOrEqual(2);
    expect(postHalf[0]!.r[0]).toBe('fries');
    const shrimpGuest = postHalf.find((o) => o.r[0] === 'fried-shrimp')!;
    expect(shrimpGuest).toBeDefined();

    // 讓點炸蝦的客人先拿盤子走到還有 1 份薯條的餐檯 a
    const beforeDishes = b.game.save().lines.dishes;
    b.use(b.id('plates'), 0);
    b.use(shrimpGuest.at!, 0);
    b.run(Math.round(5 * TICK_HZ));
    expect(bufWire(b, slotA)).toEqual({ dish: 'fried-shrimp', stock: 0, cap: 3 });
    expect(b.game.save().lines.dishes - beforeDishes).toBe(20);
  });

  it('自助餐第 4 關起 2 人連線支援指名結帳，存檔還原後狀態一致', () => {
    const level: LevelDef = { ...BUFFET_LEVEL, index: 4, id: 't-bf-named', cycle: [['fries']] };
    const b = makeBench(level, 2);
    const slotA = stationOf(b, 'a').id;
    // 推進過 firstTicks 並服務完舊單，直到確定產生指名結帳訂單
    b.run(RULES.named.firstTicks + 5);
    cookDish(b, 'fries');
    b.use(slotA);
    let namedOrder: OrderWire | undefined;
    for (let i = 0; i < 6 && !namedOrder; i++) {
      namedOrder = ordersOf(b).find(([, o]) => o.named)?.[1];
      if (namedOrder) break;
      const normal = ordersOf(b).find(([, o]) => o.r[0] === 'fries' && o.buf?.s === 'plate')?.[1];
      if (normal) {
        b.use(b.id('plates'), 0);
        b.use(normal.at!, 0);
        cookDish(b, 'fries');
        b.use(slotA);
      }
      b.run(Math.round(25 * TICK_HZ));
    }
    expect(namedOrder).toBeDefined();
    if ((b.game.kitchen.at(slotA).buf?.stock ?? 0) === 0) {
      cookDish(b, 'fries');
      b.use(slotA);
    }
    b.use(b.id('plates'), 0);
    b.use(namedOrder!.at!, 0);
    const saved = b.game.save();
    const restored = Game.load(level, saved);
    expect(restored.entities()).toEqual(b.game.entities());
    // 等客人走去夾菜吃完觸發指名結帳（必要時再補一次薯條以免被前一單夾空）
    b.run(Math.round(5 * TICK_HZ));
    if (ordersOf(b).some(([, o]) => o.at === namedOrder!.at)) {
      cookDish(b, 'fries');
      b.use(slotA);
    }
    b.run(RULES.eatTicks + Math.round(10 * TICK_HZ));
    expect(b.call?.at).toBe(namedOrder!.at);
    const saved2 = b.game.save();
    const restored2 = Game.load(level, saved2);
    expect(restored2.entities()).toEqual(b.game.entities());
  });

  it('機器人玩完自助餐（1P 與 2P，含沾粉、冰淇淋、洗盤與半場換菜），有出餐且盤子守恆', () => {
    for (const crew of [1, 2]) {
      const level: LevelDef = {
        ...BUFFET_LEVEL,
        id: `t-bf-bot-${crew}`,
        seconds: 120,
        change: {
          atSec: 60,
          warnSec: 10,
          buffet: { a: { dish: 'fried-shrimp', cap: 3 } },
          orderCycle: [
            ['fried-shrimp', 'cola'],
            ['fried-drumstick', 'ice-cream'],
          ],
          opens: [],
          text: '換菜',
        },
      };
      const initPlates = countPlates(new Game(level, crew));
      const { game, summary } = play(level, crew);
      expect(summary.served).toBeGreaterThan(0);
      expect(summary.score).toBeGreaterThan(0);
      expect(countPlates(game)).toBe(initPlates);
    }
  });
});

describe('W26：開店存量 start 與耐心倍數 patienceAdjust', () => {
  const START: LevelDef = {
    ...BUFFET_LEVEL,
    id: 't-w26-start',
    buffet: { ...BUFFET_LEVEL.buffet, a: { dish: 'fries', cap: 2, start: 2 } },
  };

  it('開店時餐檯就有 start 份，再補會說滿了；沒寫的那格照舊從 0 開始', () => {
    const b = makeBench(START);
    const slotA = stationOf(b, 'a').id;
    expect(bufWire(b, slotA)).toEqual({ dish: 'fries', stock: 2, cap: 2 });
    expect(bufWire(b, stationOf(b, 'b').id)?.stock).toBe(0);
    cookDish(b, 'fries');
    expect(why(b.use(slotA))).toEqual(['full']);
  });

  it('存檔還原後用存檔裡的份數，不會又補回 start', () => {
    const b = makeBench(START);
    const slotA = stationOf(b, 'a').id;
    b.game.kitchen.at(slotA).buf!.stock = 1;
    const back = Game.load(START, JSON.parse(JSON.stringify(b.game.save())));
    expect(back.entities()).toEqual(b.game.entities());
    expect(back.kitchen.at(slotA).buf!.stock).toBe(1);
  });

  it('半場換上來的菜從 0 開始，不套用 start', () => {
    const level: LevelDef = {
      ...BUFFET_SWAP,
      id: 't-w26-swap',
      change: { ...BUFFET_SWAP.change!, buffet: { a: { dish: 'fried-shrimp', cap: 3, start: 3 } } },
    };
    const b = makeBench(level);
    b.run(41 * TICK_HZ);
    expect(bufWire(b, stationOf(b, 'a').id)).toEqual({ dish: 'fried-shrimp', stock: 0, cap: 3 });
  });

  it('耐心照人數乘上倍數；沒寫到的人數不變，等空盤的 30 秒也不變', () => {
    const level: LevelDef = { ...W4_COUNTER, id: 't-w26-patience', patienceAdjust: { '1': 1.3 } };
    const first = (l: LevelDef, crew: number) => {
      const b = makeBench(l, crew);
      b.waitGuest();
      return ordersOf(b)[0]![1].n;
    };
    expect(first(level, 1) / first(W4_COUNTER, 1)).toBeCloseTo(1.3, 2);
    expect(first(level, 2)).toBe(first(W4_COUNTER, 2));
    const buffet: LevelDef = { ...BUFFET_LEVEL, id: 't-w26-plate', patienceAdjust: { '1': 1.3 } };
    expect(first(buffet, 1)).toBe(first(BUFFET_LEVEL, 1));
  });

  it('自助餐送了空盤卻沒菜可夾時，重算的耐心也照倍數', () => {
    const waited = (level: LevelDef) => {
      const b = makeBench(level);
      const [key, order] = ordersOf(b).find(([, o]) => o.buf?.s === 'plate')!;
      b.use(b.id('plates'));
      b.use(order.at!);
      b.run(RULES.selfServe.thinkTicks + 3 * TICK_HZ);
      const now = b.game.entities()[key] as unknown as OrderWire;
      expect(now.buf?.s).toBe('wait');
      return now.n;
    };
    const plain: LevelDef = { ...BUFFET_LEVEL, id: 't-w26-wait', cycle: [['fries']] };
    expect(waited({ ...plain, patienceAdjust: { '1': 1.5 } }) / waited(plain)).toBeCloseTo(1.5, 2);
  });
});

describe('W26：海灣自助餐 5-1 到 5-6', () => {
  const BAY = LEVELS.filter((l) => l.venue === 'bay-buffet');

  it('六關都開了，5-3 起每道菜開店就有 1 份', () => {
    expect(BAY.map((l) => l.id)).toEqual(['5-1', '5-2', '5-3', '5-4', '5-5', '5-6']);
    const starts = BAY.map((l) => Object.values(l.buffet!).map((s) => s.start ?? 0));
    expect(starts).toEqual([
      [0, 0],
      [0, 0, 0],
      [1, 1, 1],
      [1, 1, 1],
      [1, 1, 1, 1],
      [1, 1, 1, 1],
    ]);
  });

  it('機器人 1 到 4 人每關都玩得完，有出餐，盤子一個不少', () => {
    for (const level of BAY) {
      for (const crew of [1, 2, 3, 4]) {
        const before = plateCount(new Game(level, crew));
        const { game, summary } = play(level, crew);
        expect(summary.served, `${level.id} ${crew} 人`).toBeGreaterThan(0);
        expect(plateCount(game), `${level.id} ${crew} 人的盤子`).toBe(before);
      }
    }
  }, 30_000);
});
