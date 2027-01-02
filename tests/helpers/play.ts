import type { Json } from '../../src/shared/entities.ts';
import type { LevelDef } from '../../src/shared/levels/types.ts';
import type { GameEvent } from '../../src/shared/protocol.ts';
import { Game } from '../../src/shared/sim/game.ts';
import { Bot } from './bot.ts';
import { doHost, walking } from './escort.ts';

export interface PlayOptions {
  /** 每次動作之間的停頓（tick），模擬真人反應 */
  pause?: number;
  /** 每個 tick 結束後呼叫，用來檢查不變條件 */
  inspect?: (game: Game) => void;
  crew?: number;
}

/** 讓機器人玩完一整關，回傳遊戲與所有事件 */
export function play(level: LevelDef, crew: number, options: PlayOptions = {}) {
  const pause = options.pause ?? 6;
  const game = new Game(level, crew);
  const bots = Array.from({ length: crew }, (_, seat) => {
    game.addChef(seat);
    return { bot: new Bot(seat, level), ready: seat * 3 };
  });
  const events: GameEvent[] = [];
  for (let n = 0; n < 20_000 && !game.over; n++) {
    const view = {
      level,
      map: game.map,
      tick: game.tick,
      entities: new Map<string, Json>(Object.entries(game.entities())),
    };
    for (const b of bots) {
      const chef = game.chefs.get(b.bot.seat)!;
      if (chef.goal || chef.job) b.ready = game.tick + pause;
      if (game.tick < b.ready || walking(game, b.bot.seat)) continue;
      const host = b.bot.thinkSeat(view);
      if (host) {
        doHost(game, b.bot.seat, host);
        view.entities = new Map<string, Json>(Object.entries(game.entities()));
        b.ready = game.tick + pause;
        continue;
      }
      const id = b.bot.think(view);
      if (!id) continue;
      game.interact(b.bot.seat, id, game.tick);
      // 同一個 tick 裡後面的機器人要看得到前面的人已經決定去哪
      view.entities = new Map<string, Json>(Object.entries(game.entities()));
    }
    game.step();
    events.push(...game.takeEvents());
    options.inspect?.(game);
  }
  return { game, events, summary: game.summary() };
}
