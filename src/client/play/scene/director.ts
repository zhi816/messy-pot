import { signal } from '@preact/signals';
import { cellOf } from '../../../shared/grid.ts';
import { levelById } from '../../../shared/levels/index.ts';
import type { LevelDef } from '../../../shared/levels/types.ts';
import type { Look } from '../../../shared/look.ts';
import type { GameEvent } from '../../../shared/protocol.ts';
import { besideTable, nearHost, pickupCell, tableStandCell } from '../../../shared/sim/escort.ts';
import type { ChefWire, StationWire } from '../../../shared/sim/types.ts';
import { type GameAudio, KitchenCueTracker } from '../../audio/index.ts';
import type { LinkState, Session } from '../../contract.ts';
import { cameraSafe, holdBox, holdShape } from '../model/hold.ts';
import { floatOf } from '../model/hud.ts';
import { type Lesson, type LessonKey, learnedFrom, lessonStep } from '../model/lessons.ts';
import { COIN, heldPic, layOut, levelPics, PhotoQueue, photoSize } from '../model/pictures.ts';
import {
  createScreenLayout,
  crossViaNearestMat,
  nearestStand,
  offScreenAlerts,
  resolveScreen,
  type ScreenLayout,
  screenAfterReconnect,
  shownRect,
  tapInScreen,
} from '../model/screens.ts';
import { hostGroupsOf, tableSeatInfos } from '../model/seating.ts';
import { standsIn, wholeMap } from '../model/seats.ts';
import { mayReveal, ShopLoader, type ShopState } from '../model/shop-load.ts';
import { tapStation } from '../model/takeaway.ts';
import {
  fitChefs,
  fitScreen,
  type Insets,
  LINE_UP,
  PEOPLE,
  type Point,
  project,
  SHOP_LEVELS,
  type Tap,
  type View,
  worldX,
  worldZ,
} from '../model/view.ts';
import { FALLBACK_SHOPS } from '../shops.ts';
import { loadKit } from './assets.ts';
import { Chef } from './chef.ts';
import { homeSet } from './home-set.ts';
import type { Kit } from './kit.ts';
import { badgeHeight } from './kitchen.ts';
import { Overlay, type Person } from './overlay.ts';
import { shotOf } from './pictures.ts';
import { PlayView, podium } from './play-view.ts';
import { SHOP_THUMBS } from './shop-thumbs.ts';
import { type Picture, Stage } from './stage.ts';
import type { Theme } from './theme-model.ts';

/**
 * 決定 3D 畫面現在演哪一幕，並負責唯一的畫格迴圈。
 * 介面（ui/）只告訴它要演什麼，不直接碰 three.js。
 */
export interface Actor {
  seat: number;
  name: string;
  look: Look;
  on: boolean;
}

export type Scene =
  | { kind: 'none' }
  /**
   * 平視站成一排的角色：首頁、換造型、大廳、結算。small：站在小窗口裡，地毯縮到腳邊。
   * shop：首頁和換造型，後面是店裡的牆和地板。
   * spots：結算時分站兩邊，每個人在畫面上的 x；背景換成剛剛的廚房和出餐檯
   */
  | {
      kind: 'chefs';
      actors: readonly Actor[];
      me: number;
      pad: Insets;
      mood?: 'cheer';
      small?: true;
      shop?: true;
      spots?: readonly number[];
    }
  | { kind: 'kitchen'; session: Session; level: LevelDef; u: number; safe: Insets };

/** 中途才來，正在等下一關 */
const waits = (s: Session): boolean => s.room.peek()?.seats.find((x) => x.i === s.me.peek())?.wait === true;

/** 長相跟著店面走的小圖：食物和工具 */
const dressedPics = (level: LevelDef): string[] =>
  levelPics(level, []).filter((key) => key !== COIN && !key.startsWith('star:'));

/** 一個畫格最多拍幾張小圖，或準備模型超過幾毫秒就留到下一格 */
const PER_FRAME = 8;
const PHOTO_MS = 8;
/** 切回分頁時不要一次跳一大段動畫 */
const MAX_DT = 0.05;
/** 模型載這麼久還沒好就顯示重試 */
const SLOW_LOAD_MS = 30_000;

export class Director {
  /** 模型載好了沒；failed 可以按重試 */
  readonly state = signal<'loading' | 'ready' | 'failed'>('loading');
  /** 模型載了多少，0–1 */
  readonly progress = signal(0);
  /** 小圖：名字見 model/pictures.ts。拍好一張更新一次 */
  readonly icons = signal<ReadonlyMap<string, Picture>>(new Map());

