import { h, render } from 'preact';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { Store } from '../../../src/client/play/store.ts';
import { fakeDom, type Node, paint } from '../../helpers/tiny-dom.ts';

/** 問題 28：網頁開著的時候遊戲更新了，在首頁和大廳要提醒，玩的時候不吵 */
let root: Node;
beforeEach(() => {
  vi.resetModules();
  vi.useFakeTimers({ toFake: ['setInterval', 'clearInterval'] });
  ({ root } = fakeDom());
});
afterEach(() => {
  render(null, root as never);
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

const load = () => import('../../../src/client/play/update.ts');
const reply = (body: string, ok = true) =>
  (async () => new Response(body, { status: ok ? 200 : 503 })) as typeof fetch;

describe('線上現在是哪一版', () => {
  it('讀得到版本號', async () => {
    const { onlineVersion } = await load();
    expect(await onlineVersion(reply('{"version":"0.1.5"}'))).toBe('0.1.5');
  });

  it.each([
    ['還沒有這個檔案的舊版本會回首頁的 HTML', reply('<!doctype html><title>一鍋亂</title>')],
    ['格式不對', reply('{"version":5}')],
    ['空的', reply('null')],
    ['伺服器出錯', reply('{"version":"0.1.5"}', false)],
    [
      '沒網路',
      (async () => {
        throw new TypeError('offline');
      }) as typeof fetch,
    ],
  ])('%s：當作不知道，不亂提醒', async (_, get) => {
    const { onlineVersion } = await load();
    expect(await onlineVersion(get)).toBeNull();
  });
});

describe('什麼時候問、什麼時候提醒', () => {
  async function watch(online: () => string | null, idle = () => true) {
    const mod = await load();
    let hidden = false;
    let back = () => {};
    vi.stubGlobal('document', {
      get hidden() {
        return hidden;
      },
      addEventListener: (_: string, fn: () => void) => {
        back = fn;
      },
      removeEventListener: () => {},
    });
    const look = vi.fn(async () => online());
    const stop = mod.watchUpdate(idle, look, '0.1.4');
    return {
      updated: mod.updated,
      look,
      stop,
      wait: () => vi.advanceTimersByTimeAsync(mod.LOOK_EVERY_MS),
      show: async (on: boolean) => {
        hidden = !on;
        back();
        await vi.advanceTimersByTimeAsync(0);
      },
    };
  }

  it('大廳開著，線上換了新版：半分鐘內提醒', async () => {
    let online = '0.1.4';
    const w = await watch(() => online);
    await w.wait();
    expect(w.updated.value).toBe(false);
    online = '0.1.5';
    await w.wait();
    expect(w.updated.value).toBe(true);
    // 又讀不到：已經知道更新了，不要收回
    online = null as never;
    await w.wait();
    expect(w.updated.value).toBe(true);
  });

  it('正在玩：不問；玩完回大廳才提醒', async () => {
    let lobby = false;
    const w = await watch(
      () => '0.1.5',
      () => lobby,
    );
    await w.wait();
    await w.wait();
    expect(w.look).not.toHaveBeenCalled();
    expect(w.updated.value).toBe(false);
    lobby = true;
    await w.wait();
    expect(w.updated.value).toBe(true);
  });

  it('切到別的 App：背景不問，一回來就問', async () => {
    const w = await watch(() => '0.1.5');
    await w.show(false);
    await w.wait();
    expect(w.look).not.toHaveBeenCalled();
    await w.show(true);
    expect(w.updated.value).toBe(true);
  });

  it('停掉之後不再問', async () => {
    const w = await watch(() => '0.1.5');
    w.stop();
    await w.wait();
    expect(w.look).not.toHaveBeenCalled();
  });
});

it('提醒的按鈕：有更新才出現，按了重新整理', async () => {
  const { updated } = await load();
  const { UpdateNotice } = await import('../../../src/client/play/ui/update.tsx');
  const reload = vi.fn();
  vi.stubGlobal('location', { reload });
  const store = { audio: { ui: () => {} } } as unknown as Store;
  render(h(UpdateNotice, { store }), root as never);
  await paint();
  expect(root.all('button')).toHaveLength(0);
  updated.value = true;
  await paint();
  const [button] = root.all('button');
  expect(button!.text).toBe('遊戲更新了重新整理');
  button!.click();
  expect(reload).toHaveBeenCalledOnce();
});
