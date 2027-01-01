/**
 * 冷藏櫃／飲料機的份數牌要標出是什麼食材，不能只有一個顏色圓點（問題 82）。
 * 補貨箱上不掛泡泡（問題 90、98），快賣完時才框起要搬的那一箱，補完框就消失。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { type Box, cover } from '../../../src/client/play/model/bubbles.ts';
import { cameraSafe } from '../../../src/client/play/model/hold.ts';
import { levelPics, stockPic } from '../../../src/client/play/model/pictures.ts';
import { boxesToFetch, lowStock } from '../../../src/client/play/model/restock.ts';
import { createScreenLayout } from '../../../src/client/play/model/screens.ts';
import { standsIn, wholeMap } from '../../../src/client/play/model/seats.ts';
import { fitScreen, project, SHOP_LEVELS, TOP, worldX, worldZ } from '../../../src/client/play/model/view.ts';
import { stockShape } from '../../../src/client/play/scene/fixtures.ts';
import { foodShape } from '../../../src/client/play/scene/food.ts';
import type { Kit } from '../../../src/client/play/scene/kit.ts';
import { type Icons, Overlay } from '../../../src/client/play/scene/overlay.ts';
import { rgb } from '../../../src/client/play/scene/shape.ts';
import type { Json } from '../../../src/shared/entities.ts';
import { LEVELS } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';

const safe = { top: 0, right: 0, bottom: 0, left: 0 };
const SIZES = [
  [667, 325],
  [844, 390],
] as const;
const stocked = LEVELS.filter((l) => l.stock);

/** 只記下畫了哪幾張小圖、哪些圓角框、哪些字、圍起來的框 */
function fakeCanvas() {
  const images: { id: string; x: number; y: number; w: number }[] = [];
  const frames: Box[] = [];
  const words: string[] = [];
  const texts: { text: string; x: number; y: number; w: number }[] = [];
  const outlines: { x: number; y: number }[] = [];
  let path: { x: number; y: number }[] = [];
  // 粗體數字大約是字級的 0.6 倍寬
  const widthOf = (text: string, font: unknown) =>
    text.length * Number.parseFloat(String(font).split(' ')[1]!) * 0.6;
  const context = new Proxy({} as Record<string, unknown>, {
    get: (own, key: string) => {
      if (key in own) return own[key];
      if (key === 'beginPath') {
        return () => {
          path = [];
        };
      }
      if (key === 'moveTo' || key === 'lineTo') return (x: number, y: number) => path.push({ x, y });
      if (key === 'closePath') {
        // 框的中心
        return () =>
          outlines.push({
            x: path.reduce((sum, p) => sum + p.x, 0) / path.length,
            y: path.reduce((sum, p) => sum + p.y, 0) / path.length,
          });
      }
      if (key === 'roundRect') {
        return (x: number, y: number, w: number, h: number) => frames.push({ x, y, w, h });
      }
      if (key === 'drawImage') {
        return (img: { _id: string }, x: number, y: number, w: number, h: number) =>
          images.push({ id: img._id, x: x + w / 2, y: y + h / 2, w });
      }
      if (key === 'fillText') {
        return (text: string, x: number, y: number) => {
          words.push(text);
          texts.push({ text, x, y, w: widthOf(text, own.font) });
        };
      }
      if (key === 'measureText') return (text: string) => ({ width: widthOf(text, own.font) });
      return () => {};
    },
    set: (own, key: string, value: unknown) => {
      own[key] = value;
      return true;
    },
  });
  const canvas = { width: 0, height: 0, getContext: () => context };
  return { canvas: canvas as unknown as HTMLCanvasElement, images, frames, words, texts, outlines };
}

