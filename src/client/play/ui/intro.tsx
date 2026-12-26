import { useEffect, useState } from 'preact/hooks';
import { levelById, VENUES } from '../../../shared/levels/index.ts';
import type { LevelDef } from '../../../shared/levels/types.ts';
import type { RoomState, SeatInfo } from '../../../shared/protocol.ts';
import { recipeOf } from '../../../shared/recipes.ts';
import type { Session } from '../../contract.ts';
import { howTo, marksOf, menuOf, partSteps, tipsFor, wareName } from '../model/hud.ts';
import { type MenuFit, menuFit } from '../model/menu-fit.ts';
import { facePic, partPic, rawPic, scenePic, starPic, toolPic } from '../model/pictures.ts';
import { SHOP_LEVELS } from '../model/view.ts';
import type { Store } from '../store.ts';
import { Button, Icon, Pic, useBeat } from './parts.tsx';

/** 按下開始到動手之間：提示卡（還在載入）→ 今日菜單 → 開工 */

type Props = { store: Store; session: Session; room: RoomState };

/** 載這麼久就多說一句 */
const SLOW_MS = 6000;
/** 載超過這麼久才顯示進度條 */
const PROGRESS_MS = 1000;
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
  useBeat(250);
  const level = levelById(room.level);
  const [pick] = useState(Math.random);
  if (!level) return null;
  const tips = tipsFor(level);
  const shop = store.director.shopState(level.id);
  const failed = store.director.state.value === 'failed' || shop === 'failed';
  const done = store.director.progress.value;
  const files = store.director.shopProgress(level.id);
  // 這張卡只蓋一下子；有新店面的關卡不放舊樣子拍的縮圖
  const thumb = !SHOP_LEVELS.has(level.id);
  return (
    <main class="tip">
      <Button store={store} icon="back" label="離開房間" back onClick={() => store.leave()} />
      <div class="card-tip">
        {thumb && <Pic store={store} id={scenePic(level)} class="thumb" />}
        <div>
          <Place level={level} />
          <p>{tips[Math.floor(pick * tips.length)]}</p>
          {failed ? (
            <div class="row">
              <span class="bad">畫面沒載完，檢查網路再試一次</span>
              <Button
                store={store}
                kind="main"
                onClick={() => {
                  if (store.director.state.peek() === 'failed') void store.director.load();
                  store.director.retryShop(level.id);
                }}
              >
                再試一次
              </Button>
            </div>
          ) : (
            <>
              <p class="busy">
                <span class="spin" aria-hidden="true" />
                <small role="status">
                  {wait
                    ? '朋友已經開始了，先看他們煮，下一關一起玩'
                    : room.phase === 'loading'
                      ? '準備廚房中…'
                      : '大家開工了，你的廚房馬上就好'}
                  {performance.now() - since > SLOW_MS && '第一次會久一點，下次就快了'}
                </small>
              </p>
              {/* 超過一秒還沒好才給進度條，數字是真的：基本模型的比例，或店面檔抓了幾個 */}
              {performance.now() - since > PROGRESS_MS && done < 1 && (
                <progress key="kit" value={done} aria-label="載入進度" />
              )}
              {performance.now() - since > PROGRESS_MS && done >= 1 && files && (
                <div class="files">
                  <progress key="shop" value={files.done} max={files.total} aria-label="載入進度" />
                  <small>
                    已載入 {files.done}/{files.total}
                  </small>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </main>
  );
}

/** 牌子排法交給樣式表 */
const sizes = (f: MenuFit) => ({
  '--card': `${f.card}rem`,
  '--dish': `${f.dish}rem`,
  '--icon': `${f.icon}rem`,
  '--name': `${f.name}rem`,
});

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
            <Pic store={store} id={partPic(p)} />
            {p.steps.map((s) => (
              <Pic store={store} key={s} id={toolPic(s)} />
            ))}
          </span>
        ))}
      </span>
    </li>
  );
}

/**
 * 今日菜單，蓋在廚房上。連著的人全部按了「看好了」才開工（ADR-0051）：
 * 不會自己開始，房主也不能先開；還差誰看頭像上的勾
 */
export function Menu({ store, session, room }: Props) {
  const [read, setRead] = useState(false);
  // 星星線跟著第一份廚房狀態來，那不是 signal：自己一個人玩時沒有別的事會讓畫面更新
  useBeat(250);
  const level = levelById(room.level);
  if (!level) return null;
  const dishes = menuOf(level);
  const fit = menuFit(dishes);
  const marks = marksOf(session.entities);
  const here = room.seats.filter((s) => !s.wait);
  const mine = here.find((s) => s.i === session.me.value);
  const done = read || mine?.loaded;
  const online = here.filter((s) => s.on);
  const ok = (s: SeatInfo) => (s.i === mine?.i ? done : s.loaded);
  const ready = online.filter(ok).length;
  const slow = online.filter((s) => !ok(s)).map((s) => s.name);
  const count = `${ready}/${online.length} 看好了`;
  const host = room.host === mine?.i;
  return (
    <main class="today">
      <div class={fit.rows === 2 ? 'hanger two' : 'hanger'} style={sizes(fit)}>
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
        {host ? (
          // 有人一直不按時，房主可以帶大家回去選別關
          <Button
            store={store}
            icon="back"
            label="回選關"
            kind="quiet"
            back
            onClick={() => session.quitLevel()}
          />
        ) : (
          <Button
            store={store}
            icon="back"
            label="離開房間"
            kind="quiet"
            back
            onClick={() => store.leave()}
          />
        )}
        <p>{howTo(level).map((t, i) => (i % 2 ? <b key={t}>{t}</b> : t))}</p>
        {here.length > 1 && (
          <ul class="crew">
            {here.map((s) => (
              <li key={s.i} class={s.on ? (ok(s) ? 'ok' : '') : 'off'}>
                <Pic store={store} id={facePic(s.look)} />
                {s.on && ok(s) && <Icon name="check" />}
                <span class="spoken">
                  {s.name}
                  {s.on ? (ok(s) ? '看好了' : '還沒看好') : '斷線了'}
                </span>
              </li>
            ))}
          </ul>
        )}
        {done ? (
          <p class="hold" role="status">
            <b>{slow.length > 0 ? '等其他人' : '準備開工'}</b>
            {slow.length > 0 && <small>{count}</small>}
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
            {online.length > 1 && <small>{count}</small>}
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

/** 開工！廚房已經在後面，看得到自己站在哪裡 */
export function Count({ store, session, room }: Props) {
  useBeat(100);
  const opening = session.tick() < OPENING_TICKS && !room.pause;
  useEffect(() => {
    if (opening) store.audio.ui('go');
  }, [store, opening]);
  return opening && <Shout text="開工！" />;
}
