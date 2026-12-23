import { signal } from '@preact/signals';
import type { Insets, Point } from './model/view.ts';

/**
 * 螢幕的大小、方向與安全區（docs/design/UI_LAYOUT.md §2、§6）。
 *
 * 手機鎖了直向時轉不過來，所以「轉向提示」上有一個按鈕可以改用 turned：
 * 整個遊戲在直的畫面裡轉 90° 畫，手機橫著拿就是正的。
 */
export interface Screen {
  /** 遊戲畫面的寬高（轉過之後的） */
  w: number;
  h: number;
  /** 瀏海、圓角、Home 條佔掉的邊 */
  safe: Insets;
  /** 裝置現在是直的 */
  portrait: boolean;
  turned: boolean;
  /** 介面放大倍率：667×375 = 1 */
  u: number;
}

const NONE: Insets = { top: 0, right: 0, bottom: 0, left: 0 };
export const screen = signal<Screen>({
  w: 667,
  h: 375,
  safe: NONE,
  portrait: false,
  turned: false,
  u: 1,
});

let turned = false;
let probe: HTMLElement | null = null;

function edges(): Insets {
  if (!probe) return NONE;
  const s = getComputedStyle(probe);
  const read = (v: string) => Number.parseFloat(v) || 0;
  return {
    top: read(s.paddingTop),
    right: read(s.paddingRight),
    bottom: read(s.paddingBottom),
    left: read(s.paddingLeft),
  };
}

function measure(): void {
  const vv = window.visualViewport;
  // 打字時鍵盤會把可視區壓得很扁；那時維持原本的大小，讓瀏覽器自己捲到輸入框
  const typing = document.activeElement instanceof HTMLInputElement && !!vv && vv.height < innerHeight * 0.8;
  if (typing) return;
  const [vw, vh] = [document.documentElement.clientWidth || innerWidth, innerHeight];
  const portrait = vh > vw;
  const on = turned && portrait;
  const e = edges();
  const [w, h] = on ? [vh, vw] : [vw, vh];
  screen.value = {
    w,
    h,
    // 順時針轉 90°：遊戲的上緣在螢幕右邊、左緣在螢幕上面
    safe: on ? { top: e.right, right: e.bottom, bottom: e.left, left: e.top } : e,
    portrait,
    turned: on,
    u: Math.min(1.8, Math.max(0.9, Math.min(w / 667, h / 375))),
  };
}

export function watchScreen(): void {
  probe = document.createElement('div');
  probe.className = 'probe';
  document.body.append(probe);
  measure();
  addEventListener('resize', measure);
  addEventListener('orientationchange', () => setTimeout(measure, 250));
  document.addEventListener('focusout', () => setTimeout(measure, 100));
  window.visualViewport?.addEventListener('resize', measure);
}

/** 不管手機有沒有鎖直向，都用橫的玩 */
export function turnScreen(): void {
  turned = true;
  measure();
}

/** 手指在螢幕上的位置 → 遊戲畫面裡的位置 */
export function toGame(clientX: number, clientY: number): Point {
  const s = screen.peek();
  return s.turned ? { x: clientY, y: s.h - clientX } : { x: clientX, y: clientY };
}

/** Android 可以真的鎖成橫向（要先全螢幕）；iPhone 不支援，安靜略過 */
export function tryLandscape(): void {
  if (!matchMedia('(pointer: coarse)').matches || document.fullscreenElement) return;
  const lock = (globalThis.screen.orientation as unknown as { lock?: (o: string) => Promise<void> })?.lock;
  if (!lock || !document.documentElement.requestFullscreen) return;
  document.documentElement
    .requestFullscreen({ navigationUI: 'hide' })
    .then(() => lock.call(globalThis.screen.orientation, 'landscape'))
    .catch(() => {});
}

/** 遊戲中不要讓螢幕自動變暗 */
let lock: { release(): Promise<void> } | null = null;
let wanted = false;
let asking = false;
export function keepAwake(on: boolean): void {
  wanted = on;
  const wake = (navigator as { wakeLock?: { request(type: 'screen'): Promise<typeof lock> } }).wakeLock;
  if (!on) {
    void lock?.release().catch(() => {});
    lock = null;
  } else if (wake && !lock && !asking && document.visibilityState === 'visible') {
    asking = true;
    wake.request('screen').then(
      (l) => {
        asking = false;
        if (wanted) lock = l;
        else void l?.release().catch(() => {});
      },
      () => {
        asking = false;
      },
    );
  }
}
document.addEventListener('visibilitychange', () => {
  // 切到背景時瀏覽器會自己放掉，回來要重新要一次
  lock = null;
  if (wanted) keepAwake(true);
});
