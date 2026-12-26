import type { Track, TrackSet } from './tracks.ts';

/** 檔案前後各多接這麼多秒的循環（tools/music/encode.py 的 PAD） */
export const PAD = 0.25;
/** 接點前這麼多秒慢慢換成檔案開頭多接的那一段，壓縮造成的差別才不會變成「喀」一聲 */
const SEAM = 0.03;

export interface Music {
  /** 換到哪一組曲子；null 是安靜 */
  play(set: TrackSet | null, rush: boolean): void;
  /** 音量是 0 就不下載、不解碼、不播 */
  hear(on: boolean): void;
  /** 遊戲暫停時停下來，放開後從停下的地方接著播 */
  hold(on: boolean): void;
  stop(): void;
}

interface Playing {
  track: Track;
  source: AudioBufferSourceNode;
  gain: GainNode;
  /** 第一拍的時間（ctx.currentTime） */
  at: number;
}

async function download(url: string): Promise<ArrayBuffer> {
  const res = await fetch(url, { priority: 'low' } as RequestInit);
  if (!res.ok) throw new Error(`music ${res.status}`);
  return res.arrayBuffer();
}

/** 下一個整拍的時間，至少在 now 之後 */
export function nextBeat(startedAt: number, bpm: number, now: number): number {
  const beat = 60 / bpm;
  return startedAt + Math.ceil(Math.max(0, now - startedAt) / beat - 1e-6) * beat;
}

/** 讓循環的最後一小段漸漸變成開頭前面的那一段，接回開頭時波形就是連續的 */
export function smoothSeam(data: Float32Array, rate: number, loop: number): void {
  const start = Math.round(PAD * rate);
  const end = Math.round((PAD + loop) * rate);
  const n = Math.round(SEAM * rate);
  if (end > data.length || n > start) return;
  for (let i = 1; i <= n; i++) {
    const k = 1 - (i - 1) / n;
    data[end - i] = data[end - i]! * (1 - k) + data[start - i]! * k;
  }
}

/**
 * 背景音樂：進到那家店才下載那一家的曲子，先主曲、再快版。
 * 壓縮檔留在記憶體（一首不到 1 MB），解開的聲音只留正在用的這一組（一分鐘約 23 MB）。
 * 沒有音樂也能玩，下載或解碼失敗就安靜，下次換場景再試。
 */
export function createMusic(ctx: BaseAudioContext, out: AudioNode, load = download): Music {
  const files = new Map<string, Promise<ArrayBuffer>>();
  const ready = new Map<Track, AudioBuffer>();
  let set: TrackSet | null = null;
  let rush = false;
  let audible = false;
  let playing: Playing | null = null;
  let held = false;
  /** 暫停時停在哪一首的第幾秒 */
  let rest: { track: Track; from: number } | null = null;
  let loading: TrackSet | null = null;

  const active = (): TrackSet | null => (audible && !held ? set : null);

  const fadeOut = (at: number, seconds: number): void => {
    if (!playing) return;
    const { gain, source, track } = playing;
    gain.gain.setTargetAtTime(0, at, seconds / 4);
    source.stop(at + seconds);
    // 暫停只是停一下，解開的聲音留著
    if (!held) ready.delete(track);
    playing = null;
  };

  const start = (track: Track, buffer: AudioBuffer): void => {
    const now = ctx.currentTime + 0.05;
    // 主曲換快版要對在拍子上；其他時候慢慢進來
    const at = playing ? nextBeat(playing.at, playing.track.bpm, now) : now;
    const fadeIn = playing ? 0.04 : 0.6;
    const from = !playing && rest?.track === track ? rest.from : 0;
    rest = null;
    fadeOut(at, 0.3);
    const source = ctx.createBufferSource();
    const gain = ctx.createGain();
    source.buffer = buffer;
    source.loop = true;
    source.loopStart = PAD;
    source.loopEnd = PAD + track.loop;
    gain.gain.setValueAtTime(0, at);
    gain.gain.setTargetAtTime(1, at, fadeIn / 4);
    source.connect(gain).connect(out);
    source.onended = () => gain.disconnect();
    source.start(at, PAD + from);
    playing = { track, source, gain, at: at - from };
  };

  const sync = (): void => {
    const want = active();
    if (playing && playing.track !== want?.main && playing.track !== want?.rush) {
      fadeOut(ctx.currentTime, 0.4);
    }
    if (!want) {
      if (!held || !audible) ready.clear();
      return;
    }
    // 快版還沒好就繼續播主曲
    const track = (rush && want.rush && ready.has(want.rush) && want.rush) || want.main;
    if (playing?.track === track || (rush && playing?.track === want.rush)) return;
    const buffer = ready.get(track);
    if (buffer) start(track, buffer);
  };

  const decode = async (track: Track): Promise<AudioBuffer> => {
    let file = files.get(track.url);
    if (!file) {
      file = load(track.url);
      files.set(track.url, file);
      file.catch(() => files.delete(track.url));
    }
    // decodeAudioData 會拿走傳進去的資料，所以給它一份複本
    const buffer = await ctx.decodeAudioData((await file).slice(0));
    for (let c = 0; c < buffer.numberOfChannels; c++) {
      smoothSeam(buffer.getChannelData(c), buffer.sampleRate, track.loop);
    }
    return buffer;
  };

  const prepare = async (want: TrackSet): Promise<void> => {
    if (loading === want) return;
    loading = want;
    try {
      const order = rush && want.rush ? [want.rush, want.main] : [want.main, want.rush];
      for (const track of order) {
        if (!track || ready.has(track) || playing?.track === track) continue;
        // 已經在播快版，就用不到主曲了
        if (rush && track === want.main && playing?.track === want.rush) continue;
        const buffer = await decode(track);
        if (active() !== want) return;
        ready.set(track, buffer);
        sync();
      }
    } catch {
      // 沒網路或這支手機解不開：安靜
    } finally {
      if (loading === want) loading = null;
    }
  };

  const update = (): void => {
    sync();
    const want = active();
    if (want) void prepare(want);
  };

  return {
    play(next, nextRush) {
      if (next === set && nextRush === rush) return;
      if (next !== set) {
        ready.clear();
        rest = null;
      }
      set = next;
      rush = nextRush;
      update();
    },
    hear(on) {
      if (on === audible) return;
      audible = on;
      rest = null;
      update();
    },
    hold(on) {
      if (on === held) return;
      held = on;
      if (on && playing) {
        const { track, at } = playing;
        rest = { track, from: Math.max(0, ctx.currentTime - at) % track.loop };
      }
      update();
    },
    stop() {
      audible = false;
      sync();
    },
  };
}
