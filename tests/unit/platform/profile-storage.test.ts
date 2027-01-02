import { describe, expect, it, vi } from 'vitest';
import {
  DEFAULT_NAME,
  loadProfile,
  parseProfile,
  type SavedProfile,
  saveProfile,
} from '../../../src/client/platform/profile.ts';
import { readJson, type Store, safeStore } from '../../../src/client/platform/storage.ts';
import { CAST_SIZE, lookFor, parseLook } from '../../../src/shared/look.ts';
import { PLAYER_ID, PLAYER_KEY } from '../../../src/shared/protocol.ts';

const VALID_ID = '12345678-1234-4123-8123-123456789abc';
const VALID_KEY = 'A'.repeat(43);
const VALID_LOOK = { who: 2 };
const OLD_LOOK = {
  skin: 2,
  face: 1,
  hair: 3,
  hairColor: 0,
  hat: 4,
  hatColor: 1,
  apron: 5,
  extra: 1,
  who: 0,
};

const profile = (patch: Record<string, unknown> = {}): Record<string, unknown> => ({
  id: VALID_ID,
  key: VALID_KEY,
  name: '小宇',
  look: { ...VALID_LOOK },
  ...patch,
});

const saved = (patch: Record<string, unknown> = {}): SavedProfile => ({
  profile: profile() as unknown as SavedProfile['profile'],
  named: true,
  dirty: false,
  own: true,
  ...patch,
});

const memoryStore = (initial: Record<string, string> = {}): Store & { map: Map<string, string> } => {
  const map = new Map(Object.entries(initial));
  return {
    map,
    get: (key) => map.get(key) ?? null,
    set: (key, value) => void map.set(key, value),
  };
};

const freshBytes = (byte = 7) => vi.fn((size: number) => new Uint8Array(size).fill(byte));

describe('parseProfile 邊界', () => {
  it('非物件、null、陣列、基本型別都回 null', () => {
    for (const input of [null, undefined, 0, 42, true, 'x', [], ['x'], () => {}]) {
      expect(parseProfile(input)).toBeNull();
    }
  });

  it('缺 id/key、型別錯、非法或長度不對的 ID/key 都回 null', () => {
    const valid = profile();
    const bads: Record<string, unknown>[] = [
      {},
      { ...valid, id: undefined },
      { ...valid, id: 42 },
      { ...valid, id: null },
      { ...valid, id: 'x' },
      { ...valid, id: VALID_ID.toUpperCase() },
      { ...valid, id: `${VALID_ID}0` },
      { ...valid, id: VALID_ID.slice(0, -1) },
      { ...valid, key: undefined },
      { ...valid, key: 42 },
      { ...valid, key: null },
      { ...valid, key: 'x' },
      { ...valid, key: 'A'.repeat(42) },
      { ...valid, key: 'A'.repeat(44) },
      { ...valid, key: `${'A'.repeat(41)}==` },
    ];
    for (const bad of bads) expect(parseProfile(bad)).toBeNull();
  });

  it('合法身分：保留 id/key/name/look；多出的欄位不會留下', () => {
    const parsed = parseProfile({ ...profile({ name: '  小宇  ' }), extra: 'ignored', mode: 1 });
    expect(parsed).toEqual(profile({ name: '小宇' }));
    expect(parsed!.look).toEqual(VALID_LOOK);
    expect(Object.keys(parsed!)).toEqual(['id', 'key', 'name', 'look']);
    expect(parseProfile(profile({ id: '00000000-0000-4000-8000-000000000000' }))).not.toBeNull();
  });

  it('暱稱：正常值清理；過長截到 12 字；空的、控制字元、型別錯回退小廚師', () => {
    expect(parseProfile(profile({ name: '  小　宇  ' }))!.name).toBe('小 宇');
    expect(parseProfile(profile({ name: '一'.repeat(13) }))!.name).toBe('一'.repeat(12));
    expect(parseProfile(profile({ name: '一'.repeat(40) }))!.name).toBe('一'.repeat(12));
    for (const name of ['', '   ', '\n\t', ' \u3000 ', '\u0007\u200b', null, undefined, 42, ['小宇']]) {
      expect(parseProfile(profile({ name }))!.name, JSON.stringify(name)).toBe(DEFAULT_NAME);
    }
  });

  it('造型編號不存在、負數、小數、字串、缺少欄位都回退 lookFor；合法 who 保留', () => {
    const fallback = lookFor(VALID_ID);
    for (const look of [
      undefined,
      null,
      'not-a-look',
      [],
      {},
      { who: 0 },
      { who: -1 },
      { who: 1.5 },
      { who: '2' },
      { who: true },
      { who: CAST_SIZE + 1 },
      { who: Number.NaN },
      OLD_LOOK,
      { ...OLD_LOOK, who: undefined },
    ]) {
      expect(parseProfile(profile({ look }))!.look, JSON.stringify(look)).toEqual(fallback);
    }
    const weird = { ...VALID_LOOK, skin: 999, hair: 'bad', hat: 3, extra: 7, unknown: 7 };
    expect(parseProfile(profile({ look: weird }))!.look).toEqual(VALID_LOOK);
    expect(parseProfile(profile({ look: { who: 1 } }))!.look).toEqual({ who: 1 });
    expect(parseProfile(profile({ look: { who: CAST_SIZE } }))!.look).toEqual({ who: CAST_SIZE });
  });
});

