import type { ComponentChildren } from 'preact';
import { recipeOf } from '../../../shared/recipes.ts';
import { partSteps, wareName } from '../model/hud.ts';
import type { Store } from '../store.ts';
import { Pic } from './parts.tsx';

/**
 * 底欄插槽。遊戲中貼在下緣，擋住點擊以免穿透成走路。
 * 內容之後可以換成即時訂單或其他欄，不必改插槽本身。
 */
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

/** 做法欄：這一關每道菜一張小卡，成品和材料一次看完，不必先點 */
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
  return (
    <div class="rail-cards">
      {dishes.map((id) => {
        const { name } = recipeOf(id);
        const ware = wareName(id);
        const bits = partSteps(id);
        const how = bits.map((p) => `${p.name}${p.steps.length ? p.steps.join('') : ''}`).join('、');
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
            <span class="rail-card-dish">
              <Pic store={store} id={id} />
              <b>{name}</b>
            </span>
            <span class="rail-card-parts">
              {bits.map((p, i) => (
                <span class="rail-bit" key={`${p.item}${i}`} title={p.name}>
                  <Pic store={store} id={p.item} />
                  {p.steps.length > 0 && <em>{p.steps.join('')}</em>}
                </span>
              ))}
              {ware && <em class="rail-ware">{ware === '紙袋' ? '袋' : '盤'}</em>}
            </span>
          </button>
        );
      })}
    </div>
  );
}
