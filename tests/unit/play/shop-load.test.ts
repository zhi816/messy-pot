import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { nextOpen } from '../../../src/client/play/model/hud.ts';
import {
  CARD_AFTER_MS,
  CARD_MIN_MS,
  mayReveal,
  needsReload,
  RETRY_MS,
  ShopLoader,
  SLOW_MS,
} from '../../../src/client/play/model/shop-load.ts';

/** 進關只能看到載入畫面或新店面（問題 32）：下載的狀態和重試 */
describe('新店面下載', () => {
  beforeEach(() => {
    vi.useFakeTimers();
    vi.spyOn(console, 'warn').mockImplementation(() => {});
  });
  afterEach(() => {
    vi.useRealTimers();
    vi.restoreAllMocks();
  });

  const make = (fetch: (id: string) => Promise<string>) => {
    const changed = vi.fn();
    return { loader: new ShopLoader<string>(fetch, changed), changed };
  };
  const all = () => vi.advanceTimersByTimeAsync(RETRY_MS.reduce((a, b) => a + b, 0));

  it('下載中沒有東西可畫，好了才拿得到；同一間只抓一次', async () => {
    let done!: (v: string) => void;
    const fetch = vi.fn(() => new Promise<string>((r) => (done = r)));
    const { loader, changed } = make(fetch);
    loader.want('4-1');
    loader.want('4-1');
    expect(loader.state('4-1')).toBe('loading');
    expect(loader.get('4-1')).toBeUndefined();
    done('shop');
    await vi.advanceTimersByTimeAsync(0);
    expect(loader.state('4-1')).toBe('ready');
    expect(loader.get('4-1')).toBe('shop');
    expect(fetch).toHaveBeenCalledTimes(1);
    expect(changed).toHaveBeenCalledWith('4-1');
  });

  it('失敗自動重試，中途成功就好', async () => {
    const fetch = vi.fn().mockRejectedValueOnce(new Error('offline')).mockResolvedValue('shop');
    const { loader } = make(fetch);
    loader.want('4-1');
    await all();
    expect(loader.get('4-1')).toBe('shop');
    expect(fetch).toHaveBeenCalledTimes(2);
  });

  it('一直失敗就停在 failed，再要一次也不偷偷重來；按再試一次才重抓', async () => {
    let ok = false;
    const fetch = vi.fn(async () => {
      if (!ok) throw new Error('offline');
      return 'shop';
    });
    const { loader } = make(fetch);
    loader.want('4-1');
    await all();
    expect(loader.state('4-1')).toBe('failed');
    expect(fetch).toHaveBeenCalledTimes(RETRY_MS.length + 1);
    loader.want('4-1');
    expect(loader.state('4-1')).toBe('failed');
    ok = true;
    expect(loader.retry('4-1')).toBe(false);
    expect(loader.state('4-1')).toBe('loading');
    await vi.advanceTimersByTimeAsync(0);
    expect(loader.get('4-1')).toBe('shop');
  });

  it('下載卡住先給按鈕，之後載完照樣能用', async () => {
    let done!: (v: string) => void;
    const { loader } = make(() => new Promise<string>((r) => (done = r)));
    loader.want('4-1');
    await vi.advanceTimersByTimeAsync(SLOW_MS);
    expect(loader.state('4-1')).toBe('failed');
    done('shop');
    await vi.advanceTimersByTimeAsync(0);
    expect(loader.state('4-1')).toBe('ready');
    expect(loader.get('4-1')).toBe('shop');
  });

  it('換關以後不用的店放掉，下載中的先留著', async () => {
    const waiting = new Map<string, (v: string) => void>();
    const { loader } = make((id) => new Promise<string>((r) => waiting.set(id, r)));
    loader.want('4-1');
    loader.want('1-5');
    waiting.get('4-1')!('a');
    await vi.advanceTimersByTimeAsync(0);
    loader.keepOnly(new Set(['1-6']));
    expect(loader.ids()).toEqual(['1-5']);
  });

  it('程式檔載失敗要重開網頁，模型檔失敗直接重抓', async () => {
    expect(needsReload(new TypeError('Failed to fetch dynamically imported module: x.js'))).toBe(true);
    expect(needsReload(new TypeError('Importing a module script failed.'))).toBe(true);
    expect(needsReload(new Error('fetch for "a.glb" responded with 503'))).toBe(false);
    const { loader } = make(async () => {
      throw new TypeError('Failed to fetch dynamically imported module: theme.js');
    });
    loader.want('4-1');
    await all();
    expect(loader.retry('4-1')).toBe(true);
  });
});

describe('載入卡不閃一下', () => {
  it('很快載好（卡片還沒出現）馬上掀開；出現了就至少停一下', () => {
    expect(mayReveal(0)).toBe(true);
    expect(mayReveal(CARD_AFTER_MS - 1)).toBe(true);
    expect(mayReveal(CARD_AFTER_MS)).toBe(false);
    expect(mayReveal(CARD_AFTER_MS + CARD_MIN_MS - 1)).toBe(false);
    expect(mayReveal(CARD_AFTER_MS + CARD_MIN_MS)).toBe(true);
  });
});

describe('結算時先抓哪一關', () => {
  it('清單裡後面第一個開得了的；鎖住的跳過，最後一關沒有下一關', () => {
    expect(nextOpen('4-1', new Set(['4-1', '4-2', '4-3']), new Map())?.id).toBe('4-2');
    expect(nextOpen('4-1', new Set(['4-1', '4-3']), new Map())?.id).toBe('4-3');
    expect(nextOpen('4-1', new Set(['4-1']), new Map())).toBeUndefined();
  });
});
