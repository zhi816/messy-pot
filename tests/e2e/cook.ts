import { type Browser, type BrowserContext, expect, type Page } from '@playwright/test';
import { cameraSafe } from '../../src/client/play/model/hold.ts';
import {
  createScreenLayout,
  isStationInScreen,
  nearestDoorMat,
  resolveScreen,
} from '../../src/client/play/model/screens.ts';
import { hostGroupsOf, layoutHostBadges } from '../../src/client/play/model/seating.ts';
import { standsIn, wholeMap } from '../../src/client/play/model/seats.ts';
import { fitScreen, project, SHOP_LEVELS, TOP, worldX, worldZ } from '../../src/client/play/model/view.ts';
import { TICK_HZ } from '../../src/shared/config.ts';
import { applyPatch, type Json } from '../../src/shared/entities.ts';
import { cellOf, cellX, cellY } from '../../src/shared/grid.ts';
import { levelById } from '../../src/shared/levels/index.ts';
import { Terrain } from '../../src/shared/levels/terrain.ts';
import { arrivalTick } from '../../src/shared/motion.ts';
import type { ClockInfo, ErrorCode, GameEvent, RoomState, ServerMsg } from '../../src/shared/protocol.ts';
import type {
  BoardWire,
  CallWire,
  ChefWire,
  GuestWalkWire,
  OrderWire,
  PartyWire,
  StationWire,
  TerrainWire,
} from '../../src/shared/sim/types.ts';
import { Bot, type HostAct } from '../helpers/bot.ts';
import { PLAYERS } from './players.mjs';

/**
 * 一位坐在瀏覽器前的玩家。狀態從瀏覽器收到的 WebSocket 訊息還原（和畫面看到的一樣），
 * 動作一律是手指點在螢幕座標上，所以鏡頭、點擊換算、介面有沒有擋住都會測到。
 */
export class Cook {
  room: RoomState | null = null;
  me = -1;
  readonly events: GameEvent[] = [];
  /** 頁面丟出的錯誤與 console.error */
  readonly errors: string[] = [];
  /** 伺服器送來的錯誤碼（不隨 UI 提示淡出而消失） */
  readonly serverErrors: ErrorCode[] = [];
  taps = 0;
  /** 手機直著拿、按了「直接橫著玩」：畫面順時針轉了 90° */
  turned = false;
  private lastScreen = 0;
  private readonly entities = new Map<string, Json>();
  private clock: ClockInfo = { k: 0, at: 0, run: false };
  private last = { k: 0, at: 0 };
  private terrain: Terrain | null = null;
  private bot: Bot | null = null;

  private constructor(readonly page: Page) {
    page.on('pageerror', (e) => this.errors.push(String(e)));
    page.on('console', (m) => {
      if (m.type() === 'error') this.errors.push(m.text());
    });
    page.on('websocket', (ws) => ws.on('framereceived', (f) => this.receive(JSON.parse(String(f.payload)))));
  }

  /** n：用第幾位測試玩家（全部關卡已解鎖）；不給就是第一次來的新玩家 */
  static async open(context: BrowserContext, name: string, n?: number): Promise<Cook> {
    const page = await context.newPage();
    const cook = new Cook(page);
    if (n !== undefined) {
      const saved = {
        profile: { ...PLAYERS[n]!, name, look: { who: 1 + (n % 8) } },
        named: true,
        dirty: true,
      };
      await page.addInitScript((text) => {
        if (!localStorage.getItem('messy-pot.profile')) localStorage.setItem('messy-pot.profile', text);
      }, JSON.stringify(saved));
    }
    return cook;
  }

  private receive(m: ServerMsg): void {
    if (m.t === 'welcome') {
      this.me = m.me;
      this.clock = m.clock;
    }
    if (m.t === 'welcome' || m.t === 'room') this.enter(m.room);
    if (m.t === 'clock') this.clock = m.clock;
    if (m.t === 'snap') {
      this.last = { k: m.k, at: Date.now() };
      applyPatch(this.entities, m.d ?? {}, m.f === 1);
      this.events.push(...(m.e ?? []));
    }
    if (m.t === 'err') this.serverErrors.push(m.code);
  }