  private readonly stage: Stage;
  private readonly overlay: Overlay;
  private readonly cues = new KitchenCueTracker();
  private kit: Kit | null = null;
  private readonly kitReady: Promise<Kit>;
  private gotKit!: (kit: Kit) => void;
  private scene: Scene = { kind: 'none' };
  private play: PlayView | null = null;
  /** 廚房已經用對的樣子畫好，可以露出來；沒好以前介面蓋著載入卡 */
  readonly kitchenReady = signal(false);
  /** 店面下載狀態變了就加一，介面靠它重畫 */
  private readonly shopTick = signal(0);
  private readonly shops = new ShopLoader<Theme>(
    (id) => this.fetchShop(id),
    () => this.shopChanged(),
  );
  private themeMod: typeof import('./theme.ts') | null = null;
  /** 每一關的店面抓了幾個模型檔 */
  private readonly fetched = new Map<string, { done: number; total: number }>();
  /** 廚房從什麼時候開始蓋著；null 是沒蓋 */
  private coveredAt: number | null = null;
  /** 房間現在選的關卡：店面要先下載、要留著 */
  private wanted: string | null = null;
  private playing: { session: Session; level: string } | null = null;
  private readonly line = new Map<number, Chef>();
  private rug: ReturnType<Stage['mesh']> | null = null;
  /** 首頁和換造型後面的小場景 */
  private home: ReturnType<Stage['group']> | null = null;
  private view: View | null = null;
  private localView: View | null = null;
  private layout: ScreenLayout | null = null;
  private screenIndex = 0;
  private prevLink: LinkState | null = null;
  /** 本機帶位選取的候位組 ID（不送給別人） */
  /** 這次開著遊戲、自己親手做過的玩法：教學不再講（問題 83） */
  private readonly learned = new Set<LessonKey>();
  private readonly pictures = new Map<string, HTMLImageElement>();
  private readonly queue = new PhotoQueue();
  /** 食物和工具的小圖是用哪間店拍的；'' 是沒有新店面的樣子 */
  private readonly takenWith = new Map<string, string>();
  private unlisten: (() => void)[] = [];
  private last = 0;
  private frame = 0;
  private spin = 0;

  constructor(
    private readonly canvas: HTMLCanvasElement,
    private readonly paper: HTMLCanvasElement,
    private readonly audio: GameAudio,
  ) {
    this.kitReady = new Promise((done) => {
      this.gotKit = done;
    });
    this.stage = new Stage(canvas);
    this.overlay = new Overlay(paper);
    this.overlay.icons = this.pictures;
    // 有新店面的關卡，縮圖先放好那間店的照片，不用等模型、也不拍舊小場景（問題 25）
    const thumbs = new Map<string, Picture>();
    for (const [id, url] of Object.entries(SHOP_THUMBS)) {
      thumbs.set(`scene:${id}`, { url, ratio: 1.5 });
      const image = new Image();
      image.src = url;
      this.pictures.set(`scene:${id}`, image);
    }
    this.icons.value = thumbs;
    void this.load();
    this.frame = requestAnimationFrame(this.loop);
  }

  async load(): Promise<void> {
    this.state.value = 'loading';
    const give = (state: 'ready' | 'failed') => {
      if (this.state.peek() !== 'ready') this.state.value = state;
    };
    // 下載卡住時瀏覽器可能一直不報錯：先讓人按重試，原本那次之後載完了也照樣能用
    const slow = setTimeout(() => give('failed'), SLOW_LOAD_MS);
    try {
      const kit = await loadKit((part) => {
        if (part > this.progress.peek()) this.progress.value = part;
      });
      if (this.kit) return;
      this.kit = kit;
      this.gotKit(kit);
      give('ready');
      this.show(this.scene);
    } catch {
      give('failed');
    } finally {
      clearTimeout(slow);
    }
  }