/** 一個畫面範圍：畫一張只有補貨檯和存量的畫面；left 回傳那一樣還剩幾份（6 份滿） */
function draw(level: (typeof LEVELS)[number], width: number, height: number, left = (_pair: number) => 3) {
  const map = parseLevel(level);
  const u = Math.min(1.8, Math.max(0.9, Math.min(width / 667, height / 375)));
  const layout = createScreenLayout(level, map);
  const rects = layout.split ? layout.screens : [wholeMap(map)];
  return rects.map((rect) => {
    const { local, world } = fitScreen(
      width,
      height,
      u,
      cameraSafe(level, width, height, u, safe),
      [map.grid.w, map.grid.h],
      rect,
      standsIn(level, rect),
      SHOP_LEVELS.has(level.id),
    );
    const [ox, oy, rw, rh] = rect;
    const here = map.stations.filter(
      (s) => s.stock && s.x >= ox && s.x < ox + rw && s.y >= oy && s.y < oy + rh,
    );
    // 和實際遊戲一樣，另一個畫面的存量也在：補貨箱和它的機器可能不在同一區
    const entities = new Map<string, Json>(
      map.stations
        .filter((s) => s.stock)
        .map((s) => {
          const { item, pairIdx } = s.stock!;
          const wire =
            s.kind === 'supply'
              ? { pair: pairIdx }
              : { stk: { item, n: left(pairIdx), cap: 6, idx: pairIdx } };
          return [s.id, wire as unknown as Json];
        }),
    );
    const seen = fakeCanvas();
    const overlay = new Overlay(seen.canvas);
    overlay.icons = new Map(
      level.stock!.pairs.map((p) => [
        stockPic(p.item),
        {
          _id: stockPic(p.item),
          complete: true,
          naturalWidth: 32,
          naturalHeight: 32,
        } as unknown as HTMLImageElement,
      ]),
    ) as Icons;
    overlay.draw({
      dt: 1 / 60,
      tick: 1,
      view: world,
      localView: local,
      rect,
      level,
      map,
      entities,
      people: [],
      me: 0,
      waits: false,
      u,
      safe,
    });
    return { map, here, view: world, u, ...seen };
  });
}

