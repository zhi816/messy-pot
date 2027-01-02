import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { describe, expect, it } from 'vitest';
import {
  areaOf,
  asksOf,
  planBubbles,
  type Sight,
  sceneryOf,
} from '../../src/client/play/model/bubble-plan.ts';
import { BUBBLE, cover, faceOf, framed, hudBoxes } from '../../src/client/play/model/bubbles.ts';
import { cameraSafe } from '../../src/client/play/model/hold.ts';
import {
  PARTY_SIGN_MIN_FONT,
  type PartySpotCache,
  partySignText,
  partySignViews,
  partyTableDirty,
  placePartySign,
  tableBounds,
} from '../../src/client/play/model/party.ts';
import { standsIn, wholeMap } from '../../src/client/play/model/seats.ts';
import { fitScreen, SHOP_LEVELS } from '../../src/client/play/model/view.ts';
import { TICK_HZ } from '../../src/shared/config.ts';
import type { Json } from '../../src/shared/entities.ts';
import { type RawLevel, toLevel } from '../../src/shared/levels/data.ts';
import { LEVELS, levelById } from '../../src/shared/levels/index.ts';
import { parseLevel } from '../../src/shared/levels/parse.ts';
import type { LevelDef, PartyDef, ScreenRect } from '../../src/shared/levels/types.ts';
import { Game, type GameSave } from '../../src/shared/sim/game.ts';
import { orderWork, planLevel } from '../../src/shared/sim/orders.ts';
import { RULES } from '../../src/shared/sim/rules.ts';
import type { GuestWalkWire, OrderWire, PartyWire } from '../../src/shared/sim/types.ts';
import bigTable from '../fixtures/big-table.json' with { type: 'json' };
import noParty from '../fixtures/no-party.json' with { type: 'json' };
import { playHuman } from '../helpers/human.ts';
import { Bench } from '../helpers/kitchen.ts';

/** 整桌客人一起到（docs/design/BENCHMARK.md §4.6、ADR-0046） */
const RAWS = bigTable as unknown as RawLevel[];
/** 夾具是改長度之前錄的：長度照錄下來的那一份，不跟著第 5、6 關現在的設定（問題 105） */
const recorded = (raw: RawLevel) => ({ ...toLevel(raw), seconds: raw.generated.levelSec });
const TABLE = recorded(RAWS[0]!);
const BUFFET = recorded(RAWS[1]!);
const CREWS = [1, 2, 3, 4];
const sec = (s: number) => Math.round(s * TICK_HZ);
const PARTY = RULES.party;

/** 沒有 party 設定的同一關 */
function without(level: LevelDef): LevelDef {
  const { party: _, ...rest } = level;
  return rest;
}

/** 場上某一次整桌客人的單，照編號排 */
function mates(game: Game, visit = 0): [string, OrderWire][] {
  return Object.entries(game.entities())
    .filter(([k, v]) => k[0] === 'o' && (v as unknown as OrderWire).party === visit)
    .map(([k, v]) => [k, v as unknown as OrderWire]);
}
const guestCount = (game: Game) =>
  Object.keys(game.entities()).filter((k) => k[0] === 'o' || k[0] === 'w').length;
/** 不是整桌一起來的客人 */
const others = (game: Game) =>
  Object.entries(game.entities()).filter(
    ([k, v]) => (k[0] === 'o' || k[0] === 'w') && (v as unknown as OrderWire).party === undefined,
  ).length;
const notice = (game: Game, visit = 0) => game.entities()[`t${visit}`] as unknown as PartyWire | undefined;

/** 只有整桌客人的局：平常的客人都還沒來，廚師不動 */
function quiet(level: LevelDef, crew: number, party: PartyDef[] = [...level.party!]): Game {
  const game = new Game({ ...level, party }, crew);
  for (let s = 0; s < crew; s++) game.addChef(s);
  const save = game.save();
  save.orders = [];
  save.queue.shift = sec(1000); // 平常的客人排到很久以後
  save.queue.lowSince = null;
  return Game.load(game.level, save);
}
/** 一直走到某個條件；平常的「場上太空就提早來」也關掉，只看整桌客人 */
function until(game: Game, done: () => boolean, max = sec(200)) {
  for (let n = 0; n < max && !done(); n++) step(game);
  expect(done()).toBe(true);
}
function step(game: Game, ticks = 1) {
  const q = (game as unknown as { queue: GameSave['queue'] }).queue;
  for (let n = 0; n < ticks; n++) {
    q.lowSince = null;
    game.step();
  }
}
/** 六位都坐下的局 */
function seated(level: LevelDef, crew = 4): Game {
  const game = quiet(level, crew);
  until(game, () => mates(game).length === PARTY.size(6, crew));
  return game;
}

