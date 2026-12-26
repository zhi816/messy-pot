import type { ComponentChildren } from 'preact';
import { useEffect, useLayoutEffect, useRef, useState } from 'preact/hooks';
import { normalizeRoomCode } from '../../../shared/codes.ts';
import { ROOM } from '../../../shared/config.ts';
import { parseName } from '../../../shared/name.ts';
import type { Session } from '../../contract.ts';
import type { Box } from '../model/bubbles.ts';
import { MAX_STARS, totalStars } from '../model/hud.ts';
import { SHADOW } from '../model/looks.ts';
import { VERSION } from '../model/notes.ts';
import { bodyPic, rawPic, starPic } from '../model/pictures.ts';
import type { Store } from '../store.ts';
import { Button, Pic, useTyping } from './parts.tsx';
import { MusicSwitch } from './sound.tsx';
import { UpdateNotice } from './update.tsx';

const NAME_SEGMENTER = new Intl.Segmenter('zh-Hant', { granularity: 'grapheme' });
/** 最長 12 個家庭 ZWJ 表情符號（與 src/shared/name.ts 相同上限） */
const MAX_NAME_UNITS = 132;

function clipName(raw: string): string {
  const kept = [...NAME_SEGMENTER.segment(raw)].slice(0, ROOM.nameMaxLength).map((s) => s.segment);
  let out = kept.join('');
  while (out.length > MAX_NAME_UNITS && kept.length > 0) {
    kept.pop();
    out = kept.join('');
  }
  return out;
}

/** 暱稱輸入框：打完就存，沒打也能玩（用預設的名字） */
export function NameField({ store }: { store: Store }) {
  const { identity } = store.platform;
  const [text, setText] = useState(identity.named.value ? identity.profile.value.name : '');
  const composing = useRef(false);
  /** 打了字還沒存 */
  const typed = useRef(false);
  // 名字在別的地方換了（剛建好 ID、別台裝置改過）：沒在打字就跟著換
  const current = identity.named.value ? identity.profile.value.name : '';
  useLayoutEffect(() => {
    if (!typed.current) setText(current);
  }, [current]);
  const save = () => {
    if (!typed.current) return;
    typed.current = false;
    const name = parseName(text);
    if (name && name !== identity.profile.peek().name) identity.update({ name });
  };
  // 打到一半視窗被收掉（房主開始了）：輸入框來不及觸發 blur，自己存。要比外層的收尾早，所以用 layout
  const last = useRef(save);
  last.current = save;
  useLayoutEffect(() => () => last.current(), []);
  const row = useTyping<HTMLLabelElement>();
  return (
    <label class="field" {...row}>
      <span>暱稱</span>
      <input
        value={text}
        placeholder={identity.profile.value.name}
        autocomplete="off"
        spellcheck={false}
        enterkeyhint="done"
        onCompositionStart={() => {
          composing.current = true;
        }}
        onCompositionEnd={(e) => {
          composing.current = false;
          typed.current = true;
          const next = clipName(e.currentTarget.value);
          if (next !== e.currentTarget.value) e.currentTarget.value = next;
          setText(next);
        }}
        onInput={(e) => {
          const val = e.currentTarget.value;
          typed.current = true;
          if (composing.current || (e as InputEvent).isComposing) {
            setText(val);
            return;
          }
          const next = clipName(val);
          if (next !== val) e.currentTarget.value = next;
          setText(next);
        }}
        onBlur={save}
        onKeyDown={(e) => {
          if (e.key === 'Enter') e.currentTarget.blur();
        }}
      />
      {row['data-typing'] && (
        <Button store={store} kind="main" onClick={() => {}}>
          好了
        </Button>
      )}
    </label>
  );
}

/** 先做兩個方向給宇挑：網址加 ?home=b 看第二個。挑好之後拿掉沒選的那一個 */
const LOOK = new URLSearchParams(globalThis.location?.search ?? '').get('home') === 'b' ? 'b' : 'a';

/** 從鍋子裡冒出來的料，用遊戲裡的模型拍的 */
const BITS = ['mushroom', 'tomato'];

/** 首頁、邀請連結、進房中共用：一口大鍋，店名和料從鍋子裡冒出來。below 放鍋子下面、版本號左邊的空地 */
function Counter(p: {
  store: Store;
  children: ComponentChildren;
  below?: ComponentChildren;
  tight?: boolean;
}) {
  return (
    <section class={p.tight ? 'side tight' : 'side'}>
      <h1 class="logo" aria-label="一鍋亂">
        {LOOK === 'a' && (
          <>
            <svg class="steam" viewBox="0 0 300 60" aria-hidden="true">
              <path d="M20 50c-10-10 10-15 0-26s6-12 3-16M68 28c-7-7 7-11 0-18" />
              <path d="M278 48c-10-10 10-15 0-26s6-12 3-16" />
            </svg>
            {BITS.map((id) => (
              <Pic key={id} store={p.store} id={rawPic(id)} class={`bit ${id}`} />
            ))}
          </>
        )}
        {[...'一鍋亂'].map((c) => (
          <b key={c} data-c={c}>
            {c}
          </b>
        ))}
      </h1>
      <div class="ticket">
        <i class="ear" aria-hidden="true" />
        <i class="ear" aria-hidden="true" />
        {p.children}
      </div>
      {p.below}
    </section>
  );
}

