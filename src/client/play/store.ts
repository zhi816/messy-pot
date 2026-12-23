import { effect, signal } from '@preact/signals';
import { levelById } from '../../shared/levels/index.ts';
import type { ErrorCode, GameEvent } from '../../shared/protocol.ts';
import { createAudio, type GameAudio } from '../audio/index.ts';
import type { Platform, Session } from '../contract.ts';
import { createSession } from '../net/session.ts';
import { createWebPlatform } from '../platform/web.ts';
import { toastOf } from './model/hud.ts';
import { type Insets, STRIP } from './model/view.ts';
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

export type Sheet = 'login' | 'look' | 'sound';

/** 整個客戶端的狀態。畫面（ui/）只讀這裡的 signal、呼叫這裡的方法 */
export class Store {
  readonly session = signal<Session | null>(null);
  readonly code = signal<string | null>(null);
  readonly sheet = signal<Sheet | null>(null);
  readonly toast = signal<{ n: number; text: string } | null>(null);
  readonly busy = signal(false);
  private toasts = 0;
  private stop: (() => void)[] = [];

  constructor(
    readonly platform: Platform,
    readonly audio: GameAudio,
    readonly director: Director,
  ) {
    effect(() => {
      const scene = this.scene();
      // 每次都等這一輪狀態更新完再換幕，免得同一輪換好幾次
      queueMicrotask(() => this.director.show(scene));
    });
    effect(() => {
      const phase = this.session.value?.room.value?.phase;
      keepAwake(phase === 'loading' || phase === 'countdown' || phase === 'playing');
      if (phase !== 'playing' && phase !== 'countdown') this.audio.scene('lobby');
      else this.audio.scene('kitchen');
    });
    // 模型和地圖都好了，才告訴伺服器可以開始
    effect(() => {
      const s = this.session.value;
      if (s?.room.value?.phase === 'loading' && s.map.value && this.director.state.value === 'ready')
        s.loaded();
    });
  }

  say(text: string): void {
    this.toast.value = { n: ++this.toasts, text };
  }

  // ───────── 進出房間 ─────────
  async open(): Promise<void> {
    if (this.busy.value) return;
    tryLandscape();
    this.busy.value = true;
    const r = await this.platform.rooms.create();
    this.busy.value = false;
    if (r.ok) this.join(r.code, true);
    else this.say(r.why === 'offline' ? GONE.offline : GONE['rate-limit']);
  }

  /** open：剛開的房間或邀請連結，過期了就重新打開；自己打的代碼不會，免得打錯字變成新房間 */
  join(code: string, open: boolean): void {
    this.drop();
    tryLandscape();
    const session = createSession({ code, open, profile: this.platform.identity.profile.peek() });
    this.code.value = code;
    this.sheet.value = null;
    this.session.value = session;
    this.stop = [
      session.onEvent((e) => this.happened(session, e)),
      session.error.subscribe((why) => {
        if (!why) return;
        // 還在畫面更新的途中，等一下再拆房間
        queueMicrotask(() => {
          if (this.session.peek() !== session) return;
          this.leave();
          this.say(GONE[why]);
        });
      }),
      effect(() => {
        if (session.me.value >= 0) this.platform.invite.setUrl(code);
        const save = session.room.value?.result?.save;
        if (save === 'saved') void this.platform.saves.refresh();
      }),
    ];
  }

  leave(): void {
    this.drop();
    this.platform.invite.setUrl(null);
  }

  private drop(): void {
    for (const stop of this.stop) stop();
    this.stop = [];
    this.session.peek()?.leave();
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
      if (level?.change) this.say(level.change.text);
    }
  }

  // ───────── 現在該演哪一幕 ─────────
  private scene(): Scene {
    const { w, safe, u } = screen.value;
    const pad = (p: Insets): Insets => ({
      top: safe.top + p.top * u,
      right: safe.right + p.right * u,
      bottom: safe.bottom + p.bottom * u,
      left: safe.left + p.left * u,
    });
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
      // 換造型時左上角有兩個按鈕，名牌要在它們下面
      const pad = this.sheet.value === 'look' ? beside(0.6, 74) : beside(0.54);
      const actor: Actor = { seat: 0, name: this.sheet.value === 'look' ? name : '', look, on: true };
      return { kind: 'chefs', actors: [actor], me: 0, pad };
    }
    const actors: Actor[] = room.seats.map((s) => ({
      seat: s.i,
      name: s.name,
      look: s.look,
      on: s.on,
      ready: s.ready && s.i !== room.host,
    }));
    if (room.phase === 'result') {
      const mood = (room.result?.stars ?? 0) > 0 ? 'cheer' : undefined;
      return { kind: 'chefs', actors, me, pad: beside(0.52, 60, 24), ...(mood && { mood }) };
    }
    const level = levelById(room.level);
    const map = session.map.value;
    if (room.phase === 'lobby' || !map || !level) {
      return { kind: 'chefs', actors, me, pad: beside(0.58, 74, 58) };
    }
    return { kind: 'kitchen', session, level, pad: pad({ top: STRIP, right: 6, bottom: 6, left: 6 }) };
  }
}

export function createStore(canvas: HTMLCanvasElement, paper: HTMLCanvasElement): Store {
  const audio = createAudio();
  return new Store(createWebPlatform(), audio, new Director(canvas, paper, audio));
}
