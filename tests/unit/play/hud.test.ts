import { afterEach, describe, expect, it } from 'vitest';
import { COACH } from '../../../src/client/play/model/coach.ts';
import { coachSeen } from '../../../src/client/play/model/hints.ts';
import {
  boardView,
  callView,
  clock,
  coachLine,
  floatOf,
  howTo,
  itemName,
  levelViews,
  MAX_STARS,
  menuOf,
  orderViews,
  partSteps,
  praise,
  resultLines,
  showsCoach,
  toastOf,
  wareName,
} from '../../../src/client/play/model/hud.ts';
import { LESSONS } from '../../../src/client/play/model/lessons.ts';
import type { Json } from '../../../src/shared/entities.ts';
import { LEVELS, levelById } from '../../../src/shared/levels/index.ts';
import { RELEASE } from '../../../src/shared/levels/release.ts';
import type { ResultInfo } from '../../../src/shared/protocol.ts';
import { parsePart, recipeOf } from '../../../src/shared/recipes.ts';
import { play } from '../../helpers/play.ts';

const world = (o: Record<string, unknown>) =>
  new Map(Object.entries(o)) as unknown as ReadonlyMap<string, Json>;
const first = { ...levelById('1-1')!, cycle: [['tomato-soup']], work: { 'tomato-soup': 16 } };
const board = { score: 0, end: 3600, len: 3600, marks: [50, 100, 150], served: 0, missed: 0 };

describe('訂單', () => {
  it('照出現順序排，耐心變少就換顏色', () => {
    const e = world({
      o12: { r: ['tomato-soup'], got: 0, b: 0, d: 1000, n: 1000 },
      o3: { r: ['tomato-soup', 'tomato-soup'], got: 2, b: 0, d: 1000, n: 2000, hurry: 1 },
      s1: { n: 3 },
    });
    const [a, b] = orderViews(e, 0);
    expect([a!.key, b!.key]).toEqual(['o3', 'o12']);
    expect(a!.dishes.map((d) => d.done)).toEqual([false, true]);
    expect(a).toMatchObject({ left: 0.5, hurry: true });
    expect(b!.mood).toBe('green');
    expect(orderViews(e, 990)[1]!.mood).toBe('red');
    expect(orderViews(e, 5000)[1]!.left).toBe(0);
  });
  it('客人自己去夾菜的路上（不計時）耐心是滿的', () => {
    expect(
      orderViews(world({ o1: { r: ['tomato-soup'], got: 0, b: 0, d: null, n: 900 } }), 9999)[0]!.left,
    ).toBe(1);
  });
});

describe('分數與時間', () => {
  it('星星、下一顆要幾分、最後 30 秒', () => {
    const at = (score: number, tick: number) =>
      boardView(world({ g: { ...board, score, end: 3600 } }), tick)!;
    expect(at(0, 0)).toMatchObject({ stars: 0, next: 50, seconds: 180, rush: false });
    expect(at(100, 3100)).toMatchObject({ stars: 2, next: 150, seconds: 25, rush: true });
    expect(at(400, 3600)).toMatchObject({ stars: 3, next: null, fill: 1, seconds: 0 });
    // 門檻 50／100／150：三顆星在 1/3、2/3、1，每一段照自己的進度爬
    expect(at(25, 0).fill).toBeCloseTo(1 / 6);
    expect(at(50, 0).fill).toBeCloseTo(1 / 3);
    expect(at(125, 0).fill).toBeCloseTo(2.5 / 3);
    expect(at(-20, 0).fill).toBe(0);
    expect([clock(180), clock(65), clock(5)]).toEqual(['3:00', '1:05', '0:05']);
  });
  it('指名結帳的剩餘時間', () => {
    const e = world({ n: { at: 's5', seat: 1, k: 100, g: 200, pay: 40, tip: 5 } });
    expect(callView(e, 200)).toEqual({ at: 's5', seat: 1, left: 0.5, money: 45 });
    expect(callView(e, 9999)!.left).toBe(0);
    expect(callView(world({}), 0)).toBeNull();
  });
});

