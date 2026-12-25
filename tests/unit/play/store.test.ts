import { type Signal, signal } from '@preact/signals';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { GameAudio } from '../../../src/client/audio/index.ts';
import type { Platform, Session } from '../../../src/client/contract.ts';
import type { Director } from '../../../src/client/play/scene/director.ts';
import type { Store } from '../../../src/client/play/store.ts';
import { DEFAULT_LOOK } from '../../../src/shared/look.ts';
import type { ErrorCode, RoomState } from '../../../src/shared/protocol.ts';

/** 進出房間的規則：被請出去、連不上、房間關了，網址和座位該不該留 */
class FakePage extends EventTarget {
  hidden = false;
  visibilityState = 'visible';
  show(on: boolean): void {
    this.hidden = !on;
    this.visibilityState = on ? 'visible' : 'hidden';
    this.dispatchEvent(new Event('visibilitychange'));
  }
}

interface FakeSession extends Session {
  code: string;
  open: boolean;
  left: (boolean | undefined)[];
  error: Signal<ErrorCode | 'offline' | null>;
  room: Signal<RoomState | null>;
  me: Signal<number>;
  map: Signal<never>;
}

let page: FakePage;
let made: FakeSession[];
let urls: (string | null)[];
let refreshed: number;
let told: number;
let awake: string[];
let uiSfx: string[];
let create: () => Promise<{ ok: true; code: string } | { ok: false; why: string }>;
let store: Store;

const settle = () => new Promise((done) => setTimeout(done, 0));
const room = (patch: Partial<RoomState> = {}): RoomState =>
  ({
    code: 'AB2C',
    phase: 'lobby',
    level: '1-1',
    seats: [],
    host: 0,
    unlocked: ['1-1'],
    ...patch,
  }) as RoomState;

beforeEach(async () => {
  page = new FakePage();
  [made, urls, refreshed, told, awake, uiSfx] = [[], [], 0, 0, [], []];
  vi.stubGlobal('document', page);
  vi.stubGlobal('matchMedia', () => ({ matches: false }));
  vi.stubGlobal('navigator', {
    wakeLock: {
      request: async () => {
        awake.push('on');
        return { release: async () => void awake.push('off') };
      },
    },
  });
  vi.resetModules();
  const { Store } = await import('../../../src/client/play/store.ts');
  const connect = (o: { code: string; open: boolean }) => {
    const s = {
      ...o,
      left: [],
      link: signal('online'),
      quality: signal({ rtt: 0, jitter: 0, level: 'good' }),
      room: signal<RoomState | null>(null),
      me: signal(-1),
      error: signal<ErrorCode | 'offline' | null>(null),
      map: signal(null),
      terrain: signal(null),
      entities: new Map(),
      onEvent: () => () => {},
      loaded: () => void told++,
      leave: (keep?: boolean) => void s.left.push(keep),
    } as unknown as FakeSession;
    made.push(s);
    return s;
  };
  store = new Store(
    {
      identity: {
        profile: signal({ id: 'x', key: 'y', name: '我', look: DEFAULT_LOOK }),
        named: signal(true),
      },
      saves: { refresh: async () => void refreshed++, records: signal(new Map([['1-2', {}]])) },
      rooms: { create: () => create() },
      invite: { setUrl: (code: string | null) => void urls.push(code) },
    } as unknown as Platform,
    { scene: () => {}, ui: (name: string) => void uiSfx.push(name) } as unknown as GameAudio,
    { show: () => {}, state: signal('ready') } as unknown as Director,
    connect as never,
  );
});
afterEach(() => {
  vi.unstubAllGlobals();
});

const enter = () => {
  store.join('AB2C', false);
  const s = made.at(-1)!;
  s.room.value = room();
  s.me.value = 0;
  return s;
};

