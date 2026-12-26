/**
 * 喊話的聲音：每個角色一種音色，每句話一種語氣。全部用 Web Audio 即時合成，不是真的字，
 * 沒有錄音、取樣或其他遊戲的素材（登記在 docs/art/ASSET_REGISTER.md）。
 */
import { noise, tone, type Voice } from './voices.ts';

type Vowel = 'a' | 'i' | 'u' | 'e' | 'o';

/** 母音的兩個共鳴峰（Hz），角色再依頭的大小整組上下移 */
const VOWELS: Readonly<Record<Vowel, readonly [number, number]>> = {
  a: [900, 1500],
  i: [380, 2500],
  u: [420, 950],
  e: [620, 2100],
  o: [580, 1050],
};

interface Character {
  /** 和 play/model/looks.ts 的角色 id 一樣；自己搭配是 'custom' */
  id: string;
  /** 說話的基準音高（Hz） */
  pitch: number;
  wave: OscillatorType;
  /** 共鳴峰倍率：大於 1 聽起來小隻，小於 1 聽起來圓滾滾 */
  size: number;
  /** 共鳴的尖銳度 */
  q: number;
  /** 直接聲的比例與低通頻率：越多越悶、越圓 */
  body: number;
  soft: number;
  /** 抖音：每秒次數與深度（音高的比例） */
  vibrato: readonly [rate: number, depth: number];
  /** 說話快慢，1 是標準 */
  tempo: number;
  /** 每個音節開頭的小聲響 */
  onset: 'none' | 'pop' | 'bubble' | 'click' | 'breath';
  /** 讓八個角色聽起來一樣大聲，用離線算圖量出來的 */
  level: number;
}

/** 順序就是 look.who（0 是自己搭配） */
export const EMOTE_CAST: readonly Character[] = [
  // 自己搭配：中性、不搶戲
  {
    id: 'custom',
    pitch: 340,
    wave: 'triangle',
    size: 1,
    q: 3,
    body: 0.5,
    soft: 1800,
    vibrato: [6, 0.012],
    tempo: 1,
    onset: 'none',
    level: 0.47,
  },
  // 荷包蛋（男）：暖暖的、懶洋洋
  {
    id: 'egg',
    pitch: 235,
    wave: 'sawtooth',
    size: 0.92,
    q: 4,
    body: 0.45,
    soft: 1100,
    vibrato: [5, 0.01],
    tempo: 1.08,
    onset: 'none',
    level: 0.8,
  },
  // 菇菇（女）：軟軟悶悶，像含著一口泡泡
  {
    id: 'mushroom',
    pitch: 415,
    wave: 'triangle',
    size: 0.95,
    q: 5,
    body: 0.85,
    soft: 900,
    vibrato: [7, 0.022],
    tempo: 1.05,
    onset: 'bubble',
    level: 0.34,
  },
  // 番茄（女）：亮、彈、有精神
  {
    id: 'tomato',
    pitch: 520,
    wave: 'square',
    size: 1.16,
    q: 4.5,
    body: 0.2,
    soft: 2600,
    vibrato: [6, 0.01],
    tempo: 0.94,
    onset: 'pop',
    level: 0.39,
  },
  // 小芽（男）：小弟弟，尖尖的往上勾
  {
    id: 'sprout',
    pitch: 390,
    wave: 'square',
    size: 1.34,
    q: 5,
    body: 0.25,
    soft: 2200,
    vibrato: [9, 0.03],
    tempo: 0.92,
    onset: 'none',
    level: 0.8,
  },
  // 冰淇淋（女）：最高、清甜、帶一點氣音
  {
    id: 'icecream',
    pitch: 640,
    wave: 'sine',
    size: 1.25,
    q: 2,
    body: 0.9,
    soft: 4200,
    vibrato: [6.5, 0.028],
    tempo: 1.02,
    onset: 'breath',
    level: 0.21,
  },
  // 辣椒（男）：衝、沙啞、咬字俐落
  {
    id: 'chili',
    pitch: 295,
    wave: 'sawtooth',
    size: 1.08,
    q: 2.2,
    body: 0.2,
    soft: 3200,
    vibrato: [28, 0.045],
    tempo: 0.88,
    onset: 'click',
    level: 0.76,
  },
  // 飯糰（男）：低低圓圓，慢半拍
  {
    id: 'onigiri',
    pitch: 172,
    wave: 'sawtooth',
    size: 0.74,
    q: 5,
    body: 0.7,
    soft: 650,
    vibrato: [4.5, 0.016],
    tempo: 1.14,
    onset: 'none',
    level: 0.83,
  },
  // 炸蝦（男）：脆脆的鼻音
  {
    id: 'shrimp',
    pitch: 325,
    wave: 'square',
    size: 0.86,
    q: 6,
    body: 0.2,
    soft: 1500,
    vibrato: [5.5, 0.008],
    tempo: 0.96,
    onset: 'click',
    level: 0.68,
  },
];

