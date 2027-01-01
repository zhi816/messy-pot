import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { type Box, cover } from '../../../src/client/play/model/bubbles.ts';
import { tableSeatInfos } from '../../../src/client/play/model/seating.ts';
import { TAG_H } from '../../../src/client/play/model/tags.ts';
import { fitScreen, worldX, worldZ } from '../../../src/client/play/model/view.ts';
import { People } from '../../../src/client/play/scene/overlay/people.ts';
import { Overlay } from '../../../src/client/play/scene/overlay.ts';
import type { Json } from '../../../src/shared/entities.ts';
import { cellOf } from '../../../src/shared/grid.ts';
import { LEVELS, levelById } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';
import { besideTable } from '../../../src/shared/sim/escort.ts';
import type { HostGroupWire } from '../../../src/shared/sim/types.ts';

const level = levelById('1-4')!;
const map = parseLevel(level);
const { w, h } = map.grid;
const safe = { top: 0, right: 0, bottom: 0, left: 0 };

/** 什麼都不畫的畫布：只要排版算得出來 */
const canvas = () => {
  const context = new Proxy({} as Record<string, unknown>, {
    get: (own, key: string) => {
      if (key in own) return own[key];
      if (key === 'measureText') return (text: string) => ({ width: text.length * 10 });
      return () => {};
    },
    set: (own, key: string, value: unknown) => {
      own[key] = value;
      return true;
    },
  });
  return { width: 0, height: 0, getContext: () => context } as unknown as HTMLCanvasElement;
};

const free = (x: number, y: number): boolean =>
  x >= 0 && y >= 0 && x < w && y < h && !map.byCell.has(cellOf(map.grid, x, y));

describe('帶位提示和隊友名牌（問題 85）', () => {
  beforeEach(() => {
    vi.stubGlobal('document', { documentElement: {}, fonts: { addEventListener: () => {} } });
    vi.stubGlobal('window', { devicePixelRatio: 1 });
    vi.stubGlobal('getComputedStyle', () => ({ getPropertyValue: () => '#333333' }));
  });
  afterEach(() => {
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
  });

  for (const [vw, vh] of [
    [667, 325],
    [844, 390],
  ] as const) {
    it(`${vw}×${vh}：隊友站在桌子周圍任何一格，名牌都不蓋到「帶到這裡」`, () => {
      const u = vh / 375;
      const tags: Box[] = [];
      vi.spyOn(People.prototype as unknown as { tag: (...a: unknown[]) => void }, 'tag').mockImplementation(
        (x, y, _label, wide) => {
          tags.push({
            x: (x as number) - (wide as number) / 2,
            y: y as number,
            w: wide as number,
            h: TAG_H * u,
          });
        },
      );
      const covered: string[] = [];
      let prompts = 0;
      for (const rect of level.screens!) {
        const { world, local } = fitScreen(vw, vh, u, safe, [w, h], rect, [], false);
        for (const { tid, def } of tableSeatInfos(level, map, new Map(), 2)) {
          const [tx, ty] = def.at;
          const [tw, th] = def.size;
          if (tx < rect[0] || tx >= rect[0] + rect[2] || ty < rect[1] || ty >= rect[1] + rect[3]) continue;
          const around: [number, number][] = [];
          for (let x = tx - 2; x <= tx + tw + 1; x++)
            for (let y = ty - 2; y <= ty + th + 1; y++) if (free(x, y)) around.push([x, y]);
          const host = around.find(([x, y]) => besideTable(map, x, y, tid));
          if (!host) continue;
          const group: HostGroupWire = { gid: 1, sz: 2, slot: 0, b: 0, d: 2000, n: 2000, by: 0, tr: [] };
          const entities = new Map<string, Json>([['h1', group as unknown as Json]]);
          const person = (seat: number, [x, y]: [number, number]) => ({
            seat,
            name: seat === 0 ? '測試' : '測試二',
            x: worldX(w, x),
            z: worldZ(h, y),
            on: true,
          });
          for (const mate of around) {
            tags.length = 0;
            const overlay = new Overlay(canvas());
            overlay.draw({
              dt: 0.016,
              tick: 100,
              view: world,
              localView: local,
              level,
              map,
              entities,
              people: [person(0, host), person(1, mate)],
              chefs: [
                { seat: 0, x: host[0], y: host[1] },
                { seat: 1, x: mate[0], y: mate[1] },
              ],
              me: 0,
              waits: false,
              u,
              safe,
              rect,
            });
            const shown = (overlay as unknown as { seatPrompts: { tid: number; box: Box }[] }).seatPrompts;
            prompts += shown.length;
            for (const prompt of shown)
              for (const tag of tags)
                if (cover(prompt.box, tag) > 0) covered.push(`桌 ${prompt.tid}，隊友在 ${mate}`);
          }
        }
      }
      expect(prompts).toBeGreaterThan(0);
      expect(covered).toEqual([]);
    });
  }
});

describe('桌上不標座位數（問題 92）', () => {
  beforeEach(() => {
    vi.stubGlobal('document', { documentElement: {}, fonts: { addEventListener: () => {} } });
    vi.stubGlobal('window', { devicePixelRatio: 1 });
    vi.stubGlobal('getComputedStyle', () => ({ getPropertyValue: () => '#333333' }));
  });
  afterEach(() => vi.unstubAllGlobals());

  it('空桌的店面畫出來，沒有任何只有數字的牌子', () => {
    const seating = LEVELS.filter((l) => l.seating?.mode === 'player');
    expect(seating.length).toBeGreaterThan(0);
    const numbers: string[] = [];
    for (const level of seating) {
      const map = parseLevel(level);
      for (const rect of level.screens ?? [[0, 0, map.grid.w, map.grid.h] as const]) {
        const words: string[] = [];
        const seen = canvas();
        const context = seen.getContext('2d') as unknown as Record<string, unknown>;
        context.fillText = (text: string) => words.push(text);
        const { world, local } = fitScreen(844, 390, 1.04, safe, [map.grid.w, map.grid.h], rect, [], false);
        new Overlay(seen).draw({
          dt: 0.016,
          tick: 100,
          view: world,
          localView: local,
          level,
          map,
          entities: new Map(),
          people: [],
          me: 0,
          waits: false,
          u: 1.04,
          safe,
          rect,
        });
        numbers.push(...words.filter((t) => /^\d+$/.test(t)).map((t) => `${level.id} ${t}`));
      }
    }
    expect(numbers).toEqual([]);
  });
});
