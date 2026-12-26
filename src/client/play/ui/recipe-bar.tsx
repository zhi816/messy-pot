import type { ComponentChildren } from 'preact';
import { recipeOf } from '../../../shared/recipes.ts';
import { partSteps, wareName } from '../model/hud.ts';
import { rawPic, toolPic } from '../model/pictures.ts';
import { screen } from '../screen.ts';
import type { Store } from '../store.ts';
import { Pic } from './parts.tsx';

/** 底欄插槽：貼在下緣的木檯，擋住點擊以免穿透成走路 */
export function BottomSlot({ children }: { children: ComponentChildren }) {
  return (
    <div
      class="rail"
      onPointerDown={(e) => e.stopPropagation()}
      onPointerUp={(e) => e.stopPropagation()}
      onPointerCancel={(e) => e.stopPropagation()}
    >
      {children}
    </div>
  );
}

/** 瘦長的圖（刀、肉片）最多佔高度的幾倍寬 */
const WIDEST = 1.25;
/** 一張小圖最高（rem）、一般版面最低（rem = 16 px），和菜太多整卡縮小時的最低 */
const TALLEST = 3;
const SMALLEST = 1.6;
const MINI_ICON = 1.05;

/** 兩個尺寸之間照 scale（1 = 一般、0 = 最小）內插 */
const mix = (mini: number, full: number, scale: number): number => mini + (full - mini) * scale;

/** 底欄的一道菜：幾樣料、每張小圖的寬高比、菜名幾個字 */
export interface CardSize {
  parts: number;
  ratios: readonly number[];
  name: number;
}

/**
 * 小圖高 icon（rem）、整卡縮放 scale 時，整條底欄要多寬。和 styles.css 的 .rail 對齊。
 * scale = 1 是原本的版面（四道菜以上用 tight）；scale < 1 時成品盤、托盤留白、菜名、
 * 間距和分隔線一起縮（styles.css 用同一組 CSS 變數），按鈕高度不縮，還是點得到。
 * 菜多到只縮小圖不夠（4-6 六道菜光固定寬度就超過畫面，問題 52），所以要整卡一起縮。
 */
export function railWidth(icon: number, cards: readonly CardSize[], scale = 1): number {
  const tight = cards.length > 3 || scale < 1;
  // 成品盤佔的寬度、托盤左右留白、組與組的間距、料與料之間的分隔線、只有菜名時托盤最窄多少（.tray 的 min-width）、菜名一字多寬、小圖之間多寬
  const [dome, pad, apart, cut, bare, glyph, between] = tight
    ? [
        mix(2.2, 3.8, scale),
        mix(1.05, 1.9, scale),
        mix(0.2, 0.5, scale),
        mix(0.3, 0.65, scale),
        mix(1.65, 2.7, scale),
        mix(0.95, 1.3, scale),
        mix(0.08, 0.2, scale),
      ]
    : [3.9, 2.4, 1, 0.95, 2.6, 1.3, 0.2];
  return cards.reduce(
    (sum, { parts, ratios, name }) => {
      const pics = ratios.reduce((w, r) => w + Math.min(WIDEST, r) * icon, 0);
      const tray = pad + pics + (parts - 1) * cut + (ratios.length - 1) * between;
      return sum + dome + Math.max(tray, bare + name * glyph);
    },
    1.6 + Math.max(0, cards.length - 1) * apart,
  );
}

/** 底欄怎麼排才放得下：小圖多高、整卡縮多少、縮到最小還是放不下（改橫向滑動） */
export interface RailFit {
  icon: number;
  scale: number;
  overflow: boolean;
}

/**
 * 底欄放進 room（rem）的方法：先只縮小圖（不低於 16 px），外觀和以前一樣；
 * 還放不下才整卡一起縮，六道菜也全看得到、不用滑。縮到最小還放不下（很窄的畫面）
 * 才改橫向滑動。
 */
export function railFit(room: number, cards: readonly CardSize[]): RailFit {
  let size = TALLEST;
  while (size > SMALLEST && railWidth(size, cards) > room) size -= 0.02;
  if (railWidth(Math.max(SMALLEST, size), cards) <= room) {
    return { icon: Math.max(SMALLEST, size), scale: 1, overflow: false };
  }
  for (let scale = 0.98; scale >= 0; scale -= 0.02) {
    const icon = mix(MINI_ICON, SMALLEST, scale);
    if (railWidth(icon, cards, scale) <= room) return { icon, scale, overflow: false };
  }
  return { icon: MINI_ICON, scale: 0, overflow: true };
}

