import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { describe, expect, it } from 'vitest';
import { Ground } from '../../src/client/net/ground.ts';
import { OwnChef } from '../../src/client/net/predict.ts';
import { cellOf } from '../../src/shared/grid.ts';
import { LEVELS, levelById } from '../../src/shared/levels/index.ts';
import { canReach, parseLevel } from '../../src/shared/levels/parse.ts';
import { Terrain } from '../../src/shared/levels/terrain.ts';
import { type Motion, motionAtCell, sameMotion } from '../../src/shared/motion.ts';
import { recipeOf } from '../../src/shared/recipes.ts';
import { Game } from '../../src/shared/sim/game.ts';
import type { ChefWire, Item, OrderWire } from '../../src/shared/sim/types.ts';
import { Bench } from '../helpers/kitchen.ts';

const ROOT = path.resolve(import.meta.dirname, '../..');
const DATA = path.join(ROOT, 'docs/levels/data');

/** 呼叫 docs/levels/tools/levels.py 的 check(lv)，回傳錯誤訊息陣列 */
function pyCheck(levels: Record<string, unknown>[]): string[][] {
  const script = `
import json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(${JSON.stringify(path.join(ROOT, 'docs/levels/tools'))})))
import levels as L
items = json.loads(sys.stdin.read())
print(json.dumps([L.check(lv) for lv in items], ensure_ascii=False))
`;
  const out = execFileSync('python3', ['-I', '-c', script], {
    input: JSON.stringify(levels),
    encoding: 'utf-8',
  });
  return JSON.parse(out) as string[][];
}

function readRaw(id: string): Record<string, unknown> {
  return JSON.parse(fs.readFileSync(path.join(DATA, `${id}.json`), 'utf-8')) as Record<string, unknown>;
}

function setCell(lv: Record<string, unknown>, x: number, y: number, ch: string): Record<string, unknown> {
  const grid = [...(lv.grid as string[])];
  const row = grid[y]!;
  grid[y] = row.slice(0, x) + ch + row.slice(x + 1);
  return { ...lv, grid };
}

function dish(id: string): Item {
  const { container, parts } = recipeOf(id);
  return container === null ? { t: 'food', p: parts[0]! } : { t: 'plate', c: parts };
}

/** 舊的 1-3（11×9）。下面的錯誤都從它改出來，現在的 1-3 再換地圖也不影響 */
const OLD_13 = {
  id: 't-old-13',
  size: [11, 9],
  crates: { '1': 'rice', '2': 'pork', '3': 'tomato' },
  orderCycle: [['braised-pork-rice'], ['tomato-soup']],
  stock: undefined,
  seating: undefined,
  // 1-3 的例外不能帶到合成地圖上
  lockedMap: undefined,
  waitShop: undefined,
  grid: [
    '####E######',
    '#,,,,t,,,,#',
    '#hth,h,hth#',
    '#,,,,,,,,,#',
    'W.=SS.===.D',
    '1.........=',
    '=.........=',
    '2.........=',
    '#3=C=C=SST#',
  ],
  tables: [
    { kind: 'round', at: [2, 2], size: [1, 1] },
    { kind: 'round', at: [5, 1], size: [1, 1] },
    { kind: 'round', at: [8, 2], size: [1, 1] },
  ],
  spawns: [
    [3, 5],
    [6, 5],
    [3, 6],
    [6, 6],
  ],
};

