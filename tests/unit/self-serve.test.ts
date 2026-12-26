import { describe, expect, it } from 'vitest';
import { GuestTracker } from '../../src/client/play/model/guests.ts';
import { howTo, orderViews } from '../../src/client/play/model/hud.ts';
import { plateParts, Walkers } from '../../src/client/play/model/walkers.ts';
import { TICK_HZ } from '../../src/shared/config.ts';
import type { Json } from '../../src/shared/entities.ts';
import { cellOf } from '../../src/shared/grid.ts';
import { levelById } from '../../src/shared/levels/index.ts';
import type { LevelDef } from '../../src/shared/levels/types.ts';
import { Game } from '../../src/shared/sim/game.ts';
import { RULES } from '../../src/shared/sim/rules.ts';
import type { OrderWire } from '../../src/shared/sim/types.ts';
import { plateCount } from '../helpers/count.ts';
import { Bench } from '../helpers/kitchen.ts';

/** 自己夾菜的流程（問題 30）：空盤 → 想一下 → 走去夾 → 回座位吃 */

/** 拿 5-2 的場地（有飲料機、三座餐檯、外場），薯條開店就有，其他要現做 */
const { change: _, ...BASE } = levelById('5-2')!;
const LEVEL: LevelDef = {
  ...BASE,
  id: 't-self',
  buffet: { ...BASE.buffet!, a: { dish: 'fries', cap: 5, start: 4 } },
  cycle: [['fries', 'cola']],
};
const NO_PLATE: LevelDef = { ...LEVEL, id: 't-self-noplate', guestPlate: undefined };
const DRY: LevelDef = { ...LEVEL, id: 't-self-dry', cycle: [['fried-drumstick']] };

const orders = (b: Bench): OrderWire[] => b.orders;
const orderAt = (b: Bench, at: string): OrderWire => orders(b).find((o) => o.at === at)!;
const why = (events: { e: string; x?: unknown }[]) =>
  events.filter((e) => e.e === 'nope').map((e) => (e.x as { why: string }).why);
const entities = (game: Game) => new Map<string, Json>(Object.entries(game.entities()));

/** 開店備料（問題 13）後客人才進門：等第一位客人坐下 */
function seated(b: Bench): OrderWire {
  for (let n = 0; n < 120 * TICK_HZ && !orders(b).some((o) => o.buf); n++) b.run(1);
  return orders(b).find((o) => o.buf)!;
}

/** 給第一位客人空盤，回傳他的座位 */
function handPlate(b: Bench): string {
  const at = seated(b).at!;
  b.use(b.id('plates'));
  b.use(at);
  return at;
}

describe('自己夾菜：規則', () => {
  it('坐下只等空盤：裝了菜的盤子也不收，提示先給空盤', () => {
    const b = new Bench(LEVEL);
    const o = seated(b);
    expect(o.buf).toMatchObject({ s: 'plate' });
    expect(o.ask).toBeUndefined();
    b.give({ t: 'plate', c: ['fry(potato+)'] });
    expect(why(b.use(o.at!))).toEqual(['plate']);
    expect(b.hold()).toEqual({ t: 'plate', c: ['fry(potato+)'] });
    expect(orderAt(b, o.at!).got).toBe(0);
  });

  it('想的時間寫在設定裡，是 3 秒，不扣耐心', () => {
    expect(RULES.selfServe.thinkTicks).toBe(3 * TICK_HZ);
    const b = new Bench(LEVEL);
    const at = handPlate(b);
    const thinking = orderAt(b, at);
    expect(thinking.buf!.s).toBe('think');
    expect(thinking.d).toBeNull();
    expect(orderViews(entities(b.game), b.game.tick).find((v) => v.table === at)).toMatchObject({
      waiting: 'think',
      left: 1,
    });
  });

  it('該自己夾的菜，廚師不能直接端給客人', () => {
    const b = new Bench(DRY);
    const at = handPlate(b);
    b.run(RULES.selfServe.thinkTicks + 3 * TICK_HZ);
    expect(orderAt(b, at).buf!.s).toBe('wait');
    b.give({ t: 'plate', c: ['fry(drumstick^)'] });
    expect(why(b.use(at))).toEqual(['self']);
    expect(b.hold()).not.toBeNull();
    expect(orderAt(b, at).got).toBe(0);
  });

  it('飲料放到他的桌上，他走開時也能放；夾到的菜回座位才上桌，吃完是一個髒盤', () => {
    const level: LevelDef = { ...DRY, cycle: [['fried-drumstick', 'cola']] };
    const c = new Bench(level);
    const plates = plateCount(c.game);
    const at = handPlate(c);
    c.run(RULES.selfServe.thinkTicks + 3 * TICK_HZ);
    c.use(c.id('dispenser', 'cola'));
    c.use(at);
    expect(c.hold()).toBeNull();
    expect(c.game.kitchen.at(at).on).toEqual(['cola']);
    expect(orderAt(c, at).got).toBe(0b10);
    expect(plateCount(c.game)).toBe(plates);

    const counter = c.id('buffet', undefined, 1);
    c.give({ t: 'food', p: 'fry(drumstick^)' });
    c.use(counter);
    c.run(5 * TICK_HZ);
    expect(c.game.kitchen.at(at).eat).toBeDefined();
    expect([...c.game.kitchen.at(at).on!].sort()).toEqual(['cola', 'fried-drumstick']);
    c.run(RULES.eatTicks);
    expect(c.game.kitchen.at(at).dirty).toBe(1);
    expect(plateCount(c.game)).toBe(plates);
  });

  it('不用盤子的店跳過第 1 步：坐下就開始想，吃完不留盤子', () => {
    const b = new Bench(NO_PLATE);
    const o = seated(b);
    expect(o.buf).toMatchObject({ s: 'think' });
    expect(o.buf!.p).toBeUndefined();
    const plates = plateCount(b.game);
    b.run(RULES.selfServe.thinkTicks + 3 * TICK_HZ);
    b.use(b.id('dispenser', 'cola'));
    b.use(o.at!);
    b.run(5 * TICK_HZ);
    expect(b.game.kitchen.at(o.at!).eat).toBeDefined();
    b.run(RULES.eatTicks);
    expect(b.game.kitchen.at(o.at!).dirty).toBe(0);
    expect(plateCount(b.game)).toBe(plates);
  });

  it('海灣自助餐六關都要給盤子', () => {
    for (let i = 1; i <= 6; i++) expect(levelById(`5-${i}`)!.guestPlate).toBe(true);
  });

  it('玩法說明照店的規矩寫：要不要先給盤子、有沒有飲料', () => {
    expect(howTo(LEVEL).join('')).toContain('先給空盤');
    expect(howTo(LEVEL).join('')).toContain('飲料放到他桌上');
    expect(howTo(NO_PLATE).join('')).not.toContain('空盤');
    expect(howTo(DRY).join('')).not.toContain('飲料');
  });
});

