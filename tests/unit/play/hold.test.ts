import { describe, expect, it } from 'vitest';
import { planBubbles } from '../../../src/client/play/model/bubble-plan.ts';
import { cover, hudBoxes } from '../../../src/client/play/model/bubbles.ts';
import { coachSlot } from '../../../src/client/play/model/coach.ts';
import {
  cameraSafe,
  hides,
  holdBox,
  holdShape,
  overlaps,
  stationSpots,
  stationTops,
} from '../../../src/client/play/model/hold.ts';
import { itemName } from '../../../src/client/play/model/hud.ts';
import { heldPic, levelPics } from '../../../src/client/play/model/pictures.ts';
import { createScreenLayout } from '../../../src/client/play/model/screens.ts';
import { standsIn, wholeMap } from '../../../src/client/play/model/seats.ts';
import { boardTops, bodyBox, placeHeld, placeTags } from '../../../src/client/play/model/tags.ts';
import {
  fitKitchen,
  fitScreen,
  project,
  railHeight,
  SHOP_LEVELS,
  TILE,
  wallShown,
  worldX,
  worldZ,
} from '../../../src/client/play/model/view.ts';
import { LEVELS, levelById } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';
import { RELEASE } from '../../../src/shared/levels/release.ts';
import type { LevelDef, LevelMap } from '../../../src/shared/levels/types.ts';

const safe = { top: 0, right: 0, bottom: 0, left: 0 };
const SIZES = [
  [667, 325],
  [667, 375],
  [844, 390],
  [932, 430],
] as const;
const screensOf = (level: LevelDef, map: LevelMap) => {
  const layout = createScreenLayout(level, map);
  return layout.split ? layout.screens : [wholeMap(map)];
};
const uOf = (w: number, h: number) => Math.min(1.8, Math.max(0.9, Math.min(w / 667, h / 375)));

