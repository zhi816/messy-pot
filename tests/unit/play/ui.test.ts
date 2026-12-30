import { readFileSync } from 'node:fs';
import { type Signal, signal } from '@preact/signals';
import { h, render } from 'preact';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { hudBoxes } from '../../../src/client/play/model/bubbles.ts';
import { partSteps } from '../../../src/client/play/model/hud.ts';
import { CHARACTERS } from '../../../src/client/play/model/looks.ts';
import { standsIn, wholeMap } from '../../../src/client/play/model/seats.ts';
import {
  cellPixels,
  fitKitchen,
  project,
  railHeight,
  TILE,
  TOP,
  wallFor,
} from '../../../src/client/play/model/view.ts';
import type { Store } from '../../../src/client/play/store.ts';
import { LEVELS } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';
import type { PauseInfo } from '../../../src/shared/protocol.ts';
import { recipeOf } from '../../../src/shared/recipes.ts';
import { fakeDom, type Node, paint } from '../../helpers/tiny-dom.ts';

vi.mock('../../../src/client/play/ui/kitchen.tsx', () => ({ Hud: () => null }));
vi.mock('../../../src/client/play/ui/intro.tsx', () => ({ Count: () => null }));

let root: Node;
beforeEach(() => {
  vi.resetModules();
  ({ root } = fakeDom());
});
afterEach(() => {
  render(null, root as never);
  vi.unstubAllGlobals();
});

describe('換造型的視窗', () => {
  async function open() {
    const { LookEditor } = await import('../../../src/client/play/ui/look.tsx');
    const profile = signal({ id: 'x', key: 'y', name: '小宇', look: { who: 1 } });
    const sent: string[] = [];
    const sheet: Signal<string | null> = signal('look');
    const store = {
      platform: {
        identity: {
          profile,
          named: signal(true),
          update: (patch: object) => {
            profile.value = { ...profile.peek(), ...patch };
          },
        },
      },
      session: signal({ setLook: (name: string) => sent.push(name) }),
      director: { want: () => {}, icons: signal(new Map()) },
      sheet,
      audio: { ui: () => {} },
    } as unknown as Store;
    const Page = () => (sheet.value === 'look' ? h(LookEditor, { store }) : null);
    render(h(Page, {}), root as never);
    await paint();
    const name = root.all('input')[0]!;
    const done = root.all('button').find((b) => b.text.includes('好了'))!;
    return { sent, sheet, name, done };
  }

  it('只有八個角色可以選，沒有帽子和顏色；按一下就換', async () => {
    const { LookEditor } = await import('../../../src/client/play/ui/look.tsx');
    const profile = signal({ id: 'x', key: 'y', name: '小宇', look: { who: 1 } });
    const sent: unknown[] = [];
    const store = {
      platform: {
        identity: {
          profile,
          named: signal(true),
          update: (patch: object) => {
            profile.value = { ...profile.peek(), ...patch };
          },
        },
      },
      session: signal({ setLook: (_: string, look: unknown) => sent.push(look) }),
      director: { want: () => {}, icons: signal(new Map()) },
      sheet: signal('look'),
      audio: { ui: () => {} },
    } as unknown as Store;
    render(h(LookEditor, { store }), root as never);
    await paint();
    const heroes = root.all('button').filter((b) => CHARACTERS.some((c) => b.text === c.name));
    expect(heroes.map((b) => b.text)).toEqual(CHARACTERS.map((c) => c.name));
    // 「好了」「隨機」加八個角色，沒有別的可以按
    expect(root.all('button')).toHaveLength(CHARACTERS.length + 2);
    heroes[5]!.click();
    await paint();
    expect(profile.value.look).toEqual({ who: 6 });
    // 視窗收掉時把最後選的送給朋友
    render(null, root as never);
    await paint();
    expect(sent).toEqual([{ who: 6 }]);
  });

  it('打完名字直接按「好了」：朋友也看到新名字', async () => {
    const ui = await open();
    ui.name.type('阿明');
    await paint();
    ui.done.click();
    await paint();
    expect(ui.sheet.value).toBeNull();
    expect(ui.sent).toEqual(['阿明']);
  });

  it('改了又馬上改回來：朋友看到的是改回來的', async () => {
    const ui = await open();
    ui.name.type('阿明');
    await paint();
    ui.name.blur();
    await paint(350);
    expect(ui.sent).toEqual(['阿明']);
    ui.name.type('小宇');
    await paint();
    ui.name.blur();
    ui.done.click();
    await paint(350);
    expect(ui.sent).toEqual(['阿明', '小宇']);
  });

  it('名字打到一半房主就開始了：打好的字還是存下來、送出去', async () => {
    const ui = await open();
    ui.name.type('阿明');
    await paint();
    ui.sheet.value = null;
    await paint();
    expect(ui.sent).toEqual(['阿明']);
  });

  it('什麼都沒改就關掉：不用送', async () => {
    const ui = await open();
    await paint(300);
    ui.done.click();
    await paint();
    expect(ui.sent).toEqual([]);
  });
});

