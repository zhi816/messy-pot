/** ITU-R BS.1770 響度（積分、最大瞬時）和 4 倍超取樣的真實峰值；輸入是 48 kHz */

type Biquad = [b0: number, b1: number, b2: number, a1: number, a2: number];

/** K 加權兩級濾波器（48 kHz 的標準係數） */
const SHELF: Biquad = [1.53512485958697, -2.69169618940638, 1.19839281085285, -1.69065929318241, 0.73248077421585];
const HIGHPASS: Biquad = [1, -2, 1, -1.99004745483398, 0.99007225036621];

function filter(x: Float32Array | Float64Array, [b0, b1, b2, a1, a2]: Biquad): Float64Array {
  const y = new Float64Array(x.length);
  let x1 = 0;
  let x2 = 0;
  let y1 = 0;
  let y2 = 0;
  for (let i = 0; i < x.length; i++) {
    const v = x[i]!;
    const out = b0 * v + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2;
    y[i] = out;
    x2 = x1;
    x1 = v;
    y2 = y1;
    y1 = out;
  }
  return y;
}

const lufs = (power: number): number => -0.691 + 10 * Math.log10(power + 1e-20);

/** 每 100 ms 移一次的 400 ms 區塊能量（左右聲道相加） */
function blocks(channels: Float32Array[], rate: number): number[] {
  const size = Math.round(rate * 0.4);
  const hop = Math.round(rate * 0.1);
  const weighted = channels.map((c) => filter(filter(c, SHELF), HIGHPASS));
  const out: number[] = [];
  for (let start = 0; start + size <= weighted[0]!.length; start += hop) {
    let sum = 0;
    for (const c of weighted) {
      for (let i = start; i < start + size; i++) sum += c[i]! * c[i]!;
    }
    out.push(sum / size);
  }
  return out;
}

const mean = (xs: number[]): number => xs.reduce((a, b) => a + b, 0) / (xs.length || 1);

export interface Loudness {
  /** 積分響度 LUFS（含 -70 絕對、-10 相對閘門） */
  integrated: number;
  /** 最響的 400 ms，LUFS */
  momentary: number;
  /** 真實峰值 dBTP */
  truePeak: number;
}

export function measure(channels: Float32Array[], rate = 48000): Loudness {
  const all = blocks(channels, rate);
  const loud = all.filter((p) => lufs(p) > -70);
  const gate = lufs(mean(loud)) - 10;
  return {
    integrated: lufs(mean(loud.filter((p) => lufs(p) > gate))),
    momentary: lufs(all.reduce((m, p) => Math.max(m, p), 0)),
    truePeak: truePeak(channels),
  };
}

/** 相鄰取樣之間補 3 個點（加窗 sinc），找出解碼後類比波形的最高點 */
export function truePeak(channels: Float32Array[]): number {
  const half = 12;
  const phases = [0.25, 0.5, 0.75].map((frac) =>
    Array.from({ length: half * 2 }, (_, k) => {
      const t = k - half + 1 - frac;
      const window = 0.5 + 0.5 * Math.cos((Math.PI * t) / half);
      return (Math.sin(Math.PI * t) / (Math.PI * t)) * window;
    }),
  );
  let peak = 0;
  for (const c of channels) {
    for (let i = 0; i < c.length; i++) {
      peak = Math.max(peak, Math.abs(c[i]!));
      // 只有附近夠大的地方才需要補點
      if (Math.abs(c[i]!) < peak * 0.5 || i < half || i + half >= c.length) continue;
      for (const taps of phases) {
        let v = 0;
        for (let k = 0; k < taps.length; k++) v += c[i - half + 1 + k]! * taps[k]!;
        peak = Math.max(peak, Math.abs(v));
      }
    }
  }
  return 20 * Math.log10(peak + 1e-12);
}