describe('做法與菜單', () => {
  it('每一關的每道菜都說得出怎麼做', () => {
    for (const level of LEVELS) {
      const menu = menuOf(level);
      expect(menu.length).toBeGreaterThan(0);
      for (const id of menu) {
        expect(partSteps(id).length).toBeGreaterThan(0);
        for (const p of partSteps(id)) expect(p.name).not.toMatch(/[a-z]/);
      }
    }
    expect(partSteps('tomato-soup')[0]!.steps).toEqual(['切', '煮']);
    expect(wareName('tomato-soup')).toBe('盤子');
  });
  it('手上東西的名字', () => {
    expect(itemName({ t: 'food', p: 'tomato+' })).toMatch(/^切好的/);
    expect(itemName({ t: 'plate', c: [] })).toBe('空盤');
    expect(itemName({ t: 'food', p: 'burnt' })).toBe('燒焦了');
  });
});

describe('教學提示', () => {
  const say = (chef: object, stations: object = {}) =>
    coachLine(world({ g: board, c0: { x: 0, y: 0, f: 0, ...chef }, ...stations }), first, 0);
  it('照手上和場上的東西說下一步', () => {
    const raw = 'tomato';
    expect(say({})).toMatch(/箱/);
    expect(say({ h: { t: 'food', p: raw } })).toMatch(/砧板/);
    expect(say({ h: { t: 'food', p: `${raw}+` } })).toMatch(/鍋子/);
    expect(say({}, { s9: { i: { t: 'food', p: `${raw}+` } } })).toMatch(/拿起切好/);
    expect(say({}, { s9: { cook: { p: `${raw}+`, s: 3, k: 5 } } })).toMatch(/盤子/);
    expect(say({ h: { t: 'plate', c: [] } })).toMatch(/盛起來/);
    expect(say({ h: { t: 'plate', c: [`boil(${raw}+)`] } })).toMatch(/出餐口/);
    // 即時供應機（如 1-1 冬瓜茶、2-1 豆漿）應提示點機器而非箱子
    expect(coachLine(world({ g: board, c0: { x: 0, y: 0, f: 0 } }), levelById('1-1')!, 0)).toBe(
      '點冬瓜茶機，拿一份冬瓜茶',
    );
    expect(coachLine(world({ g: board, c0: { x: 0, y: 0, f: 0 } }), levelById('2-1')!, 0)).toBe(
      '點豆漿機，拿一份豆漿',
    );
  });
  it('先組合再烤的披薩，每一步都說得出人看得懂的話', () => {
    const pizza = LEVELS.find((l) => l.id === '4-1')!;
    const tell = (chef: object, stations: object = {}) =>
      coachLine(world({ g: board, c0: { x: 0, y: 0, f: 0, ...chef }, ...stations }), pizza, 0)!;
    const on = (p: string) => ({ s9: { i: { t: 'food', p } } });
    const hold = (p: string) => ({ h: { t: 'food', p } });
    const all = 'dough&mozzarella+&tomato+';
    const lines = [
      [tell({}), /麵團箱/],
      [tell(hold('dough')), /空檯面/],
      [tell({}, on('dough')), /番茄箱/],
      [tell(hold('tomato'), on('dough')), /砧板/],
      [tell(hold('tomato+'), on('dough')), /疊上去/],
      [tell(hold('tomato+')), /空檯面/],
      [tell({}, on('dough&tomato+')), /起司|莫/],
      [tell({}, on(all)), /拿去烤/],
      [tell(hold(all)), /烤箱/],
      [tell({}, { s9: { cook: { p: all, s: 3, k: 5 } } }), /盤子/],
      [tell({ h: { t: 'plate', c: [] } }), /盛起來/],
      [tell({ h: { t: 'plate', c: [`bake(${all})`] } }), /桌子/],
    ] as const;
    for (const [line, want] of lines) {
      expect(line).toMatch(want);
      expect(line).not.toMatch(/[a-z&+]/);
    }
  });
  it('客人還沒點餐，先叫人去點', () => {
    const pizza = LEVELS.find((l) => l.id === '4-1')!;
    const e = (ask: object) =>
      world({ g: board, c0: { x: 0, y: 0, f: 0 }, o1: { r: ['x'], got: 0, d: null, n: 1, ...ask } });
    expect(coachLine(e({ ask: 1 }), pizza, 0)).toMatch(/點餐/);
    expect(coachLine(e({}), pizza, 0)).toMatch(/麵團箱/);
  });
  it('自助餐：先送空盤，再照存量補餐檯', () => {
    const bay = LEVELS.find((l) => l.id === '5-1')!;
    const [fries, leg] = ['fries', 'fried-drumstick'];
    const bufs = {
      s1: { buf: { dish: fries, stock: 1, cap: 5 } },
      s2: { buf: { dish: leg, stock: 0, cap: 3 } },
    };
    const tell = (chef: object, more: object = {}) =>
      coachLine(world({ g: board, c0: { x: 0, y: 0, f: 0, ...chef }, ...bufs, ...more }), bay, 0)!;
    const guest = { o1: { r: [fries], got: 0, d: null, n: 1, buf: { s: 'plate' } } };
    const done = recipeOf(leg!).parts[0]!;
    const lines = [
      [tell({}, guest), /空盤.*客人/],
      [tell({ h: { t: 'plate', c: [] } }, guest), /空盤端給/],
      [tell({}), /雞腿箱.*餐檯/],
      [tell({ h: { t: 'food', p: 'drumstick' } }), /砧板|炸鍋/],
      [tell({ h: { t: 'food', p: done } }), /餐檯.*雞腿/],
      [tell({ h: { t: 'plate', c: [done] } }), /餐檯.*雞腿/],
      [tell({}, { s9: { cook: { p: parsePart(done).item, s: 1 } } }), /炸鍋.*雞腿/],
      [tell({ h: { t: 'plate', c: [], d: 1 } }), /水槽/],
    ] as const;
    for (const [line, want] of lines) {
      expect(line).toMatch(want);
      expect(line).not.toMatch(/[a-z&+]|出餐口/);
    }
  });
  it('送出第一道菜、或不是教學關，就不再出現', () => {
    expect(coachLine(world({ g: { ...board, served: 1 }, c0: { x: 0, y: 0, f: 0 } }), first, 0)).toBeNull();
    expect(
      coachLine(world({ g: board, c0: { x: 0, y: 0, f: 0 } }), LEVELS.find((l) => !l.teach)!, 0),
    ).toBeNull();
  });
  it('雙畫面關開局教點門墊換區，單畫面關不出現（試玩問題 53）', () => {
    const at = (level: (typeof LEVELS)[number], seat: number, served = 0) => {
      const [x, y] = level.spawns[seat]!;
      return coachLine(
        world({ g: { ...board, served }, [`c${seat}`]: { x: x * 256, y: y * 256, f: 0 } }),
        level,
        seat,
      );
    };
    for (const level of LEVELS) {
      const dual = (level.screens?.length ?? 0) >= 2;
      const stairs = level.map.some((row) => row.includes('X'));
      const tool = stairs ? '樓梯' : '門墊';
      const short = ['1-4', '1-5', '1-6', '2-6'].includes(level.id);
      // 1-4、2-5 整間一個模型，另一區看得到，直接點那邊走過去（問題 84）
      const open = ['1-4', '2-5'].includes(level.id);
      expect(showsCoach(level), level.id).toBe(level.teach === true || dual || level.id in LESSONS);
      const menu = open ? '點另一邊換區' : `點${tool}換區`;
      expect(howTo(level).join('').includes(menu), `${level.id} 今日菜單`).toBe(dual);
      if (dual) {
        const say = open ? '點.+那邊' : `點${tool}去.+`;
        const pattern = short ? new RegExp(`^${say}$`) : new RegExp(`^${say}，兩區換著做$`);
        expect(at(level, 0), level.id).toMatch(pattern);
      } else if (!level.teach) expect(at(level, 0), level.id).toBeNull();
    }
    // 1-4、1-5、1-6、2-6 空間密集，改用短句避開時鐘、候位客人、工作站與玩家
    expect(at(levelById('1-4')!, 0)).toBe('點內用那邊');
    expect(at(levelById('1-4')!, 1)).toBe('點廚房那邊');
    // 1-5、1-6、2-6 走樓梯換層，改提示「點樓梯」；其他雙畫面門墊關不變
    for (const id of ['1-5', '1-6', '2-6']) {
      const lv = levelById(id)!;
      expect(howTo(lv).join(''), id).toContain('點樓梯換區');
      expect(howTo(lv).join(''), id).not.toContain('門墊');
      expect(at(lv, 0), id).toBe('點樓梯去2F');
      expect(at(lv, 2), id).toBe('點樓梯去1F');
    }
    // 4-5、4-6：出生在客席先指去廚房，出生在廚房先指去客席那一區
    expect(at(levelById('4-5')!, 0)).toBe('點門墊去廚房，兩區換著做');
    expect(at(levelById('4-5')!, 2)).toBe('點門墊去露台，兩區換著做');
    expect(at(levelById('4-6')!, 0)).toBe('點門墊去廚房，兩區換著做');
    expect(at(levelById('4-6')!, 2)).toBe('點門墊去中庭，兩區換著做');
    // 自己走過門墊到另一區就學會了，不再說；送出第一道菜也照教學規則停
    const l45 = levelById('4-5')!;
    const [kx, ky] = l45.spawns[2]!;
    expect(coachLine(world({ g: board, c0: { x: kx * 256, y: ky * 256, f: 0 } }), l45, 0)).toBeNull();
    expect(at(l45, 0, 1)).toBeNull();
  });
  it('三個教學關從頭玩到第一次出餐，隨時都有提示', () => {
    for (const level of LEVELS.filter((l) => l.teach)) {
      let said = 0;
      play(level, 1, {
        inspect: (g) => {
          const e = world(g.entities());
          if ((e.get('g') as unknown as typeof board).served > 0) return;
          const line = coachLine(e, level, 0);
          expect(line, `${level.id} tick ${g.tick}`).toBeTruthy();
          // 一行放得下：每個字寬 COACH.font，左右各留 1.2rem
          expect(line!.length * COACH.font + 24, line!).toBeLessThanOrEqual(COACH.w);
          said++;
        },
      });
      expect(said).toBeGreaterThan(0);
    }
  }, 30_000);
});

