import { describe, expect, it } from 'vitest';
import {
  GuestTracker,
  guestPoseOnPath,
  nudgeGuestsFromChefs,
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
import type { CallWire, GuestWalkWire, OrderWire, StationWire } from '../../../src/shared/sim/types.ts';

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

  it('暫停時 tick 不變，進門中客人完全停住；開場倒數從門走進來並於 1 坐好', () => {
    const lv = levelById('1-3')!;
    const map = parseLevel(lv);
    const chair = map.stations.find((s) => s.kind === 'chair')!;
    const path = guestPathToChair(map, chair);
    const walkTicks = guestWalkTicksForDistance(pathDistance(path));
    const tracker = new GuestTracker(lv, map);

    // 開場倒數：tick=0，countdownProgress=0 在門口，0.5 在路上，1 坐好
    const openEnt = new Map<string, Json>();
    setEnt<OrderWire>(openEnt, 'o0', { r: ['plain-noodles'], got: 0, b: 0, d: null, n: 600, at: chair.id });
    const atDoor = tracker.update(openEnt, 0, { countdownProgress: 0 })[0]!;
    expect(atDoor.phase).toBe('entering');
    expect(atDoor.x).toBeCloseTo(path[0]![0], 5);
    expect(atDoor.y).toBeCloseTo(path[0]![1], 5);
    const seated = tracker.update(openEnt, 0, { countdownProgress: 1 })[0]!;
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
});
