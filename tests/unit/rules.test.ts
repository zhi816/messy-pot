import { describe, expect, it } from 'vitest';
import { TICK_HZ } from '../../src/shared/config.ts';
import { LEVELS, levelById } from '../../src/shared/levels/index.ts';
import type { LevelDef, Station } from '../../src/shared/levels/types.ts';
import { recipeOf } from '../../src/shared/recipes.ts';
import { Game } from '../../src/shared/sim/game.ts';
import {
  lastCallTicks,
  marksFor,
  orderWork,
  patienceSeconds,
  planLevel,
  starsFor,
} from '../../src/shared/sim/orders.ts';
import { RULES } from '../../src/shared/sim/rules.ts';
import type { Item, OrderWire } from '../../src/shared/sim/types.ts';
import { Bot } from '../helpers/bot.ts';
import { Bench } from '../helpers/kitchen.ts';

/** 容易漏掉的規則：每一條都要在有人改壞時亮紅燈 */
const level = (id: string): LevelDef => levelById(id)!;
const dish = (r: string): Item => {
  const { container, parts } = recipeOf(r);
  return container ? { t: 'plate', c: [...parts].sort() } : { t: 'food', p: parts[0]! };
};
const calm = (id: string): LevelDef => {
  const { hurryEvery: _, ...rest } = level(id);
  return { ...rest, teach: false };
};
const marksOf = (l: LevelDef, crew: number) => marksFor(l, crew, planLevel(l, crew).max);

/** 把一張單全部送出去（直接把菜放到手上） */
function fulfil(b: Bench, o: OrderWire): void {
  o.r.forEach((r, k) => {
    if (o.got & (1 << k)) return;
    b.give(dish(r));
    b.use(o.at ?? b.id('serve'));
  });
  b.give(null);
  for (const s of b.game.kitchen.state.values()) s.dirty = 0;
}

/** 一直送餐到有人被叫；idle 裡的人都不動，只有 0 號在做事 */
function untilCalled(b: Bench, away = false): NonNullable<Bench['call']> {
  for (let i = 0; i < 600 && !b.call && !b.game.over; i++) {
    const o = b.orders.find((x) => !b.call || x.at !== b.call.at);
    if (o) {
      fulfil(b, o);
      if (away && o.at) b.use(b.id('box'));
    } else {
      for (const s of b.game.kitchen.state.values()) s.dirty = 0;
      b.run(10);
    }
  }
  expect(b.call).toBeTruthy();
  return b.call!;
}