/** 小圖能放多大（rem）。room 是整條底欄的寬度 */
export const iconSize = (room: number, cards: readonly CardSize[]): number => railFit(room, cards).icon;

/** 縮到最小還是超出整條底欄（超出就改成橫向滑動） */
export const recipeBarOverflows = (room: number, cards: readonly CardSize[]): boolean =>
  railFit(room, cards).overflow;

/** 整卡縮小時給 styles.css 的尺寸（rem）；scale = 1 不給，用原本的版面 */
function compactVars(scale: number): Record<string, string> {
  if (scale >= 1) return {};
  const rem = (mini: number, full: number) => `${mix(mini, full, scale).toFixed(3)}rem`;
  return {
    '--gap': rem(0.2, 0.5),
    '--dome': rem(3.2, 5),
    '--dome-pic-w': rem(2.6, 4.1),
    '--dome-pic-h': rem(2.35, 3.7),
    '--dome-overlap': rem(1, 1.3),
    '--dome-lift': rem(-0.35, -0.7),
    '--tray-h': rem(3.1, 3.9),
    '--tray-pad-l': rem(0.8, 1.5),
    '--tray-pad-r': rem(0.25, 0.4),
    '--tray-min-base': rem(1.65, 2.7),
    '--tray-min-name': rem(0.95, 1.3),
    '--name-font': rem(0.95, 1.3),
    '--name-line': rem(1.35, 1.7),
    '--name-left': rem(0.95, 1.6),
    '--name-pad': rem(0.4, 0.7),
    '--name-top': rem(-0.95, -1.15),
    '--chain-gap': rem(0.08, 0.2),
    '--cut-w': rem(0.14, 0.2),
    '--cut-gap': rem(0.02, 0.05),
    '--cut-h': rem(1.5, 2.2),
  };
}

/** 食譜欄：每道菜一組，成品在凸起的盤子裡，後面接食材和廚具。圖都是廚房裡的模型拍的 */
export function RecipeBar({
  store,
  dishes,
  current,
  onPick,
}: {
  store: Store;
  dishes: readonly string[];
  current: string | null;
  onPick: (id: string) => void;
}) {
  const { w, u, safe } = screen.value;
  const pictures = store.director.icons.value;
  const groups = dishes.map((id) => ({ id, parts: partSteps(id) }));
  const cards = groups.map(({ id, parts }) => ({
    parts: parts.length,
    ratios: parts
      .flatMap((p) => [rawPic(p.item), ...p.steps.map(toolPic)])
      .map((key) => pictures.get(key)?.ratio ?? 1),
    name: [...recipeOf(id).name].length,
  }));
  const room = (w - safe.left - safe.right) / (10 * u);
  const { icon, scale, overflow } = railFit(room, cards);
  return (
    <div
      class={dishes.length > 3 || scale < 1 ? 'rail-cards tight' : 'rail-cards'}
      style={{
        '--icon': `${icon.toFixed(2)}rem`,
        '--widest': WIDEST,
        ...compactVars(scale),
        ...(overflow
          ? {
              overflowX: 'auto',
              justifyContent: 'flex-start',
              paddingTop: '1.3rem',
              marginTop: '-1.3rem',
              scrollbarWidth: 'none',
              touchAction: 'pan-x pan-y',
            }
          : {}),
      }}
    >
      {groups.map(({ id, parts }) => {
        const { name } = recipeOf(id);
        const ware = wareName(id);
        const how = parts.map((p) => p.name + p.steps.join('')).join('、');
        return (
          <button
            type="button"
            key={id}
            class={id === current ? 'rail-card on' : 'rail-card'}
            aria-label={`${name}：${how}${ware ? `，裝${ware}` : ''}。點一下看完整做法`}
            aria-pressed={id === current}
            onPointerDown={(e) => e.stopPropagation()}
            onClick={() => onPick(id)}
          >
            <span class="dome">
              <Pic store={store} id={id} />
            </span>
            <span class="tray" style={{ '--name': [...name].length }}>
              <b>{name}</b>
              {parts.map((p, i) => (
                <span class="chain" key={`${p.item}${i}`}>
                  <Pic store={store} id={rawPic(p.item)} />
                  {p.steps.map((s) => (
                    <Pic key={s} store={store} id={toolPic(s)} />
                  ))}
                </span>
              ))}
            </span>
          </button>
        );
      })}
    </div>
  );
}
