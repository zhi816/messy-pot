import { useEffect, useRef } from 'preact/hooks';
import { type Look, randomLook } from '../../../shared/look.ts';
import { LOOK_ROWS } from '../model/looks.ts';
import type { Store } from '../store.ts';
import { NameField } from './home.tsx';
import { Button } from './parts.tsx';

/** 換造型：左邊是自己的 3D 角色（手指左右撥可以轉），右邊是選項 */
export function LookEditor({ store }: { store: Store }) {
  const { identity } = store.platform;
  const { look, name } = identity.profile.value;
  const set = (next: Look) => identity.update({ look: next });

  // 在房間裡換的也要讓朋友看到；停手一下才送，不要每點一次就送一次
  const session = store.session.value;
  const first = useRef(true);
  useEffect(() => {
    if (first.current) {
      first.current = false;
      return;
    }
    const id = setTimeout(() => session?.setLook(name, look), 250);
    return () => clearTimeout(id);
  }, [session, look, name]);

  const close = () => {
    session?.setLook(name, look);
    store.sheet.value = null;
  };
  return (
    <main class="look">
      <div class="corner">
        <Button store={store} icon="back" back onClick={close}>
          好了
        </Button>
        <Button store={store} icon="dice" label="隨機" onClick={() => set(randomLook())} />
      </div>
      <section class="side scroll">
        <NameField store={store} />
        {LOOK_ROWS.map((row) => (
          <section class="pick" key={row.key} aria-label={row.title}>
            <h3>{row.title}</h3>
            <div class="choices">
              {row.options.map((o, i) => (
                <button
                  type="button"
                  key={o.label}
                  class={`${o.swatch ? 'swatch' : 'chip'} ${look[row.key] === i ? 'on' : ''}`}
                  style={o.swatch ? { background: o.swatch } : undefined}
                  aria-label={o.label}
                  aria-pressed={look[row.key] === i}
                  onClick={() => {
                    store.audio.ui('tap');
                    set({ ...look, [row.key]: i });
                  }}
                >
                  {!o.swatch && o.label}
                </button>
              ))}
            </div>
          </section>
        ))}
      </section>
    </main>
  );
}
