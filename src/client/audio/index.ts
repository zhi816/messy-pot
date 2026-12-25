import { type ReadonlySignal, signal } from '@preact/signals';
import type { GameEvent } from '../../shared/protocol.ts';
import { EntranceAudioGate } from './gate.ts';
import { type AudioEventContext, loudness, playChatter, playSfx, playStep, type SfxName } from './sfx.ts';
import { KITCHEN, LOBBY, type Note, notesAt, type Song, swingOffset } from './song.ts';
import { bass, mallet, noise, noiseBuffer, pluck, type Voice } from './voices.ts';

export { KitchenCueTracker, RoomAudioTracker } from './cues.ts';
export type { AudioEventContext } from './sfx.ts';

/**
 * 遊戲聲音。設計前提是大家邊通話邊玩（GDD §5）：
 * - 音樂預設關、音效小聲；支援的瀏覽器設成 ambient，不搶通話的聲音
 * - 切到背景就整個停掉
 * - 沒有聲音也能玩，所以任何失敗都安靜略過
 */
export interface AudioSettings {
  /** 0–1 */
  music: number;
  sfx: number;
}

export type MusicScene = 'lobby' | 'kitchen' | 'rush' | 'none';

/** 持續發出的環境聲，數字是目前有幾個（烤爐、炸鍋、平底鍋已分開） */
export interface Ambience {
  chopping: number;
  washing: number;
  pan: number;
  oven: number;
  fryer: number;
  fire: number;
}

export interface GameAudio {
  settings: ReadonlySignal<AudioSettings>;
  set(patch: Partial<AudioSettings>): void;
  /** 在使用者第一次觸碰時呼叫（瀏覽器規定要有手勢才能出聲）；可重複呼叫 */
  unlock(): void;
  event(e: GameEvent, me: number, ctx?: AudioEventContext): void;
  ui(name: SfxName): void;
  /** 播自己的極輕腳步聲，parity 交替左右腳音高 */
  step?(parity?: number): void;
  scene(s: MusicScene): void;
  /** 每個畫格或狀態變動時呼叫 */
  ambience(a: Ambience): void;
  /** 重連後短暫壓制進門音效，避免補播 */
  suppressEntrance?(ms?: number): void;
  dispose(): void;
}

const STORE = 'messy-pot/audio';
/** 音樂預設關：多半是邊通話邊玩（ADR-0025）；打開時用 MUSIC_ON 的音量 */
const DEFAULTS: AudioSettings = { music: 0, sfx: 0.6 };
export const MUSIC_ON = 0.35;
/** 同時發聲上限：再多手機會破音，也聽不出來 */
const MAX_VOICES = 14;
const LOOKAHEAD = 0.25;

const clamp01 = (x: unknown, fallback: number): number =>
  typeof x === 'number' && Number.isFinite(x) ? Math.min(1, Math.max(0, x)) : fallback;

function loadSettings(): AudioSettings {
  try {
    const raw = JSON.parse(localStorage.getItem(STORE) ?? '{}') as Partial<AudioSettings>;
    return { music: clamp01(raw.music, DEFAULTS.music), sfx: clamp01(raw.sfx, DEFAULTS.sfx) };
  } catch {
    return DEFAULTS;
  }
}