describe('手上拿的東西看得出來（試玩問題 31）', () => {
  it.each(LEVELS.map((l) => [l.id, l] as const))(
    '%s：「放下」不蓋工作站、不貼著暫停、不壓到食譜欄',
    (_, level) => {
      for (const [w, h] of SIZES) {
        const u = uOf(w, h);
        const box = holdBox(w, u, safe, holdShape(level, w, h, u, safe));
        const at = `${w}×${h}`;
        for (const spot of stationSpots(level, parseLevel(level), w, h, u, cameraSafe(level, w, h, u, safe)))
          expect(hides(spot, box), `${at} 蓋住工作站`).toBe(false);
        const pause = hudBoxes(w, u, safe)[3]!;
        expect(box.y - (pause.y + pause.h), `${at} 離暫停`).toBeGreaterThanOrEqual(6);
        expect(box.x + box.w, at).toBeLessThanOrEqual(w);
        expect(box.y + box.h, at).toBeLessThanOrEqual(h - railHeight(u));
        // 手指點得到
        expect(Math.min(box.w, box.h), at).toBeGreaterThanOrEqual(44);
      }
    },
  );

  // 開放中的 12 關（披薩 4-1～4-6、自助餐 5-1～5-6）全部都要驗，不只前幾關
  const open = LEVELS.filter((l) => /^[45]-/.test(l.id) && !RELEASE.soon.includes(l.id));

  it('開放中的關卡：客人的泡泡、教學提示都讓開「放下」', () => {
    for (const level of open)
      for (const [w, h] of SIZES) {
        const u = uOf(w, h);
        const map = parseLevel(level);
        const box = holdBox(w, u, safe, holdShape(level, w, h, u, safe));
        if (level.teach) expect(cover(coachSlot(level, w, h, u, safe), box), `${level.id} ${w} 提示`).toBe(0);
        for (const rect of screensOf(level, map)) {
          const { world } = fitScreen(
            w,
            h,
            u,
            safe,
            [map.grid.w, map.grid.h],
            rect,
            standsIn(level, rect),
            SHOP_LEVELS.has(level.id),
          );
          const plan = planBubbles({ level, map, view: world, u, safe, rect, tall: 0 });
          for (const [id, b] of plan.orders) expect(cover(b, box), `${level.id} ${w} ${id}`).toBe(0);
        }
      }
  });

  it('844×390 上開放中的關卡都是橫的長圓柱（左圖右名字）', () => {
    for (const l of open) expect(holdShape(l, 844, 390, uOf(844, 390), safe), l.id).toBe('wide');
  });

  it('雞腿和蝦：生的、切好的、沾好粉的、炸好的，圖和名字都不一樣，而且開局前拍好', () => {
    const level = levelById('5-2')!;
    const ready = new Set(levelPics(level, []));
    for (const stages of [
      ['drumstick', 'drumstick^', 'fry(drumstick^)'],
      ['shrimp', 'shrimp+', 'shrimp+^', 'fry(shrimp+^)'],
    ]) {
      const items = stages.map((p) => ({ t: 'food', p }) as const);
      const pics = items.map((i) => heldPic(i, level));
      expect(new Set(pics).size).toBe(stages.length);
      expect(new Set(items.map(itemName)).size).toBe(stages.length);
      for (const pic of pics) expect(ready).toContain(pic);
    }
  });

  it('四個人都拿著東西擠在一起：頭上的小圖不蓋名牌、不互疊', () => {
    const map = parseLevel(levelById('4-1')!);
    const { w, h } = map.grid;
    const view = fitKitchen(667, 375, 1, safe, [w, h]);
    const boards = boardTops(view, map);
    const cells: [number, number][] = [];
    for (let y = 0; y < h; y++)
      for (let x = 0; x < w; x++) if (map.grid.walk[y * w + x] === 1) cells.push([x, y]);
    let tried = 0;
    for (const [cx, cy] of cells) {
      const near = cells.filter(([x, y]) => x >= cx && x < cx + 2 && y >= cy && y < cy + 2);
      if (near.length < 4) continue;
      tried++;
      const people = near.map(([x, y], seat) => ({ seat, x: worldX(w, x), z: worldZ(h, y), w: 42 }));
      const scene = { view, u: 1, bottom: 0, size: 0.9 };
      const tags = placeTags(people, { ...scene, taken: [], boards }, new Map());
      const held = placeHeld(people, people, { ...scene, taken: tags }, new Map());
      for (const [i, icon] of held.entries()) {
        // 邊角擦到一兩個像素看不出來
        for (const tag of tags) expect(cover(icon, tag), `${cx},${cy} ${i} 蓋到名牌`).toBeLessThan(4);
        for (const other of held.slice(0, i)) expect(cover(icon, other), `${cx},${cy} ${i} 互疊`).toBe(0);
        // 離自己最近
        const mid = (b: { x: number; y: number; w: number; h: number }) => [b.x + b.w / 2, b.y + b.h / 2];
        const own = mid(bodyBox(view, people[i]!.x, people[i]!.z, 0.9));
        expect(Math.hypot(mid(icon)[0]! - own[0]!, mid(icon)[1]! - own[1]!)).toBeLessThan(75);
      }
    }
    expect(tried).toBeGreaterThan(5);
  });
});

