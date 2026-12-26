import type { ComponentChildren } from 'preact';
import { useEffect, useRef, useState } from 'preact/hooks';
import { recipeOf } from '../../../shared/recipes.ts';
import { partName, partSteps, wareName } from '../model/hud.ts';
import { pinned } from '../model/keyboard.ts';
import { rawPic } from '../model/pictures.ts';
import { typing } from '../screen.ts';
import type { Store } from '../store.ts';

/** 到處都用得到的小零件 */

const STAR = 'M12 2.6l2.8 5.9 6.4.8-4.7 4.4 1.2 6.4L12 17l-5.7 3.1 1.2-6.4L2.8 9.3l6.4-.8z';
export const Star = ({ on }: { on: boolean }) => (
  <svg class={on ? 'star on' : 'star'} viewBox="0 0 24 24" aria-hidden="true">
    <path d={STAR} stroke-linejoin="round" />
  </svg>
);
export const Stars = ({ n, of = 3 }: { n: number; of?: number }) => (
  <span class="stars" role="img" aria-label={`${n} 顆星`}>
    {Array.from({ length: of }, (_, i) => (
      <Star key={i} on={i < n} />
    ))}
  </span>
);

const PATHS = {
  back: 'M15 5l-7 7 7 7',
  close: 'M6 6l12 12M18 6L6 18',
  pause: 'M9 5v14M15 5v14',
  play: 'M8 5l11 7-11 7z',
  sound: 'M4 10v4h4l5 4V6L8 10zM16 9q3 3 0 6M18.5 6.5q5 5.5 0 11',
  mute: 'M4 10v4h4l5 4V6L8 10zM17 9.5l5 5M22 9.5l-5 5',
  music: 'M9 17.5V6l10-2v11.5M6.5 15a2.5 2.5 0 100 5 2.5 2.5 0 000-5M16.5 13a2.5 2.5 0 100 5 2.5 2.5 0 000-5',
  musicOff:
    'M9 17.5V6l10-2v11.5M6.5 15a2.5 2.5 0 100 5 2.5 2.5 0 000-5M16.5 13a2.5 2.5 0 100 5 2.5 2.5 0 000-5M3.5 3.5l17 17',
  share: 'M12 15V4M8 7.5L12 3.5l4 4M6 11v8h12v-8',
  shirt: 'M8 4l-5 4 2.5 3.5L7 10.5V20h10v-9.5l1.5 1L21 8l-5-4q-4 4-8 0z',
  smile: 'M12 3a9 9 0 100 18 9 9 0 000-18M8.5 14q3.5 3.5 7 0M9 9.2v.6M15 9.2v.6',
  down: 'M12 4v11M7 11l5 5 5-5M5 20h14',
  lock: 'M7 11V8a5 5 0 0110 0v3M5.5 11h13v9h-13z',
  dice: 'M5 5h14v14H5zM9 9v.1M15 9v.1M12 12v.1M9 15v.1M15 15v.1',
  left: 'M14.5 6l-6 6 6 6',
  right: 'M9.5 6l6 6-6 6',
  plus: 'M12 5v14M5 12h14',
  check: 'M5 12.5l4.5 4.5L19 7.5',
  none: 'M12 4a8 8 0 100 16 8 8 0 000-16M6.5 6.5l11 11',
  door: 'M13 4h6v16h-6M4 12h10M10.5 8L14.5 12l-4 4',
} as const;
export const Icon = ({ name }: { name: keyof typeof PATHS }) => (
  <svg class="icon" viewBox="0 0 24 24" aria-hidden="true">
    <path d={PATHS[name]} />
  </svg>
);

/** 膠囊按鈕。按下去有聲音，也有厚度變化 */
export function Button(p: {
  store: Store;
  onClick: () => void;
  children?: ComponentChildren;
  kind?: 'main' | 'soft' | 'quiet';
  icon?: keyof typeof PATHS;
  label?: string;
  disabled?: boolean;
  back?: boolean;
  class?: string;
}) {
  return (
    <button
      type="button"
      class={`btn ${p.kind ?? 'soft'} ${p.children ? '' : 'round'} ${p.class ?? ''}`}
      aria-label={p.label}
      disabled={p.disabled}
      onClick={() => {
        // iPhone 點按鈕時輸入框不會自己放開，剛打的名字會來不及存，鍵盤也收不起來
        (document.activeElement as HTMLElement | null)?.blur?.();
        p.store.audio.ui(p.back ? 'back' : 'tap');
        p.onClick();
      }}
    >
      {p.icon && <Icon name={p.icon} />}
      {p.children}
    </button>
  );
}

