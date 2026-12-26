import { signal } from '@preact/signals';
import { VERSION } from './model/notes.ts';

/**
 * 網頁開著的時候遊戲更新了：問一下網站現在是哪一版，和自己不一樣就提醒重新整理。
 * 問的是建置時放在網站根目錄的小檔案（vite.config.ts 的 version-file），不經過伺服器程式，不用免費額度，也不會吵醒房間。
 */
export const VERSION_FILE = '/version.json';
export const LOOK_EVERY_MS = 30_000;

/** 線上的版本和這一頁不一樣。只有首頁和大廳會畫出來，正在玩的那一局不打斷 */
export const updated = signal(false);

/** 線上現在是哪一版。連不上、內容看不懂都當作不知道 */
export async function onlineVersion(get: typeof fetch = fetch): Promise<string | null> {
  try {
    const res = await get(VERSION_FILE, { cache: 'no-store' });
    if (!res.ok) return null;
    const { version } = (await res.json()) as { version?: unknown };
    return typeof version === 'string' && version ? version : null;
  } catch {
    return null;
  }
}

/** idle：現在在首頁或大廳。玩的時候不問，也不跟遊戲搶網路 */
export function watchUpdate(idle: () => boolean, look = onlineVersion, own = VERSION): () => void {
  const check = async () => {
    if (document.hidden || !idle()) return;
    const online = await look();
    if (online !== null) updated.value = online !== own;
  };
  const timer = setInterval(() => void check(), LOOK_EVERY_MS);
  // 切去別的 App 再回來，最可能就是這段時間更新了
  const back = () => void check();
  document.addEventListener('visibilitychange', back);
  return () => {
    clearInterval(timer);
    document.removeEventListener('visibilitychange', back);
  };
}
