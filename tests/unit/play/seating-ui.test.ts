import { describe, expect, it } from 'vitest';
import { GuestTracker } from '../../../src/client/play/model/guests.ts';
import { howTo, itemName } from '../../../src/client/play/model/hud.ts';
import { heldPic, levelPics, rawPic } from '../../../src/client/play/model/pictures.ts';
import { createScreenLayout, offScreenAlerts } from '../../../src/client/play/model/screens.ts';
import { hostGroupsOf, stockPairColor, tableSeatInfos } from '../../../src/client/play/model/seating.ts';
import type { Json } from '../../../src/shared/entities.ts';
import { cellOf } from '../../../src/shared/grid.ts';
import { levelById } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';
import { Game } from '../../../src/shared/sim/game.ts';
import type { HostGroupWire } from '../../../src/shared/sim/types.ts';

const level14 = levelById('1-4')!;

describe('新 1-4 畫面模型（候位、選桌高亮、跨區提示、碗與補貨箱）', () => {
  it('候位有人時，廚房畫面會收到候位提示', () => {
    const map = parseLevel(level14);
    const layout = createScreenLayout(level14, map);
    const entities = new Map<string, Json>();
    const group: HostGroupWire = { gid: 1, sz: 4, slot: 0, b: 0, d: 2000, n: 2000 };
    entities.set('h1', group as unknown as Json);
    const alerts = offScreenAlerts(layout, entities, 100, 0, 0);
    expect(alerts.some((a) => a.kind === 'host' && a.label.includes('候位'))).toBe(true);
    // 已在內用區（畫面 1）就不再顯示候位跨區提示
    const diningAlerts = offScreenAlerts(layout, entities, 100, 0, 1);
    expect(diningAlerts.some((a) => a.kind === 'host')).toBe(false);
  });

  it('選取候位客後：剛好坐滿 exact、大桌可坐 fit、髒桌 dirty、坐不下或有人坐 dim', () => {
    const game = new Game(level14, 2);
    game.addChef(0);
    const map = game.map;
    const entities = new Map<string, Json>(Object.entries(game.entities()));
    // 1-4 tables: 0=6P, 1=1P, 2=2P, 3=4P, 4=1P
    // 把 2 人桌 (tid=2) 設成髒桌、6 人桌 (tid=0) 設成有人坐
    const chair2 = map.stations.find((s) => s.kind === 'chair' && s.table === 2)!;
    const chair6 = map.stations.find((s) => s.kind === 'chair' && s.table === 0)!;
    entities.set(chair2.id, { d: 1, db: 0 } as unknown as Json);
    entities.set('o99', {
      r: ['dry-noodles'],
      got: 0,
      b: 0,
      d: 1000,
      n: 1000,
      at: chair6.id,
    } as unknown as Json);

    // 選 2 人組：2P 髒桌 → dirty；4P 空桌 → fit；6P 有人 → dim；1P 坐不下 → dim
    const for2 = tableSeatInfos(level14, map, entities, 2);
    expect(for2[0]!.highlight).toBe('dim');
    expect(for2[1]!.highlight).toBe('dim');
    expect(for2[2]!.highlight).toBe('dirty');
    expect(for2[3]!.highlight).toBe('fit');
    expect(for2[4]!.highlight).toBe('dim');

    // 選 4 人組：4P 空桌 → exact（更亮）；2P 髒桌但坐不下 → dim
    const for4 = tableSeatInfos(level14, map, entities, 4);
    expect(for4[2]!.highlight).toBe('dim');
    expect(for4[3]!.highlight).toBe('exact');
    expect(for4[0]!.highlight).toBe('dim');

    // 未選取時沒有高亮
    const none = tableSeatInfos(level14, map, entities, null);
    expect(none.every((t) => t.highlight === null)).toBe(true);
  });

  it('帶位走入動畫從候位格 H 出發，不瞬移到大門 E', () => {
    const map = parseLevel(level14);
    const tracker = new GuestTracker(level14, map);
    const hostPos = level14.seating!.host[1]!;
    const fromCell = cellOf(map.grid, hostPos[0], hostPos[1]);
    const chair = map.stations.find((s) => s.kind === 'chair' && s.table === 3)!;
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
});