describe('沒開整桌客人的關卡和以前完全一樣', () => {
  it('重播改規則之前錄下的操作，每一個 tick 的事件和畫面資料都相同', () => {
    // 錄的時候是哪一版數值；改了 scoring.v1.json 的平常規則就要用新規則重錄
    expect(RULES.version).toBe(noParty.rulesVersion);
    for (const run of noParty.runs) {
      const level = recorded(run.level as unknown as RawLevel);
      const game = new Game(level, run.crew);
      for (let s = 0; s < run.crew; s++) game.addChef(s);
      const taps = run.taps.split(',').map((t) => t.split(' ') as [string, string, string]);
      const hash = createHash('sha256');
      let i = 0;
      for (let n = 0; n < 20_000 && !game.over; n++) {
        for (; i < taps.length && Number(taps[i]![0]) === n; i++) {
          const seat = Number(taps[i]![1]);
          const what = taps[i]![2];
          if (what === 'halt') game.halt(seat);
          else if (what === 'resume') game.resume(seat);
          else game.interact(seat, what, game.tick);
        }
        game.step();
        // W24 只新增畫面顏色用的選填 guest 欄位；濾掉後比對原錄製雜湊，確保規則與其餘欄位一位元都沒變
        const stripped = Object.fromEntries(
          Object.entries(game.entities()).map(([k, v]) => {
            if ((k[0] === 'o' || k[0] === 's' || k === 'n') && v && typeof v === 'object' && 'guest' in v) {
              const { guest: _, ...rest } = v as Record<string, unknown>;
              return [k, rest];
            }
            return [k, v];
          }),
        );
        hash.update(JSON.stringify([game.takeEvents(), stripped]));
      }
      const { score, served, missed } = game.summary();
      expect({ score, served, missed }, level.id).toEqual({
        score: run.score,
        served: run.served,
        missed: run.missed,
      });
      expect(hash.digest('hex'), `${level.id}／${run.crew} 人`).toBe(run.hash);
    }
  });

  it('只有四關有整桌客人（4-5、4-6、5-6 各兩批，問題 105）；出單表和滿分不受影響', () => {
    // 4 位一起到放在第 5 關、6 位放在第 6 關；1-5／1-6 重設計後改由玩家帶位／辦桌事件處理
    expect(LEVELS.flatMap((l) => (l.party ?? []).map((p) => `${l.id} ${p.size} 位`))).toEqual([
      '4-5 4 位',
      '4-5 4 位',
      '4-6 6 位',
      '4-6 6 位',
      '5-5 4 位',
      '5-6 6 位',
      '5-6 6 位',
    ]);
    for (const crew of CREWS) {
      const plain = planLevel(without(TABLE), crew);
      const busy = planLevel(TABLE, crew);
      // 時間表和總張數不變，整桌客人只是用掉其中幾張
      expect(busy.at).toEqual(plain.at);
      expect(busy.planned).toBe(plain.planned);
      expect(plain.plates).toBe(RULES.limit(crew) + 1);
      expect(busy.plates).toBe(Math.max(RULES.limit(crew), PARTY.size(6, crew)) + 1);
    }
  });
});