describe('離開房間的各種原因', () => {
  it('連不上線：留在房間頁繼續試，代碼和座位都還在', async () => {
    store.join('AB2C', false);
    made[0]!.error.value = 'offline';
    await settle();
    expect(store.session.value).toBe(made[0]);
    expect(store.code.value).toBe('AB2C');
    expect(made[0]!.left).toEqual([]);
    expect(urls).not.toContain(null);
  });

  it.each(['full', 'version', 'auth'] as const)(
    '%s：回首頁，但網址和座位留著，重新整理就能再試',
    async (why) => {
      const s = enter();
      s.error.value = why;
      await settle();
      expect(store.session.value).toBeNull();
      expect(s.left).toEqual([true]);
      expect(urls).not.toContain(null);
      expect(store.toast.value?.text).toBeTruthy();
    },
  );

  it('打錯代碼：回首頁，不會開出一間新的', async () => {
    store.join('AB2C', false);
    made[0]!.error.value = 'not-found';
    await settle();
    expect(store.session.value).toBeNull();
    expect(urls.at(-1)).toBeNull();
    expect(made).toHaveLength(1);
  });

  it('進去過的房間找不到了：是太久沒人收掉的，用同一個代碼重新打開', async () => {
    const s = enter();
    s.error.value = 'not-found';
    await settle();
    expect(made).toHaveLength(2);
    expect(made[1]).toMatchObject({ code: 'AB2C', open: true });
  });

  it.each(['kicked', 'replaced'] as const)('%s：回首頁，網址也清掉', async (why) => {
    const s = enter();
    s.error.value = why;
    await settle();
    expect(store.session.value).toBeNull();
    expect(s.left).toEqual([false]);
    expect(urls.at(-1)).toBeNull();
  });

  it('太久沒人、房間關了：回到畫面前時用同一個代碼重新打開', async () => {
    const s = enter();
    page.show(false);
    s.error.value = 'closed';
    await settle();
    expect(store.session.value).toBeNull();
    page.show(true);
    expect(made).toHaveLength(2);
    expect(made[1]).toMatchObject({ code: 'AB2C', open: true });
    page.show(false);
    page.show(true);
    expect(made).toHaveLength(2);
  });

  it('等待期間自己開了別的房間：不會被拉回舊的', async () => {
    const s = enter();
    page.show(false);
    s.error.value = 'closed';
    await settle();
    store.join('ZZ22', true);
    page.show(true);
    expect(made.map((x) => x.code)).toEqual(['AB2C', 'ZZ22']);
  });
});

describe('在房間裡', () => {
  it('斷線時房主開始了：回來已經在玩，換造型的視窗也要收起來', () => {
    const s = enter();
    store.sheet.value = 'look';
    s.room.value = room({ phase: 'playing' });
    expect(store.sheet.value).toBeNull();
    // 玩的時候自己打開的，房間有變化也不會被收掉
    store.sheet.value = 'sound';
    s.room.value = room({ phase: 'playing', host: 1 });
    expect(store.sheet.value).toBe('sound');
  });

  it('連續兩次更新只要一次「不要關螢幕」，暫停時才放得掉', async () => {
    const s = enter();
    s.room.value = room({ phase: 'loading' });
    s.room.value = room({ phase: 'loading', host: 1 });
    await settle();
    s.room.value = room({ phase: 'playing', pause: { why: 'user', seats: [0] } });
    await settle();
    expect(awake).toEqual(['on', 'off']);
  });

  it('房主開始時，換造型和聲音的視窗會收起來；遊戲中自己打開的不會', async () => {
    const s = enter();
    for (const sheet of ['look', 'sound'] as const) {
      store.sheet.value = sheet;
      s.room.value = room({ phase: 'loading' });
      expect(store.sheet.value).toBeNull();
      s.room.value = room();
    }
    s.room.value = room({ phase: 'playing' });
    store.sheet.value = 'sound';
    s.room.value = room({ phase: 'playing', host: 1 });
    expect(store.sheet.value).toBe('sound');
  });

  it('每一局的紀錄存好後只重新抓一次', () => {
    const s = enter();
    const result = (save: 'saving' | 'saved') => room({ phase: 'result', result: { save } as never });
    s.room.value = result('saving');
    expect(refreshed).toBe(0);
    for (let i = 0; i < 5; i++) s.room.value = result('saved');
    expect(refreshed).toBe(1);
    s.room.value = room({ phase: 'playing' });
    s.room.value = result('saved');
    expect(refreshed).toBe(2);
  });

  it('遊戲中螢幕保持亮著，按了暫停就放掉', async () => {
    const s = enter();
    s.room.value = room({ phase: 'playing' });
    await settle();
    expect(awake).toEqual(['on']);
    s.room.value = room({ phase: 'playing', pause: { why: 'user', seats: [0] } });
    await settle();
    expect(awake).toEqual(['on', 'off']);
  });

  it('朋友進房、離開與大廳準備會播一次音效；剛進房與重連後不補播', () => {
    const seat = (i: number, on: boolean, ready: boolean) =>
      ({ i, name: `P${i}`, look: DEFAULT_LOOK, on, ready }) as RoomState['seats'][number];
    // 模擬剛進房：先帶著已在場的座位與 me 一起進入房間，不補播
    store.join('AB2C', false);
    const s = made.at(-1)!;
    s.room.value = room({ seats: [seat(0, true, false), seat(1, true, true)] });
    s.me.value = 0;
    expect(uiSfx).toEqual([]);

    s.room.value = room({ seats: [seat(0, true, false), seat(1, true, true), seat(2, true, false)] });
    expect(uiSfx).toEqual(['join']);

    s.room.value = room({ seats: [seat(0, true, false), seat(1, true, true), seat(2, true, true)] });
    expect(uiSfx).toEqual(['join', 'ready']);

    s.room.value = room({ seats: [seat(0, true, false), seat(1, true, true)] });
    expect(uiSfx).toEqual(['join', 'ready', 'gone']);

    // 斷線再重連，即使座位狀態變了也不補播
    (s.link as Signal<string>).value = 'reconnecting';
    s.room.value = room({ seats: [seat(0, true, false), seat(3, true, true)] });
    (s.link as Signal<string>).value = 'online';
    expect(uiSfx).toEqual(['join', 'ready', 'gone']);
  });
});