  /** 換一幕，或更新同一幕的內容（換造型、有人進房、轉螢幕） */
  show(next: Scene): void {
    if (next.kind !== this.scene.kind) this.overlay.clear();
    this.scene = next;
    // 瀏覽器實測逐格檢查用：現在演哪一幕、廚房畫的是哪間店
    this.canvas.dataset.scene = next.kind;
    // 廚房還沒擺出來（模型、店面沒到）就先蓋著
    if (next.kind === 'kitchen' && !this.play) this.cover(true);
    // 模型還沒到也先把背景擺好
    const counter = next.kind === 'chefs' && next.spots !== undefined;
    this.canvas.classList.toggle('counter', counter);
    this.canvas.classList.toggle('shop', next.kind === 'chefs' && next.shop === true);
    if (next.kind === 'chefs' && next.shop) this.buildHome();
    else this.clearHome();
    if (!this.kit) {
      this.fit();
      return;
    }
    // 收掉廚房以前先拍一張，結算時放在後面
    if (counter && this.play) this.stage.keepView();
    if (next.kind !== 'kitchen') {
      this.endPlay();
      this.cover(false);
    }
    if (next.kind !== 'chefs') this.clearLine();
    if (next.kind === 'chefs') this.lineUp(next);
    if (next.kind === 'kitchen') this.enterKitchen(next);
    this.fit();
  }

  /** 角色轉一圈的角度（弧度），換造型時用手指撥 */
  turn(by: number): void {
    this.spin += by;
  }

  fit(): void {
    const { clientWidth: w, clientHeight: h } = this.canvas;
    if (w === 0 || h === 0) return;
    const s = this.scene;
    if (s.kind === 'chefs') {
      this.view = fitChefs(w, h, s.pad, s.spots ? 1 : Math.max(1, s.actors.length));
      this.localView = null;
      this.stage.look(this.view, s.spots ? 4 : 2.4);
    } else if (s.kind === 'kitchen' && this.play) {
      const { grid } = this.play.map;
      const rect = this.layout?.screens[this.screenIndex] ?? wholeMap(this.play.map);
      this.play.showZone(this.screenIndex);
      this.play.fit(h, rect);
      const stands = standsIn(s.level, rect);
      const { local, world } = fitScreen(
        w,
        h,
        s.u,
        cameraSafe(s.level, w, h, s.u, s.safe),
        [grid.w, grid.h],
        rect,
        stands,
        SHOP_LEVELS.has(s.level.id),
      );
      this.localView = local;
      this.view = world;
      this.stage.look(world, Math.hypot(grid.w, grid.h) * 0.42);
    }
  }

  /** 現在該教哪一步（問題 83）；畫面上的提示字和框選都看這個 */
  lesson(): Lesson | null {
    const s = this.scene;
    if (s.kind !== 'kitchen' || !this.play || waits(s.session)) return null;
    return lessonStep({
      entities: s.session.entities,
      level: s.level,
      map: this.play.map,
      me: s.session.me.peek(),
      learned: this.learned,
    });
  }

  /** 點到客人本人或他的泡泡：走去他那裡（外帶走到出餐口），不要當成點後面的地板（問題 86） */
  private tapGuest(at: Point): boolean {
    const s = this.scene;
    if (s.kind !== 'kitchen' || !this.play || !this.view || !this.layout) return false;
    const { map } = this.play;
    const { entities } = s.session;
    const shown = shownRect(this.layout, this.screenIndex, this.play.zoned);
    const under = tapInScreen(this.view, this.layout, this.screenIndex, at, shown);
    const rect = this.layout.screens[this.screenIndex] ?? wholeMap(map);
    const id = tapStation(
      this.view,
      s.level,
      map,
      rect,
      entities,
      at,
      under?.do === 'use' ? under.station : undefined,
      this.overlay.hitBubble(at),
    );
    if (!id) return false;
    s.session.interact(id);
    return true;
  }

  /** 走最近的門或樓梯到另一區（點另一區提示牌、點「點樓梯去2F」那行字） */
  crossOver(): boolean {
    const s = this.scene;
    if (s.kind !== 'kitchen' || !this.play || !this.layout?.split || waits(s.session)) return false;
    const me = s.session.me.peek();
    const mine = s.session.chefs().find((c) => c.seat === me);
    const { grid } = this.play.map;
    const from = mine
      ? cellOf(grid, Math.round(mine.x), Math.round(mine.y))
      : (this.play.map.spawns[me] ?? 0);
    const dest = crossViaNearestMat(this.layout, from, this.screenIndex);
    if (dest === null) return false;
    s.session.moveTo(dest);
    this.play.tapped(dest);
    return true;
  }