describe('預告和進門', () => {
  it('先預告再開門：預告時就寫好哪一桌、幾位、幾秒後到', () => {
    const game = quiet(TABLE, 4);
    until(game, () => notice(game) !== undefined);
    const start = game.tick;
    const { party } = game.takeEvents().reduce((all, e) => ({ ...all, [e.e]: e }), {}) as Record<
      string,
      { x: unknown }
    >;
    expect(notice(game)).toEqual({ table: 1, size: 6, k0: start, k1: start + PARTY.warnTicks, in: 0 });
    expect(party!.x).toEqual({ party: 0, table: 1, size: 6, open: start + PARTY.warnTicks });
    expect(guestCount(game)).toBe(0);
    until(game, () => guestCount(game) > 0);
    expect(game.tick).toBe(start + PARTY.warnTicks);
  });

  it('一位接一位從門走進來，一人一張椅子、一張單，全部坐同一桌', () => {
    const game = quiet(TABLE, 4);
    const doors: number[] = [];
    until(game, () => {
      for (const e of game.takeEvents()) if (e.e === 'guest') doors.push(e.k);
      const walking = Object.entries(game.entities()).filter(([k]) => k[0] === 'w');
      for (const [, w] of walking) expect((w as unknown as GuestWalkWire).party).toBe(0);
      return mates(game).length === 6;
    });
    expect(doors).toHaveLength(6);
    for (let i = 1; i < 6; i++) expect(doors[i]! - doors[i - 1]!).toBe(PARTY.doorGapTicks);
    const chairs = mates(game).map(([, o]) => o.at!);
    expect(new Set(chairs).size).toBe(6);
    for (const c of chairs) expect(game.map.byId.get(c)!.table).toBe(1);
    for (const [, o] of mates(game)) expect(o.ask).toBe(1);
    expect(notice(game)).toBeUndefined();
  });

  it('同桌只點兩種，兩種都有人點，也不會有趕時間或續點的客人', () => {
    for (const level of [
      { ...TABLE, hurryEvery: 2, secondRoundEvery: 2 },
      { ...BUFFET, hurryEvery: 2 },
    ]) {
      const orders = mates(seated(level)).map(([, o]) => o);
      expect(new Set(orders.map((o) => o.r.join('+'))).size).toBe(PARTY.dishKinds);
      for (const o of orders) expect([o.hurry, o.again]).toEqual([undefined, undefined]);
    }
  });

  it('一兩個人玩的時候來的客人比較少', () => {
    expect(CREWS.map((n) => PARTY.size(6, n))).toEqual([2, 4, 6, 6]);
    expect(CREWS.map((n) => PARTY.size(4, n))).toEqual([2, 3, 4, 4]);
    for (const crew of CREWS) expect(mates(seated(TABLE, crew))).toHaveLength(PARTY.size(6, crew));
  });

  it('那一桌會先留著，桌子和場上都空得下才開門', () => {
    for (const crew of CREWS) {
      for (const seed of [1, 2, 3]) {
        let open = false;
        playHuman(TABLE, crew, {
          profile: 'casual',
          seed,
          inspect: (g) => {
            const now = notice(g);
            if (now?.in && !open) {
              open = true;
              // 開門那一刻，場上別的客人不超過設定
              expect(others(g)).toBeLessThanOrEqual(RULES.party.othersMax(crew));
            }
            if (!now) open = false;
            const taken = Object.entries(g.entities())
              .filter(([k]) => k[0] === 'o' || k[0] === 'w')
              .map(([, v]) => (v as unknown as OrderWire).at!);
            // 一張椅子永遠只有一位客人
            expect(new Set(taken).size).toBe(taken.length);
            expect(taken.length).toBeLessThanOrEqual(
              Math.max(RULES.limit(crew), PARTY.size(6, crew) + PARTY.othersMax(crew)),
            );
          },
        });
      }
    }
  }, 30_000);

  it('最後一位點完餐也還有時間做；時間不夠就整桌都不來', () => {
    let came = 0;
    let skipped = 0;
    for (const crew of CREWS) {
      for (const atSec of [120, 150, 165, 170]) {
        const level = { ...TABLE, party: [{ table: 1, size: 6, atSec }] };
        const b = new Bench({ ...level, teach: false }, crew);
        const orders = () => (b.game as unknown as { orders: GameSave['orders'] }).orders;
        let guests = 0;
        while (!b.game.over) {
          b.run(1);
          for (const o of orders()) {
            if (!o.party) continue;
            guests++;
            const need = Math.floor(orderWork(level, o.r) * TICK_HZ);
            expect(b.board.len - o.b, `${crew} 人 ${atSec} 秒`).toBeGreaterThanOrEqual(need - 1);
          }
          orders().length = 0;
        }
        if (guests) came++;
        else skipped++;
      }
    }
    expect(came).toBeGreaterThan(0);
    expect(skipped).toBeGreaterThan(0);
  });

  it('桌子一直空不出來：等到上限就不來了，名額還給平常的客人', () => {
    const game = quiet(TABLE, 4);
    const chair = game.map.stations.find((s) => s.kind === 'chair' && s.table === 1)!;
    game.kitchen.at(chair.id).dirty = 1; // 沒有人收盤子
    until(game, () => notice(game) !== undefined);
    const { k1 } = notice(game)!;
    until(game, () => game.save().party.now === null);
    expect(game.tick).toBe(k1 + PARTY.giveUpTicks);
    expect(notice(game)?.gone).toBe(1);
    until(game, () => notice(game) === undefined);
    expect(game.tick).toBe(k1 + PARTY.giveUpTicks + 4 * TICK_HZ);
    expect(guestCount(game)).toBe(0);
    expect(game.save().queue.next).toBe(quiet(TABLE, 4).save().queue.next);
  });
});

