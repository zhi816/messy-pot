import { describe, expect, it } from 'vitest';
import {
  type GuestPose,
  GuestTracker,
  guestPoseOnPath,
  nudgeGuestsFromChefs,
  openingWalkTicks,
  reversePartialPath,
  seatFacingYaw,
} from '../../../src/client/play/model/guests.ts';
import type { Json } from '../../../src/shared/entities.ts';
import {
  guestPathToChair,
  guestWalkTicksForDistance,
  pathDistance,
} from '../../../src/shared/levels/guest-path.ts';
import { levelById } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';
import { Game } from '../../../src/shared/sim/game.ts';
import type {
  CallWire,
  GuestWalkWire,
  OrderWire,
  PendingCallWire,
  StationWire,
} from '../../../src/shared/sim/types.ts';
import { Bot } from '../../helpers/bot.ts';

const setEnt = <T>(m: Map<string, Json>, key: string, value: T) => m.set(key, value as unknown as Json);

describe('客人位置與進出門模型（model/guests.ts）', () => {
  it('guestPoseOnPath 等速插值並依轉角切線更新方向；reversePartialPath 原路反轉回門', () => {
    const path = [
      [0, 0],
      [2, 0],
      [2, 2],
    ] as const;
    // 前半段向右（+x）
    const p1 = guestPoseOnPath(path, 0, 40, 10);
    expect(p1.x).toBeCloseTo(1, 5);
    expect(p1.y).toBeCloseTo(0, 5);
    expect(p1.yaw).toBeCloseTo(Math.PI / 2, 5);
    // 後半段向下（+y）
    const p2 = guestPoseOnPath(path, 0, 40, 30);
    expect(p2.x).toBeCloseTo(2, 5);
    expect(p2.y).toBeCloseTo(1, 5);
    expect(p2.yaw).toBeCloseTo(0, 5);

    // 走到 (2, 1) 時折返：先回到轉角 (2, 0)，再回到門口 (0, 0)
    const rev = reversePartialPath(path, 0, 40, 30);
    expect(rev).toEqual([
      [2, 1],
      [2, 0],
      [0, 0],
    ]);
  });

  it('暫停時 tick 不變，進門中客人完全停住；開工時就在的客人從門走進來坐好', () => {
    const lv = levelById('1-3')!;
    const map = parseLevel(lv);
    const chair = map.stations.find((s) => s.kind === 'chair')!;
    const path = guestPathToChair(map, chair);
    const walkTicks = guestWalkTicksForDistance(pathDistance(path));
    const tracker = new GuestTracker(lv, map);

    // 剛開工（第 0 個 tick）在門口，照路線距離走完（openingWalkTicks）時坐好
    const openEnt = new Map<string, Json>();
    setEnt<OrderWire>(openEnt, 'o0', { r: ['plain-noodles'], got: 0, b: 0, d: null, n: 600, at: chair.id });
    const atDoor = tracker.update(openEnt, 0)[0]!;
    expect(atDoor.phase).toBe('entering');
    expect(atDoor.x).toBeCloseTo(path[0]![0], 5);
    expect(atDoor.y).toBeCloseTo(path[0]![1], 5);
    const seated = tracker.update(openEnt, openingWalkTicks(path))[0]!;
    expect(seated.phase).toBe('seated');
    expect(seated.moving).toBe(false);
    expect(seated.x).toBeCloseTo(chair.x, 5);
    expect(seated.y).toBeCloseTo(chair.y, 5);
    expect(seated.yaw).toBeCloseTo(seatFacingYaw(map, chair), 5);

    // 另一位進門中：暫停時兩次呼叫相同 tick 位置完全相同
    const walkEnt = new Map<string, Json>();
    setEnt<GuestWalkWire>(walkEnt, 'w5', { id: 5, at: chair.id, k0: 100, k1: 100 + walkTicks });
    const a = tracker.update(walkEnt, 100 + Math.floor(walkTicks / 2)).find((g) => g.seed === 5)!;
    const b = tracker.update(walkEnt, 100 + Math.floor(walkTicks / 2)).find((g) => g.seed === 5)!;
    expect(b).toEqual(a);
    expect(a.phase).toBe('entering');
    expect(a.moving).toBe(true);
  });

  it('吃飯與點名結帳期間維持原種子留在位子上；續點不離開；結束後才原路走出門', () => {
    const lv = levelById('1-3')!;
    const map = parseLevel(lv);
    const chair = map.stations.find((s) => s.kind === 'chair')!;
    const path = guestPathToChair(map, chair);
    const tracker = new GuestTracker(lv, map);

    // 坐下
    const e1 = new Map<string, Json>();
    setEnt<OrderWire>(e1, 'o1', { r: ['plain-noodles'], got: 0, b: 10, d: 500, n: 490, at: chair.id });
    const s1 = tracker.update(e1, 10);
    expect(s1).toHaveLength(1);
    expect(s1[0]!.seed).toBe(1);
    expect(s1[0]!.phase).toBe('seated');

    // 上菜開始吃（o1 消失，station.eat 出現）：保留 seed 1、不離開
    const e2 = new Map<string, Json>();
    setEnt<StationWire>(e2, chair.id, { eat: 80 });
    const s2 = tracker.update(e2, 40);
    expect(s2).toHaveLength(1);
    expect(s2[0]!.seed).toBe(1);
    expect(s2[0]!.phase).toBe('eating');

    // 吃完進入指名結帳（eat 消失，n 出現）：仍保留 seed 1
    const e3 = new Map<string, Json>();
    setEnt<CallWire>(e3, 'n', { at: chair.id, seat: 0, k: 80, g: 100, pay: 30, tip: 10 });
    const s3 = tracker.update(e3, 82);
    expect(s3).toHaveLength(1);
    expect(s3[0]!.seed).toBe(1);
    expect(s3[0]!.phase).toBe('seated');

    // 結帳後直接續點（o2 出現）：保留 seed 1、沒有離開動畫
    const e4 = new Map<string, Json>();
    setEnt<OrderWire>(e4, 'o2', { r: ['stir-fried-greens'], got: 0, b: 90, d: 600, n: 510, at: chair.id });
    const s4 = tracker.update(e4, 90);
    expect(s4).toHaveLength(1);
    expect(s4[0]!.seed).toBe(1);
    expect(s4[0]!.phase).toBe('seated');

    // 訂單清空（生氣離開或結完帳）：立刻轉成 leaving 沿原路走出門
    const e5 = new Map<string, Json>();
    const leavingStart = tracker.update(e5, 100);
    expect(leavingStart).toHaveLength(1);
    expect(leavingStart[0]!.phase).toBe('leaving');
    expect(leavingStart[0]!.seed).toBe(1);
    expect(leavingStart[0]!.x).toBeCloseTo(chair.x, 5);
    expect(leavingStart[0]!.y).toBeCloseTo(chair.y, 5);

    const revTicks = guestWalkTicksForDistance(pathDistance([...path].reverse()));
    const mid = tracker.update(e5, 100 + Math.floor(revTicks / 2));
    expect(mid[0]!.phase).toBe('leaving');
    expect(Math.hypot(mid[0]!.x - path[0]![0], mid[0]!.y - path[0]![1])).toBeLessThan(
      Math.hypot(chair.x - path[0]![0], chair.y - path[0]![1]),
    );
    // 到達門口後移除
    expect(tracker.update(e5, 100 + revTicks)).toEqual([]);
  });

  it('走到一半被取消（如隊友斷線）時轉身走回門；櫃檯客人離開走 lane；重連不補播離開動畫', () => {
    const lv = levelById('1-3')!;
    const map = parseLevel(lv);
    const chair = map.stations.find((s) => s.kind === 'chair')!;
    const path = guestPathToChair(map, chair);
    const walkTicks = guestWalkTicksForDistance(pathDistance(path));
    const tracker = new GuestTracker(lv, map);

    // 進門到一半
    const ent = new Map<string, Json>();
    setEnt<GuestWalkWire>(ent, 'w9', { id: 9, at: chair.id, k0: 100, k1: 100 + walkTicks });
    const midTick = 100 + Math.floor(walkTicks / 2);
    const pMid = tracker.update(ent, midTick)[0]!;
    expect(pMid.phase).toBe('entering');

    // w9 消失且沒有 o9：立刻 turning-back 從 pMid 原路返回門口
    const empty = new Map<string, Json>();
    const back = tracker.update(empty, midTick + 1);
    expect(back).toHaveLength(1);
    expect(back[0]!.phase).toBe('turning-back');
    expect(back[0]!.seed).toBe(9);
    expect(back[0]!.x).toBeCloseTo(pMid.x, 5);
    expect(back[0]!.y).toBeCloseTo(pMid.y, 5);

    // 斷線 5 秒重連（tick 大跳躍 +100）：清空舊退出動畫，直接對齊新快照
    const afterReconnect = tracker.update(empty, midTick + 101);
    expect(afterReconnect).toEqual([]);

    // 櫃檯關客人（3-6 stand）：離開走 lane 返回門
    const l36 = levelById('3-6')!;
    const map36 = parseLevel(l36);
    const t36 = new GuestTracker(l36, map36);
    const c1 = new Map<string, Json>();
    setEnt<OrderWire>(c1, 'o1', { r: ['tray-egg'], got: 0, b: 0, d: 500, n: 500, stand: 0 });
    expect(t36.update(c1, 10)[0]!.stand).toBe(0);
    const leave36 = t36.update(new Map(), 11);
    expect(leave36).toHaveLength(1);
    expect(leave36[0]!.phase).toBe('leaving');

    // 靠近廚師時客人往旁微讓
    const nudged = nudgeGuestsFromChefs(leave36, [{ x: leave36[0]!.x, y: leave36[0]!.y }], map36.grid);
    expect(Math.hypot(nudged[0]!.x - leave36[0]!.x, nudged[0]!.y - leave36[0]!.y)).toBeGreaterThan(0.2);
  });

  it('桌邊續點空檔（again: 1）與櫃檯指名結帳（o → p → n）：全程同外觀、不出假客人', () => {
    // 1. 桌邊 again: 1 空檔維持原位與原 seed，第二單到也不離開
    const l16 = levelById('1-6')!;
    const map16 = parseLevel(l16);
    const chair = map16.stations.find((s) => s.kind === 'chair')!;
    const t16 = new GuestTracker(l16, map16);

    const e1 = new Map<string, Json>();
    setEnt<OrderWire>(e1, 'o5', { r: ['plain-noodles'], got: 0, b: 1, d: 501, n: 500, at: chair.id });
    expect(t16.update(e1, 10)[0]).toMatchObject({ seed: 5, phase: 'seated', at: chair.id });

    const e2 = new Map<string, Json>();
    setEnt<StationWire>(e2, chair.id, { eat: 50, again: 1 });
    expect(t16.update(e2, 20)[0]).toMatchObject({ seed: 5, phase: 'eating', at: chair.id });

    // eat 結束但第二張單還沒來，只剩 again: 1：必須繼續坐著
    const e3 = new Map<string, Json>();
    setEnt<StationWire>(e3, chair.id, { again: 1 });
    const gap = t16.update(e3, 51);
    expect(gap).toHaveLength(1);
    expect(gap[0]).toMatchObject({ seed: 5, phase: 'seated', moving: false, at: chair.id });

    const e4 = new Map<string, Json>();
    setEnt<OrderWire>(e4, 'o8', { r: ['beef-noodles'], got: 0, b: 55, d: 555, n: 500, at: chair.id });
    const second = t16.update(e4, 55);
    expect(second).toHaveLength(1);
    expect(second[0]).toMatchObject({ seed: 5, phase: 'seated', at: chair.id });

    // 2. 櫃檯 o → p → n（n.at 為出餐口）→ 清空：全程留在 stand，出餐口不長假客人
    const l24 = levelById('2-4')!;
    const map24 = parseLevel(l24);
    const serve = map24.stations.find((s) => s.kind === 'serve')!;
    const t24 = new GuestTracker(l24, map24);
    const [sx, sy] = l24.stand![3]!;

    const c1 = new Map<string, Json>();
    setEnt<OrderWire>(c1, 'o12', { r: ['milk-tea'], got: 0, b: 1, d: 500, n: 500, stand: 3, named: 1 });
    expect(t24.update(c1, 10)[0]).toMatchObject({ seed: 12, phase: 'seated', stand: 3, x: sx, y: sy });

    const c2 = new Map<string, Json>();
    setEnt<PendingCallWire>(c2, 'p', { id: 12, stand: 3 });
    const pendingPose = t24.update(c2, 20);
    expect(pendingPose).toHaveLength(1);
    expect(pendingPose[0]).toMatchObject({ seed: 12, phase: 'seated', stand: 3, x: sx, y: sy });

    const c3 = new Map<string, Json>();
    setEnt<CallWire>(c3, 'n', { id: 12, at: serve.id, stand: 3, seat: 0, k: 60, g: 100, pay: 40, tip: 10 });
    const callPose = t24.update(c3, 60);
    expect(callPose).toHaveLength(1);
    expect(callPose[0]).toMatchObject({ seed: 12, phase: 'seated', stand: 3, x: sx, y: sy });

    // 收完錢後才從站位 3 沿 lane 走出門
    const leaving = t24.update(new Map(), 70);
    expect(leaving).toHaveLength(1);
    expect(leaving[0]).toMatchObject({ seed: 12, phase: 'leaving', stand: 3, x: sx, y: sy });
  });

  it.each([
    ['1-6', 2, { pause: 6, stepEvery: 1 }],
    ['1-6', 4, { pause: 6, stepEvery: 2 }],
    ['2-4', 2, { pause: 6, stepEvery: 1 }],
    ['2-4', 4, { pause: 6, stepEvery: 1 }],
    ['3-6', 2, { pause: 6, stepEvery: 1 }],
    ['3-6', 4, { pause: 6, stepEvery: 1, disconnectAt: 800, reconnectAt: 1200 }],
  ] as const)(
    '機器人實戰逐 tick 檢查（%s %iP %o）：無憑空出現消失、瞬移、重複 seed 或站位重疊',
    (id: string, crew: number, opts: {
      pause: number;
      stepEvery: number;
      disconnectAt?: number;
      reconnectAt?: number;
    }) => {
      const lv = levelById(id)!;
      const game = new Game(lv, crew);
      const bots = Array.from({ length: crew }, (_, seat) => {
        game.addChef(seat);
        return { bot: new Bot(seat, lv), ready: seat * 3 };
      });
      const tracker = new GuestTracker(lv, game.map);
      const door =
        lv.service === 'counter'
          ? { x: lv.lane![0]![0], y: lv.lane![0]![1] }
          : { x: game.map.entrance!.x, y: game.map.entrance!.y };
      const standCount = lv.stand?.length ?? 0;
      const spawnTol = opts.stepEvery === 1 ? 0.5 : 0.85;
      const exitTol = opts.stepEvery === 1 ? 0.65 : 1.05;

      const ent0 = new Map<string, Json>(Object.entries(game.entities()));
      let prev = new Map<string, GuestPose>(tracker.update(ent0, 0).map((g) => [g.key, g]));

      for (let n = 0; n < 12_000 && !game.over; n++) {
        if (opts.disconnectAt !== undefined && game.tick === opts.disconnectAt) {
          game.halt(2);
          game.halt(3);
        }
        if (opts.reconnectAt !== undefined && game.tick === opts.reconnectAt) {
          game.resume(2);
          game.resume(3);
        }
        let view: {
          level: typeof lv;
          map: typeof game.map;
          tick: number;
          entities: Map<string, Json>;
        } | null = null;
        for (const b of bots) {
          const chef = game.chefs.get(b.bot.seat)!;
          if (chef.off !== null) continue;
          if (chef.goal || chef.job) b.ready = game.tick + opts.pause;
          if (game.tick < b.ready) continue;
          view ??= {
            level: lv,
            map: game.map,
            tick: game.tick,
            entities: new Map<string, Json>(Object.entries(game.entities())),
          };
          const act = b.bot.think(view);
          if (!act) continue;
          game.interact(b.bot.seat, act, game.tick);
          view.entities = new Map<string, Json>(Object.entries(game.entities()));
        }
        game.step();
        if (game.over || game.tick % opts.stepEvery !== 0) continue;

        const nowList = tracker.update(new Map<string, Json>(Object.entries(game.entities())), game.tick);
        const now = new Map<string, GuestPose>();
        const seeds = new Set<number>();
        const standingStands = new Map<number, number>();
        let standingTotal = 0;

        for (const g of nowList) {
          expect(seeds.has(g.seed), `${id} ${crew}P t=${game.tick} 重複 seed ${g.seed}`).toBe(false);
          seeds.add(g.seed);
          now.set(g.key, g);

          if (!g.moving && g.stand !== undefined) {
            standingTotal++;
            standingStands.set(g.stand, (standingStands.get(g.stand) ?? 0) + 1);
          }

          const old = prev.get(g.key);
          if (!old) {
            if (g.phase === 'entering') {
              const distDoor = Math.hypot(g.x - door.x, g.y - door.y);
              const laneStart = lv.lane?.[0];
              const distLane = laneStart ? Math.hypot(g.x - laneStart[0], g.y - laneStart[1]) : Infinity;
              const dist = Math.min(distDoor, distLane);
              expect(
                dist,
                `${id} ${crew}P t=${game.tick} ${g.key} 憑空出現在 (${g.x},${g.y})`,
              ).toBeLessThanOrEqual(spawnTol);
            } else if (g.phase === 'leaving' || g.phase === 'turning-back') {
              const sameSeed = [...prev.values()].some((p) => p.seed === g.seed);
              expect(sameSeed, `${id} ${crew}P t=${game.tick} 退出客人無前身 seed=${g.seed}`).toBe(true);
            } else {
              throw new Error(`${id} ${crew}P t=${game.tick} 客人憑空坐下 ${JSON.stringify(g)}`);
            }
          } else {
            const moved = Math.hypot(g.x - old.x, g.y - old.y);
            expect(
              moved,
              `${id} ${crew}P t=${game.tick} ${g.key} 瞬移 ${moved.toFixed(2)} 格`,
            ).toBeLessThanOrEqual(1);
          }
        }

        for (const [k, old] of prev) {
          if (now.has(k)) continue;
          const becameExit = nowList.some(
            (g) => g.seed === old.seed && (g.phase === 'leaving' || g.phase === 'turning-back'),
          );
          if (!becameExit) {
            const distDoor = Math.hypot(old.x - door.x, old.y - door.y);
            const laneStart = lv.lane?.[0];
            const distLane = laneStart ? Math.hypot(old.x - laneStart[0], old.y - laneStart[1]) : Infinity;
            const dist = Math.min(distDoor, distLane);
            expect(
              dist,
              `${id} ${crew}P t=${game.tick} ${k} 在 (${old.x},${old.y}) 憑空消失`,
            ).toBeLessThanOrEqual(exitTol);
          }
        }

        if (standCount > 0 && standingTotal <= standCount) {
          for (const [stIdx, count] of standingStands) {
            expect(count, `${id} ${crew}P t=${game.tick} 站位 ${stIdx} 重疊 ${count} 人`).toBe(1);
          }
        }

        prev = now;
      }
    },
  );

  it('W24：桌邊、櫃檯、自助餐三種客人續點後，中途重連的人看到的顏色種子也要一樣', () => {
    // 1. 桌邊續點（真的跑 Game，讓同一位客人從 o0 吃到續點 o1；改用無帶位模式的 4-5）
    const l45 = levelById('4-5')!;
    const lvTable = { ...l45, secondRoundEvery: 1, party: [] };
    const game = new Game(lvTable, 1);
    game.addChef(0);
    const trackerA = new GuestTracker(lvTable, game.map);
    // 開店先備料（問題 13）：等第一位客人進門
    for (let i = 0; i < 2000 && !Object.keys(game.entities()).some((k) => k[0] === 'o'); i++) game.step();

    const firstEnt = game.entities();
    const firstOrderEntry = Object.entries(firstEnt).find(([k]) => k[0] === 'o');
    expect(firstOrderEntry).toBeDefined();
    const [firstKey, firstOrder] = firstOrderEntry! as unknown as [string, OrderWire];
    const chairId = firstOrder.at!;
    const firstSeed = Number(firstKey.slice(1));
    trackerA.update(new Map(Object.entries(firstEnt) as [string, Json][]), game.tick);

    // 點餐＋直接送齊上菜，觸發吃飯與 again
    const orderState = game.save().orders[0]!;
    const dish = orderState.r[0]!;
    game.chefs.get(0)!.hold = null;
    game.interact(0, chairId, game.tick);
    for (let i = 0; i < 60 && game.save().orders[0]?.ask; i++) game.step();
    game.chefs.get(0)!.hold = { t: 'plate', c: [] };
    // 直接把菜送完：透過 serve 模擬吃完再續點
    const save = game.save();
    save.orders = save.orders.slice(0, 1);
    save.orders[0]!.again = true;
    save.orders[0]!.got = (1 << save.orders[0]!.r.length) - 2;
    const g2 = Game.load(lvTable, save);
    const chair = g2.map.byId.get(chairId)!;
    const lastDish = save.orders[0]!.r.at(-1)!;
    const rec = {
      'plain-noodles': ['boil(noodle)', 'soup'],
    }[lastDish];
    void dish;
    void chair;
    void rec;
    // 用真實 eat → again → 第二張單（不同單號）檢驗
    const sEat = g2.save();
    const st = sEat.stations.find(([id]) => id === chairId)![1];
    sEat.orders = [];
    st.eat = sEat.tick + 10;
    st.again = true;
    (st as { guest?: number }).guest = firstSeed;
    const gEat = Game.load(lvTable, sEat);
    trackerA.update(new Map(Object.entries(gEat.entities()) as [string, Json][]), gEat.tick);

    // 吃飯中與 again 空檔中途重連，都保留 firstSeed
    const eatEnt = new Map(Object.entries(gEat.entities()) as [string, Json][]);
    expect(
      new GuestTracker(lvTable, gEat.map).update(eatEnt, gEat.tick).find((g) => g.at === chairId)!.seed,
    ).toBe(firstSeed);

    // 推進到吃完並產生續點的第二張單（新單號 != firstSeed）
    let secondEnt = gEat.entities();
    for (let i = 0; i < 300; i++) {
      gEat.step();
      secondEnt = gEat.entities();
      if (
        Object.entries(secondEnt).some(([k, v]) => k[0] === 'o' && (v as unknown as OrderWire).at === chairId)
      ) {
        break;
      }
    }
    const secondOrder = Object.entries(secondEnt).find(
      ([k, v]) => k[0] === 'o' && (v as unknown as OrderWire).at === chairId,
    );
    expect(secondOrder).toBeDefined();
    const secondId = Number(secondOrder![0].slice(1));
    expect(secondId).not.toBe(firstSeed);

    const entMap = new Map(Object.entries(secondEnt) as [string, Json][]);
    const poseA = trackerA.update(entMap, gEat.tick).find((g) => g.at === chairId)!;
    const trackerB = new GuestTracker(lvTable, gEat.map); // 中途重連的人
    const poseB = trackerB.update(entMap, gEat.tick).find((g) => g.at === chairId)!;
    expect(poseB.seed).toBe(poseA.seed);
    expect(poseB.seed).toBe(firstSeed);

    // 續點客人進入指名結帳（CallWire 帶 guest），重連者看到的顏色種子一樣是 firstSeed
    const callEnt = new Map<string, Json>();
    setEnt<CallWire>(callEnt, 'n', {
      id: secondId,
      guest: firstSeed,
      at: chairId,
      seat: 0,
      k: gEat.tick + 10,
      g: 100,
      pay: 30,
      tip: 10,
    });
    expect(new GuestTracker(lvTable, gEat.map).update(callEnt, gEat.tick + 10)[0]!.seed).toBe(firstSeed);

    // 2. 櫃檯客人帶 guest（續點與結帳）中途重連顏色一致
    const l24 = levelById('2-4')!;
    const map24 = parseLevel(l24);
    const cEnt = new Map<string, Json>();
    setEnt<OrderWire>(cEnt, 'o9', { r: ['milk-tea'], got: 0, b: 20, d: 520, n: 500, stand: 2, guest: 3 });
    const cA = new GuestTracker(l24, map24);
    const cB = new GuestTracker(l24, map24);
    const cPrev = new Map<string, Json>();
    setEnt<OrderWire>(cPrev, 'o3', { r: ['milk-tea'], got: 0, b: 1, d: 500, n: 500, stand: 2 });
    cA.update(cPrev, 5);
    expect(cA.update(cEnt, 25)[0]!.seed).toBe(3);
    expect(cB.update(cEnt, 25)[0]!.seed).toBe(3);

    // 3. 自助餐續點：真的跑 Game，吃飯與續點後重連 seed 仍保留第一張單的單號
    const l52 = levelById('5-2')!;
    const lvBuffet = { ...l52, secondRoundEvery: 1 };
    const gb = new Game(lvBuffet, 1);
    gb.addChef(0);
    // 開店先備料（問題 13）：等第一位客人進門
    for (let i = 0; i < 2000 && !Object.keys(gb.entities()).some((k) => k[0] === 'o'); i++) gb.step();
    const bFirstEntry = Object.entries(gb.entities()).find(([k]) => k[0] === 'o');
    expect(bFirstEntry).toBeDefined();
    const [bKey, bOrder] = bFirstEntry! as unknown as [string, OrderWire];
    const bChairId = bOrder.at!;
    const bFirstSeed = Number(bKey.slice(1));
    const bSave = gb.save();
    const bSt = bSave.stations.find(([id]) => id === bChairId)![1];
    bSave.orders = [];
    bSt.eat = bSave.tick + 10;
    bSt.again = true;
    bSt.guest = bFirstSeed;
    const gbEat = Game.load(lvBuffet, bSave);
    const bA = new GuestTracker(lvBuffet, gbEat.map);
    bA.update(new Map(Object.entries(gbEat.entities()) as [string, Json][]), gbEat.tick);
    let bSecondEnt = gbEat.entities();
    for (let i = 0; i < 300; i++) {
      gbEat.step();
      bSecondEnt = gbEat.entities();
      if (
        Object.entries(bSecondEnt).some(
          ([k, v]) => k[0] === 'o' && (v as unknown as OrderWire).at === bChairId,
        )
      ) {
        break;
      }
    }
    const bSecondMap = new Map(Object.entries(bSecondEnt) as [string, Json][]);
    const bPoseA = bA.update(bSecondMap, gbEat.tick).find((g) => g.at === bChairId)!;
    const bPoseB = new GuestTracker(lvBuffet, gbEat.map)
      .update(bSecondMap, gbEat.tick)
      .find((g) => g.at === bChairId)!;
    expect(bPoseB.seed).toBe(bPoseA.seed);
    expect(bPoseB.seed).toBe(bFirstSeed);
  });
});
