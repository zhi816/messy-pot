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
/** 一張小圖最高（rem）與最低（rem = 16 px） */
const TALLEST = 3;
const SMALLEST = 1.6;

/** 底欄的一道菜：幾樣料、每張小圖的寬高比、菜名幾個字 */
export interface CardSize {
  parts: number;
  ratios: readonly number[];
  name: number;
}

/** 小圖高 icon（rem）時，整條底欄要多寬。和 styles.css 的 .rail 對齊 */
function railWidth(icon: number, cards: readonly CardSize[]): number {
  const tight = cards.length > 3;
  // 成品盤佔的寬度、托盤左右留白、組與組的間距、料與料之間的分隔線、只有菜名時托盤最窄多少（.tray 的 min-width）
  const [dome, pad, apart, cut, bare] = tight ? [3.8, 1.9, 0.5, 0.65, 2.7] : [3.9, 2.4, 1, 0.95, 2.6];
  return cards.reduce(
    (sum, { parts, ratios, name }) => {
      const pics = ratios.reduce((w, r) => w + Math.min(WIDEST, r) * icon, 0);
      const tray = pad + pics + (parts - 1) * cut + (ratios.length - 1) * 0.2;
      return sum + dome + Math.max(tray, bare + name * 1.3);
    },
    1.6 + (cards.length - 1) * apart,
  );
}

/**
 * 小圖能放多大（rem）：先扣掉成品盤、間距和菜名，剩下的寬度平均分，但不低於 16 px。
 * room 是整條底欄的寬度。
 */
export function iconSize(room: number, cards: readonly CardSize[]): number {
  let size = TALLEST;
  while (size > SMALLEST && railWidth(size, cards) > room) size -= 0.02;
  return Math.max(SMALLEST, size);
}

/** 4–5 道菜在窄螢幕維持 16 px 時是否超出整條底欄（超出就改成橫向滑動） */
export const recipeBarOverflows = (room: number, cards: readonly CardSize[]): boolean =>
  railWidth(SMALLEST, cards) > room;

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
  const icon = iconSize(room, cards);
  const overflow = recipeBarOverflows(room, cards);
  return (
    <div
      class={dishes.length > 3 ? 'rail-cards tight' : 'rail-cards'}
      style={{
        '--icon': `${icon.toFixed(2)}rem`,
        '--widest': WIDEST,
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
