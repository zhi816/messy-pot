import { recipeOf } from '../../src/shared/recipes.ts';
import type { Game } from '../../src/shared/sim/game.ts';
import type { Item } from '../../src/shared/sim/types.ts';

/** 廚房裡所有容器（含手上、髒的、桌上的、還沒送回來的） */
export function plateCount(game: Game): number {
  const save = game.save();
  const isBuffet = game.level.service === 'buffet';
  let n = game.kitchen.clean + game.kitchen.cleanBowls + save.returning.length;
  const add = (i: Item | null) => {
    if (i?.t === 'plate') n += i.d ?? i.n ?? 1;
  };
  for (const chef of game.chefs.values()) add(chef.hold);
  for (const st of game.kitchen.state.values()) {
    add(st.i);
    const onPlates = isBuffet
      ? (st.on ?? []).some((r) => recipeOf(r).container)
        ? 1
        : 0
      : (st.on ?? []).filter((r) => recipeOf(r).container).length;
    n += st.dirty + (st.done ?? 0) + (st.doneBowls ?? 0) + onPlates;
  }
  if (isBuffet) {
    for (const o of save.orders) {
      if (o.buffet?.plate) n += 1;
    }
  }
  return n - game.kitchen.initialBowls - game.kitchen.coolerPlates;
}
