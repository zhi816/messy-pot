import { useEffect, useRef } from 'preact/hooks';
import { type Look, shuffleLook } from '../../../shared/look.ts';
import { hasHat, rowsFor } from '../model/looks.ts';
import { facePic, hatPic } from '../model/pictures.ts';
import type { Store } from '../store.ts';
import { NameField } from './home.tsx';
import { Button, Icon, Pic } from './parts.tsx';

/** 在房間裡換的造型也要讓朋友看到；停手一下才送，不要每點一次就送一次 */
export function useShareLook(store: Store): void {
  const { identity } = store.platform;
  const { look, name } = identity.profile.peek();
  const session = store.session.value;
  const sent = useRef({ name, look });
  useEffect(() => {
    const send = () => {
      // 讀當下的值：iPhone 上打完名字直接按「好了」，這個視窗關掉前不會再畫一次
      const { name, look } = identity.profile.peek();
      if (name === sent.current.name && look === sent.current.look) return;
      sent.current = { name, look };
      session?.setLook(name, look);
    };
    let id = 0;
    const watch = identity.profile.subscribe(() => {
      clearTimeout(id);
      id = window.setTimeout(send, 250);
    });
    // 關掉的時候把最後的樣子送出去，也包括房主直接開始、視窗被收掉的情況
    return () => {
      watch();
      clearTimeout(id);
      send();
    };
  }, [session, identity]);
}

/** 換造型：左邊是自己的 3D 角色（手指左右撥可以轉），右邊是選項 */
export function LookEditor({ store }: { store: Store }) {
  const { identity } = store.platform;
  const { look } = identity.profile.value;
  const set = (next: Look) => identity.update({ look: next });

  useShareLook(store);

  const close = () => {
    store.sheet.value = null;
  };
  return (
    <main class="look">
      <div class="corner">
        <Button store={store} icon="back" back onClick={close}>
          好了
        </Button>
        <Button store={store} icon="dice" label="隨機" onClick={() => set(shuffleLook(look))} />
      </div>
      <section class="side scroll">
        <NameField store={store} />
        {rowsFor(look).map((row) => (
          <section class="pick" key={row.key} aria-label={row.title}>
            <h3>{row.title}</h3>
            <div class="choices">
              {row.options.map((o, i) => (
                <button
                  type="button"
                  key={o.label}
                  class={`${o.swatch ? 'swatch' : row.key === 'who' ? 'chip cap' : row.key === 'hat' ? 'chip cap' : 'chip'} ${look[row.key] === i ? 'on' : ''}`}
                  style={o.swatch ? { background: o.swatch } : undefined}
                  aria-label={o.label}
                  aria-pressed={look[row.key] === i}
                  onClick={() => {
                    store.audio.ui('tap');
                    set({ ...look, [row.key]: i });
                  }}
                >
                  {row.key === 'who' ? (
                    <Pic store={store} id={facePic({ ...look, who: i })} />
                  ) : row.key === 'hat' ? (
                    hasHat(i) ? (
                      <Pic store={store} id={hatPic(look, i)} />
                    ) : (
                      <Icon name="none" />
                    )
                  ) : (
                    !o.swatch && o.label
                  )}
                </button>
              ))}
            </div>
          </section>
        ))}
      </section>
    </main>
  );
}
