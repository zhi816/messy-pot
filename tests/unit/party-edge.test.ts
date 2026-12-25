import { execFileSync } from 'node:child_process';
import { describe, expect, it } from 'vitest';
import { TICK_HZ } from '../../src/shared/config.ts';
import { type RawLevel, toLevel } from '../../src/shared/levels/data.ts';
import { levelById } from '../../src/shared/levels/index.ts';
import type { LevelDef, PartyDef } from '../../src/shared/levels/types.ts';
import { priceOf, recipeOf } from '../../src/shared/recipes.ts';
import { Game, type GameSave } from '../../src/shared/sim/game.ts';
import { cycleOf, orderWork, patienceSeconds } from '../../src/shared/sim/orders.ts';
import { RULES } from '../../src/shared/sim/rules.ts';
import type { CallWire, Item, OrderWire, PartyWire } from '../../src/shared/sim/types.ts';
import bigTable from '../fixtures/big-table.json' with { type: 'json' };
import { Bench } from '../helpers/kitchen.ts';

/** 整桌客人和一批訂單的邊界情況（補 tests/unit/party.test.ts、batch.test.ts 沒測到的） */
const RAWS = bigTable as unknown as RawLevel[];
const TABLE = toLevel(RAWS[0]!);
const BUFFET = toLevel(RAWS[1]!);
const CREWS = [1, 2, 3, 4];
const sec = (s: number) => Math.round(s * TICK_HZ);
const PARTY = RULES.party;

/** 場上某一次整桌客人的單，照編號排 */
function mates(game: Game, visit = 0): [string, OrderWire][] {
  return Object.entries(game.entities())
    .filter(([k, v]) => k[0] === 'o' && (v as unknown as OrderWire).party === visit)
    .map(([k, v]) => [k, v as unknown as OrderWire]);
}
const notice = (game: Game, visit = 0) => game.entities()[`t${visit}`] as unknown as PartyWire | undefined;

/** 只有整桌客人的局：平常的客人排到很久以後，廚師不動 */
function quiet(level: LevelDef, crew: number, party: PartyDef[] = [...(level.party ?? [])]): Game {
  const game = new Game({ ...level, party }, crew);
  for (let s = 0; s < crew; s++) game.addChef(s);
  const save = game.save();
  save.orders = [];
  save.queue.shift = sec(10_000);
  save.queue.lowSince = null;
  return Game.load(game.level, save);
}
function step(game: Game, ticks = 1) {
  const q = (game as unknown as { queue: GameSave['queue'] }).queue;
  for (let n = 0; n < ticks; n++) {
    q.lowSince = null;
    game.step();
  }
}
function until(game: Game, done: () => boolean, max = sec(200)) {
  for (let n = 0; n < max && !done(); n++) step(game);
  return done();
}
const chairsOfTable = (game: Game, table: number) =>
  game.map.stations.filter((s) => s.kind === 'chair' && s.table === table);

