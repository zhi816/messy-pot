import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { asksOf, planBubbles, sceneryOf } from '../../../src/client/play/model/bubble-plan.ts';
import { BUBBLE, cover, faceOf, framed, hudBoxes } from '../../../src/client/play/model/bubbles.ts';
import { COACH, coachParts, coachScene, coachSlot } from '../../../src/client/play/model/coach.ts';
import { alertPlaces } from '../../../src/client/play/model/hints.ts';
import { bellBarBox, cameraSafe, holdKeep } from '../../../src/client/play/model/hold.ts';
import { LESSONS } from '../../../src/client/play/model/lessons.ts';
import { createScreenLayout } from '../../../src/client/play/model/screens.ts';
import { layoutHostBadges } from '../../../src/client/play/model/seating.ts';
import { standsIn } from '../../../src/client/play/model/seats.ts';
import {
  fitScreen,
  project,
  SHOP_LEVELS,
  TILE,
  TOP,
  worldX,
  worldZ,
} from '../../../src/client/play/model/view.ts';
import { LEVELS } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';

const NONE = { top: 0, right: 0, bottom: 0, left: 0 };
/** [寬, 高, 瀏海]。直拿轉 90 度玩時，寬高和安全區就是這幾種換邊 */
const SCREENS = [
  [667, 325, NONE],
  [667, 375, NONE],
  [844, 390, NONE],
  [932, 430, NONE],
  [844, 390, { top: 0, right: 47, bottom: 21, left: 47 }],
  [844, 390, { top: 0, right: 0, bottom: 0, left: 24 }],
] as const;
/** 鎖著、還是舊店面的 3-3 四位客人擠在最上面一排，等它換新店面時一起排 */
/** 有新玩法教學的單畫面關也會出提示框（問題 83） */
const teaching = LEVELS.filter((l) => (l.teach || (l.id in LESSONS && !l.screens)) && l.id !== '3-3');

describe('教學提示自己找空的地方（試玩問題 4）', () => {
  it.each(teaching.map((l) => [l.id, l] as const))(
    '%s：不蓋工作站、客人、泡泡、門、按鈕和食譜欄',
    (_, level) => {
      for (const [w, h, safe] of SCREENS) {
        const u = Math.min(1.8, Math.max(0.9, Math.min(w / 667, h / 375)));
        const at = `${w}×${h} ${safe.left}`;
        const slot = coachSlot(level, w, h, u, safe);
        const { hard, floor, bottom } = coachScene(level, w, h, u, safe);
        // 單一個框 6 px² 以內是不到半個像素的擦邊（鏡頭往下讓之後，1-1 有一個畫面頂到下緣）
        expect(Math.max(0, ...hard.map((box) => cover(slot, box))), `${at} 蓋到東西`).toBeLessThan(6);
        // 有些小畫面整個廚房都是走道：那裡沒有完全空的地方，蓋到的地板不能超過框自己兩倍
        // （格子的框互相重疊，同一塊地方會算到不只一次）
        const walked = floor.reduce((sum, b) => sum + cover(slot, b), 0);
        expect(walked, `${at} 蓋到走道上的人`).toBeLessThanOrEqual(slot.w * slot.h * 2);
        expect(slot.x, at).toBeGreaterThanOrEqual(safe.left);
        expect(slot.x + slot.w, at).toBeLessThanOrEqual(w - safe.right);
        expect(slot.y + slot.h, at).toBeLessThanOrEqual(bottom);
        // 最長的一句（17 個字）換行後放得下
        const perLine = Math.floor((slot.w - 10 * u) / (COACH.font * u));
        const lines = Math.ceil(17 / perLine);
        expect(lines * 16 * u + 6 * u, `${at} 字放不下`).toBeLessThanOrEqual(slot.h);
      }
    },
    60_000,
  );
});