/**
 * 手機打字時，鍵盤會蓋掉大半個畫面。把這些放在輸入框和它的按鈕外面那一層，
 * 正在打的那一列就會移到看得到的地方，按鈕也跟著。
 */
export function useTyping<T extends HTMLElement>() {
  const ref = useRef<T>(null);
  const area = typing.value;
  const mine = area !== null && ref.current?.contains(document.activeElement) === true;
  return {
    ref,
    'data-typing': mine,
    style: mine ? pinned(area) : undefined,
    // 按按鈕時先不要讓輸入框放開：一放開這一列就搬回去，手指下面的按鈕也不見了
    onMouseDown: (e: Event) => {
      if (mine && (e.target as Element).closest('button')) e.preventDefault();
    },
  };
}

/** 小圖：直接用遊戲裡的模型拍的，還沒拍好時留空位。名字見 model/pictures.ts */
/** shade：這張還沒拍好時，先放另一張的灰色剪影 */
export function Pic(p: { store: Store; id: string; class?: string; shade?: string }) {
  const { store, id, class: name = '', shade } = p;
  useEffect(() => store.director.want(shade ? [shade, id] : [id]), [store, id, shade]);
  const icons = store.director.icons.value;
  const own = icons.get(id);
  const picture = own ?? (shade && icons.get(shade));
  return (
    <span class={`pic ${name} ${shade && !own ? 'shade' : ''}`}>
      {picture && <img src={picture.url} alt="" draggable={false} />}
    </span>
  );
}

/** 一道菜的做法：番茄 切→煮，裝盤子 */
export function Recipe({ store, id }: { store: Store; id: string }) {
  const { name, batch } = recipeOf(id);
  const ware = wareName(id);
  return (
    <div class="recipe">
      <Pic store={store} id={id} class="big" />
      <div>
        <b>
          {name}
          {batch > 1 && <small>煮一次 {batch} 份</small>}
        </b>
        <div class="how">
          {partSteps(id).map((p, i) => (
            <span class="part" key={`${p.item}${i}`} title={partName(p.item)}>
              <Pic store={store} id={rawPic(p.item)} />
              {p.name}
              {p.steps.map((s) => (
                <em key={s}>{s}</em>
              ))}
            </span>
          ))}
          {ware && <span class="part ware">裝{ware}</span>}
        </div>
      </div>
    </div>
  );
}

/** 蓋在畫面上的小視窗；點旁邊就關掉 */
export function Dialog(p: {
  title: string;
  onClose?: () => void;
  /** 給了就在右上角放一個關閉鈕：內容裡沒有自己的「好」時用 */
  shut?: Store;
  children?: ComponentChildren;
  class?: string;
}) {
  return (
    // biome-ignore lint/a11y/noStaticElementInteractions: 點暗幕只是關閉的捷徑，視窗裡另有按鈕，鍵盤可按 Esc
    <div
      class="veil"
      role="presentation"
      onClick={(e) => {
        if (e.target === e.currentTarget) p.onClose?.();
      }}
      onKeyDown={(e) => {
        if (e.key === 'Escape') p.onClose?.();
      }}
    >
      <div class={`dialog ${p.class ?? ''}`} role="dialog" aria-modal="true" aria-label={p.title}>
        <h2>{p.title}</h2>
        {p.shut && p.onClose && (
          <Button
            store={p.shut}
            icon="close"
            label="關掉"
            class="shut"
            kind="quiet"
            back
            onClick={p.onClose}
          />
        )}
        {p.children}
      </div>
    </div>
  );
}

/** 每隔一小段時間重畫一次：給倒數、耐心條這種一直在變的東西 */
export function useBeat(ms: number): void {
  const [, set] = useState(0);
  useEffect(() => {
    const id = setInterval(() => set((n) => n + 1), ms);
    return () => clearInterval(id);
  }, [ms]);
}

/** 底部冒出來的一句提示 */
export function Toast({ store }: { store: Store }) {
  const said = store.toast.value;
  const [gone, setGone] = useState(0);
  const timer = useRef(0);
  useEffect(() => {
    if (!said) return;
    clearTimeout(timer.current);
    timer.current = window.setTimeout(() => setGone(said.n), Math.max(1900, said.text.length * 160));
  }, [said]);
  if (!said || said.n === gone) return null;
  return (
    <div class="toast" key={said.n} role="status">
      {said.text}
    </div>
  );
}
