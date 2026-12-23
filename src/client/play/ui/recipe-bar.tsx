import type { ComponentChildren } from 'preact';
import { recipeOf } from '../../../shared/recipes.ts';
import { partSteps, wareIcon, wareName } from '../model/hud.ts';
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

/** 去背廚具／器皿貼紙。路徑都是閉合外形，暖色底上靠深色描邊認得出來 */
const MARK = {
  切: 'M3.5 15.2h17v3.2h-17zM6.2 15.2V8.4h11.6v6.8M14.2 4.2l5.2 5.2-7.6 7.6-2.2-2.2z',
  煮: 'M4.2 10.2h15.6v6.2a3.4 3.4 0 01-3.4 3.4H7.6a3.4 3.4 0 01-3.4-3.4zM3.2 10.2h17.6M8 7.4c.8-2.2 7.2-2.2 8 0',
  炒: 'M3.6 11.2h13.2l-1.2 6.4H5.2zM16.6 11.2l4.6-3.4M7.4 11.2c0-2.2 6.4-2.2 6.4 0',
  煎: 'M2.8 12.2h13.6a4.2 4.2 0 01-4.2 4.6H7a4.2 4.2 0 01-4.2-4.6zM16.2 12.2h5',
  炸: 'M5.4 8.4h13.2l-1.2 11.2H6.6zM7.4 8.4V6.2h9.2v2.2M8.6 12h6.8M8.6 15.4h6.8',
  裝: 'M7.2 6.4h9.6l-1.1 12.4H8.3zM7.2 10.6h9.6',
  盤: 'M3.2 12.4c0 4.4 17.6 4.4 17.6 0 0-2.6-3.9-4.6-8.8-4.6s-8.8 2-8.8 4.6zM6.4 12.2c0-1.8 2.6-3.2 5.6-3.2s5.6 1.4 5.6 3.2',
  碗: 'M4.4 9.2h15.2c0 6.2-3.2 9.4-7.6 9.4S4.4 15.4 4.4 9.2zM3.4 9.2h17.2',
  杯: 'M6.6 5.6h9.2l-1.1 13.6H7.7zM15.4 8.4h2.6a2.2 2.2 0 010 4.4h-2.2',
  袋: 'M5.4 8.6h13.2l1.2 10.8H4.2zM8.6 8.6c0-3.2 6.8-3.2 6.8 0',
  鐵盤: 'M3.4 8.4h17.2v9.4H3.4zM6.4 8.4V6.2h11.2v2.2',
} as const;

type MarkName = keyof typeof MARK;

function Mark({ name }: { name: MarkName }) {
  return (
    <svg class="rail-mark" viewBox="0 0 24 24" aria-hidden="true" data-mark={name}>
      <path d={MARK[name]} />
    </svg>
  );
}

function stepMark(step: string): MarkName | null {
  return step in MARK ? (step as MarkName) : null;
}

/** 做法欄：這一關每道菜一組貼紙，成品和材料一次看完，不必先點 */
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
        const icon = wareIcon(id);
        const bits = partSteps(id);
        const how = bits.map((p) => `${p.name}${p.steps.length ? p.steps.join('') : ''}`).join('、');
        return (
          <button
            type="button"
            key={id}
            class={id === current ? 'rail-card on' : 'rail-card'}
            aria-label={`${name}：${how}${ware ? `，裝${ware}` : icon === '杯' ? '，用杯子' : ''}。點一下看完整做法`}
            aria-pressed={id === current}
            onPointerDown={(e) => e.stopPropagation()}
            onClick={() => onPick(id)}
          >
            <span class="rail-card-dish">
              <span class="rail-dome">
                <Pic store={store} id={id} />
              </span>
              <b>{name}</b>
            </span>
            <span class="rail-card-parts">
              {bits.map((p, i) => (
                <span class="rail-bit" key={`${p.item}${i}`} title={p.name}>
                  <Pic store={store} id={p.item} />
                  {p.steps.map((s) => {
                    const mark = stepMark(s);
                    return mark ? <Mark key={s} name={mark} /> : null;
                  })}
                </span>
              ))}
              {icon && <Mark name={icon} />}
            </span>
          </button>
        );
      })}
    </div>
  );
}