describe('整桌客人的邊界情況', () => {
  it('四人大桌：實際關卡 1–4 人的人數、菜色和座位', () => {
    for (const id of ['1-5', '5-5']) {
      const level = levelById(id)!;
      const def = level.party![0]!;
      for (const crew of CREWS) {
        const game = quiet(level, crew);
        const want = RULES.party.size(def.size, crew);
        until(game, () => notice(game) !== undefined);
        expect(notice(game), `${id}／${crew} 人`).toMatchObject({ table: def.table, size: want });
        until(game, () => mates(game).length === want);
        const orders = mates(game);
        expect(orders, `${id}／${crew} 人`).toHaveLength(want);
        expect(new Set(orders.map(([, o]) => o.at)).size, `${id}／${crew} 人`).toBe(want);
        for (const [, o] of orders) {
          expect(game.map.byId.get(o.at!)!.table, `${id}／${crew} 人`).toBe(def.table);
        }
        expect(new Set(orders.map(([, o]) => o.r.join('+'))).size, `${id}／${crew} 人`).toBe(PARTY.dishKinds);
        expect(notice(game)).toBeUndefined();
      }
    }
  });

  it('預告之前就有人斷線：預告的人數照那時的在線人數算', () => {
    const game = quiet(TABLE, 4);
    for (const seat of [1, 2, 3]) game.halt(seat);
    step(game, RULES.compensateTicks + 5);
    until(game, () => notice(game) !== undefined);
    expect(notice(game)!.size).toBe(PARTY.size(6, 1));
    until(game, () => mates(game).length === PARTY.size(6, 1));
    step(game, sec(5));
    expect(mates(game)).toHaveLength(PARTY.size(6, 1));
  });

  it('預告之後才斷線：整桌人數也要照補償後的人數變少', () => {
    for (const left of [2, 1]) {
      const game = quiet(TABLE, 4);
      until(game, () => notice(game) !== undefined);
      expect(notice(game)!.size).toBe(6);
      for (let seat = left; seat < 4; seat++) game.halt(seat);
      step(game, RULES.compensateTicks + 5);
      until(game, () => mates(game).length > 0, sec(120));
      step(game, sec(5));
      expect(mates(game), `剩 ${left} 人`).toHaveLength(PARTY.size(6, left));
    }
  });

  it('留桌期間不預告，平常的客人也不會坐到保留桌', () => {
    const game = quiet(TABLE, 4);
    until(game, () => game.tick >= sec(15) + 1); // 70 秒到、留 55 秒
    expect(notice(game)).toBeUndefined();
    const save = game.save();
    save.queue.shift = -sec(1000);
    save.queue.lowSince = null;
    const g2 = Game.load(TABLE, save);
    step(g2, sec(5));
    const kept = new Set(chairsOfTable(g2, 1).map((c) => c.id));
    const sitting = Object.entries(g2.entities()).filter(
      ([k, v]) => (k[0] === 'o' || k[0] === 'w') && kept.has((v as unknown as OrderWire).at ?? ''),
    );
    expect(sitting).toEqual([]);
    const normal = Object.entries(g2.entities()).filter(
      ([k, v]) => (k[0] === 'o' || k[0] === 'w') && (v as unknown as OrderWire).party === undefined,
    );
    expect(normal.length).toBeGreaterThan(0);
    expect(notice(g2)).toBeUndefined();
  });

  it('開門前隊友回來了：人數跟著改回來', () => {
    const game = quiet(TABLE, 4);
    for (const seat of [1, 2, 3]) game.halt(seat);
    step(game, RULES.compensateTicks + 5);
    until(game, () => notice(game) !== undefined);
    expect(notice(game)!.size).toBe(PARTY.size(6, 1));
    for (const seat of [1, 2, 3]) game.resume(seat);
    step(game, 5);
    expect(notice(game)!.size).toBe(6);
    until(game, () => mates(game).length === 6);
    expect(mates(game)).toHaveLength(6);
  });

  it('留桌之後，那一桌要續點的客人吃完就走，整桌客人準時到', () => {
    const game = quiet(TABLE, 4);
    until(game, () => game.tick >= sec(15) + 1);
    const chair = chairsOfTable(game, 1)[0]!;
    const st = game.kitchen.at(chair.id);
    st.again = true;
    st.eat = game.tick + RULES.eatTicks;
    step(game, RULES.eatTicks + 2);
    expect(st.again).toBeUndefined();
    st.dirty = 0;
    delete st.tip;
    until(game, () => mates(game).length === 6, sec(80));
    expect(mates(game)).toHaveLength(6);
    expect(game.tick).toBeLessThan(sec(TABLE.party![0]!.atSec + 15));
  });

  it('續點客人在等下一張單時，不會坐進保留給整桌客人的桌子', () => {
    const game = quiet(TABLE, 4);
    until(game, () => game.tick >= sec(15) + 1);
    const chair = chairsOfTable(game, 1)[0]!;
    game.kitchen.at(chair.id).again = true; // 續點的客人吃完在等下一張單
    const save = game.save();
    save.queue.shift = -sec(1000);
    save.queue.lowSince = null;
    const g2 = Game.load(TABLE, save);
    step(g2, 5);
    const atKept = Object.entries(g2.entities()).filter(
      ([k, v]) => (k[0] === 'o' || k[0] === 'w') && (v as unknown as OrderWire).at === chair.id,
    );
    expect(atKept).toEqual([]);
  });

  it('場上別的客人多於 othersMax 時不開門，降下來才開', () => {
    const level = levelById('4-5')!;
    const game = quiet(level, 4);
    until(game, () => game.tick >= sec(level.party![0]!.atSec - PARTY.holdTicks) + 1);
    const recipe = level.cycle[0]![0]!;
    const others = chairsOfTable(game, 1).concat(chairsOfTable(game, 2));
    expect(others.length).toBeGreaterThanOrEqual(3);
    const order = (n: number, at: string): GameSave['orders'][number] =>
      ({
        id: 900 + n,
        r: [recipe],
        got: 0,
        b: game.tick,
        n: sec(100),
        d: game.tick + sec(100),
        held: 0,
        at,
        ask: true,
      }) as unknown as GameSave['orders'][number];
    const save = game.save();
    save.orders = others.slice(0, 3).map((c, i) => order(i, c.id));
    save.queue.shift = sec(10_000);
    save.queue.lowSince = null;
    const g2 = Game.load(level, save);
    until(g2, () => g2.tick >= sec(level.party![0]!.atSec) + 2);
    expect(g2.tick, '4-5 的留桌和預告').toBeGreaterThan(sec(level.party![0]!.atSec));
    expect(notice(g2)).toBeDefined();
    expect(notice(g2)!.in).toBe(0);
    expect(Object.keys(g2.entities()).filter((k) => k[0] === 'w')).toEqual([]);
    // 只剩兩位別的客人，就可以開門
    const quieter = g2.save();
    quieter.orders = quieter.orders.slice(0, 2);
    const g3 = Game.load(level, quieter);
    step(g3, 5);
    expect(notice(g3)).toBeDefined();
    expect(notice(g3)!.in).toBeGreaterThan(0);
    expect(Object.keys(g3.entities()).filter((k) => k[0] === 'w')).toHaveLength(1);
  });

  it('桌子晚了一點才收乾淨：門延後開，整桌還是坐同一桌', () => {
    const game = quiet(TABLE, 4);
    const chairs = chairsOfTable(game, 1);
    for (const c of chairs) game.kitchen.at(c.id).dirty = 1;
    until(game, () => game.tick >= sec(TABLE.party![0]!.atSec) + sec(5));
    expect(notice(game)).toBeDefined();
    expect(notice(game)!.in).toBe(0);
    expect(Object.keys(game.entities()).filter((k) => k[0] === 'w')).toEqual([]);
    for (const c of chairs) game.kitchen.at(c.id).dirty = 0;
    until(game, () => mates(game).length === 6);
    for (const [, o] of mates(game)) expect(game.map.byId.get(o.at!)!.table).toBe(1);
  });

  it('半場換菜後才到的整桌客人，只點換菜後菜單上的兩種', () => {
    const game = quiet(TABLE, 4, [{ table: 1, size: 6, atSec: 130 }]);
    until(game, () => mates(game).length === 6);
    const half = TABLE.change!.orderCycle.map((o) => o.join('+'));
    const got = mates(game).map(([, o]) => o.r.join('+'));
    expect(new Set(got).size).toBe(PARTY.dishKinds);
    for (const r of got) expect(half).toContain(r);
    expect(got).not.toContain('plain-noodles');
    expect(game.save().queue.taken[0], '半場前沒有因為整桌客人被跳過').toBe(3);
    expect(game.save().queue.taken[1]).toBe(2);
  });

  it('整桌客人完全沒服務：每一位都算 miss，名單清空、不留 notice 或訂單', () => {
    const game = quiet(TABLE, 4);
    until(game, () => mates(game).length === 6);
    game.takeEvents();
    until(game, () => mates(game).length === 0, sec(200));
    const misses = game.takeEvents().filter((e) => e.e === 'miss');
    expect(misses).toHaveLength(6);
    for (const e of misses) expect((e.x as unknown as { r: string[] }).r).toHaveLength(1);
    expect(game.summary().missed).toBe(6);
    expect(notice(game)).toBeUndefined();
    expect(game.save().party.now).toBeNull();
  });

  it('自助餐的整桌客人：四人大桌 1 到 4 人的人數和座位', () => {
    for (const crew of [1, 2, 3, 4]) {
      const game = quiet(BUFFET, crew, [{ table: 1, size: 4, atSec: 70 }]);
      const want = PARTY.size(4, crew);
      until(game, () => mates(game).length === want);
      expect(mates(game), `${crew} 人`).toHaveLength(want);
      expect(new Set(mates(game).map(([, o]) => o.at)).size).toBe(want);
    }
  });

  it('關卡工具也擋掉小於 2 人的整桌設定', () => {
    // levels.py 的檢查（tools/levels.py:455–460）
    const raw = structuredClone(RAWS[0]!);
    (raw as { party: unknown }).party = [{ table: 1, size: 1, atSec: 70 }];
    const script = `
import importlib.util, json, sys
spec = importlib.util.spec_from_file_location('levels', 'docs/levels/tools/levels.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
print('\\n'.join(e for e in m.check(json.loads(sys.stdin.read())) if 'party' in e))
`;
    const out = execFileSync('python3', ['-I', '-c', script], {
      input: JSON.stringify(raw),
      encoding: 'utf8',
    });
    expect(out).toContain('party 第 1 筆');
  });
});

