import { describe, expect, it } from 'vitest';
import { TICK_HZ } from '../../src/shared/config.ts';
import {
  farthestFreeStand,
  GUEST_WALK_SPEED,
  guestPathToChair,
  guestPathToStand,
  guestPosAt,
  guestWalkTicksForDistance,
  pathDistance,
} from '../../src/shared/levels/guest-path.ts';
import { LEVELS, levelById } from '../../src/shared/levels/index.ts';
import { parseLevel } from '../../src/shared/levels/parse.ts';
import { recipeOf } from '../../src/shared/recipes.ts';
import { Game } from '../../src/shared/sim/game.ts';
import { RULES } from '../../src/shared/sim/rules.ts';
import type {
  CallWire,
  GuestWalkWire,
  Item,
  OrderWire,
  PendingCallWire,
  StationWire,
} from '../../src/shared/sim/types.ts';
import { Bench } from '../helpers/kitchen.ts';

const dish = (id: string): Item => {
  const { container, parts } = recipeOf(id);
  return container === null ? { t: 'food', p: parts[0]! } : { t: 'plate', c: [...parts].sort() };
};

const walksOf = (g: Game): GuestWalkWire[] =>
  Object.entries(g.entities())
    .filter(([k]) => /^w\d+$/.test(k))
    .map(([, v]) => v as unknown as GuestWalkWire);

const ordersOf = (g: Game): [string, OrderWire][] =>
  Object.entries(g.entities()).filter(([k]) => /^o\d+$/.test(k)) as unknown as [string, OrderWire][];