describe('指名結帳的細節（BENCHMARK §4.5）', () => {
  it('輪流叫不同的人；被叫的人不理、別人代收，下一位還是輪到別人', () => {
    const b = new Bench(calm('4-5'), 3);
    const asked: number[] = [];
    for (let i = 0; i < 3; i++) {
      const call = untilCalled(b);
      asked.push(call.seat!);
      b.run(RULES.named.anyoneTicks + 1);
      b.use(call.at, 1); // 一直都是 1 號去收
      expect(b.call).toBeUndefined();
    }
    expect(asked).toEqual([0, 1, 2]);
  });

  it('開場一段時間後才有，收完要隔一陣子才有下一位；存檔再載入也記得', () => {
    const b = new Bench(calm('4-5'), 2);
    const named = () => Object.values(b.game.entities()).some((e) => (e as { named?: 1 }).named === 1);
    while (!named()) {
      const o = b.orders[0];
      if (o) fulfil(b, o);
      else b.run(1);
    }
    expect(b.game.tick).toBeGreaterThanOrEqual(RULES.named.firstTicks);
    const call = untilCalled(b);
    b.use(call.at, call.seat!);
    const paidAt = b.game.tick;
    const copy = Game.load(b.game.level, JSON.parse(JSON.stringify(b.game.save())));
    expect(copy.save().lastCall).toEqual(b.game.save().lastCall);
    while (!named() && !b.game.over) {
      const o = b.orders[0];
      if (o) fulfil(b, o);
      else b.run(1);
    }
    expect(b.game.tick - paidAt).toBeGreaterThanOrEqual(RULES.named.gapTicks(5) - 1);
  });

  it('只剩一個人在線上就不會指名', () => {
    const b = new Bench(calm('4-5'), 2);
    b.game.halt(1);
    for (let i = 0; i < 300 && !b.game.over; i++) {
      const o = b.orders[0];
      if (o) fulfil(b, o);
      else b.run(10);
      expect(b.call).toBeUndefined();
    }
  });

  it('期限包含走路的時間；過了才開始少收，每一小段少一點', () => {
    const b = new Bench(calm('4-5'), 2);
    const call = untilCalled(b, true);
    expect(call.g).toBeGreaterThan(RULES.named.graceTicks);
    expect(call.tip).toBeGreaterThan(0);
    const paidAfter = (wait: number) => {
      const game = Game.load(b.game.level, JSON.parse(JSON.stringify(b.game.save())));
      const before = game.score;
      while (game.tick < call.k + wait) game.step();
      // 人就站在客人旁邊，收錢不花時間
      const far = game.tick;
      game.interact(call.seat!, call.at, game.tick);
      for (let i = 0; i < 400 && game.save().call; i++) game.step();
      return { got: game.score - before, walked: game.tick - far };
    };
    const { walked } = paidAfter(0);
    const edge = call.g + RULES.tipGraceTicks - walked;
    expect(paidAfter(0).got).toBe(call.pay + call.tip);
    expect(paidAfter(edge - 2).got).toBe(call.pay + call.tip);
    expect(paidAfter(edge + 2).got).toBe(call.pay + call.tip - RULES.named.shrinkBy);
    expect(paidAfter(edge + RULES.named.shrinkTicks + 2).got).toBe(
      Math.max(
        Math.round((call.pay * RULES.named.floorRatio) / 5) * 5,
        call.pay + call.tip - RULES.named.shrinkBy * 2,
      ),
    );
  });

  it('時間到的時候還沒收的帳自動入帳', () => {
    const b = new Bench(calm('4-5'), 2);
    const call = untilCalled(b);
    b.run(6000);
    expect(b.game.over).toBe(true);
    const { lines } = b.game.summary();
    expect(b.events.filter((e) => e.e === 'collect').at(-1)).toMatchObject({ id: call.at });
    expect(lines.dishes + lines.tips - lines.late - lines.left - lines.burnt).toBe(b.game.score);
  });
});

describe('已經送到的菜一定拿得到錢', () => {
  /** 讓下一張單變成「指名、要兩樣」，先送一樣 */
  const half = () => {
    const l: LevelDef = { ...calm('4-4'), cycle: [['margherita', 'cola']], rush: [] };
    const b = new Bench(l, 2);
    b.waitGuest();
    const order = (b.game as unknown as { orders: { named?: true; held: number }[] }).orders[0]!;
    order.named = true;
    b.give(dish('cola'));
    b.use(b.id('serve'));
    expect(order.held).toBe(10);
    expect(b.game.score).toBe(0);
    return { b, order };
  };

  it('指名的客人等不到第二樣就走：第一樣照付', () => {
    const { b } = half();
    const events = b.run(4000);
    const i = events.findIndex((e) => e.e === 'miss');
    expect(i).toBeGreaterThanOrEqual(0);
    expect(b.game.summary().lines.dishes).toBe(10);
  });

  it('時間到的時候也一樣', () => {
    const { b, order } = half();
    // 只留這一位，而且他不會走
    const game = b.game as unknown as { orders: unknown[]; tick: number };
    while (!b.game.over) {
      game.orders = [Object.assign(order, { d: b.game.tick + 1000 })];
      b.run(1);
    }
    expect(b.game.summary().lines.dishes).toBe(10);
  });
});

