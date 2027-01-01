import { effect } from '@preact/signals';
import { render } from 'preact';
import { browserSeatStore } from '../net/seat-store.ts';
import { device, guided, guiding, watchInstall } from './install.ts';
import { homeGuide } from './model/install.ts';
import { screen, tryLandscape, watchScreen } from './screen.ts';
import { createStore, type Store } from './store.ts';
import './styles.css';
import { App } from './ui/app.tsx';
import { watchUpdate } from './update.ts';

const get = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const app = get('app');

/** 打包後樣式表只是先下載（vite.config.ts 的 styleAfterBoot），這裡套上；開發模式沒有這一行 */
function styled(): Promise<void> {
  const early = document.querySelector<HTMLLinkElement>('link[data-app-css]');
  if (!early) return Promise.resolve();
  // 另外插一個一般的樣式表（和打包工具載 CSS 的寫法一樣），不靠改 rel 之後會不會再通知
  const link = document.createElement('link');
  link.rel = 'stylesheet';
  link.crossOrigin = early.crossOrigin;
  link.href = early.href;
  return new Promise((done) => {
    // 下載失敗就停在載入畫面，play.html 會出「再試一次」
    link.addEventListener('load', () => done());
    document.head.append(link);
  });
}

/** 畫面出來了：收掉寫在 play.html 的載入畫面。等兩格，字級和版面先到位才不會跳 */
function booted(): void {
  const boot = document.getElementById('boot');
  requestAnimationFrame(() =>
    requestAnimationFrame(() => {
      boot?.classList.add('done');
      setTimeout(() => boot?.remove(), 250);
    }),
  );
}

watchInstall();
await styled();
watchScreen();
effect(() => {
  const { w, h, turned } = screen.value;
  app.style.width = `${w}px`;
  app.style.height = `${h}px`;
  app.classList.toggle('turned', turned);
});

function open(): Store | null {
  try {
    return createStore(get<HTMLCanvasElement>('stage'), get<HTMLCanvasElement>('paper'));
  } catch (err) {
    // 太舊的瀏覽器，或硬體加速被關掉
    console.error(err);
    render(
      <main class="sorry">
        <h2>這個瀏覽器畫不出 3D 畫面</h2>
        <p>請更新瀏覽器，或改用 Safari、Chrome 打開同一個連結</p>
      </main>,
      get('ui'),
    );
    return null;
  }
}
const store = open();
if (store) begin(store);
booted();

function begin(store: Store): void {
  render(<App store={store} />, get('ui'));

  watchUpdate(() => (store.session.peek()?.room.peek()?.phase ?? 'lobby') === 'lobby');

  // 瀏覽器規定要先碰過畫面才能出聲；切回分頁後也可能要再叫醒一次。有的瀏覽器放開手指那一下才算數
  for (const type of ['pointerdown', 'pointerup', 'click']) {
    addEventListener(type, () => store.audio.unlock(), { capture: true });
  }
  // 長按不要跳出選字或圖片選單
  addEventListener('contextmenu', (e) => {
    if (!(e.target instanceof HTMLInputElement)) e.preventDefault();
  });

  // 玩到一半重新整理，或是取過名字的人點邀請連結：直接進房間。第一次來的人先在首頁填暱稱
  const code = store.platform.invite.roomFromUrl();
  const seat = code !== null && browserSeatStore().get(code);
  // 第一次來先教怎麼加到主畫面；玩到一半重新整理的人不要擋他
  if (!seat && !guided() && homeGuide(device, true).how !== 'none') guiding.value = true;
  if (code && (seat || store.platform.identity.named.peek())) {
    store.join(code, true);
    // 全螢幕與鎖橫向要等手指碰過畫面，瀏覽器才准
    addEventListener('pointerup', tryLandscape, { once: true });
  }
}
