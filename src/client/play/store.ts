import { computed, effect, signal } from '@preact/signals';
import { ROOM } from '../../shared/config.ts';
import { levelById } from '../../shared/levels/index.ts';
import type { ErrorCode, GameEvent, Phase } from '../../shared/protocol.ts';
import { createAudio, type GameAudio, RoomAudioTracker } from '../audio/index.ts';
import type { Platform, Session } from '../contract.ts';
import { createSession } from '../net/session.ts';
import { createWebPlatform } from '../platform/web.ts';
import type { Box } from './model/bubbles.ts';
import { toastOf } from './model/hud.ts';
import { billSpots, type Insets, ledgePad, lineOrder } from './model/view.ts';
import { type Actor, Director, type Scene } from './scene/director.ts';
import { keepAwake, screen, tryLandscape } from './screen.ts';

/** 為什麼不在房間裡了，寫給玩家看 */
const GONE: Record<ErrorCode | 'offline', string> = {
  version: '遊戲更新了，重新整理就能繼續玩',
  'not-found': '找不到這個房間，看看代碼有沒有打錯',
  full: '房間滿了，最多 4 個人',
  kicked: '房主請你離開了房間',
  replaced: '你在另一個分頁或裝置進了這個房間',
  closed: '房間太久沒人，已經關了',
  auth: '這台裝置的身分對不上，重新整理再試一次',
  'bad-message': '連線出了點問題，重新進房就好',
  'rate-limit': '動作太快了，等一下再試',
  offline: '連不上線，檢查網路再試一次',
};

/** 重新整理就能回到同一個房間：網址和座位憑證都留著 */
const COME_BACK: ReadonlySet<ErrorCode> = new Set(['full', 'version', 'auth']);

/** 今日菜單留多久。第一次玩這關給多一點時間；都可以按「看好了」提早 */
const READ_MS = 6000;
const READ_AGAIN_MS = 3000;

/** 開房間時連不上：隔多久再試、最多試幾次 */
const OPEN_AGAIN_MS = 3000;
const OPEN_TRIES = 10;

const secondsTo = (at: number | null): number | null => {
  const left = at === null ? 0 : Math.ceil((at - performance.now()) / 1000);
  return left > 0 ? left : null;
};

export type Sheet = 'login' | 'look' | 'sound';

/** 整個客戶端的狀態。畫面（ui/）只讀這裡的 signal、呼叫這裡的方法 */
export class Store {
  readonly session = signal<Session | null>(null);
  readonly code = signal<string | null>(null);
  readonly sheet = signal<Sheet | null>(null);
  readonly toast = signal<{ n: number; text: string } | null>(null);
  /** 正在開房間 */
  readonly busy = signal(false);
  /** 開房間時連不上，正在自己重試 */
  readonly retrying = signal(false);
  private opening = 0;
  private joinSeq = 0;
  /** 大廳裡自己的角色站在畫面上的哪一塊，由大廳量好放進來 */
  readonly mirror = signal<Box | null>(null);
  private toasts = 0;
  private stop: (() => void)[] = [];
  /** 模型和地圖都好了，廚房可以給人看 */
  readonly kitchen = computed(() => !!this.session.value?.map.value && this.director.state.value === 'ready');
  /** 今日菜單看到什麼時候、朋友最多等到什麼時候（performance.now）；不知道就是 null */
  private readBy: number | null = null;
  private loadBy: number | null = null;
  private lastPhase: Phase | undefined;
  /** 上一次看到的房間是不是正在玩（含載入、倒數） */
  private inLevel = false;

