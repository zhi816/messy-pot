import { signal } from '@preact/signals';
import { device } from './install.ts';
import type { Box } from './model/bubbles.ts';
import { clearArea, keyboardOpen } from './model/keyboard.ts';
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

/** 主畫面版直著拿時，最上面至少空這麼多（px） */
const STATUS_STRIP = 24;
const NONE: Insets = { top: 0, right: 0, bottom: 0, left: 0 };
export const screen = signal<Screen>({
  w: 667,
  h: 375,
  safe: NONE,
  portrait: false,
  turned: false,
  u: 1,
});

/** 鍵盤打開時還看得到的那一塊（遊戲畫面裡的位置）；沒在打字是 null */
export const typing = signal<Box | null>(null);

let turned = false;
/** 上一次沒有鍵盤時的網頁大小：有的瀏覽器鍵盤一開，連網頁本身都被壓扁 */
let rest = { w: 0, h: 0 };
let probe: HTMLElement | null = null;

function edges(): Insets {
  if (!probe) return { ...NONE };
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
  const [vw, vh] = [document.documentElement.clientWidth || innerWidth, innerHeight];
  const focus = document.activeElement;
  const seen = vv
    ? { x: vv.offsetLeft, y: vv.offsetTop, w: vv.width, h: vv.height }
    : { x: 0, y: 0, w: vw, h: vh };
  const full = vw === rest.w ? Math.max(vh, rest.h) : vh;
  if (focus instanceof HTMLInputElement && focus.type !== 'range' && keyboardOpen(seen.h, full)) {
    // 遊戲維持原本的大小，只把正在打的那一列搬到鍵盤上面
    if (vw !== rest.w) fit(vw, full);
    typing.value = clearArea(seen, screen.peek());
    return;
  }
  typing.value = null;
  fit(vw, vh);
}

function fit(vw: number, vh: number): void {
  rest = { w: vw, h: vh };
  const portrait = vh > vw;
  const on = turned && portrait;
  const e = edges();
  // iPhone 主畫面版直著拿時，系統可能在最上面蓋一條模糊帶，又不告訴網頁（WebKit 301994）：
  // 轉 90° 玩時那裡是遊戲的左緣，按鈕和資訊離遠一點
  if (portrait && device.standalone) e.top = Math.max(e.top, STATUS_STRIP);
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
  // 轉的動畫播完之前，iPhone 報的大小常常還是舊的；主畫面版從背景回來也會這樣（WebKit 313800）
  const settle = () => {
    for (const ms of [0, 250, 600, 1200]) setTimeout(measure, ms);
  };
  addEventListener('orientationchange', settle);
  addEventListener('pageshow', settle);
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'visible') settle();
  });
  document.addEventListener('focusin', measure);
  document.addEventListener('focusout', () =>
    setTimeout(() => {
      measure();
      // iPhone 為了露出輸入框會把整頁往上推，收起鍵盤後不一定推回來
      if (!typing.peek()) scrollTo(0, 0);
    }, 100),
  );
  window.visualViewport?.addEventListener('resize', measure);
  window.visualViewport?.addEventListener('scroll', measure);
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