describe('超過同時訂單上限', () => {
  it('6 位都算在場上：在人數降下來之前，不會再放平常的客人進來', () => {
    expect(PARTY.size(6, 4)).toBeGreaterThan(RULES.limit(4));
    const save = seated(TABLE).save();
    save.queue.shift = -sec(1000); // 平常的客人全部都到時間了
    const game = Game.load(TABLE, save);
    for (let n = 0; n < sec(20); n++) {
      game.step();
      expect(guestCount(game)).toBe(6);
    }
    const next = game.save();
    next.orders.splice(0, 2); // 走掉兩位：4 位，比上限 5 少一位
    const later = Game.load(TABLE, next);
    for (let n = 0; n < sec(10); n++) later.step();
    expect(mates(later)).toHaveLength(4);
    expect(guestCount(later)).toBe(5);
  });

  it('隊友斷線時，不會因為超過上限就把整桌客人請走；人真的太少才減', () => {
    const count = (left: number) => {
      const game = seated(TABLE);
      for (let s = left; s < 4; s++) game.halt(s);
      step(game, RULES.compensateTicks + 5);
      const events = game.takeEvents().filter((e) => e.e === 'miss');
      expect(events).toHaveLength(0);
      return mates(game).length;
    };
    expect(count(3)).toBe(6);
    expect(count(1)).toBeLessThan(6);
  });
});

describe('越後面點餐的客人耐心越長', () => {
  it('桌邊：每點完一位，還沒點到的人都多一點耐心；點過的不變', () => {
    const save = seated(TABLE).save();
    const game = Game.load(TABLE, save);
    const base = new Map(mates(game).map(([k, o]) => [k, o.n]));
    const asked: string[] = [];
    for (let i = 0; i < 6; i++) {
      const [key, order] = mates(game).find(([, o]) => o.ask)!;
      const old = order.d!;
      expect(game.interact(0, order.at!, game.tick)).toBe(true);
      until(game, () => !mates(game).find(([k]) => k === key)![1].ask);
      asked.push(key);
      expect(mates(game).find(([k]) => k === key)![1].d).toBe(old);
    }
    const grown = asked.map((k) => mates(game).find(([x]) => x === k)![1].n / base.get(k)!);
    for (let i = 0; i < 6; i++) expect(grown[i]).toBeCloseTo(1 + i * PARTY.patienceStep(4), 1);
  });

  it('自助餐：先拿到空盤的人先開始，還沒拿到的多一點耐心', () => {
    const game = Game.load(BUFFET, seated(BUFFET).save());
    const first = mates(game)[0]!;
    const chef = game.chefs.get(0)!;
    chef.hold = { t: 'plate', c: [] };
    expect(game.interact(0, first[1].at!, game.tick)).toBe(true);
    until(game, () => chef.hold === null);
    for (const [k, o] of mates(game)) {
      if (k === first[0]) continue;
      expect(o.n / first[1].n).toBeCloseTo(1 + PARTY.patienceStep(4), 1);
      expect(o.d).toBe(o.b + o.n);
    }
  });

  it('人越少，每位多給的耐心越多', () => {
    expect(PARTY.patienceStep(1)).toBeGreaterThan(PARTY.patienceStep(2));
    expect(PARTY.patienceStep(2)).toBeGreaterThan(PARTY.patienceStep(4));
  });
});