  constructor(
    readonly platform: Platform,
    readonly audio: GameAudio,
    readonly director: Director,
    private readonly connect: typeof createSession = createSession,
  ) {
    effect(() => {
      const scene = this.scene();
      // 每次都等這一輪狀態更新完再換幕，免得同一輪換好幾次
      queueMicrotask(() => this.director.show(scene));
    });
    effect(() => {
      const room = this.session.value?.room.value;
      const phase = room?.phase;
      // 暫停著就讓手機照平常自己關螢幕，不要整晚亮著
      const paused = !!room?.pause && room.pause.resumeAt === undefined;
      const inLevel = phase === 'loading' || phase === 'countdown' || phase === 'playing';
      keepAwake(inLevel && !(phase === 'playing' && paused));
      // 房主開始了：換造型、聲音的視窗還開著的話會擋住廚房。斷線的人回來時可能已經在倒數或開始玩了
      if (inLevel && !this.inLevel && this.sheet.peek() !== 'login') this.sheet.value = null;
      this.inLevel = inLevel;
      if (phase !== this.lastPhase) {
        // 載入到一半才進來的人不知道已經等了多久，就不寫秒數
        const seen = this.lastPhase === 'lobby' || this.lastPhase === 'result';
        this.loadBy = phase === 'loading' && seen ? performance.now() + ROOM.loadTimeoutMs : null;
        this.lastPhase = phase;
      }
      if (phase !== 'playing' && phase !== 'countdown') this.audio.scene('lobby');
      else this.audio.scene('kitchen', levelById(room?.level ?? '')?.venue);
    });
    // 模型和地圖都好了，再看一下今日菜單，才告訴伺服器可以開始
    const reading = computed(() => {
      const s = this.session.value;
      const room = s?.room.value;
      return room?.phase === 'loading' && this.kitchen.value ? `${this.joinSeq}:${room.level}` : null;
    });
    effect(() => {
      if (!reading.value) return;
      const s = this.session.peek();
      const room = s?.room.peek();
      if (!s || !room) return;
      const played = this.platform.saves.records.peek().has(room.level);
      const ms = played ? READ_AGAIN_MS : READ_MS;
      this.readBy = performance.now() + ms;
      const timer = setTimeout(() => s.loaded(), ms);
      return () => clearTimeout(timer);
    });
  }

  /** 今日菜單還有幾秒自動開始 */
  readLeft(): number | null {
    return secondsTo(this.readBy);
  }
  /** 還會等朋友幾秒 */
  loadLeft(): number | null {
    return secondsTo(this.loadBy);
  }

  say(text: string): void {
    this.toast.value = { n: ++this.toasts, text };
  }

  // ───────── 進出房間 ─────────
  async open(): Promise<void> {
    if (this.busy.value) return;
    tryLandscape();
    this.busy.value = true;
    const mine = ++this.opening;
    for (let left = OPEN_TRIES; ; left--) {
      const r = await this.platform.rooms.create();
      // 等的時候改去朋友的房間了
      if (mine !== this.opening) return;
      if (r.ok) return this.join(r.code, true);
      if (r.why !== 'offline' || left <= 1) {
        this.giveUp();
        return this.say(r.why === 'offline' ? GONE.offline : GONE['rate-limit']);
      }
      this.retrying.value = true;
      await new Promise((done) => setTimeout(done, OPEN_AGAIN_MS));
      if (mine !== this.opening) return;
    }
  }

  /** 不再試著開房間 */
  private giveUp(): void {
    this.opening++;
    this.busy.value = false;
    this.retrying.value = false;
  }

  /** open：剛開的房間或邀請連結，過期了就重新打開；自己打的代碼不會，免得打錯字變成新房間 */
  join(code: string, open: boolean): void {
    this.giveUp();
    this.drop();
    this.joinSeq++;
    tryLandscape();
    const session = this.connect({ code, open, profile: this.platform.identity.profile.peek() });
    this.code.value = code;
    this.sheet.value = null;
    this.session.value = session;
    let saved = false;
    const roomAudio = new RoomAudioTracker();
    this.stop = [
      session.onEvent((e) => this.happened(session, e)),
      effect(() => {
        const cues = roomAudio.update(session.room.value, session.me.value, session.link.value === 'online');
        for (const name of cues) this.audio.ui(name);
      }),
      session.error.subscribe((why) => {
        if (!why) return;
        // 連不上時留在「進入房間」的畫面繼續試，網路回來就自動進去
        if (why === 'offline') return;
        // 還在畫面更新的途中，等一下再拆房間
        queueMicrotask(() => {
          if (this.session.peek() !== session) return;
          // 進去過的房間找不到了 = 太久沒人收掉了，只是沒收到通知
          const gone = why === 'not-found' && session.me.peek() >= 0;
          this.ended(code, gone ? 'closed' : why);
        });
      }),
      effect(() => {
        if (session.me.value >= 0) this.platform.invite.setUrl(code);
      }),
      // 每局存好後抓一次就好，不是房間每次有變化都抓
      effect(() => {
        const now = session.room.value?.result?.save === 'saved';
        if (now && !saved) void this.platform.saves.refresh();
        saved = now;
      }),
    ];
  }