  /** 手指點在畫布上的一點（相對畫布左上角）。回傳有沒有點到東西 */
  tap(at: Point): boolean {
    const s = this.scene;
    if (s.kind !== 'kitchen' || !this.play || !this.view || waits(s.session)) return false;
    if (!this.kitchenReady.peek()) return false;
    const { layout } = this;
    const { grid } = this.play.map;
    if (layout?.split && this.overlay.hitAlert(at) && this.crossOver()) return true;
    if (s.level.seating?.mode === 'player' && this.tapHost(s.session, s.level, at)) return true;
    if (this.tapGuest(at)) return true;
    if (!layout) return false;
    const shown = shownRect(layout, this.screenIndex, this.play.zoned);
    const hit = tapInScreen(this.view, layout, this.screenIndex, at, shown);
    if (!hit) {
      // 其他情況一定要有反應：走到最近能站的地方（問題 79）
      const cell = nearestStand(this.view, layout, at, shown);
      if (cell === null) return false;
      const me = s.session.me.peek();
      const mine = s.session.chefs().find((c) => c.seat === me);
      // 本來就站在那裡：不再送一次，免得打斷手上在做的事
      const there = mine && !mine.moving && cellOf(grid, Math.round(mine.x), Math.round(mine.y)) === cell;
      if (!there) s.session.moveTo(cell);
      this.play.tapped(cell);
      return true;
    }
    if (s.level.seating?.mode === 'player' && this.tapTable(s.session, s.level, hit)) return true;
    if (hit.do === 'use') s.session.interact(hit.station.id);
    else {
      s.session.moveTo(hit.cell);
      this.play.tapped(hit.cell);
    }
    return true;
  }

  /** 請它拍這些小圖（拍過的會略過），每個畫格拍幾張。soon：現在沒有要用，先準備著 */
  want(keys: Iterable<string>, soon = false): void {
    for (const key of keys) {
      // 新店面的縮圖是先拍好的照片（shop-thumbs.ts），不要再用舊模型拍一張蓋掉
      if (key.startsWith('scene:') && SHOP_THUMBS[key.slice(6)]) continue;
      this.queue.want(key, soon);
    }
  }

  // ───────── 新店面 ─────────
  /** 房間選好這一關就先下載它的店面，不用等開始 */
  prepare(level: string): void {
    this.wanted = level;
    if (SHOP_LEVELS.has(level)) this.shops.want(level);
    this.tidy();
  }

  /** 介面用：這一關的店面好了沒（沒有新店面的關卡一直是 ready；重設計店面失敗時退回簡單畫面照玩） */
  shopState(level: string): ShopState {
    void this.shopTick.value;
    if (!SHOP_LEVELS.has(level)) return 'ready';
    const state = this.shops.state(level) ?? 'loading';
    if (FALLBACK_SHOPS.has(level) && state === 'failed') return 'ready';
    return state;
  }

  /** 介面用：抓了幾個檔，給真的進度條 */
  shopProgress(level: string): { done: number; total: number } | undefined {
    void this.shopTick.value;
    return this.fetched.get(level);
  }

  /** 結算時先把下一關的店面檔抓進快取；失敗就算了，進關時再抓 */
  preload(level: string): void {
    if (!SHOP_LEVELS.has(level) || this.shops.state(level)) return;
    import('./theme.ts').then((m) => m.preloadShop(level)).catch(() => {});
  }

  retryShop(level: string): void {
    // 程式檔載失敗只能重開網頁；網址上有房號，會回到同一個房間
    if (this.shops.retry(level)) location.reload();
  }

  private async fetchShop(id: string): Promise<Theme> {
    const kit = await this.kitReady;
    this.themeMod = await import('./theme.ts');
    const theme = await this.themeMod.loadTheme(kit, levelById(id)!, (done, total) => {
      this.fetched.set(id, { done, total });
      this.shopTick.value++;
    });
    // 地圖和店面對不起來：寧可停在「再試一次」，不畫舊店面
    if (!theme) throw new Error(`shop ${id} does not match its level map`);
    return theme;
  }

  private shopChanged(): void {
    this.shopTick.value++;
    if (this.scene.kind === 'kitchen') this.show(this.scene);
    this.tidy();
  }

  /** 放掉用不到的店面（下載中的先留著），共用模型由 theme.ts 保留 */
  private tidy(): void {
    const keep = new Set<string>();
    if (this.wanted) keep.add(this.wanted);
    if (this.playing) keep.add(this.playing.level);
    this.shops.keepOnly(keep);
    for (const id of this.shops.ids()) keep.add(id);
    this.themeMod?.releaseOtherShops(keep);
  }