export function createAudio(): GameAudio {
  const settings = signal(loadSettings());
  const gate = new EntranceAudioGate();
  let graph: Graph | null = null;
  let scene: MusicScene = 'none';
  let recent: number[] = [];
  let fireActive = false;

  const play = (name: SfxName, gain = 1, delay = 0, guestId?: number, parity?: number): void => {
    if (graph?.ctx.state !== 'running' || gain <= 0 || settings.value.sfx === 0) return;
    const now = graph.ctx.currentTime;
    recent = recent.filter((t) => t > now - 0.35);
    if (recent.length >= MAX_VOICES) return;
    recent.push(now);
    const v: Voice = { ctx: graph.ctx, out: graph.sfx, t: now + 0.005 + delay, gain };
    if (name === 'chatter' && guestId !== undefined) playChatter(v, guestId);
    else if (name === 'step' && parity !== undefined) playStep(v, parity);
    else playSfx(name, v);
  };

  const onVisibility = (): void => {
    if (!graph) return;
    const quiet = document.visibilityState === 'hidden';
    if (!quiet) gate.suppressEntrance(graph.ctx.currentTime + 0.6);
    void (quiet ? graph.ctx.suspend() : graph.ctx.resume()).catch(() => {});
  };
  document.addEventListener('visibilitychange', onVisibility);

  return {
    settings,
    set(patch) {
      const next = { ...settings.value, ...patch };
      settings.value = { music: clamp01(next.music, DEFAULTS.music), sfx: clamp01(next.sfx, DEFAULTS.sfx) };
      try {
        localStorage.setItem(STORE, JSON.stringify(settings.value));
      } catch {
        // 私密瀏覽存不了：這次開著的時候照樣有效
      }
      graph?.volume(settings.value);
    },
    unlock() {
      if (!graph) {
        graph = createGraph();
        graph?.volume(settings.value);
        graph?.play(scene);
      }
      // 來電或切換 app 後，iOS 會把狀態變成 interrupted，下一次觸碰時恢復
      if (graph && graph.ctx.state !== 'running') void graph.ctx.resume().catch(() => {});
    },
    event(e, me, ctx) {
      if (!graph) return;
      const cues = gate.decide(e, graph.ctx.currentTime, fireActive, ctx);
      const mine = e.seat === undefined || e.seat === me;
      for (const cue of cues) play(cue.name, loudness(cue.name, mine), cue.delay, cue.guestId);
    },
    ui: (name) => play(name),
    step: (parity = 0) => play('step', 1, 0, undefined, parity),
    scene(next) {
      if (next === scene) return;
      if (next === 'lobby' || next === 'none') gate.reset();
      scene = next;
      graph?.play(next);
    },
    ambience(a) {
      fireActive = a.fire > 0;
      graph?.ambience(a);
    },
    suppressEntrance(ms = 600) {
      if (graph) gate.suppressEntrance(graph.ctx.currentTime + ms / 1000);
    },
    dispose() {
      document.removeEventListener('visibilitychange', onVisibility);
      graph?.stop();
      graph = null;
    },
  };
}

interface Graph {
  ctx: AudioContext;
  sfx: GainNode;
  volume(s: AudioSettings): void;
  play(s: MusicScene): void;
  ambience(a: Ambience): void;
  stop(): void;
}

function createGraph(): Graph | null {
  try {
    const session = (navigator as { audioSession?: { type: string } }).audioSession;
    // 和通話混音、不搶焦點（docs/tech/NETWORK.md §11.6）；不支援的瀏覽器照常播放
    if (session) session.type = 'ambient';
    const ctx = new AudioContext({ latencyHint: 'interactive' });
    const limiter = ctx.createDynamicsCompressor();
    limiter.threshold.value = -14;
    limiter.ratio.value = 6;
    limiter.connect(ctx.destination);
    const sfx = ctx.createGain();
    const music = ctx.createGain();
    sfx.connect(limiter);
    music.connect(limiter);
    const loops = createLoops(ctx, sfx);
    const player = createPlayer(ctx, music);
    return {
      ctx,
      sfx,
      volume(s) {
        // 平方讓滑桿聽起來平均
        sfx.gain.setTargetAtTime(s.sfx ** 2 * 0.9, ctx.currentTime, 0.02);
        music.gain.setTargetAtTime(s.music ** 2 * 0.55, ctx.currentTime, 0.05);
        player.hear(s.music > 0);
      },
      play: player.play,
      ambience: loops,
      stop() {
        player.stop();
        void ctx.close().catch(() => {});
      },
    };
  } catch {
    return null;
  }
}

