import { useEffect, useLayoutEffect, useRef, useState } from 'preact/hooks';
import { ROOM } from '../../../shared/config.ts';
import { levelsOf, VENUES } from '../../../shared/levels/index.ts';
import type { VenueDef } from '../../../shared/levels/types.ts';
import { CAST_SIZE, type Look, shuffleLook } from '../../../shared/look.ts';
import type { RoomState } from '../../../shared/protocol.ts';
import type { Session } from '../../contract.ts';
import { hardOf, type LevelView, levelViews, menuOf } from '../model/hud.ts';
import { characterOf, SHADOW, seatColor } from '../model/looks.ts';
import { bodyPic, facePic, levelPics, scenePic, signatureOf, starPic } from '../model/pictures.ts';
import { screen } from '../screen.ts';
import type { Store } from '../store.ts';
import { useShareLook } from './look.tsx';
import { Button, Dialog, Icon, Pic, Recipe } from './parts.tsx';
import { MusicSwitch } from './sound.tsx';
import { UpdateNotice } from './update.tsx';

type Seat = RoomState['seats'][number];

const minutes = (seconds: number) => {
  const m = seconds / 60;
  return `${Number.isInteger(m) ? m : m.toFixed(1)} 分鐘`;
};

/** 大廳：左邊是自己、角色和朋友，右邊往下捲選關。房主選關和開始，其他人看得到選了哪一關 */
export function Lobby({ store, session, room }: { store: Store; session: Session; room: RoomState }) {
  const me = session.me.value;
  const host = room.host === me;
  const mine = room.seats.find((s) => s.i === me);
  const { records } = store.platform.saves;
  const unlocked = new Set(room.unlocked);
  const venues = VENUES.map((venue) => ({ venue, cards: levelViews(venue.id, unlocked, records.value) }));
  const chosen = venues.flatMap((v) => v.cards).find((c) => c.level.id === room.level);
  const [menu, setMenu] = useState(false);
  const [help, setHelp] = useState<VenueDef | null>(null);
  const [kick, setKick] = useState<Seat | null>(null);
  const others = room.seats.filter((s) => s.i !== me);
  const waiting = others.filter((s) => s.on && !s.ready).length;
  const hostName = room.seats.find((s) => s.i === room.host)?.name ?? '房主';

  // 房主換到別的場地時，大家的清單跟著捲過去
  const list = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const box = list.current;
    const card = box?.querySelector<HTMLElement>('.card.on');
    if (!box || !card) return;
    const top = card.offsetTop - box.offsetTop;
    if (top < box.scrollTop || top + card.offsetHeight > box.scrollTop + box.clientHeight) {
      const sign = card.closest<HTMLElement>('.venue');
      const start = (sign?.offsetTop ?? card.offsetTop) - box.offsetTop;
      // 招牌和卡片一起看得到最好；放不下就只對準卡片
      const fits = top + card.offsetHeight - start <= box.clientHeight;
      box.scrollTop = (fits ? start : top) - 8;
    }
  }, [room.level]);

  // 選到的那關，今日菜單要用的圖趁現在先拍好
  const next = chosen?.level;
  useEffect(() => {
    if (!next) return;
    store.director.want(levelPics(next, []), true);
    store.director.prepare(next.id);
  }, [store, next]);
  // 自己還沒把這一關的店面載好，不能按開始或準備
  const shop = next ? store.director.shopState(next.id) : 'ready';
  const waitShop =
    shop === 'ready' ? null : (
      <Button
        store={store}
        kind="soft"
        class="go"
        disabled={shop === 'loading'}
        onClick={() => store.director.retryShop(next!.id)}
      >
        {shop === 'loading' ? '準備中' : '再試一次'}
        {shop === 'failed' && <small>畫面沒載完</small>}
      </Button>
    );

  const pickLevel = (c: LevelView) => {
    store.audio.ui(c.open ? 'tap' : 'nope');
    if (c.soon) return store.say(`「${c.level.name}」還在準備，即將開放`);
    if (!c.open) return store.say(`先在「${c.need ?? '前一關'}」拿到 1 顆星`);
    if (host) session.pick(c.level.id);
    else store.say(`等${hostName}選關`);
  };

  return (
    <main class="lobby">
      <section class="booth">
        <header>
          <Button store={store} icon="back" label="離開房間" back onClick={() => store.leave()} />
          <button type="button" class="btn code" aria-label="邀請朋友" onClick={() => void store.invite()}>
            <small>房號</small>
            <b>{room.code}</b>
            <span>
              <Icon name="share" />
              邀請
            </span>
          </button>
          <MusicSwitch store={store} />
          <Button store={store} icon="sound" label="聲音" onClick={() => (store.sheet.value = 'sound')} />
        </header>
        <Myself store={store} />
        <ul class="friends">
          {Array.from({ length: ROOM.maxPlayers - 1 }, (_, k) => {
            const s = others[k];
            return s ? (
              <Friend key={s.i} store={store} s={s} host={room.host} onKick={host ? setKick : undefined} />
            ) : (
              <li key={`empty${k}`}>
                <button
                  type="button"
                  class="empty"
                  aria-label="空位，邀請朋友"
                  onClick={() => void store.invite()}
                >
                  <Pic store={store} id={bodyPic(SHADOW)} />
                  <span>
                    <Icon name="plus" />
                    邀請
                  </span>
                </button>
              </li>
            );
          })}
        </ul>
      </section>

      <section class="levels">
        <UpdateNotice store={store} />
        <div class="shelf scroll" ref={list}>
          {venues.map(({ venue, cards }) => (
            <section class="venue" key={venue.id} aria-label={venue.name}>
              <header class="signboard">
                <Pic store={store} id={signatureOf(venue.id)} />
                <h2>{venue.name}</h2>
                <span class="tally">
                  <Pic store={store} id={starPic(true)} />
                  {cards.reduce((sum, c) => sum + c.stars, 0)}
                  <small>/{cards.filter((c) => !c.soon).length * 3}</small>
                </span>
                <button
                  type="button"
                  class="ask"
                  aria-label={`${venue.name}怎麼玩`}
                  onClick={() => {
                    store.audio.ui('tap');
                    setHelp(venue);
                  }}
                >
                  ?
                </button>
              </header>
              <div class="grid">
                {cards.map((c) => (
                  <Card key={c.level.id} store={store} c={c} on={c === chosen} onPick={pickLevel} />
                ))}
              </div>
            </section>
          ))}
        </div>
        {chosen && (
          <footer class="chosen">
            <button
              type="button"
              class="what"
              aria-label={`${chosen.level.name}的做法`}
              onClick={() => {
                store.audio.ui('tap');
                setMenu(true);
              }}
            >
              <Pic store={store} id={scenePic(chosen.level)} class="thumb" />
              <span>
                <b>{chosen.level.name}</b>
                <small>
                  {hardOf(chosen.level)}・{minutes(chosen.level.seconds)}
                </small>
                {chosen.score !== null && <small>最佳 {chosen.score} 分</small>}
              </span>
            </button>
            {waitShop ??
              (host ? (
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
                  {mine?.ready && <small>等{hostName}開始</small>}
                </Button>
              ))}
          </footer>
        )}
      </section>

      {menu && chosen && (
        <Dialog title={chosen.level.name} onClose={() => setMenu(false)} class="wide">
          <p class="line">{chosen.level.blurb}</p>
          <div class="recipes scroll">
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
      {help && <HowTo store={store} venue={help} onClose={() => setHelp(null)} />}
      {kick && (
        <Dialog title={`請${kick.name}離開？`} onClose={() => setKick(null)}>
          <div class="row">
            <Button store={store} kind="quiet" back onClick={() => setKick(null)}>
              取消
            </Button>
            <Button
              store={store}
              onClick={() => {
                session.kick(kick.i);
                setKick(null);
              }}
            >
              確定
            </Button>
          </div>
        </Dialog>
      )}
    </main>
  );
}

/** 自己的角色和角色架。角色是後面的 3D 畫面，這裡只留一個窗口給它 */
function Myself({ store }: { store: Store }) {
  const { identity } = store.platform;
  const { look, name } = identity.profile.value;
  const { w, h, safe, u } = screen.value;
  useShareLook(store);

  const spot = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => {
    // offset 不受「直接橫著玩」的旋轉影響
    let [x, y] = [0, 0];
    const box = spot.current;
    for (let e: HTMLElement | null = box; e && e.id !== 'app'; e = e.offsetParent as HTMLElement | null) {
      x += e.offsetLeft;
      y += e.offsetTop;
    }
    if (box) store.mirror.value = { x, y, w: box.offsetWidth, h: box.offsetHeight };
  }, [store, w, h, safe, u]);

  const at = (step: number) => ({ who: 1 + ((look.who - 1 + step + CAST_SIZE) % CAST_SIZE) });
  const be = (next: Look) => {
    store.audio.ui('tap');
    identity.update({ look: next });
  };
  return (
    <div class="me">
      <div class="mirror">
        <div class="self" ref={spot} />
        <p class="tag">
          <b>{name}</b>
          <small>你</small>
          <span>{characterOf(look).name}</span>
        </p>
        <div class="tools">
          <Button store={store} onClick={() => (store.sheet.value = 'look')} label="換造型">
            造型
          </Button>
          <Button store={store} onClick={() => identity.update({ look: shuffleLook(look) })}>
            隨機
          </Button>
        </div>
      </div>
      <section class="rack" aria-label="換角色">
        <button type="button" class="step" aria-label="上一個角色" onClick={() => be(at(-1))}>
          <Icon name="left" />
        </button>
        {[-1, 0, 1].map((step) => {
          const other = at(step);
          return (
            <button
              type="button"
              key={other.who}
              class={step === 0 ? 'face on' : 'face'}
              aria-label={characterOf(other).name}
              aria-pressed={step === 0}
              onClick={() => be(other)}
            >
              <Pic store={store} id={facePic(other)} />
            </button>
          );
        })}
        <button type="button" class="step" aria-label="下一個角色" onClick={() => be(at(1))}>
          <Icon name="right" />
        </button>
      </section>
    </div>
  );
}

