import { effect } from '@preact/signals';
import { render } from 'preact';
import { browserSeatStore } from '../net/seat-store.ts';
import { screen, tryLandscape, watchScreen } from './screen.ts';
import { createStore } from './store.ts';
import './styles.css';
import { App } from './ui/app.tsx';

const get = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const app = get('app');

watchScreen();
effect(() => {
  const { w, h, turned } = screen.value;
  app.style.width = `${w}px`;
  app.style.height = `${h}px`;
  app.classList.toggle('turned', turned);
});

const store = createStore(get<HTMLCanvasElement>('stage'), get<HTMLCanvasElement>('paper'));
render(<App store={store} />, get('ui'));

// 瀏覽器規定要先碰過畫面才能出聲；切回分頁後也可能要再叫醒一次
addEventListener('pointerdown', () => store.audio.unlock(), { capture: true });
// 長按不要跳出選字或圖片選單
addEventListener('contextmenu', (e) => {
  if (!(e.target instanceof HTMLInputElement)) e.preventDefault();
});

// 玩到一半重新整理，或是取過名字的人點邀請連結：直接進房間。第一次來的人先在首頁填暱稱
const code = store.platform.invite.roomFromUrl();
if (code && (browserSeatStore().get(code) || store.platform.identity.named.peek())) {
  store.join(code, true);
  // 全螢幕與鎖橫向要等手指碰過畫面，瀏覽器才准
  addEventListener('pointerup', tryLandscape, { once: true });
}