describe('自己夾菜：畫面', () => {
  /** 四人房：客人一坐下就給空盤，直到兩位以上站在炸雞腿前面排隊 */
  function queue(): Bench {
    const b = new Bench(DRY, 4);
    const waiting = () => orders(b).filter((o) => o.buf?.s === 'wait').length;
    for (let n = 0; n < 120 && waiting() < 2; n++) {
      for (const o of orders(b)) {
        if (o.buf?.s !== 'plate') continue;
        b.use(b.id('plates'));
        b.use(o.at!);
      }
      b.run(TICK_HZ);
    }
    expect(waiting()).toBeGreaterThanOrEqual(2);
    return b;
  }

  it('好幾位等同一座餐檯就排開，站在外場地板上，不在廚房裡', () => {
    const b = queue();
    const { map } = b.game;
    const walkers = [...new Walkers().update(map, entities(b.game), b.game.tick).values()];
    expect(walkers.length).toBeGreaterThanOrEqual(2);
    const cells = walkers.map((w) => cellOf(map.grid, Math.round(w.x), Math.round(w.y)));
    expect(new Set(cells).size).toBe(walkers.length);
    for (const c of cells) expect(map.floor[c]).toBe(1);
  });

  it('重連（新的畫面、存檔再載入）看到的位置和一直連著的人一樣', () => {
    const b = queue();
    const { map } = b.game;
    const stayed = new Walkers();
    for (let n = 0; n < 2 * TICK_HZ; n++) {
      b.run(1);
      stayed.update(map, entities(b.game), b.game.tick);
    }
    const loaded = Game.load(b.game.level, JSON.parse(JSON.stringify(b.game.save())));
    expect(loaded.entities()).toEqual(b.game.entities());
    expect(new Walkers().update(map, entities(loaded), loaded.tick)).toEqual(
      stayed.update(map, entities(b.game), b.game.tick),
    );
    for (let n = 0; n < 10 * TICK_HZ; n++) {
      b.game.step();
      loaded.step();
    }
    expect(loaded.entities()).toEqual(b.game.entities());
  });

  it('走路途中存檔再載入，接下來每一步都一樣', () => {
    const b = new Bench(DRY);
    handPlate(b);
    b.run(RULES.selfServe.thinkTicks + 5);
    expect(orders(b).some((o) => o.buf?.s === 'walk')).toBe(true);
    const loaded = Game.load(DRY, JSON.parse(JSON.stringify(b.game.save())));
    for (let n = 0; n < 10 * TICK_HZ; n++) {
      b.game.step();
      loaded.step();
      expect(loaded.entities()).toEqual(b.game.entities());
    }
  });

  it('客人離開座位走去餐檯，手上拿著盤子；生氣走人從站的地方走', () => {
    const b = new Bench(DRY);
    const { map } = b.game;
    const tracker = new GuestTracker(DRY, map);
    const at = handPlate(b);
    const poseAt = () =>
      tracker.update(entities(b.game), b.game.tick).find((p) => p.at === at && !p.key.startsWith('l'))!;
    const seated = poseAt();
    expect(seated.plate).toEqual([]);
    expect(seated.away).toBeUndefined();
    for (let n = 0; n < RULES.selfServe.thinkTicks + 3 * TICK_HZ; n++) {
      b.run(1);
      poseAt();
    }
    const waiting = poseAt();
    expect(waiting).toMatchObject({ phase: 'fetching', away: true, moving: false, plate: [] });
    expect(Math.hypot(waiting.x - seated.x, waiting.y - seated.y)).toBeGreaterThan(0.5);

    // 等到耐心用完
    let gone = null;
    for (let n = 0; n < 200 * TICK_HZ && !gone; n++) {
      b.run(1);
      const poses = tracker.update(entities(b.game), b.game.tick);
      gone = poses.find((p) => p.phase === 'leaving') ?? null;
    }
    expect(gone).not.toBeNull();
    expect(Math.hypot(gone!.x - waiting.x, gone!.y - waiting.y)).toBeLessThan(0.5);
  });

  it('盤子上看得到夾到的菜，飲料不上盤', () => {
    expect(plateParts({ r: ['fries', 'cola'], got: 0b11, buf: { s: 'back', p: 1 } })).toEqual([
      'fry(potato+)',
    ]);
    expect(plateParts({ r: ['fries'], got: 0, buf: { s: 'think', p: 1 } })).toEqual([]);
    expect(plateParts({ r: ['fries'], got: 0, buf: { s: 'plate' } })).toBeUndefined();
  });
});
