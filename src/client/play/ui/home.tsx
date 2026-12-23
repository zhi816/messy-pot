import { useLayoutEffect, useRef, useState } from 'preact/hooks';
import { normalizeRoomCode } from '../../../shared/codes.ts';
import { ROOM } from '../../../shared/config.ts';
import { parseName } from '../../../shared/name.ts';
import { MAX_STARS, totalStars } from '../model/hud.ts';
import type { Store } from '../store.ts';
import { Button, Star } from './parts.tsx';

/** 暱稱輸入框：打完就存，沒打也能玩（用預設的名字） */
export function NameField({ store }: { store: Store }) {
  const { identity } = store.platform;
  const [text, setText] = useState(identity.named.value ? identity.profile.value.name : '');
  const save = () => {
    const name = parseName(text);
    if (name && name !== identity.profile.peek().name) identity.update({ name });
  };
  // 打到一半視窗被收掉（房主開始了）：輸入框來不及觸發 blur，自己存。要比外層的收尾早，所以用 layout
  const last = useRef(save);
  last.current = save;
  useLayoutEffect(() => () => last.current(), []);
  return (
    <label class="field">
      <span>暱稱</span>
      <input
        value={text}
        placeholder={identity.profile.value.name}
        maxLength={ROOM.nameMaxLength}
        autocomplete="off"
        spellcheck={false}
        enterkeyhint="done"
        onInput={(e) => setText(e.currentTarget.value)}
        onBlur={save}
        onKeyDown={(e) => {
          if (e.key === 'Enter') e.currentTarget.blur();
        }}
      />
    </label>
  );
}

export function Home({ store }: { store: Store }) {
  const [invited, setInvited] = useState(() => store.platform.invite.roomFromUrl());
  const [text, setText] = useState('');
  const { login, records } = store.platform.saves;
  const code = normalizeRoomCode(text);
  const stars = totalStars(records.value);

  return (
    <main class="home">
      <div class="corner">
        <Button store={store} icon="shirt" onClick={() => (store.sheet.value = 'look')}>
          換造型
        </Button>
      </div>
      <section class="side">
        <h1 class="logo">
          <b>一</b>
          <b>鍋</b>
          <b>亂</b>
        </h1>
        <NameField store={store} />
        {invited ? (
          <>
            <Button store={store} kind="main" onClick={() => store.join(invited, true)}>
              加入房間 {invited}
            </Button>
            <Button
              store={store}
              kind="quiet"
              back
              onClick={() => {
                store.platform.invite.setUrl(null);
                setInvited(null);
              }}
            >
              不進這間，回首頁
            </Button>
          </>
        ) : (
          <>
            <Button store={store} kind="main" disabled={store.busy.value} onClick={() => void store.open()}>
              {store.busy.value ? '開房中…' : '開房間'}
            </Button>
            <form
              class="join"
              onSubmit={(e) => {
                e.preventDefault();
                if (code) store.join(code, false);
              }}
            >
              <input
                value={text}
                placeholder="朋友的房間代碼"
                aria-label="房間代碼"
                maxLength={8}
                autocomplete="off"
                autocapitalize="characters"
                spellcheck={false}
                enterkeyhint="go"
                onInput={(e) => setText(e.currentTarget.value.toUpperCase())}
              />
              <button type="submit" class="btn soft" disabled={!code}>
                加入
              </button>
            </form>
          </>
        )}
        <div class="row foot">
          <Button store={store} kind="quiet" onClick={() => (store.sheet.value = 'login')}>
            <Star on />
            {stars}／{MAX_STARS}
            <span class="id">{login.value ?? '取個 ID 保存紀錄'}</span>
          </Button>
          <Button
            store={store}
            kind="quiet"
            icon="sound"
            label="聲音"
            onClick={() => (store.sheet.value = 'sound')}
          />
        </div>
      </section>
    </main>
  );
}
