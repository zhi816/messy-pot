import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { type Box, cover } from '../../../src/client/play/model/bubbles.ts';
import { cameraSafe } from '../../../src/client/play/model/hold.ts';
import { EMOTES, menuOf } from '../../../src/client/play/model/hud.ts';
import { createScreenLayout, isCellInScreen } from '../../../src/client/play/model/screens.ts';
import { standsIn, wholeMap } from '../../../src/client/play/model/seats.ts';
import { fitScreen, SHOP_LEVELS, worldX, worldZ } from '../../../src/client/play/model/view.ts';
import { type Icons, Overlay, type Person } from '../../../src/client/play/scene/overlay.ts';
import type { Json } from '../../../src/shared/entities.ts';
import { LEVELS, levelById } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';
import { isSoon } from '../../../src/shared/levels/release.ts';
import { Terrain } from '../../../src/shared/levels/terrain.ts';

/** 真的 Overlay 畫在假畫布上：算法各自有測試，這裡看畫面那一層有沒有照著畫 */
const safe = { top: 0, right: 0, bottom: 0, left: 0 };
const SIZES = [
  [667, 325],
  [844, 390],
] as const;

function fakeCanvas() {
  const images: string[] = [];
  const texts: { text: string; box: Box }[] = [];
  const size = (font: unknown) => Number(/([\d.]+)px/.exec(String(font))?.[1] ?? 10);
  const context = new Proxy({} as Record<string, unknown>, {
    get: (own, key: string) => {
      if (key in own) return own[key];
      if (key === 'drawImage') return (img: { _id: string }) => images.push(img._id);
      if (key === 'measureText') return (text: string) => ({ width: [...text].length * size(own.font) });
      if (key === 'fillText')
        return (text: string, x: number, y: number) => {
          const h = size(own.font);
          const w = [...text].length * h;
          texts.push({ text, box: { x: x - w / 2, y: y - h / 2, w, h } });
        };
      return () => {};
    },
    set: (own, key: string, value: unknown) => {
      own[key] = value;
      return true;
    },
  });
  const canvas = { width: 0, height: 0, getContext: () => context };
  return { canvas: canvas as unknown as HTMLCanvasElement, images, texts };
}

/** zone 有給就照遊戲實際的那一個分區畫面；沒給是整張地圖 */
function stage(id: string, width: number, height: number, zone?: number) {
  const level = levelById(id)!;
  const map = parseLevel(level);
  const u = Math.min(1.8, Math.max(0.9, Math.min(width / 667, height / 375)));
  const layout = createScreenLayout(level, new Terrain(level).map);
  const rect = zone === undefined ? wholeMap(map) : layout.screens[zone]!;
  const { local, world } = fitScreen(
    width,
    height,
    u,
    cameraSafe(level, width, height, u, safe),
    [map.grid.w, map.grid.h],
    rect,
    standsIn(level, rect),
    SHOP_LEVELS.has(id),
  );
  const seen = fakeCanvas();
  const overlay = new Overlay(seen.canvas);
  const draw = (entities: Map<string, Json>, people: Person[]) =>
    overlay.draw({
      dt: 1 / 60,
      tick: 1,
      view: world,
      localView: local,
      rect,
      level,
      map,
      entities,
      people,
      me: 0,
      waits: false,
      u,
      safe,
    });
  return { level, map, layout, overlay, draw, ...seen };
}

beforeEach(() => {
  vi.stubGlobal('document', { documentElement: {} });
  vi.stubGlobal('window', { devicePixelRatio: 1 });
  vi.stubGlobal('getComputedStyle', () => ({ getPropertyValue: () => '#112233' }));
});
afterEach(() => vi.unstubAllGlobals());

