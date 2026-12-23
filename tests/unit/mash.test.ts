import { describe, expect, it } from 'vitest';
import type { Json } from '../../src/shared/entities.ts';
import { cellOf } from '../../src/shared/grid.ts';
import { LEVELS } from '../../src/shared/levels/index.ts';
import type { LevelDef } from '../../src/shared/levels/types.ts';
import { Game } from '../../src/shared/sim/game.ts';
import { plateCount } from '../helpers/count.ts';

/** 固定種子的亂數，失敗時可以重現 */
function rng(seed: number): () => number {
  let s = seed;
  return () => {
    s = (Math.imul(s, 1103515245) + 12345) & 0x7fffffff;
    return s / 0x7fffffff;
  };
}

function mash(level: LevelDef, seed: number, ticks: number, reload: boolean): { game: Game; log: Json[] } {
  const random = rng(seed);
  let game = new Game(level, 4);
  for (let i = 0; i < 4; i++) game.addChef(i);
  const log: Json[] = [];
  const total = plateCount(game);
  for (let t = 0; t < ticks && !game.over; t++) {
    const seat = Math.floor(random() * 4);
    const pick = random();
    const back = Math.floor(random() * 12);
    if (pick < 0.12) {
      const s = game.map.stations[Math.floor(random() * game.map.stations.length)]!;
      game.interact(seat, s.id, game.tick - back);
    } else if (pick < 0.16) {
      const g = game.map.grid;
      game.move(seat, cellOf(g, Math.floor(random() * g.w), Math.floor(random() * g.h)), game.tick - back);
    } else if (pick < 0.165) game.halt(seat);
    else if (pick < 0.18) game.resume(seat);
    game.step();
    log.push(...(game.takeEvents() as unknown as Json[]));
    if (plateCount(game) !== total)
      throw new Error(`${level.id} seed ${seed} tick ${game.tick}：容器數量變了`);
    for (const chef of game.chefs.values()) {
      if (!Number.isInteger(chef.m.x) || !Number.isInteger(chef.m.y)) throw new Error('位置不是整數');
    }
    if (reload && t % 97 === 0) game = Game.load(level, JSON.parse(JSON.stringify(game.save())));
  }
  return { game, log };
}

describe('亂按也不會壞', () => {
  it.each(LEVELS.map((l) => [l.id, l] as const))(
    '%s：四人亂點 4 分鐘，容器不會變多變少；中途存檔再載入結果相同',
    (_, level) => {
      for (const seed of [1, 2]) {
        const a = mash(level, seed, 4800, false);
        const b = mash(level, seed, 4800, true);
        expect(b.log).toEqual(a.log);
        expect(b.game.entities()).toEqual(a.game.entities());
      }
    },
  );
});
