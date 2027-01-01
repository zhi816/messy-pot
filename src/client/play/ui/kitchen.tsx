import { Fragment } from 'preact';
import { useRef, useState } from 'preact/hooks';
import { levelById } from '../../../shared/levels/index.ts';
import type { LevelDef } from '../../../shared/levels/types.ts';
import type { RoomState } from '../../../shared/protocol.ts';
import type { ChefWire } from '../../../shared/sim/types.ts';
import type { Session } from '../../contract.ts';
import type { Box } from '../model/bubbles.ts';
import { coachParts, coachSlot } from '../model/coach.ts';
import { coachSeen } from '../model/hints.ts';
import { holdShape } from '../model/hold.ts';
import {
  bellView,
  boardView,
  callView,
  clock,
  coachLine,
  EMOTES,
  itemName,
  menuOf,
  showsCoach,
} from '../model/hud.ts';
import { COIN, facePic, heldPic, starPic } from '../model/pictures.ts';
import { guestsBelow } from '../model/seats.ts';
import type { Insets } from '../model/view.ts';
import { screen } from '../screen.ts';
import type { Store } from '../store.ts';
import { Shout } from './intro.tsx';
import { Button, Dialog, Icon, Pic, Recipe, useBeat } from './parts.tsx';
import { BottomSlot, RecipeBar } from './recipe-bar.tsx';
import { SoundRows } from './sound.tsx';

type Props = { store: Store; session: Session; room: RoomState };

/** 畫面座標 → 安全區裡面的 .hud 座標 */
const inHud = (b: Box, safe: Insets): Box => ({ ...b, x: b.x - safe.left, y: b.y - safe.top });

/** 點底欄的菜：大一點的做法 */
function Recipes(p: { store: Store; dishes: readonly string[]; onClose: () => void }) {
  return (
    <Dialog title={p.dishes.length === 1 ? '怎麼做' : '菜單'} shut={p.store} class="wide" onClose={p.onClose}>
      <div class="recipes">
        {p.dishes.map((id) => (
          <Recipe key={id} store={p.store} id={id} />
        ))}
      </div>
    </Dialog>
  );
}