describe('W5 (1/3)：levels.py check 必抓的 15 種錯誤（ENTRANCE.md §6）', () => {
  // 要另外啟動 python 算 30 張地圖，忙碌的電腦會超過預設的 5 秒
  it('現有 30 關全部通過 levels.py check', { timeout: 30_000 }, () => {
    const ids = fs
      .readdirSync(DATA)
      .filter((f) => /^\d+-\d+\.json$/.test(f))
      .sort()
      .map((f) => f.replace('.json', ''));
    expect(ids).toHaveLength(30);
    const results = pyCheck(ids.map(readRaw));
    ids.forEach((id, i) => {
      expect(results[i], `${id} 不該有錯`).toEqual([]);
    });
  });

  it('只有一條路的地圖過不了：客人區單線、廚房兩半只有一個開口', () => {
    const one = /只有一條路/;
    // 舊的 1-3：中間那張桌子把客人區切成左右兩條死路
    const [aisle, gate] = pyCheck([
      { ...readRaw('1-3'), ...OLD_13 },
      // 3-4 只留下面那一個開口
      setCell(readRaw('3-4'), 5, 1, '='),
    ]);
    expect(aisle!.join('\n')).toMatch(one);
    expect(gate!.join('\n')).toMatch(one);
  });

  it('只夠站一個人的角落不算死路：旁邊要有椅子或設備', () => {
    // 5-4 左後方油炸機旁邊那一格，只有炸東西的人會站
    expect(pyCheck([readRaw('5-4')])[0]).toEqual([]);
    // 走道中間被檯面擋成單線瓶頸，拿掉一格就斷成兩半（改測未鎖定的舊 1-3 合成圖 OLD_13，新 1-3 與 2-5 為定案鎖定地圖）
    const [errs] = pyCheck([setCell({ ...readRaw('1-3'), ...OLD_13 }, 1, 3, '=')]);
    expect(errs!.join('\n')).toMatch(/只有一條路/);
  });

  it('一次驗證 15 種錯誤情境皆會被 check(lv) 攔下', () => {
    const l13: Record<string, unknown> = { ...readRaw('1-3'), ...OLD_13 };
    const l15 = readRaw('1-5');
    const l21 = readRaw('2-1');
    const l11 = readRaw('1-1');

    // 1. 沒有門
    const noDoor = setCell(l13, 4, 0, '#');
    // 2. 兩扇門
    const twoDoors = setCell(l13, 6, 0, 'E');
    // 3. 從門走不到椅子（用檯面把 (1,2) 椅子包住）
    let unreachableChair = setCell(l13, 0, 1, '#');
    unreachableChair = setCell(unreachableChair, 1, 1, '=');
    unreachableChair = setCell(unreachableChair, 1, 3, '=');
    // 4. 桌子在最外圈
    const edgeTable = setCell(l13, 1, 0, 't');
    // 5. 桌子沒椅子（把 (5,2) 椅子移除）
    const noChair = setCell(l13, 5, 2, ',');
    // 6. 椅子貼在一起（右邊那桌往左移一格，椅子 (6,2) 就貼著中間那桌的椅子 (5,2)）
    const touchChairs = {
      ...setCell(setCell(setCell(setCell(l13, 6, 2, 'h'), 7, 2, 't'), 8, 2, 'h'), 9, 2, ','),
      tables: (l13.tables as Record<string, unknown>[]).map((t, i) => (i === 2 ? { ...t, at: [7, 2] } : t)),
    };
    // 7. 桌椅貼著爐子（在 (1,3) 放湯鍋 S，貼著椅子 (1,2)）
    const nearStove = setCell(l13, 1, 3, 'S');
    // 8. 桌型和佔格對不起來（把小圓桌 1×1 標成大圓桌 banquet）
    const badTableKind = {
      ...l13,
      tables: (l13.tables as Record<string, unknown>[]).map((t, i) =>
        i === 0 ? { ...t, kind: 'banquet' } : t,
      ),
    };
    // 9. 廚師端不到某個位子（把椅子 (5,2) 和它的桌子 (5,1) 圍起來，只有入座格 (4,2) 通）
    let blockedSeat = setCell(l13, 4, 1, '#');
    blockedSeat = setCell(blockedSeat, 6, 1, '#');
    blockedSeat = setCell(blockedSeat, 6, 2, '=');
    blockedSeat = setCell(blockedSeat, 5, 3, '=');
    // 10. 內外場之間的走道不是 2 到 4 格（把第 4 列 (6,4)、(7,4) 改成走道，變成 5 格）
    const narrowGate = setCell(setCell(l13, 6, 4, '.'), 7, 4, '.');
    // 11. 泡泡重疊（把 1-3 改成每單 3 道菜，泡泡變超寬必擠爆）
    const overlapBubble = {
      ...l13,
      orderCycle: [['beef-noodles', 'stir-fried-greens', 'braised-pork-rice']],
    };
    // 12. 門被按鈕擋住（1-3 太窄，角落不在按鈕底下，改用 13 格寬的 4-2，把門移到左上角旁 x=0, y=1，落在分數 HUD 區底下）
    const blockedDoor = setCell(setCell(readRaw('4-2'), 6, 0, '#'), 0, 1, 'E');
    // 13. 出餐口不在 lane 旁邊（把 2-1 的 lane 往外推 2 格）
    const farHatch = {
      ...l21,
      lane: [
        [0, 9],
        [9, 9],
      ],
      stand: [
        [1, 9],
        [2.5, 9],
        [4, 9],
        [5.5, 9],
        [7, 9],
      ],
    };
    // 14. 兩個畫面沒有剛好共用一排（讓 1-5 兩個畫面重疊兩排）
    const badScreens = {
      ...l15,
      screens: [
        [0, 0, 12, 8],
        [0, 6, 12, 7],
      ],
    };
    // 15. 畫面在 667×375 時一格小於 40 px（把 1-1 的尺寸撐成 18×6 並放進單畫面，右邊維持牆壁 #）
    const tinyCell = {
      ...l11,
      size: [18, 6],
      lane: [
        [18, 5],
        [18, 1],
      ],
      stand: [
        [18, 1],
        [18, 2],
        [18, 3],
        [18, 4],
        [18, 5],
      ],
      grid: (l11.grid as string[]).map((r, y) =>
        y === 0 || y === 5
          ? `${r.slice(0, -1)}##########`.slice(0, 17) + '#'
          : `${r.slice(0, -1)}..........#`.slice(0, 17) + '#',
      ),
    };

    const cases: [string, Record<string, unknown>, RegExp][] = [
      ['沒有門', noDoor, /要剛好一扇門/],
      ['兩扇門', twoDoors, /要剛好一扇門/],
      ['從門走不到椅子', unreachableChair, /走不到椅子/],
      ['桌子在最外圈', edgeTable, /邊緣不能是 t/],
      ['桌子沒椅子', noChair, /坐 0 人/],
      ['椅子貼在一起', touchChairs, /兩張椅子貼在一起/],
      ['桌椅貼著爐子', nearStove, /貼著爐子/],
      ['桌型和佔格對不起來', badTableKind, /沒有 \[1, 1\] 這種大小/],
      ['廚師端不到某個位子', blockedSeat, /廚師端不到|只有 .* 格可以站|地板沒有全部連通/],
      ['內外場走道不是 2 到 4 格', narrowGate, /內外場之間的走道/],
      ['泡泡重疊', overlapBubble, /泡泡放不下/],
      ['門被按鈕擋住', blockedDoor, /門被.*擋住/],
      ['出餐口不在 lane 旁邊', farHatch, /不在 lane 旁邊/],
      ['兩個畫面沒有剛好共用一排', badScreens, /剛好共用一排/],
      ['一格小於 40 px', tinyCell, /小於 40|小於 36/],
    ];

    const results = pyCheck(cases.map(([, lv]) => lv));
    cases.forEach(([name, , pattern], i) => {
      const errs = results[i]!;
      expect(errs.length, `${name} 應該要報錯`).toBeGreaterThan(0);
      expect(errs.join('\n'), `${name} 錯誤訊息不符`).toMatch(pattern);
    });
  });
});