describe('一批訂單的邊界情況', () => {
  const L36 = levelById('3-6')!;
  const EGG = 'tray-egg';
  const dish = (r: string): Item => ({ t: 'plate', c: [...recipeOf(r).parts].sort() });
  const plain = { ...L36, change: undefined, teach: false, cycle: [[EGG, EGG, EGG, EGG]] } as LevelDef;

  it('半場前、半場後的一批都照人數減量，其他訂單不變', () => {
    const before = cycleOf(L36, 0, 4);
    for (const crew of CREWS) {
      const c = cycleOf(L36, 0, crew);
      expect(c[0]!.length, `半場前 ${crew} 人`).toBe(RULES.batch(crew));
      expect(c[0]!.every((r) => r === 'tray-cabbage')).toBe(true);
      expect(c.slice(1)).toEqual(before.slice(1));
      expect(cycleOf(L36, 1, crew)[0]!.length, `半場後 ${crew} 人`).toBe(RULES.batch(crew));
      expect(cycleOf(L36, 1, crew).slice(1)).toEqual(L36.change!.orderCycle.slice(1));
    }
  });

  it('實際開局：1–4 人第一批的份數和耐心都照減量後的單', () => {
    const { change: _, ...rest } = L36;
    const level = { ...rest, teach: false };
    for (const crew of CREWS) {
      const b = new Bench(level, crew);
      const first = b.orders[0]!;
      expect(first.r, `${crew} 人`).toHaveLength(RULES.batch(crew));
      expect(new Set(first.r).size, `${crew} 人`).toBe(1);
      expect(first.n, `${crew} 人`).toBe(
        Math.round(patienceSeconds(orderWork(level, first.r), level, false, crew) * TICK_HZ),
      );
    }
  });

  it('送到一半客人過期：送到的份數照收，沒有小費，扣一次離開的分', () => {
    const game = new Game(plain, 4);
    for (let s = 0; s < 4; s++) game.addChef(s);
    const save = game.save();
    save.orders = save.orders.slice(0, 1);
    save.queue.shift = sec(1000);
    save.queue.lowSince = null;
    const g = Game.load(plain, save);
    const order = g.save().orders[0]!;
    expect(order.r).toHaveLength(4);
    const price = priceOf(recipeOf(EGG));
    const chef = g.chefs.get(0)!;
    chef.hold = dish(EGG);
    const serveId = g.map.stations.find((s) => s.kind === 'serve')!.id;
    g.interact(0, serveId, g.tick);
    const events: ReturnType<Game['takeEvents']> = [];
    for (let i = 0; i < 500 && (chef.goal || chef.job || i === 0); i++) {
      g.step();
      events.push(...g.takeEvents());
    }
    const served = events.find((e) => e.e === 'serve')!;
    expect(served.x).toMatchObject({ r: EGG, pay: price, tip: 0, more: 3 });
    let missed: ReturnType<Game['takeEvents']> = [];
    for (let i = 0; i < 5000 && missed.length === 0; i++) {
      g.step();
      missed = g.takeEvents().filter((e) => e.e === 'miss');
    }
    expect(missed).toHaveLength(1);
    expect(missed[0]!.x).toMatchObject({ r: [EGG, EGG, EGG, EGG], pay: -RULES.leavePenalty });
    expect(g.summary()).toMatchObject({
      score: price - RULES.leavePenalty,
      missed: 1,
      lines: { dishes: price, tips: 0, left: RULES.leavePenalty },
    });
  });

  it('指名結帳的一批：送完才叫客人、整批的錢和小費一次收', () => {
    const game = new Game(plain, 2);
    for (let s = 0; s < 2; s++) game.addChef(s);
    const save = game.save();
    save.orders = [];
    save.queue.shift = sec(1000);
    save.queue.lowSince = null;
    const g = Game.load(plain, save);
    step(g, sec(45)); // 指名要開始後 40 秒
    const s2 = g.save();
    s2.queue.shift = -sec(2000);
    s2.queue.lowSince = null;
    const g2 = Game.load(plain, s2);
    until(g2, () => Object.keys(g2.entities()).some((k) => k[0] === 'o'), sec(10));
    const order = (Object.entries(g2.entities()).find(([k]) => k[0] === 'o')![1] as unknown as OrderWire)!;
    expect(order.named).toBe(1);
    expect(order.r).toHaveLength(2); // 2 人局一批剩 2 份
    const price = priceOf(recipeOf(EGG));
    const serveId = g2.map.stations.find((s) => s.kind === 'serve')!.id;
    const chef = g2.chefs.get(0)!;
    const serves: ReturnType<Game['takeEvents']> = [];
    let call: CallWire | undefined;
    for (let i = 0; i < 5000; i++) {
      if (serves.filter((e) => e.e === 'serve').length < 2) {
        if (!chef.hold && !chef.goal) {
          chef.hold = dish(EGG);
          g2.interact(0, serveId, g2.tick);
        }
      }
      step(g2, 1);
      for (const e of g2.takeEvents()) if (e.e === 'serve') serves.push(e);
      call = g2.entities().n as unknown as CallWire | undefined;
      if (call) break;
    }
    expect(serves).toHaveLength(2);
    for (const e of serves) expect(e.x).toMatchObject({ r: EGG, pay: 0, tip: 0, more: expect.any(Number) });
    expect(call).toBeDefined();
    expect(call!.pay).toBe(2 * price);
    expect(call!.tip).toBeGreaterThan(0);
    const seat = call!.seat ?? 0;
    const c = g2.chefs.get(seat)!;
    c.hold = null;
    g2.interact(seat, serveId, g2.tick);
    let collected: ReturnType<Game['takeEvents']> = [];
    for (let i = 0; i < 500 && collected.length === 0; i++) {
      step(g2, 1);
      collected = g2.takeEvents().filter((e) => e.e === 'collect');
    }
    expect(collected).toHaveLength(1);
    expect(collected[0]!.x).toEqual({ pay: 2 * price + call!.tip, late: 0 });
  });

  it('隊友斷線到只剩 1 人：新出的一批也減成 1 人的份數', () => {
    const game = new Game(plain, 4);
    for (let s = 0; s < 4; s++) game.addChef(s);
    const save = game.save();
    save.orders = [];
    save.queue.shift = sec(1000);
    save.queue.lowSince = null;
    const g = Game.load(plain, save);
    for (const seat of [1, 2, 3]) g.halt(seat);
    step(g, RULES.compensateTicks + 5);
    const s2 = g.save();
    s2.queue.shift = -sec(2000);
    s2.queue.lowSince = null;
    const g2 = Game.load(plain, s2);
    until(g2, () => Object.keys(g2.entities()).some((k) => k[0] === 'o'), sec(10));
    const order = Object.entries(g2.entities()).find(([k]) => k[0] === 'o')![1] as unknown as OrderWire;
    expect(order.r).toEqual([EGG, EGG]);
  });
});
