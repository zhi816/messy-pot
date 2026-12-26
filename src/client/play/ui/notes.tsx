import { NOTES, VERSION } from '../model/notes.ts';
import type { Store } from '../store.ts';
import { Dialog } from './parts.tsx';

/** 首頁右下角的版本號點開：每一版改了什麼 */
export function Notes({ store }: { store: Store }) {
  return (
    <Dialog
      title="更新內容"
      class="wide notes"
      shut={store}
      onClose={() => {
        store.sheet.value = null;
      }}
    >
      <ol>
        {NOTES.map((r) => (
          <li key={r.version}>
            <h3>
              v{r.version}
              <small>{r.date}</small>
              {r.version === VERSION && <em>目前版本</em>}
            </h3>
            <ul>
              {r.items.map((item) => (
                <li key={item.text}>
                  <b>{item.kind}</b>
                  <span>{item.text}</span>
                </li>
              ))}
            </ul>
          </li>
        ))}
      </ol>
    </Dialog>
  );
}
