import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cameraSafe } from '../../../src/client/play/model/hold.ts';
import { standsIn, wholeMap } from '../../../src/client/play/model/seats.ts';
import { fitScreen, SHOP_LEVELS } from '../../../src/client/play/model/view.ts';
import { Overlay } from '../../../src/client/play/scene/overlay.ts';
import type { Json } from '../../../src/shared/entities.ts';
import { LEVELS } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';
import { RELEASE } from '../../../src/shared/levels/release.ts';
import type { LevelDef } from '../../../src/shared/levels/types.ts';

/** 「客人叫你收錢」那一條要跟著叫人結帳的客人出現和收掉（問題 65） */
const TEXT = '客人叫你收錢';
const OPEN = LEVELS.filter((l) => !RELEASE.soon.includes(l.id));
const ME = 0;
const safe = { top: 0, right: 0, bottom: 0, left: 0 };

/** 假的畫布：什麼都收，只記住寫了哪些字 */
function fakeCanvas(): { canvas: HTMLCanvasElement; words: string[] } {
  const words: string[] = [];
  const context = new Proxy({} as Record<string, unknown>, {
    get: (own, key: string) => {
      if (key in own) return own[key];
      if (key === 'fillText') return (text: string) => words.push(text);
      if (key === 'measureText') return (text: string) => ({ width: text.length * 10 });
      return () => {};
    },
  });
  const canvas = { width: 0, height: 0, getContext: () => context };
  return { canvas: canvas as unknown as HTMLCanvasElement, words };
}

/** 一個畫格一個畫格畫，回傳那一格有沒有出現提示條 */
function screen(level: LevelDef, w: number, h: number): (seat?: number | null) => boolean {
  const map = parseLevel(level);
  const u = Math.min(1.8, Math.max(0.9, Math.min(w / 667, h / 375)));
  const rect = wholeMap(map);
  const { local, world } = fitScreen(
    w,
    h,
    u,
    cameraSafe(level, w, h, u, safe),
    [map.grid.w, map.grid.h],
    rect,
    standsIn(level, rect),
    SHOP_LEVELS.has(level.id),
  );
  const { canvas, words } = fakeCanvas();
  const overlay = new Overlay(canvas);
  const at = map.stations.find((s) => s.kind === 'table')?.id ?? '';
  let tick = 1000;
  return (seat) => {
    words.length = 0;
    tick += 1;
    const entities = new Map<string, Json>();
    if (seat !== undefined) entities.set('n', { at, seat, k: 1000, g: 200, pay: 30, tip: 5 } as Json);
    overlay.draw({
      dt: 1 / 60,
      tick,
      view: world,
      localView: local,
      rect,
      level,
      map,
      entities,
      people: [
        { seat: ME, name: '測試A', x: 0, z: 0, on: true },
        { seat: 1, name: '測試B', x: 1, z: 0, on: true },
      ],
      me: ME,
      waits: false,
      u,
      safe,
    });
    return words.includes(TEXT);
  };
}

describe('「客人叫你收錢」收完就要消失（問題 65）', () => {
  beforeEach(() => {
    vi.stubGlobal('document', { documentElement: {} });
    vi.stubGlobal('window', { devicePixelRatio: 2 });
    vi.stubGlobal('getComputedStyle', () => ({ getPropertyValue: () => '#112233' }));
  });
  afterEach(() => vi.unstubAllGlobals());

  describe.each(OPEN.map((l) => [l.id, l] as const))('%s', (_, level) => {
    it.each([
      [667, 325],
      [844, 390],
    ] as const)('%i×%i', (w, h) => {
      const shows = screen(level, w, h);
      expect(shows(), '還沒有人叫').toBe(false);
      expect(shows(ME), '叫到自己').toBe(true);
      expect(shows(ME), '還沒收').toBe(true);
      expect(shows(), '收完錢').toBe(false);
      expect(shows(), '收完錢之後').toBe(false);
      expect(shows(ME), '下一位又叫到自己').toBe(true);
      expect(shows(1), '換成叫別人').toBe(false);
      expect(shows(ME), '再叫到自己').toBe(true);
      expect(shows(null), '等太久，誰都可以收').toBe(false);
    });
  });
});
