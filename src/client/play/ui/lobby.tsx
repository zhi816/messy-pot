import { useEffect, useState } from 'preact/hooks';
import { VENUES } from '../../../shared/levels/index.ts';
import type { VenueDef } from '../../../shared/levels/types.ts';
import type { RoomState } from '../../../shared/protocol.ts';
import type { Session } from '../../contract.ts';
import { levelViews, menuOf } from '../model/hud.ts';
import type { Store } from '../store.ts';
import { Button, Dialog, Icon, Pic, Recipe, Stars } from './parts.tsx';

const minutes = (seconds: number) => {
  const m = seconds / 60;
  return `${Number.isInteger(m) ? m : m.toFixed(1)} 分鐘`;
};

/** 大廳：左邊是大家的角色，右邊選關。房主選關和開始，其他人看得到選了哪一關 */
export function Lobby({ store, session, room }: { store: Store; session: Session; room: RoomState }) {
  const me = session.me.value;
  const host = room.host === me;
  const mine = room.seats.find((s) => s.i === me);
  const picked = room.level;
  const unlocked = new Set(room.unlocked);
  const { records } = store.platform.saves;
  const [venue, setVenue] = useState<VenueDef['id']>(
    () => levelViewsAt(picked, unlocked, records.peek())?.level.venue ?? VENUES[0]!.id,
  );
  const [menu, setMenu] = useState(false);
  const [kick, setKick] = useState(false);
  const chosen = levelViewsAt(picked, unlocked, records.value);
  // 房主換到別的場地時，大家的分頁跟著過去
  useEffect(() => {
    if (chosen) setVenue(chosen.level.venue);
  }, [chosen?.level.venue]);

  const cards = levelViews(venue, unlocked, records.value);
  const others = room.seats.filter((s) => s.i !== me);
  const waiting = others.filter((s) => s.on && !s.ready).length;
  const hostName = room.seats.find((s) => s.i === room.host)?.name;

  return (
    <main class="lobby">
      <header class="corner">
        <Button store={store} icon="back" label="離開房間" back onClick={() => store.leave()} />
        <button type="button" class="btn soft code" aria-label="邀請朋友" onClick={() => void store.invite()}>
          <small>房間</small>
          {room.code}
          <Icon name="share" />
        </button>
      </header>
      <footer class="corner low">
        <Button store={store} icon="shirt" onClick={() => (store.sheet.value = 'look')}>
          換造型
        </Button>
        <Button store={store} icon="sound" label="聲音" onClick={() => (store.sheet.value = 'sound')} />
        {host && others.length > 0 && (
          <Button store={store} icon="door" label="請人離開" onClick={() => setKick(true)} />
        )}
      </footer>

      <section class="side levels">
        <nav class="tabs" aria-label="場地">
          {VENUES.map((v) => (
            <button
              type="button"
              key={v.id}
              class={v.id === venue ? 'on' : ''}
              aria-pressed={v.id === venue}
              onClick={() => {
                store.audio.ui('tap');
                setVenue(v.id);
              }}
            >
              {v.name}
            </button>
          ))}
        </nav>
        <div class="cards">
          {cards.map((c) => (
            <button
              type="button"
              key={c.level.id}
              class={`card ${c.level.id === picked ? 'on' : ''} ${c.open ? '' : 'shut'} ${c.level.venue}`}
              aria-label={`${c.level.name}，${c.open ? `${c.stars} 顆星` : '還沒解鎖'}`}
              onClick={() => {
                store.audio.ui(c.open ? 'tap' : 'nope');
                if (!c.open) return store.say(`先在「${c.need ?? '前一關'}」拿到 1 顆星`);
                if (host) session.pick(c.level.id);
                else store.say(`等${hostName ?? '房主'}選關`);
              }}
            >
              <i>{c.level.index}</i>
              <b>{c.level.name}</b>
              {c.open ? <Stars n={c.stars} /> : <Icon name="lock" />}
            </button>
          ))}
        </div>
        {chosen && (
          <div class="chosen">
            <button type="button" class="about" onClick={() => setMenu(true)}>
              <b>
                {chosen.level.name}
                <small>
                  {minutes(chosen.level.seconds)}
                  {chosen.score !== null && `・最佳 ${chosen.score} 分`}
                </small>
              </b>
              <span class="menu">
                {menuOf(chosen.level).map((id) => (
                  <Pic key={id} store={store} id={id} />
                ))}
                <span class="more">看做法</span>
              </span>
            </button>
            {host ? (
              <Button store={store} kind="main" class="go" onClick={() => session.start()}>
                開始
                {waiting > 0 && <small>還有 {waiting} 人沒準備</small>}
              </Button>
            ) : (
              <Button
                store={store}
                kind={mine?.ready ? 'soft' : 'main'}
                class="go"
                onClick={() => session.ready(!mine?.ready)}
              >
                {mine?.ready ? '準備好了' : '準備'}
                {mine?.ready && <small>等{hostName ?? '房主'}開始</small>}
              </Button>
            )}
          </div>
        )}
      </section>

      {menu && chosen && (
        <Dialog title={chosen.level.name} onClose={() => setMenu(false)} class="wide">
          <p class="line">{chosen.level.blurb}</p>
          <div class="recipes">
            {menuOf(chosen.level).map((id) => (
              <Recipe key={id} store={store} id={id} />
            ))}
          </div>
          <div class="row">
            <Button store={store} kind="main" onClick={() => setMenu(false)}>
              知道了
            </Button>
          </div>
        </Dialog>
      )}
      {kick && (
        <Dialog title="要請誰離開？" onClose={() => setKick(false)}>
          <div class="list">
            {others.map((s) => (
              <Button
                key={s.i}
                store={store}
                onClick={() => {
                  session.kick(s.i);
                  setKick(false);
                }}
              >
                {s.name}
              </Button>
            ))}
          </div>
          <div class="row">
            <Button store={store} kind="quiet" back onClick={() => setKick(false)}>
              取消
            </Button>
          </div>
        </Dialog>
      )}
    </main>
  );
}

function levelViewsAt(id: string, unlocked: ReadonlySet<string>, records: Parameters<typeof levelViews>[2]) {
  return VENUES.flatMap((v) => levelViews(v.id, unlocked, records)).find((c) => c.level.id === id);
}