  /** 把廚房藏起來或露出來 */
  private cover(on: boolean): void {
    if (!on) this.coveredAt = null;
    else this.coveredAt ??= performance.now();
    this.kitchenReady.value = !on;
    this.canvas.classList.toggle('dressing', on);
    this.paper.classList.toggle('dressing', on);
  }

  /** 食物和工具的小圖要和場上的模型一樣，拍的時候不是這間店就重拍 */
  private retake(level: LevelDef): void {
    const now = this.play?.theme ? level.id : '';
    for (const key of dressedPics(level)) {
      const had = this.takenWith.get(key);
      if (had !== undefined && had !== now) this.queue.retake(key);
    }
  }

  /** 有小圖不是照現在的樣子拍的；沒有新店面的關卡第一次進來不算，照舊邊玩邊拍 */
  private picsStale(level: LevelDef): boolean {
    const now = this.play?.theme ? level.id : '';
    return dressedPics(level).some((key) => {
      const had = this.takenWith.get(key);
      return had !== now && (now !== '' || had !== undefined);
    });
  }

  /** 小圖都對了，而且現在掀開不會讓載入卡閃一下 */
  private revealIfReady(level: LevelDef): void {
    if (this.kitchenReady.peek() || this.picsStale(level)) return;
    if (this.coveredAt !== null && !mayReveal(performance.now() - this.coveredAt)) return;
    this.cover(false);
  }

  private lineUp(s: Extract<Scene, { kind: 'chefs' }>): void {
    if (!this.rug) {
      this.rug = this.stage.mesh(podium('#f3e8d1', '#a9bca4'));
      this.stage.scene.add(this.rug);
    }
    // 結算的背景是 styles.css 的 #stage.counter，這裡留透明；首頁有自己的小場景
    this.stage.mood(s.spots || s.shop ? null : '#e9ecdf', '#fff0dc');
    this.rug.visible = s.actors.length > 0 && !s.spots && !s.shop;
    this.rug.scale.setScalar(s.small ? 0.28 : 1);
    const wanted = new Set(s.actors.map((a) => a.seat));
    for (const [seat, chef] of this.line) {
      if (wanted.has(seat)) continue;
      chef.dispose();
      this.line.delete(seat);
    }
    for (const a of s.actors) {
      const chef = this.line.get(a.seat);
      if (chef) chef.wear(a.look);
      else {
        const made = new Chef(this.stage, this.kit!, a.look);
        this.stage.scene.add(made.root);
        made.jump();
        this.line.set(a.seat, made);
      }
    }
  }
  /** 小場景不用等模型下載：網頁一開就先畫出來，角色好了再站進去 */
  private buildHome(): void {
    if (this.home) return;
    const { stage } = this;
    const set = homeSet();
    this.home = stage.group(stage.mesh(set.solid), stage.mesh(set.flat, stage.outside, false));
    stage.scene.add(this.home);
    stage.mood(null, '#fff0dc');
  }
  private clearHome(): void {
    this.home?.removeFromParent();
    for (const m of this.home?.children ?? []) (m as ReturnType<Stage['mesh']>).geometry.dispose();
    this.home = null;
  }
  private clearLine(): void {
    for (const chef of this.line.values()) chef.dispose();
    this.line.clear();
    this.rug?.removeFromParent();
    this.rug?.geometry.dispose();
    this.rug = null;
    this.spin = 0;
  }

