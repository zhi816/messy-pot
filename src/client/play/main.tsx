import { effect } from '@preact/signals';
import { render } from 'preact';
import { browserSeatStore } from '../net/seat-store.ts';
import { screen, watchScreen } from './screen.ts';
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

// 玩到一半重新整理：座位還在，直接回去
const code = store.platform.invite.roomFromUrl();
if (code && browserSeatStore().get(code)) store.join(code, true);
