/**
 * 在 Chrome 裡離線合成「遊戲實際會放出來的聲音」再量響度。
 * 用的是遊戲本身的 createAudio（同一套音量、壓限器、音效、音樂）；事件來自模擬器跑的真規則。
 */
import { KitchenCueTracker } from '../../src/client/audio/cues.ts';
import { type Ambience, createAudio, type GameAudio } from '../../src/client/audio/index.ts';
import type { SfxName } from '../../src/client/audio/sfx.ts';
import type { StationWire } from '../../src/shared/sim/types.ts';
import { levelById } from '../../src/shared/levels/index.ts';
import type { GameEvent } from '../../src/shared/protocol.ts';
import { playHuman } from '../../tests/helpers/human.ts';
import { type Loudness, measure } from './meter.ts';

const RATE = 48000;
const TICK = 0.05;
const LEVEL = '4-1';

let seconds = 1;
let current: Live | null = null;

/** 假裝成正在播放的 AudioContext，讓 createAudio 原封不動地把聲音畫進離線緩衝區 */
class Live extends OfflineAudioContext {
  constructor() {
    super(2, Math.round(seconds * RATE), RATE);
    current = this;
  }
  override get state(): AudioContextState {
    return 'running';
  }
  close(): Promise<void> {
    return Promise.resolve();
  }
}
window.AudioContext = Live as unknown as typeof AudioContext;

interface Volumes {
  music: number;
  sfx: number;
}

interface Frame {
  ambience: Ambience;
  events: { e: GameEvent; ctx: Parameters<GameAudio['event']>[2] }[];
  cues: { name: string; parity?: number }[];
}

/** 模擬一局，記下每個 tick 玩家會聽到什麼 */
function timeline(crew: number): Frame[] {
  const level = levelById(LEVEL)!;
  const tracker = new KitchenCueTracker();
  const frames: Frame[] = [];
  let bound = false;
  let seen = 0;
  const all: GameEvent[] = [];
  const result = playHuman(level, crew, {
    profile: 'casual',
    seed: 7,
    inspect(game) {
      if (!bound) {
        tracker.bind(level, game.map);
        bound = true;
      }
      const entities = new Map(Object.entries(game.entities()));
      const n: Ambience = { chopping: 0, washing: 0, pan: 0, oven: 0, fryer: 0, fire: 0 };
      for (const s of game.map.stations) {
        const wire = entities.get(s.id) as unknown as StationWire | undefined;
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
      const cues = tracker.update({
        entities,
        tick: game.tick,
        nowSec: game.tick * TICK,
        dt: TICK,
        playing: true,
        myMoving: Boolean(game.chefs.get(0)?.goal),
      });
      frames.push({ ambience: n, events: [], cues });
    },
  });
  all.push(...result.events);
  for (const e of all) {
    const frame = frames[Math.min(frames.length - 1, e.k)];
    if (!frame) continue;
    const s = e.id ? result.game.map.byId.get(e.id) : undefined;
    tracker.noteEvent(e);
    frame.events.push({
      e,
      ctx: {
        ...(s ? { stationKind: s.kind, ...(s.item ? { stationItem: s.item } : {}) } : {}),
        container: level.container,
      },
    });
    seen++;
  }
  if (!seen) throw new Error('模擬沒有任何事件');
  return frames;
}

/** 合成一段：setup 在開始前做，drive 每 50 ms 做一次 */
async function render(
  length: number,
  volumes: Volumes,
  setup: (audio: GameAudio) => void,
  drive: (audio: GameAudio, step: number) => void = () => {},
): Promise<Float32Array[]> {
  seconds = length;
  current = null;
  const audio = createAudio();
  audio.set(volumes);
  audio.unlock();
  const ctx = current as Live | null;
  if (!ctx) throw new Error('沒有建出聲音裝置');
  setup(audio);
  // 等音樂下載解碼完
  await new Promise((done) => setTimeout(done, volumes.music > 0 ? 1500 : 50));
  for (let step = 1; step * TICK < length - TICK; step++) {
    void ctx.suspend(step * TICK).then(() => {
      drive(audio, step);
      void OfflineAudioContext.prototype.resume.call(ctx);
    });
  }
  const buffer = await ctx.startRendering();
  audio.dispose();
  return [buffer.getChannelData(0), buffer.getChannelData(1)];
}

/** 大廳裡零星的聲音：有人加入、按按鈕、按準備 */
const LOBBY: [at: number, name: SfxName][] = [
  [3, 'join'],
  [6, 'tap'],
  [9, 'tap'],
  [12, 'ready'],
  [18, 'join'],
  [21, 'tap'],
  [27, 'ready'],
  [33, 'tap'],
];

const venue = (): NonNullable<ReturnType<typeof levelById>>['venue'] => levelById(LEVEL)!.venue;

function kitchen(frames: Frame[], from: number) {
  return (audio: GameAudio, step: number): void => {
    const frame = frames[from + step];
    if (!frame) return;
    audio.ambience(frame.ambience);
    for (const { e, ctx } of frame.events) audio.event(e, 0, ctx);
    for (const cue of frame.cues) {
      if (cue.name === 'step') audio.step?.(cue.parity);
      else audio.ui(cue.name as SfxName);
    }
  };
}

export type Segment = 'lobby' | 'kitchen' | 'rush';

async function segment(which: Segment, volumes: Volumes): Promise<Loudness> {
  if (which === 'lobby') {
    return measure(
      await render(
        40,
        volumes,
        (a) => a.scene('lobby'),
        (a, step) => {
          for (const [at, name] of LOBBY) if (step === Math.round(at / TICK)) a.ui(name);
        },
      ),
    );
  }
  if (which === 'kitchen') {
    const frames = timeline(2);
    return measure(
      await render(60, volumes, (a) => a.scene('kitchen', venue()), kitchen(frames, Math.round(40 / TICK))),
    );
  }
  const frames = timeline(4);
  return measure(
    await render(
      30,
      volumes,
      (a) => {
        a.scene('kitchen', venue());
        a.scene('rush');
      },
      kitchen(frames, frames.length - Math.round(30 / TICK)),
    ),
  );
}

/** 單一音效的最大瞬時響度，用來和音樂比 */
async function single(name: SfxName, volumes: Volumes): Promise<Loudness> {
  return measure(
    await render(
      2,
      volumes,
      () => {},
      (a, step) => {
        if (step === 4) a.ui(name);
      },
    ),
  );
}

declare global {
  interface Window {
    loudness: { segment: typeof segment; single: typeof single };
  }
}
window.loudness = { segment, single };