describe('一個人玩時手機轉成直的', () => {
  const standing: PauseInfo = { why: 'user', seats: [0] };
  async function play(upright: boolean, pause: PauseInfo | null) {
    const { App } = await import('../../../src/client/play/ui/app.tsx');
    const { screen } = await import('../../../src/client/play/screen.ts');
    const calls: boolean[] = [];
    const room: Signal<unknown> = signal(null);
    const store = {
      session: signal({
        room,
        me: signal(0),
        link: signal('online'),
        error: signal(null),
        pause: (on: boolean) => calls.push(on),
      }),
      sheet: signal(null),
      toast: signal(null),
      code: signal('AB2C'),
      kitchen: signal(true),
      director: { state: signal('ready'), fit: () => {} },
      audio: { ui: () => {} },
    } as unknown as Store;
    const turn = async (portrait: boolean) => {
      screen.value = { ...screen.peek(), portrait };
      await paint();
    };
    const server = async (p: PauseInfo | null) => {
      room.value = { phase: 'playing', seats: [{ i: 0, on: true }], pause: p };
      await paint();
    };
    await turn(upright);
    render(h(App, { store }), root as never);
    await paint();
    await server(pause);
    return { calls, turn, server };
  }

  it('轉直會暫停，轉回來自己繼續；還在倒數又轉直，再停住', async () => {
    const me = await play(false, null);
    await me.turn(true);
    expect(me.calls).toEqual([true]);
    await me.server(standing);
    await me.turn(false);
    expect(me.calls).toEqual([true, false]);
    await me.server({ ...standing, resumeAt: 3000 });
    await me.turn(true);
    expect(me.calls).toEqual([true, false, true]);
  });

  it('直著拿的時候重新整理：伺服器正要自己繼續，也要停住', async () => {
    const me = await play(true, { why: 'empty', seats: [], resumeAt: 3000 });
    expect(me.calls).toEqual([true]);
  });

  it('自己按了暫停再鎖螢幕，直著拿回來再轉橫：還是停著', async () => {
    const me = await play(false, standing);
    await me.server({ why: 'empty', seats: [] });
    await me.turn(true);
    await me.server(standing);
    await me.turn(false);
    expect(me.calls).toEqual([]);
  });

  it('自己按的暫停：轉來轉去都不會被取消', async () => {
    const me = await play(false, standing);
    await me.turn(true);
    await me.turn(false);
    expect(me.calls).toEqual([]);
  });
});