describe('空的自助餐檯看得出要放哪道菜（問題 19）', () => {
  // 接線對不對一關就看得出來；挑菜最多的 5-6
  it('5-6：每一檯空著時，牌子上畫著那道菜的小圖', () => {
    const [w, h] = SIZES[0];
    const k = stage('5-6', w, h);
    const menu = menuOf(k.level);
    const counters = k.map.stations.filter((s) => s.kind === 'buffet');
    expect(counters.length).toBeGreaterThan(0);
    k.overlay.icons = new Map(
      menu.map((dish) => [
        dish,
        { _id: dish, complete: true, naturalWidth: 32, naturalHeight: 32 } as unknown as HTMLImageElement,
      ]),
    ) as Icons;
    const entities = new Map<string, Json>(
      counters.map((s, i) => [
        s.id,
        { buf: { stock: 0, cap: 5, dish: menu[i % menu.length] } } as unknown as Json,
      ]),
    );
    k.draw(entities, []);
    expect(k.images.sort()).toEqual(counters.map((_, i) => menu[i % menu.length]!).sort());
  });
});

/**
 * 已知蓋得到的畫面（ISSUES.md 問題 94）：值是目前最多蓋掉一個名牌的幾成。
 * 不能比這更糟；改善到 0 就把那一列拿掉。
 */
const KNOWN_COVER: Readonly<Record<string, number>> = {
  // 問題 108 打開後排之後，四個人擠在最後一排才遇得到
  '1-4 667': 0.26,
  '2-3 667': 0.16,
  '4-6 667': 0.03,
  '1-5 667': 0.16,
  '1-6 667': 0.16,
  '2-5 667': 0.52,
  '2-5 844': 0.17,
};

describe('喊話的泡泡不蓋住名字（問題 8）：畫面實際接起來、兩種尺寸', () => {
  const names = ['測試一號', '測試二號', '測試三號', '測試四號'];
  // 這幾關的喊話位置 tags.test.ts 已經量過，這裡不重量
  const measured = ['4-1', '4-2', '4-3', '5-1', '5-2'];
  const cases = LEVELS.filter((l) => !isSoon(l.id) && !measured.includes(l.id)).flatMap((l) =>
    SIZES.map(([w, h]) => [l.id, w, h] as const),
  );

  it.each(cases)('%s %i×%i：四個人擠在一起一起喊', (id, w, h) => {
    const allowed = KNOWN_COVER[`${id} ${w}`] ?? 0;
    const bad: string[] = [];
    let checked = 0;
    for (let zone = 0; zone < stage(id, w, h, 0).layout.screens.length; zone++) {
      const probe = stage(id, w, h, zone);
      const { grid } = probe.map;
      const floor: [number, number][] = [];
      for (let y = 0; y < grid.h; y++)
        for (let x = 0; x < grid.w; x++) {
          const cell = y * grid.w + x;
          if (grid.walk[cell] === 1 && isCellInScreen(probe.layout, zone, cell)) floor.push([x, y]);
        }
      // 每個可站格當中心，挑附近四格站人
      for (const [cx, cy] of floor) {
        const near = floor.filter(([x, y]) => Math.abs(x - cx) <= 1 && Math.abs(y - cy) <= 1).slice(0, 4);
        if (near.length < 4) continue;
        const k = stage(id, w, h, zone);
        for (let seat = 0; seat < 4; seat++) k.overlay.emote(seat, 1);
        k.draw(
          new Map(),
          near.map(([x, y], seat) => ({
            seat,
            name: names[seat]!,
            x: worldX(grid.w, x),
            z: worldZ(grid.h, y),
            on: true,
          })),
        );
        const tags = k.texts.filter((t) => names.includes(t.text));
        const shouts = k.texts.filter((t) => t.text.includes(EMOTES[1]!.text));
        expect(tags.length).toBe(4);
        expect(shouts.length).toBe(4);
        checked++;
        for (const s of shouts)
          for (const t of tags)
            if (cover(s.box, t.box) > allowed * t.box.w * t.box.h)
              bad.push(`${cx},${cy} 「${s.text}」蓋到 ${t.text}`);
      }
    }
    expect(checked).toBeGreaterThan(5);
    expect(bad.slice(0, 5)).toEqual([]);
  });
});
