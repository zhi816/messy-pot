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

/** 做法欄：左邊是這一關的成品，右邊是目前選到的那道的步驟 */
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
  const shown = current && dishes.includes(current) ? current : (dishes[0] ?? null);
  const ware = shown ? wareName(shown) : null;
  return (
    <>
      <div class="rail-dishes">
        {dishes.map((id) => {
          const { name } = recipeOf(id);
          return (
            <button
              type="button"
              key={id}
              class={id === shown ? 'rail-dish on' : 'rail-dish'}
              aria-label={`${name}的做法`}
              aria-pressed={id === shown}
              onPointerDown={(e) => e.stopPropagation()}
              onClick={() => onPick(id)}
            >
              <Pic store={store} id={id} />
              <span>{name}</span>
            </button>
          );
        })}
      </div>
      {shown && (
        <div class="rail-steps">
          {partSteps(shown).map((p, i) => (
            <span class="rail-step" key={`${p.item}${i}`}>
              <Pic store={store} id={p.item} />
              {p.steps.map((s) => (
                <em key={s}>{s}</em>
              ))}
            </span>
          ))}
          {ware && <span class="rail-step ware">裝{ware}</span>}
        </div>
      )}
    </>
  );
}