it('輸送帶：手伸過去時東西剛好被帶走，還是拿得到', () => {
  const l = level('3-6');
  const b = new Bench({ ...l, teach: false }, 2);
  const belts = b.game.map.stations.filter((s) => s.kind === 'belt');
  let caught = 0;
  for (const s of belts) {
    for (const seat of [0, 1]) {
      const game = Game.load(b.game.level, JSON.parse(JSON.stringify(b.game.save())));
      const st = game.kitchen.at(s.id);
      st.i = { t: 'food', p: 'cabbage' };
      st.m = 0;
      if (!game.interact(seat, s.id, 0)) continue;
      // 等人走到旁邊，在他伸手的前一刻把東西推到下一格
      const goal = game.chefs.get(seat)!.goal!;
      while (game.tick < goal.at - 1) {
        game.step();
        for (const x of belts) game.kitchen.at(x.id).i = null;
        st.i = { t: 'food', p: 'cabbage' };
        st.m = game.tick;
      }
      const next = (game as unknown as { beltNext(s: Station): Station | null }).beltNext(s);
      if (!next) continue;
      st.i = null;
      const to = game.kitchen.at(next.id);
      to.i = { t: 'food', p: 'cabbage' };
      to.m = game.tick;
      game.step();
      game.step();
      if (game.chefs.get(seat)!.hold) caught++;
    }
  }
  expect(caught).toBeGreaterThan(0);
});

describe('收工', () => {
  it('不會再有客人、場上也清空了：提早結束，桌上的小費自動入帳', () => {
    const b = new Bench(calm('1-3'), 1);
    let tips = 0;
    while (!b.game.over) {
      const o = b.orders[0];
      if (o) fulfil(b, o);
      else b.run(1);
      tips = Math.max(tips, b.game.summary().lines.tips);
    }
    const end = b.events.findIndex((e) => e.e === 'end');
    expect(end).toBeGreaterThan(0);
    const length = b.board.len;
    expect(b.game.tick).toBeLessThan(length);
    expect(length - b.game.tick).toBeLessThanOrEqual(lastCallTicks(b.game.level, 0, b.game.crew));
    expect([...b.game.kitchen.state.values()].every((s) => !s.tip)).toBe(true);
  });

  it('來不及做的時候就不再收新單', () => {
    for (const id of ['1-2', '4-6', '2-5']) {
      const b = new Bench(calm(id), 2);
      b.run(b.board.len);
      const last = b.events.filter((e) => e.e === 'order').at(-1)!;
      const half = b.game.kitchen.halved ? 1 : 0;
      expect(b.board.len - last.k).toBeGreaterThanOrEqual(lastCallTicks(b.game.level, half, b.game.crew) - 1);
    }
  });
});

describe('最後一張單', () => {
  it('每一關、每種人數：出的每一張單，剩下的時間都夠做', () => {
    for (const l of LEVELS) {
      for (const crew of [1, 2, 4]) {
        const b = new Bench({ ...l, teach: false }, crew);
        const end = b.board.len;
        while (!b.game.over) {
          for (const e of b.run(1)) {
            if (e.e !== 'order') continue;
            const need = orderWork(l, (e.x as { r: string[] }).r) * TICK_HZ;
            expect(end - e.k, `${l.id} ${crew} 人`).toBeGreaterThanOrEqual(Math.floor(need) - 1);
          }
          // 把場上清空，讓單一直出
          (b.game as unknown as { orders: unknown[] }).orders = [];
        }
      }
    }
  });
});

