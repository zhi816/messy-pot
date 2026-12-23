import { useEffect, useState } from 'preact/hooks';
import { levelById, VENUES } from '../../../shared/levels/index.ts';
import type { LevelDef } from '../../../shared/levels/types.ts';
import type { RoomState } from '../../../shared/protocol.ts';
import { recipeOf } from '../../../shared/recipes.ts';
import type { Session } from '../../contract.ts';
import { howTo, marksOf, menuOf, partSteps, tipsFor, wareName } from '../model/hud.ts';
import { facePic, rawPic, scenePic, starPic, toolPic } from '../model/pictures.ts';
import type { Store } from '../store.ts';
import { Button, Icon, Pic, useBeat } from './parts.tsx';

/** 按下開始到動手之間：提示卡（還在載入）→ 今日菜單 → 3、2、1 → 開工 */

type Props = { store: Store; session: Session; room: RoomState };

/** 載這麼久就多說一句 */
const SLOW_MS = 6000;
/** 「開工！」留在畫面上多久（tick，一秒 20 個） */
const OPENING_TICKS = 18;

const Place = ({ level }: { level: LevelDef }) => (
  <span class="place">
    <small>
      {VENUES.find((v) => v.id === level.venue)?.name}　第 {level.index} 關
    </small>
    <b>{level.name}</b>
  </span>
);

/** 模型或地圖還沒到：關卡縮圖、一句玩法、進度。載不下來時在這裡重試 */
export function Tip({ store, room, wait }: Omit<Props, 'session'> & { wait: boolean }) {
  const [since] = useState(() => performance.now());
  useBeat(500);
  const level = levelById(room.level);
  const [pick] = useState(Math.random);
  if (!level) return null;
  const tips = tipsFor(level);
  const failed = store.director.state.value === 'failed';
  const done = store.director.progress.value;
  return (
    <main class="tip">
      <Button store={store} icon="back" label="離開房間" back onClick={() => store.leave()} />
      <div class="card-tip">
        <Pic store={store} id={scenePic(level)} class="thumb" />
        <div>
          <Place level={level} />
          <p>{tips[Math.floor(pick * tips.length)]}</p>
          {failed ? (
            <div class="row">
              <span class="bad">畫面沒載完，檢查網路再試一次</span>
              <Button store={store} kind="main" onClick={() => void store.director.load()}>
                再試一次
              </Button>
            </div>
          ) : (
            <>
              <progress value={done} aria-label="載入進度" />
              <small role="status">
                {wait
                  ? '朋友已經開始了，先看他們煮，下一關一起玩'
                  : room.phase === 'loading'
                    ? '準備廚房中…'
                    : '大家開工了，你的廚房馬上就好'}
                {performance.now() - since > SLOW_MS && '第一次會久一點，下次就快了'}
              </small>
            </>
          )}
        </div>
      </div>
    </main>
  );
}

/** 每道菜掛一塊牌子：成品、名字、食材和廚具 */
function Plate({ store, id }: { store: Store; id: string }) {
  const { name, batch } = recipeOf(id);
  const parts = partSteps(id);
  const ware = wareName(id);
  const how = parts.map((p) => p.name + p.steps.join('')).join('、');
  return (
    <li>
      <Pic store={store} id={id} class="dish" />
      <b>
        {name}
        {batch > 1 && <small>一次 {batch} 份</small>}
      </b>
      <span class="steps" role="img" aria-label={`${how}${ware ? `，裝${ware}` : ''}`}>
        {parts.map((p, i) => (
          <span class="prep" key={`${p.item}${i}`}>
            <Pic store={store} id={rawPic(p.item)} />
            {p.steps.map((s) => (
              <Pic store={store} key={s} id={toolPic(s)} />
            ))}
          </span>
        ))}
      </span>
    </li>
  );
}

/** 今日菜單，蓋在廚房上。看完（或時間到）才跟伺服器說準備好了 */
export function Menu({ store, session, room }: Props) {
  useBeat(250);
  const [read, setRead] = useState(false);
  const level = levelById(room.level);
  if (!level) return null;
  const dishes = menuOf(level);
  const marks = marksOf(session.entities);
  const here = room.seats.filter((s) => !s.wait);
  const mine = here.find((s) => s.i === session.me.value);
  const done = read || mine?.loaded;
  const slow = here.filter((s) => s.on && !s.loaded && s.i !== mine?.i).map((s) => s.name);
  const auto = store.readLeft();
  const limit = store.loadLeft();
  return (
    <main class="today">
      <div class={`hanger n${dishes.length}`}>
        <header class="signboard">
          <Pic store={store} id={scenePic(level)} class="thumb" />
          <Place level={level} />
          <h1>今日菜單</h1>
          {marks && (
            <span
              class="targets"
              role="img"
              aria-label={marks.map((m, k) => `${k + 1} 顆星 ${m} 分`).join('，')}
            >
              {marks.map((m, k) => (
                <span key={k}>
                  <span>
                    {Array.from({ length: k + 1 }, (_, i) => (
                      <Pic key={i} store={store} id={starPic(true)} />
                    ))}
                  </span>
                  {m}
                </span>
              ))}
            </span>
          )}
        </header>
        <ul>
          {dishes.map((id) => (
            <Plate key={id} store={store} id={id} />
          ))}
        </ul>
      </div>
      <footer>
        <Button store={store} icon="back" label="離開房間" kind="quiet" back onClick={() => store.leave()} />
        <p>{howTo(level).map((t, i) => (i % 2 ? <b key={t}>{t}</b> : t))}</p>
        <ul class="crew">
          {here.map((s) => {
            const ok = s.i === mine?.i ? done : s.loaded;
            return (
              <li key={s.i} class={s.on ? (ok ? 'ok' : '') : 'off'}>
                <Pic store={store} id={facePic(s.look)} />
                {s.on && ok && <Icon name="check" />}
                <span class="spoken">
                  {s.name}
                  {s.on ? (ok ? '好了' : '還沒好') : '斷線了'}
                </span>
              </li>
            );
          })}
        </ul>
        {done ? (
          <p class="hold" role="status">
            <b>{slow.length > 0 ? `等${slow.length > 1 ? `${slow.length} 位朋友` : slow[0]}` : '準備開工'}</b>
            {slow.length > 0 && limit !== null && <small>最多再等 {limit} 秒</small>}
          </p>
        ) : (
          <Button
            store={store}
            kind="main"
            class="seen"
            onClick={() => {
              setRead(true);
              session.loaded();
            }}
          >
            看好了
            {auto !== null && <small>{auto} 秒後自動開始</small>}
          </Button>
        )}
      </footer>
    </main>
  );
}

/** 全螢幕大字。key 換掉就重播一次彈出來的動畫 */
export const Shout = ({ text }: { text: string }) => (
  <div class={text.length > 1 ? 'shout long' : 'shout'} role="status">
    <b key={text}>{text}</b>
  </div>
);

/** 3、2、1 → 開工！廚房已經在後面，看得到自己站在哪裡 */
export function Count({ store, session, room }: Props) {
  useBeat(100);
  const left = room.startAt === undefined ? 0 : Math.ceil((room.startAt - session.serverNow()) / 1000);
  // 時鐘還沒對準時可能多算一秒，不要跑出 4
  const text =
    room.phase === 'countdown' && left > 0
      ? String(Math.min(3, left))
      : session.tick() < OPENING_TICKS && !room.pause
        ? '開工！'
        : null;
  useEffect(() => {
    if (text) store.audio.ui(text === '開工！' ? 'go' : 'count');
  }, [store, text]);
  return text && <Shout text={text} />;
}