/** 切菜、洗盤、平底鍋滋滋、烤爐烘烤、炸鍋油炸、火焰：一直開著的濾波雜訊，用音量控制有沒有聲音 */
export function createLoops(ctx: AudioContext, out: AudioNode): (a: Ambience) => void {
  const bed = (freq: number, q: number, type: BiquadFilterType): GainNode => {
    const src = ctx.createBufferSource();
    const filter = ctx.createBiquadFilter();
    const gain = ctx.createGain();
    src.buffer = noiseBuffer(ctx);
    src.loop = true;
    filter.type = type;
    filter.frequency.value = freq;
    filter.Q.value = q;
    gain.gain.value = 0;
    src.connect(filter).connect(gain).connect(out);
    src.start();
    return gain;
  };
  const sizzle = bed(6200, 0.6, 'highpass');
  const oven = bed(480, 0.7, 'lowpass');
  const fryer = bed(2800, 1.1, 'bandpass');
  const water = bed(1500, 0.8, 'bandpass');
  const flame = bed(420, 0.5, 'bandpass');
  let nextChop = 0;
  let last = '';
  return (a) => {
    const now = ctx.currentTime;
    if (a.chopping > 0 && now >= nextChop) {
      playSfx('chop', { ctx, out, t: now + 0.005, gain: 0.6 });
      // 一人一秒約四下；人多時快一點，但不會變成噪音
      nextChop = now + 0.26 / Math.min(1.6, 0.8 + a.chopping * 0.2);
    }
    const key = `${a.pan}/${a.oven}/${a.fryer}/${a.washing}/${a.fire}`;
    if (key === last) return;
    last = key;
    const level = (n: number, base: number) => (n > 0 ? base * Math.min(2, 0.7 + n * 0.3) : 0);
    sizzle.gain.setTargetAtTime(level(a.pan, 0.02), now, 0.2);
    oven.gain.setTargetAtTime(level(a.oven, 0.035), now, 0.25);
    fryer.gain.setTargetAtTime(level(a.fryer, 0.028), now, 0.18);
    water.gain.setTargetAtTime(level(a.washing, 0.07), now, 0.1);
    flame.gain.setTargetAtTime(level(a.fire, 0.22), now, 0.15);
  };
}

export function createPlayer(ctx: AudioContext, out: AudioNode) {
  let song: Song | null = null;
  let rush = false;
  let audible = false;
  let step = 0;
  let next = 0;
  const bus = ctx.createGain();
  bus.connect(out);

  const schedule = (): void => {
    // 音樂預設關：聽不到就不要合成，省手機的電
    if (!song || !audible || ctx.state !== 'running') return;
    // 剛從背景回來：從現在接著彈，不要把錯過的音一次補完
    if (next < ctx.currentTime) next = ctx.currentTime + 0.05;
    while (next < ctx.currentTime + LOOKAHEAD) {
      const length = 60 / (song.bpm * (rush ? 1.24 : 1)) / 4;
      const t = next + swingOffset(song, step) * length;
      for (const note of notesAt(song, step, rush)) {
        playNote({ ctx, out: bus, t, gain: note.vel }, note, length);
      }
      next += length;
      step++;
    }
  };
  const timer = setInterval(schedule, 80);

  return {
    play(scene: MusicScene): void {
      const want = scene === 'none' ? null : scene === 'lobby' ? LOBBY : KITCHEN;
      const wasRush = rush;
      rush = scene === 'rush';
      if (want === song) {
        if (rush !== wasRush) schedule();
        return;
      }
      song = want;
      step = 0;
      next = ctx.currentTime + 0.15;
      bus.gain.cancelScheduledValues(ctx.currentTime);
      bus.gain.setValueAtTime(want ? 0.0001 : bus.gain.value, ctx.currentTime);
      bus.gain.linearRampToValueAtTime(want ? 1 : 0, ctx.currentTime + 0.4);
    },
    hear(on: boolean): void {
      audible = on;
    },
    stop: () => clearInterval(timer),
  };
}

export function playNote(v: Voice, note: Note, stepLength: number): void {
  const len = note.len * stepLength;
  switch (note.part) {
    case 'lead':
      mallet(v, note.n!, Math.max(0.18, len * 1.3), 0.5);
      break;
    case 'comp':
      pluck(v, note.n!, 0.16, 0.22);
      break;
    case 'bass':
      bass(v, note.n!, Math.max(0.2, len), 0.6);
      break;
    case 'shaker':
      noise(v, { freq: 7200, len: 0.05, gain: 0.1, filter: 'highpass' });
      break;
    case 'block':
      mallet(v, 91, 0.06, 0.16);
      break;
    case 'hat':
      noise(v, { freq: 9000, len: 0.03, gain: 0.14, filter: 'highpass' });
      break;
  }
}