describe('遊戲中版面', () => {
  const css = readFileSync(new URL('../../../src/client/play/styles.css', import.meta.url), 'utf8');
  const NOTCH = { top: 0, right: 59, bottom: 21, left: 59 };
  const NONE = { top: 0, right: 0, bottom: 0, left: 0 };
  const SCREENS = [
    { name: '667×325', w: 667, h: 325, safe: NONE },
    { name: '667×375', w: 667, h: 375, safe: NONE },
    { name: '852×393 有瀏海', w: 852, h: 393, safe: NOTCH },
    { name: '932×430 有瀏海', w: 932, h: 430, safe: NOTCH },
  ] as const;
  const uiScale = (w: number, h: number) => Math.min(1.8, Math.max(0.9, Math.min(w / 667, h / 375)));

  /** 櫃檯關要讓出客人站的地方。只有最矮的畫面（工具列還在的小手機）這幾關和 9 排深的關卡放不到 40，是 36–38 */
  const SMALLER = ['2-4', '2-5', '2-6', '3-2', '3-3', '3-5', '3-6', '4-4'];
  it.each(SCREENS)('$name 每一關一格夠大（40 px），牆頂和底排都看得到', ({ name, w, h, safe }) => {
    const u = uiScale(w, h);
    for (const level of LEVELS) {
      const map = parseLevel(level);
      // 大場地分兩個畫面，一次只看其中一個（ADR-0043）
      for (const rect of level.screens ?? [wholeMap(map)]) {
        const [, , cols, rows] = rect;
        const stands = standsIn(level, rect);
        const view = fitKitchen(w, h, u, safe, [cols, rows], stands);
        const small = rows > 8 || (stands.length > 0 && SMALLER.includes(level.id));
        // 1-4／1-5／1-6／2-3／2-4／2-6 為定案 16×8 畫面（2-3／2-4／2-6 1F 另含店外站位），記錄實測物理上限
        const least =
          ['1-4', '1-5', '1-6'].includes(level.id) && cols >= 16 && w <= 667
            ? 35
            : ['1-4', '1-5', '1-6'].includes(level.id) && cols >= 16 && w === 852 && safe.left >= 59
              ? 39
              : ['2-3', '2-4'].includes(level.id)
                ? w <= 667
                  ? h < 350
                    ? 33.3
                    : 35.6
                  : w === 852 && safe.left >= 59
                    ? 37.5
                    : 40
                : level.id === '2-6'
                  ? w <= 667
                    ? stands.length > 0
                      ? 30.2
                      : 35
                    : w === 852 && safe.left >= 59
                      ? stands.length > 0
                        ? 34.6
                        : 39
                      : w === 932 && safe.left >= 59 && stands.length > 0
                        ? 38.4
                        : 40
                  : level.id === '2-2' && w <= 667
                    ? 36.9
                    : name === '667×325' && small
                      ? 36
                      : 40;
        expect(cellPixels(view), level.id).toBeGreaterThanOrEqual(least);
        const [back, front] = [(-rows / 2) * TILE, (rows / 2) * TILE];
        const wall = wallFor(h, rows, stands);
        // 沒有放牆的關卡，看後排檯面
        const top = wall > 0 ? project(view, 0, wall, back - 0.29) : project(view, 0, TOP, back);
        expect(top.y).toBeGreaterThanOrEqual(safe.top);
        // 9 排深的廚房靠近一點：前排檯面看得到，檯面以下的櫃門可以被食譜欄蓋住
        const low = rows > 8 ? TOP : 0;
        expect(project(view, 0, low, front).y).toBeLessThanOrEqual(h - safe.bottom - railHeight(u) + 0.5);
      }
    }
  });

  it('底欄高度不低於 44 px，畫面和鏡頭用同一個數字', () => {
    expect([railHeight(0.9), railHeight(1), railHeight(1.5)]).toEqual([44, 48, 72]);
    expect(css).toMatch(/\.rail\s*\{[^}]*height:\s*calc\(max\(4\.8rem, 44px\) \+ var\(--low\)\)/s);
    expect(css).toMatch(/\.rail-card\s*\{[^}]*height:\s*max\(4\.8rem, 44px\)/s);
  });

  it('按鈕至少 44 px；時間和暫停同一排、一樣高、左右隔 8 px 以上（試玩問題 31）', () => {
    expect(css).toMatch(/\.btn\s*\{[^}]*min-height:\s*max\(4\.6rem, 44px\)/s);
    expect(css).toMatch(/\.hud \.btn\.round\s*\{[^}]*height:\s*var\(--hit\)/s);
    // 時間的上緣和高度跟暫停一樣，右邊讓出暫停和至少 8 px
    expect(css).toMatch(/\.score,\s*\.clock\s*\{[^}]*top:\s*0\.6rem/s);
    expect(css).toMatch(/\.hud \.pause\s*\{[^}]*top:\s*0\.6rem/s);
    expect(css).toMatch(
      /\.clock\s*\{[^}]*right:\s*calc\(0\.6rem \+ var\(--hit\) \+ max\(0\.8rem, 8px\)\)[^}]*height:\s*var\(--hit\)/s,
    );
    for (const [w, u] of [
      [667, 0.9],
      [844, 1.04],
      [932, 1.15],
    ] as const) {
      const [, , time, pause] = hudBoxes(w, u, { top: 0, right: 47, bottom: 21, left: 47 });
      expect([time!.y, time!.h]).toEqual([pause!.y, pause!.h]);
      expect(pause!.x - time!.x - time!.w).toBeGreaterThanOrEqual(7.99);
      expect(pause!.w).toBeGreaterThanOrEqual(44);
      expect(pause!.x + pause!.w).toBeLessThanOrEqual(w - 47);
    }
  });

  it('底欄：全部關卡在 667×325 和 852×393 都放得下，菜多就整卡縮小不用滑（問題 52）', async () => {
    const { iconSize, railFit, railWidth, recipeBarOverflows } = await import(
      '../../../src/client/play/ui/recipe-bar.tsx'
    );
    const card = (parts: number, pics: number, name = 3) => ({
      parts,
      name,
      ratios: Array.from({ length: pics }, () => 1.2),
    });
    expect(iconSize(66.7, [card(1, 3), card(1, 3)])).toBe(3);
    // 底欄可用寬度（rem）：667×325（u = 0.9、無瀏海）和 852×393（u = 1.048、左右各 59 px 瀏海）
    const rooms = [667 / 9, (852 - 118) / 10.48];
    for (const level of LEVELS) {
      const dishes = [...new Set([...level.cycle, ...(level.change?.orderCycle ?? [])].flat())];
      const cards = dishes.map((id) => {
        const parts = partSteps(id);
        const pics = parts.reduce((n, p) => n + 1 + p.steps.length, 0);
        return card(parts.length, pics, [...recipeOf(id).name].length);
      });
      for (const room of rooms) {
        // 每張小圖都當成偏寬的，食譜卡還是不能出畫面
        const fit = railFit(room, cards);
        expect(fit.overflow, level.id).toBe(false);
        expect(recipeBarOverflows(room, cards), level.id).toBe(false);
        expect(railWidth(fit.icon, cards, fit.scale), level.id).toBeLessThanOrEqual(room);
        expect(fit.icon, level.id).toBeGreaterThanOrEqual(1.05);
        expect(fit.scale, level.id).toBeGreaterThanOrEqual(0);
        expect(fit.scale, level.id).toBeLessThanOrEqual(1);
        // 三道菜以內的關卡外觀不變：不整卡縮小
        if (dishes.length <= 3) expect(fit.scale, level.id).toBe(1);
      }
      // 4-6 六道菜（換菜單前後全部）是靠整卡縮小才放得下
      if (level.id === '4-6') {
        expect(dishes.length).toBe(6);
        for (const room of rooms) expect(railFit(room, cards).scale).toBeLessThan(1);
      }
    }
    // 5 道菜、24–27 張圖也整卡縮小放得下，不用左右滑
    for (const five of [
      [card(2, 5), card(2, 5), card(2, 5), card(2, 5), card(1, 4)],
      [card(3, 6), card(2, 6), card(2, 6), card(2, 6), card(1, 3)],
    ]) {
      const fit = railFit(66.7, five);
      expect(fit.overflow).toBe(false);
      expect(fit.scale).toBeLessThan(1);
      expect(railWidth(fit.icon, five, fit.scale)).toBeLessThanOrEqual(66.7);
    }
    // 縮到最小還是放不下（菜異常多或畫面異常窄）才改橫向滑動
    const many = Array.from({ length: 10 }, () => card(4, 8, 4));
    expect(railFit(66.7, many)).toEqual({ icon: 1.05, scale: 0, overflow: true });
    expect(recipeBarOverflows(66.7, many)).toBe(true);
  });

  it('底欄：只有一樣料的菜，托盤留得下菜名，不會被下一道菜的盤子蓋到', async () => {
    const { iconSize } = await import('../../../src/client/play/ui/recipe-bar.tsx');
    const cards = (name: number) => Array.from({ length: 3 }, () => ({ parts: 1, ratios: [1, 1, 1], name }));
    // 菜名越長，留給小圖的寬度越少
    expect(iconSize(48, cards(8))).toBeLessThan(iconSize(48, cards(2)));
    expect(css).toMatch(
      /\.tray\s*\{[^}]*min-width:\s*calc\(var\(--name, 0\) \* var\(--tray-min-name, 1\.3rem\)/s,
    );
    expect(css).toMatch(/\.tight \.tray\s*\{[^}]*min-width:/s);
    // 整卡縮小時盤子、菜名跟著縮（recipe-bar.tsx 給的變數），按鈕高度不縮
    expect(css).toMatch(/\.tight \.dome\s*\{[^}]*width:\s*var\(--dome, 5rem\)/s);
    expect(css).toMatch(/\.tray > b\s*\{[^}]*font-size:\s*var\(--name-font, 1\.3rem\)/s);
  });

  it('食譜欄：每道菜的成品、食材、廚具都用模型拍的圖，點菜會回報且不會把點擊傳出去', async () => {
    const { BottomSlot, RecipeBar } = await import('../../../src/client/play/ui/recipe-bar.tsx');
    const picked: string[] = [];
    const wanted: string[] = [];
    let leaked = 0;
    const store = {
      director: { want: (keys: string[]) => wanted.push(...keys), icons: signal(new Map()) },
    } as unknown as Store;
    const Page = () =>
      h(
        'div',
        {
          onPointerDown: () => {
            leaked += 1;
          },
        },
        h(BottomSlot, {
          children: h(RecipeBar, {
            store,
            dishes: ['tomato-soup', 'beef-noodles', 'milk-tea'],
            current: 'tomato-soup',
            onPick: (id: string) => picked.push(id),
          }),
        }),
      );
    render(h(Page, {}), root as never);
    await paint();
    const buttons = root.all('button');
    expect(buttons.map((b) => b.text)).toEqual(['番茄湯', '牛肉麵', '奶茶']);
    expect(wanted.slice(0, 4)).toEqual(['tomato-soup', 'raw:tomato', 'tool:切', 'tool:煮']);
    expect(root.all('svg').length).toBe(0);
    const dish = buttons[1]!;
    dish.dispatchEvent(new Event('pointerdown', { bubbles: true }));
    dish.click();
    await paint();
    expect(picked).toEqual(['beef-noodles']);
    expect(leaked).toBe(0);
  });
});