interface Syllable {
  /** 開始與長度（秒，tempo = 1 時） */
  at: number;
  len: number;
  /** 起點和終點相對基準音高幾個半音 */
  from: number;
  to: number;
  vowel: Vowel;
  /** 中途先到這個半音再轉向終點（開心的彈跳） */
  via?: number;
}

interface Line {
  syllables: readonly Syllable[];
  /** 這句話的力道 */
  gain: number;
  /** 抖音深度倍率 */
  shake: number;
}

/** 順序和 play/model/hud.ts 的 EMOTES 一樣 */
export const EMOTE_LINES: readonly Line[] = [
  // 我來切！——幹勁十足的三下
  {
    gain: 1,
    shake: 1,
    syllables: [
      { at: 0, len: 0.11, from: 0, to: 2, vowel: 'o' },
      { at: 0.13, len: 0.1, from: 4, to: 4, vowel: 'a' },
      { at: 0.25, len: 0.21, from: 8, to: 2, vowel: 'e' },
    ],
  },
  // 給我盤子——尾音往上，像在問
  {
    gain: 0.95,
    shake: 1,
    syllables: [
      { at: 0, len: 0.11, from: 2, to: 2, vowel: 'e' },
      { at: 0.13, len: 0.11, from: -1, to: -1, vowel: 'o' },
      { at: 0.27, len: 0.24, from: 1, to: 9, vowel: 'a' },
    ],
  },
  // 快燒焦了——急：短、密、一路往上
  {
    gain: 1.05,
    shake: 2,
    syllables: [
      { at: 0, len: 0.075, from: 6, to: 9, vowel: 'i' },
      { at: 0.085, len: 0.075, from: 7, to: 10, vowel: 'a' },
      { at: 0.17, len: 0.075, from: 9, to: 12, vowel: 'i' },
      { at: 0.255, len: 0.17, from: 13, to: 9, vowel: 'a' },
    ],
  },
  // 幫我一下——拉長、拜託
  {
    gain: 0.9,
    shake: 3,
    syllables: [
      { at: 0, len: 0.19, from: 5, to: 2, vowel: 'a' },
      { at: 0.22, len: 0.32, from: 0, to: 6, vowel: 'u' },
    ],
  },
  // 好耶！——開心地跳上去
  {
    gain: 1,
    shake: 1.5,
    syllables: [
      { at: 0, len: 0.12, from: 0, to: 4, vowel: 'o' },
      { at: 0.15, len: 0.36, from: 7, via: 15, to: 12, vowel: 'e' },
    ],
  },
  // 抱歉！——小聲、往下掉
  {
    gain: 0.75,
    shake: 2,
    syllables: [
      { at: 0, len: 0.2, from: 3, to: 0, vowel: 'a' },
      { at: 0.23, len: 0.3, from: -1, to: -6, vowel: 'u' },
    ],
  },
];

/** 這句話要唸多久（秒） */
export function emoteDuration(who: number, line: number): number {
  const c = EMOTE_CAST[who] ?? EMOTE_CAST[0]!;
  const last = EMOTE_LINES[line]?.syllables.at(-1);
  return last ? (last.at + last.len) * c.tempo : 0;
}

/** 整體音量：要比燒焦警告（warn）小聲 */
const LEVEL = 0.16;
const FLOOR = 0.0001;
const semitones = (base: number, n: number): number => base * 2 ** (n / 12);