  private enter(room: RoomState): void {
    const before = this.room;
    this.room = room;
    if (process.env.E2E_TRACE) {
      const seats = room.seats.map((s) => `${s.i}${s.on ? '在' : '離'}`).join(' ');
      console.log(`[${this.me}] ${this.tick} 房間 ${room.phase} ${seats} ${JSON.stringify(room.pause)}`);
    }
    if (before && before.phase === room.phase && before.level === room.level) return;
    if (room.phase === 'loading' || !this.terrain) {
      const level = levelById(room.level)!;
      this.terrain = new Terrain(level);
      this.bot = new Bot(this.me, level);
      if (room.phase === 'loading') this.entities.clear();
    }
  }

  get tick(): number {
    const since = this.clock.run ? ((Date.now() - this.last.at) / 1000) * TICK_HZ : 0;
    return Math.floor(this.last.k + since);
  }

  entity(id: string): Json | undefined {
    return this.entities.get(id);
  }

  /** 目前畫面上顯示的分數（從 g 實體讀取） */
  score(): number {
    return (this.entities.get('g') as unknown as BoardWire | undefined)?.score ?? 0;
  }

  /** 目前這位玩家所在的畫面索引（單畫面關永遠為 0） */
  screenIndex(): number {
    if (!this.terrain || !this.room) return 0;
    const level = levelById(this.room.level)!;
    return this.currentScreen(createScreenLayout(level, this.terrain.map));
  }

  /** 目前整桌客人預告實體（例如 t0） */
  partyWire(key = 't0'): PartyWire | undefined {
    return this.entities.get(key) as unknown as PartyWire | undefined;
  }

  /** 目前場上所有訂單，依訂單鍵排序 */
  orderList(): Array<{ key: string; r: string[]; got: number; party?: number; at?: string; stand?: number }> {
    const out: Array<{ key: string; r: string[]; got: number; party?: number; at?: string; stand?: number }> =
      [];
    for (const [key, value] of this.entities) {
      if (key[0] !== 'o') continue;
      const o = value as unknown as OrderWire;
      out.push({ key, r: o.r, got: o.got, party: o.party, at: o.at, stand: o.stand });
    }
    return out.sort((a, b) => a.key.localeCompare(b.key));
  }

  /** 所有自助餐檯目前的菜色與存量（依工作站 ID 排序） */
  buffetStocks(): Array<{ id: string; dish: string; stock: number; cap: number; next?: string }> {
    if (!this.terrain) return [];
    const out: Array<{ id: string; dish: string; stock: number; cap: number; next?: string }> = [];
    for (const s of this.terrain.map.stations) {
      if (s.kind !== 'buffet') continue;
      const st = this.entities.get(s.id) as unknown as StationWire | undefined;
      if (st?.buf) {
        out.push({
          id: s.id,
          dish: st.buf.dish,
          stock: st.buf.stock,
          cap: st.buf.cap,
          ...(st.buf.next ? { next: st.buf.next } : {}),
        });
      }
    }
    return out.sort((a, b) => a.id.localeCompare(b.id));
  }

  /** 場上客人的唯一鍵集合（點單、走進門中、用餐／續點中、等結帳），用來確認沒有多出或少掉客人 */
  guestSummary(): { orders: string[]; walks: string[]; eatingSeats: string[]; callId: number | null } {
    const orders: string[] = [];
    const walks: string[] = [];
    const eatingSeats: string[] = [];
    for (const [key, value] of this.entities) {
      if (key[0] === 'o') orders.push(key);
      else if (key[0] === 'w') {
        const w = value as unknown as GuestWalkWire;
        walks.push(`${key}:${w.id}`);
      } else if (key[0] === 's') {
        const st = value as unknown as StationWire;
        if (st.eat !== undefined || st.again === 1) eatingSeats.push(key);
      }
    }
    const call = this.entities.get('n') as unknown as CallWire | undefined;
    return {
      orders: orders.sort(),
      walks: walks.sort(),
      eatingSeats: eatingSeats.sort(),
      callId: call?.id ?? null,
    };
  }

