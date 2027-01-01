import { readFileSync } from 'node:fs';
import { signal } from '@preact/signals';
import { h, render } from 'preact';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { pinned } from '../../../src/client/play/model/keyboard.ts';
import type { Store } from '../../../src/client/play/store.ts';
import { LEVELS } from '../../../src/shared/levels/index.ts';
import { fakeDom, type Node, paint } from '../../helpers/tiny-dom.ts';

/** 畫面元件有沒有把修法接上去。這幾項的算法各自有人測，但拿掉元件裡那一行以前不會有測試失敗 */

let root: Node;
beforeEach(() => {
  vi.resetModules();
  ({ root } = fakeDom());
});
afterEach(() => {
  render(null, root as never);
  vi.unstubAllGlobals();
});

/** Preact 依情況寫 className 屬性或走 setAttribute，兩個都看 */
const classOf = (n: Node): string =>
  (n as unknown as { class?: string; className?: string }).className ??
  (n as unknown as { class?: string }).class ??
  n.attrs.class ??
  '';

function stubStore(more: object = {}): Store {
  return {
    platform: {
      saves: { records: signal(new Map()), login: signal(null) },
      identity: {
        named: signal(false),
        profile: signal({ id: 'x', key: 'y', name: '測試A', look: { who: 1 } }),
        update: () => {},
      },
      invite: { roomFromUrl: () => null },
    },
    director: {
      icons: signal(new Map()),
      want: () => {},
      prepare: () => {},
      shopState: () => 'ready',
      state: signal('ready'),
      progress: signal(1),
    },
    audio: { ui: () => {}, settings: signal({ music: 0 }) },
    busy: signal(false),
    session: signal(null),
    retrying: signal(false),
    code: signal(''),
    mirror: signal(null),
    sheet: signal(null),
    say: () => {},
    ...more,
  } as unknown as Store;
}

describe('大廳選關卡片', () => {
  it('超過五個字的店名用小字，小手機上才不會超出卡片（問題 16）', async () => {
    const { Lobby } = await import('../../../src/client/play/ui/lobby.tsx');
    const room = {
      code: 'AB2C',
      host: 0,
      level: '4-1',
      unlocked: LEVELS.map((l) => l.id),
      seats: [{ i: 0, name: '測試A', on: true, ready: false, wait: false, look: { who: 1 } }],
    };
    render(
      h(Lobby, { store: stubStore(), session: { me: signal(0) } as never, room: room as never }),
      root as never,
    );
    await paint();
    const names = root.all('b').filter((b) => LEVELS.some((l) => l.name === b.text));
    expect(names.length).toBeGreaterThanOrEqual(LEVELS.filter((l) => l.name.length > 5).length);
    expect(names.some((b) => b.text.length > 5)).toBe(true);
    for (const b of names) expect(classOf(b) === 'long', b.text).toBe(b.text.length > 5);
    // 小字的樣式真的比平常小
    const css = readFileSync('src/client/play/styles.css', 'utf8');
    const size = (selector: string) =>
      Number(new RegExp(`\\n${selector} \\{[^}]*?font-size: ([\\d.]+)rem`).exec(css)?.[1]);
    expect(size('\\.label b\\.long')).toBeLessThan(size('\\.label b'));
  });
});

describe('首頁', () => {
  it('看得到目前版本，點下去開更新內容（問題 17）', async () => {
    const { Home } = await import('../../../src/client/play/ui/home.tsx');
    const { VERSION } = await import('../../../src/client/play/model/notes.ts');
    const store = stubStore();
    render(h(Home, { store }), root as never);
    await paint();
    const button = root.all('button').find((b) => b.text === `v${VERSION}`);
    expect(button).toBeTruthy();
    button!.click();
    expect(store.sheet.value).toBe('notes');
  });

  it('手機打字時，正在打的那一列搬到鍵盤上方（問題 3）', async () => {
    const { NameField } = await import('../../../src/client/play/ui/home.tsx');
    const { typing } = await import('../../../src/client/play/screen.ts');
    render(h(NameField, { store: stubStore() }), root as never);
    await paint();
    const field = root.all('label')[0]!;
    expect(field.style.top).toBeFalsy();
    const area = { x: 10, y: 5, w: 600, h: 140 };
    field.all('input')[0]!.type('測試');
    typing.value = area;
    await paint();
    const want = pinned(area) as Record<string, string | number>;
    expect(Object.keys(want).length).toBeGreaterThan(0);
    for (const [key, value] of Object.entries(want))
      expect(String(field.style[key]), key).toContain(String(value));
  });
});

