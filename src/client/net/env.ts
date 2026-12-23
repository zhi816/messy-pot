/**
 * 連線層用到的時間、亂數與頁面事件。集中在這裡，測試才能換成虛擬時鐘，
 * 弱網路情境（卡住、重連）不必真的等。
 */
export interface Timers {
  /** 單調遞增的毫秒數，和伺服器時間無關 */
  now(): number;
  set(fn: () => void, ms: number): unknown;
  clear(id: unknown): void;
  random(): number;
}

export type PageEvent = 'hidden' | 'visible' | 'online' | 'offline';

export interface Page {
  hidden(): boolean;
  listen(fn: (e: PageEvent) => void): () => void;
}

export const browserTimers: Timers = {
  now: () => performance.now(),
  set: (fn, ms) => setTimeout(fn, ms),
  clear: (id) => clearTimeout(id as ReturnType<typeof setTimeout>),
  random: () => Math.random(),
};

/**
 * 頁面前後景與網路事件。
 * iOS Safari 從「上一頁」快取回來時只有 pageshow、離開時只有 pagehide 可靠，所以兩組都聽；
 * 重複通知沒關係，接收端的處理可以重複執行。
 */
export const browserPage: Page = {
  hidden: () => document.visibilityState === 'hidden',
  listen(fn) {
    const visibility = () => fn(document.visibilityState === 'hidden' ? 'hidden' : 'visible');
    const hide = () => fn('hidden');
    const show = (e: PageTransitionEvent) => {
      if (e.persisted) fn('visible');
    };
    const online = () => fn('online');
    const offline = () => fn('offline');
    document.addEventListener('visibilitychange', visibility);
    addEventListener('pagehide', hide);
    addEventListener('pageshow', show);
    addEventListener('online', online);
    addEventListener('offline', offline);
    return () => {
      document.removeEventListener('visibilitychange', visibility);
      removeEventListener('pagehide', hide);
      removeEventListener('pageshow', show);
      removeEventListener('online', online);
      removeEventListener('offline', offline);
    };
  },
};