  /** 走到指定畫面內一格可走位置（若在另一區則先點門墊過去） */
  async walkToZone(targetScreen: number): Promise<boolean> {
    if (!this.terrain || !this.room) return false;
    const level = levelById(this.room.level)!;
    const layout = createScreenLayout(level, this.terrain.map);
    if (!layout.split) return targetScreen === 0;
    const cur = this.currentScreen(layout);
    if (cur === targetScreen) return true;
    const wire = this.entities.get(`c${this.me}`) as { x?: number; y?: number } | undefined;
    const from =
      wire?.x !== undefined && wire?.y !== undefined
        ? cellOf(this.terrain.map.grid, Math.round(wire.x / 256), Math.round(wire.y / 256))
        : (layout.mats[0] ?? 0);
    const mat = nearestDoorMat(layout, from);
    if (mat === null) return false;
    // 在目前畫面點門墊，遊戲會自動呼叫 stepAcrossMat 讓廚師跨到另一區
    await this.tapCell(mat);
    return true;
  }

  stationOf(kind: string): string | undefined {
    return this.terrain?.map.stations.find((s) => s.kind === kind)?.id;
  }

  async phase(want: RoomState['phase'], timeout = 20_000): Promise<void> {
    await expect.poll(() => this.room?.phase, { timeout }).toBe(want);
  }

  /** 現在這個畫面的鏡頭，和遊戲用同一套公式（含雙畫面偏移） */
  private camera() {
    const v = this.page.viewportSize()!;
    const size = this.turned ? { width: v.height, height: v.width } : v;
    const { grid, byId } = this.terrain!.map;
    const level = levelById(this.room!.level)!;
    const layout = createScreenLayout(level, this.terrain!.map);
    const screenIndex = this.currentScreen(layout);
    const rect = layout.screens[screenIndex] ?? wholeMap(this.terrain!.map);
    const u = Math.min(1.8, Math.max(0.9, Math.min(size.width / 667, size.height / 375)));
    const safe = { top: 0, right: 0, bottom: 0, left: 0 };
    const stands = standsIn(level, rect);
    const { world } = fitScreen(
      size.width,
      size.height,
      u,
      cameraSafe(level, size.width, size.height, u, safe),
      [grid.w, grid.h],
      rect,
      stands,
      SHOP_LEVELS.has(level.id),
    );
    return { world, u, safe, rect, layout, screenIndex, byId, grid };
  }

  /** 工作站在螢幕上的位置 */
  async spot(id: string): Promise<{ x: number; y: number }> {
    const { world, grid, byId } = this.camera();
    const s = byId.get(id)!;
    return project(world, worldX(grid.w, s.x), TOP, worldZ(grid.h, s.y));
  }

  private currentScreen(layout: ReturnType<typeof createScreenLayout>): number {
    if (!layout.split) {
      this.lastScreen = 0;
      return 0;
    }
    const wire = this.entities.get(`c${this.me}`) as { x?: number; y?: number } | undefined;
    if (wire?.x === undefined || wire.y === undefined) return this.lastScreen;
    this.lastScreen = resolveScreen(layout, { x: wire.x / 256, y: wire.y / 256 }, this.lastScreen);
    return this.lastScreen;
  }

  /** 手指點畫面上的一點（轉向玩時換算成實際螢幕座標） */
  private async touch({ x, y }: { x: number; y: number }): Promise<void> {
    this.taps++;
    if (this.turned) await this.page.touchscreen.tap(this.page.viewportSize()!.width - y, x);
    else await this.page.touchscreen.tap(x, y);
  }

  async tapCell(cell: number): Promise<void> {
    const { world, grid } = this.camera();
    await this.touch(project(world, worldX(grid.w, cellX(grid, cell)), 0, worldZ(grid.h, cellY(grid, cell))));
  }

