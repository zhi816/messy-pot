import { describe, expect, it } from 'vitest';
import { GuestTracker } from '../../src/client/play/model/guests.ts';
import { buffetTableDishes, plateParts } from '../../src/client/play/model/walkers.ts';
import { TICK_HZ } from '../../src/shared/config.ts';
import type { Json } from '../../src/shared/entities.ts';
import { levelById } from '../../src/shared/levels/index.ts';
import type { Game } from '../../src/shared/sim/game.ts';
import { RULES } from '../../src/shared/sim/rules.ts';
import type { OrderWire } from '../../src/shared/sim/types.ts';
import { plateCount } from '../helpers/count.ts';
import { Bench } from '../helpers/kitchen.ts';

/** 問題 66：5-6 坐著等飲料的客人，盤子不要拿在身體前面，改放桌上 */

const entities = (game: Game) => new Map<string, Json>(Object.entries(game.entities()));

function firstBuffetOrder(b: Bench): OrderWire {
  for (let n = 0; n < 120 * TICK_HZ && !b.orders.some((o) => o.buf); n++) b.run(1);
  return b.orders.find((o) => o.buf)!;
}

describe('問題 66：自助餐坐下等飲料時盤子不拿在身體前面、改放桌上', () => {
  it('plateParts 在 sit 階段回傳 undefined，其餘階段不變', () => {
    expect(plateParts({ r: ['fries', 'cola'], got: 0b01, buf: { s: 'sit', p: 1 } })).toBeUndefined();
    expect(plateParts({ r: ['fries', 'cola'], got: 0b01, buf: { s: 'back', p: 1 } })).toEqual([
      'fry(potato+)',
    ]);
    expect(plateParts({ r: ['fries', 'cola'], got: 0, buf: { s: 'walk', p: 1 } })).toEqual([]);
    expect(plateParts({ r: ['fries', 'cola'], got: 0, buf: { s: 'wait', p: 1 } })).toEqual([]);
    expect(plateParts({ r: ['fries', 'cola'], got: 0, buf: { s: 'think', p: 1 } })).toEqual([]);
    expect(plateParts({ r: ['fries', 'cola'], got: 0, buf: { s: 'plate' } })).toBeUndefined();
  });

  it('buffetTableDishes 只在 sit 且手上有盤子時把已夾盤裝菜擺上桌，與飲料並排', () => {
    const sitOrder: OrderWire = {
      r: ['fries', 'cola'],
      got: 0b01,
      b: 0,
      d: 100,
      n: 100,
      at: 's1',
      buf: { s: 'sit', p: 1 },
    };
    const ents = new Map<string, Json>([['o1', sitOrder as unknown as Json]]);
    expect(buffetTableDishes('s1', undefined, ents)).toEqual(['fries']);
    expect(buffetTableDishes('s1', ['ice-cream'], ents)).toEqual(['ice-cream', 'fries']);
    expect(buffetTableDishes('s2', undefined, ents)).toEqual([]);

    // 走路回來（back）時還在手上、不提早上桌
    const backOrder: OrderWire = { ...sitOrder, buf: { s: 'back', p: 1 } };
    const backEnts = new Map<string, Json>([['o1', backOrder as unknown as Json]]);
    expect(buffetTableDishes('s1', undefined, backEnts)).toEqual([]);
  });

  it('5-6 客人夾完薯條回座等可樂（sit）：手上沒有盤子、桌上放薯條盤，送完可樂正常開動與收盤', () => {
    const level = levelById('5-6')!;
    const b = new Bench(level);
    const plates = plateCount(b.game);
    const tracker = new GuestTracker(level, b.game.map);

    const o0 = firstBuffetOrder(b);
    const at = o0.at!;
    expect(o0.buf?.s).toBe('plate');
    // 給空盤
    b.use(b.id('plates'));
    b.use(at);
    expect(b.orders.find((o) => o.at === at)?.buf?.s).toBe('think');

    // 推進到坐回座位等飲料（sit）
    let sat: OrderWire | undefined;
    for (let n = 0; n < 30 * TICK_HZ; n++) {
      b.run(1);
      tracker.update(entities(b.game), b.game.tick);
      const cur = b.orders.find((o) => o.at === at);
      if (cur?.buf?.s === 'sit') {
        sat = cur;
        break;
      }
    }
    expect(sat).toBeDefined();
    expect(sat!.buf?.s).toBe('sit');
    expect(sat!.buf?.p).toBe(1);

    const ents = entities(b.game);
    const pose = tracker.update(ents, b.game.tick).find((p) => p.at === at && !p.key.startsWith('l'))!;
    expect(pose.phase).toBe('seated');
    expect(pose.moving).toBe(false);
    // 問題 66 核心：坐著等飲料時，盤子不可還拿在身體前面，改擺在桌上
    expect(pose.plate).toBeUndefined();
    expect(buffetTableDishes(at, b.game.kitchen.at(at).on, ents)).toEqual(['fries']);

    // 送上飲料後正常開動、吃完變成 1 個髒盤、盤子總數守恆
    b.use(b.id('dispenser', 'cola'));
    b.use(at);
    expect(b.game.kitchen.at(at).eat).toBeDefined();
    expect([...b.game.kitchen.at(at).on!].sort()).toEqual(['cola', 'fries']);
    b.run(RULES.eatTicks);
    expect(b.game.kitchen.at(at).dirty).toBe(1);
    expect(plateCount(b.game)).toBe(plates);
  });

  it('5-1～5-5 迴歸：客人拿盤、走路去夾、吃完收盤行為不變', () => {
    for (const id of ['5-1', '5-2', '5-3', '5-4', '5-5'] as const) {
      const level = levelById(id)!;
      const b = new Bench(level);
      const plates = plateCount(b.game);
      const tracker = new GuestTracker(level, b.game.map);

      const o0 = firstBuffetOrder(b);
      const at = o0.at!;
      expect(o0.buf?.s).toBe('plate');
      b.use(b.id('plates'));
      b.use(at);

      // think 階段：坐在座位上拿空盤
      const thinkPose = tracker
        .update(entities(b.game), b.game.tick)
        .find((p) => p.at === at && !p.key.startsWith('l'))!;
      expect(thinkPose.phase).toBe('seated');
      expect(thinkPose.plate).toEqual([]);

      // 推進到 walk 或 wait 階段：起身拿著盤子走去餐檯
      let sawWalk = false;
      for (let n = 0; n < RULES.selfServe.thinkTicks + 3 * TICK_HZ; n++) {
        b.run(1);
        const p = tracker
          .update(entities(b.game), b.game.tick)
          .find((x) => x.at === at && !x.key.startsWith('l'));
        const cur = b.orders.find((o) => o.at === at);
        if (cur?.buf?.s === 'walk' || cur?.buf?.s === 'wait') {
          expect(p?.away).toBe(true);
          expect(p?.plate).toBeDefined();
          sawWalk = true;
          break;
        }
      }
      expect(sawWalk).toBe(true);
      expect(plateCount(b.game)).toBe(plates);
    }
  });
});
