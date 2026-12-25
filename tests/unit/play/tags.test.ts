import { describe, expect, it } from 'vitest';
import { type Box, cover } from '../../../src/client/play/model/bubbles.ts';
import { boardTops, bodyBox, placeTags, type Tagged } from '../../../src/client/play/model/tags.ts';
import { fitKitchen, worldX, worldZ } from '../../../src/client/play/model/view.ts';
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
        for (const b of boards) expect(over(tag, b), `${cells} 砧板`).toBeLessThan(0.12);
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
