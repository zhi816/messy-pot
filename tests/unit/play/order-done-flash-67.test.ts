import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { BUBBLE, orderWidth } from '../../../src/client/play/model/bubbles.ts';
import { cameraSafe } from '../../../src/client/play/model/hold.ts';
import { standsIn, wholeMap } from '../../../src/client/play/model/seats.ts';
import { fitScreen, SHOP_LEVELS } from '../../../src/client/play/model/view.ts';
import { type Icons, Overlay } from '../../../src/client/play/scene/overlay.ts';
import type { Json } from '../../../src/shared/entities.ts';
import { levelById } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';
import type { OrderWire } from '../../../src/shared/sim/types.ts';

/**
 * 問題 67：送到的菜先閃約 0.6 秒綠勾，再從點餐泡泡移出並讓泡泡變窄。
 * 驗證：三樣送一樣、同菜兩份送一份、×N 倒數、重連／中途加入不重閃、最後一樣不留空泡泡、其他泡泡不變。
 */
const ME = 0;
const safe = { top: 0, right: 0, bottom: 0, left: 0 };

interface DrawnFrame {
  /** 畫出的點餐泡泡外框（高度符合 BUBBLE.h * u） */
  bubbles: { x: number; y: number; w: number; h: number }[];
  /** 畫出的菜色小圖（含透明度與 x 座標） */
  images: { id: string; x: number; alpha: number }[];
  /** 畫出的文字 */
  words: string[];
  /** 畫出的綠勾（tickMark 的 lineTo 呼叫次數，每個勾呼叫 2 次） */
  greenDots: number;
}

function fakeCanvas(u: number): { canvas: HTMLCanvasElement; frame: DrawnFrame; reset: () => void } {
  const frame: DrawnFrame = { bubbles: [], images: [], words: [], greenDots: 0 };
  const state = { globalAlpha: 1, fillStyle: '' };
  const bubbleH = BUBBLE.h * u;
  const context = new Proxy(state as Record<string, unknown>, {
    get: (own, key: string) => {
      if (key in own) return own[key];
      if (key === 'roundRect') {
        return (x: number, y: number, w: number, h: number) => {
          if (Math.abs(h - bubbleH) < 0.5) frame.bubbles.push({ x, y, w, h });
        };
      }
      if (key === 'drawImage') {
        return (img: { _id?: string }, dx: number, _dy: number, dw: number) => {
          if (img?._id) frame.images.push({ id: img._id, x: dx + dw / 2, alpha: state.globalAlpha });
        };
      }
      if (key === 'fillText') return (text: string) => frame.words.push(text);
      if (key === 'fill') {
        return () => {
          if (state.fillStyle === '#2d8a4e') frame.greenDots += 1;
        };
      }
      if (key === 'measureText') return (text: string) => ({ width: text.length * 10 });
      return () => {};
    },
    set: (own, key: string, value: unknown) => {
      own[key] = value;
      return true;
    },
  });
  const canvas = { width: 0, height: 0, getContext: () => context };
  return {
    canvas: canvas as unknown as HTMLCanvasElement,
    frame,
    reset: () => {
      frame.bubbles.length = 0;
      frame.images.length = 0;
      frame.words.length = 0;
      frame.greenDots = 0;
    },
  };
}

function fakeIcons(names: readonly string[]): Icons {
  const map = new Map<string, HTMLImageElement>();
  for (const name of names) {
    map.set(name, {
      _id: name,
      complete: true,
      naturalWidth: 32,
      naturalHeight: 32,
    } as unknown as HTMLImageElement);
  }
  return map;
}

function makeHarness(levelId: string, w = 844, h = 390) {
  const base = levelById(levelId)!;
  // 2-6 重設計後變為雙畫面且單桌改用 1–2 格菜單；此處補上 3 格菜色以保留 3 格寬／×4 綠勾閃爍驗證
  const level = { ...base, cycle: [['egg-pancake', 'radish-cake', 'milk-tea']] };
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
  const { canvas, frame, reset } = fakeCanvas(u);
  const overlay = new Overlay(canvas);
  overlay.icons = fakeIcons([
    'egg-pancake',
    'radish-cake',
    'milk-tea',
    'tray-cabbage',
    'tray-egg',
    'ware-plate',
    'ware-pan',
    'coin',
  ]);
  const tableId = map.stations.find((s) => s.kind === 'chair' || s.kind === 'table')?.id ?? '';
  let tick = 1000;
  const step = (entities: ReadonlyMap<string, Json>, dt = 1 / 60): DrawnFrame => {
    reset();
    tick += 1;
    overlay.draw({
      dt,
      tick,
      view: world,
      localView: local,
      rect,
      level,
      map,
      entities,
      people: [{ seat: ME, name: '測試A', x: 0, z: 0, on: true }],
      me: ME,
      waits: false,
      u,
      safe,
    });
    return {
      bubbles: [...frame.bubbles],
      images: [...frame.images],
      words: [...frame.words],
      greenDots: frame.greenDots,
    };
  };
  return { u, tableId, step };
}