describe('提示與飄字', () => {
  const name = () => '小明';
  it('只在和自己有關時提示做不到的原因', () => {
    const e = { k: 1, e: 'nope', seat: 1, x: { why: 'busy' } };
    expect(toastOf(e, 1, name)).toBe('還在煮，等一下');
    expect(toastOf(e, 0, name)).toBeNull();
  });
  it('別人被指名時說是誰', () => {
    expect(toastOf({ k: 1, e: 'call', seat: 2 }, 0, name)).toBe('客人叫 小明 去結帳');
    expect(toastOf({ k: 1, e: 'call', seat: 0 }, 0, name)).toBeNull();
  });
  it('整桌客人要來，先說幾位', () => {
    const x = { party: 0, table: 1, size: 6, open: 90 };
    expect(toastOf({ k: 1, e: 'party', x }, 0, name)).toBe('一桌 6 位客人快到了，先把大桌收好');
  });
  it('加分是綠的、扣分是紅的', () => {
    expect(floatOf({ k: 1, e: 'serve', x: { pay: 40, tip: 5 } })).toEqual({ text: '+45', good: true });
    expect(floatOf({ k: 1, e: 'miss', x: { pay: -5 } })).toEqual({ text: '−5', good: false });
    expect(floatOf({ k: 1, e: 'order' })).toBeNull();
  });
});

