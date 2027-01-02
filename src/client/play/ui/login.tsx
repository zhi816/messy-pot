import { useRef, useState } from 'preact/hooks';
import { LOGIN, parseLogin } from '../../../shared/login.ts';
import type { SignInAnswer, SignInResult } from '../../contract.ts';
import { totalStars } from '../model/hud.ts';
import type { Store } from '../store.ts';
import { Button, Dialog, Star, useTyping } from './parts.tsx';

const TROUBLE = {
  invalid: `用 ${LOGIN.min} 到 ${LOGIN.max} 個字，只用中文、英文、數字，不要有空格`,
  'rate-limit': '試太多次了，等一下再試',
  offline: '連不上線，檢查網路再試一次',
} as const;

/** 只有一格 ID，沒有密碼。建立新的、或換成別人用過的之前都先問一句，免得打錯字 */
export function Login({ store }: { store: Store }) {
  const { saves } = store.platform;
  const close = () => {
    store.sheet.value = null;
  };
  const [text, setText] = useState('');
  const [ask, setAsk] = useState<Extract<SignInResult, object> | null>(null);
  const [trouble, setTrouble] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  /** 注音、拼音選字時按的 Enter 是選字，不是送出 */
  const composing = useRef(false);
  const id = parseLogin(text);
  const row = useTyping<HTMLFormElement>();

  const go = async (answer?: SignInAnswer) => {
    if (!id || busy) return;
    setBusy(true);
    setTrouble(null);
    const r = await saves.signIn(id, answer);
    setBusy(false);
    if (typeof r === 'object') return setAsk(r);
    setAsk(null);
    if (r !== 'ok') return setTrouble(TROUBLE[r]);
    store.say(`好了，${saves.login.value ?? id} 的紀錄會一直留著`);
    close();
  };

  if (saves.login.value) {
    return (
      <Dialog title={saves.login.value} onClose={close}>
        <p class="line">
          <Star on /> 一共 {totalStars(saves.records.value)} 顆星。換手機時輸入同一個 ID 就接得上。
        </p>
        <div class="row">
          <Button store={store} kind="quiet" onClick={() => saves.signOut()}>
            換別的 ID
          </Button>
          <Button store={store} kind="main" onClick={close}>
            好
          </Button>
        </div>
      </Dialog>
    );
  }
  if (ask) {
    return (
      <Dialog title={ask.ask === 'new' ? '還沒有人用過，要建立新的嗎？' : '這是你嗎？'}>
        <p class="who">
          {ask.ask === 'mine' ? ask.login : id}
          {ask.ask === 'mine' && (
            <span>
              <Star on />
              {ask.stars}
            </span>
          )}
        </p>
        <div class="row">
          <Button store={store} kind="soft" back disabled={busy} onClick={() => setAsk(null)}>
            {ask.ask === 'new' ? '我打錯了' : '不是我'}
          </Button>
          <Button store={store} kind="main" disabled={busy} onClick={() => void go(ask.ask)}>
            {ask.ask === 'new' ? '建立' : '是我'}
          </Button>
        </div>
      </Dialog>
    );
  }
  return (
    <Dialog title="你的 ID" onClose={close}>
      <form
        {...row}
        onSubmit={(e) => {
          e.preventDefault();
          if (!composing.current) void go();
        }}
      >
        <input
          value={text}
          placeholder="取一個，或輸入用過的"
          aria-label="ID"
          maxLength={LOGIN.max * 2}
          autocomplete="username"
          autocapitalize="off"
          spellcheck={false}
          enterkeyhint="go"
          onCompositionStart={() => {
            composing.current = true;
          }}
          onCompositionEnd={() => {
            composing.current = false;
          }}
          onInput={(e) => {
            setText(e.currentTarget.value);
            setTrouble(null);
          }}
        />
        <p class={trouble ? 'line bad' : 'line'}>
          {trouble ?? '不用密碼。換手機時輸入同一個 ID，星星就會回來。'}
        </p>
        <div class="row">
          <Button store={store} kind="quiet" back onClick={close}>
            先不要
          </Button>
          <button type="submit" class="btn main" disabled={!id || busy}>
            {busy ? '查看中…' : '確定'}
          </button>
        </div>
      </form>
    </Dialog>
  );
}
