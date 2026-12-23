import { useEffect } from 'preact/hooks';
import { levelById } from '../../../shared/levels/index.ts';
import type { RoomState } from '../../../shared/protocol.ts';
import type { Session } from '../../contract.ts';
import { praise, resultLines } from '../model/hud.ts';
import type { Store } from '../store.ts';
import { Button, Star } from './parts.tsx';

/** 結算：星星、分數怎麼來的、每個人最亮眼的一件事 */
export function Result({ store, session, room }: { store: Store; session: Session; room: RoomState }) {
  const r = room.result!;
  const me = session.me.value;
  const host = room.host === me;
  const best = r.best[me];
  const next = r.stars < 3 ? r.marks[r.stars as 0 | 1 | 2] - r.score : 0;

  useEffect(() => {
    const ids = Array.from({ length: r.stars }, (_, i) =>
      setTimeout(() => store.audio.ui('star'), 500 + i * 420),
    );
    if (best?.better) ids.push(setTimeout(() => store.audio.ui('record'), 600 + r.stars * 420));
    return () => {
      for (const id of ids) clearTimeout(id);
    };
  }, [r.run]);

  const saved =
    r.save === 'saving'
      ? '紀錄儲存中…'
      : r.save === 'none'
        ? '這一局沒有記錄'
        : best?.better
          ? '新的個人最佳！'
          : best?.old
            ? `你的最佳：${best.old.stars} 顆星、${best.old.score} 分`
            : '還沒有個人最佳';
  return (
    <main class="result">
      <section class="side">
        <div class="result-main">
          <h2>
            {levelById(r.level)?.name}
            <small class="crew">{r.crew} 人</small>
          </h2>
          <div class="medal" role="img" aria-label={`${r.stars} 顆星`}>
            {[0, 1, 2].map((i) => (
              <span key={i} style={{ animationDelay: `${0.45 + i * 0.42}s` }}>
                <Star on={i < r.stars} />
                <small>{r.marks[i as 0 | 1 | 2]}</small>
              </span>
            ))}
          </div>
          <p class="total">
            <b>{r.score}</b>
            <span>分</span>
            <small>{next > 0 ? `再 ${next} 分就多一顆星` : '三顆星全拿！'}</small>
          </p>
        </div>
        <div class="result-detail">
          <ul class="lines">
            {resultLines(r).map((l) => (
              <li key={l.label}>
                <span>{l.label}</span>
                <b class={l.value < 0 ? 'bad' : ''}>{l.value < 0 ? `−${-l.value}` : l.value} 分</b>
              </li>
            ))}
          </ul>
          <ul class="praise">
            {room.seats
              .filter((s) => r.stats[s.i])
              .map((s) => (
                <li key={s.i}>
                  <b>{s.name}</b>
                  <span>{praise(r, s.i)}</span>
                </li>
              ))}
          </ul>
          <p class={best?.better ? 'saved new' : 'saved'}>{saved}</p>
          <div class="result-actions">
            {host ? (
              <>
                <Button store={store} onClick={() => session.again()}>
                  再來一次
                </Button>
                <Button store={store} kind="main" onClick={() => session.quitLevel()}>
                  回選關
                </Button>
              </>
            ) : (
              <span class="line">等房主選下一關</span>
            )}
          </div>
        </div>
      </section>
    </main>
  );
}
