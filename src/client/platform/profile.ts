import { type Look, lookFor, parseLook, randomLook } from '../../shared/look.ts';
import { parseName } from '../../shared/name.ts';
import { PLAYER_ID, PLAYER_KEY } from '../../shared/protocol.ts';
import type { Profile } from '../contract.ts';
import { readJson, type Store } from './storage.ts';

/** 還沒取名前的稱呼；進房訊息一定要有名字 */
export const DEFAULT_NAME = '小廚師';

const KEY = 'profile';

export type RandomBytes = (size: number) => Uint8Array;

export const browserBytes: RandomBytes = (size) => crypto.getRandomValues(new Uint8Array(size));

/**
 * UUID v4。不用 crypto.randomUUID，因為它只在 https 有；
 * 開發時用手機連電腦的區網網址是 http。
 */
export function uuid(bytes: RandomBytes): string {
  const b = bytes(16);
  b[6] = (b[6]! & 0x0f) | 0x40;
  b[8] = (b[8]! & 0x3f) | 0x80;
  const hex = [...b].map((v) => v.toString(16).padStart(2, '0')).join('');
  return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
}

/** 32 個隨機位元組的 base64url（43 字元） */
export function secret(bytes: RandomBytes): string {
  return btoa(String.fromCharCode(...bytes(32)))
    .replaceAll('+', '-')
    .replaceAll('/', '_')
    .replaceAll('=', '');
}

export interface SavedProfile {
  profile: Profile;
  /** 玩家自己取過名字 */
  named: boolean;
  /** 還有改動沒送到伺服器 */
  dirty: boolean;
  /** 現在的暱稱是自己打的；不是的話，有登入 ID 就拿 ID 當暱稱 */
  own?: boolean;
}

/** 伺服器給的身分不合格式就不採用，避免把好的蓋掉 */
export function parseProfile(input: unknown): Profile | null {
  if (typeof input !== 'object' || input === null) return null;
  const { id, key, name, look } = input as Record<string, unknown>;
  if (typeof id !== 'string' || !PLAYER_ID.test(id)) return null;
  if (typeof key !== 'string' || !PLAYER_KEY.test(key)) return null;
  return { id, key, name: parseName(name) ?? DEFAULT_NAME, look: parseLook(look) ?? lookFor(id) };
}

export function saveProfile(store: Store, saved: SavedProfile): void {
  store.set(KEY, JSON.stringify(saved));
}

/** 全新的訪客身分；名字與外觀由呼叫端決定要不要沿用 */
export const freshGuest = (bytes: RandomBytes, name: string, look: Look): Profile => ({
  id: uuid(bytes),
  key: secret(bytes),
  name,
  look,
});

/** 讀出身分；第一次開啟就在本機產生一個，不等網路 */
export function loadProfile(store: Store, bytes: RandomBytes): SavedProfile {
  const raw = readJson(store, KEY) as Partial<SavedProfile> | null;
  const profile = parseProfile(raw?.profile);
  if (profile) {
    const saved = {
      profile,
      named: raw?.named === true,
      dirty: raw?.dirty !== false,
      own: raw?.own === true,
    };
    // 以前存的是拿掉的舊角色：換好的存回去。伺服器會自己換成同一個，不用當成改動上傳
    if (!parseLook(raw?.profile?.look)) saveProfile(store, saved);
    return saved;
  }
  const look = randomLook(() => bytes(1)[0]! / 256);
  const fresh: SavedProfile = {
    profile: freshGuest(bytes, DEFAULT_NAME, look),
    named: false,
    dirty: true,
    own: false,
  };
  saveProfile(store, fresh);
  return fresh;
}