function syllable(v: Voice, c: Character, line: Line, s: Syllable): void {
  const t = v.t + s.at * c.tempo;
  const len = s.len * c.tempo;
  const osc = v.ctx.createOscillator();
  osc.type = c.wave;
  osc.frequency.setValueAtTime(semitones(c.pitch, s.from), t);
  if (s.via !== undefined) {
    osc.frequency.exponentialRampToValueAtTime(semitones(c.pitch, s.via), t + len * 0.45);
  }
  osc.frequency.exponentialRampToValueAtTime(semitones(c.pitch, s.to), t + len);

  const [rate, depth] = c.vibrato;
  const lfo = v.ctx.createOscillator();
  const swing = v.ctx.createGain();
  lfo.frequency.value = rate;
  swing.gain.value = c.pitch * depth * line.shake;
  lfo.connect(swing).connect(osc.frequency);

  const env = v.ctx.createGain();
  const peak = Math.max(FLOOR, v.gain * LEVEL * line.gain * c.level);
  const attack = Math.min(0.02, len * 0.25);
  env.gain.setValueAtTime(FLOOR, t);
  env.gain.exponentialRampToValueAtTime(peak, t + attack);
  env.gain.exponentialRampToValueAtTime(peak * 0.7, t + len * 0.7);
  env.gain.exponentialRampToValueAtTime(FLOOR, t + len);
  env.connect(v.out);

  const [first, second] = VOWELS[s.vowel];
  for (const [freq, amount] of [
    [first, 1.2],
    [second, 0.8],
  ] as const) {
    const formant = v.ctx.createBiquadFilter();
    const mix = v.ctx.createGain();
    formant.type = 'bandpass';
    formant.frequency.value = freq * c.size;
    formant.Q.value = c.q;
    mix.gain.value = amount;
    osc.connect(formant).connect(mix).connect(env);
  }
  const low = v.ctx.createBiquadFilter();
  const direct = v.ctx.createGain();
  low.type = 'lowpass';
  low.frequency.value = c.soft;
  direct.gain.value = c.body;
  osc.connect(low).connect(direct).connect(env);

  for (const source of [osc, lfo]) {
    source.start(t);
    source.stop(t + len + 0.02);
  }

  const at = { ...v, t };
  const g = line.gain * c.level;
  if (c.onset === 'pop') {
    tone(at, { freq: c.pitch * 2.6, to: c.pitch * 1.3, len: 0.025, gain: 0.07 * g });
  } else if (c.onset === 'bubble') {
    tone(at, { freq: c.pitch * 0.8, to: c.pitch * 2.2, len: 0.04, gain: 0.09 * g });
  } else if (c.onset === 'click') {
    noise(at, { freq: 3600 * c.size, len: 0.012, gain: 0.07 * g });
  } else if (c.onset === 'breath') {
    noise(at, { freq: 5200, len: len * 0.8, gain: 0.028 * g, filter: 'highpass', attack: 0.02 });
  }
}

/** 播一句喊話。who 是 look.who，line 是表情編號；超出範圍就用自己搭配的聲音或不出聲 */
export function playEmote(v: Voice, who: number, line: number): void {
  const c = EMOTE_CAST[who] ?? EMOTE_CAST[0]!;
  const says = EMOTE_LINES[line];
  if (!says) return;
  for (const s of says.syllables) syllable(v, c, says, s);
}

/** 同時最多幾個人的聲音；第二、第三個放小聲，再多就只看泡泡 */
const CROWD = [1, 0.65, 0.45] as const;
/** 燒焦、著火、指名的警告聲響過之後，喊話要讓開 */
export const EMOTE_DUCK = 0.4;

/** 四個人一起連續喊也不吵：依目前正在出聲的人數決定這一句的音量（0 = 不出聲） */
export class EmoteGate {
  private ends: number[] = [];

  decide(nowSec: number, durationSec: number, warning: boolean): number {
    this.ends = this.ends.filter((end) => end > nowSec);
    const gain = CROWD[this.ends.length];
    if (gain === undefined) return 0;
    this.ends.push(nowSec + durationSec);
    return warning ? gain * EMOTE_DUCK : gain;
  }
}