  // ───────── 廚房 ─────────
  private enterKitchen(s: Extract<Scene, { kind: 'kitchen' }>): void {
    const map = s.session.map.peek();
    if (!map) return;
    this.wanted = s.level.id;
    let theme: Theme | undefined;
    if (SHOP_LEVELS.has(s.level.id)) {
      this.shops.want(s.level.id);
      theme = this.shops.get(s.level.id);
      const failedFallback = FALLBACK_SHOPS.has(s.level.id) && this.shops.state(s.level.id) === 'failed';
      // 店面還沒到：什麼都不畫，下載好了 shopChanged 會再進來一次；重設計店面若失敗則退回簡單畫面照常遊玩
      if (!theme && !failedFallback) {
        this.endPlay();
        this.cover(true);
        this.overlay.clear();
        this.tidy();
        return;
      }
    }
    if (this.play?.map !== map || this.playing?.session !== s.session) {
      this.endPlay();
      this.play = new PlayView(this.stage, this.kit!, s.level, map, theme);
      this.canvas.dataset.shop = theme ? s.level.id : '';
      // 小圖還不是這間店的樣子就先蓋著，重拍完、畫好一格再露出來；都備好了（重連、再玩一次）直接露出來
      if (this.picsStale(s.level)) this.cover(true);
      else this.revealIfReady(s.level);
      this.cues.reset();
      this.cues.bind(s.level, map);
      this.layout = createScreenLayout(s.level, map);
      const me = s.session.me.peek();
      const mine = s.session.chefs().find((c) => c.seat === me);
      const spawn = map.spawns[me];
      const at = mine
        ? { x: mine.x, y: mine.y }
        : spawn !== undefined
          ? { x: spawn % map.grid.w, y: Math.floor(spawn / map.grid.w) }
          : null;
      this.screenIndex = at ? screenAfterReconnect(this.layout, at) : 0;
      this.prevLink = s.session.link.peek();
      this.playing = { session: s.session, level: s.level.id };
      this.tidy();
      this.unlisten = [
        s.session.onEvent((e) => this.happened(e)),
        s.session.onEmote((seat, id) => {
          this.overlay.emote(seat, id);
          const who = s.session.room.peek()?.seats.find((x) => x.i === seat)?.look.who;
          this.audio.emote(id, who ?? 1);
        }),
        s.session.link.subscribe((next) => {
          if (this.prevLink === 'reconnecting' && next === 'online' && this.layout && this.play) {
            this.audio.suppressEntrance?.(600);
            this.cues.suppress(performance.now() / 1000 + 0.6);
            const curMe = s.session.me.peek();
            const curMine = s.session.chefs().find((c) => c.seat === curMe);
            if (curMine) {
              this.screenIndex = screenAfterReconnect(this.layout, { x: curMine.x, y: curMine.y });
            }
            this.fit();
          }
          this.prevLink = next;
        }),
      ];
    }
    const seats = s.session.room.peek()?.seats ?? [];
    for (const seat of seats) this.play.dress(seat.i, seat.look);
    this.retake(s.level);
    this.want(
      levelPics(
        s.level,
        seats.map((seat) => seat.look),
      ),
    );
  }
  private endPlay(): void {
    for (const stop of this.unlisten) stop();
    this.unlisten = [];
    this.play?.dispose();
    this.play = null;
    this.playing = null;
    this.layout = null;
    this.localView = null;
    this.screenIndex = 0;
    this.prevLink = null;
    this.cues.reset();
    this.audio.ambience({ chopping: 0, washing: 0, pan: 0, oven: 0, fryer: 0, fire: 0 });
  }

  /** 自己正在帶的那一組，和自己現在（預測的）位置 */
  private escort(session: Session, level: LevelDef) {
    const me = session.me.peek();
    const chefs = session.chefs();
    const chef = chefs.find((c) => c.seat === me);
    const groups = hostGroupsOf(session.entities, level, session.tick(), this.play!.map, chefs);
    return { chef, groups, mine: groups.find((g) => g.by === me) };
  }

  /** 點候位客人（走過去接）、自己帶的客人（放回去），或桌上的「帶到這裡」 */
  private tapHost(session: Session, level: LevelDef, at: Point): boolean {
    const { chef, groups, mine } = this.escort(session, level);
    if (!chef) return false;
    const prompt = mine?.spots ? this.overlay.hitSeatPrompt(at) : null;
    if (mine && prompt !== null) {
      session.seatGroup(mine.gid, prompt);
      return true;
    }
    const gid = this.overlay.hitHostGroup(at);
    const group = gid === null ? undefined : groups.find((g) => g.gid === gid);
    if (!group) return false;
    if (group === mine) {
      // 跟著走的時候，牌子底下如果是桌子或工作台，以桌子、工作台為準
      const under =
        this.view && this.layout && this.play
          ? tapInScreen(
              this.view,
              this.layout,
              this.screenIndex,
              at,
              shownRect(this.layout, this.screenIndex, this.play.zoned),
            )
          : null;
      if (group.spots && under?.do === 'use') return false;
      session.lead(group.gid, false);
      return true;
    }
    const host = level.seating!.host![group.slot]!;
    // 別人在帶：照樣送出去，伺服器回「別人正在帶這一組」
    if (group.by === undefined && !nearHost(chef.x, chef.y, host[0], host[1], 1)) {
      const cell = pickupCell(this.play!.map, chef, host);
      session.moveTo(cell);
      this.play!.tapped(cell);
    }
    session.lead(group.gid, true);
    return true;
  }

