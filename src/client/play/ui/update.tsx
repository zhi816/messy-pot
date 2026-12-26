import type { Store } from '../store.ts';
import { updated } from '../update.ts';

/** 首頁和大廳的更新提醒。重新整理後會回到同一個房間、同一個座位 */
export function UpdateNotice({ store }: { store: Store }) {
  if (!updated.value) return null;
  return (
    <div class="update" role="status">
      <button
        type="button"
        class="btn"
        onClick={() => {
          store.audio.ui('tap');
          location.reload();
        }}
      >
        <b>
          遊戲更新了
          <span>重新整理</span>
        </b>
      </button>
    </div>
  );
}