  /** 被伺服器請出房間 */
  private ended(code: string, why: ErrorCode): void {
    if (why === 'closed') {
      // 大家都離開太久，房間收掉了。回到畫面前就用同一個代碼重新打開，朋友不用再傳連結
      this.drop();
      this.reopen(code);
      return;
    }
    if (COME_BACK.has(why)) this.drop(true);
    else this.leave();
    this.say(GONE[why]);
  }

  private reopen(code: string): void {
    const back = (): void => {
      if (document.hidden) return;
      document.removeEventListener('visibilitychange', back);
      // 這段時間已經進了別的房間就算了
      if (this.session.peek()) return;
      this.join(code, true);
      this.say('太久沒人，房間重新打開了');
    };
    document.addEventListener('visibilitychange', back);
    back();
  }

  leave(): void {
    this.drop();
    this.platform.invite.setUrl(null);
  }

  private drop(keepSeat = false): void {
    for (const stop of this.stop) stop();
    this.stop = [];
    this.session.peek()?.leave(keepSeat);
    this.session.value = null;
    this.code.value = null;
  }

  async invite(): Promise<void> {
    const code = this.code.peek();
    if (!code) return;
    const how = await this.platform.invite.share(code);
    if (how === 'copied') this.say('邀請連結複製好了，貼給朋友就行');
    if (how === 'failed') this.say(`把房間代碼 ${code} 告訴朋友`);
  }

  private happened(session: Session, e: GameEvent): void {
    const seats = session.room.peek()?.seats ?? [];
    const text = toastOf(e, session.me.peek(), (i) => seats.find((s) => s.i === i)?.name ?? '別人');
    if (text) this.say(text);
    if (e.e === 'rush') this.audio.scene('rush');
    // 結算畫面上不要留著上一句話
    if (e.e === 'end') this.toast.value = null;
    if (e.e === 'half') {
      const level = levelById(session.room.peek()?.level ?? '');
      if (level?.change?.text) this.say(level.change.text);
    }
  }

  // ───────── 現在該演哪一幕 ─────────
  private scene(): Scene {
    const { w, h, safe, u } = screen.value;
    /** 左邊站人、右邊放面板：part 是面板佔的寬度 */
    const beside = (part: number, top = 24, bottom = 16): Insets => ({
      top: safe.top + top * u,
      bottom: safe.bottom + bottom * u,
      left: safe.left + 12 * u,
      right: safe.right + (w - safe.left - safe.right) * part,
    });
    const session = this.session.value;
    const room = session?.room.value;
    const me = session?.me.value ?? -1;
    if (!session || !room || me < 0 || this.sheet.value === 'look') {
      const { name, look } = this.platform.identity.profile.value;
      // 左上角有按鈕，角色和名牌要在它們下面
      const pad = this.sheet.value === 'look' ? beside(0.6, 74) : beside(0.54, 58);
      const actor: Actor = { seat: 0, name: this.sheet.value === 'look' ? name : '', look, on: true };
      return { kind: 'chefs', actors: [actor], me: 0, pad, shop: true };
    }
    if (room.phase === 'result' && room.result) {
      const { stats, stars } = room.result;
      const team = lineOrder(room.seats, me).filter((s) => stats[s.i]);
      const actors: Actor[] = team.map((s) => ({ seat: s.i, name: '', look: s.look, on: s.on }));
      const { at: spots, wide } = billSpots(w, u, safe, team.length);
      const mood = stars > 0 ? 'cheer' : undefined;
      return { kind: 'chefs', actors, me, pad: ledgePad(h, u, wide), spots, ...(mood && { mood }) };
    }
    const level = levelById(room.level);
    const map = session.map.value;
    if (room.phase === 'lobby') {
      // 大廳只站自己，朋友在下面的格子裡。用手上最新的造型，不等伺服器傳回來
      const { look } = this.platform.identity.profile.value;
      const box = this.mirror.value;
      const pad = box
        ? { top: box.y, left: box.x, right: w - box.x - box.w, bottom: h - box.y - box.h }
        : beside(0.8, 80, 180);
      return { kind: 'chefs', actors: [{ seat: me, name: '', look, on: true }], me, pad, small: true };
    }
    // 還在載入：畫面上只有提示卡
    if (!map || !level) return { kind: 'chefs', actors: [], me, pad: beside(0.58) };
    return { kind: 'kitchen', session, level, u, safe };
  }
}

export function createStore(canvas: HTMLCanvasElement, paper: HTMLCanvasElement): Store {
  const audio = createAudio();
  return new Store(createWebPlatform(), audio, new Director(canvas, paper, audio));
}
