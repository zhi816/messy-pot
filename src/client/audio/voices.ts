/**
 * 用 Web Audio 即時合成的聲音，全部自己寫，沒有任何錄音檔或取樣（登記在 docs/art/ASSET_REGISTER.md）。
 * 每個函式畫出一個短音，放到指定的輸出節點上，播完自動釋放。
 */
export interface Voice {
  ctx: BaseAudioContext;
  out: AudioNode;
  /** 開始時間（秒，AudioContext 時間） */
  t: number;
  /** 音量倍率 */
  gain: number;
}

const FLOOR = 0.0001;
const noiseCache = new WeakMap<BaseAudioContext, AudioBuffer>();

export function noiseBuffer(ctx: BaseAudioContext): AudioBuffer {
  let buffer = noiseCache.get(ctx);
  if (!buffer) {
    buffer = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate);
    const data = buffer.getChannelData(0);
    let seed = 1;
    for (let i = 0; i < data.length; i++) {
      seed = (Math.imul(seed, 1664525) + 1013904223) | 0;
      data[i] = seed / 2147483648;
    }
    noiseCache.set(ctx, buffer);
  }
  return buffer;
}

export const midi = (note: number): number => 440 * 2 ** ((note - 69) / 12);

interface ToneOptions {
  freq: number;
  /** 滑到這個頻率 */
  to?: number;
  type?: OscillatorType;
  /** 起音與總長（秒） */
  attack?: number;
  len: number;
  gain?: number;
  delay?: number;
}

export function tone(v: Voice, o: ToneOptions): void {
  const t = v.t + (o.delay ?? 0);
  const osc = v.ctx.createOscillator();
  const env = v.ctx.createGain();
  osc.type = o.type ?? 'sine';
  osc.frequency.setValueAtTime(o.freq, t);
  if (o.to) osc.frequency.exponentialRampToValueAtTime(o.to, t + o.len);
  const peak = Math.max(FLOOR, v.gain * (o.gain ?? 1));
  env.gain.setValueAtTime(FLOOR, t);
  env.gain.exponentialRampToValueAtTime(peak, t + (o.attack ?? 0.004));
  env.gain.exponentialRampToValueAtTime(FLOOR, t + o.len);
  osc.connect(env).connect(v.out);
  osc.start(t);
  osc.stop(t + o.len + 0.02);
}

interface NoiseOptions {
  /** 濾波器中心頻率，可滑到 to */
  freq: number;
  to?: number;
  filter?: BiquadFilterType;
  q?: number;
  attack?: number;
  len: number;
  gain?: number;
  delay?: number;
}

export function noise(v: Voice, o: NoiseOptions): void {
  const t = v.t + (o.delay ?? 0);
  const src = v.ctx.createBufferSource();
  const filter = v.ctx.createBiquadFilter();
  const env = v.ctx.createGain();
  src.buffer = noiseBuffer(v.ctx);
  src.loop = true;
  filter.type = o.filter ?? 'bandpass';
  filter.Q.value = o.q ?? 1;
  filter.frequency.setValueAtTime(o.freq, t);
  if (o.to) filter.frequency.exponentialRampToValueAtTime(o.to, t + o.len);
  const peak = Math.max(FLOOR, v.gain * (o.gain ?? 1));
  env.gain.setValueAtTime(FLOOR, t);
  env.gain.exponentialRampToValueAtTime(peak, t + (o.attack ?? 0.003));
  env.gain.exponentialRampToValueAtTime(FLOOR, t + o.len);
  src.connect(filter).connect(env).connect(v.out);
  // 從不同位置開始，連續播放才不會像同一個聲音
  src.start(t, (t * 7.31) % 0.9);
  src.stop(t + o.len + 0.02);
}

/** 木琴般的短音：基音加一個很快消失的高泛音 */
export function mallet(v: Voice, note: number, len = 0.35, gain = 1): void {
  const f = midi(note);
  tone(v, { freq: f, len, gain: 0.8 * gain });
  tone(v, { freq: f * 3.93, len: 0.07, gain: 0.25 * gain });
}

/** 撥弦：三角波快速衰減 */
export function pluck(v: Voice, note: number, len = 0.22, gain = 1): void {
  tone(v, { freq: midi(note), type: 'triangle', len, gain: 0.7 * gain, attack: 0.002 });
  noise(v, { freq: 2400, len: 0.015, gain: 0.15 * gain });
}

export function bass(v: Voice, note: number, len = 0.3, gain = 1): void {
  const f = midi(note);
  tone(v, { freq: f, type: 'triangle', len, gain: 0.9 * gain, attack: 0.008 });
  tone(v, { freq: f * 2, len: len * 0.5, gain: 0.2 * gain });
}