describe('存檔、整場和關卡檢查', () => {
  it('留桌、預告、進門到一半、坐下之後存檔再載入，接下來都一樣', () => {
    const live = quiet(TABLE, 4);
    const due = sec(TABLE.party![0]!.atSec);
    const stops = [due - PARTY.warnTicks - 20, due - 20, due + PARTY.doorGapTicks * 2 + 1, due + sec(8)];
    for (const at of stops) {
      until(live, () => live.tick === at);
      const save = JSON.parse(JSON.stringify(live.save())) as GameSave;
      const copy = Game.load(TABLE, save);
      const twin = Game.load(TABLE, JSON.parse(JSON.stringify(save)) as GameSave);
      for (let n = 0; n < sec(12); n++) {
        copy.step();
        twin.step();
      }
      expect(copy.entities()).toEqual(twin.entities());
      expect(copy.save().party).toEqual(twin.save().party);
      const same = Game.load(TABLE, live.save());
      for (let n = 0; n < sec(12); n++) same.step();
      expect(copy.entities()).toEqual(same.entities());
    }
  });

  it('1 到 4 人把整場玩完：整桌客人會來，而且做得完', () => {
    for (const crew of CREWS) {
      let came = 0;
      let served = 0;
      for (const seed of [1, 2, 3]) {
        const ids = new Set<string>();
        const { game } = playHuman(TABLE, crew, {
          profile: 'casual',
          seed,
          inspect: (g) => {
            for (const [k] of mates(g)) ids.add(k);
          },
        });
        expect(game.over).toBe(true);
        came += ids.size;
        served += game.summary().served;
      }
      expect(came, `${crew} 人`).toBeGreaterThanOrEqual(PARTY.size(6, crew) * 2);
      expect(served, `${crew} 人`).toBeGreaterThan(0);
    }
  });

  const tool = (change: (raw: RawLevel) => void, body: string): string => {
    const raw = structuredClone(RAWS[0]!);
    change(raw);
    const file = path.join(mkdtempSync(path.join(tmpdir(), 'party-')), 'level.json');
    writeFileSync(file, JSON.stringify(raw));
    const code = `
import importlib.util, json, sys
spec = importlib.util.spec_from_file_location('levels', 'docs/levels/tools/levels.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
lv = json.load(open(sys.argv[1]))
${body}`;
    return execFileSync('python3', ['-I', '-c', code, file], { encoding: 'utf8' }).trim();
  };

  it('關卡工具算的單數和滿分，跟遊戲一致', () => {
    const out = tool(
      () => {},
      "print(json.dumps({n: [p['orders'], p['fullScore']] for n, p in m.generated(m.Map(lv))['players'].items()}))",
    );
    // 工具讀現在的數值，所以這裡也用現在的局長，不是夾具錄的
    const now = toLevel(RAWS[0]!);
    const want = Object.fromEntries(
      CREWS.map((n) => [String(n), [planLevel(now, n).planned, planLevel(now, n).max]]),
    );
    expect(JSON.parse(out)).toEqual(want);
  });

  // 要另外啟動 python 七次，忙碌的電腦會超過預設的 5 秒
  it('關卡工具會擋下寫錯的設定', { timeout: 30_000 }, () => {
    const errors = (party: unknown) =>
      tool((raw) => {
        (raw as { party: unknown }).party = party;
      }, "print('\\n'.join(e for e in m.check(lv) if 'party' in e))");
    expect(errors([{ table: 1, size: 6, atSec: 70 }])).toBe('');
    expect(errors([{ table: 9, size: 6, atSec: 70 }])).toContain('沒有第 9 張桌子');
    expect(errors([{ table: 1, size: 7, atSec: 70 }])).toContain('6 張椅子');
    expect(errors([{ table: 1, size: 6, atSec: 5 }])).toContain('5 秒');
    // 收單前 10 秒才進場一定來不及；長度跟著那一關的設定走
    const late = toLevel(RAWS[0]!).seconds - 10;
    expect(errors([{ table: 1, size: 6, atSec: late }])).toContain(`${late} 秒`);
    expect(
      errors([
        { table: 1, size: 6, atSec: 70 },
        { table: 1, size: 6, atSec: 90 },
      ]),
    ).toContain('上一桌');
    expect(errors([{ table: 1, size: 6 }])).toContain('atSec');
  });

  it('錄下的關卡檔就是原始格式，之後要重錄看得懂', () => {
    expect(JSON.parse(readFileSync('tests/fixtures/no-party.json', 'utf8')).runs.length).toBe(6);
  });
});

