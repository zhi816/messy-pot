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

/** 不設下限時算出來的每張小圖高度（rem） */
function rawIconSize(room: number, dishes: readonly number[], ratios: readonly number[]): number {
  const tight = dishes.length > 3;
  // 和 styles.css 的 .rail 對齊：成品盤加左右留白、組與組的間距、料與料之間的分隔線
  const [frame, apart, cut] = tight ? [5.7, 0.5, 0.65] : [6.3, 1, 0.95];
  const parts = dishes.reduce((sum, n) => sum + n, 0);
  const fixed =
    1.6 +
    dishes.length * frame +
    (dishes.length - 1) * apart +
    (parts - dishes.length) * cut +
    (ratios.length - dishes.length) * 0.2;
  const wide = ratios.reduce((sum, r) => sum + Math.min(WIDEST, r), 0);
  return Math.max(0, room - fixed) / Math.max(1, wide);
}

/**
 * 小圖能放多大（rem）：先扣掉成品盤和間距，剩下的寬度平均分，但不低於 16 px。
 * room 是整條底欄的寬度；dishes 是每道菜有幾樣料；ratios 是每張小圖的寬高比。
 */
export function iconSize(room: number, dishes: readonly number[], ratios: readonly number[]): number {
  return Math.min(TALLEST, Math.max(SMALLEST, rawIconSize(room, dishes, ratios)));
}

/** 4–5 道菜在窄螢幕維持 16 px 時是否超出整條底欄（超出就改成橫向滑動） */
export function recipeBarOverflows(
  room: number,
  dishes: readonly number[],
  ratios: readonly number[],
): boolean {
  return rawIconSize(room, dishes, ratios) < SMALLEST;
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
  const ratios = groups
    .flatMap((g) => g.parts)
    .flatMap((p) => [rawPic(p.item), ...p.steps.map(toolPic)])
    .map((key) => pictures.get(key)?.ratio ?? 1);
  const room = (w - safe.left - safe.right) / (10 * u);
  const dishParts = groups.map((g) => g.parts.length);
  const icon = iconSize(room, dishParts, ratios);
  const overflow = recipeBarOverflows(room, dishParts, ratios);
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
              touchAction: 'pan-x',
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
            <span class="tray">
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