/** 開局後才進來：先看朋友煮，下一關再上場 */
export function Waiting({ store, session, room }: Props) {
  useBeat(250);
  const level = levelById(room.level) as LevelDef;
  const [dish, setDish] = useState<string | null>(null);
  const seconds = boardView(session.entities, session.tick(), level)?.seconds ?? null;
  const soon = room.phase !== 'playing';
  const headline = soon
    ? '朋友正要開始這一關'
    : room.pause
      ? '朋友按了暫停'
      : seconds === null
        ? '朋友還在煮這一關'
        : `這一關還有 ${clock(seconds)}`;
  return (
    <div class="hud">
      <Button store={store} icon="back" label="離開房間" class="exit" back onClick={() => store.leave()} />
      <p class="meanwhile">
        <b>{headline}</b>
        <small>
          {session.link.value === 'reconnecting' ? '連線斷了，正在重新連線…' : '先看他們煮，下一關一起玩'}
        </small>
      </p>
      <BottomSlot>
        <RecipeBar store={store} dishes={menuOf(level)} current={dish} onPick={setDish} />
      </BottomSlot>
      {dish && <Recipes store={store} dishes={[dish]} onClose={() => setDish(null)} />}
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

/**
 * 教學提示：放在這一關找好的空位，說完幾秒就淡掉，換下一步或卡住了才再出現。不擋點擊；
 * 「點樓梯去2F」這種換樓層提示例外，按它就上下樓（問題 84）
 */
function Coach({ text, box, onTap }: { text: string | null; box: Box; onTap?: () => void }) {
  const said = useRef({ text, at: performance.now() });
  if (said.current.text !== text) said.current = { text, at: performance.now() };
  const on = text !== null && coachSeen((performance.now() - said.current.at) / 1000);
  // 淡掉的時候還要看得到剛才那一句
  const last = useRef('');
  if (text) last.current = text;
  const style = { left: `${box.x}px`, top: `${box.y}px`, width: `${box.w}px`, height: `${box.h}px` };
  const words = (
    <span>
      {coachParts(last.current).map((clause) => (
        <i key={clause.join('')}>
          {clause.map((part, i) => (
            <Fragment key={`${i}${part}`}>
              {i > 0 && <wbr />}
              {part}
            </Fragment>
          ))}
        </i>
      ))}
    </span>
  );
  if (onTap)
    return (
      <button type="button" class={on ? 'coach tap' : 'coach tap off'} style={style} onClick={onTap}>
        {words}
      </button>
    );
  return (
    <p class={on ? 'coach' : 'coach off'} style={style} role="status">
      {words}
    </p>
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
  const bell = bellView(entities, tick);
  const call = callView(entities, tick);
  const chef = entities.get(`c${me}`) as unknown as ChefWire | undefined;
  const held = chef?.h;
  // 新玩法的步驟比開局的換區提示優先（問題 83）
  const coach = store.director.lesson()?.text ?? coachLine(entities, level, me);
  const link = session.link.value;
  const menu = menuOf(level);
  const look = room.seats.find((s) => s.i === me)?.look;
  const { w, h, u, safe } = screen.value;

  // 上下兩區的關卡，食譜欄上面那一排留給邊緣提示
  const [one, two] = level.screens ?? [];
  const stacked = one && two && one[1] !== two[1];

  return (
    <div class={`hud${stacked ? ' stacked' : ''}${guestsBelow(level) ? ' below' : ''}`}>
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
        {board && <b class={board.rush ? 'time rush' : 'time'}>{clock(board.seconds)}</b>}
      </div>
      <Button store={store} icon="pause" label="暫停" class="pause" onClick={() => session.pause(true)} />
      {bell && (
        <div
          class={`bell-bar${bell.active ? ' on' : ''}${bell.urgent ? ' urgent' : ''}${bell.ringing ? ' ring' : ''}`}
          role="status"
          aria-live="polite"
        >
          {bell.ringing ? (
            <>
              <b class="bell-title">打鐘了！</b>
              <small>
                拿到 {bell.got}／流失 {bell.lost}
              </small>
            </>
          ) : bell.active ? (
            <>
              <div class="bell-row">
                <b class="bell-title">上課鐘 {clock(bell.seconds)}</b>
                <span class="bell-track">
                  <i style={{ width: `${Math.round((1 - bell.progress) * 100)}%` }} />
                </span>
              </div>
              <small>
                學生 {bell.students} · 攤位 {bell.stall}/{bell.cap}
              </small>
            </>
          ) : (
            <>
              <b class="bell-title">
                {bell.seconds > 0 && bell.wave < (level.bell?.atSec.length ?? 0)
                  ? `上課鐘 ${clock(bell.seconds)} 後`
                  : '上課鐘已打完'}
              </b>
              <small>
                攤位 {bell.stall}/{bell.cap} · 備餐 {bell.prep}
              </small>
            </>
          )}
        </div>
      )}

      {held && (
        <Button
          store={store}
          class={`holding ${holdShape(level, w, h, u, safe)}`}
          label={`放下${itemName(held)}`}
          onClick={() => session.drop()}
        >
          <Pic store={store} id={heldPic(held, level)} />
          <span>
            <b class={held.t === 'plate' && held.n ? 'stack' : undefined}>{itemName(held)}</b>
            <small>放下</small>
          </span>
        </Button>
      )}
      <div class="hands">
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

      {/* 畫面上的提示畫在畫布上（overlay.ts），這裡唸給螢幕報讀聽 */}
      <p class="spoken" role="status">
        {call?.seat === me ? '客人叫你收錢' : call?.seat === null ? '客人等著結帳，誰都可以收' : ''}
      </p>
      {showsCoach(level) && (
        <Coach
          text={coach}
          box={inHud(coachSlot(level, w, h, u, safe), safe)}
          onTap={coach?.startsWith('點樓梯') ? () => store.director.crossOver() : undefined}
        />
      )}
      <div class="news">
        {link === 'reconnecting' && <p class="bad">重新連線中，朋友會先繼續玩…</p>}
        {board?.half && level.change && (
          <p>
            {board.half} 秒後：{level.change.text}
          </p>
        )}
        {board?.easy && <p>有人斷線，客人先變少，分數線也降低了</p>}
      </div>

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
        <Recipes
          store={store}
          dishes={dish ? [dish] : menu}
          onClose={() => {
            setDish(null);
            setOpen(null);
          }}
        />
      )}
      {room.pause && <Paused store={store} session={session} room={room} />}
    </div>
  );
}

function Paused({ store, session, room }: Props) {
  const [sure, setSure] = useState<'quit' | 'leave' | null>(null);
  const pause = room.pause!;
  const who = pause.seats.map((i) => room.seats.find((s) => s.i === i)?.name ?? '朋友').join('、');
  if (pause.resumeAt !== undefined) {
    const left = Math.max(1, Math.ceil((pause.resumeAt - session.serverNow()) / 1000));
    return (
      <div class="veil thin">
        <Shout text={String(left)} />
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
        {/* 暫停時場上每個人都看得到（問題 64）；還沒進場的人看的是等待畫面，沒有這顆 */}
        <Button store={store} onClick={() => setSure('quit')}>
          回選關
        </Button>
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
