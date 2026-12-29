import type { LevelDef } from '../../src/shared/levels/types.ts';
import type { GameEvent } from '../../src/shared/protocol.ts';
import { Game } from '../../src/shared/sim/game.ts';
import type { BoardWire, CallWire, Item, OrderWire, StationWire } from '../../src/shared/sim/types.ts';

/** 測試用：直接下令「某人去用某站」，走到並做完為止 */
export class Bench {
  readonly game: Game;
  readonly events: GameEvent[] = [];

  constructor(level: LevelDef, crew = 1, seed?: number) {
    this.game = new Game(level, crew, seed);
    for (let seat = 0; seat < crew; seat++) this.game.addChef(seat);
  }

  /** 第 n 個這種工作站的 id；item 可指定食材箱或鍋子種類 */
  id(kind: string, item?: string, n = 0): string {
    const all = this.game.map.stations.filter((s) => s.kind === kind && (!item || s.item === item));
    if (!all[n]) throw new Error(`沒有第 ${n} 個 ${kind} ${item ?? ''}`);
    return all[n]!.id;
  }

  run(ticks: number): GameEvent[] {
    const out: GameEvent[] = [];
    for (let i = 0; i < ticks; i++) {
      this.game.step();
      out.push(...this.game.takeEvents());
    }
    this.events.push(...out);
    return out;
  }

  /** 走過去、動手、做完站著的工作；回傳期間的事件 */
  use(id: string, seat = 0): GameEvent[] {
    if (!this.game.interact(seat, id, this.game.tick)) throw new Error(`走不到 ${id}`);
    const chef = this.game.chefs.get(seat)!;
    const out: GameEvent[] = [];
    for (let i = 0; i < 2000 && (chef.goal || chef.job || i === 0); i++) out.push(...this.run(1));
    return out;
  }

  hold(seat = 0): Item | null {
    return this.game.chefs.get(seat)!.hold;
  }

  item(id: string): Item | null {
    return this.game.kitchen.at(id).i;
  }

  /** 直接把東西放到手上，省去前置動作 */
  give(item: Item | null, seat = 0): void {
    this.game.chefs.get(seat)!.hold = item;
  }

  get board(): BoardWire {
    return this.game.entities().g as unknown as BoardWire;
  }

  get call(): CallWire | undefined {
    return this.game.entities().n as unknown as CallWire | undefined;
  }

  station(id: string): StationWire {
    return (this.game.entities()[id] ?? {}) as StationWire;
  }

  /** 等到場上至少有 min 位客人（有開店備料的關卡，開門前場上還沒客人） */
  waitGuest(min = 1): void {
    for (let i = 0; i < 2000 && this.orders.length < min; i++) this.run(1);
  }

  get orders(): OrderWire[] {
    return Object.entries(this.game.entities())
      .filter(([k]) => /^o\d+$/.test(k))
      .map(([, v]) => v as unknown as OrderWire);
  }
}