describe('今日菜單', () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });
  afterEach(() => {
    vi.useRealTimers();
  });
  const load = (level: string) => {
    const s = enter();
    s.room.value = room({ phase: 'loading', level });
    return s;
  };

  it('廚房好了才開始算，看完才說準備好了；朋友好了也不會重算', () => {
    const s = load('1-1');
    vi.advanceTimersByTime(10_000);
    expect([told, store.kitchen.value, store.readLeft(), store.loadLeft()]).toEqual([0, false, null, 10]);
    s.map.value = {} as never;
    expect([store.kitchen.value, store.readLeft()]).toEqual([true, 6]);
    vi.advanceTimersByTime(4000);
    s.room.value = room({ phase: 'loading', host: 1 });
    vi.advanceTimersByTime(1900);
    expect(told).toBe(0);
    vi.advanceTimersByTime(200);
    expect(told).toBe(1);
  });

  it('玩過的關卡看得短一點；倒數開始了就不用再說', () => {
    load('1-2').map.value = {} as never;
    expect(store.readLeft()).toBe(3);
    made.at(-1)!.room.value = room({ phase: 'countdown', level: '1-2' });
    vi.advanceTimersByTime(5000);
    expect(told).toBe(0);
  });

  it('載入到一半才進來的人不知道等了多久，不寫秒數', () => {
    store.join('AB2C', false);
    made.at(-1)!.room.value = room({ phase: 'loading' });
    expect(store.loadLeft()).toBeNull();
  });

  it('載入中斷線後直接回到下一關載入：地圖沒換也會重新倒數並回報載入好了', () => {
    const s = load('1-1');
    s.map.value = {} as never;
    vi.advanceTimersByTime(6000);
    expect(told).toBe(1);
    // 斷線重連直接落在下一關 loading，沒有經過 lobby／playing，kitchen 一直維持 true
    s.room.value = room({ phase: 'loading', level: '1-2' });
    vi.advanceTimersByTime(2900);
    expect(told).toBe(1);
    vi.advanceTimersByTime(200);
    expect(told).toBe(2);
    // 同一關的隊友更新不重算
    s.room.value = room({ phase: 'loading', level: '1-2', host: 1 });
    vi.advanceTimersByTime(5000);
    expect(told).toBe(2);
  });
});

describe('開房間時連不上', () => {
  let tries: number;
  beforeEach(() => {
    vi.useFakeTimers();
    tries = 0;
  });
  afterEach(() => {
    vi.useRealTimers();
  });
  /** 前 n 次連不上，之後就開得成 */
  const offlineFor = (n: number) => {
    create = async () => (++tries > n ? { ok: true, code: 'QQ22' } : { ok: false, why: 'offline' });
  };

  it('自己一直試，網路回來就直接進房', async () => {
    offlineFor(2);
    void store.open();
    await vi.advanceTimersByTimeAsync(100);
    expect([store.busy.value, store.retrying.value, tries]).toEqual([true, true, 1]);
    await vi.advanceTimersByTimeAsync(6000);
    expect([store.busy.value, store.retrying.value, store.code.value]).toEqual([false, false, 'QQ22']);
  });

  it('等的時候改去朋友的房間：不會又被拉去新房間', async () => {
    offlineFor(1);
    void store.open();
    await vi.advanceTimersByTimeAsync(100);
    store.join('AB2C', false);
    expect([store.busy.value, store.retrying.value]).toEqual([false, false]);
    await vi.advanceTimersByTimeAsync(10_000);
    expect([made.length, store.code.value, tries]).toEqual([1, 'AB2C', 1]);
  });

  it('試太久就停下來說清楚，按鈕可以再按', async () => {
    offlineFor(99);
    void store.open();
    await vi.advanceTimersByTimeAsync(60_000);
    expect([store.busy.value, store.retrying.value, tries]).toEqual([false, false, 10]);
    expect(store.toast.value?.text).toContain('連不上線');
  });

  it('不是網路的問題就不重試', async () => {
    create = async () => ({ ok: false, why: `busy${++tries}` });
    await store.open();
    expect([tries, store.busy.value]).toEqual([1, false]);
  });
});
