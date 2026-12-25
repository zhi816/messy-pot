import { describe, expect, it } from 'vitest';
import {
  IMPATIENT_RATIO,
  KitchenCueTracker,
  RoomAudioTracker,
  STEP_INTERVAL_SEC,
} from '../../../src/client/audio/cues.ts';
import {
  CHATTER_DEDUPE_SEC,
  DOOR_DEDUPE_SEC,
  EntranceAudioGate,
  WARN_DUCK_SEC,
} from '../../../src/client/audio/gate.ts';
import { chatterSpec, DOOR_GAIN, loudness, SFX_NAMES, sfxFor } from '../../../src/client/audio/sfx.ts';
import { KITCHEN, LOBBY, notesAt, SONG_STEPS } from '../../../src/client/audio/song.ts';
import type { Json } from '../../../src/shared/entities.ts';
import {
  guestPathToChair,
  guestPathToStand,
  guestWalkTicksForDistance,
  pathDistance,
} from '../../../src/shared/levels/guest-path.ts';
import { LEVELS, levelById } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';
import type { GameEvent, RoomState } from '../../../src/shared/protocol.ts';
import { play } from '../../helpers/play.ts';

describe('音效', () => {
  it('遊戲會發出的每種事件都有聲音', () => {
    const seen = new Map<string, GameEvent>();
    for (const level of LEVELS) for (const e of play(level, 3).events) seen.set(e.e, e);
    expect(seen.size).toBeGreaterThan(8);
    for (const e of seen.values()) expect(SFX_NAMES, e.e).toContain(sfxFor(e));
    expect(sfxFor({ k: 0, e: 'party' })).toBe('half');
    for (const e of ['fire', 'out', 'miss', 'leave', 'warn', 'rush', 'burnt', 'trash']) {
      expect(sfxFor({ k: 0, e })).toBe(e);
    }
    expect(sfxFor({ k: 0, e: 'constructor' })).toBeNull();
  }, 60_000);

  it('W17a 新增音效（bread / stock / pick / drink / iceCream）對應正確且隊友音量合理', () => {
    for (const name of ['bread', 'stock', 'pick', 'drink', 'iceCream'] as const) {
      expect(SFX_NAMES).toContain(name);
    }
    expect(sfxFor({ k: 10, e: 'bread', x: { p: 'drumstick' } })).toBe('bread');
    expect(sfxFor({ k: 11, e: 'stock', x: { r: 'fries', n: 1, cap: 5 } })).toBe('stock');
    expect(sfxFor({ k: 12, e: 'pick', x: { r: 'fries' } })).toBe('pick');
    expect(sfxFor({ k: 13, e: 'take', x: { p: 'cola' } }, { stationKind: 'dispenser' })).toBe('drink');
    expect(sfxFor({ k: 14, e: 'take', x: { p: 'ice-cream' } }, { stationKind: 'dispenser' })).toBe(
      'iceCream',
    );
    expect(sfxFor({ k: 15, e: 'take', x: { p: 'tomato' } })).toBe('take');
    // 從檯面／輸送帶拿起或缺少設備類型時，不能再誤響機器聲
    expect(sfxFor({ k: 16, e: 'take', x: { p: 'cola' } }, { stationKind: 'counter' })).toBe('take');
    expect(sfxFor({ k: 17, e: 'take', x: { p: 'ice-cream' } }, { stationKind: 'counter' })).toBe('take');
    expect(sfxFor({ k: 18, e: 'take', x: { p: 'cola' } }, { stationKind: 'belt' })).toBe('take');
    expect(sfxFor({ k: 19, e: 'take', x: { p: 'cola' } })).toBe('take');

    for (const name of ['bread', 'stock', 'drink', 'iceCream'] as const) {
      expect(loudness(name, true)).toBe(1);
      expect(loudness(name, false)).toBeLessThan(0.5);
    }
    // pick 是客人動作，所有人都以一致的低音量規格播放
    expect(loudness('pick', true)).toBe(1);
    expect(loudness('pick', false)).toBe(1);
  });

  it('W17a 新增音效：事件發生響一次、同一事件不重複響、重連或過期 tick 不補播', () => {
    const cases: Array<{ e: GameEvent; expectSfx: string }> = [
      { e: { k: 100, e: 'bread', seat: 0, id: 'b1', x: { p: 'drumstick' } }, expectSfx: 'bread' },
      { e: { k: 101, e: 'stock', seat: 0, id: 's1', x: { r: 'fries', n: 1, cap: 5 } }, expectSfx: 'stock' },
      { e: { k: 102, e: 'pick', id: 's1', x: { r: 'fries' } }, expectSfx: 'pick' },
      { e: { k: 103, e: 'take', seat: 0, id: 'd1', x: { p: 'cola' } }, expectSfx: 'drink' },
      { e: { k: 104, e: 'take', seat: 0, id: 'i1', x: { p: 'ice-cream' } }, expectSfx: 'iceCream' },
    ];

    for (const { e, expectSfx } of cases) {
      const gate = new EntranceAudioGate();
      const ctx = e.e === 'take' ? { stationKind: 'dispenser' as const } : undefined;
      // 第一次發生響一次
      expect(gate.decide(e, 10.0, false, ctx).map((c) => c.name)).toEqual([expectSfx]);
      // 同一事件重複送達不重複響
      expect(gate.decide(e, 10.1, false, ctx)).toEqual([]);
      // 重連壓制期間不補播
      gate.suppressEntrance(20.0);
      expect(gate.decide({ ...e, k: e.k + 1 }, 19.5, false, ctx)).toEqual([]);
      // 壓制結束後但 tick 過期（重連補發）不補播
      expect(gate.decide({ ...e, k: e.k - 20 }, 21.0, false, ctx)).toEqual([]);
    }
  });

  it('W17b 設備分音與包披薩盒：對應、音量、響一次／不重複響／重連不補播', () => {
    for (const name of [
      'pizzaBox',
      'cookOven',
      'cookFryer',
      'cookedOven',
      'cookedFryer',
      'impatient',
      'step',
    ] as const) {
      expect(SFX_NAMES).toContain(name);
    }

    expect(sfxFor({ k: 1, e: 'plate', x: { dish: 'margherita' } }, { container: 'box' })).toBe('pizzaBox');
    expect(sfxFor({ k: 1, e: 'plate' }, { container: 'box' })).toBe('plate');
    expect(sfxFor({ k: 1, e: 'plate', x: { dish: 'margherita' } }, { container: 'plate' })).toBe('dish');
    expect(sfxFor({ k: 1, e: 'plate' }, { container: 'plate' })).toBe('plate');

    expect(sfxFor({ k: 2, e: 'cook', x: { p: 'dough' } }, { stationItem: 'bake' })).toBe('cookOven');
    expect(sfxFor({ k: 2, e: 'cook', x: { p: 'fries' } }, { stationItem: 'fry' })).toBe('cookFryer');
    expect(sfxFor({ k: 2, e: 'cook', x: { p: 'pork+' } }, { stationItem: 'grill' })).toBe('cook');
    expect(sfxFor({ k: 2, e: 'cook', x: { p: 'pork+' } }, { stationItem: 'boil' })).toBe('cook');

    expect(sfxFor({ k: 3, e: 'cooked' }, { stationItem: 'bake' })).toBe('cookedOven');
    expect(sfxFor({ k: 3, e: 'cooked' }, { stationItem: 'fry' })).toBe('cookedFryer');
    expect(sfxFor({ k: 3, e: 'cooked' }, { stationItem: 'grill' })).toBe('cooked');

    // 腳步聲只有自己的，隊友靜音；設備開始聲隊友小聲；出爐／快離開／關門維持正常
    expect(loudness('step', true)).toBe(1);
    expect(loudness('step', false)).toBe(0);
    for (const name of ['pizzaBox', 'cookOven', 'cookFryer'] as const) {
      expect(loudness(name, true)).toBe(1);
      expect(loudness(name, false)).toBeLessThan(0.5);
    }
    for (const name of ['cookedOven', 'cookedFryer', 'impatient', 'leave'] as const) {
      expect(loudness(name, true)).toBe(1);
      expect(loudness(name, false)).toBe(1);
    }

    const cases = [
      {
        e: { k: 200, e: 'plate', seat: 0, id: 's1', x: { dish: 'margherita' } } as GameEvent,
        ctx: { container: 'box' as const },
        expectSfx: 'pizzaBox',
      },
      {
        e: { k: 201, e: 'cook', seat: 0, id: 'o1', x: { p: 'dough' } } as GameEvent,
        ctx: { stationItem: 'bake' },
        expectSfx: 'cookOven',
      },
      {
        e: { k: 202, e: 'cook', seat: 0, id: 'f1', x: { p: 'potato+' } } as GameEvent,
        ctx: { stationItem: 'fry' },
        expectSfx: 'cookFryer',
      },
      {
        e: { k: 203, e: 'cooked', id: 'o1' } as GameEvent,
        ctx: { stationItem: 'bake' },
        expectSfx: 'cookedOven',
      },
      {
        e: { k: 204, e: 'cooked', id: 'f1' } as GameEvent,
        ctx: { stationItem: 'fry' },
        expectSfx: 'cookedFryer',
      },
    ];
    for (const { e, ctx, expectSfx } of cases) {
      const gate = new EntranceAudioGate();
      expect(gate.decide(e, 10.0, false, ctx).map((c) => c.name)).toEqual([expectSfx]);
      expect(gate.decide(e, 10.1, false, ctx)).toEqual([]);
      gate.suppressEntrance(20.0);
      expect(gate.decide({ ...e, k: e.k + 1 }, 19.5, false, ctx)).toEqual([]);
      expect(gate.decide({ ...e, k: e.k - 20 }, 21.0, false, ctx)).toEqual([]);
    }
  });

  it('W17b 客人快離開、付完錢關門、自己的腳步：響一次、不重複、重連不補播', () => {
    const tracker = new KitchenCueTracker();
    const order = (d: number, n = 100, at = 's1'): Json =>
      ({ r: ['tomato-salad'], got: 0, b: d - n, d, n, at }) as unknown as Json;
    const entities = (map: Record<string, Json>) => new Map<string, Json>(Object.entries(map));

    // 首幀就算已經低於門檻也不補播
    const first = entities({ o1: order(100 + Math.floor(IMPATIENT_RATIO * 100), 100) });
    expect(
      tracker.update({ entities: first, tick: 100, nowSec: 1, dt: 0.05, playing: true, myMoving: false }),
    ).toEqual([]);

    // 正常遊玩：剛跨過門檻響一次，同一位客人不再重複（每步 tick 間隔小於 CUE_JUMP_TICKS=60）
    const ok = entities({ o2: order(200, 100) });
    expect(
      tracker.update({ entities: ok, tick: 110, nowSec: 2, dt: 0.05, playing: true, myMoving: false }),
    ).toEqual([]);
    expect(
      tracker.update({ entities: ok, tick: 150, nowSec: 2.5, dt: 0.05, playing: true, myMoving: false }),
    ).toEqual([]);
    expect(
      tracker.update({ entities: ok, tick: 175, nowSec: 3, dt: 0.05, playing: true, myMoving: false }),
    ).toEqual([{ name: 'impatient' }]);
    expect(
      tracker.update({ entities: ok, tick: 185, nowSec: 4, dt: 0.05, playing: true, myMoving: false }),
    ).toEqual([]);

    // 付完錢離開座位：產生一次輕關門聲
    expect(
      tracker.update({
        entities: entities({}),
        tick: 190,
        nowSec: 5,
        dt: 0.05,
        playing: true,
        myMoving: false,
      }),
    ).toEqual([{ name: 'leave' }]);
    expect(
      tracker.update({
        entities: entities({}),
        tick: 191,
        nowSec: 5.5,
        dt: 0.05,
        playing: true,
        myMoving: false,
      }),
    ).toEqual([]);

    // miss / leave 事件後的座位離場不會再重複響關門聲
    const missed = entities({ o3: order(260, 100, 's2') });
    tracker.update({ entities: missed, tick: 200, nowSec: 6, dt: 0.05, playing: true, myMoving: false });
    tracker.noteEvent({ k: 201, e: 'miss', id: 's2' });
    expect(
      tracker.update({
        entities: entities({}),
        tick: 202,
        nowSec: 7,
        dt: 0.05,
        playing: true,
        myMoving: false,
      }),
    ).toEqual([]);

    // 重連壓制期間不補播 impatient / leave / step
    tracker.suppress(15);
    const lowAfterReconnect = entities({ o4: order(230, 100, 's3') });
    expect(
      tracker.update({
        entities: lowAfterReconnect,
        tick: 220,
        nowSec: 10,
        dt: STEP_INTERVAL_SEC,
        playing: true,
        myMoving: true,
      }),
    ).toEqual([]);
    expect(
      tracker.update({
        entities: lowAfterReconnect,
        tick: 225,
        nowSec: 16,
        dt: 0.05,
        playing: true,
        myMoving: false,
      }),
    ).toEqual([]);

    // 腳步聲：移動時依間隔響且左右腳交替；停下或暫停立即不響
    const steps: number[] = [];
    for (let i = 0; i < 6; i++) {
      const cues = tracker.update({
        entities: lowAfterReconnect,
        tick: 226 + i,
        nowSec: 17 + i * 0.15,
        dt: 0.15,
        playing: true,
        myMoving: true,
      });
      for (const c of cues) if (c.name === 'step') steps.push(c.parity);
    }
    expect(steps.length).toBeGreaterThanOrEqual(2);
    expect(steps[0]).not.toBe(steps[1]);
    expect(
      tracker.update({
        entities: lowAfterReconnect,
        tick: 235,
        nowSec: 19,
        dt: STEP_INTERVAL_SEC,
        playing: true,
        myMoving: false,
      }),
    ).toEqual([]);
    expect(
      tracker.update({
        entities: lowAfterReconnect,
        tick: 236,
        nowSec: 20,
        dt: STEP_INTERVAL_SEC,
        playing: false,
        myMoving: true,
      }),
    ).toEqual([]);
  });

  it('W17b 櫃檯 miss 只抑制一位離場，其他付完錢的櫃檯客人仍播關門聲', () => {
    const tracker = new KitchenCueTracker();
    const standOrder = (stand: number): Json =>
      ({ r: ['cola'], got: 0, b: 100, d: 300, n: 200, stand }) as unknown as Json;
    const entities = (map: Record<string, Json>) => new Map<string, Json>(Object.entries(map));

    // 首幀兩位客人同時在櫃檯 stand 0、1
    tracker.update({
      entities: entities({ o1: standOrder(0), o2: standOrder(1) }),
      tick: 100,
      nowSec: 1,
      dt: 0.05,
      playing: true,
      myMoving: false,
    });
    // stand 0 因 miss（不帶 id）離開：只壓制 1 位離場，stand 0 不播關門聲
    tracker.noteEvent({ k: 105, e: 'miss' });
    expect(
      tracker.update({
        entities: entities({ o2: standOrder(1) }),
        tick: 105,
        nowSec: 2,
        dt: 0.05,
        playing: true,
        myMoving: false,
      }),
    ).toEqual([]);
    // 5 ticks 後 stand 1 付完錢離開：不可被前一次 miss 的 40-tick 全域視窗壓掉
    expect(
      tracker.update({
        entities: entities({}),
        tick: 110,
        nowSec: 3,
        dt: 0.05,
        playing: true,
        myMoving: false,
      }),
    ).toEqual([{ name: 'leave' }]);
  });

  it('W17b KitchenCueTracker.bind：依真實地圖步行距離延後關門聲（桌邊與櫃檯）', () => {
    const diningLevel = levelById('1-4')!;
    const diningMap = parseLevel(diningLevel);
    const chair = diningMap.stations.find((s) => s.kind === 'chair')!;
    const chairWalk = guestWalkTicksForDistance(pathDistance(guestPathToChair(diningMap, chair)));
    expect(chairWalk).toBeGreaterThan(2);

    const diningTracker = new KitchenCueTracker();
    diningTracker.bind(diningLevel, diningMap);
    const entities = (map: Record<string, Json>) => new Map<string, Json>(Object.entries(map));
    const seatOrder = (at: string): Json =>
      ({ r: ['tomato-salad'], got: 0, b: 100, d: 400, n: 300, at }) as unknown as Json;

    diningTracker.update({
      entities: entities({ o1: seatOrder(chair.id) }),
      tick: 100,
      nowSec: 1,
      dt: 0.05,
      playing: true,
      myMoving: false,
    });
    // 剛離開座位時還沒走到門口，不可立刻播關門聲
    expect(
      diningTracker.update({
        entities: entities({}),
        tick: 101,
        nowSec: 2,
        dt: 0.05,
        playing: true,
        myMoving: false,
      }),
    ).toEqual([]);
    expect(
      diningTracker.update({
        entities: entities({}),
        tick: 101 + chairWalk - 1,
        nowSec: 2.5,
        dt: 0.05,
        playing: true,
        myMoving: false,
      }),
    ).toEqual([]);
    // 走到門口（tick = 101 + chairWalk）時播一次關門聲
    expect(
      diningTracker.update({
        entities: entities({}),
        tick: 101 + chairWalk,
        nowSec: 3,
        dt: 0.05,
        playing: true,
        myMoving: false,
      }),
    ).toEqual([{ name: 'leave' }]);

    // 櫃檯關：bind 後同樣依 stand 到門口的步行距離延後關門聲
    const counterLevel = levelById('2-1')!;
    const counterMap = parseLevel(counterLevel);
    const standWalk = guestWalkTicksForDistance(
      pathDistance(guestPathToStand(counterLevel.lane!, counterLevel.stand![0]!)),
    );
    expect(standWalk).toBeGreaterThan(2);

    const counterTracker = new KitchenCueTracker();
    counterTracker.bind(counterLevel, counterMap);
    const standOrder: Json = { r: ['cola'], got: 0, b: 100, d: 400, n: 300, stand: 0 } as unknown as Json;
    counterTracker.update({
      entities: entities({ o1: standOrder }),
      tick: 100,
      nowSec: 1,
      dt: 0.05,
      playing: true,
      myMoving: false,
    });
    expect(
      counterTracker.update({
        entities: entities({}),
        tick: 101,
        nowSec: 2,
        dt: 0.05,
        playing: true,
        myMoving: false,
      }),
    ).toEqual([]);
    expect(
      counterTracker.update({
        entities: entities({}),
        tick: 101 + standWalk - 1,
        nowSec: 2.5,
        dt: 0.05,
        playing: true,
        myMoving: false,
      }),
    ).toEqual([]);
    expect(
      counterTracker.update({
        entities: entities({}),
        tick: 101 + standWalk,
        nowSec: 3,
        dt: 0.05,
        playing: true,
        myMoving: false,
      }),
    ).toEqual([{ name: 'leave' }]);
  });

  it('W17b 房間進出與準備（RoomAudioTracker）：剛進房與重連不補播', () => {
    const tracker = new RoomAudioTracker();
    const roomWith = (
      seats: Array<{ i: number; on: boolean; ready: boolean }>,
      phase: RoomState['phase'] = 'lobby',
    ): RoomState => ({ code: 'AB2C', phase, level: '1-1', host: 0, unlocked: ['1-1'], seats }) as RoomState;

    // 剛進房看到已在場的朋友：不補播
    expect(
      tracker.update(
        roomWith([
          { i: 0, on: true, ready: false },
          { i: 1, on: true, ready: true },
        ]),
        0,
        true,
      ),
    ).toEqual([]);
    // 朋友加入
    expect(
      tracker.update(
        roomWith([
          { i: 0, on: true, ready: false },
          { i: 1, on: true, ready: true },
          { i: 2, on: true, ready: false },
        ]),
        0,
        true,
      ),
    ).toEqual(['join']);
    // 重複相同狀態不重複響
    expect(
      tracker.update(
        roomWith([
          { i: 0, on: true, ready: false },
          { i: 1, on: true, ready: true },
          { i: 2, on: true, ready: false },
        ]),
        0,
        true,
      ),
    ).toEqual([]);
    // 朋友按準備
    expect(
      tracker.update(
        roomWith([
          { i: 0, on: true, ready: false },
          { i: 1, on: true, ready: true },
          { i: 2, on: true, ready: true },
        ]),
        0,
        true,
      ),
    ).toEqual(['ready']);
    // 取消準備不響
    expect(
      tracker.update(
        roomWith([
          { i: 0, on: true, ready: false },
          { i: 1, on: true, ready: true },
          { i: 2, on: true, ready: false },
        ]),
        0,
        true,
      ),
    ).toEqual([]);
    // 朋友離開
    expect(
      tracker.update(
        roomWith([
          { i: 0, on: true, ready: false },
          { i: 1, on: true, ready: true },
        ]),
        0,
        true,
      ),
    ).toEqual(['gone']);
    // 斷線重連後人數變化：靜默對齊、不補播
    expect(tracker.update(roomWith([{ i: 0, on: true, ready: false }]), 0, false)).toEqual([]);
    expect(
      tracker.update(
        roomWith([
          { i: 0, on: true, ready: false },
          { i: 3, on: true, ready: true },
        ]),
        0,
        true,
      ),
    ).toEqual([]);
  });

  it('隊友的小動作放小聲，做不到的提示只有自己聽到', () => {
    expect(loudness('take', true)).toBe(1);
    expect(loudness('take', false)).toBeLessThan(0.5);
    expect(loudness('nope', false)).toBe(0);
    expect(loudness('warn', false)).toBe(1);
  });

  it('door / chatter / leave 都在音效表中；chatter 規格符合 3–6 音節、0.6–1.2 秒、音量低於門聲一半', () => {
    for (const name of ['door', 'chatter', 'leave']) expect(SFX_NAMES).toContain(name);
    const seenFreqs = new Set<number>();
    for (let id = 1; id <= 20; id++) {
      const spec = chatterSpec(id);
      expect(spec.syllables.length).toBeGreaterThanOrEqual(3);
      expect(spec.syllables.length).toBeLessThanOrEqual(6);
      expect(spec.duration).toBeGreaterThanOrEqual(0.6);
      expect(spec.duration).toBeLessThanOrEqual(1.2);
      for (const s of spec.syllables) {
        expect(s.gain).toBeLessThan(DOOR_GAIN / 2);
        expect(s.freq).toBeLessThan(300);
      }
      seenFreqs.add(Math.round(spec.syllables[0]!.freq));
    }
    expect(seenFreqs.size).toBeGreaterThan(5);
  });

  it('進門音效閘道：0.5 秒內只響一次門聲、最多兩個說話聲；警告讓開；重連不補播', () => {
    const gate = new EntranceAudioGate();
    const guest = (id: number, k: number): GameEvent => ({
      k,
      e: 'guest',
      x: { id, open: k, seat: k + 20 },
    });

    // 0.5 秒內 3 位進門：第 1 位門聲+說話，第 2 位只說話，第 3 位都不播
    expect(gate.decide(guest(1, 100), 10.0).map((c) => c.name)).toEqual(['door', 'chatter']);
    expect(gate.decide(guest(2, 102), 10.1).map((c) => c.name)).toEqual(['chatter']);
    expect(gate.decide(guest(3, 104), 10.2)).toEqual([]);

    // 過 0.5 秒後恢復
    const after = gate.decide(guest(4, 112), 10.0 + Math.max(DOOR_DEDUPE_SEC, CHATTER_DEDUPE_SEC) + 0.05);
    expect(after.map((c) => c.name)).toEqual(['door', 'chatter']);

    // 有著火警告或剛收到 call / fire / warn 時，chatter 讓開不播
    expect(gate.decide(guest(5, 130), 12.0, true).map((c) => c.name)).toEqual(['door']);
    expect(gate.decide({ k: 135, e: 'call' }, 13.0).map((c) => c.name)).toEqual(['call']);
    expect(gate.decide(guest(6, 136), 13.2).map((c) => c.name)).toEqual(['door']);
    expect(gate.decide(guest(7, 160), 13.0 + WARN_DUCK_SEC + 0.1).map((c) => c.name)).toEqual([
      'door',
      'chatter',
    ]);

    // 壓制期間與過期 tick（重連補發）不補播
    gate.suppressEntrance(20.0);
    expect(gate.decide(guest(8, 170), 19.5)).toEqual([]);
    expect(gate.decide(guest(9, 100), 21.0)).toEqual([]);
  });
});

describe.each([
  ['廚房', KITCHEN],
  ['大廳', LOBBY],
])('音樂：%s', (_, song) => {
  it('旋律和和弦小節數相同，音高都在舒服的範圍，音不會超出小節', () => {
    expect(song.lead).toHaveLength(song.chords.length);
    for (const bar of song.lead) {
      for (const [at, n, len] of bar) {
        expect(at).toBeGreaterThanOrEqual(0);
        expect(at + len).toBeLessThanOrEqual(17);
        expect(n).toBeGreaterThanOrEqual(65);
        expect(n).toBeLessThanOrEqual(88);
      }
    }
  });

  it('循環無縫接回開頭；同時發聲數量有上限', () => {
    const steps = SONG_STEPS(song);
    expect(notesAt(song, steps)).toEqual(notesAt(song, 0));
    for (let s = 0; s < steps; s++) expect(notesAt(song, s, true).length).toBeLessThanOrEqual(12);
  });
});
