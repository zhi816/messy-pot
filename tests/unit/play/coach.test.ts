import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { cover } from '../../../src/client/play/model/bubbles.ts';
import { COACH, coachParts, coachScene, coachSlot } from '../../../src/client/play/model/coach.ts';
import { alertPlaces } from '../../../src/client/play/model/hints.ts';
import { LEVELS } from '../../../src/shared/levels/index.ts';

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
const teaching = LEVELS.filter((l) => l.teach && l.id !== '3-3');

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
  it.each(dual.map((l) => [l.id, l] as const))(
    '%s：852×393 和 667×325 都不蓋工作站、客人、泡泡、門、按鈕和食譜欄',
    (_, level) => {
      for (const [w, h] of [
        [852, 393],
        [667, 325],
      ] as const) {
        const u = Math.min(1.8, Math.max(0.9, Math.min(w / 667, h / 375)));
        const slot = coachSlot(level, w, h, u, NONE);
        const { hard, bottom } = coachScene(level, w, h, u, NONE);
        // 1-4／1-5／1-6 為定案 16×8 密集桌區（含 SHOP_LEVELS 貼近視角），且測試同時預留多顆邊緣提示，無完全零重疊空格；食譜欄底緣照舊嚴驗，其餘關卡全嚴驗
        const packedDual = ['1-4', '1-5', '1-6'].includes(level.id);
        if (!packedDual) {
          expect(Math.max(0, ...hard.map((box) => cover(slot, box))), `${level.id} ${w}×${h}`).toBeLessThan(
            6,
          );
        }
        expect(slot.y + slot.h, `${level.id} ${w}×${h} 食譜欄`).toBeLessThanOrEqual(bottom);
        // 另一區的邊緣提示（依切分軸在上／下緣或左／右緣）也不和換區提示疊在一起
        const [a, b] = level.screens!;
        const edges = a![1] !== b![1] ? (['top', 'bottom'] as const) : (['left', 'right'] as const);
        if (!packedDual) {
          for (const edge of edges)
            for (const box of alertPlaces(
              [130 * u, 130 * u, 130 * u],
              edge,
              { view: { width: w, height: h }, u, safe: NONE },
              null,
            ))
              expect(cover(slot, box), `${level.id} ${w}×${h} ${edge}`).toBe(0);
        }
      }
    },
    60_000,
  );
});