const EMPTY_CODE = [...'4碼房號'];
/** 房號的四個小格子；還沒打的地方用淡淡的字寫「4碼房號」 */
const Cells = ({ text }: { text: string }) => (
  <>
    {EMPTY_CODE.map((hint, i) => (
      <i key={hint} class={text[i] ? 'on' : i === text.length ? 'next' : ''}>
        {text[i] ?? hint}
      </i>
    ))}
  </>
);

export function Home({ store }: { store: Store }) {
  const [invited, setInvited] = useState(() => store.platform.invite.roomFromUrl());
  const [text, setText] = useState('');
  const { login, records } = store.platform.saves;
  const code = normalizeRoomCode(text);
  const stars = totalStars(records.value);
  const row = useTyping<HTMLFormElement>();
  // 大廳的空位和還沒拍好的朋友都用這張剪影，在首頁先拍好
  useEffect(() => store.director.want([bodyPic(SHADOW), starPic(false)], true), [store]);

  return (
    <main class="home" data-look={LOOK}>
      <div class="corner">
        <Button store={store} class="account" onClick={() => (store.sheet.value = 'login')}>
          <Pic store={store} id={starPic(true)} />
          <b>
            {stars}
            <small>/{MAX_STARS}</small>
          </b>
          <span>{login.value ?? '取個 ID 存紀錄'}</span>
        </Button>
        <MusicSwitch store={store} />
        <Button store={store} icon="sound" label="聲音" onClick={() => (store.sheet.value = 'sound')} />
      </div>
      <div class="corner low">
        <Button store={store} icon="shirt" onClick={() => (store.sheet.value = 'look')}>
          換造型
        </Button>
      </div>
      <button
        type="button"
        class="version"
        aria-label={`目前版本 ${VERSION}，看更新內容`}
        onClick={() => {
          store.audio.ui('tap');
          store.sheet.value = 'notes';
        }}
      >
        <span>v{VERSION}</span>
      </button>
      <Counter store={store} tight={invited !== null} below={<UpdateNotice store={store} />}>
        {invited && <h2>朋友找你一起煮</h2>}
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
            <Button
              store={store}
              kind="main"
              icon="door"
              disabled={store.busy.value}
              onClick={() => void store.open()}
            >
              {store.busy.value ? '開房中…' : '開房間'}
            </Button>
            <p class="or">或加入朋友的房間</p>
            <form
              class="join"
              {...row}
              onSubmit={(e) => {
                e.preventDefault();
                if (code) store.join(code, false);
              }}
            >
              <span class="cells">
                <input
                  value={text}
                  aria-label="房間代碼"
                  maxLength={8}
                  autocomplete="off"
                  autocapitalize="characters"
                  spellcheck={false}
                  enterkeyhint="go"
                  onInput={(e) => setText(e.currentTarget.value.toUpperCase())}
                />
                <Cells text={text.replace(/[\s-]/g, '')} />
              </span>
              <button type="submit" class="btn soft" disabled={!code}>
                加入
              </button>
            </form>
          </>
        )}
      </Counter>
      {store.retrying.value && (
        <p class="lost" role="status">
          連不上線，正在重試…
        </p>
      )}
    </main>
  );
}

/** 按了加入、還沒進到房間。連不上時留在這裡，網路回來自動進去 */
export function Enter({ store, session }: { store: Store; session: Session }) {
  const offline = session.error.value === 'offline';
  const shaky = session.link.value === 'reconnecting';
  return (
    <main class="home" data-look={LOOK}>
      <Counter store={store}>
        <div class="entering" role="status">
          <h2>
            進入房間 <b>{store.code.value}</b>
          </h2>
          <p class={offline ? 'bad' : ''}>
            {offline
              ? '連不上線，網路好了會自動進去'
              : shaky
                ? '連線不太穩，再試一次…'
                : '廚房門開了，馬上進去'}
          </p>
          <span class="dots" aria-hidden="true">
            <i />
            <i />
            <i />
          </span>
        </div>
        <Button store={store} back onClick={() => store.leave()}>
          回首頁
        </Button>
      </Counter>
    </main>
  );
}

/** 角色還沒載好：先放一個剪影和進度，按鈕照樣可以按。at 是大廳裡放角色的窗口 */
export function Dressing({ store, at }: { store: Store; at: Box | null }) {
  const spot = at
    ? { left: `${at.x}px`, top: `${at.y}px`, width: `${at.w}px`, height: `${at.h}px` }
    : undefined;
  return (
    <div class={at ? 'boot small' : 'boot'} style={spot}>
      <svg viewBox="0 0 100 146" aria-hidden="true">
        <path d="M24 46C4 44 7 17 28 19 34 2 66 2 72 19c21-2 24 25 4 27z" />
        <ellipse cx="50" cy="66" rx="38" ry="33" />
        <path d="M36 92h28l7 32q-21 9-42 0zM33 97q-14 8-17 21 7 6 11-1l9-10zM67 97q14 8 17 21-7 6-11-1l-9-10zM34 122h14v19H30zM52 122h14l4 19H52z" />
      </svg>
      {store.director.state.value === 'loading' ? (
        <p role="status">
          換衣服中…
          <progress value={store.director.progress.value} aria-label="載入進度" />
        </p>
      ) : (
        <p class="bad" role="alert">
          畫面沒載完
          <Button store={store} kind="main" onClick={() => void store.director.load()}>
            再試一次
          </Button>
        </p>
      )}
    </div>
  );
}
