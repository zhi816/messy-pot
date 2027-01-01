import { describe, expect, it } from 'vitest';
import { TICK_HZ } from '../../src/shared/config.ts';
import { LEVELS } from '../../src/shared/levels/index.ts';
import { isSoon } from '../../src/shared/levels/release.ts';
import type { LevelDef } from '../../src/shared/levels/types.ts';
import { Game } from '../../src/shared/sim/game.ts';
import { play } from '../helpers/play.ts';

/**
 * 房間被系統收掉再叫起來（重新部署、閒置、斷線重連）是靠存檔接回去的。
 * 每個開放關卡、1–4 人，玩到一半存一次再載入：畫面看到的東西要一模一樣，之後也走得一樣。
 */
const OPEN = LEVELS.filter((l) => !isSoon(l.id));

/** 機器人照常玩到 when 第一次成立，交出還在記憶體裡、沒存過檔的那一局；整局都沒成立是 null */
function playedUntil(level: LevelDef, crew: number, when: (game: Game) => boolean): Game | null {
  const stop = new Error('到了');
  let live: Game | null = null;
  try {
    play(level, crew, {
      inspect: (game) => {
        if (!when(game)) return;
        live = game;
        throw stop;
      },
    });
  } catch (e) {
    if (e !== stop) throw e;
  }
  return live;
}

/** 存一次再載入，和沒存過檔的那一局比；之後不操作再走 15 秒，還要一樣 */
function reloads(level: LevelDef, live: Game, at: string): void {
  const restored = Game.load(level, JSON.parse(JSON.stringify(live.save())));
  expect(restored.entities(), at).toEqual(live.entities());
  for (let n = 0; n < 15 * TICK_HZ; n++) {
    live.step();
    restored.step();
  }
  expect(restored.entities(), `${at}再走 15 秒`).toEqual(live.entities());
}

describe('玩到一半存檔再載入', () => {
  it.each(OPEN.flatMap((l) => [1, 2, 3, 4].map((crew) => [l.id, crew, l] as const)))(
    '%s，%i 人',
    (_, crew, level) => {
      for (const seconds of [20, 45, 70]) {
        const live = playedUntil(level, crew, (g) => g.tick >= seconds * TICK_HZ);
        expect(live, `${seconds} 秒`).not.toBeNull();
        reloads(level, live!, `${seconds} 秒`);
      }
    },
  );
});
