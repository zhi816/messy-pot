import { readFileSync } from 'node:fs';
import { type Signal, signal } from '@preact/signals';
import { h, render } from 'preact';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cellPixels, fitView, RAIL, STRIP } from '../../../src/client/play/model/view.ts';
import type { Store } from '../../../src/client/play/store.ts';
import { LEVELS } from '../../../src/shared/levels/index.ts';
import { parseLevel } from '../../../src/shared/levels/parse.ts';
import { DEFAULT_LOOK } from '../../../src/shared/look.ts';
import type { PauseInfo } from '../../../src/shared/protocol.ts';
import { fakeDom, type Node, paint } from '../../helpers/tiny-dom.ts';

vi.mock('../../../src/client/play/ui/kitchen.tsx', () => ({ Hud: () => null, Intro: () => null }));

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
    const profile = signal({ id: 'x', key: 'y', name: '小宇', look: DEFAULT_LOOK });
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
  const SCREENS = [
    { name: '667×325', w: 667, h: 325, before: 41.58 },
    { name: '667×375', w: 667, h: 375, before: 42.51 },
    { name: '852×393', w: 852, h: 393, before: 51.29 },
    { name: '932×430', w: 932, h: 430, before: 56.12 },
  ] as const;
  const MAPS = ['1-6', '2-6', '3-6'] as const;

  const uiScale = (w: number, h: number) => Math.min(1.8, Math.max(0.9, Math.min(w / 667, h / 375)));
  const kitchenPad = (w: number, h: number, safe = { top: 0, right: 0, bottom: 0, left: 0 }) => {
    const u = uiScale(w, h);
    return {
      top: safe.top + STRIP * u,
      right: safe.right + 6 * u,
      bottom: safe.bottom + RAIL * u,
      left: safe.left + 6 * u,
    };
  };

  it('上下留白合計仍是 50 px，底欄 44、上緣只留 6', () => {
    expect(STRIP).toBe(6);
    expect(RAIL).toBe(44);
    expect(STRIP + RAIL).toBe(50);
    expect(STRIP + RAIL).toBeLessThanOrEqual(50);
  });

  it('安全區會加進上下留白，Home 條不會蓋住底欄', () => {
    const pad = kitchenPad(667, 375, { top: 0, right: 47, bottom: 21, left: 47 });
    expect(pad.top).toBe(6);
    expect(pad.bottom).toBe(65);
    expect(pad.left).toBe(53);
    expect(pad.right).toBe(53);
  });

  it.each(SCREENS)('$name 最大地圖格子不比改版前小', ({ w, h, before }) => {
    const pad = kitchenPad(w, h);
    for (const id of MAPS) {
      const level = LEVELS.find((l) => l.id === id)!;
      const map = parseLevel(level);
      const screens = level.screens ?? ([[0, 0, map.grid.w, map.grid.h]] as const);
      for (const [, , sw, sh] of screens) {
        const view = fitView(w, h, pad, sw, sh);
        expect(cellPixels(view)).toBeGreaterThanOrEqual(before - 0.01);
      }
    }
  });

  it('按鈕與底欄維持至少 44 px 觸控高度，並吃 safe-area', () => {
    expect(css).toMatch(/\.btn\s*\{[^}]*min-height:\s*4\.6rem/s);
    expect(css).toMatch(/\.rail\s*\{[^}]*height:\s*4\.4rem/s);
    expect(css).toMatch(/\.rail-card\s*\{[^}]*min-width:\s*4\.4rem/s);
    expect(css).toMatch(/\.rail-card\s*\{[^}]*min-height:\s*4\.1rem/s);
    expect(css).toMatch(/\.rail-card\s*\{[^}]*flex:\s*0 1 auto/s);
    expect(css).toMatch(/\.rail-cards\s*\{[^}]*justify-content:\s*space-evenly/s);
    expect(css).toMatch(/env\(safe-area-inset-top\)/);
    expect(css).toMatch(/env\(safe-area-inset-bottom\)/);
    expect(css).toMatch(/\.score-chip/);
    expect(css).toMatch(/\.clock-chip/);
    expect(css).not.toMatch(/\.strip\s*\{/);
  });

  it('做法欄一次排出每道菜的成品和材料，點菜會回報且不會把點擊傳出去', async () => {
    const { BottomSlot, RecipeBar } = await import('../../../src/client/play/ui/recipe-bar.tsx');
    const picked: string[] = [];
    let leaked = 0;
    const store = {
      director: { want: () => {}, icons: signal(new Map()) },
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
            dishes: ['plain-noodles', 'beef-noodles', 'cucumber-salad', 'milk-tea', 'grilled-toast'],
            current: 'plain-noodles',
            onPick: (id: string) => picked.push(id),
          }),
        }),
      );
    render(h(Page, {}), root as never);
    await paint();
    const buttons = root.all('button');
    expect(buttons.length).toBe(5);
    expect(buttons[0]!.text).toContain('陽春麵');
    expect(buttons[1]!.text).toContain('牛肉麵');
    expect(root.all('svg').length).toBeGreaterThanOrEqual(8);
    expect(root.all('span').length).toBeGreaterThanOrEqual(6);
    const dish = buttons[1]!;
    dish.dispatchEvent(new Event('pointerdown', { bubbles: true }));
    dish.click();
    await paint();
    expect(picked).toEqual(['beef-noodles']);
    expect(css).toMatch(/\.ui \.rail/);
    expect(css).toMatch(/\.rail-cards/);
    expect(css).toMatch(/\.result \.side\s*\{[^}]*max-height:\s*calc\(100% - 1\.2rem\)/s);
    expect(css).toMatch(/\.result \.side\s*\{[^}]*overflow-y:\s*auto/s);
    expect(css).toMatch(/\.result \.side\s*\{[^}]*touch-action:\s*pan-y/s);
    expect(css).toMatch(/\.rail-dome\s*\{[^}]*overflow:\s*hidden/s);
    expect(css).toMatch(/\.rail-dome\s*\{[^}]*border-radius:\s*50%/s);
    expect(css).toMatch(/\.rail-bit \.pic img\s*\{[^}]*drop-shadow/s);
    expect(css).not.toMatch(/\.rail-card-dish \.pic img/);
    expect(leaked).toBe(0);
  });
});
