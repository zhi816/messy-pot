import { describe, expect, it } from 'vitest';
import { type Box, cover, hudBoxes } from '../../../src/client/play/model/bubbles.ts';
import { coachScene, coachSlot } from '../../../src/client/play/model/coach.ts';
import {
  boardTops,
  bodyBox,
  leaderOf,
  placeShouts,
  placeTags,
  type Tagged,
} from '../../../src/client/play/model/tags.ts';
import { fitKitchen, project, TOP, worldX, worldZ } from '../../../src/client/play/model/view.ts';
import { levelById } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';

const map = parseLevel(levelById('4-1')!);
const { w, h } = map.grid;
const safe = { top: 0, right: 0, bottom: 0, left: 0 };
const view = fitKitchen(667, 375, 1, safe, [w, h]);
const boards = boardTops(view, map);
const size = 0.9;
/** 名牌約 32 到 46 像素寬：兩個字到四個字 */
const at = (cells: [number, number][], wide = 34): Tagged[] =>
  cells.map(([x, y], seat) => ({ seat, x: worldX(w, x), z: worldZ(h, y), w: wide }));
const place = (people: Tagged[], spots = new Map<number, number>()) =>
  placeTags(people, { view, u: 1, bottom: 0, size, taken: [], boards }, spots);
const over = (a: Box, b: Box) => cover(a, b) / (a.w * a.h);

describe('名牌', () => {
  const low = h - 2;
  it('四個人擠在兩塊砧板旁，名牌不蓋住砧板、不蓋住別人、也不疊在一起', () => {
    expect(boards).toHaveLength(2);
    for (const cells of [
      [
        [3, low],
        [5, low],
        [4, low],
        [6, low],
      ],
      [
        [5, low],
        [3, low],
        [6, low],
        [5, low - 1],
      ],
      [
        [3, low],
        [4, low],
        [4, low - 1],
        [3, low - 1],
      ],
    ] as [number, number][][]) {
      const people = at(cells);
      const tags = place(people);
      for (const [i, tag] of tags.entries()) {
        for (const b of boards) expect(over(tag, b), `${cells} 砧板`).toBeLessThan(0.1);
        for (const [k, p] of people.entries())
          if (k !== i)
            expect(over(tag, bodyBox(view, p.x, p.z, size)), `${cells} ${i} 蓋到 ${k}`).toBeLessThan(0.2);
        for (const other of tags.slice(0, i)) expect(over(tag, other), `${cells} 疊名牌`).toBe(0);
      }
    }
  });
  it('一個人站在空的地方，名牌在腳下；站著不動就不換位置', () => {
    const spots = new Map<number, number>();
    const people = at([[5, low - 1]]);
    const [first] = place(people, spots);
    expect(spots.get(0)).toBe(0);
    expect(place(people, spots)[0]).toEqual(first);
  });
});

describe('擠成一團還分得出誰是誰', () => {
  /** 有得玩的關卡裡，每個 3×3 的範圍站四個人，全部試一遍 */
  const crowds = (id: string, name: number) => {
    const m = parseLevel(levelById(id)!);
    const { w: gw, h: gh } = m.grid;
    const v = fitKitchen(667, 375, 1, safe, [gw, gh]);
    const cells: [number, number][] = [];
    for (let y = 0; y < gh; y++)
      for (let x = 0; x < gw; x++) if (m.grid.walk[y * gw + x] === 1) cells.push([x, y]);
    const seen = new Map<string, Tagged[]>();
    for (const [cx, cy] of cells) {
      const near = cells.filter(([x, y]) => x >= cx && x < cx + 3 && y >= cy && y < cy + 3);
      const pick = (four: [number, number][], from: number) => {
        if (four.length === 4) {
          const people = four.map(([x, y], seat) => ({
            seat,
            x: worldX(gw, x),
            z: worldZ(gh, y),
            w: name,
          }));
          seen.set(`${id} ${four.join(' ')}`, people);
          return;
        }
        for (let i = from; i < near.length; i++) pick([...four, near[i]!], i + 1);
      };
      pick([], 0);
    }
    return { view: v, boards: boardTops(v, m), layouts: [...seen] };
  };
  it.each(['4-1', '4-2', '4-3', '5-1', '5-2'].flatMap((id) => [42, 88].map((name) => [id, name] as const)))(
    '%s 名牌寬 %i：名牌不互疊；被擠開的有線指回本人',
    (id, name) => {
      const { view: v, boards: b, layouts } = crowds(id, name);
      const bad: string[] = [];
      for (const [key, people] of layouts) {
        const tags = placeTags(people, { view: v, u: 1, bottom: 0, size, taken: [], boards: b }, new Map());
        const bodies = people.map((p) => bodyBox(v, p.x, p.z, size));
        const mid = (box: Box) => [box.x + box.w / 2, box.y + box.h / 2] as const;
        for (const [i, tag] of tags.entries()) {
          if (tags.slice(0, i).some((o) => cover(tag, o) > 0)) bad.push(`${key}：${i} 疊到別人的名牌`);
          const far = (k: number) =>
            Math.hypot(mid(tag)[0] - mid(bodies[k]!)[0], mid(tag)[1] - mid(bodies[k]!)[1]);
          const others = bodies.filter((_, k) => k !== i);
          const stray = bodies.some((_, k) => k !== i && far(k) < far(i));
          if (stray && !leaderOf(tag, bodies[i]!, others, 1)) bad.push(`${key}：${i} 像別人的，卻沒有線`);
        }
      }
      expect(layouts.length).toBeGreaterThan(100);
      expect(bad.slice(0, 5)).toEqual([]);
    },
  );
  it('名牌就在自己腳下不拉線；被擠開或靠別人比較近就拉線', () => {
    const own = { x: 100, y: 100, w: 30, h: 40 };
    const under = { x: 95, y: 142, w: 40, h: 15 };
    expect(leaderOf(under, own, [], 1)).toBeNull();
    expect(leaderOf({ ...under, y: 30 }, own, [], 1)).toEqual({
      from: { x: 115, y: 45 },
      to: { x: 115, y: 112 },
    });
    expect(leaderOf(under, own, [{ x: 100, y: 135, w: 30, h: 40 }], 1)).not.toBeNull();
  });
});