  async tap(id: string): Promise<void> {
    await this.touch(await this.spot(id));
  }

  /** 要點的格子在另一區：改點門墊走過去。回傳有沒有點 */
  private async crossTo(cell: number): Promise<boolean> {
    const { layout, screenIndex } = this.camera();
    const map = this.terrain!.map;
    if (!layout.split) return false;
    const here = resolveScreen(layout, { x: cellX(map.grid, cell), y: cellY(map.grid, cell) }, screenIndex);
    if (here === screenIndex) return false;
    const wire = this.entities.get(`c${this.me}`) as { x?: number; y?: number } | undefined;
    const from =
      wire?.x !== undefined && wire.y !== undefined
        ? cellOf(map.grid, Math.round(wire.x / 256), Math.round(wire.y / 256))
        : cell;
    const mat = nearestDoorMat(layout, from);
    if (mat === null) return false;
    await this.tapCell(mat);
    return true;
  }

  /**
   * 帶位關（1-4～1-6）：點候位客人、帶到桌邊入座，和真人一樣用手指點。
   * 回傳 true = 這一步在帶位，不要再去做菜（會把廚師叫走）。
   */
  private async host(): Promise<boolean> {
    if (!this.terrain || !this.bot || !this.room) return false;
    const level = levelById(this.room.level)!;
    if (level.seating?.mode !== 'player') return false;
    const me = this.entities.get(`c${this.me}`) as unknown as ChefWire | undefined;
    if (!me) return false;
    const walking = Boolean(me.w) && this.tick < arrivalTick(me.w!);
    const groups = hostGroupsOf(this.entities, level, this.tick, this.terrain.map);
    const leading = groups.some((g) => g.by === this.me);
    // 正在走、手上在忙：帶到一半的等走到，還沒帶的先不理客人
    if (leading ? walking : walking || me.g || me.j) return leading;
    const act = this.bot.thinkSeat({
      level,
      map: this.terrain.map,
      tick: this.tick,
      entities: this.entities,
    });
    if (!act) return false;
    if (process.env.E2E_TRACE) console.log(`[${this.me}] ${this.tick} 帶位`, JSON.stringify(act));
    await this.hostTap(act);
    return true;
  }

  private async hostTap(act: HostAct): Promise<void> {
    if (act.do === 'wait') return;
    const { map } = this.terrain!;
    if (act.do === 'lead') {
      // 點客人頭邊的人數牌：接人走過去、放回候位區都是點它
      const level = levelById(this.room!.level)!;
      const group = hostGroupsOf(this.entities, level, this.tick, map).find((g) => g.gid === act.gid);
      if (!group) return;
      const at = cellOf(map.grid, Math.round(group.x), Math.round(group.y));
      if (await this.crossTo(at)) return;
      // 和畫面一樣：只排這一區的客人，牌子才會在同一個位置
      const {
        world,
        u,
        safe,
        rect: [ox, oy, w, h],
      } = this.camera();
      const shown = hostGroupsOf(this.entities, level, this.tick, map).filter((g) => {
        const [x, y] = [Math.round(g.x), Math.round(g.y)];
        return x >= ox && x < ox + w && y >= oy && y < oy + h;
      });
      const laid = layoutHostBadges(shown, world, map, u, safe, act.on ? null : act.gid);
      const b = laid.find((x) => x.gid === act.gid)?.badgeBox;
      if (!b) return;
      await this.touch({ x: b.x + b.w / 2, y: b.y + b.h / 2 });
      return;
    }
    // 走過去和入座都是點那張桌子的椅子（遊戲自己判斷夠不夠近）
    const chair = map.stations.find((s) => s.kind === 'chair' && s.table === act.tid);
    if (!chair) return;
    if (await this.crossTo(chair.cell)) return;
    await this.tap(chair.id);
  }

