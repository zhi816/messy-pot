import { signal } from '@preact/signals';
import { safeStore } from '../platform/storage.ts';
import type { Device } from './model/install.ts';

/** 「加到主畫面」要跟瀏覽器打交道的部分。要拿掉這個功能：刪這個檔、ui/install.tsx 和用到它們的地方 */

interface InstallPrompt extends Event {
  prompt(): Promise<unknown>;
  readonly userChoice: Promise<{ outcome: 'accepted' | 'dismissed' }>;
}

const SEEN = 'home-screen';
const store = safeStore(() => localStorage);
/** 開網頁那一刻就決定好：之後叫全螢幕也會變成 fullscreen，不能跟從圖示打開搞混 */
const standalone =
  (navigator as { standalone?: boolean }).standalone === true ||
  matchMedia('(display-mode: standalone)').matches ||
  matchMedia('(display-mode: fullscreen)').matches;

export const device: Device = { ua: navigator.userAgent, standalone, touchPoints: navigator.maxTouchPoints };

/** Android 的一鍵安裝。瀏覽器說可以裝的時候才有，用過一次就作廢 */
export const oneTap = signal<InstallPrompt | null>(null);
/** 教學頁正開著 */
export const guiding = signal(false);

/** 自己關掉過，或已經加好了：以後不再自動跳出來 */
export const guided = (): boolean => store.get(SEEN) !== null;
export function closeGuide(): void {
  store.set(SEEN, '1');
  guiding.value = false;
}

export async function installNow(): Promise<void> {
  const ask = oneTap.peek();
  if (!ask) return;
  oneTap.value = null;
  await ask.prompt();
  const { outcome } = await ask.userChoice;
  if (outcome === 'accepted') closeGuide();
}

export function watchInstall(): void {
  addEventListener('beforeinstallprompt', (e) => {
    e.preventDefault();
    oneTap.value = e as InstallPrompt;
  });
  addEventListener('appinstalled', closeGuide);
}
