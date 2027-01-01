import { recipeOf } from '../../../shared/recipes.ts';
import type { BellView } from '../model/hud.ts';
import { clock } from '../model/hud.ts';
import type { Store } from '../store.ts';
import { Pic } from './parts.tsx';

/** 右上角的上課鐘：倒數、學生預訂單（問題 104）、攤位和備餐數量 */
export function BellBar({ store, bell, waves }: { store: Store; bell: BellView; waves: number }) {
  const state = `${bell.active ? ' on' : ''}${bell.urgent ? ' urgent' : ''}${bell.ringing ? ' ring' : ''}`;
  return (
    <div class={`bell-bar${state}`} role="status" aria-live="polite">
      {bell.ringing ? (
        <b class="bell-title">
          打鐘了！拿到 {bell.got}／流失 {bell.lost}
        </b>
      ) : bell.active ? (
        <div class="bell-row">
          <b class="bell-title">上課鐘 {clock(bell.seconds)}</b>
          <span class="bell-track">
            <i style={{ width: `${Math.round((1 - bell.progress) * 100)}%` }} />
          </span>
        </div>
      ) : (
        <b class="bell-title">
          {bell.seconds > 0 && bell.wave < waves ? `上課鐘 ${clock(bell.seconds)} 後` : '上課鐘已打完'}
        </b>
      )}
      {bell.preorder.length > 0 && (
        <div class="bell-order">
          <span class="bell-label">預訂</span>
          <ul aria-label="學生預訂單">
            {bell.preorder.map(({ id, want, short }) => (
              <li
                key={id}
                aria-label={`${recipeOf(id).name} ${want} 份，${short > 0 ? `還差 ${short} 份` : '備好了'}`}
              >
                <span class="bell-dish">
                  <Pic store={store} id={id} />
                  <b>×{want}</b>
                </span>
                <em class={short > 0 ? 'short' : 'ok'}>{short > 0 ? `差${short}` : '✓好了'}</em>
              </li>
            ))}
          </ul>
        </div>
      )}
      {!bell.ringing && (
        <small>
          {bell.active ? `學生 ${bell.students}` : `備餐 ${bell.prep}`} · 攤位 {bell.stall}/{bell.cap}
        </small>
      )}
    </div>
  );
}
