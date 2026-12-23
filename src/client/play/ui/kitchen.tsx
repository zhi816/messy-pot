import { useState } from 'preact/hooks';
import { levelById } from '../../../shared/levels/index.ts';
import type { LevelDef } from '../../../shared/levels/types.ts';
import type { RoomState } from '../../../shared/protocol.ts';
import type { ChefWire } from '../../../shared/sim/types.ts';
import type { Session } from '../../contract.ts';
import {
  boardView,
  callView,
  clock,
  coachLine,
  EMOTES,
  itemName,
  menuOf,
  type OrderView,
  orderViews,
} from '../model/hud.ts';
import { COIN, facePic, heldPic, starPic } from '../model/pictures.ts';
import type { Store } from '../store.ts';
import { Button, Dialog, Icon, Pic, Recipe, useBeat } from './parts.tsx';
import { BottomSlot, RecipeBar } from './recipe-bar.tsx';
import { SoundRows } from './sound.tsx';

type Props = { store: Store; session: Session; room: RoomState };

/** 開場：載入時看菜單，倒數時看數字 */
export function Intro({ store, session, room }: Props) {
  useBeat(100);
  const level = levelById(room.level);
  if (!level) return null;
  const left = room.startAt === undefined ? null : Math.ceil((room.startAt - session.serverNow()) / 1000);
  const slow = room.seats.filter((s) => s.on && !s.loaded).map((s) => s.name);
  const table = level.service === 'table';
  return (
    <div class="intro">
      <div class="dialog wide">
        <h2>
          {level.id}　{level.name}
        </h2>
        <p class="line">{level.blurb}</p>
        <div class="recipes">
          {menuOf(level).map((id) => (
            <Recipe key={id} store={store} id={id} />
          ))}
        </div>
        <p class="line hint">
          {table
            ? '走到客人桌邊點餐，煮好端過去，吃完記得收盤子。'
            : '照客人的單做，步驟看下面的做法欄，做好點出餐口送出去。'}
        </p>
        <div class="count" role="status">
          {left === null
            ? slow.length > 0
              ? `等 ${slow.join('、')}`
              : '準備中…'
            : left > 0
              ? left
              : '開始！'}
        </div>
      </div>
    </div>
  );
}

/** 開局後才進來：先看朋友玩，等下一關再上場 */
export function Waiting({ store, room }: Props) {
  return (
    <div class="intro">
      <Dialog title="這一關已經開始了">
        <p class="line">你來得晚了一點，先等這關結束。下一關或回到大廳就可以一起玩。</p>
        <p class="line hint">{room.crew} 人局進行中，人數和星星門檻不會因為你加入而改變。</p>
        <div class="row">
          <Button store={store} kind="main" onClick={() => store.leave()}>
            離開房間
          </Button>
        </div>
      </Dialog>
    </div>
  );
}

const SIGNAL = { good: '網路順暢', ok: '網路有點慢', bad: '網路不穩' } as const;

/** 連線燈號：格數和顏色一起變。自己覺得卡的時候，看得出是不是網路 */
function Signal({ session }: { session: Session }) {
  const { level } = session.quality.value;
  return (
    <span class={`signal ${level}`} role="img" aria-label={SIGNAL[level]}>
      <i />
      <i />
      <i />
    </span>
  );
}

/** 只給看的，不接點擊：它蓋在上排的工作站上，擋住就點不到砧板了 */
function Order({ store, order }: { store: Store; order: OrderView }) {
  return (
    <div
      role="img"
      class={`order ${order.mood} ${order.left < 0.2 ? 'late' : ''}`}
      aria-label={order.dishes.map((d) => d.name).join('、')}
    >
      <span class="dishes">
        {order.dishes.map((d, i) => (
          <span class={d.done ? 'dish done' : 'dish'} key={`${d.id}${i}`}>
            <Pic store={store} id={d.id} />
          </span>
        ))}
      </span>
      <span class="bar">
        <i style={{ transform: `scaleX(${order.left})` }} />
      </span>
      {order.hurry && <em>急</em>}
    </div>
  );
}