function orderEntity(tableId: string, r: string[], got: number, extra: Partial<OrderWire> = {}): Json {
  return {
    r,
    got,
    ...(tableId ? { at: tableId } : { stand: 0 }),
    d: 2000,
    n: 1200,
    b: 0,
    ...extra,
  } as unknown as Json;
}

describe('點餐泡泡：送到的菜閃 0.6s 綠勾後消失並變窄（問題 67）', () => {
  beforeEach(() => {
    vi.stubGlobal('document', { documentElement: {} });
    vi.stubGlobal('window', { devicePixelRatio: 1 });
    vi.stubGlobal('getComputedStyle', () => ({
      getPropertyValue: (name: string) => (name === '--scallion' ? '#2d8a4e' : '#112233'),
    }));
  });
  afterEach(() => vi.unstubAllGlobals());

  it('三樣送一樣：0.6s 內保留綠勾，超過 0.6s 後移出並變窄，剩下兩樣往前補', () => {
    const { u, tableId, step } = makeHarness('4-3');
    const dishes = ['egg-pancake', 'radish-cake', 'milk-tea'];

    // 送前：3 樣都在，寬度為 3 格
    const f0 = step(new Map([['o1', orderEntity(tableId, dishes, 0)]]), 1 / 60);
    expect(f0.bubbles).toHaveLength(1);
    expect(f0.bubbles[0]!.w).toBeCloseTo(orderWidth(3) * u, 1);
    expect(f0.images.map((i) => i.id)).toEqual(dishes);

    // 剛送第 2 樣（radish-cake）：0.2s 內仍在閃綠勾，3 樣都還在
    const f1 = step(new Map([['o1', orderEntity(tableId, dishes, 0b010)]]), 0.2);
    expect(f1.bubbles).toHaveLength(1);
    expect(f1.bubbles[0]!.w).toBeCloseTo(orderWidth(3) * u, 1);
    expect(f1.images.map((i) => i.id)).toEqual(dishes);
    expect(f1.images[1]!.alpha).toBeLessThan(1);

    // 經過 0.65s 後：radish-cake 消失，只剩 egg-pancake 與 milk-tea 且往前補，泡泡變窄為 2 格
    const f2 = step(new Map([['o1', orderEntity(tableId, dishes, 0b010)]]), 0.65);
    expect(f2.bubbles).toHaveLength(1);
    expect(f2.bubbles[0]!.w).toBeCloseTo(orderWidth(2) * u, 1);
    expect(f2.bubbles[0]!.w).toBeLessThan(f0.bubbles[0]!.w);
    expect(f2.images.map((i) => i.id)).toEqual(['egg-pancake', 'milk-tea']);
    expect(f2.images[1]!.x - f2.images[0]!.x).toBeCloseTo(BUBBLE.more * u, 1);
  });

  it('同一道菜點兩份，送一份只消失一份，另一份仍正常顯示', () => {
    const { u, tableId, step } = makeHarness('3-6');
    const dishes = ['tray-egg', 'tray-egg'];

    const f0 = step(new Map([['o1', orderEntity(tableId, dishes, 0)]]), 1 / 60);
    expect(f0.bubbles[0]!.w).toBeCloseTo(orderWidth(2) * u, 1);
    expect(f0.images.map((i) => i.id)).toEqual(['tray-egg', 'tray-egg']);

    // 送第 1 份，0.15s 還在閃勾
    const f1 = step(new Map([['o1', orderEntity(tableId, dishes, 0b01)]]), 0.15);
    expect(f1.images.map((i) => i.id)).toEqual(['tray-egg', 'tray-egg']);

    // 超過 0.6s：只消掉已送那一份，剩下 1 份且泡泡縮成 1 格
    const f2 = step(new Map([['o1', orderEntity(tableId, dishes, 0b01)]]), 0.65);
    expect(f2.bubbles[0]!.w).toBeCloseTo(orderWidth(1) * u, 1);
    expect(f2.images.map((i) => i.id)).toEqual(['tray-egg']);
    expect(f2.images[0]!.alpha).toBe(1);
  });

  it('三份以上合成「圖 ×N」的照舊倒數，全部送完閃 0.6s 綠勾後才消失', () => {
    const { u, tableId, step } = makeHarness('4-3');
    const dishes = ['tray-cabbage', 'tray-cabbage', 'tray-cabbage', 'tray-cabbage', 'tray-egg'];

    const f0 = step(new Map([['o1', orderEntity(tableId, dishes, 0)]]), 1 / 60);
    expect(f0.words).toContain('×4');
    expect(f0.bubbles[0]!.w).toBeCloseTo(orderWidth(3) * u, 1);

    // 送 1 份 → ×3；送 3 份 → ×1，泡泡寬度維持 3 格
    const f1 = step(new Map([['o1', orderEntity(tableId, dishes, 0b00001)]]), 0.2);
    expect(f1.words).toContain('×3');
    expect(f1.bubbles[0]!.w).toBeCloseTo(orderWidth(3) * u, 1);

    const f2 = step(new Map([['o1', orderEntity(tableId, dishes, 0b00111)]]), 0.2);
    expect(f2.words).toContain('×1');
    expect(f2.bubbles[0]!.w).toBeCloseTo(orderWidth(3) * u, 1);

    // 第 4 份也送到：0.15s 內先閃綠勾
    const f3 = step(new Map([['o1', orderEntity(tableId, dishes, 0b01111)]]), 0.15);
    expect(f3.images.map((i) => i.id)).toEqual(['tray-cabbage', 'tray-egg']);
    expect(f3.images[0]!.alpha).toBeLessThan(1);

    // 過 0.6s 後：高麗菜整組消失，只剩 tray-egg，泡泡縮成 1 格
    const f4 = step(new Map([['o1', orderEntity(tableId, dishes, 0b01111)]]), 0.65);
    expect(f4.bubbles[0]!.w).toBeCloseTo(orderWidth(1) * u, 1);
    expect(f4.images.map((i) => i.id)).toEqual(['tray-egg']);
  });

  it('斷線重連或中途加入：早就送到的菜直接不顯示，也不再閃綠勾', () => {
    const { u, tableId, step } = makeHarness('4-3');
    const dishes = ['egg-pancake', 'radish-cake', 'milk-tea'];

    // 全新 Overlay 第一個畫格就看到 milk-tea 已送完（got: 0b100）
    const f0 = step(new Map([['o1', orderEntity(tableId, dishes, 0b100)]]), 1 / 60);
    expect(f0.bubbles).toHaveLength(1);
    expect(f0.bubbles[0]!.w).toBeCloseTo(orderWidth(2) * u, 1);
    expect(f0.images.map((i) => i.id)).toEqual(['egg-pancake', 'radish-cake']);
    expect(f0.images.every((i) => i.alpha === 1)).toBe(true);
  });

  it('最後一樣送到時，不可留下只剩耐心圓餅的空泡泡', () => {
    const { tableId, step } = makeHarness('4-3');
    const dishes = ['egg-pancake', 'milk-tea'];

    // 先看到只剩 milk-tea 未送
    step(new Map([['o1', orderEntity(tableId, dishes, 0b01)]]), 1 / 60);
    // 最後一樣送到並超過 0.6s（就算實體尚未移除，也不得畫出空泡泡）
    step(new Map([['o1', orderEntity(tableId, dishes, 0b11)]]), 0.1);
    const fDone = step(new Map([['o1', orderEntity(tableId, dishes, 0b11)]]), 0.6);
    expect(fDone.bubbles).toHaveLength(0);

    // 重連時整單已送完同樣不畫空泡泡
    const h2 = makeHarness('4-3');
    const fReconnect = h2.step(new Map([['o2', orderEntity(h2.tableId, dishes, 0b11)]]), 1 / 60);
    expect(fReconnect.bubbles).toHaveLength(0);
  });

  it('「點餐」「等盤子」「想一下」與「急」維持不變', () => {
    const { u, tableId, step } = makeHarness('4-3');

    const fAsk = step(
      new Map([['o1', orderEntity(tableId, ['egg-pancake'], 0, { ask: 1, hurry: 1 })]]),
      1 / 60,
    );
    expect(fAsk.bubbles).toHaveLength(1);
    expect(fAsk.bubbles[0]!.w).toBeCloseTo(BUBBLE.ask * u, 1);
    expect(fAsk.words).toContain('點餐');
    expect(fAsk.words).toContain('急');

    const fPlate = step(
      new Map([['o2', orderEntity(tableId, ['egg-pancake'], 0, { buf: { s: 'plate' } })]]),
      1 / 60,
    );
    expect(fPlate.bubbles).toHaveLength(1);
    expect(fPlate.bubbles[0]!.w).toBeCloseTo(orderWidth(1) * u, 1);

    const fThink = step(
      new Map([['o3', orderEntity(tableId, ['egg-pancake'], 0, { buf: { s: 'think', p: 1 } })]]),
      1 / 60,
    );
    expect(fThink.bubbles).toHaveLength(1);
    expect(fThink.bubbles[0]!.w).toBeCloseTo(orderWidth(1) * u, 1);
    expect(fThink.words).toContain('…');
  });
});
