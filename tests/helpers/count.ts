import { recipeOf } from '../../src/shared/recipes.ts';
import type { Game } from '../../src/shared/sim/game.ts';
import type { Item } from '../../src/shared/sim/types.ts';

/** 廚房裡所有容器（含手上、髒的、桌上的、還沒送回來的） */
export function plateCount(game: Game): number {
  let n = game.kitchen.clean + game.save().returning.length;
  const add = (i: Item | null) => {
    if (i?.t === 'plate') n += i.d ?? 1;
  };
  for (const chef of game.chefs.values()) add(chef.hold);
  for (const st of game.kitchen.state.values()) {
    add(st.i);
    n += st.dirty + (st.on ?? []).filter((r) => recipeOf(r).container).length;
  }
  return n;
}