  /** 帶著客人時點桌子：夠近就入座，空桌太遠就走過去。其他情況照平常的點擊 */
  private tapTable(session: Session, level: LevelDef, hit: Exclude<Tap, null>): boolean {
    const { chef, mine } = this.escort(session, level);
    if (!chef || !mine?.spots || hit.do !== 'use' || hit.station.table === undefined) return false;
    const tid = hit.station.table;
    const info = tableSeatInfos(level, this.play!.map, session.entities, mine.sz).find((t) => t.tid === tid);
    // 髒桌、有人坐的桌子：收碗盤、上菜照舊
    if (!info || info.status !== 'free') return false;
    if (besideTable(this.play!.map, chef.x, chef.y, tid)) {
      // 坐不下也送出去，讓伺服器說原因
      session.seatGroup(mine.gid, tid);
      return true;
    }
    const cell = tableStandCell(this.play!.map, chef, tid);
    if (cell === null) return false;
    session.moveTo(cell);
    this.play!.tapped(cell);
    return true;
  }

  private happened(e: GameEvent): void {
    const { play } = this;
    if (!play || !this.playing) return;
    const s = e.id ? play.map.byId.get(e.id) : undefined;
    this.cues.noteEvent(e);
    const known = learnedFrom(e, s, this.playing.session.me.peek(), play.level);
    if (known) this.learned.add(known);
    this.audio.event(e, this.playing.session.me.peek(), {
      ...(s ? { stationKind: s.kind, ...(s.item ? { stationItem: s.item } : {}) } : {}),
      container: play.level.container,
    });
    if (e.e === 'guest') play.openDoor();
    if (e.seat !== undefined && (e.e === 'serve' || e.e === 'collect' || e.e === 'cut'))
      play.chef(e.seat)?.jump();
    const float = floatOf(e);
    if (float && s) {
      const { w, h } = play.map.grid;
      this.overlay.float(float.text, float.good, worldX(w, s.x), badgeHeight(s) + 0.1, worldZ(h, s.y));
    }
  }

  // ───────── 畫格 ─────────
  private readonly loop = (now: number): void => {
    this.frame = requestAnimationFrame(this.loop);
    const dt = Math.min(MAX_DT, (now - this.last) / 1000);
    this.last = now;
    if (dt <= 0) return;
    if (!this.kit) {
      if (this.home) this.stage.render();
      return;
    }
    const { scene: s } = this;
    if (s.kind === 'chefs') this.drawLine(s, dt);
    else if (s.kind === 'kitchen' && this.play) this.drawKitchen(s, dt);
    else return;
    this.photograph();
    this.stage.render();
    if (s.kind === 'kitchen') this.revealIfReady(s.level);
  };

  private drawLine(s: Extract<Scene, { kind: 'chefs' }>, dt: number): void {
    const n = s.actors.length;
    const people: Person[] = [];
    const { view } = this;
    const from = view ? project(view, 0, 0.5, 0).x : 0;
    const metre = view ? project(view, 1, 0.5, 0).x - from : 1;
    s.actors.forEach((a, i) => {
      const spot = s.spots?.[i];
      const x = spot === undefined ? (i - (n - 1) / 2) * LINE_UP : (spot - from) / metre;
      this.line.get(a.seat)?.update(dt, {
        x,
        z: 0,
        yaw: spot !== undefined ? -Math.sign(x) * 0.3 : n === 1 ? this.spin + 0.15 : -x * 0.18,
        moving: false,
        carrying: false,
        act: s.mood ?? null,
      });
      if (a.name) people.push({ seat: a.seat, name: a.name, x, z: 0, on: a.on });
    });
    if (this.view) this.overlay.drawLineUp(this.view, people, s.me, dt, LINE_UP);
  }