describe('選關與結算', () => {
  const testBuild = { ...RELEASE };
  afterEach(() => {
    Object.assign(RELEASE, testBuild);
  });

  it('測試版：沒做完的關顯示即將開放，開放 24 關（0.1.5.3）；星數上限不算鎖住的', () => {
    const list = levelViews('corner-pizza', null, new Map());
    expect(list.map((c) => c.open)).toEqual([true, true, true, true, true, true]);
    expect(list.map((c) => c.soon)).toEqual([false, false, false, false, false, false]);
    expect(list.map((c) => c.need)).toEqual(Array(6).fill(null));
    const bay = levelViews('bay-buffet', null, new Map());
    expect(bay.map((c) => c.open)).toEqual([true, true, true, true, true, true]);
    expect(bay.map((c) => c.soon)).toEqual([false, false, false, false, false, false]);
    const alley = levelViews('alley-diner', null, new Map());
    expect(alley.map((c) => c.open)).toEqual(Array(6).fill(true));
    expect(alley.map((c) => c.soon)).toEqual(Array(6).fill(false));
    const breakfast = levelViews('breakfast-shop', null, new Map());
    expect(breakfast.map((c) => c.open)).toEqual(Array(6).fill(true));
    const granny = levelViews('granny-buffet', null, new Map());
    expect(granny.map((c) => c.soon)).toEqual(Array(6).fill(true));
    expect(MAX_STARS).toBe(24 * 3);
    // 房間裡以伺服器給的名單為準
    const room = levelViews('corner-pizza', new Set(['4-1']), new Map());
    expect(room[1]).toMatchObject({ open: false, soon: false });
    expect(room[4]).toMatchObject({ open: false, soon: false });
  });

  it('正式版：沒過前一關就鎖住，並說要過哪一關；已有舊紀錄保持開啟', () => {
    Object.assign(RELEASE, { openAll: false, soon: [] });
    const list = levelViews('corner-pizza', null, new Map());
    expect(list.map((l) => l.open)).toEqual([true, false, false, false, false, false]);
    expect(list[1]!.need).toBe(list[0]!.level.name);
    const pizzaOne = { level: '4-1', stars: 2, score: 90, crew: 2, mates: [] };
    expect(levelViews('corner-pizza', null, new Map([['4-1', pizzaOne]]))[1]!.open).toBe(true);
    const legacyOne = { level: '1-1', stars: 2, score: 90, crew: 2, mates: [] };
    const alley = levelViews('alley-diner', null, new Map([['1-1', legacyOne]]));
    expect(alley[0]!.open).toBe(true);
    expect(alley[1]!.open).toBe(true);
  });
  it('分數明細加起來等於總分，沒發生的扣分不列', () => {
    const r = {
      crew: 2,
      served: 4,
      missed: 1,
      lines: { dishes: 160, tips: 20, late: 0, left: 5, burnt: 0 },
      stats: { 0: { cut: 9, cooked: 1, plated: 0, served: 2, washed: 0, fires: 0 } },
    } as unknown as ResultInfo;
    const lines = resultLines(r);
    expect(lines.reduce((sum, l) => sum + l.value, 0)).toBe(175);
    expect(lines.map((l) => l.label).join()).not.toMatch(/燒焦|來晚/);
    expect(praise(r, 0)).toBe('切了 9 次');
    expect(praise(r, 3)).toBe('一起撐完全場');
    expect(praise({ ...r, crew: 1 }, 3)).toBe('獨自撐完全場');
  });
});

describe('教學提示多久出現一次', () => {
  it('先看得到，幾秒後淡掉；同一步卡久了再出現', () => {
    expect([0, 3, 5.9].map(coachSeen)).toEqual([true, true, true]);
    expect([6, 10, 13.9].map(coachSeen)).toEqual([false, false, false]);
    expect([14, 19].map(coachSeen)).toEqual([true, true]);
  });
});
describe('這家店怎麼做生意', () => {
  it('桌邊、自助餐、外帶和櫃檯各有各的說法', () => {
    const how = (id: string) => howTo(LEVELS.find((l) => l.id === id)!).join('');
    expect(how('4-1')).toMatch(/點餐.*收盤子/);
    expect(how('5-1')).toMatch(/空盤.*餐檯/);
    expect(how('5-1')).not.toMatch(/出餐口/);
    expect(how('4-4')).toMatch(/披薩盒.*出餐口/);
    expect(how('2-1')).toMatch(/紙袋.*出餐口/);
    expect(how('1-1')).not.toMatch(/紙袋|盒/);
  });
});
