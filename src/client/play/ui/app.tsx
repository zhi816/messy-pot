import { useEffect, useRef } from 'preact/hooks';
import { screen, toGame, turnScreen } from '../screen.ts';
import type { Store } from '../store.ts';
import { Home } from './home.tsx';
import { Count, Menu, Tip } from './intro.tsx';
import { Hud, Waiting } from './kitchen.tsx';
import { Lobby } from './lobby.tsx';
import { Login } from './login.tsx';
import { LookEditor } from './look.tsx';
import { Button, Toast } from './parts.tsx';
import { Result } from './result.tsx';
import { Sound } from './sound.tsx';

/** 手指移動超過這個距離就是拖曳，不算點擊 */
const SLOP = 14;

/** 蓋在 3D 畫面上、接收點擊與撥動的透明層 */
function Touch({ store }: { store: Store }) {
  const from = useRef<{ id: number; x: number; y: number; moved: boolean } | null>(null);
  return (
    <div
      class="touch"
      onPointerDown={(e) => {
        if (!e.isPrimary) return;
        const p = toGame(e.clientX, e.clientY);
        from.current = { id: e.pointerId, ...p, moved: false };
      }}
      onPointerMove={(e) => {
        const f = from.current;
        if (!f || f.id !== e.pointerId) return;
        const p = toGame(e.clientX, e.clientY);
        if (Math.hypot(p.x - f.x, p.y - f.y) > SLOP) f.moved = true;
        if (f.moved) {
          store.director.turn((p.x - f.x) * 0.012);
          f.x = p.x;
          f.y = p.y;
        }
      }}
      onPointerUp={(e) => {
        const f = from.current;
        from.current = null;
        if (!f || f.id !== e.pointerId || f.moved) return;
        // 按下的位置比放開準：手指離開時常會滑一點
        store.director.tap(f);
      }}
      onPointerCancel={() => {
        from.current = null;
      }}
    />
  );
}

function RotateHint({ store }: { store: Store }) {
  return (
    <div class="rotate">
      <div class="phone" aria-hidden="true" />
      <h2>把手機轉成橫的</h2>
      <p>手機鎖定直向的話，按下面這個再橫著拿</p>
      <Button store={store} kind="main" onClick={turnScreen}>
        直接橫著玩
      </Button>
    </div>
  );
}

function Page({ store }: { store: Store }) {
  const session = store.session.value;
  const room = session?.room.value;
  const sheet = store.sheet.value;
  if (sheet === 'look') return <LookEditor store={store} />;
  if (!session) return <Home store={store} />;
  if (!room || session.me.value < 0) {
    return (
      <main class="wait">
        <p>
          {session.error.value === 'offline'
            ? '連不上線，網路好了會自動進去'
            : session.link.value === 'reconnecting'
              ? '連線不太穩，再試一次…'
              : `進入房間 ${store.code.value}…`}
        </p>
        <Button store={store} back onClick={() => store.leave()}>
          回首頁
        </Button>
      </main>
    );
  }
  if (room.phase === 'lobby') return <Lobby store={store} session={session} room={room} />;
  if (room.phase === 'result' && room.result) return <Result store={store} session={session} room={room} />;
  const mine = room.seats.find((s) => s.i === session.me.value);
  if (mine?.wait) return <Waiting store={store} session={session} room={room} />;
  if (!store.kitchen.value) return <Tip store={store} room={room} />;
  if (room.phase === 'loading') return <Menu store={store} session={session} room={room} />;
  // 倒數時就把遊戲中的資訊擺好，開工那一刻畫面不會跳
  return (
    <>
      <Hud store={store} session={session} room={room} />
      <Count store={store} session={session} room={room} />
    </>
  );
}

export function App({ store }: { store: Store }) {
  const { w, h, safe, u, portrait, turned } = screen.value;
  const model = store.director.state.value;
  const room = store.session.value?.room.value;
  const playing = room?.phase === 'playing';
  // 關卡開始後由提示卡顯示載入進度
  const inLevel = playing || room?.phase === 'loading' || room?.phase === 'countdown';
  // 遊戲中的資訊自己會寫「重新連線中」
  const hud = store.kitchen.value && (playing || room?.phase === 'countdown');
  const lost = room && !hud && store.session.value?.link.value === 'reconnecting';

  // 直著拿時單人就先暫停；多人時角色停在原地，朋友照玩（UI_LAYOUT §6）
  const upright = portrait && !turned;
  // 只在時間會走的時候停：已經停著的（自己按的、大家都不在），轉回來也不會被我們取消
  const running = playing && (!room.pause || room.pause.resumeAt !== undefined);
  const held = useRef(false);
  useEffect(() => {
    const s = store.session.peek();
    if (upright && running) {
      const alone = (s?.room.peek()?.seats.filter((x) => x.on && !x.wait).length ?? 0) <= 1;
      if (!alone) return;
      held.current = true;
      s?.pause(true);
    } else if (!upright || !playing) {
      if (held.current && playing) s?.pause(false);
      held.current = false;
    }
  }, [store, upright, playing, running]);

  useEffect(() => {
    // 1rem = 10px × 放大倍率，所有尺寸都跟著走
    document.documentElement.style.fontSize = `${10 * u}px`;
    store.director.fit();
  }, [store, u, w, h]);

  const edge = `${safe.top}px ${safe.right}px ${safe.bottom}px ${safe.left}px`;
  return (
    <>
      <Touch store={store} />
      <div
        class="ui"
        style={{
          padding: edge,
          '--low': `${safe.bottom}px`,
          '--l': `${safe.left}px`,
          '--r': `${safe.right}px`,
        }}
      >
        {!upright && <Page store={store} />}
        {store.sheet.value === 'login' && <Login store={store} />}
        {store.sheet.value === 'sound' && <Sound store={store} />}
        {model !== 'ready' && !inLevel && (
          <div class="boot">
            {model === 'loading' ? (
              <p>熱鍋中…</p>
            ) : (
              <>
                <p>畫面沒載完，檢查網路再試一次</p>
                <Button store={store} kind="main" onClick={() => void store.director.load()}>
                  再試一次
                </Button>
              </>
            )}
          </div>
        )}
        {lost && (
          <p class="lost" role="status">
            連線斷了，正在重新連線…
          </p>
        )}
        <Toast store={store} />
      </div>
      {upright && <RotateHint store={store} />}
    </>
  );
}
