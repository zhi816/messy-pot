import { describe, expect, it } from 'vitest';
import {
  COUNTER_NEW_ORDER_TICKS,
  createScreenLayout,
  crossViaNearestMat,
  edgeToOtherScreen,
  isCellInScreen,
  isDoorMat,
  nearestDoorMat,
  offScreenAlerts,
  resolveScreen,
  resolveTapCell,
  screenAfterReconnect,
  shownRect,
  stepAcrossMat,
} from '../../../src/client/play/model/screens.ts';
import type { Json } from '../../../src/shared/entities.ts';
import { cellOf, cellX, cellY } from '../../../src/shared/grid.ts';
import { LEVELS, levelById } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';
import { cookTicks } from '../../../src/shared/sim/cooking.ts';
import { RULES } from '../../../src/shared/sim/rules.ts';
import type {
  CallWire,
  GuestWalkWire,
  OrderWire,
  PartyWire,
  StationWire,
} from '../../../src/shared/sim/types.ts';

const setEnt = <T>(m: Map<string, Json>, key: string, value: T) => m.set(key, value as unknown as Json);

describe('雙畫面模型（model/screens.ts）', () => {
  it('30 關全部可初始化：雙畫面關卡（共 10 關）的門墊與 doors 一致，其餘 20 關為單畫面', () => {
    let twoCount = 0;
    for (const lv of LEVELS) {
      const map = parseLevel(lv);
      const layout = createScreenLayout(lv, map);
      if ((lv.screens?.length ?? 0) === 2) {
        twoCount += 1;
        expect(layout.split, lv.id).not.toBeNull();
        expect(layout.screens).toHaveLength(2);
        expect(layout.mats.length, lv.id).toBeGreaterThanOrEqual(2);
        const expected = lv.doors!.map(([x, y]) => cellOf(map.grid, x, y));
        expect(layout.mats, lv.id).toEqual(expected);
        expect(offScreenAlerts(layout, new Map(), 0, 0, 0)).toEqual([]);
      } else {
        expect(layout.split, lv.id).toBeNull();
        expect(layout.screens).toHaveLength(1);
        expect(layout.mats).toEqual([]);
        expect(edgeToOtherScreen(layout, 0)).toBeNull();
        expect(resolveScreen(layout, { x: 2, y: 2 }, 0)).toBe(0);
      }
    }
    expect(twoCount).toBe(10);
  });

  it('1-5 與 1-6（上下兩區）：走過門墊自己的畫面切換、隊友跨區不影響自己、站共用排不閃動', () => {
    const l16 = levelById('1-6')!;
    const map = parseLevel(l16);
    const layout = createScreenLayout(l16, map);
    expect(layout.split).toEqual({ axis: 'y', seam: 7, lowIndex: 0, highIndex: 1 });
    expect(layout.zones).toEqual(['2F', '1F']);
    expect(edgeToOtherScreen(layout, 0)).toBe('bottom');
    expect(edgeToOtherScreen(layout, 1)).toBe('top');

    // 我在廚房（y=8 → 1），隊友在宴席（y=4 → 0）
    let mine = resolveScreen(layout, { x: 6, y: 8 }, 1);
    const mate = resolveScreen(layout, { x: 6, y: 4 }, 1);
    expect(mine).toBe(1);
    expect(mate).toBe(0);

    // 我走上門墊（y=7）：維持原畫面不閃動
    mine = resolveScreen(layout, { x: 1, y: 7 }, mine);
    expect(mine).toBe(1);

    // 踏過門墊進到宴席第一格（y=6）：立刻切到 0
    mine = resolveScreen(layout, { x: 1, y: 6 }, mine);
    expect(mine).toBe(0);

    // 隊友再怎麼跨區，我自己的畫面不受影響
    expect(resolveScreen(layout, { x: 6, y: 5 }, mine)).toBe(0);
    expect(screenAfterReconnect(layout, { x: 6, y: 9 })).toBe(1);
    expect(screenAfterReconnect(layout, { x: 6, y: 2 })).toBe(0);

    // 1-5 同樣驗證
    const l15 = levelById('1-5')!;
    const layout15 = createScreenLayout(l15, parseLevel(l15));
    expect(layout15.split).toEqual({ axis: 'y', seam: 7, lowIndex: 0, highIndex: 1 });
    expect(layout15.zones).toEqual(['2F', '1F']);
  });

  it('3-6（左右兩區）：走過門墊左右切換，且地圖外 stand 座標正確歸到右邊畫面', () => {
    const l36 = levelById('3-6')!;
    const map = parseLevel(l36);
    const layout = createScreenLayout(l36, map);
    expect(layout.split).toEqual({ axis: 'x', seam: 11, lowIndex: 0, highIndex: 1 });
    expect(layout.zones).toEqual(['大鍋廚房', '便當檯']);
    expect(edgeToOtherScreen(layout, 0)).toBe('right');
    expect(edgeToOtherScreen(layout, 1)).toBe('left');

    let mine = screenAfterReconnect(layout, { x: 3, y: 1 });
    expect(mine).toBe(0);
    // 踩上門墊（x=11, y=1）保持 0；跨到 (12, 1) 切到 1
    mine = resolveScreen(layout, { x: 11, y: 1 }, mine);
    expect(mine).toBe(0);
    mine = resolveScreen(layout, { x: 12, y: 1 }, mine);
    expect(mine).toBe(1);
    // 斷線重連回到左側
    expect(screenAfterReconnect(layout, { x: 4, y: 6 })).toBe(0);
    expect(screenAfterReconnect(layout, { x: 15, y: 2 })).toBe(1);
  });

  it('門墊不能停：點門墊回對面第一格且可走；沒畫出來的另一層回 null；共用排兩邊都看得到也點得到', () => {
    const l16 = levelById('1-6')!;
    const map = parseLevel(l16);
    const layout = createScreenLayout(l16, map);

    const mat = cellOf(map.grid, 11, 7);
    expect(isDoorMat(layout, mat)).toBe(true);
    // 1-6 兩層樓分區建模：看著某一層，只有那一層畫得出來
    const floor = (screen: number) => shownRect(layout, screen, true);
    // 從 1F（1）點樓梯門墊 → 走到 2F 第一格（11, 6）
    const toHall = resolveTapCell(layout, mat, 1, floor(1));
    expect(toHall).toBe(cellOf(map.grid, 11, 6));
    expect(map.grid.walk[toHall!]).toBe(1);
    // 從 2F（0）點樓梯門墊 → 走到 1F 第一格（11, 8）
    const toKitchen = resolveTapCell(layout, mat, 0, floor(0));
    expect(toKitchen).toBe(cellOf(map.grid, 11, 8));
    expect(map.grid.walk[toKitchen!]).toBe(1);

    // 共用排上的送菜梯（1, 7）：兩邊都在範圍內
    const sharedCounter = cellOf(map.grid, 1, 7);
    expect(isCellInScreen(layout, 0, sharedCounter)).toBe(true);
    expect(isCellInScreen(layout, 1, sharedCounter)).toBe(true);

    // 另一層沒畫出來，不可直接點
    expect(resolveTapCell(layout, cellOf(map.grid, 6, 3), 1, floor(1))).toBeNull();
    expect(resolveTapCell(layout, cellOf(map.grid, 6, 10), 0, floor(0))).toBeNull();

    // 整間一個模型的雙畫面店（1-4）：另一區看得到，直接走過去（問題 84）
    const l14 = levelById('1-4')!;
    const map14 = parseLevel(l14);
    const layout14 = createScreenLayout(l14, map14);
    const hall = cellOf(map14.grid, 12, 3);
    expect(resolveTapCell(layout14, hall, 0, shownRect(layout14, 0, false))).toBe(hall);
    const cook = cellOf(map14.grid, 2, 3);
    expect(resolveTapCell(layout14, cook, 1, shownRect(layout14, 1, false))).toBe(cook);

    // 3-6 點最近門墊並跨過去
    const l36 = levelById('3-6')!;
    const map36 = parseLevel(l36);
    const layout36 = createScreenLayout(l36, map36);
    const nearTop = nearestDoorMat(layout36, cellOf(map36.grid, 5, 1))!;
    expect([cellX(map36.grid, nearTop), cellY(map36.grid, nearTop)]).toEqual([11, 1]);
    const cross = crossViaNearestMat(layout36, cellOf(map36.grid, 5, 1), 0)!;
    expect([cellX(map36.grid, cross), cellY(map36.grid, cross)]).toEqual([12, 1]);
    expect(stepAcrossMat(layout36, nearTop, 1)).toBe(cellOf(map36.grid, 10, 1));
  });

  it('問題 58：門墊靠玩家這側的前一格也算點門，跨到對面；對面那格和普通地板不算', () => {
    // 1-6 上下兩區，樓梯門墊 (11,7)、(12,7)、(13,7)、(14,7)
    const l16 = levelById('1-6')!;
    const map = parseLevel(l16);
    const layout = createScreenLayout(l16, map);
    const floor = (screen: number) => shownRect(layout, screen, true);
    // 從 2F（0）點門墊前一格 (11,6) → 跨到 1F 第一格 (11,8)，不是只走到 (11,6)
    expect(resolveTapCell(layout, cellOf(map.grid, 11, 6), 0, floor(0))).toBe(cellOf(map.grid, 11, 8));
    // 從 1F（1）點門墊前一格 (11,8) → 跨回 2F 第一格 (11,6)
    expect(resolveTapCell(layout, cellOf(map.grid, 11, 8), 1, floor(1))).toBe(cellOf(map.grid, 11, 6));
    // 對面那一格不是自己這側的前一格，點不到
    expect(resolveTapCell(layout, cellOf(map.grid, 11, 8), 0, floor(0))).toBeNull();
    expect(resolveTapCell(layout, cellOf(map.grid, 11, 6), 1, floor(1))).toBeNull();
    // 不是門口前一格的普通地板照舊只走過去
    expect(resolveTapCell(layout, cellOf(map.grid, 2, 6), 0, floor(0))).toBe(cellOf(map.grid, 2, 6));
    expect(resolveTapCell(layout, cellOf(map.grid, 2, 8), 1, floor(1))).toBe(cellOf(map.grid, 2, 8));
    // 相鄰兩格樓梯 (12,7)、(13,7) 各自的前一格跨到各自對面
    expect(resolveTapCell(layout, cellOf(map.grid, 12, 6), 0, floor(0))).toBe(cellOf(map.grid, 12, 8));
    expect(resolveTapCell(layout, cellOf(map.grid, 13, 8), 1, floor(1))).toBe(cellOf(map.grid, 13, 6));

    // 3-6 左右兩區，門墊 (11,1)
    const l36 = levelById('3-6')!;
    const map36 = parseLevel(l36);
    const layout36 = createScreenLayout(l36, map36);
    const room = (screen: number) => shownRect(layout36, screen, true);
    expect(resolveTapCell(layout36, cellOf(map36.grid, 10, 1), 0, room(0))).toBe(cellOf(map36.grid, 12, 1));
    expect(resolveTapCell(layout36, cellOf(map36.grid, 12, 1), 1, room(1))).toBe(cellOf(map36.grid, 10, 1));
    expect(resolveTapCell(layout36, cellOf(map36.grid, 12, 6), 0, room(0))).toBe(cellOf(map36.grid, 12, 6));
    // 多畫的 3 格以外沒畫出來
    expect(resolveTapCell(layout36, cellOf(map36.grid, 16, 3), 0, room(0))).toBeNull();
    expect(resolveTapCell(layout36, cellOf(map36.grid, 9, 1), 0, room(0))).toBe(cellOf(map36.grid, 9, 1));
  });

  it('邊緣提示 offScreenAlerts：四種事件、同類合併、忽略共用排、自己被點名排最前', () => {
    const l45 = levelById('4-5')!;
    const map = parseLevel(l45);
    const layout = createScreenLayout(l45, map);
    const chairs = map.stations.filter((s) => s.kind === 'chair');
    const stoves = map.stations.filter((s) => s.kind === 'stove');
    const sharedCounter = map.byCell.get(cellOf(map.grid, 5, 7))!;

    const ent = new Map<string, Json>();
    // 1. 露台（screen 0）有 2 位等待點餐、1 位已點餐等上菜（不算新點餐，算有客人等，問題 53）
    setEnt<OrderWire>(ent, 'o1', {
      r: ['margherita'],
      got: 0,
      b: 0,
      d: 1000,
      n: 1000,
      at: chairs[0]!.id,
      ask: 1,
    });
    setEnt<OrderWire>(ent, 'o2', {
      r: ['margherita'],
      got: 0,
      b: 0,
      d: 1000,
      n: 1000,
      at: chairs[1]!.id,
      ask: 1,
    });
    setEnt<OrderWire>(ent, 'o3', { r: ['margherita'], got: 0, b: 0, d: 1000, n: 1000, at: chairs[2]!.id });
    // 2. 露台有 1 位客人正從門走進來
    setEnt<GuestWalkWire>(ent, 'w4', { id: 4, at: chairs[3]!.id, k0: 10, k1: 40 });
    // 3. 露台有指名結帳叫到我自己（seat = 0）
    setEnt<CallWire>(ent, 'n', { at: chairs[0]!.id, seat: 0, k: 10, g: 100, pay: 40, tip: 10 });
    // 4. 共用排（y=7）著火不算另一區
    setEnt<StationWire>(ent, sharedCounter.id, { fire: 1 });

    // 從廚房（1）看露台（0）：自己被點名排第一
    const fromKitchen = offScreenAlerts(layout, ent, 10, 0, 1);
    expect(fromKitchen.map((a) => [a.kind, a.count, a.urgent, a.edge])).toEqual([
      ['call', 1, true, 'top'],
      ['order', 2, false, 'top'],
      ['guest', 2, false, 'top'],
    ]);
    expect(fromKitchen[0]!.label).toBe('露台　結帳');
    expect(fromKitchen[1]!.label).toBe('露台　新點餐 ×2');

    // 廚房（1）有 1 爐快燒焦 + 1 爐著火；從露台（0）看過去應合併成 burn ×2
    const warnTick = cookTicks('bake') + RULES.warnTicks + 1;
    setEnt<StationWire>(ent, stoves[0]!.id, { fire: 1 });
    setEnt<StationWire>(ent, stoves[1]!.id, { cook: { p: 'dough', s: 1, k: 0 } });
    const fromHall = offScreenAlerts(layout, ent, warnTick, 0, 0);
    expect(fromHall).toEqual([
      {
        screen: 1,
        zone: '廚房',
        edge: 'bottom',
        kind: 'burn',
        count: 2,
        urgent: false,
        label: '廚房　快燒焦 ×2',
      },
    ]);

    // 3-6 櫃檯關：從左側備料區（0）看右側（1）的 stand 客人；新點餐只亮入座後 3 秒（60 ticks）
    const l36 = levelById('3-6')!;
    const layout36 = createScreenLayout(l36, parseLevel(l36));
    const ent36 = new Map<string, Json>();
    setEnt<OrderWire>(ent36, 'o1', { r: ['tray-egg'], got: 0, b: 0, d: 500, n: 500, stand: 2 });
    setEnt<GuestWalkWire>(ent36, 'w2', { id: 2, stand: 4, k0: 0, k1: 20 });
    expect(
      offScreenAlerts(layout36, ent36, COUNTER_NEW_ORDER_TICKS - 1, 0, 0).map((a) => [a.kind, a.edge]),
    ).toEqual([
      ['order', 'right'],
      ['guest', 'right'],
    ]);
    // 過了新點餐的 3 秒，站在窗口等取餐的人還是算有客人（問題 53）
    expect(
      offScreenAlerts(layout36, ent36, COUNTER_NEW_ORDER_TICKS, 0, 0).map((a) => [a.kind, a.count, a.edge]),
    ).toEqual([['guest', 2, 'right']]);
  });

  it('W30：雙畫面關卡（4-6、5-6）的大桌在另一區時，邊緣提示會顯示倒數與先收桌', () => {
    for (const id of ['4-6', '5-6']) {
      const lv = levelById(id)!;
      const layout = createScreenLayout(lv, parseLevel(lv));
      const party = lv.party![0]!;
      const ent = new Map<string, Json>();
      setEnt<PartyWire>(ent, 't0', { table: party.table, size: party.size, k0: 0, k1: 240, in: 0 });

      // 玩家在廚房（1），大桌在用餐區（0）：看到倒數提示
      const countdown = offScreenAlerts(layout, ent, 0, 0, 1);
      expect(countdown).toHaveLength(1);
      expect(countdown[0]!.kind).toBe('party');
      expect(countdown[0]!.urgent).toBe(false);
      expect(countdown[0]!.label).toContain(`${party.size} 位 12`);

      // 玩家和大桌在同一區（0）：不顯示邊緣提示
      expect(offScreenAlerts(layout, ent, 0, 0, 0)).toEqual([]);

      // 倒數完但桌子上有髒盤：顯示 urgent 先收桌
      setEnt<PartyWire>(ent, 't0', {
        table: party.table,
        size: party.size,
        k0: 0,
        k1: 240,
        in: 0,
        wait: 'clean',
      });
      const delayed = offScreenAlerts(layout, ent, 250, 0, 1);
      expect(delayed[0]!.kind).toBe('party');
      expect(delayed[0]!.urgent).toBe(true);
      expect(delayed[0]!.label).toContain('先收桌');

      // 倒數完但沒有髒盤（有人在坐或客人太多）：顯示非 urgent 等位中
      setEnt<PartyWire>(ent, 't0', {
        table: party.table,
        size: party.size,
        k0: 0,
        k1: 240,
        in: 0,
        wait: 'wait',
      });
      const waiting = offScreenAlerts(layout, ent, 250, 0, 1);
      expect(waiting[0]!.kind).toBe('party');
      expect(waiting[0]!.urgent).toBe(false);
      expect(waiting[0]!.label).toContain('等位中');

      // 放棄後 短暫顯示非 urgent 不來了
      setEnt<PartyWire>(ent, 't0', {
        table: party.table,
        size: party.size,
        k0: 0,
        k1: 240,
        in: 0,
        gone: 1,
      });
      const gone = offScreenAlerts(layout, ent, 250, 0, 1);
      expect(gone[0]!.kind).toBe('party');
      expect(gone[0]!.urgent).toBe(false);
      expect(gone[0]!.label).toContain('不來了');

      // 已經開始進門（in > 0）：不再顯示 party 提示
      setEnt<PartyWire>(ent, 't0', { table: party.table, size: party.size, k0: 0, k1: 240, in: 1 });
      expect(offScreenAlerts(layout, ent, 260, 0, 1)).toEqual([]);
    }
  });
  it('問題 53：另一區有客人等上菜、桌上髒盤、菜做好了，門邊都有指示；同一區不顯示', () => {
    const lv = levelById('4-5')!;
    const map = parseLevel(lv);
    const layout = createScreenLayout(lv, map);
    expect(layout.zones).toEqual(['露台', '廚房']);
    const chair = map.stations.find((s) => s.kind === 'chair' && s.y < 7)!;
    const stove = map.stations.find((s) => s.kind === 'stove' && s.y > 7)!;
    const ent = new Map<string, Json>();
    // 露台：一位已點餐等上菜、一張桌子有 2 個髒盤
    setEnt<OrderWire>(ent, 'o1', { r: ['margherita'], got: 0, b: 0, d: 1000, n: 1000, at: chair.id });
    setEnt<StationWire>(ent, chair.id, { d: 2 });
    // 廚房：烤箱裡的披薩做好了，還沒人拿
    setEnt<StationWire>(ent, stove.id, { cook: { p: 'dough', s: 1 } });

    // 人在廚房（1）：看得到露台的等餐客人和髒盤，看不到自己這一區做好的菜
    const fromKitchen = offScreenAlerts(layout, ent, 10, 0, 1);
    expect(fromKitchen.map((a) => [a.kind, a.count, a.edge, a.label])).toEqual([
      ['guest', 1, 'top', '露台　有客人'],
      ['clean', 2, 'top', '露台　收盤子 ×2'],
    ]);
    // 人在露台（0）：看得到廚房做好的菜
    expect(offScreenAlerts(layout, ent, 10, 0, 0).map((a) => [a.kind, a.edge, a.label])).toEqual([
      ['ready', 'bottom', '廚房　做好了'],
    ]);
    // 吃完（單送齊）就不再算等餐；髒盤收走、菜拿走，指示就消失
    setEnt<OrderWire>(ent, 'o1', { r: ['margherita'], got: 1, b: 0, d: 1000, n: 1000, at: chair.id });
    ent.delete(chair.id);
    ent.delete(stove.id);
    expect(offScreenAlerts(layout, ent, 10, 0, 1)).toEqual([]);
    expect(offScreenAlerts(layout, ent, 10, 0, 0)).toEqual([]);
  });
});
