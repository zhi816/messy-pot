import { type ReadonlySignal, signal } from '@preact/signals';
import type { VenueId } from '../../shared/levels/types.ts';
import type { GameEvent } from '../../shared/protocol.ts';
import { EmoteGate, emoteDuration, playEmote, preloadEmotes } from './emote.ts';
import { EntranceAudioGate } from './gate.ts';
import { createMusic } from './music.ts';
import { type AudioEventContext, loudness, playChatter, playSfx, playStep, type SfxName } from './sfx.ts';
import { TRACKS, type TrackSet } from './tracks.ts';
import { noiseBuffer, type Voice } from './voices.ts';

export { KitchenCueTracker, RoomAudioTracker } from './cues.ts';
export type { AudioEventContext } from './sfx.ts';

/**
 * 遊戲聲音。設計前提是大家邊通話邊玩（GDD §5）：
 * - 音樂和音效預設都開著；支援的瀏覽器設成 ambient，不搶通話的聲音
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
  /** 喊話：line 是表情編號，who 是喊的人選的角色（look.who） */
  emote(line: number, who: number): void;
  /** 播自己的極輕腳步聲，parity 交替左右腳音高 */
  step?(parity?: number): void;
  /** 廚房要帶場地，每家店放自己的曲子；rush 接著用同一家的快版 */
  scene(s: MusicScene, venue?: VenueId): void;
  /** 遊戲暫停：音樂停在原地，繼續後接著播。暫停畫面上打開音樂或調音量時先放給人聽 */
  hold(on: boolean): void;
  /** 每個畫格或狀態變動時呼叫 */
  ambience(a: Ambience): void;
  /** 重連後短暫壓制進門音效，避免補播 */
  suppressEntrance?(ms?: number): void;
  dispose(): void;
}

const STORE = 'messy-pot/audio';
/** 存檔格式版本。沒有這個欄位的是音樂預設關的舊版（ADR-0025） */
const VERSION = 2;
export const MUSIC_ON = 0.45;
const DEFAULTS: AudioSettings = { music: MUSIC_ON, sfx: 0.6 };
/** 同時發聲上限：再多手機會破音，也聽不出來 */
const MAX_VOICES = 14;

/** 音樂的音量。滑桿 45% 時大約 -21 LUFS，比進門、警告這些重要音效小約 8 dB（ADR-0025） */
export const musicGain = (v: number): number => v ** 1.5 * 1.8;
/** 音效的音量；平方讓滑桿聽起來平均 */
export const sfxGain = (v: number): number => v ** 2 * 2.7;

/** 超過這個振幅開始慢慢壓住，最高不超過 CEILING（-2.5 dBFS；留空間給取樣點之間的峰值），同時很多聲音也不破音 */
const KNEE = 0.55;
const CEILING = 0.75;

/** 音效和音樂共用的出口：先壓限，再擋住峰值。回傳要接上去的節點 */
export function createOutput(ctx: BaseAudioContext): AudioNode {
  const limiter = ctx.createDynamicsCompressor();
  limiter.threshold.value = -14;
  limiter.ratio.value = 6;
  // 波形整形器只看 -1～1，先減半，超過 1 的聲音才不會被硬切
  const half = ctx.createGain();
  half.gain.value = 0.5;
  const shaper = ctx.createWaveShaper();
  shaper.curve = Float32Array.from({ length: 4097 }, (_, i) => {
    const x = i / 1024 - 2;
    const a = Math.abs(x);
    const y = a <= KNEE ? a : KNEE + (CEILING - KNEE) * Math.tanh((a - KNEE) / (CEILING - KNEE));
    return Math.sign(x) * y;
  });
  limiter.connect(half).connect(shaper).connect(ctx.destination);
  return limiter;
}

const clamp01 = (x: unknown, fallback: number): number =>
  typeof x === 'number' && Number.isFinite(x) ? Math.min(1, Math.max(0, x)) : fallback;

function saveSettings(settings: AudioSettings): void {
  try {
    localStorage.setItem(STORE, JSON.stringify({ ...settings, v: VERSION }));
  } catch {
    // 私密瀏覽存不了：這次開著的時候照樣有效
  }
}