  /** 想一步、點一下。回傳點了哪個工作站 */
  async cook(skip?: (id: string) => boolean): Promise<string | null> {
    if (this.room?.phase !== 'playing' || !this.clock.run || !this.terrain || !this.bot) return null;
    const wire = this.entities.get('m') as unknown as TerrainWire | undefined;
    if (wire) this.terrain.update(wire, this.tick);
    const level = levelById(this.room.level)!;
    // 只准點特定工作站的呼叫（skip）不帶位
    if (!skip && (await this.host())) return null;
    const id = this.bot.think({
      level,
      map: this.terrain.map,
      tick: this.tick,
      entities: this.entities,
    });
    if (id && !skip?.(id)) {
      if (process.env.E2E_TRACE) {
        const { x, y, h, g } = this.entities.get(`c${this.me}`) as Record<string, unknown>;
        console.log(
          `[${this.me}] ${this.tick} 點 ${id}`,
          JSON.stringify({ x, y, h, g, at: this.entities.get(id) }),
        );
      }
      const layout = createScreenLayout(level, this.terrain.map);
      const screenIndex = this.currentScreen(layout);
      const target = this.terrain.map.byId.get(id);
      if (layout.split && target && !isStationInScreen(layout, screenIndex, target)) {
        const wire = this.entities.get(`c${this.me}`) as { x?: number; y?: number } | undefined;
        const from =
          wire?.x !== undefined && wire.y !== undefined
            ? cellOf(this.terrain.map.grid, Math.round(wire.x / 256), Math.round(wire.y / 256))
            : target.cell;
        const mat = nearestDoorMat(layout, from);
        if (mat !== null) {
          await this.tapCell(mat);
          return id;
        }
      }
      await this.tap(id);
    }
    return id;
  }

  /** 一直做菜，直到這一局結束或 until 成立 */
  async cookUntil(until: () => boolean = () => false, pause = 450): Promise<void> {
    while (this.room && this.room.phase !== 'result' && !until()) {
      await this.cook();
      await this.page.waitForTimeout(pause);
    }
  }

  button = (name: string | RegExp) => this.page.getByRole('button', { name });

  async shot(name: string): Promise<void> {
    await this.page.screenshot({ path: `test-results/shots/${name}.png` });
  }
}

/** 關掉這個測試開過的頁面。留著會在背景繼續畫廚房，拖慢後面的測試 */
export const closeAll = async ({ browser }: { browser: Browser }): Promise<void> => {
  for (const context of browser.contexts()) await context.close();
};

/** 第一位開房、選關，其他人用邀請連結進來 */
export async function gather(cooks: Cook[], level: string): Promise<string> {
  const [host, ...guests] = cooks as [Cook, ...Cook[]];
  await host.page.goto('/');
  await host.button('開房間').tap();
  await host.phase('lobby');
  const { code } = host.room!;
  for (const g of guests) await g.page.goto(`/r/${code}`);
  for (const g of guests) await g.phase('lobby');
  await expect.poll(() => host.room!.seats.length).toBe(cooks.length);
  const def = levelById(level)!;
  await host.button(new RegExp(`^${def.name}，`)).tap();
  await expect.poll(() => host.room!.level).toBe(level);
  for (const g of guests) await g.button('準備').tap();
  return code;
}

export async function startLevel(cooks: Cook[]): Promise<void> {
  await cooks[0]!.button(/^開始/).tap();
  for (const c of cooks) await c.button(/^看好了/).tap({ timeout: 40_000 });
  for (const c of cooks) await c.phase('playing', 40_000);
}

/** 切斷網路：連線中的 WebSocket 也一起斷。回傳「接回來」 */
export async function cut(context: BrowserContext, page: Page): Promise<() => Promise<void>> {
  // 設定跟著這條除錯連線走，接回來要用同一條
  const cdp = await context.newCDPSession(page);
  const set = (offline: boolean) =>
    cdp.send('Network.emulateNetworkConditions', {
      offline,
      latency: 0,
      downloadThroughput: -1,
      uploadThroughput: -1,
    });
  await cdp.send('Network.enable');
  await set(true);
  return async () => {
    await set(false);
    await cdp.detach();
  };
}