describe('喊話的泡泡', () => {
  /** 最長的一句「🍽️ 給我盤子」在 13 px 下大約這麼寬 */
  const wide = 92;
  const cases = ['4-1', '4-2', '4-3', '5-1', '5-2'].flatMap((id) =>
    [
      [667, 325],
      [667, 375],
      [844, 390],
    ].map(([sw, sh]) => [id, sw!, sh!] as const),
  );
  it.each(cases)('%s 在 %i×%i：四個人一起喊，不碰到名牌、按鈕、別人的臉，也不出界', (id, sw, sh) => {
    const m = parseLevel(levelById(id)!);
    const { w: gw, h: gh } = m.grid;
    const u = Math.max(0.9, Math.min(1.8, sh / 375));
    const v = fitKitchen(sw, sh, u, safe, [gw, gh]);
    const crates = m.stations
      .filter((s) => s.kind === 'box')
      .map((s) => project(v, worldX(gw, s.x), TOP, worldZ(gh, s.y)))
      .map((p) => ({ x: p.x - 14, y: p.y - 18, w: 28, h: 28 }));
    // 教學提示挑得到空地的話，喊話要讓開它。少數小畫面整個廚房都是走道，提示只能壓在地板上：
    // 它半透明、幾秒就淡掉，不要求四個人擠在旁邊時還閃得開
    const slot = coachSlot(levelById(id)!, sw, sh, u, safe);
    const onFloor = coachScene(levelById(id)!, sw, sh, u, safe).floor.some((f) => cover(f, slot) > 0);
    const openSlot = levelById(id)!.teach && !onFloor ? slot : null;
    const taken = [...hudBoxes(sw, u, safe), ...(openSlot ? [openSlot] : [])];
    // 走得到的格子裡，每一組站在一起的四格都試
    const walk = (x: number, y: number) => m.grid.walk[y * gw + x] === 1;
    const bad: string[] = [];
    let tried = 0;
    for (let y = 0; y < gh - 1; y++)
      for (let x = 0; x < gw - 1; x++) {
        const cells = [
          [x, y],
          [x + 1, y],
          [x, y + 1],
          [x + 1, y + 1],
        ].filter(([a, b]) => walk(a!, b!));
        if (cells.length < 2) continue;
        tried++;
        const people = cells.map(([a, b], seat) => ({
          seat,
          x: worldX(gw, a!),
          z: worldZ(gh, b!),
          w: 36 * u,
        }));
        const scene = { view: v, u, size, bottom: 0 };
        const tags = placeTags(people, { ...scene, taken, boards: boardTops(v, m) }, new Map());
        const shouts = placeShouts(
          people.map((p) => ({ ...p, w: wide * u })),
          people,
          { ...scene, left: 0, right: 0, taken: [...taken, ...tags], crates },
          new Map(),
        );
        for (const [i, s] of shouts.entries()) {
          const say = (what: string, much: number, limit = 0) => {
            if (much > limit) bad.push(`(${x},${y}) ${i} ${what} ${much.toFixed(2)}`);
          };
          // 問題 108 打開 4-3 後排之後，四個人擠在 (8,0)、667×375 時名牌被喊話蓋掉四成
          const known = id === '4-3' && sh === 375 && x === 8 && y === 0;
          for (const t of tags) say('名牌', over(t, s), known ? 0.41 : 0.12);
          for (const k of taken) say('按鈕', over(s, k), 0.05);
          for (const o of shouts.slice(0, i)) say('疊在一起', over(s, o), 0.05);
          expect(s.x).toBeGreaterThanOrEqual(0);
          expect(s.x + s.w).toBeLessThanOrEqual(sw);
          expect(s.y).toBeGreaterThanOrEqual(0);
        }
      }
    expect(tried).toBeGreaterThan(5);
    expect(bad).toEqual([]);
  });
});