function loadSettings(): AudioSettings {
  try {
    const stored = localStorage.getItem(STORE);
    if (stored === null) return DEFAULTS;
    const raw = JSON.parse(stored) as Partial<AudioSettings> & { v?: number };
    const settings = { music: clamp01(raw.music, DEFAULTS.music), sfx: clamp01(raw.sfx, DEFAULTS.sfx) };
    if (raw.v === undefined) {
      // 舊存檔的音樂 0 分不出是自己關的還是沒開過：打開一次。之後照玩家的選擇，不再改
      if (settings.music === 0) settings.music = MUSIC_ON;
      saveSettings(settings);
    }
    return settings;
  } catch {
    return DEFAULTS;
  }
}

export function createAudio(): GameAudio {
  const settings = signal(loadSettings());
  const gate = new EntranceAudioGate();
  const shouts = new EmoteGate();
  let graph: Graph | null = null;
  let scene: MusicScene = 'none';
  let venue: VenueId | undefined;
  let held = false;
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

  const shout = (line: number, who: number): void => {
    if (graph?.ctx.state !== 'running' || settings.value.sfx === 0) return;
    const now = graph.ctx.currentTime;
    recent = recent.filter((t) => t > now - 0.35);
    if (recent.length >= MAX_VOICES) return;
    const gain = shouts.decide(now, emoteDuration(who, line), fireActive || gate.warning(now));
    if (gain <= 0) return;
    recent.push(now);
    playEmote({ ctx: graph.ctx, out: graph.sfx, t: now + 0.005, gain }, who, line);
  };

  const playMusic = (): void => {
    const set: TrackSet | undefined = scene === 'lobby' ? TRACKS.lobby : venue && TRACKS[venue];
    graph?.music(scene === 'none' ? null : (set ?? null), scene === 'rush');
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
      saveSettings(settings.value);
      graph?.volume(settings.value);
      // 在暫停畫面動到音樂，要馬上聽得到調成多大聲
      if (held && patch.music !== undefined) graph?.hold(false);
    },
    unlock() {
      if (!graph) {
        graph = createGraph();
        if (graph && (scene === 'kitchen' || scene === 'rush') && settings.value.sfx > 0)
          preloadEmotes(graph.ctx);
        graph?.hold(held);
        graph?.volume(settings.value);
        playMusic();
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
    emote: shout,
    step: (parity = 0) => play('step', 1, 0, undefined, parity),
    scene(next, at) {
      // 有人進出時房間狀態會更新，不要從快版退回主曲
      if (scene === 'rush' && next === 'kitchen' && at === venue) return;
      const shop = next === 'rush' ? venue : at;
      if (next === scene && shop === venue) return;
      if (next === 'lobby' || next === 'none') gate.reset();
      scene = next;
      venue = shop;
      if (graph && (scene === 'kitchen' || scene === 'rush') && settings.value.sfx > 0)
        preloadEmotes(graph.ctx);
      playMusic();
    },
    hold(on) {
      if (on === held) return;
      held = on;
      graph?.hold(on);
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
  music(set: TrackSet | null, rush: boolean): void;
  hold(on: boolean): void;
  ambience(a: Ambience): void;
  stop(): void;
}

function createGraph(): Graph | null {
  try {
    const session = (navigator as { audioSession?: { type: string } }).audioSession;
    // 和通話混音、不搶焦點（docs/tech/NETWORK.md §11.6）；不支援的瀏覽器照常播放
    if (session) session.type = 'ambient';
    const ctx = new AudioContext({ latencyHint: 'interactive' });
    const out = createOutput(ctx);
    const sfx = ctx.createGain();
    const music = ctx.createGain();
    sfx.connect(out);
    music.connect(out);
    const loops = createLoops(ctx, sfx);
    const player = createMusic(ctx, music);
    return {
      ctx,
      sfx,
      volume(s) {
        sfx.gain.setTargetAtTime(sfxGain(s.sfx), ctx.currentTime, 0.02);
        music.gain.setTargetAtTime(musicGain(s.music), ctx.currentTime, 0.05);
        player.hear(s.music > 0);
      },
      music: player.play,
      hold: player.hold,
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