describe('W5 (1/3)：內外場地板、兩畫面與大圓桌互動', () => {
  it('內場地板 = 0、外場（,、E、h、t）= 1，大場地有兩個共用一排的畫面', () => {
    const l13 = parseLevel(levelById('1-3')!);
    expect(l13.entrance).toBeDefined();
    expect(l13.floor[cellOf(l13.grid, 4, 0)]).toBe(1); // E
    expect(l13.floor[cellOf(l13.grid, 2, 1)]).toBe(1); // ,
    expect(l13.floor[cellOf(l13.grid, 2, 4)]).toBe(1); // t
    expect(l13.floor[cellOf(l13.grid, 2, 3)]).toBe(1); // h
    expect(l13.floor[cellOf(l13.grid, 6, 4)]).toBe(0); // .

    for (const id of ['1-5', '1-6', '3-6']) {
      const lv = levelById(id)!;
      expect(lv.screens).toHaveLength(2);
      const [a, b] = lv.screens!;
      const overlapX = Math.max(0, Math.min(a![0] + a![2], b![0] + b![2]) - Math.max(a![0], b![0]));
      const overlapY = Math.max(0, Math.min(a![1] + a![3], b![1] + b![3]) - Math.max(a![1], b![1]));
      expect(Math.min(overlapX, overlapY)).toBe(1);
    }
  });

  it('大圓桌：點椅子只服務那一位；點桌子給最急又點了這道菜的那一位，無人需要回傳 nope', () => {
    // 改用無帶位模式的 4-5（table 0 為大桌）測試傳統桌邊點桌分配
    const lv = levelById('4-5')!;
    const b = new Bench({ ...lv, teach: false, party: undefined }, 4);
    b.waitGuest(3);
    const banquetChairs = b.game.map.stations.filter((s) => s.kind === 'chair' && s.table === 0);
    const tableCell = b.game.map.stations.find((s) => s.kind === 'table' && s.table === 0)!;
    expect(banquetChairs.length).toBeGreaterThanOrEqual(3);

    // 讓大圓桌全部先完成點餐（手動把 ask 清掉以便直接測試上菜分配）
    const active = b.orders.filter((o) => banquetChairs.some((c) => c.id === o.at));
    expect(active.length).toBeGreaterThanOrEqual(2);
    const targetDish = active[0]!.r[0]!;
    // 找出同一張大圓桌上也點了這道菜、但最急的客人
    const urgent = active
      .filter((o) => o.r.includes(targetDish))
      .sort((a, b2) => (a.d ?? a.b + a.n) - (b2.d ?? b2.b + b2.n))[0]!;
    const other = active.find((o) => o.at !== urgent.at);

    // 1. 直接點另一位客人的椅子，即使手上拿的是 targetDish 但如果他點的不是這道就不收，如果是這道就只給他
    if (other) {
      b.use(other.at!); // 先幫他點餐
      const otherOrder = (b.game.entities()[`o${active.indexOf(other)}`] ??
        Object.values(b.game.entities()).find(
          (v) => (v as unknown as OrderWire).at === other.at,
        )) as unknown as OrderWire;
      if (!otherOrder.r.includes(targetDish)) {
        b.give(dish(targetDish));
        const ev = b.use(other.at!);
        expect(ev.some((e) => e.e === 'nope')).toBe(true);
      }
    }

    // 2. 先空手幫 urgent 點餐，再拿菜「點桌子」，應該精準送到 urgent
    b.give(null);
    b.use(urgent.at!);
    b.give(dish(targetDish));
    const serveEv = b.use(tableCell.id);
    expect(serveEv.some((e) => e.e === 'serve' && e.id === urgent.at)).toBe(true);

    // 3. 手上拿著這桌沒人點的菜去點桌子 → 回傳 nope
    const unwanted = lv.cycle
      .flat()
      .find((r) => !b.orders.some((o) => banquetChairs.some((c) => c.id === o.at) && o.r.includes(r)))!;
    b.give(dish(unwanted));
    const nopeEv = b.use(tableCell.id);
    expect(nopeEv.some((e) => e.e === 'nope')).toBe(true);
  });

  it('客戶端預測 OwnChef 和伺服器 Game 走到同一張椅子時路線完全一致（1-3～1-6 全部椅子 × 全部可走格）', () => {
    const mismatches: string[] = [];
    for (const id of ['1-3', '1-4', '1-5', '1-6']) {
      const lv = levelById(id)!;
      const g = new Game(lv, 2);
      g.addChef(0);
      const terrain = new Terrain(lv);
      const ground = new Ground(terrain);
      ground.receive(g.save().terrain);
      ground.at(0);
      const chairs = g.map.stations.filter((s) => s.kind === 'chair');
      const walk = g.map.grid.walk;
      let diff = 0;
      let total = 0;
      for (const chair of chairs) {
        for (let cell = 0; cell < walk.length; cell++) {
          if (walk[cell] !== 1) continue;
          const chef = g.chefs.get(0)!;
          chef.m = motionAtCell(g.map.grid, cell);
          chef.goal = null;
          chef.job = null;
          chef.fence = 0;
          const wire: ChefWire = { x: chef.m.x, y: chef.m.y, f: chef.m.f };
          const own = new OwnChef(0, ground, wire, 0, 0);
          const serverOk = g.interact(0, chair.id, 0);
          const clientOk = own.interact(chair.id, { from: 0, tick: 0, now: 0, uplink: 0 }) !== null;
          if (!serverOk && !clientOk) continue;
          total++;
          const pred = (own as unknown as { plan: { m: Motion } }).plan.m;
          if (serverOk !== clientOk || !sameMotion(chef.m, pred)) diff++;
        }
      }
      if (diff > 0) mismatches.push(`${id}: ${diff}/${total}`);
    }
    expect(mismatches).toEqual([]);
  });

  it('每一格桌面都點得到：被椅子圍住的那格改走到同一張桌子站得到的地方', () => {
    let blocked = 0;
    for (const lv of LEVELS) {
      const map = parseLevel(lv);
      for (const s of map.stations.filter((st) => st.kind === 'table')) {
        if (s.reach) blocked++;
        expect(canReach(map, map.spawns[0]!, s), `${lv.id} (${s.x}, ${s.y})`).toBe(true);
      }
    }
    expect(blocked).toBeGreaterThan(0);
  });
});
