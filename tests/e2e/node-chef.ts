import { browserTimers } from '../../src/client/net/env.ts';
import { createSession, type NetSession } from '../../src/client/net/session.ts';
import { webSocketWire } from '../../src/client/net/wire.ts';
import { levelById } from '../../src/shared/levels/index.ts';
import { DEFAULT_LOOK } from '../../src/shared/look.ts';
import { Bot } from '../helpers/bot.ts';
import { PLAYERS } from './players.mjs';

/** 沒有畫面的隊友：用遊戲自己的連線程式進房間做菜，拍照時才不會四個畫面一起拖慢電腦 */
export class NodeChef {
  readonly net: NetSession;
  private bot: Bot | null = null;
  private loadedFor = '';
  private readonly timer: ReturnType<typeof setInterval>;
  constructor(code: string, name: string, n: number, origin: string, who = 0) {
    const seats = new Map<string, string>();
    this.net = createSession({
      code,
      origin,
      profile: {
        ...PLAYERS[n]!,
        name,
        look: { ...DEFAULT_LOOK, hat: n % 4, hair: n % 3, apron: n % 5, who },
      },
      wire: webSocketWire,
      timers: browserTimers,
      page: { hidden: () => false, listen: () => () => {} },
      seats: {
        get: (c) => seats.get(c) ?? null,
        set: (c, s) => void seats.set(c, s),
        clear: (c) => void seats.delete(c),
      },
    });
    this.timer = setInterval(() => this.step(), 250);
  }
  private step(): void {
    const room = this.net.room.peek();
    if (!room) return;
    if (room.phase === 'loading' && this.loadedFor !== room.level && this.net.map.peek()) {
      this.loadedFor = room.level;
      this.bot = new Bot(this.net.me.peek(), levelById(room.level)!);
      this.net.loaded();
    }
    const terrain = this.net.terrain.peek();
    if (room.phase !== 'playing' || !terrain || !this.bot) return;
    this.net.chefs();
    const id = this.bot.think({
      level: levelById(room.level)!,
      map: terrain.map,
      tick: this.net.tick(),
      entities: this.net.entities,
    });
    if (id) this.net.interact(id);
  }
  stop(): void {
    clearInterval(this.timer);
    this.net.leave();
  }
}