describe('訂單的細節', () => {
  it('趕時間的客人耐心比較短', () => {
    // 正式 2-x 重設計後已關閉 hurryEvery；以 4-2 注入 hurryEvery 保留規則測試
    const l = { ...level('4-2'), hurryEvery: 2 };
    expect(l.hurryEvery).toBeGreaterThan(0);
    const b = new Bench({ ...l, teach: false }, 4);
    const seen = new Map<string, OrderWire>();
    for (let i = 0; i < 3000; i++) {
      b.run(1);
      for (const [k, v] of Object.entries(b.game.entities())) {
        if (/^o\d+$/.test(k)) seen.set(k, v as unknown as OrderWire);
      }
    }
    const [hurried, normal] = [
      [...seen.values()].filter((o) => o.hurry),
      [...seen.values()].filter((o) => !o.hurry),
    ];
    expect(hurried.length).toBeGreaterThan(0);
    for (const h of hurried) {
      const same = normal.find((n) => n.r.join() === h.r.join());
      if (same) expect(h.n / same.n).toBeCloseTo(RULES.hurryFactor, 1);
    }
    expect(patienceSeconds(30, l, true)).toBeCloseTo(patienceSeconds(30, l) * RULES.hurryFactor);
  });

  it('續點只續一次，同一位客人不會一直坐著', () => {
    const b = new Bench({ ...calm('4-5'), secondRoundEvery: 1 }, 1);
    const rounds = new Map<string, boolean[]>();
    for (let i = 0; i < 12 && !b.game.over; i++) {
      while (b.orders.length === 0 && !b.game.over) b.run(1);
      const o = b.orders[0];
      if (!o) break;
      rounds.set(o.at!, [...(rounds.get(o.at!) ?? []), o.again === 1]);
      fulfil(b, o);
      b.run(RULES.eatTicks + 1);
      b.use(o.at!);
      b.give(null);
    }
    const all = [...rounds.values()].filter((r) => r.length > 1);
    expect(all.length).toBeGreaterThan(0);
    for (const r of all) for (let i = 1; i < r.length; i++) expect(r[i - 1] && r[i]).toBe(false);
  });

  it('出餐口先給最急的那位，不是先來的那位', () => {
    const b = new Bench({ ...calm('2-1'), cycle: [['sandwich']], hurryEvery: 2 }, 4);
    const pair = () => {
      const byDue = [...b.orders].sort((x, y) => x.d! - y.d!);
      return byDue[0] && byDue.some((o) => o.b < byDue[0]!.b) ? byDue : null;
    };
    while (!pair() && !b.game.over) b.run(1);
    const [urgent] = pair()!;
    const before = b.orders.length;
    b.give(dish('sandwich'));
    b.use(b.id('serve'));
    expect(b.orders.length).toBeLessThanOrEqual(before);
    expect(b.orders.some((o) => o.d === urgent!.d && o.b === urgent!.b)).toBe(false);
  });

  it('小費的邊界差一點點，算比較好的那一級', () => {
    const tipAt = (late: number) => {
      const b = new Bench({ ...calm('2-1'), cycle: [['sandwich']] }, 1);
      b.waitGuest();
      const o = b.orders[0]!;
      const startTick = b.game.tick;
      const yellow = o.d! - Math.floor(o.n * RULES.tips[0]!.patienceAbove);
      // 走過去要時間：先試一次量出來
      const probe = Game.load(b.game.level, JSON.parse(JSON.stringify(b.game.save())));
      probe.chefs.get(0)!.hold = dish('sandwich');
      probe.interact(0, b.id('serve'), probe.tick);
      while (probe.score === 0) probe.step();
      const walkTicks = probe.tick - startTick;
      b.run(yellow + late - startTick - walkTicks);
      b.give(dish('sandwich'));
      const x = b.use(b.id('serve')).find((e) => e.e === 'serve')!.x as { mood: string };
      return x.mood;
    };
    expect(tipAt(RULES.tipGraceTicks - 3)).toBe('green');
    expect(tipAt(RULES.tipGraceTicks + 3)).toBe('yellow');
  });

  it('燒焦的抵免只給真的在等那份料的單：補做送到之後，因為別的菜沒來而離開照樣扣', () => {
    const l: LevelDef = {
      ...calm('4-4'),
      cycle: [['egg-pancake', 'milk-tea']],
      work: { ...calm('4-4').work, 'egg-pancake': 15, 'milk-tea': 8 },
      rush: [],
    };
    const leave = (replaced: boolean) => {
      const b = new Bench(l);
      b.waitGuest();
      b.game.score = 200;
      const part = recipeOf('egg-pancake').parts[0]!;
      // 直接讓鍋子燒焦：這位客人正在等這一份
      (b.game as unknown as { chargeBurnt(part: string, id: string): void }).chargeBurnt(part, b.id('stove'));
      if (replaced) {
        b.give(dish('egg-pancake'));
        b.use(b.id('serve'));
      }
      const miss = () => b.events.find((e) => e.e === 'miss');
      while (!miss()) b.run(10);
      return (miss()!.x as { pay: number }).pay + 0;
    };
    expect(leave(false)).toBe(
      -Math.min(RULES.leavePenalty, RULES.maxPenaltyPerMistake - RULES.burntPenalty) + 0,
    );
    expect(leave(true)).toBe(-RULES.leavePenalty);
  });
});