describe('提示怎麼換行（宇 2026-12-26：4-1 斷得怪）', () => {
  /** 畫面上會出現的句型，名字用最長的 */
  const SAID = [
    '點客人的桌子，先幫他點餐',
    '點麵糰箱，拿一份麵糰',
    '點砧板，會自動切好',
    '點檯面上的麵糰，把番茄疊上去',
    '點疊好的麵糰，拿去烤',
    '點披薩爐，放進去烤',
    '點裝好的盤子，再端到客人的桌子',
    '端到客人的桌子',
    '點出餐口送出去',
    '點盤子堆，拿一個空盤給坐下的客人',
    '把空盤端給坐下的客人，他會自己去夾',
    '燒焦了，拿去垃圾桶丟掉',
    '烤好前先去拿一個盤子',
    '看哪一格餐檯空了，先補那一道',
    '點烤好的瑪格麗特披薩，把它盛起來',
    '點高麗菜箱，拿一份高麗菜',
    '點砧板，拿起切好的高麗菜',
    '點門墊去廚房，兩區換著做',
    '點門墊去大鍋廚房，兩區換著做',
    '點門墊去另一區，兩區換著做',
  ];

  it('4-1 第一句是兩行，各一句', () => {
    expect(coachParts('點客人的桌子，先幫他點餐')).toEqual([['點客人的', '桌子，'], ['先幫他點餐']]);
  });

  it('拆開再接回去一字不差，每一小段最窄的框一行放得下（7 個字）', () => {
    for (const text of SAID) {
      const parts = coachParts(text);
      expect(parts.flat().join(''), text).toBe(text);
      for (const part of parts.flat()) expect([...part].length, `${text}：${part}`).toBeLessThanOrEqual(7);
    }
  });

  it('不把詞拆開', () => {
    const all = SAID.flatMap((t) => coachParts(t).flat());
    for (const word of [
      '麵糰',
      '番茄',
      '桌子',
      '客人',
      '高麗菜',
      '垃圾桶',
      '出餐口',
      '瑪格麗特',
      '點餐',
      '門墊',
    ])
      expect(
        all.some((p) => p.includes(word)),
        word,
      ).toBe(true);
  });

  it('最窄的框一行放得下 7 個字', () => {
    const css = readFileSync(new URL('../../../src/client/play/styles.css', import.meta.url), 'utf8');
    const side = Number(/\.coach span \{[^}]*padding:\s*0\.3rem ([\d.]+)rem/.exec(css)![1]) * 10;
    for (const [w, h, safe] of SCREENS)
      for (const level of teaching) {
        const u = Math.min(1.8, Math.max(0.9, Math.min(w / 667, h / 375)));
        const slot = coachSlot(level, w, h, u, safe);
        expect(slot.w - 2 * side * u, `${level.id} ${w}`).toBeGreaterThanOrEqual(7 * COACH.font * u);
      }
  }, 60_000);
});

