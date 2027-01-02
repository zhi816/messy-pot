import { expect, type Page, type WebSocketRoute } from '@playwright/test';
import { TICK_HZ } from '../../src/shared/config.ts';
import { EntityDiffer } from '../../src/shared/entities.ts';
import { levelById } from '../../src/shared/levels/index.ts';
import type { RoomState, ServerMsg } from '../../src/shared/protocol.ts';
import { recipeOf } from '../../src/shared/recipes.ts';
import { Game } from '../../src/shared/sim/game.ts';

/** 遊戲內部的訂單，這裡只改這幾項 */
interface Order {
  id: number;
  r: string[];
  got: number;
  n: number;
  d: number | null;
  stand?: number;
  at?: string;
}

/**
 * 由測試扮演房間：瀏覽器、畫面和手指都是真的，房間回的是同一套遊戲規則（`Game`）。
 * 客人什麼時候來、點什麼、剩多少耐心都由測試決定，也不用真的做菜，手上直接拿著成品。
 * 房間伺服器（進房、存檔）不在這裡測。
 */
export class FakeRoom {
  readonly game: Game;
  /** 瀏覽器送來的「去這個工作站」，照順序 */
  readonly taps: string[] = [];
  private ws: WebSocketRoute | null = null;
  private readonly differ = new EntityDiffer();
  private seq = 0;
  private ids = 100;
  private timer: NodeJS.Timeout | null = null;

  constructor(private readonly levelId: string) {
    this.game = new Game(levelById(levelId)!, 1);
    this.game.addChef(0);
    // 不讓遊戲自己進客人
    this.inner.orders.length = 0;
    this.inner.arrivals.length = 0;
    this.inner.queue.next = this.game.plan.at.length;
    // 帶位關自己出候位組，一人組會自己坐下
    this.inner.nextArrivalTick = Number.POSITIVE_INFINITY;
    // 開工走位演完之後才開始，客人不會還在走進來
    for (let i = 0; i < 30 * TICK_HZ; i++) this.game.step();
    this.game.takeEvents();
  }

  private get inner() {
    return this.game as unknown as {
      orders: Order[];
      arrivals: unknown[];
      queue: { next: number };
      nextArrivalTick: number;
      seatGuest(id: number, at?: string, stand?: number, party?: undefined, curb?: boolean): void;
    };
  }

  /** 叫一位客人來：站在外帶第 stand 個位置、坐在 chair 那張椅子，或停在路邊的 curb 停靠格。回傳單號（實體是 `o單號`） */
  guest(
    where: { stand: number } | { chair: string } | { curb: string },
    dishes: string[],
    patienceSec = 120,
  ): number {
    const id = this.ids++;
    if ('stand' in where) this.inner.seatGuest(id, undefined, where.stand);
    else if ('chair' in where) this.inner.seatGuest(id, where.chair);
    else this.inner.seatGuest(id, where.curb, undefined, undefined, true);
    const order = this.order(id)!;
    order.r = dishes;
    order.n = patienceSec * TICK_HZ;
    order.d = this.game.tick + order.n;
    return id;
  }

  order(id: number): Order | undefined {
    return this.inner.orders.find((o) => o.id === id);
  }

  /** 這位客人等不下去走了 */
  giveUp(id: number): void {
    this.order(id)!.d = this.game.tick;
  }

  /** 手上直接拿著做好的這道菜 */
  hold(dish: string): void {
    const recipe = recipeOf(dish);
    this.game.chefs.get(0)!.hold = recipe.container
      ? { t: 'plate', c: [...recipe.parts] }
      : { t: 'food', p: recipe.parts[0]! };
  }

  /** 上一次點的事做完了沒。還在走過去時不能換手上的東西，否則走到就用掉了 */
  get idle(): boolean {
    return this.game.chefs.get(0)!.goal === null;
  }

  get holding(): boolean {
    return this.game.chefs.get(0)!.hold !== null;
  }

  /** 開始之前先讓廚師走到 (x, y)，雙畫面的關卡才看得到另一區 */
  walkTo(x: number, y: number): void {
    this.game.move(0, y * this.game.map.grid.w + x, this.game.tick);
    for (let i = 0; i < 30 * TICK_HZ; i++) this.game.step();
    this.game.takeEvents();
  }

  /** 打開這個房間的網址，等廚房畫出來 */
  async open(page: Page): Promise<void> {
    await page.routeWebSocket(/\/room\//, (ws) => {
      this.ws = ws;
      ws.onMessage((data) => this.receive(JSON.parse(String(data))));
    });
    await page.goto('/r/ABCD');
    await expect(page.getByRole('button', { name: '暫停' })).toBeVisible({ timeout: 40_000 });
  }

  close(): void {
    if (this.timer) clearInterval(this.timer);
    this.timer = null;
  }

  private send(msg: ServerMsg): void {
    this.ws?.send(JSON.stringify(msg));
  }

  private receive(m: { t: string; s: number; k: number; c: number; id: string }): void {
    if (m.t === 'join') this.welcome();
    if (m.t === 'ping') this.send({ t: 'pong', c: m.c, now: Date.now() });
    if (m.t === 'it') {
      this.seq = m.s;
      this.taps.push(m.id);
      this.game.interact(0, m.id, m.k);
    }
    if (m.t === 'mv') {
      this.seq = m.s;
      this.taps.push(`地板 ${m.c}`);
      this.game.move(0, m.c, m.k);
    }
  }

  private welcome(): void {
    const room: RoomState = {
      code: 'ABCD',
      phase: 'playing',
      level: this.levelId,
      seats: [{ i: 0, name: '甲', look: { who: 1 }, on: true, ready: true, loaded: true }],
      host: 0,
      pause: null,
      crew: 1,
      unlocked: [],
    };
    const now = Date.now();
    const start = this.game.tick;
    this.send({
      t: 'welcome',
      me: 0,
      seat: 'fake',
      now,
      room,
      clock: { k: start, at: now, run: true },
    });
    const snapshot = (full: boolean) => {
      const patch = this.differ.diff(this.game.entities());
      const events = this.game.takeEvents();
      this.send({
        t: 'snap',
        k: this.game.tick,
        a: this.seq,
        d: patch ?? {},
        e: events,
        ...(full ? { f: 1 as const } : {}),
      });
    };
    snapshot(true);
    this.close();
    this.timer = setInterval(() => {
      const due = start + Math.floor(((Date.now() - now) / 1000) * TICK_HZ);
      while (this.game.tick < due) this.game.step();
      snapshot(false);
    }, 100);
  }
}