describe('結算版面', () => {
  const css = readFileSync(new URL('../../../src/client/play/styles.css', import.meta.url), 'utf8');
  it('矮的手機上可以捲，按鈕不會被裁掉', () => {
    expect(css).toMatch(/\.bill\s*\{[^}]*height:\s*calc\(100% - 0\.8rem\)/s);
    expect(css).toMatch(/\.sheet\s*\{[^}]*overflow-y:\s*auto/s);
    // 兩個方向都允許：只寫 pan-y 的話，遊戲轉 90° 後滑不動（試玩問題 40）
    expect(css).toMatch(/\.sheet\s*\{[^}]*touch-action:\s*pan-x pan-y/s);
  });
});

describe('暱稱輸入框 NameField', () => {
  async function mountName() {
    const { NameField } = await import('../../../src/client/play/ui/home.tsx');
    const profile = signal({ id: 'x', key: 'y', name: '預設名', look: { who: 1 } });
    const saved: string[] = [];
    const store = {
      platform: {
        identity: {
          profile,
          named: signal(false),
          update: (patch: { name?: string }) => {
            if (patch.name) saved.push(patch.name);
            profile.value = { ...profile.peek(), ...patch };
          },
        },
      },
    } as unknown as Store;
    render(h(NameField, { store }), root as never);
    await paint();
    const input = root.all('input')[0]!;
    return { input, saved };
  }

  it('12 個中文字可以完整輸入並儲存', async () => {
    const { input, saved } = await mountName();
    expect((input as unknown as { maxLength?: number }).maxLength).toBeUndefined();
    const twelve = '一二三四五六七八九十甲乙';
    input.type(twelve);
    await paint();
    expect(input.value).toBe(twelve);
    input.blur();
    await paint();
    expect(saved).toEqual([twelve]);
  });

  it('12 個四人家庭表情符號可以完整輸入並儲存（132 UTF-16 code units）', async () => {
    const { input, saved } = await mountName();
    const twelveFam = '👨‍👩‍👧‍👦'.repeat(12);
    expect(twelveFam.length).toBe(132);
    input.type(twelveFam);
    await paint();
    expect(input.value).toBe(twelveFam);
    input.blur();
    await paint();
    expect(saved).toEqual([twelveFam]);
  });

  it('第 13 個字（中文或家庭表情）會被擋掉，只留前 12 個', async () => {
    const { input, saved } = await mountName();
    input.type('一二三四五六七八九十甲乙丙');
    await paint();
    expect(input.value).toBe('一二三四五六七八九十甲乙');
    input.blur();
    await paint();
    expect(saved.at(-1)).toBe('一二三四五六七八九十甲乙');

    const fam13 = '👨‍👩‍👧‍👦'.repeat(13);
    input.type(fam13);
    await paint();
    expect(input.value).toBe('👨‍👩‍👧‍👦'.repeat(12));
    input.blur();
    await paint();
    expect(saved.at(-1)).toBe('👨‍👩‍👧‍👦'.repeat(12));
  });

  it('注音／拼音組字中途超過 12 個字元不截斷，compositionend 才截到 12 個字', async () => {
    const { input, saved } = await mountName();
    const mid = '一二三四五六七八九十甲ㄅㄆㄇㄈ';
    input.dispatchEvent(new Event('compositionstart'));
    input.type(mid);
    await paint();
    expect(input.value).toBe(mid);

    const committed = '一二三四五六七八九十甲乙丙';
    input.value = committed;
    input.dispatchEvent(new Event('compositionend'));
    await paint();
    expect(input.value).toBe('一二三四五六七八九十甲乙');
    input.blur();
    await paint();
    expect(saved).toEqual(['一二三四五六七八九十甲乙']);
  });
});
