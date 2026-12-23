/**
 * localStorage 的安全版。無痕模式、停用 Cookie、部分內建瀏覽器會在讀寫時丟錯，
 * 這時改記在記憶體：這次還是能玩，只是關掉後要靠登入 ID 找回。
 */
export interface Store {
  get(key: string): string | null;
  set(key: string, value: string): void;
}

const PREFIX = 'messy-pot.';

export function safeStore(open: () => Pick<Storage, 'getItem' | 'setItem'>): Store {
  const memory = new Map<string, string>();
  return {
    get(key) {
      const kept = memory.get(key);
      if (kept !== undefined) return kept;
      try {
        return open().getItem(PREFIX + key);
      } catch {
        return null;
      }
    },
    set(key, value) {
      memory.set(key, value);
      try {
        open().setItem(PREFIX + key, value);
        memory.delete(key);
      } catch {
        // 留在記憶體裡
      }
    },
  };
}

/** 讀取 JSON；內容壞掉就當作沒有 */
export function readJson(store: Store, key: string): unknown {
  const text = store.get(key);
  if (text === null) return null;
  try {
    return JSON.parse(text);
  } catch {
    return null;
  }
}
