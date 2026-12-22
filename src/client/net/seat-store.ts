import { normalizeRoomCode } from '../../shared/codes.ts';

/**
 * 座位憑證放兩個地方：sessionStorage，和網址的 #s=…（docs/tech/NETWORK.md §8.2）。
 * Messenger 內建瀏覽器被系統回收再打開時，sessionStorage 可能已經清空，但網址還在。
 * 用 # 之後的部分，因為瀏覽器不會把它送給任何伺服器，也不會進到存取紀錄。
 */
export interface SeatStore {
  get(code: string): string | null;
  set(code: string, token: string): void;
  clear(code: string): void;
}

export interface SeatStoreParts {
  /** 用函式取得：有些瀏覽器光是讀 window.sessionStorage 就會丟錯 */
  storage: () => Pick<Storage, 'getItem' | 'setItem' | 'removeItem'>;
  location: () => Pick<Location, 'pathname' | 'search' | 'hash'>;
  replaceUrl: (url: string) => void;
}

const HASH = '#s=';
const storageKey = (code: string) => `messy-pot.seat.${code}`;

const attempt = <T>(fn: () => T, otherwise: T): T => {
  try {
    return fn();
  } catch {
    return otherwise;
  }
};

/** 網址 /r/<代碼> 裡的房號 */
export function roomFromPath(pathname: string): string | null {
  const m = /^\/r\/([^/]+)\/?$/.exec(pathname);
  return m ? attempt(() => normalizeRoomCode(decodeURIComponent(m[1]!)), null) : null;
}

export function createSeatStore(parts: SeatStoreParts): SeatStore {
  /** 兩個地方都寫不進去時，至少這個分頁還開著的期間記得住 */
  const memory = new Map<string, string>();
  const inRoom = (code: string) => roomFromPath(parts.location().pathname) === code;

  return {
    get(code) {
      const fromHash = () => {
        const { hash } = parts.location();
        return inRoom(code) && hash.startsWith(HASH) ? decodeURIComponent(hash.slice(HASH.length)) : null;
      };
      return (
        memory.get(code) ||
        attempt(() => parts.storage().getItem(storageKey(code)), null) ||
        attempt(fromHash, null) ||
        null
      );
    },
    set(code, token) {
      memory.set(code, token);
      attempt(() => parts.storage().setItem(storageKey(code), token), undefined);
      const hash = HASH + encodeURIComponent(token);
      attempt(() => {
        const at = parts.location();
        // Safari 限制 30 秒內改網址的次數，沒變就不要寫
        if (!inRoom(code) || at.hash !== hash) parts.replaceUrl(`/r/${code}${at.search}${hash}`);
      }, undefined);
    },
    clear(code) {
      memory.delete(code);
      attempt(() => parts.storage().removeItem(storageKey(code)), undefined);
      attempt(() => {
        const at = parts.location();
        if (at.hash.startsWith(HASH)) parts.replaceUrl(at.pathname + at.search);
      }, undefined);
    },
  };
}

export const browserSeatStore = (): SeatStore =>
  createSeatStore({
    storage: () => sessionStorage,
    location: () => location,
    replaceUrl: (url) => history.replaceState(history.state, '', url),
  });