describe('loadProfile 與 saveProfile', () => {
  it('壞 JSON、null、缺欄位、型別錯誤、非法 id/key 都產生新的合法訪客並寫回', () => {
    const bads = [
      undefined,
      '{',
      '',
      'null',
      '5',
      '"text"',
      '[]',
      JSON.stringify(null),
      JSON.stringify({}),
      JSON.stringify({ profile: null }),
      JSON.stringify({ profile: [] }),
      JSON.stringify({ profile: profile({ id: 'x' }) }),
      JSON.stringify({ profile: profile({ key: 'x' }) }),
      JSON.stringify({ profile: profile({ id: VALID_ID.toUpperCase() }) }),
    ];
    for (const bad of bads) {
      const store = memoryStore(bad === undefined ? {} : { profile: bad });
      const bytes = freshBytes();
      const got = loadProfile(store, bytes);
      expect(got.named, String(bad)).toBe(false);
      expect(got.dirty, String(bad)).toBe(true);
      expect(got.profile.name, String(bad)).toBe(DEFAULT_NAME);
      expect(got.profile.id).toMatch(PLAYER_ID);
      expect(got.profile.key).toMatch(PLAYER_KEY);
      expect(parseLook(got.profile.look)).toEqual(got.profile.look);
      expect(JSON.parse(store.get('profile')!)).toEqual(got);
    }
  });

  it('已存的合法 profile 直接沿用；named/dirty 嚴格看型別', () => {
    const original = saved({
      own: true,
      profile: profile({ name: '阿宇' }) as unknown as SavedProfile['profile'],
    });
    const bytes = freshBytes();
    const got = loadProfile(memoryStore({ profile: JSON.stringify(original) }), bytes);
    expect(got).toEqual({ ...original, own: true });
    expect(got.profile.look).toEqual(VALID_LOOK);
    expect(got.own).toBe(true);
    expect(bytes).not.toHaveBeenCalled();

    const cases: Array<[Record<string, unknown>, boolean, boolean]> = [
      [{}, false, true],
      [{ named: true, dirty: false }, true, false],
      [{ named: 'true', dirty: 0 }, false, true],
      [{ named: 1, dirty: null }, false, true],
      [{ named: false, dirty: true }, false, true],
    ];
    for (const [flags, named, dirty] of cases) {
      const raw = JSON.stringify({ ...flags, profile: profile() });
      const out = loadProfile(memoryStore({ profile: raw }), freshBytes());
      expect(out.named, JSON.stringify(flags)).toBe(named);
      expect(out.dirty, JSON.stringify(flags)).toBe(dirty);
    }
  });

  it('舊資料沒有 own 時沿用 profile，own 視為 false', () => {
    const legacy = { profile: profile({ name: '阿宇' }), named: true, dirty: false };
    const raw = JSON.stringify(legacy);
    const bytes = freshBytes();
    const got = loadProfile(memoryStore({ profile: raw }), bytes);
    expect(got).toEqual({ ...legacy, own: false });
    expect(got.profile.look).toEqual(VALID_LOOK);
    expect(got.profile.id).toBe(VALID_ID);
    expect(got.profile.key).toBe(VALID_KEY);
    expect(bytes).not.toHaveBeenCalled();
  });

  it('已存 profile 內過長暱稱與不存在造型回退，但 id/key 保留', () => {
    const raw = JSON.stringify(
      saved({
        profile: profile({
          name: '一'.repeat(30),
          look: { ...OLD_LOOK, skin: 999, hair: 'bad', hat: 3 },
        }) as unknown as SavedProfile['profile'],
      }),
    );
    const store = memoryStore({ profile: raw });
    const got = loadProfile(store, freshBytes());
    expect(got.profile.id).toBe(VALID_ID);
    expect(got.profile.key).toBe(VALID_KEY);
    expect(got.profile.name).toBe('一'.repeat(12));
    expect(got.profile.look).toEqual(lookFor(VALID_ID));
    expect(JSON.parse(store.get('profile')!)).toEqual(got);
  });

  it('重複呼叫：合法存檔不產生新 bytes；壞存檔第一次產生後第二次沿用同一身分', () => {
    const validStore = memoryStore({ profile: JSON.stringify(saved()) });
    const validBytes = freshBytes();
    const firstValid = loadProfile(validStore, validBytes);
    const secondValid = loadProfile(validStore, validBytes);
    expect(secondValid).toEqual(firstValid);
    expect(validBytes).not.toHaveBeenCalled();

    const badStore = memoryStore({ profile: '{broken' });
    const badBytes = freshBytes();
    const first = loadProfile(badStore, badBytes);
    const calls = badBytes.mock.calls.length;
    const second = loadProfile(badStore, badBytes);
    expect(second).toEqual(first);
    expect(badBytes.mock.calls.length).toBe(calls);
    expect(JSON.parse(badStore.get('profile')!)).toEqual(first);
  });

  it('saveProfile 把整份 SavedProfile 以 JSON 寫入 profile key', () => {
    const store = memoryStore();
    const value = saved({ named: false, dirty: true });
    saveProfile(store, value);
    expect(store.map.get('profile')).toBe(JSON.stringify(value));
    expect(readJson(store, 'profile')).toEqual(value);
  });

  it('localStorage 讀寫都丟錯時：記憶體記住、重複呼叫沿用同一個訪客', () => {
    const boom = () => {
      throw new Error('SecurityError');
    };
    const store = safeStore(boom);
    const bytes = freshBytes();
    const first = loadProfile(store, bytes);
    const calls = bytes.mock.calls.length;
    const second = loadProfile(store, bytes);
    expect(second).toEqual(first);
    expect(bytes.mock.calls.length).toBe(calls);
    expect(store.get('profile')).toContain('小廚師');
  });
});