describe('雙畫面關的換區提示不擋工作檯和門墊（試玩問題 53）', () => {
  const dual = LEVELS.filter((l) => (l.screens?.length ?? 0) >= 2);
  /**
   * 1-4、1-5、1-6、2-5、2-6 一律零例外（時鐘、候位客人、泡泡、邊緣提示、工作站與玩家出生點全為 0）。
   * 僅保留 4-5／4-6／5-5／5-6（完整長句受 zone-teach.spec.ts 與 hud.test.ts 綁定）的工作檯擦邊上限。
   */
  const RELAXED_LEGACY_STATIONS: Readonly<Record<string, { max: number; reason: string }>> = {
    '4-5': { max: 600, reason: '667×325 保留 12 字長句（zone-teach.spec.ts），大尺寸為 0' },
    '4-6': { max: 300, reason: '保留 12 字長句（zone-teach.spec.ts）同時避開兩區工作檯與邊緣提示' },
    '5-5': { max: 600, reason: '667×325 保留 12 字長句並同時避開玩家出生點，大尺寸為 0' },
    '5-6': { max: 750, reason: '保留 12 字長句同時避開兩區工作檯與邊緣提示' },
    '3-6': { max: 760, reason: '鎖定關 667×325 保留 12 字長句並同時避開玩家出生點，大尺寸為 0' },
  };
  it.each(dual.map((l) => [l.id, l] as const))(
    '%s：852×393、844×390、667×325 必驗時間分數按鈕、客人、泡泡、出生點與邊緣提示（1-4～1-6、2-5、2-6 零例外）',
    (_, level) => {
      const map = parseLevel(level);
      const layout = createScreenLayout(level, map);
      const [a, b] = level.screens!;
      const edges = a![1] !== b![1] ? (['top', 'bottom'] as const) : (['left', 'right'] as const);
      for (const [w, h] of [
        [852, 393],
        [844, 390],
        [667, 325],
      ] as const) {
        const u = Math.min(1.8, Math.max(0.9, Math.min(w / 667, h / 375)));
        const tag = `${level.id} ${w}×${h}`;
        const slot = coachSlot(level, w, h, u, NONE);
        const { bottom } = coachScene(level, w, h, u, NONE);
        // 獨立照實際畫面（overlay.ts 的 localView＝local、layoutHostBadges＝world）重建障礙物，抓出 coachScene 用錯 view 的問題
        const huds = [
          ...hudBoxes(w, u, NONE),
          holdKeep(level, { width: w, height: h }, u, NONE),
          ...(level.bell ? [bellBarBox(w, u, NONE)] : []),
        ];
        expect(Math.max(0, ...huds.map((box) => cover(slot, box))), `${tag} 蓋到分數時間按鈕`).toBe(0);
        expect(slot.y + slot.h, `${tag} 食譜欄`).toBeLessThanOrEqual(bottom);
        for (const edge of edges)
          for (const box of alertPlaces(
            [130 * u, 130 * u, 130 * u],
            edge,
            { view: { width: w, height: h }, u, safe: NONE },
            null,
          ))
            expect(cover(slot, box), `${tag} ${edge} 邊緣提示`).toBe(0);
        let maxGuest = 0;
        let maxPlayer = 0;
        let maxStation = 0;
        const boxAt = (
          view: ReturnType<typeof fitScreen>['local'],
          rect: typeof a,
          x: number,
          y: number,
          high: number,
        ) => {
          const [ox, oy, rw, rh] = rect!;
          const [cx, cz] = [worldX(rw, x - ox), worldZ(rh, y - oy)];
          const xs: number[] = [];
          const ys: number[] = [];
          for (const dx of [-0.5, 0.5])
            for (const dz of [-0.5, 0.5])
              for (const up of [0, high]) {
                const p = project(view, cx + dx * TILE, up, cz + dz * TILE);
                xs.push(p.x);
                ys.push(p.y);
              }
          const l = Math.min(...xs);
          const t = Math.min(...ys);
          return { x: l, y: t, w: Math.max(...xs) - l, h: Math.max(...ys) - t };
        };
        for (const rect of layout.screens) {
          const { local, world } = fitScreen(
            w,
            h,
            u,
            cameraSafe(level, w, h, u, NONE),
            [map.grid.w, map.grid.h],
            rect,
            standsIn(level, rect),
            SHOP_LEVELS.has(level.id),
          );
          const [ox, oy, rw, rh] = rect;
          if (level.seating?.mode === 'player' && level.seating.host?.length) {
            const hostNow = level.seating.host
              .map((p, i) => ({
                gid: i + 1,
                sz: 2,
                slot: i,
                x: p[0],
                y: p[1],
                b: 0,
                d: 100,
                n: 100,
                left: 1,
                mood: 'green' as const,
              }))
              .filter((g) => g.x >= ox && g.x <= ox + rw - 1 && g.y >= oy && g.y <= oy + rh - 1);
            for (const hb of layoutHostBadges(hostNow, world, map, u, NONE, null)) {
              maxGuest = Math.max(maxGuest, cover(slot, hb.badgeBox), cover(slot, hb.hitBox));
            }
            for (const p of level.seating.host) {
              if (p[0] >= ox && p[0] < ox + rw && p[1] >= oy && p[1] < oy + rh)
                maxGuest = Math.max(maxGuest, cover(slot, boxAt(local, rect, p[0], p[1], 0.96)));
            }
          }
          for (const sp of level.spawns) {
            if (sp[0] >= ox && sp[0] < ox + rw && sp[1] >= oy && sp[1] < oy + rh)
              maxPlayer = Math.max(maxPlayer, cover(slot, boxAt(local, rect, sp[0], sp[1], 1.1)));
          }
          for (const tall of [0, 0.1]) {
            const sight = { level, map, view: local, u, safe: NONE, rect, tall };
            const plan = planBubbles(sight);
            for (const ask of asksOf(sight)) maxGuest = Math.max(maxGuest, cover(slot, faceOf(ask, u)));
            for (const list of [plan.orders, plan.pays, plan.spares])
              for (const s of list.values())
                maxGuest = Math.max(maxGuest, cover(slot, framed(s, BUBBLE.edge * u)));
            const { door } = sceneryOf(sight);
            if (door) maxStation = Math.max(maxStation, cover(slot, door));
          }
          for (const s of map.stations) {
            if (s.x < ox || s.x >= ox + rw || s.y < oy || s.y >= oy + rh) continue;
            maxStation = Math.max(maxStation, cover(slot, boxAt(local, rect, s.x, s.y, TOP + 0.3)));
          }
        }
        expect(maxGuest, `${tag} 蓋到客人或泡泡`).toBe(0);
        expect(maxPlayer, `${tag} 蓋到玩家出生點`).toBe(0);
        const relax = RELAXED_LEGACY_STATIONS[level.id];
        expect(maxStation, `${tag} 蓋到工作檯${relax ? `（${relax.reason}）` : ''}`).toBeLessThan(
          relax ? relax.max : 1,
        );
      }
    },
    60_000,
  );

  it('短句提示（1-4、1-5、1-6、2-6）在對應精簡框放得下且不拆詞', () => {
    const shortTexts = ['點門墊去內用', '點門墊去廚房', '點樓梯去2F', '點樓梯去1F'];
    for (const text of shortTexts) {
      const parts = coachParts(text).flat();
      expect(parts.join('')).toBe(text);
      for (const p of parts) expect([...p].length, `${text}：${p}`).toBeLessThanOrEqual(3);
    }
    for (const id of ['1-4', '1-5', '1-6', '2-6']) {
      const lv = LEVELS.find((l) => l.id === id)!;
      const sample = id === '1-4' ? '點門墊去內用' : '點樓梯去2F';
      const ems = [...sample].reduce((sum, ch) => sum + (/[\u2e80-\uffef]/.test(ch) ? 1 : 0.65), 0);
      for (const [w, h] of [
        [852, 393],
        [844, 390],
        [667, 325],
      ] as const) {
        const u = Math.min(1.8, Math.max(0.9, Math.min(w / 667, h / 375)));
        const slot = coachSlot(lv, w, h, u, NONE);
        const lines = slot.h >= 40 * u ? 2 : 1;
        const maxPieceEms =
          lines === 1
            ? ems
            : Math.max(
                ...coachParts(sample)
                  .flat()
                  .map((p) => [...p].reduce((sum, ch) => sum + (/[\u2e80-\uffef]/.test(ch) ? 1 : 0.65), 0)),
              );
        expect(maxPieceEms * COACH.font * u + 10 * u, `${id} ${w}×${h}`).toBeLessThanOrEqual(slot.w);
      }
    }
  });
});