  private drawKitchen(s: Extract<Scene, { kind: 'kitchen' }>, dt: number): void {
    const play = this.play!;
    const { session } = s;
    const tick = session.tick();
    const me = session.me.peek();
    const chefs = session.chefs();
    const room = session.room.peek();
    if (this.layout?.split) {
      const mine = chefs.find((c) => c.seat === me);
      if (mine) {
        const next = resolveScreen(this.layout, { x: mine.x, y: mine.y }, this.screenIndex);
        if (next !== this.screenIndex) {
          this.screenIndex = next;
          this.fit();
        }
      }
    }
    play.update({
      dt,
      tick,
      chefs,
      entities: session.entities,
      terrain: session.terrain.peek(),
      me,
    });
    if (!this.view) return;
    const people: Person[] = [];
    for (const seat of room?.seats ?? []) {
      play.chef(seat.i)?.fade(!seat.on);
      const at = play.headOf(seat.i);
      const held = (session.entities.get(`c${seat.i}`) as unknown as ChefWire | undefined)?.h;
      const holds = held ? heldPic(held, s.level) : undefined;
      if (at) people.push({ seat: seat.i, name: seat.name, on: seat.on, look: seat.look, holds, ...at });
    }
    const { entities } = session;
    const holding = people.some((p) => p.seat === me && p.holds);
    const hold = holding
      ? holdBox(
          this.view.width,
          s.u,
          s.safe,
          holdShape(s.level, this.view.width, this.view.height, s.u, s.safe),
        )
      : undefined;
    const rect = this.layout?.screens[this.screenIndex] ?? wholeMap(play.map);
    const alerts = this.layout?.split
      ? offScreenAlerts(this.layout, entities, tick, me, this.screenIndex)
      : [];
    this.overlay.draw({
      dt,
      tick,
      view: this.view,
      localView: this.localView ?? this.view,
      rect,
      tall: play.theme?.tall,
      size: PEOPLE,
      alerts,
      hold,
      away: play.awayGuests,
      marks: this.lesson()?.marks ?? [],
      chefs,
      level: s.level,
      map: play.map,
      entities,
      people,
      me,
      waits: waits(session),
      u: s.u,
      safe: s.safe,
    });
    this.noise(session, play, dt, tick, chefs, me);
  }

  private noise(
    session: Session,
    play: PlayView,
    dt: number,
    tick: number,
    chefs: ReturnType<Session['chefs']>,
    me: number,
  ): void {
    const room = session.room.peek();
    const playing = room?.phase === 'playing' && !room?.pause;
    const n = { chopping: 0, washing: 0, pan: 0, oven: 0, fryer: 0, fire: 0 };
    if (playing) {
      for (const s of play.map.stations) {
        const wire = session.entities.get(s.id) as StationWire | undefined;
        if (!wire) continue;
        if (wire.fire) n.fire++;
        else if (wire.cook?.k !== undefined) {
          if (s.item === 'bake') n.oven++;
          else if (s.item === 'fry') n.fryer++;
          else n.pan++;
        }
        if (wire.w?.k === undefined || wire.fire) continue;
        if (s.kind === 'board') n.chopping++;
        if (s.kind === 'sink') n.washing++;
      }
    }
    this.audio.ambience(n);
    const mine = chefs.find((c) => c.seat === me);
    const cues = this.cues.update({
      entities: session.entities,
      tick,
      nowSec: performance.now() / 1000,
      dt,
      playing,
      myMoving: Boolean(mine?.moving),
    });
    for (const cue of cues) {
      if (cue.name === 'step') this.audio.step?.(cue.parity);
      else this.audio.ui(cue.name);
    }
  }

  private photograph(): void {
    const { kit, queue, stage } = this;
    if (!kit || queue.size === 0) return;
    const sizes = queue.next(PER_FRAME).map(photoSize);
    const { w, h } = stage.room(sizes[0]![0], sizes[0]![1]);
    const taken: string[] = [];
    const theme = this.play?.theme;
    const dressed = new Set(this.play ? dressedPics(this.play.level) : []);
    const shop = theme ? this.play!.level.id : '';
    const { takenWith } = this;
    const started = performance.now();
    const jobs = function* () {
      for (const box of layOut(sizes, w, h)) {
        if (taken.length > 0 && performance.now() - started > PHOTO_MS) return;
        const key = queue.take();
        taken.push(key);
        const worn = dressed.has(key);
        takenWith.set(key, worn ? shop : '');
        yield { shot: shotOf(worn && theme ? theme.kit : kit, key), box };
      }
    };
    const icons = new Map(this.icons.peek());
    for (const [i, picture] of stage.photos(jobs()).entries()) {
      const image = new Image();
      image.src = picture.url;
      this.pictures.set(taken[i]!, image);
      icons.set(taken[i]!, picture);
    }
    this.icons.value = icons;
  }

  dispose(): void {
    cancelAnimationFrame(this.frame);
    this.endPlay();
    this.clearLine();
    this.shops.clear();
    this.themeMod?.releaseOtherShops(null);
  }
}
