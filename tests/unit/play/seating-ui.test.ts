import { describe, expect, it } from 'vitest';
import { bubbleTailLength, cover } from '../../../src/client/play/model/bubbles.ts';
import { GuestTracker } from '../../../src/client/play/model/guests.ts';
import { howTo, itemName } from '../../../src/client/play/model/hud.ts';
import { heldPic, levelPics, rawPic } from '../../../src/client/play/model/pictures.ts';
import { createScreenLayout, offScreenAlerts } from '../../../src/client/play/model/screens.ts';
import {
  hitHostGroupBox,
  hostGroupsOf,
  layoutHostBadges,
  stockPairColor,
  tableSeatInfos,
} from '../../../src/client/play/model/seating.ts';
import { fitScreen, project, type View, worldX, worldZ } from '../../../src/client/play/model/view.ts';
import { type Icons, Overlay } from '../../../src/client/play/scene/overlay.ts';
import type { Json } from '../../../src/shared/entities.ts';
import { cellOf } from '../../../src/shared/grid.ts';
import { levelById } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';
import { Game } from '../../../src/shared/sim/game.ts';
import type { HostGroupWire, SeatedGroupWire } from '../../../src/shared/sim/types.ts';

const level14 = levelById('1-4')!;

describe('新 1-4 畫面模型（候位、選桌高亮、跨區提示、整桌客人、hitbox、短尾巴）', () => {
  it('候位有人時，廚房畫面會收到候位提示', () => {
    const map = parseLevel(level14);
    const layout = createScreenLayout(level14, map);
    const entities = new Map<string, Json>();
    const group: HostGroupWire = { gid: 1, sz: 4, slot: 0, b: 0, d: 2000, n: 2000 };
    entities.set('h1', group as unknown as Json);
    const alerts = offScreenAlerts(layout, entities, 100, 0, 0);
    expect(alerts.some((a) => a.kind === 'host' && a.label.includes('候位'))).toBe(true);
    const diningAlerts = offScreenAlerts(layout, entities, 100, 0, 1);
    expect(diningAlerts.some((a) => a.kind === 'host')).toBe(false);
  });

  it('選取候位客後（8 桌）：剛好坐滿 exact、大桌可坐 fit、髒桌 dirty、坐不下或有人坐 dim', () => {
    const game = new Game(level14, 2, 42);
    game.addChef(0);
    const map = game.map;
    const entities = new Map<string, Json>(Object.entries(game.entities()));
    // 1-4 tables: 0=6P, 1=4P, 2=4P, 3=2P, 4=2P, 5=2P, 6=1P, 7=1P
    // 把 tid=3 (2P) 設成髒桌、tid=0 (6P) 用 q<gid> 設成已入座（尚無訂單）
    const chair2 = map.stations.find((s) => s.kind === 'chair' && s.table === 3)!;
    const chairs6 = map.stations.filter((s) => s.kind === 'chair' && s.table === 0);
    entities.set(chair2.id, { d: 1, db: 0 } as unknown as Json);
    const sg: SeatedGroupWire = {
      gid: 99,
      tid: 0,
      sz: 6,
      chairs: chairs6.map((c) => c.id),
      ids: [1, 2, 3, 4, 5, 6],
    };
    entities.set('q99', sg as unknown as Json);

    // 選 2 人組：tid=0 有人 dim、tid=1/2 大桌 fit、tid=3 髒桌 dirty、tid=4/5 剛好 exact、tid=6/7 小桌 dim
    const for2 = tableSeatInfos(level14, map, entities, 2);
    expect(for2[0]!.highlight).toBe('dim');
    expect(for2[1]!.highlight).toBe('fit');
    expect(for2[2]!.highlight).toBe('fit');
    expect(for2[3]!.highlight).toBe('dirty');
    expect(for2[4]!.highlight).toBe('exact');
    expect(for2[5]!.highlight).toBe('exact');
    expect(for2[6]!.highlight).toBe('dim');
    expect(for2[7]!.highlight).toBe('dim');

    // 選 4 人組：tid=1/2 剛好 exact、tid=3 坐不下 dim
    const for4 = tableSeatInfos(level14, map, entities, 4);
    expect(for4[1]!.highlight).toBe('exact');
    expect(for4[2]!.highlight).toBe('exact');
    expect(for4[3]!.highlight).toBe('dim');
    expect(for4[0]!.highlight).toBe('dim');

    // 未選取時沒有高亮
    const none = tableSeatInfos(level14, map, entities, null);
    expect(none.every((t) => t.highlight === null)).toBe(true);
  });

  it('整桌只有一張訂單時，同桌所有客人都保持坐著不消失', () => {
    const map = parseLevel(level14);
    const tracker = new GuestTracker(level14, map);
    const chairs4 = map.stations
      .filter((s) => s.kind === 'chair' && s.table === 1)
      .sort((a, b) => a.cell - b.cell);
    const entities = new Map<string, Json>();
    const sg: SeatedGroupWire = {
      gid: 5,
      tid: 1,
      sz: 4,
      chairs: chairs4.map((c) => c.id),
      ids: [10, 11, 12, 13],
    };
    entities.set('q5', sg as unknown as Json);
    entities.set('o10', {
      r: ['wonton-soup', 'dry-noodles'],
      got: 0,
      b: 100,
      d: 2000,
      n: 2000,
      at: chairs4[0]!.id,
      gid: 5,
    } as unknown as Json);
    const poses = tracker.update(entities, 120);
    expect(poses.filter((p) => p.phase === 'seated')).toHaveLength(4);
    expect(new Set(poses.map((p) => p.at))).toEqual(new Set(chairs4.map((c) => c.id)));
  });

  it('4 組候位客人的點擊區互不重疊：點頭、身體、腳、牌子都選到自己那組', () => {
    const map = parseLevel(level14);
    const rect = level14.screens![1]!;
    for (const [w, h, u] of [
      [667, 325, 0.87],
      [844, 390, 1.04],
    ] as const) {
      const safe = { top: 0, right: 0, bottom: 0, left: 0 };
      const { world } = fitScreen(w, h, u, safe, [map.grid.w, map.grid.h], rect, [], false);
      const view: View = world;
      const entities = new Map<string, Json>();
      for (let slot = 0; slot < 4; slot++) {
        entities.set(`h${slot + 1}`, {
          gid: slot + 1,
          sz: slot === 3 ? 6 : slot + 1,
          slot,
          b: 0,
          d: 2000,
          n: 2000,
        } as unknown as Json);
      }
      const groups = hostGroupsOf(entities, level14, 100);
      const laid = layoutHostBadges(groups, view, map, u, safe, null);
      expect(laid).toHaveLength(4);

      // 兩兩點擊區和人數牌都不可重疊
      for (let i = 0; i < laid.length; i++) {
        for (let j = i + 1; j < laid.length; j++) {
          expect(cover(laid[i]!.hitBox, laid[j]!.hitBox), `${w}x${h} hit ${i} vs ${j}`).toBe(0);
          expect(cover(laid[i]!.badgeBox, laid[j]!.badgeBox), `${w}x${h} badge ${i} vs ${j}`).toBe(0);
        }
      }

      // 點每組的人數牌中心、身體中心都選到自己那組
      for (const item of laid) {
        const bc = {
          x: item.badgeBox.x + item.badgeBox.w / 2,
          y: item.badgeBox.y + item.badgeBox.h / 2,
        };
        expect(hitHostGroupBox(laid, bc), `${w}x${h} badge slot ${item.slot}`).toBe(item.gid);
        expect(hitHostGroupBox(laid, item.bodyCenter), `${w}x${h} body slot ${item.slot}`).toBe(item.gid);
        expect(hitHostGroupBox(laid, item.head), `${w}x${h} head slot ${item.slot}`).toBe(item.gid);
      }
      // 2.5D 遮擋：4 組同時排隊時，前排 slot 1 的頭蓋在 slot 0 的腳上，點該交疊點應選到前面看得到的 slot 1
      expect(
        hitHostGroupBox(laid, project(view, laid[0]!.worldX, 0.08, laid[0]!.worldZ)),
        `${w}x${h} occluded feet of slot 0 selects front slot 1`,
      ).toBe(laid[1]!.gid);
      expect(
        hitHostGroupBox(laid, project(view, laid[3]!.worldX, 0.08, laid[3]!.worldZ)),
        `${w}x${h} feet slot 3`,
      ).toBe(laid[3]!.gid);
      // 只有 slot 0 一組排隊（前面沒人遮擋）時，點腳也選得到 slot 0
      const alone = layoutHostBadges([groups[0]!], view, map, u, safe, null);
      expect(
        hitHostGroupBox(alone, project(view, alone[0]!.worldX, 0.08, alone[0]!.worldZ)),
        `${w}x${h} solo feet slot 0`,
      ).toBe(alone[0]!.gid);
    }
  });

  it('泡泡尾巴 14u 上限只套用在 1-4，不影響其他關', () => {
    const b = { x: 100, y: 100, w: 80, h: 32 };
    const farAbove = { x: 140, y: 180, chin: 200 };
    expect(bubbleTailLength('above', b, farAbove, 1, true)).toBeLessThanOrEqual(14);
    expect(bubbleTailLength('above', b, farAbove, 1, false)).toBeGreaterThan(14);
    const farRight = { x: 40, y: 110, chin: 130 };
    expect(bubbleTailLength('right', b, farRight, 1, true)).toBeLessThanOrEqual(14);
    expect(bubbleTailLength('right', b, farRight, 1, false)).toBeGreaterThan(14);
  });

  it('帶位走入動畫從候位格 H 出發，不瞬移到大門 E', () => {
    const map = parseLevel(level14);
    const tracker = new GuestTracker(level14, map);
    const hostPos = level14.seating!.host![1]!;
    const fromCell = cellOf(map.grid, hostPos[0], hostPos[1]);
    const chair = map.stations.find((s) => s.kind === 'chair' && s.table === 1)!;
    const entities = new Map<string, Json>();
    entities.set('w7', { id: 7, at: chair.id, k0: 100, k1: 200, from: fromCell } as unknown as Json);
    const poses = tracker.update(entities, 100);
    expect(poses).toHaveLength(1);
    expect(poses[0]!.x).toBeCloseTo(hostPos[0], 3);
    expect(poses[0]!.y).toBeCloseTo(hostPos[1], 3);
  });

  it('補貨配對顏色、候位資料讀取、碗與補貨箱名稱／小圖正確', () => {
    expect(stockPairColor('cucumber-salad', 0).fill).not.toBe(stockPairColor('winter-melon-tea', 1).fill);
    const entities = new Map<string, Json>();
    entities.set('h3', { gid: 3, sz: 2, slot: 0, b: 0, d: 2000, n: 2000 } as unknown as Json);
    const [g] = hostGroupsOf(entities, level14, 1000);
    expect(g?.left).toBeCloseTo(0.5, 4);
    expect(itemName({ t: 'plate', c: [], k: 'bowl' })).toBe('空碗');
    expect(itemName({ t: 'plate', c: [], n: 3, k: 'bowl' })).toBe('乾淨碗 ×3');
    expect(itemName({ t: 'plate', c: [], d: 2, db: 2 })).toBe('用過的碗');
    expect(itemName({ t: 'food', p: 'box:cucumber-salad' })).toBe('涼拌小黃瓜補貨箱');
    expect(heldPic({ t: 'food', p: 'box:winter-melon-tea' }, level14)).toBe(rawPic('box:winter-melon-tea'));
    expect(heldPic({ t: 'plate', c: [], d: 1, db: 1 }, level14)).toBe('dirty:bowl');
    expect(levelPics(level14, [])).toContain(rawPic('box:cucumber-salad'));
    expect(levelPics(level14, [])).toContain(rawPic('box:winter-melon-tea'));
    expect(howTo(level14).join('')).toContain('帶位');
  });

  it('存量牌（冬瓜茶／冷藏櫃）永遠畫在廚師手持物泡泡與名牌上面', () => {
    const map = parseLevel(level14);
    const rect = level14.screens![1]!;
    const [w, h, u] = [667, 325, 0.87];
    const safe = { top: 0, right: 0, bottom: 0, left: 0 };
    const { world, local } = fitScreen(w, h, u, safe, [map.grid.w, map.grid.h], rect, [], false);
    const dispenser = map.byCell.get(cellOf(map.grid, 14, 0))!;
    const events: string[] = [];
    const state = { globalAlpha: 1, fillStyle: '', font: '', strokeStyle: '', lineWidth: 1 };
    const ctx = new Proxy(state as Record<string, unknown>, {
      get: (own, key: string) => {
        if (key in own) return own[key];
        if (key === 'fillText') return (text: string) => events.push(`text:${text}`);
        if (key === 'drawImage') return (img: { _id?: string }) => events.push(`img:${img?._id ?? ''}`);
        if (key === 'measureText') return (text: string) => ({ width: text.length * 10 });
        return () => {};
      },
      set: (own, key: string, value: unknown) => {
        own[key] = value;
        return true;
      },
    });
    const canvas = { width: 0, height: 0, getContext: () => ctx } as unknown as HTMLCanvasElement;
    const prevDoc = globalThis.document;
    const prevWin = globalThis.window;
    globalThis.document = {
      documentElement: {},
      fonts: { addEventListener: () => {} },
    } as unknown as Document;
    globalThis.window = { devicePixelRatio: 1 } as unknown as Window & typeof globalThis;
    const prevStyle = globalThis.getComputedStyle;
    globalThis.getComputedStyle = (() => ({
      getPropertyValue: (name: string) =>
        name === '--font' ? 'sans-serif' : name === '--scallion' ? '#2d8a4e' : '#333333',
    })) as unknown as typeof getComputedStyle;
    try {
      const overlay = new Overlay(canvas);
      const icons: Icons = new Map([
        [
          'winter-melon-tea',
          {
            _id: 'winter-melon-tea',
            complete: true,
            naturalWidth: 32,
            naturalHeight: 32,
          } as unknown as HTMLImageElement,
        ],
      ]);
      overlay.icons = icons;
      const entities = new Map<string, Json>();
      entities.set(dispenser.id, {
        stk: { item: 'winter-melon-tea', n: 0, cap: 3, idx: 1 },
      } as unknown as Json);
      overlay.draw({
        dt: 0.016,
        tick: 100,
        view: world,
        localView: local,
        level: level14,
        map,
        entities,
        people: [
          {
            seat: 0,
            name: '測試',
            x: worldX(map.grid.w, 14),
            z: worldZ(map.grid.h, 1),
            on: true,
            holds: 'winter-melon-tea',
          },
        ],
        me: 0,
        waits: false,
        u,
        safe,
        rect,
      });
      const stockIdx = events.indexOf('text:0/3');
      const heldImgIdx = events.indexOf('img:winter-melon-tea');
      const tagIdx = events.indexOf('text:測試');
      expect(stockIdx).toBeGreaterThan(-1);
      expect(heldImgIdx).toBeGreaterThan(-1);
      expect(tagIdx).toBeGreaterThan(-1);
      expect(stockIdx).toBeGreaterThan(heldImgIdx);
      expect(stockIdx).toBeGreaterThan(tagIdx);
    } finally {
      globalThis.document = prevDoc;
      globalThis.window = prevWin;
      globalThis.getComputedStyle = prevStyle;
    }
  });
});