describe('W5 (2/3)：客人路徑與時間（ENTRANCE.md §2–§3）', () => {
  it('28 關所有椅子與櫃檯站位都有合法路徑，走路時間照距離 4 格/秒、沒有上限（問題 61）', () => {
    for (const lv of LEVELS) {
      const map = parseLevel(lv);
      if (lv.service === 'table' || lv.service === 'buffet') {
        expect(map.entrance, `${lv.id} 應有門 E`).toBeDefined();
        const chairs = map.stations.filter((s) => s.kind === 'chair');
        expect(chairs.length).toBeGreaterThan(0);
        for (const c of chairs) {
          const path = guestPathToChair(map, c);
          expect(path.length, `${lv.id} ${c.id}`).toBeGreaterThanOrEqual(2);
          const dist = pathDistance(path);
          const ticks = guestWalkTicksForDistance(dist);
          expect(ticks).toBe(Math.max(1, Math.round((dist / GUEST_WALK_SPEED) * TICK_HZ)));
          expect(guestPosAt(path, 10, 10 + ticks, 10 + ticks)).toEqual({ x: c.x, y: c.y });
        }
      } else {
        expect(lv.lane, `${lv.id} 應有 lane`).toBeDefined();
        expect(lv.stand, `${lv.id} 應有 stand`).toBeDefined();
        for (const st of lv.stand!) {
          const path = guestPathToStand(lv.lane!, st);
          expect(path.length).toBeGreaterThanOrEqual(1);
          expect(path[0]).toEqual(lv.lane![0]);
          expect(path[path.length - 1]).toEqual(st);
          const dist = pathDistance(path);
          const ticks = guestWalkTicksForDistance(dist);
          expect(ticks).toBe(Math.max(1, Math.round((dist / GUEST_WALK_SPEED) * TICK_HZ)));
        }
      }
    }
  });

  it('平手方向固定為右、左、下、上；櫃檯永遠挑離門最遠的空站位', () => {
    const def = {
      ...levelById('1-3')!,
      id: 't-tie',
      stock: undefined,
      seating: undefined,
      size: [5, 5],
      map: ['#E###', '#,,,#', '#,,,#', '#,h,#', '#t###'],
      spawns: [
        [1, 1],
        [2, 1],
        [3, 1],
        [1, 2],
      ] as [number, number][],
      tables: [{ kind: 'round' as const, at: [1, 4] as [number, number], size: [1, 1] as [number, number] }],
    };
    const map = parseLevel(def);
    const chair = map.stations.find((s) => s.kind === 'chair')!;
    const path = guestPathToChair(map, chair);
    // 從 (1,0) → (1,1) 後，往右 (2,1) 與往下 (1,2) 等長，固定先選右 (2,1)
    expect(path[0]).toEqual([1, 0]);
    expect(path[1]).toEqual([1, 1]);
    expect(path[2]).toEqual([2, 1]);

    const lane = [
      [0, 6],
      [7, 6],
    ] as const;
    const stands = [
      [1, 6],
      [2.5, 6],
      [4, 6],
      [5.5, 6],
      [7, 6],
    ] as const;
    expect(farthestFreeStand(lane, stands, new Set())).toBe(4);
    expect(farthestFreeStand(lane, stands, new Set([4]))).toBe(3);
    expect(farthestFreeStand(lane, stands, new Set([4, 3]))).toBe(2);
    expect(farthestFreeStand(lane, stands, new Set([0, 1, 2, 3, 4]))).toBeUndefined();
  });

  it('開門時間 = 入座時間 - 走路時間；走路期間無訂單，入座那一刻才出現並開始算耐心', () => {
    const lv = { ...levelById('1-3')!, teach: false };
    const b = new Bench(lv, 2);
    const map = b.game.map;
    // 開店先備料（問題 13）：開工時尚未迎客，備料結束後第一位客人進門入座
    expect(walksOf(b.game)).toEqual([]);
    b.waitGuest();
    expect(ordersOf(b.game).length).toBeGreaterThanOrEqual(1);

    // 推進到第一位新客人開門（發出 guest 事件）
    let guestEv: { k: number; e: string; x?: unknown } | undefined;
    for (let i = 0; i < 600 && !guestEv; i++) {
      const evs = b.run(1);
      guestEv = evs.find((e) => e.e === 'guest');
    }
    expect(guestEv).toBeDefined();
    const gx = guestEv!.x as { id: number; at: string; open: number; seat: number };
    const chair = map.byId.get(gx.at)!;
    const expectedWalk = guestWalkTicksForDistance(pathDistance(guestPathToChair(map, chair)));
    expect(gx.seat - gx.open).toBe(expectedWalk);
    expect(expectedWalk).toBeGreaterThanOrEqual(1);

    // 走路中：有 w<id>，沒有 o<id>
    expect(b.game.entities()[`w${gx.id}`]).toEqual({
      id: gx.id,
      at: gx.at,
      k0: gx.open,
      k1: gx.seat,
    });
    expect(b.game.entities()[`o${gx.id}`]).toBeUndefined();

    // 走到入座前 1 tick 仍未出現
    b.run(gx.seat - gx.open - 1);
    expect(b.game.entities()[`o${gx.id}`]).toBeUndefined();

    // 入座那一 tick：w<id> 消失、o<id> 出現且耐心精準從這一刻開始（d = b + n）
    const seatEvs = b.run(1);
    expect(seatEvs.some((e) => e.e === 'order' && e.id === gx.at)).toBe(true);
    expect(b.game.entities()[`w${gx.id}`]).toBeUndefined();
    const order = b.game.entities()[`o${gx.id}`] as unknown as OrderWire;
    expect(order).toBeDefined();
    expect(order.b).toBe(gx.seat);
    expect(order.d).toBe(gx.seat + order.n);
  });

  it('座位剛空出來就來人：保留後延到「保留時間 + 走路時間」，不會兩人搶同一張椅子', () => {
    // 新 1-3 為 2 人一組自動入座（需整桌兩張椅子皆乾淨）；此測試驗證單椅保留規則，故清掉 seating
    const lv = { ...levelById('1-3')!, teach: false, seating: undefined };
    const b = new Bench(lv, 4);
    // 把目前所有椅子塞滿（讓 5 張椅子全被佔住或髒著）
    const chairs = b.game.map.stations.filter((s) => s.kind === 'chair');
    for (const c of chairs) b.game.kitchen.at(c.id).dirty = 1;
    // 清掉場上舊單但不清髒盤，模擬客滿等到預定時間過了
    for (const [k, o] of ordersOf(b.game)) {
      const id = Number(k.slice(1));
      b.game.kitchen.at(o.at!).dirty = 1;
      // 直接將訂單推進到過期並清桌
      void id;
    }
    // 送掉全部現有訂單（不洗盤，讓所有椅子都在 dirty = 1）
    for (const [, o] of ordersOf(b.game)) {
      for (const r of o.r) {
        b.give(dish(r));
        b.use(o.at!);
      }
      b.give(null);
    }
    b.run(RULES.eatTicks + 5);
    // 推進超過下一張單預定時間
    b.run(Math.round(25 * TICK_HZ));
    expect(walksOf(b.game)).toEqual([]);

    // 清空其中一張椅子 → 應該立刻保留座位並開門，seat = freeTick + walk
    const target = chairs[0]!;
    b.game.kitchen.at(target.id).dirty = 0;
    delete b.game.kitchen.at(target.id).tip;
    const freeTick = b.game.tick + 1;
    const evs = b.run(1);
    const gx = evs.find((e) => e.e === 'guest')?.x as { id: number; at: string; open: number; seat: number };
    expect(gx).toBeDefined();
    expect(gx.at).toBe(target.id);
    const walk = guestWalkTicksForDistance(pathDistance(guestPathToChair(b.game.map, target)));
    expect(gx.open).toBe(freeTick);
    expect(gx.seat).toBe(freeTick + walk);

    // 再推 1 tick：同一張椅子已被保留，絕不會再發第二個 guest 到同一張椅子
    const evs2 = b.run(1);
    expect(evs2.some((e) => e.e === 'guest' && (e.x as { at: string }).at === target.id)).toBe(false);
  });

  it('最後 30 秒內不會開門迎客（不發 guest 事件、不產生 w<id>）；存檔還原後一致', () => {
    const lv = { ...levelById('1-3')!, teach: false };
    const b = new Bench(lv, 2);
    // 先等一位正在走進門的客人，驗證 save/load 一致
    let found = false;
    for (let i = 0; i < 600 && !found; i++) {
      const evs = b.run(1);
      if (evs.some((e) => e.e === 'guest')) found = true;
    }
    expect(found).toBe(true);
    expect(walksOf(b.game).length).toBeGreaterThan(0);
    const restored = Game.load(lv, JSON.parse(JSON.stringify(b.game.save())));
    expect(restored.entities()).toEqual(b.game.entities());

    // 跑完最後 30 秒，確認最後 30 秒沒有任何 guest 事件
    const rushStart = Math.round((lv.seconds - 30) * TICK_HZ);
    const lateGuests: number[] = [];
    while (!b.game.over) {
      const evs = b.run(1);
      for (const e of evs) {
        if (e.e === 'guest' && e.k >= rushStart) lateGuests.push(e.k);
      }
    }
    expect(lateGuests).toEqual([]);
  });

  it('4-6 半場文字和換掉的菜一致；續點客人不會重走進門', () => {
    const l46 = levelById('4-6')!;
    expect(l46.change?.text).toBe('換菜單：蘑菇披薩收掉，換成培根披薩、培根起司沙拉和冰淇淋');

    const b = new Bench({ ...l46, teach: false, secondRoundEvery: 1, party: [] }, 2);
    b.waitGuest();
    const first = ordersOf(b.game)[0]![1];
    const seatId = first.at!;
    for (const r of first.r) {
      b.give(dish(r));
      b.use(seatId);
    }
    b.give(null);
    // 等吃完：續點客人應該直接原地再點，不發指向 seatId 的 guest 事件
    const evs = [];
    for (let i = 0; i < 900; i++) {
      evs.push(...b.run(1));
      if (ordersOf(b.game).some(([, o]) => o.at === seatId)) break;
    }
    expect(evs.some((e) => e.e === 'guest' && e.id === seatId)).toBe(false);
    expect(ordersOf(b.game).some(([, o]) => o.at === seatId)).toBe(true);
  });

  it('桌子全髒很久才收（延後入座）：q.shift 只會往前移、不能變大', () => {
    const lv = { ...levelById('4-6')!, teach: false, party: [] };
    const b = new Bench(lv, 4);
    const chairs = b.game.map.stations.filter((s) => s.kind === 'chair');
    // 把所有椅子先標記為髒，並送完開場單讓場上空掉進入客滿等待
    for (const c of chairs) b.game.kitchen.at(c.id).dirty = 1;
    for (const [, o] of ordersOf(b.game)) {
      for (const r of o.r) {
        b.give(dish(r));
        b.use(o.at!);
      }
      b.give(null);
    }
    b.run(RULES.eatTicks + 5);
    for (const c of chairs) {
      b.game.kitchen.at(c.id).dirty = 1;
      delete b.game.kitchen.at(c.id).tip;
    }

    let prevShift = b.game.save().queue.shift;
    // 維持全部髒盤 60 秒，期間追蹤 shift
    for (let i = 0; i < Math.round(60 * TICK_HZ); i++) {
      b.run(1);
      const nextShift = b.game.save().queue.shift;
      expect(nextShift).toBeLessThanOrEqual(prevShift);
      expect(nextShift).toBeLessThanOrEqual(0);
      prevShift = nextShift;
    }
    expect(walksOf(b.game)).toEqual([]);

    // 清空所有髒盤，確認走提早補單且延後入座時 shift 不會變大
    for (const c of chairs) b.game.kitchen.at(c.id).dirty = 0;
    let sawDelayedGuest = false;
    for (let i = 0; i < 40; i++) {
      const before = b.game.save().queue.shift;
      const evs = b.run(1);
      const after = b.game.save().queue.shift;
      expect(after).toBeLessThanOrEqual(before);
      expect(after).toBeLessThanOrEqual(0);
      for (const e of evs) {
        if (e.e === 'guest') {
          const gx = e.x as { id: number; seat: number };
          const schedSeat = b.game.plan.at[gx.id]! + before;
          if (gx.seat > schedSeat) sawDelayedGuest = true;
        }
      }
    }
    expect(sawDelayedGuest).toBe(true);
  });

  it('續點桌子與櫃檯指名結帳：四種狀態欄位完整、p 不提前冒出 n、存檔還原完全一致', () => {
    // 1. 桌邊續點：o → eat+again → 空檔(無eat仍有again) → 第二張單(again清除)
    const l46 = { ...levelById('4-6')!, teach: false, secondRoundEvery: 1, party: [] };
    const bt = new Bench(l46, 2);
    bt.waitGuest();
    const first = ordersOf(bt.game)[0]![1];
    const seatId = first.at!;
    for (const r of first.r) {
      bt.give(dish(r));
      bt.use(seatId);
    }
    bt.give(null);
    const eatingWire = bt.game.entities()[seatId] as unknown as StationWire;
    expect(eatingWire.eat).toBeDefined();
    expect(eatingWire.again).toBe(1);

    // 推進到吃完那一刻，驗證空檔或直接進下一單的欄位（並測 save/load）
    bt.run(RULES.eatTicks);
    let sawGap = false;
    for (let i = 0; i < 400; i++) {
      const ent = bt.game.entities();
      const sw = ent[seatId] as unknown as StationWire | undefined;
      const hasOrder = ordersOf(bt.game).some(([, o]) => o.at === seatId);
      if (!hasOrder && sw?.again === 1) {
        expect(sw.eat).toBeUndefined();
        const restored = Game.load(l46, JSON.parse(JSON.stringify(bt.game.save())));
        expect(restored.entities()).toEqual(ent);
        sawGap = true;
      }
      if (hasOrder) {
        expect(sw?.again).toBeUndefined();
        break;
      }
      bt.run(1);
    }
    expect(sawGap).toBe(true);

    // 2. 櫃檯指名結帳（4-4 2P）：w → o(named) → p(無n) → n(無p) → 收錢清空
    const l44 = { ...levelById('4-4')!, teach: false };
    const bc = new Bench(l44, 2);
    bc.run(RULES.named.firstTicks + 5);
    let namedEntry: [string, OrderWire] | undefined;
    for (let i = 0; i < 2000 && !namedEntry; i++) {
      namedEntry = ordersOf(bc.game).find(([, o]) => o.named === 1);
      if (!namedEntry) {
        // 先送掉一般單讓指名單進場
        const any = ordersOf(bc.game)[0];
        if (any) {
          for (const r of any[1].r) {
            bc.give(dish(r));
            const serve = bc.game.map.stations.find((s) => s.kind === 'serve')!;
            bc.use(serve.id);
          }
          bc.give(null);
        }
        bc.run(1);
      }
    }
    expect(namedEntry).toBeDefined();
    const [ok, namedOrder] = namedEntry!;
    const guestId = Number(ok.slice(1));
    const standIdx = namedOrder.stand!;
    const serve = bc.game.map.stations.find((s) => s.kind === 'serve')!;
    for (const r of namedOrder.r) {
      bc.give(dish(r));
      bc.use(serve.id);
    }
    bc.give(null);

    // 2 秒空檔：有 p（id、stand 相符），沒有 n，存檔還原一致
    const gapEnt = bc.game.entities();
    expect(gapEnt[ok]).toBeUndefined();
    expect(gapEnt.n).toBeUndefined();
    expect(gapEnt.p as unknown as PendingCallWire).toEqual({ id: guestId, stand: standIdx });
    expect(Game.load(l44, JSON.parse(JSON.stringify(bc.game.save()))).entities()).toEqual(gapEnt);

    // 2 秒後開始叫人：p 消失，n 出現且含 id 與 stand（n.at 仍是出餐口）
    bc.run(RULES.named.counterDelayTicks);
    const callEnt = bc.game.entities();
    expect(callEnt.p).toBeUndefined();
    const n = callEnt.n as unknown as CallWire;
    expect(n).toBeDefined();
    expect(n.id).toBe(guestId);
    expect(n.stand).toBe(standIdx);
    expect(bc.game.map.byId.get(n.at)?.kind).toBe('serve');
    expect(Game.load(l44, JSON.parse(JSON.stringify(bc.game.save()))).entities()).toEqual(callEnt);

    // 被叫到的人去收錢：n 和 p 都清空
    const waiter = n.seat ?? 0;
    bc.use(n.at, waiter);
    expect(bc.game.entities().n).toBeUndefined();
    expect(bc.game.entities().p).toBeUndefined();
  });

  it('櫃檯站位：新客人先避開正在等結帳的站位，其餘全滿時才退回照舊不減少客人', () => {
    const l44 = { ...levelById('4-4')!, teach: false };
    const bc = new Bench(l44, 4);
    const save = bc.game.save();
    const serve = bc.game.map.stations.find((s) => s.kind === 'serve')!;
    const busyStand = 4;
    // 模擬目前站位 4 有客人正在等結帳（p）且場上只有 1 位
    save.orders = [];
    save.arrivals = [];
    save.call = {
      id: 99,
      at: serve.id,
      stand: busyStand,
      seat: null,
      k: save.tick + 40,
      g: 0,
      on: false,
      asked: null,
      pay: 50,
      tip: 10,
    };
    save.queue.next = 0;
    save.queue.shift = -1000;
    const g1 = Game.load(l44, save);
    g1.step();
    const firstAssigned = (Object.values(g1.entities()).find(
      (v) => typeof v === 'object' && v !== null && 'k0' in v && 'k1' in v,
    ) ?? null) as GuestWalkWire | null;
    expect(firstAssigned).not.toBeNull();
    expect(firstAssigned!.stand).not.toBe(busyStand);

    // 模擬 0,1,2,3 全被佔滿、只有站位 4 在等結帳：仍會退回給站位 4，不能少來客人
    const saveFull = bc.game.save();
    saveFull.orders = [0, 1, 2, 3].map((st, idx) => ({
      id: idx,
      r: l44.cycle[0] as string[],
      got: 0,
      b: saveFull.tick,
      n: 600,
      d: saveFull.tick + 600,
      stand: st,
      held: 0,
    }));
    saveFull.arrivals = [];
    saveFull.call = {
      id: 99,
      at: serve.id,
      stand: busyStand,
      seat: null,
      k: saveFull.tick + 40,
      g: 0,
      on: false,
      asked: null,
      pay: 50,
      tip: 10,
    };
    saveFull.queue.next = 4;
    saveFull.queue.shift = -1000;
    const g2 = Game.load(l44, saveFull);
    g2.step();
    const w4 = g2.entities().w4 as unknown as GuestWalkWire | undefined;
    expect(w4).toBeDefined();
    expect(w4!.stand).toBe(busyStand);
  });
});
