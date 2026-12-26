import { signal } from '@preact/signals';
import { cellOf } from '../../../shared/grid.ts';
import type { LevelDef } from '../../../shared/levels/types.ts';
import type { Look } from '../../../shared/look.ts';
import type { GameEvent } from '../../../shared/protocol.ts';
import type { ChefWire, StationWire } from '../../../shared/sim/types.ts';
import { type GameAudio, KitchenCueTracker } from '../../audio/index.ts';
import type { LinkState, Session } from '../../contract.ts';
import { holdBox, holdShape } from '../model/hold.ts';
import { floatOf } from '../model/hud.ts';
import { COIN, heldPic, layOut, levelPics, PhotoQueue, photoSize } from '../model/pictures.ts';
import {
  createScreenLayout,
  crossViaNearestMat,
  isStationInScreen,
  offScreenAlerts,
  resolveScreen,
  resolveTapCell,
  type ScreenLayout,
  screenAfterReconnect,
} from '../model/screens.ts';
import { standsIn, wholeMap } from '../model/seats.ts';
import {
  fitChefs,
  fitScreen,
  type Insets,
  LINE_UP,
  PEOPLE,
  type Point,
  pick,
  project,
  SHOP_LEVELS,
  type View,
  worldX,
  worldZ,
} from '../model/view.ts';
import { loadKit } from './assets.ts';
import { Chef } from './chef.ts';
import { homeSet } from './home-set.ts';
import type { Kit } from './kit.ts';
import { badgeHeight } from './kitchen.ts';
import { Overlay, type Person } from './overlay.ts';
import { shotOf } from './pictures.ts';
import { PlayView, podium } from './play-view.ts';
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
  private scene: Scene = { kind: 'none' };
  private play: PlayView | null = null;
  /** 每一關的新店面：還在下載就是沒有，下載不到或沒有新店面是 null */
  private readonly themes = new Map<string, Theme | null>();
  private readonly fetching = new Set<string>();
  private themeMod: typeof import('./theme.ts') | null = null;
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
  private readonly pictures = new Map<string, HTMLImageElement>();
  private readonly queue = new PhotoQueue();
  /** 用新模型拍的小圖；換到別的關要用舊的重拍 */
  private themedPics = new Set<string>();
  private unlisten: (() => void)[] = [];
  private last = 0;
  private frame = 0;
  private spin = 0;

  constructor(
    private readonly canvas: HTMLCanvasElement,
    paper: HTMLCanvasElement,
    private readonly audio: GameAudio,
  ) {
    this.stage = new Stage(canvas);
    this.overlay = new Overlay(paper);
    this.overlay.icons = this.pictures;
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
    if (next.kind !== 'kitchen') this.endPlay();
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
        s.safe,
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

  /** 手指點在畫布上的一點（相對畫布左上角）。回傳有沒有點到東西 */
  tap(at: Point): boolean {
    const s = this.scene;
    if (s.kind !== 'kitchen' || !this.play || !this.view || waits(s.session)) return false;
    const { layout } = this;
    const { grid } = this.play.map;
    if (layout?.split && this.overlay.hitAlert(at)) {
      const me = s.session.me.peek();
      const mine = s.session.chefs().find((c) => c.seat === me);
      const from = mine
        ? cellOf(grid, Math.round(mine.x), Math.round(mine.y))
        : (this.play.map.spawns[me] ?? 0);
      const dest = crossViaNearestMat(layout, from, this.screenIndex);
      if (dest !== null) {
        s.session.moveTo(dest);
        this.play.tapped(dest);
        return true;
      }
    }
    const hit = pick(this.view, this.play.map, at, layout?.matSet);
    if (!hit) return false;
    if (hit.do === 'use') {
      if (layout?.split && !isStationInScreen(layout, this.screenIndex, hit.station)) return false;
      s.session.interact(hit.station.id);
    } else {
      const dest = layout ? resolveTapCell(layout, hit.cell, this.screenIndex) : hit.cell;
      if (dest === null) return false;
      s.session.moveTo(dest);
      this.play.tapped(dest);
    }
    return true;
  }

  /** 請它拍這些小圖（拍過的會略過），每個畫格拍幾張。soon：現在沒有要用，先準備著 */
  want(keys: Iterable<string>, soon = false): void {
    for (const key of keys) this.queue.want(key, soon);
  }

  // ───────── 一排角色 ─────────
  /**
   * 進到有新店面的關卡時才下載那些檔案。
   * 下載好以前先用舊的樣子，一樣可以玩；下載不到就一直用舊的，下次進關再試。
   */
  private dressUp(level: LevelDef, map: PlayView['map']): Theme | undefined {
    const ready = this.themes.get(level.id);
    if (ready !== undefined) return ready ?? undefined;
    if (!SHOP_LEVELS.has(level.id) || this.fetching.has(level.id)) return undefined;
    this.fetching.add(level.id);
    import('./theme.ts')
      .then((m) => {
        this.themeMod = m;
        return m.loadTheme(this.kit!, level);
      })
      .then((theme) => {
        this.fetching.delete(level.id);
        this.themes.set(level.id, theme);
        if (this.scene?.kind === 'kitchen' && this.play?.map === map) {
          if (theme) this.redress(theme);
          // 等新店面已經換上畫面（或確定沒有新店面）之後，才放掉上一間店
          this.releaseOtherThemes(level.id);
        } else if (this.scene?.kind === 'kitchen' && this.playing && this.playing.level !== level.id) {
          // 下載回來前玩家已經切去別的關：只丟掉這一份過期的店面，等當前關顯示完成後再清舊店
          if (!SHOP_LEVELS.has(this.playing.level) || this.themes.has(this.playing.level)) {
            this.releaseOtherThemes(this.playing.level);
          } else {
            this.themes.delete(level.id);
            const keep = new Set<string>([this.playing.level, ...this.themes.keys(), ...this.fetching]);
            this.themeMod?.releaseOtherShops(keep);
          }
        }
      })
      .catch((error) => console.warn('new shop models did not load', error))
      .finally(() => this.fetching.delete(level.id));
    return undefined;
  }
  /** 放掉除了 keepLevelId（以及還在下載中關卡）以外的店面快取，共用模型由 theme.ts 保留 */
  private releaseOtherThemes(keepLevelId: string): void {
    const keep = new Set<string>([keepLevelId, ...this.fetching]);
    for (const id of [...this.themes.keys()]) {
      if (!keep.has(id)) this.themes.delete(id);
    }
    this.themeMod?.releaseOtherShops(keep);
  }
  /** 同一局換上新的店面，其他東西（畫面切換、聲音、連線）都不動 */
  private redress(theme: Theme): void {
    const old = this.play!;
    this.play = new PlayView(this.stage, this.kit!, old.level, old.map, theme);
    old.dispose();
    for (const seat of this.playing?.session.room.peek()?.seats ?? []) this.play.dress(seat.i, seat.look);
    this.fit();
    this.retake(old.level);
  }
  /** 食物和工具的小圖要和場上的模型一樣，換了一套就重拍 */
  private retake(level: LevelDef): void {
    const themed = this.play?.theme !== undefined;
    for (const key of levelPics(level, [])) {
      if (key === COIN || key.startsWith('star:') || themed === this.themedPics.has(key)) continue;
      if (themed) this.themedPics.add(key);
      else this.themedPics.delete(key);
      this.queue.retake(key);
    }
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
    if (this.play?.map !== map || this.playing?.session !== s.session) {
      this.endPlay();
      this.play = new PlayView(this.stage, this.kit!, s.level, map, this.dressUp(s.level, map));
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
      // 若這一關不需要下載新店面（非主題關或已快取），新畫面已就緒，立刻放掉別間店
      if (!SHOP_LEVELS.has(s.level.id) || this.themes.has(s.level.id)) {
        this.releaseOtherThemes(s.level.id);
      }
      this.unlisten = [
        s.session.onEvent((e) => this.happened(e)),
        s.session.onEmote((seat, id) => {
          this.overlay.emote(seat, id);
          this.audio.ui('emote');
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

  private happened(e: GameEvent): void {
    const { play } = this;
    if (!play || !this.playing) return;
    const s = e.id ? play.map.byId.get(e.id) : undefined;
    this.cues.noteEvent(e);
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
    const themed = this.themedPics;
    const own = this.play?.theme?.kit ?? kit;
    const started = performance.now();
    const jobs = function* () {
      for (const box of layOut(sizes, w, h)) {
        if (taken.length > 0 && performance.now() - started > PHOTO_MS) return;
        const key = queue.take();
        taken.push(key);
        yield { shot: shotOf(themed.has(key) ? own : kit, key), box };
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
    this.themes.clear();
    this.themeMod?.releaseOtherShops(null);
  }
}