describe('食譜欄', () => {
  it('小手機放不下時整張卡縮小，不是擠出畫面（問題 52）', async () => {
    const { RecipeBar, railFit } = await import('../../../src/client/play/ui/recipe-bar.tsx');
    const { screen } = await import('../../../src/client/play/screen.ts');
    const { menuOf, partSteps } = await import('../../../src/client/play/model/hud.ts');
    const { partPic, toolPic } = await import('../../../src/client/play/model/pictures.ts');
    const { recipeOf } = await import('../../../src/shared/recipes.ts');
    const paintAt = async (w: number, id: string) => {
      render(null, root as never);
      screen.value = { ...screen.peek(), w, h: 325, u: 1, safe: { top: 0, right: 0, bottom: 0, left: 0 } };
      const dishes = menuOf(LEVELS.find((l) => l.id === id)!);
      render(h(RecipeBar, { store: stubStore(), dishes, current: null, onPick: () => {} }), root as never);
      await paint();
      return root.all('div').find((d) => classOf(d).startsWith('rail-cards'))!;
    };
    // 哪一關要縮由 railFit 決定（它自己另有測試）；這裡看元件有沒有照著給尺寸
    const full: string[] = [];
    let shrunk = 0;
    for (const level of LEVELS) {
      for (const w of [667, 844]) {
        const bar = await paintAt(w, level.id);
        const cards = menuOf(level).map((id) => ({
          parts: partSteps(id).length,
          ratios: partSteps(id)
            .flatMap((p) => [partPic(p), ...p.steps.map(toolPic)])
            .map(() => 1),
          name: [...recipeOf(id).name].length,
        }));
        const small = railFit(w / 10, cards).scale < 1;
        if (small) shrunk++;
        if ((bar.style['--dome'] === undefined) === small) full.push(`${level.id} ${w}`);
      }
    }
    expect(shrunk).toBeGreaterThan(0);
    expect(full).toEqual([]);
  });
});

describe('遊戲中的畫面', () => {
  /** me=1 不是房主（房主是 0） */
  async function hud(level: string, lesson: { text: string } | null, pause: object | null = null) {
    const { Hud } = await import('../../../src/client/play/ui/kitchen.tsx');
    const calls: string[] = [];
    const store = stubStore({
      director: {
        icons: signal(new Map()),
        want: () => {},
        lesson: () => lesson,
        crossOver: () => calls.push('crossOver'),
      },
      leave: () => calls.push('leave'),
    });
    const session = {
      me: signal(1),
      tick: () => 0,
      entities: new Map(),
      link: signal('online'),
      quality: signal({ level: 'good' }),
      serverNow: () => 0,
      pause: () => calls.push('pause'),
      quitLevel: () => calls.push('quitLevel'),
      skipWait: () => {},
      emote: () => {},
      drop: () => {},
    };
    const seat = (i: number) => ({
      i,
      name: `測試${i}`,
      on: true,
      ready: true,
      wait: false,
      look: { who: 1 },
    });
    const room = { level, host: 0, seats: [seat(0), seat(1)], pause };
    render(h(Hud, { store, session: session as never, room: room as never }), root as never);
    await paint();
    const button = (text: string) => root.all('button').find((b) => b.text === text);
    return { calls, button };
  }

  it('新玩法的步驟顯示在提示框裡（問題 83）', async () => {
    await hud('1-4', { text: '點候位的客人' });
    const boxes = [...root.all('p'), ...root.all('button')].filter((n) => classOf(n).startsWith('coach'));
    expect(boxes.map((n) => n.text)).toEqual(['點候位的客人']);
  });

  it('「點樓梯去2F」那行字本身按得下去，按了就上樓（問題 84）', async () => {
    const k = await hud('1-5', { text: '點樓梯去2F' });
    const line = k.button('點樓梯去2F');
    expect(line).toBeTruthy();
    line!.click();
    expect(k.calls).toEqual(['crossOver']);
  });

  it('暫停時不是房主也能回選關，先問一次再送出（問題 64）', async () => {
    const k = await hud('4-1', null, { why: 'user', seats: [1] });
    expect(k.button('回選關')).toBeTruthy();
    k.button('回選關')!.click();
    await paint();
    expect(k.calls).toEqual([]);
    const confirm = root.all('button').filter((b) => b.text === '回選關');
    expect(confirm).toHaveLength(1);
    confirm[0]!.click();
    expect(k.calls).toEqual(['quitLevel']);
  });
});