/** 朋友的格子。房主點了可以請人離開 */
function Friend(p: { store: Store; s: Seat; host: number; onKick?: ((s: Seat) => void) | undefined }) {
  const { store, s, onKick } = p;
  const ready = s.on && (s.ready || s.i === p.host);
  const state = !s.on ? '斷線了' : s.i === p.host ? '房主' : s.ready ? '準備好了' : '還沒準備';
  const inside = (
    <>
      <Pic store={store} id={bodyPic(s.look)} shade={bodyPic(SHADOW)} />
      <b>{s.name}</b>
      <small>
        {ready && s.i !== p.host && <Icon name="check" />}
        {state}
      </small>
    </>
  );
  const name = `here ${ready ? 'ready' : ''} ${s.on ? '' : 'off'}`;
  return (
    <li style={{ '--seat': seatColor(s.i) }}>
      {onKick ? (
        <button
          type="button"
          class={name}
          aria-label={`${s.name}，${state}。請人離開`}
          onClick={() => {
            store.audio.ui('tap');
            onKick(s);
          }}
        >
          {inside}
        </button>
      ) : (
        <div class={name}>{inside}</div>
      )}
    </li>
  );
}

function Card(p: { store: Store; c: LevelView; on: boolean; onPick: (c: LevelView) => void }) {
  const { store, c, on, onPick } = p;
  const state = c.open ? `${c.stars} 顆星` : c.soon ? '即將開放' : '還沒解鎖';
  return (
    <button
      type="button"
      class={`card ${on ? 'on' : ''} ${c.open ? '' : 'shut'}`}
      aria-label={`${c.level.name}，${hardOf(c.level)}，${state}`}
      aria-pressed={on}
      onClick={() => onPick(c)}
    >
      <span class="column">
        {[3, 2, 1].map((n) => (
          <Pic key={n} store={store} id={starPic(c.stars >= n)} />
        ))}
      </span>
      <Pic store={store} id={scenePic(c.level)} class="thumb" />
      <span class="label">
        <b class={c.level.name.length > 5 ? 'long' : ''}>{c.level.name}</b>
        <small class={`hard h${c.level.index}`}>
          {c.open ? hardOf(c.level) : c.soon ? '即將開放' : '先過前一關'}
        </small>
      </span>
    </button>
  );
}

/** 場地招牌上的「?」：這間店怎麼做生意、有哪些菜 */
function HowTo({ store, venue, onClose }: { store: Store; venue: VenueDef; onClose: () => void }) {
  const levels = levelsOf(venue.id);
  const table = levels.some((l) => l.service === 'table');
  const counter = levels.some((l) => l.service === 'counter');
  const dishes = [...new Set(levels.flatMap(menuOf))];
  return (
    <Dialog title={venue.name} onClose={onClose} shut={store} class="wide">
      <ul class="ways">
        {counter && <li>窗口的客人：看他頭上的單，做好端到出餐口。</li>}
        {table && <li>坐著的客人：走過去點餐，做好端到桌上，吃完把盤子收去洗。</li>}
        <li>吃完有時會指名一個人收錢，只有那個人能收，拖太久錢會變少。</li>
      </ul>
      <div class="recipes scroll">
        {dishes.map((id) => (
          <Recipe key={id} store={store} id={id} />
        ))}
      </div>
    </Dialog>
  );
}