describe('storage.ts 安全存取與 JSON 讀取', () => {
  const backing = () => {
    const map = new Map<string, string>();
    return {
      map,
      storage: {
        getItem: vi.fn((key: string) => map.get(key) ?? null),
        setItem: vi.fn((key: string, value: string) => void map.set(key, value)),
      },
    };
  };

  it('safeStore 加前綴讀寫；成功寫入後不留在記憶體，之後讀得到外部的新值', () => {
    const { map, storage } = backing();
    const store = safeStore(() => storage);
    expect(store.get('profile')).toBeNull();
    store.set('profile', 'first');
    expect(map.get('messy-pot.profile')).toBe('first');
    expect(storage.setItem).toHaveBeenCalledWith('messy-pot.profile', 'first');
    expect(store.get('profile')).toBe('first');
    map.set('messy-pot.profile', 'changed-outside');
    expect(store.get('profile')).toBe('changed-outside');
    store.set('login', '');
    expect(map.get('messy-pot.login')).toBe('');
    expect(store.get('login')).toBe('');
  });

  it('localStorage 整個不能用（隱私模式）：讀回 null、寫入留在記憶體、重複呼叫仍讀得到', () => {
    const store = safeStore(() => {
      throw new Error('SecurityError');
    });
    expect(store.get('profile')).toBeNull();
    store.set('profile', 'kept');
    store.set('profile', 'kept-2');
    expect(store.get('profile')).toBe('kept-2');
    store.set('other', 'x');
    expect(store.get('profile')).toBe('kept-2');
    expect(store.get('other')).toBe('x');
    expect(store.get('missing')).toBeNull();
    const freshSession = safeStore(() => {
      throw new Error('SecurityError');
    });
    expect(freshSession.get('profile')).toBeNull();
  });

  it('只有讀取丟錯時 safeStore 不當掉，回 null', () => {
    const store = safeStore(() => ({
      getItem: () => {
        throw new Error('blocked');
      },
      setItem: () => {},
    }));
    expect(store.get('profile')).toBeNull();
    expect(readJson(store, 'profile')).toBeNull();
  });

  it('寫入空間滿（setItem 丟錯）：記憶體保留新值，壓過仍留在 storage 的舊值', () => {
    const { map, storage } = backing();
    map.set('messy-pot.profile', 'old');
    let fail = true;
    const store = safeStore(() => ({
      getItem: storage.getItem,
      setItem: (key: string, value: string) => {
        if (fail) throw new Error('QuotaExceededError');
        storage.setItem(key, value);
      },
    }));
    store.set('profile', 'new');
    expect(map.get('messy-pot.profile')).toBe('old');
    expect(store.get('profile')).toBe('new');
    store.set('profile', 'newer');
    expect(store.get('profile')).toBe('newer');
    fail = false;
    store.set('profile', 'saved');
    expect(map.get('messy-pot.profile')).toBe('saved');
    expect(store.get('profile')).toBe('saved');
    map.set('messy-pot.profile', 'outside');
    expect(store.get('profile')).toBe('outside');
  });

  it('readJson：缺值、空字串、壞 JSON 都回 null；合法 JSON 原樣解析', () => {
    for (const text of [null, '', ' ', '{', '{"a":', 'undefined', 'NaN', '\uFEFF{"a":1}']) {
      const store = memoryStore(text === null ? {} : { data: text });
      expect(readJson(store, 'data'), String(text)).toBeNull();
    }
    for (const value of [null, 0, 42, true, '字', [], {}, { a: [1, null] }]) {
      const store = memoryStore({ data: JSON.stringify(value) });
      expect(readJson(store, 'data')).toEqual(value);
    }
  });

  it('safeStore 的記憶體回退也能給 readJson 用：壞內容回 null，寫好的 JSON 讀得回來', () => {
    const store = safeStore(() => {
      throw new Error('SecurityError');
    });
    expect(readJson(store, 'profile')).toBeNull();
    store.set('profile', '{bad');
    expect(readJson(store, 'profile')).toBeNull();
    const value = saved();
    store.set('profile', JSON.stringify(value));
    expect(readJson(store, 'profile')).toEqual(value);
  });
});

describe('profile 與 look 角色範圍一致', () => {
  it('角色編號 1 到 CAST_SIZE 都能保留；0 與超出範圍回退 lookFor', () => {
    expect(CAST_SIZE).toBeGreaterThan(0);
    for (let who = 1; who <= CAST_SIZE; who++) {
      const parsed = parseProfile(profile({ look: { who } }));
      expect(parsed!.look).toEqual({ who });
      expect(parseLook(parsed!.look)).toEqual({ who });
    }
    expect(Object.keys(parseLook({ who: 1 })!)).toEqual(['who']);
    const fallback = lookFor(VALID_ID);
    expect(parseProfile(profile({ look: { who: 0 } }))!.look).toEqual(fallback);
    expect(parseProfile(profile({ look: { who: -1 } }))!.look).toEqual(fallback);
    expect(parseProfile(profile({ look: { who: CAST_SIZE + 1 } }))!.look).toEqual(fallback);
  });
});
