import { useEffect, useState } from 'preact/hooks';
import { levelById, nextAfter } from '../../../shared/levels/index.ts';
import type { RoomState } from '../../../shared/protocol.ts';
import type { Session } from '../../contract.ts';
import { menuOf, nextOpen, praise, resultLines } from '../model/hud.ts';
import { seatColor } from '../model/looks.ts';
import { starPic } from '../model/pictures.ts';
import { billSpots, lineOrder } from '../model/view.ts';
import { screen } from '../screen.ts';
import type { Store } from '../store.ts';
import { Button, Pic } from './parts.tsx';

/** 結帳單一行行出現的時間（秒）：每一筆 → 總分 → 一顆顆星星 → 新紀錄的章 */
const FIRST = 0.25;
const LINE = 0.28;
const STAR = 0.42;
/** 時間到的那一刻大家還在狂點廚房：按鈕慢一點出來（毫秒），才不會誤按「再來一次」而沒看到成績 */
const HOLD = 1000;

/** 結算：收入、損失、總分，再亮星星。兩邊站著一起做菜的人和各自最亮眼的一件事 */
export function Result({ store, session, room }: { store: Store; session: Session; room: RoomState }) {
  const r = room.result!;
  const me = session.me.value;
  const best = r.best[me];
  const lines = resultLines(r);
  const total = FIRST + lines.length * LINE;
  const stars = total + 0.45;
  const stamp = stars + r.stars * STAR + 0.15;
  const next = r.stars < 3 ? r.marks[r.stars as 0 | 1 | 2] - r.score : 0;
  const level = levelById(r.level);

  // 存好的消息可能晚一點才到，不能因此從頭再播一次
  useEffect(() => {
    const at = (seconds: number, sound: 'tap' | 'collect' | 'star') =>
      setTimeout(() => store.audio.ui(sound), seconds * 1000);
    const ids = [
      ...lines.map((_, i) => at(FIRST + i * LINE, 'tap')),
      at(total, 'collect'),
      ...Array.from({ length: r.stars }, (_, i) => at(stars + i * STAR, 'star')),
    ];
    return () => ids.forEach(clearTimeout);
  }, [r.run]);
  useEffect(() => {
    if (!best?.better) return;
    const id = setTimeout(() => store.audio.ui('record'), stamp * 1000);
    return () => clearTimeout(id);
  }, [r.run, best?.better]);

  // 趁看成績的時候先抓下一關的店面檔，進關比較快
  const { records } = store.platform.saves;
  const coming = nextOpen(r.level, new Set(room.unlocked), records.value)?.id;
  useEffect(() => {
    if (coming) store.director.preload(coming);
  }, [store, coming]);

  const [ready, setReady] = useState(false);
  useEffect(() => {
    setReady(false);
    const id = setTimeout(() => setReady(true), HOLD);
    return () => clearTimeout(id);
  }, [r.run]);

  const { w, u, safe } = screen.value;
  const team = lineOrder(room.seats, me).filter((s) => r.stats[s.i]);
  const spots = billSpots(w, u, safe, team.length);
  const host = room.seats.find((s) => s.i === room.host);
  // 下一關：主題最後一關、下一關還鎖著、或還沒解鎖，都不顯示（問題 63）
  const following = nextAfter(r.level);
  const canNext = following !== null && room.unlocked.includes(following);

  const saved =
    r.save === 'saving'
      ? '紀錄儲存中…'
      : r.save === 'none'
        ? '這一局沒有記錄'
        : best?.better
          ? best.old
            ? `原本最佳 ${best.old.score} 分`
            : ''
          : best?.old
            ? `你的最佳 ${best.old.score} 分`
            : '還沒有個人最佳';
  return (
    <main class="result">
      {team.map((s, k) => (
        <p
          key={s.i}
          class={s.on ? 'mate' : 'mate off'}
          style={{
            left: `${spots.at[k]! - safe.left}px`,
            width: `${spots.wide}px`,
            '--seat': seatColor(s.i),
          }}
        >
          <b>{s.name}</b>
          <small>{s.on ? praise(r, s.i) : '斷線了'}</small>
        </p>
      ))}
      {/* 一個人玩：另一邊擺這關的招牌菜，畫面才不會歪一邊 */}
      {team.length === 1 && level && (
        <span class="prize" style={{ left: `${spots.mirror - safe.left}px` }}>
          <Pic store={store} id={menuOf(level).at(-1)!} />
        </span>
      )}
      <section class={lines.length > 3 ? 'bill long' : 'bill'}>
        <header>
          <h1>結帳單</h1>
          <p>
            {level?.name}
            <small>{r.crew} 人</small>
          </p>
        </header>
        <div class="sheet scroll">
          <ul>
            {lines.map((l, i) => (
              <li
                key={l.label}
                class={l.value < 0 ? 'loss' : ''}
                style={{ animationDelay: `${FIRST + i * LINE}s` }}
              >
                <span>{l.label}</span>
                <i />
                <b>{l.value < 0 ? `−${-l.value}` : `+${l.value}`}</b>
              </li>
            ))}
          </ul>
          <p class="total" style={{ animationDelay: `${total}s` }}>
            <span>總分</span>
            <b>{r.score}</b>
            {best?.better && (
              <em class="stamp" style={{ animationDelay: `${stamp}s` }}>
                新紀錄
              </em>
            )}
          </p>
          <div class="medals" role="img" aria-label={`${r.stars} 顆星`}>
            {r.marks.map((m, k) => (
              <span key={k} class={k < r.stars ? 'on' : ''}>
                <span>
                  <Pic store={store} id={starPic(false)} />
                  {k < r.stars && (
                    <span class="lit" style={{ animationDelay: `${stars + k * STAR}s` }}>
                      <Pic store={store} id={starPic(true)} />
                    </span>
                  )}
                </span>
                <small>{m}</small>
              </span>
            ))}
          </div>
          {r.eased && <p class="eased">有人斷線，星星分數線降低了</p>}
          <p class="next">
            {next > 0 ? (
              <>
                再 <b>{next}</b> 分就{['一', '兩', '三'][r.stars]}顆星
              </>
            ) : (
              '三顆星全拿！'
            )}
            {saved && <small role="status">{saved}</small>}
          </p>
        </div>
        <footer class={`${ready ? '' : 'wait'}${canNext && room.host === me ? ' three' : ''}`}>
          {room.host === me ? (
            <>
              {canNext && (
                <Button store={store} kind="main" onClick={() => session.nextLevel(r.run)}>
                  下一關
                </Button>
              )}
              <Button store={store} kind={canNext ? 'soft' : 'main'} onClick={() => session.again()}>
                再來一次
              </Button>
              <Button store={store} kind={canNext ? 'quiet' : 'soft'} onClick={() => session.quitLevel()}>
                回選關
              </Button>
            </>
          ) : (
            <>
              <span class="line">等{host?.name ?? '房主'}決定下一關</span>
              <Button store={store} kind="quiet" back onClick={() => store.leave()}>
                離開房間
              </Button>
            </>
          )}
        </footer>
      </section>
    </main>
  );
}
