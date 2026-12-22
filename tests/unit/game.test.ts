import { describe, expect, it } from 'vitest';
import { applyPatch, EntityDiffer, type Json } from '../../src/shared/entities.ts';
import { cellOf } from '../../src/shared/grid.ts';
import { SANDBOX } from '../../src/shared/levels/sandbox.ts';
import { Game } from '../../src/shared/sim/game.ts';

const run = (game: Game, ticks: number) => {
  for (let i = 0; i < ticks; i++) game.step();
};

describe('Game', () => {
  it('意圖往回推的起點有上限，也不會早於上次改道', () => {
    const game = new Game(SANDBOX);
    game.addChef(0);
    run(game, 100);
    game.move(0, cellOf(game.map.grid, 9, 1), 50);
    expect(game.chefs.get(0)!.m.w!.k).toBe(92); // 400 ms = 8 tick
    game.move(0, cellOf(game.map.grid, 1, 5), 90);
    expect(game.chefs.get(0)!.m.w!.k).toBe(92);
    game.move(0, cellOf(game.map.grid, 1, 5), 9999);
    expect(game.chefs.get(0)!.m.w!.k).toBe(100);
  });

  it('走到工作站才觸發一次抵達事件；改道會取消', () => {
    const game = new Game(SANDBOX);
    game.addChef(0);
    const serve = game.map.stations.find((s) => s.kind === 'serve')!;
    game.interact(0, serve.id, 0);
    run(game, 5);
    expect(game.takeEvents()).toEqual([]);
    run(game, 100);
    expect(game.takeEvents()).toMatchObject([{ e: 'reach', seat: 0, id: serve.id }]);
    game.interact(0, 's0', game.tick); // 牆角，走不到
    const box = game.map.stations.find((s) => s.kind === 'box')!;
    game.interact(0, box.id, game.tick);
    run(game, 3);
    game.move(0, cellOf(game.map.grid, 5, 5), game.tick);
    run(game, 200);
    expect(game.takeEvents()).toEqual([]);
  });

  it('存檔再載入後，後續結果完全相同', () => {
    const a = new Game(SANDBOX);
    a.addChef(0);
    a.addChef(1);
    a.move(0, cellOf(a.map.grid, 9, 5), 0);
    run(a, 7);
    const b = Game.load(SANDBOX, JSON.parse(JSON.stringify(a.save())));
    for (const game of [a, b]) {
      game.interact(1, game.map.stations.find((s) => s.kind === 'stove')!.id, game.tick);
      run(game, 60);
    }
    expect(b.entities()).toEqual(a.entities());
    expect(b.takeEvents()).toEqual(a.takeEvents());
  });
});

describe('EntityDiffer', () => {
  it('只送變動，套用後與原狀態一致', () => {
    const differ = new EntityDiffer();
    const client = new Map<string, Json>();
    applyPatch(client, differ.diff({ a: { v: 1 }, b: 2 })!, true);
    expect(differ.diff({ a: { v: 1 }, b: 2 })).toBeNull();
    const patch = differ.diff({ a: { v: 2 }, c: 3 })!;
    expect(patch).toEqual({ a: { v: 2 }, b: null, c: 3 });
    applyPatch(client, patch, false);
    expect(Object.fromEntries(client)).toEqual({ a: { v: 2 }, c: 3 });
  });
});