describe('隊友斷線的星線（ADR-0029）', () => {
  it('從頭斷到尾，星線就和一開始只有這些人一樣；少幾個人都是', () => {
    for (const l of LEVELS) {
      for (const [crew, left] of [
        [2, 1],
        [4, 1],
        [4, 3],
      ] as const) {
        const b = new Bench({ ...l, teach: false }, crew);
        for (let seat = left; seat < crew; seat++) b.game.halt(seat);
        // 跑到打烊：第 6 關 330 秒（問題 105）
        b.run(RULES.compensateTicks + l.seconds * TICK_HZ);
        const [full, fewer] = [marksOf(l, crew), marksOf(l, left)];
        b.game.marks.forEach((m, i) => {
          // 開頭 10 秒不算，所以會停在差一點點的地方；本來就比較低的線不會變高
          const goal = Math.min(full[i]!, fewer[i]!);
          expect(m, `${l.id} ${crew}→${left}`).toBeGreaterThanOrEqual(goal);
          expect(m - goal).toBeLessThanOrEqual((full[i]! - goal) * 0.07 + 5);
        });
      }
    }
  });

  it('門檻有降，結算會說（試玩問題 37）；沒少人就不提', () => {
    const l = calm('1-1');
    const short = new Bench(l, 4);
    for (const seat of [1, 2, 3]) short.game.halt(seat);
    short.run(short.board.len + 10);
    expect(short.game.summary().eased).toBe(true);
    const all = new Bench(l, 4);
    all.run(all.board.len + 10);
    expect(all.game.summary().eased).toBeUndefined();
  });

  it('提早收工不會比等到時間到吃虧', () => {
    const l = calm('1-1');
    const b = new Bench(l, 4);
    for (const seat of [1, 2, 3]) b.game.halt(seat);
    const bot = new Bot(0, l);
    let ready = 0;
    while (!b.game.over) {
      const chef = b.game.chefs.get(0)!;
      if (chef.goal || chef.job) ready = b.game.tick + 20;
      if (b.game.tick >= ready) {
        const entities = new Map(Object.entries(b.game.entities()));
        const id = bot.think({ level: l, map: b.game.map, tick: b.game.tick, entities });
        if (id) b.game.interact(0, id, b.game.tick);
      }
      b.run(1);
    }
    expect(b.game.tick).toBeLessThan(b.board.len - 40);
    const waited = new Bench(l, 4);
    for (const seat of [1, 2, 3]) waited.game.halt(seat);
    waited.run(b.board.len + 10);
    expect(b.game.marks).toEqual(waited.game.marks);
    expect(b.game.summary().stars).toBe(starsFor(b.game.score, waited.game.marks));
  });

  it('人少的時候出單也變慢：間隔拉長到剩下的人做得完', () => {
    // 2-6 重設計後改用 sim/seating，關閉 sim/seating 保留傳統出單表人數補償公式驗證
    const l = { ...calm('2-6'), sim: undefined, seating: undefined };
    const b = new Bench(l, 4);
    for (const seat of [1, 2, 3]) b.game.halt(seat);
    const at: number[] = [];
    while (at.length < 6 && !b.game.over) {
      for (const e of b.run(1)) if (e.e === 'order') at.push(e.k);
      // 有單就清掉，只留開場的張數，才不會觸發「太空就提早來」，看到的就是時間表本身
      const game = b.game as unknown as { orders: unknown[] };
      // 不讓太空提早拉客干擾時間表量測
      (game as unknown as { queue: { lowSince: number | null } }).queue.lowSince = null;
      if (game.orders.length > RULES.opening(1)) game.orders = game.orders.slice(1);
    }
    const planned = planLevel(l, 4).at[5]!;
    const slower = RULES.power(4) / RULES.power(1);
    // 開頭 10 秒照原本的速度
    const want = RULES.compensateTicks + (planned - RULES.compensateTicks) * slower;
    expect(Math.abs(at[5]! - want)).toBeLessThan(want * 0.05);
  });
});

it('舊格式的存檔不載入，不會載到一半才壞', () => {
  const data = JSON.parse(JSON.stringify(new Game(level('1-1'), 2).save()));
  expect(() => Game.load(level('1-1'), { ...data, v: 1 })).toThrow('存檔格式');
});
