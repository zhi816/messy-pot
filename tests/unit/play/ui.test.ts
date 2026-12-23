import { type Signal, signal } from '@preact/signals';
import { h, render } from 'preact';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { Store } from '../../../src/client/play/store.ts';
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