describe('時間、暫停和分數牌不蓋工作站（審 #111 時發現）', () => {
  const notch = { top: 0, right: 47, bottom: 21, left: 47 };
  const cases = [
    ...SIZES.map(([w, h]) => ({ w, h, inset: safe })),
    { w: 844, h: 390, inset: notch },
    { w: 932, h: 430, inset: notch },
  ];

  it.each(LEVELS.map((l) => [l.id, l] as const))('%s', (_, level) => {
    for (const { w, h, inset } of cases) {
      const u = uOf(w, h);
      const camera = cameraSafe(level, w, h, u, inset);
      const [score, , clock, pause] = hudBoxes(w, u, inset);
      const at = `${w}×${h}${inset === notch ? ' 瀏海' : ''}`;
      for (const top of stationTops(level, parseLevel(level), w, h, u, camera))
        for (const box of [score!, clock!, pause!]) expect(overlaps(top, box), at).toBe(false);
      // 只讓出需要的一點，廚房不會整個縮小；4-4 例外固定 44（後牆＋招牌，問題 50／51）
      expect(camera.top - inset.top, at).toBeLessThan(level.id === '4-4' ? 45 : 32);
    }
  });

  it('第一主題第 4～6 關原本被時間牌蓋到，鏡頭往下讓', () => {
    for (const [id, w, h] of [
      ['4-4', 667, 375],
      ['4-5', 667, 325],
      ['4-6', 667, 325],
    ] as const) {
      const level = levelById(id)!;
      const u = uOf(w, h);
      const clock = hudBoxes(w, u, safe)[2]!;
      const before = stationTops(level, parseLevel(level), w, h, u, safe);
      expect(
        before.some((top) => overlaps(top, clock)),
        id,
      ).toBe(true);
      expect(cameraSafe(level, w, h, u, safe).top, id).toBeGreaterThan(0);
    }
  });

  it('4-4 視角拉遠：後牆露出來，最後一排不貼上緣（宇 2026-12-26）', () => {
    const level = levelById('4-4')!;
    const map = parseLevel(level);
    const rect = wholeMap(map);
    for (const [w, h] of [
      [852, 393],
      [667, 325],
    ] as const) {
      const u = uOf(w, h);
      const camera = cameraSafe(level, w, h, u, safe);
      expect(camera.top, `${w}×${h}`).toBeGreaterThanOrEqual(44);
      const { world } = fitScreen(
        w,
        h,
        u,
        camera,
        [map.grid.w, map.grid.h],
        rect,
        standsIn(level, rect),
        SHOP_LEVELS.has(level.id),
      );
      // 後牆露出來的那條上緣要在畫面裡，最後一排工作站離上緣有一段距離
      expect(
        project(world, 0, wallShown(h), -(map.grid.h / 2) * TILE - 0.29).y,
        `${w}×${h} 後牆`,
      ).toBeGreaterThanOrEqual(0);
      const tops = stationTops(level, map, w, h, u, camera);
      expect(Math.min(...tops.map((t) => t.y)), `${w}×${h} 最後一排`).toBeGreaterThanOrEqual(23);
    }
  });

  it('沒被蓋到的不動：開放中的關卡鏡頭和原來一樣（4-4、4-5、4-6、5-5、5-6 除外）', () => {
    for (const level of LEVELS.filter(
      (l) =>
        /^[45]-/.test(l.id) &&
        !RELEASE.soon.includes(l.id) &&
        !['4-4', '4-5', '4-6', '5-5', '5-6'].includes(l.id),
    ))
      for (const [w, h] of SIZES) expect(cameraSafe(level, w, h, uOf(w, h), safe), level.id).toBe(safe);
    // 雙畫面 4-5、4-6、5-5、5-6 上排工作站會被時間牌蓋到：667×325 鏡頭上方讓 12px，
    // 其餘尺寸不超過 12px（49629fa 原標準；門墊改查前緣後曾放寬到 14／20px，第 9 步改回來，
    // 靠右邊多留一點把廚房推離時間牌，不靠上面一直往下讓；4-4 招牌 44px 是宇確認的例外）
    for (const id of ['4-5', '4-6', '5-5', '5-6']) {
      const level = levelById(id)!;
      expect(cameraSafe(level, 667, 325, uOf(667, 325), safe).top, id).toBe(12);
      for (const [w, h] of SIZES)
        expect(cameraSafe(level, w, h, uOf(w, h), safe).top, `${id} ${w}×${h}`).toBeLessThanOrEqual(12);
    }
  });
});