describe('補貨檯和存量牌畫出是什麼食材（問題 82）', () => {
  beforeEach(() => {
    vi.stubGlobal('document', { documentElement: {} });
    vi.stubGlobal('window', { devicePixelRatio: 1 });
    vi.stubGlobal('getComputedStyle', () => ({ getPropertyValue: () => '#112233' }));
  });
  afterEach(() => vi.unstubAllGlobals());

  it('有補貨的關卡是 1-2～1-6', () => {
    expect(stocked.map((l) => l.id)).toEqual(['1-2', '1-3', '1-4', '1-5', '1-6']);
  });

  it.each(stocked.map((l) => [l.id, l] as const))('%s 每一種補貨食材的小圖開局前就拍好', (_id, level) => {
    const pics = levelPics(level, []);
    for (const pair of level.stock!.pairs) expect(pics).toContain(stockPic(pair.item));
  });

  describe.each(SIZES)('%i×%i', (width, height) => {
    it.each(stocked.map((l) => [l.id, l] as const))(
      '%s 每個存量牌都有自己那一樣的小圖，牌子彼此不重疊；補貨箱上沒有泡泡',
      (_id, level) => {
        for (const { here, images, words, frames, outlines, u } of draw(level, width, height)) {
          const machines = here.filter((s) => s.kind !== 'supply');
          expect(images.map((i) => i.id).sort()).toEqual(machines.map((s) => stockPic(s.stock!.item)).sort());
          expect(words.filter((w) => w === '3/6')).toHaveLength(machines.length);
          const tags = frames.filter((f) => f.h >= 18 * u);
          expect(tags).toHaveLength(machines.length);
          // 還有一半：不用補，什麼都不框
          expect(outlines).toEqual([]);
          // 兩塊份數牌完全不能碰在一起，不然後畫的那塊壓掉前一塊的數字
          expect(tags.flatMap((a, i) => tags.slice(i + 1).filter((b) => cover(a, b) > 0))).toEqual([]);
        }
      },
    );

    it.each(stocked.map((l) => [l.id, l] as const))('%s 牌子整個在畫面裡，份數不被小圖壓到', (_id, level) => {
      for (const { frames, images, texts, u } of draw(level, width, height)) {
        // 外框線寬 3，一半畫在框外
        const out = frames.filter(
          (f) => f.x < 1.5 || f.y < 1.5 || f.x + f.w > width - 1.5 || f.y + f.h > height - 1.5,
        );
        expect(out).toEqual([]);
        for (const t of texts.filter((t) => t.text === '3/6')) {
          // 同一塊牌子的小圖：同一列、在數字左邊最近的那張
          const pic = images
            .filter((i) => i.x < t.x && Math.abs(i.y - t.y) < 4)
            .sort((a, b) => b.x - a.x)[0]!;
          expect(t.x - t.w / 2 - (pic.x + pic.w / 2)).toBeGreaterThan(u);
        }
      }
    });

    it.each(stocked.map((l) => [l.id, l] as const))(
      '%s 哪一樣快賣完，就只框它的那一箱（問題 98）',
      (_id, level) => {
        for (const pair of level.stock!.pairs.keys()) {
          const seen = draw(level, width, height, (p) => (p === pair ? 2 : 6));
          for (const { map, here, view, frames, outlines, u } of seen) {
            const mine = here.filter((s) => s.kind === 'supply' && s.stock!.pairIdx === pair);
            expect(outlines).toHaveLength(mine.length);
            mine.forEach((s, k) => {
              const box = project(view, worldX(map.grid.w, s.x), TOP, worldZ(map.grid.h, s.y));
              expect(Math.hypot(outlines[k]!.x - box.x, outlines[k]!.y - box.y)).toBeLessThan(12 * u);
            });
            // 只有框，沒有另外掛泡泡
            expect(frames.filter((f) => f.h >= 18 * u)).toHaveLength(
              here.filter((s) => s.kind !== 'supply').length,
            );
          }
        }
      },
    );
  });

  // 問題 98：框是「要補貨」才出現，搬一箱回去就要消失
  it.each(stocked.map((l) => [l.id, l] as const))('%s 任何剩量搬一箱就不再框', (_id, level) => {
    const { perBox, cap, soloCap = cap } = level.stock!;
    for (const full of [cap, soloCap]) {
      expect(lowStock({ n: 0, cap: full })).toBe(true);
      expect(lowStock({ n: full, cap: full })).toBe(false);
      for (let n = 0; n <= full; n++)
        expect(lowStock({ n: Math.min(full, n + perBox), cap: full })).toBe(false);
    }
    expect(boxesToFetch(parseLevel(level), new Map())).toEqual([]);
  });

  it('盤裝的兩樣用只有食材的專用小圖，不是一個白盤子；冬瓜茶用那杯茶', () => {
    expect(['cucumber-salad', 'century-egg-tofu', 'winter-melon-tea'].map(stockPic)).toEqual([
      'stock:cucumber-salad',
      'stock:century-egg-tofu',
      'winter-melon-tea',
    ]);
    // 小黃瓜那張大部分是綠的
    const c = stockShape('cucumber-salad')!.c;
    let green = 0;
    for (let k = 0; k < c.length; k += 3) if (c[k + 1]! > c[k]! && c[k + 1]! > c[k + 2]!) green++;
    expect(green / (c.length / 3)).toBeGreaterThan(0.9);
  });

  it('皮蛋豆腐看得到皮蛋：切好的豆腐上有深色的切塊，不是一坨白', () => {
    const kit = { food: () => undefined } as unknown as Kit;
    const tofu = foodShape(kit, 'tofu+');
    const [r] = rgb('#4b3a30');
    let dark = 0;
    for (let k = 0; k < tofu.c.length; k += 3) if (Math.abs(tofu.c[k]! - r) < 1e-4) dark++;
    expect(dark).toBeGreaterThan(20);
  });
});