/** 遊戲中的資訊與按鈕。數字一直在變，所以每 0.1 秒重畫；3D 畫面不走這裡 */
export function Hud({ store, session, room }: Props) {
  useBeat(100);
  const [open, setOpen] = useState<'emote' | 'menu' | null>(null);
  const [dish, setDish] = useState<string | null>(null);
  const level = levelById(room.level) as LevelDef;
  const me = session.me.value;
  const tick = session.tick();
  const { entities } = session;
  const board = boardView(entities, tick, level);
  const orders = orderViews(entities, tick);
  const call = callView(entities, tick);
  const chef = entities.get(`c${me}`) as unknown as ChefWire | undefined;
  const held = chef?.h;
  const mine = call !== null && (call.seat === me || call.seat === null);
  const coach = coachLine(entities, level, me);
  const link = session.link.value;
  const menu = menuOf(level);
  const look = room.seats.find((s) => s.i === me)?.look;

  return (
    <div class="hud">
      {board && (
        <div class="score">
          <Pic store={store} id={COIN} />
          <b>{board.score}</b>
          <span
            class="track"
            role="img"
            aria-label={board.next === null ? '三顆星都拿到了' : `下一顆星 ${board.next} 分`}
          >
            <i style={{ width: `${board.fill * 100}%` }} />
            {[1, 2, 3].map((n) => (
              <span key={n} style={{ left: `${(n / 3) * 100}%` }}>
                <Pic store={store} id={starPic(board.stars >= n)} />
              </span>
            ))}
          </span>
        </div>
      )}
      <div class="clock">
        <Signal session={session} />
        {board && (
          <b class={board.rush ? 'time rush' : 'time'}>
            {board.seconds === null ? '--:--' : clock(board.seconds)}
          </b>
        )}
      </div>
      <Button store={store} icon="pause" label="暫停" class="pause" onClick={() => session.pause(true)} />

      <div class="hands">
        {held && (
          <Button
            store={store}
            class="round hand"
            label={`放下${itemName(held)}`}
            onClick={() => session.drop()}
          >
            <Pic store={store} id={heldPic(held, level)} />
            <small>放下</small>
          </Button>
        )}
        <Button
          store={store}
          class="round hand face"
          label="喊話"
          onClick={() => setOpen(open === 'emote' ? null : 'emote')}
        >
          {look && <Pic store={store} id={facePic(look)} />}
          <small>喊話</small>
        </Button>
      </div>
      {open === 'emote' && (
        <div class="emotes">
          {EMOTES.map((e, id) => (
            <button
              type="button"
              key={e.text}
              onClick={() => {
                session.emote(id);
                setOpen(null);
              }}
            >
              <span aria-hidden="true">{e.icon}</span>
              {e.text}
            </button>
          ))}
        </div>
      )}

      <div class="news">
        {link === 'reconnecting' && <p class="bad">重新連線中，朋友會先繼續玩…</p>}
        {call && mine && (
          <p class="call">
            {call.seat === null ? '客人等著結帳，誰都可以去收' : '客人叫你去結帳！'}
            <span class="bar">
              <i style={{ transform: `scaleX(${call.left})` }} />
            </span>
          </p>
        )}
        {board?.half && level.change && (
          <p>
            {board.half} 秒後：{level.change.text}
          </p>
        )}
        {board?.easy && <p>有人斷線，客人先變少，分數線也降低了</p>}
        {coach && <p class="coach">{coach}</p>}
      </div>

      {level.service === 'counter' && (
        <div class="tickets">
          {orders.map((o) => (
            <Order key={o.key} store={store} order={o} />
          ))}
        </div>
      )}
      <BottomSlot>
        <RecipeBar
          store={store}
          dishes={menu}
          current={dish}
          onPick={(id) => {
            setDish(id);
            setOpen(null);
          }}
        />
      </BottomSlot>

      {(dish || open === 'menu') && (
        <Dialog
          title={dish ? '怎麼做' : '菜單'}
          shut={store}
          class="wide"
          onClose={() => {
            setDish(null);
            setOpen(null);
          }}
        >
          <div class="recipes">
            {(dish ? [dish] : menu).map((id) => (
              <Recipe key={id} store={store} id={id} />
            ))}
          </div>
        </Dialog>
      )}
      {room.pause && <Paused store={store} session={session} room={room} />}
    </div>
  );
}

function Paused({ store, session, room }: Props) {
  const [sure, setSure] = useState<'quit' | 'leave' | null>(null);
  const pause = room.pause!;
  const who = pause.seats.map((i) => room.seats.find((s) => s.i === i)?.name ?? '朋友').join('、');
  const host = room.host === session.me.value;
  if (pause.resumeAt !== undefined) {
    const left = Math.max(1, Math.ceil((pause.resumeAt - session.serverNow()) / 1000));
    return (
      <div class="veil thin">
        <div class="count big" role="status">
          {left}
        </div>
      </div>
    );
  }
  if (sure) {
    return (
      <Dialog title={sure === 'quit' ? '結束這一關，回去選關？' : '離開房間？'}>
        <p class="line">
          {sure === 'quit'
            ? '這一關不會留下紀錄，大家一起回到選關畫面。'
            : '朋友可以繼續玩，用同一個連結還能再進來。'}
        </p>
        <div class="row">
          <Button store={store} back onClick={() => setSure(null)}>
            繼續玩
          </Button>
          <Button
            store={store}
            kind="main"
            onClick={() => (sure === 'quit' ? session.quitLevel() : store.leave())}
          >
            {sure === 'quit' ? '回選關' : '離開'}
          </Button>
        </div>
      </Dialog>
    );
  }
  return (
    <Dialog title={pause.why === 'wait' ? `等 ${who} 回來` : '暫停中'}>
      {pause.why === 'user' && <p class="line">{who} 按了暫停</p>}
      <SoundRows store={store} />
      <div class="row">
        <Button store={store} kind="quiet" onClick={() => setSure('leave')}>
          <Icon name="door" />
          離開房間
        </Button>
        {host && (
          <Button store={store} onClick={() => setSure('quit')}>
            回選關
          </Button>
        )}
        {pause.why === 'wait' ? (
          <Button store={store} kind="main" onClick={() => session.skipWait()}>
            先不等
          </Button>
        ) : (
          <Button store={store} kind="main" onClick={() => session.pause(false)}>
            繼續
          </Button>
        )}
      </div>
    </Dialog>
  );
}