describe('W30：整桌客人的牌子、倒數、延後原因與擺位檢查', () => {
  it('重連後快照仍保留 t0；有髒盤才寫先收桌、其他等待寫等位中；放棄後顯示不來了 4 秒再消失；倒數與狀態切換位置不動', () => {
    // 預告期間存檔重連：t0 欄位完整保留
    const live = quiet(TABLE, 4);
    until(live, () => notice(live) !== undefined);
    const before = notice(live)!;
    const loaded = Game.load(TABLE, JSON.parse(JSON.stringify(live.save())) as GameSave);
    expect(notice(loaded)).toEqual(before);
    const secs = Math.ceil((before.k1 - loaded.tick) / TICK_HZ);
    expect(partySignText(before, loaded.tick)).toEqual({
      text: `${before.size} 位 ${secs}`,
      seconds: secs,
      state: 'count',
      clear: false,
    });

    // 倒數結束且桌上真的有髒盤：wait='clean'，文案變成「先收桌」
    const dirtyGame = quiet(TABLE, 4);
    until(dirtyGame, () => notice(dirtyGame) !== undefined);
    const chair = dirtyGame.map.stations.find((s) => s.kind === 'chair' && s.table === 1)!;
    dirtyGame.kitchen.at(chair.id).dirty = 1;
    const due = notice(dirtyGame)!.k1;
    until(dirtyGame, () => dirtyGame.tick === due);
    const delayedClean = notice(dirtyGame)!;
    expect(delayedClean.wait).toBe('clean');
    expect(partySignText(delayedClean, dirtyGame.tick)).toEqual({
      text: '先收桌',
      seconds: 0,
      state: 'clean',
      clear: true,
    });

    // 放棄後快照保留 gone=1（「不來了」）約 4 秒，接著自動消失，且不影響之後平常客人
    until(dirtyGame, () => notice(dirtyGame)?.gone === 1);
    const goneWire = notice(dirtyGame)!;
    expect(partySignText(goneWire, dirtyGame.tick)).toEqual({
      text: '不來了',
      seconds: 0,
      state: 'gone',
      clear: false,
    });
    const goneStart = dirtyGame.tick;
    until(dirtyGame, () => notice(dirtyGame) === undefined);
    expect(dirtyGame.tick - goneStart).toBe(4 * TICK_HZ);

    // 桌上沒有髒盤但還有人坐著用餐：wait='wait'，文案是「等位中」（不是「先收桌」）
    const eatGame = quiet(TABLE, 4);
    until(eatGame, () => notice(eatGame) !== undefined);
    const eatChair = eatGame.map.stations.find((s) => s.kind === 'chair' && s.table === 1)!;
    const eatDue = notice(eatGame)!.k1;
    eatGame.kitchen.at(eatChair.id).eat = eatDue + 100;
    until(eatGame, () => eatGame.tick === eatDue);
    const delayedEat = notice(eatGame)!;
    expect(delayedEat.wait).toBe('wait');
    expect(partySignText(delayedEat, eatGame.tick)).toEqual({
      text: '等位中',
      seconds: 0,
      state: 'wait',
      clear: false,
    });

    // 桌子已清空但場上其他客人太多：使用 4-5（4 張非大桌獨立椅子）不重複座位、實際走過 due 驗 wait='wait'
    const level45 = levelById('4-5')!;
    const busyGame = quiet(level45, 4);
    until(busyGame, () => notice(busyGame) !== undefined);
    const bDue = notice(busyGame)!.k1;
    until(busyGame, () => busyGame.tick === bDue - 1);
    const bSave = busyGame.save();
    const partyTable = level45.party![0]!.table;
    const extraSeats = busyGame.map.stations.filter((s) => s.kind === 'chair' && s.table !== partyTable);
    expect(extraSeats.length).toBeGreaterThan(PARTY.othersMax(4));
    for (let i = 0; bSave.orders.length <= PARTY.othersMax(4); i++) {
      const seat = extraSeats[i]!;
      bSave.orders.push({
        id: 900 + i,
        r: ['margherita'],
        got: 0,
        b: bDue - 10,
        d: bDue + 1000,
        n: 1000,
        at: seat.id,
        held: 0,
      });
    }
    const busyLoaded = Game.load(level45, bSave);
    busyLoaded.step();
    busyLoaded.step();
    expect(busyLoaded.tick).toBeGreaterThan(bDue);
    expect(notice(busyLoaded)?.in).toBe(0);
    expect(notice(busyLoaded)?.wait).toBe('wait');
    expect(partySignText(notice(busyLoaded)!, busyLoaded.tick).text).toBe('等位中');

    // 後備檢查：只有真的有髒盤才回 true；有人走來（w<id>）不當成髒盤
    const map = parseLevel(TABLE);
    const bigChair = map.stations.find((s) => s.kind === 'chair' && s.table === 1)!;
    const walking = new Map<string, Json>([['w1', { at: bigChair.id } as unknown as Json]]);
    const dirtyEnt = new Map<string, Json>([[bigChair.id, { d: 1 } as unknown as Json]]);
    expect(partyTableDirty(walking, map, 1)).toBe(false);
    expect(partyTableDirty(dirtyEnt, map, 1)).toBe(true);
    expect(partyTableDirty(new Map(), map, 1)).toBe(false);

    // 同一桌所有狀態（兩位數倒數、一位數倒數、先收桌、等位中、不來了）共用快取且位置完全不變
    // 照 director.fit 組 sight：cameraSafe + standsIn + 店面 snug，取 local view
    const safe852 = { top: 0, right: 59, bottom: 21, left: 59 };
    const u852 = Math.min(1.8, Math.max(0.9, Math.min(852 / 667, 393 / 375)));
    const rect852 = wholeMap(map);
    const sight: Sight = {
      level: TABLE,
      map,
      view: fitScreen(
        852,
        393,
        u852,
        cameraSafe(TABLE, 852, 393, u852, safe852),
        [map.grid.w, map.grid.h],
        rect852,
        standsIn(TABLE, rect852),
        SHOP_LEVELS.has(TABLE.id),
      ).local,
      u: u852,
      safe: safe852,
      rect: rect852,
    };
    const cache: PartySpotCache = new Map();
    const states: Array<[Json, number, string]> = [
      [{ table: 1, size: 6, k0: 100, k1: 400, in: 0 } as unknown as Json, 160, '6 位 12'],
      [{ table: 1, size: 6, k0: 100, k1: 400, in: 0 } as unknown as Json, 220, '6 位 9'],
      [{ table: 1, size: 6, k0: 100, k1: 400, in: 0, wait: 'clean' } as unknown as Json, 410, '先收桌'],
      [{ table: 1, size: 6, k0: 100, k1: 400, in: 0, wait: 'wait' } as unknown as Json, 410, '等位中'],
      [{ table: 1, size: 6, k0: 100, k1: 400, in: 0, gone: 1 } as unknown as Json, 410, '不來了'],
    ];
    const boxes = states.map(([wire, t, wantText]) => {
      const views = partySignViews(sight, new Map([['t0', wire]]), t, undefined, cache);
      expect(views).toHaveLength(1);
      expect(views[0]!.text).toBe(wantText);
      return views[0]!.box;
    });
    for (const b of boxes) expect(b).toEqual(boxes[0]);
    expect(cache.size).toBe(1);

    // 第一位客人進門後（in > 0）不再畫預告牌子
    const ent = new Map<string, Json>([
      ['t0', { table: 1, size: 6, k0: 100, k1: 400, in: 1 } as unknown as Json],
    ]);
    expect(partySignViews(sight, ent, 410)).toEqual([]);
  });

  const PARTY_LEVELS = LEVELS.filter((l) => (l.party?.length ?? 0) > 0);
  const SCREENS = [
    { name: '667×375', width: 667, height: 375, notch: 0 },
    { name: '667×325', width: 667, height: 325, notch: 0 },
    { name: '844×390 無瀏海', width: 844, height: 390, notch: 0 },
    { name: '844×390 有瀏海', width: 844, height: 390, notch: 59 },
    { name: '852×393 無瀏海', width: 852, height: 393, notch: 0 },
    { name: '852×393 有瀏海', width: 852, height: 393, notch: 59 },
    { name: '932×430 無瀏海', width: 932, height: 430, notch: 0 },
    { name: '932×430 有瀏海', width: 932, height: 430, notch: 59 },
  ] as const;

  describe.each(SCREENS)('$name 整桌牌子不蓋住元素且留在大桌上', ({ width, height, notch }) => {
    const u = Math.min(1.8, Math.max(0.9, Math.min(width / 667, height / 375)));
    const safe = { top: 0, right: notch, bottom: notch ? 21 : 0, left: notch };

    it.each(PARTY_LEVELS.map((l) => [l.id, l] as const))('%s', (_id, level) => {
      const map = parseLevel(level);
      const tableIndex = level.party![0]!.table;
      const tbl = level.tables![tableIndex]!;
      const size = level.party![0]!.size;
      const gx = tbl.at[0] + (tbl.size[0] - 1) / 2;
      const gy = tbl.at[1] + (tbl.size[1] - 1) / 2;
      const rects: readonly ScreenRect[] = level.screens ?? [wholeMap(map)];
      const rect = rects.find(
        ([ox, oy, rw, rh]) => gx >= ox && gx <= ox + rw - 1 && gy >= oy && gy <= oy + rh - 1,
      )!;
      // 照 director.fit 組 sight：cameraSafe + standsIn + 店面 snug，取 local view
      const view = fitScreen(
        width,
        height,
        u,
        cameraSafe(level, width, height, u, safe),
        [map.grid.w, map.grid.h],
        rect,
        standsIn(level, rect),
        SHOP_LEVELS.has(level.id),
      ).local;
      const sight: Sight = { level, map, view, u, safe, rect };
      const plan = planBubbles(sight);
      const asks = asksOf(sight);
      const { plates, door, stocks } = sceneryOf(sight);
      const hud = hudBoxes(width, u, safe);
      const area = areaOf(sight);
      const bounds = tableBounds(sight, tableIndex)!;
      const smallTable = tbl.size[0] <= 2 && tbl.size[1] <= 2;
      const allowPad = smallTable ? Math.min(bounds.w, bounds.h) * 0.45 : 0;

      const placed = placePartySign(sight, tableIndex, size, plan);
      expect(placed, `${level.id}`).not.toBeNull();
      expect(placed!.fontSize).toBeGreaterThanOrEqual(PARTY_SIGN_MIN_FONT);

      // 中心必須留在大桌範圍內（2×2 小大桌最多貼著桌邊）
      const cx = placed!.box.x + placed!.box.w / 2;
      const cy = placed!.box.y + placed!.box.h / 2;
      expect(cx, `${level.id} center x`).toBeGreaterThanOrEqual(bounds.x - allowPad - 1);
      expect(cx, `${level.id} center x`).toBeLessThanOrEqual(bounds.x + bounds.w + allowPad + 1);
      expect(cy, `${level.id} center y`).toBeGreaterThanOrEqual(bounds.y - allowPad - 1);
      expect(cy, `${level.id} center y`).toBeLessThanOrEqual(bounds.y + bounds.h + allowPad + 1);

      const outer = framed(placed!.box, BUBBLE.edge * u);
      expect(outer.x).toBeGreaterThanOrEqual(area.x);
      expect(outer.x + outer.w).toBeLessThanOrEqual(area.x + area.w);
      expect(outer.y).toBeGreaterThanOrEqual(area.y);
      expect(outer.y + outer.h).toBeLessThanOrEqual(area.y + area.h);

      // 自己這桌的椅子盤子、臉和泡泡不算蓋到（牌子就擺在這張桌上，見 placePartySign）
      const own = new Set(map.stations.filter((s) => s.table === tableIndex).map((s) => s.id));
      const hits: string[] = [];
      for (const a of asks)
        if (!own.has(a.id) && cover(placed!.box, faceOf(a, u)) > 0) hits.push(`臉 ${a.id}`);
      for (const pl of plates)
        if (!own.has(pl.id) && cover(placed!.box, pl.box) > 0) hits.push(`盤子 ${pl.id}`);
      if (door && cover(placed!.box, door) > 0) hits.push('門');
      for (const st of stocks) if (cover(placed!.box, st) > 0) hits.push('餐檯存量');
      for (const h of hud) if (cover(placed!.box, h) > 0) hits.push('按鈕');
      for (const b of plan.orders.values())
        if (!own.has(b.id) && cover(placed!.box, framed(b, BUBBLE.edge * u)) > 0)
          hits.push(`訂單泡泡 ${b.id}`);
      for (const b of plan.pays.values())
        if (!own.has(b.id) && cover(placed!.box, framed(b, BUBBLE.edge * u)) > 0)
          hits.push(`結帳泡泡 ${b.id}`);
      for (const b of plan.spares.values())
        if (!own.has(b.id) && cover(placed!.box, framed(b, BUBBLE.edge * u)) > 0)
          hits.push(`備用泡泡 ${b.id}`);
      expect(hits, `${level.id}`).toEqual([]);
    });
  });
});
