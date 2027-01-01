import type { StationKind } from '../../shared/levels/types.ts';
import type { GameEvent } from '../../shared/protocol.ts';
import type { Container } from '../../shared/recipes.ts';
import type { EventMap } from '../../shared/sim/types.ts';
import { mallet, noise, pluck, tone, type Voice } from './voices.ts';

/** 觸發音效時已知的設備與關卡資訊，用來區分機器與檯面、設備種類與包裝容器 */
export interface AudioEventContext {
  stationKind?: StationKind;
  stationItem?: string;
  container?: Container;
}

/** 每個音效都短而且頻率錯開人聲（約 300–3000 Hz 的能量放輕），通話時才聽得清楚朋友說話。 */
const SFX = {
  take: (v: Voice) => {
    tone(v, { freq: 420, to: 760, len: 0.08, gain: 0.35 });
    noise(v, { freq: 5200, len: 0.03, gain: 0.12 });
  },
  put: (v: Voice) => {
    tone(v, { freq: 190, to: 95, len: 0.11, gain: 0.6 });
    noise(v, { freq: 900, len: 0.03, gain: 0.2 });
  },
  chop: (v: Voice) => {
    tone(v, { freq: 260, to: 120, len: 0.05, gain: 0.4 });
    noise(v, { freq: 3800, len: 0.035, gain: 0.3, filter: 'highpass' });
  },
  cut: (v: Voice) => {
    mallet(v, 84, 0.2, 0.45);
    mallet({ ...v, t: v.t + 0.06 }, 88, 0.25, 0.45);
  },
  bread: (v: Voice) => {
    // 沾粉：輕輕拍粉兩下，高頻氣音為主、避開人聲中頻
    noise(v, { freq: 4800, to: 3600, len: 0.09, gain: 0.24, filter: 'bandpass', q: 0.9 });
    tone(v, { freq: 175, to: 115, len: 0.06, gain: 0.22 });
    noise(v, { freq: 5200, to: 3900, len: 0.07, gain: 0.18, filter: 'bandpass', q: 1.0, delay: 0.075 });
  },
  washed: (v: Voice) => {
    noise(v, { freq: 1800, to: 5200, len: 0.18, gain: 0.25 });
    mallet({ ...v, t: v.t + 0.1 }, 91, 0.3, 0.4);
  },
  plate: (v: Voice) => {
    tone(v, { freq: 2350, len: 0.16, gain: 0.16 });
    tone(v, { freq: 3170, len: 0.1, gain: 0.1 });
    tone(v, { freq: 210, to: 130, len: 0.07, gain: 0.35 });
  },
  dish: (v: Voice) => {
    for (const [i, n] of [79, 83, 86].entries()) mallet({ ...v, t: v.t + i * 0.06 }, n, 0.35, 0.5);
  },
  pizzaBox: (v: Voice) => {
    // 外帶披薩盒：紙盒蓋折合脆響＋輕壓收邊＋柔和完成小音（與瓷盤 plate / dish 區分）
    noise(v, { freq: 1800, to: 1100, len: 0.08, gain: 0.24, filter: 'bandpass', q: 0.9 });
    noise(v, { freq: 4200, len: 0.04, gain: 0.16, filter: 'highpass', delay: 0.045 });
    tone(v, { freq: 180, to: 110, len: 0.09, gain: 0.34, delay: 0.05 });
    mallet({ ...v, t: v.t + 0.095 }, 81, 0.16, 0.24);
  },
  cooked: (v: Voice) => {
    for (const [i, n] of [88, 88].entries()) {
      tone(v, { freq: 440 * 2 ** ((n - 69) / 12), len: 0.45, gain: 0.32, delay: i * 0.14 });
      tone(v, { freq: 880 * 2 ** ((n - 69) / 12), len: 0.2, gain: 0.1, delay: i * 0.14 });
    }
  },
  cookedOven: (v: Voice) => {
    // 披薩烤爐出爐：機械計時器單下清脆響鈴（與平底鍋雙音 cooked 區分）
    noise(v, { freq: 3800, len: 0.018, gain: 0.14, filter: 'highpass' });
    tone(v, { freq: 1568, len: 0.65, gain: 0.32, attack: 0.002 });
    tone(v, { freq: 1568 * 2.4, len: 0.28, gain: 0.11, attack: 0.002 });
  },
  cookedFryer: (v: Voice) => {
    // 炸鍋起鍋：濾籃抬離油面輕嘶＋上行雙音清脆提示
    noise(v, { freq: 3800, to: 5200, len: 0.12, gain: 0.16, filter: 'highpass' });
    mallet({ ...v, t: v.t + 0.03 }, 86, 0.24, 0.4);
    mallet({ ...v, t: v.t + 0.12 }, 93, 0.34, 0.44);
  },
  warn: (v: Voice) => {
    for (let i = 0; i < 3; i++) {
      tone(v, { freq: 990, type: 'triangle', len: 0.09, gain: 0.4, delay: i * 0.13 });
    }
  },
  burnt: (v: Voice) => {
    noise(v, { freq: 700, to: 180, len: 0.5, gain: 0.5, q: 0.7 });
    tone(v, { freq: 220, to: 110, type: 'triangle', len: 0.45, gain: 0.4 });
  },
  fire: (v: Voice) => {
    noise(v, { freq: 300, to: 1400, len: 0.6, gain: 0.6, q: 0.6, attack: 0.08 });
    tone(v, { freq: 140, to: 320, type: 'triangle', len: 0.35, gain: 0.4 });
  },
  out: (v: Voice) => {
    noise(v, { freq: 4200, to: 900, len: 0.55, gain: 0.4, filter: 'highpass' });
  },
  trash: (v: Voice) => {
    noise(v, { freq: 1100, len: 0.09, gain: 0.35 });
    tone(v, { freq: 150, to: 80, len: 0.16, gain: 0.5, delay: 0.04 });
  },
  drink: (v: Voice) => {
    // 飲料機：短氣泡嘶嘶聲＋上升小音
    noise(v, { freq: 4600, to: 7400, len: 0.2, gain: 0.22, filter: 'highpass', attack: 0.01 });
    tone(v, { freq: 360, to: 680, len: 0.1, gain: 0.18, delay: 0.05 });
  },
  iceCream: (v: Voice) => {
    // 冰淇淋櫃：輕脆挖取＋偏高冷色小叮聲
    noise(v, { freq: 5600, to: 3200, len: 0.08, gain: 0.14, filter: 'highpass' });
    mallet({ ...v, t: v.t + 0.03 }, 96, 0.22, 0.28);
  },
  stock: (v: Voice) => {
    // 自助餐補菜：餐盤落位低音＋輕微確認叮聲
    tone(v, { freq: 200, to: 120, len: 0.1, gain: 0.38 });
    mallet({ ...v, t: v.t + 0.05 }, 84, 0.16, 0.26);
  },
  pick: (v: Voice) => {
    // 自助餐客人夾菜：客人動作，保持很小聲
    noise(v, { freq: 4200, len: 0.045, gain: 0.07, filter: 'highpass' });
    tone(v, { freq: 280, to: 390, len: 0.07, gain: 0.1, delay: 0.015 });
  },
  door: (v: Voice) => {
    noise(v, { freq: 3600, len: 0.05, gain: 0.08, filter: 'highpass' });
    mallet(v, 81, 0.22, 0.36);
    mallet({ ...v, t: v.t + 0.14 }, 76, 0.34, 0.32);
  },
  chatter: (v: Voice) => playChatter(v, 0),
  order: (v: Voice) => {
    pluck(v, 76, 0.18, 0.5);
    pluck({ ...v, t: v.t + 0.09 }, 81, 0.25, 0.5);
  },
  serveGreen: (v: Voice) => {
    for (const [i, n] of [76, 79, 84, 88].entries()) mallet({ ...v, t: v.t + i * 0.055 }, n, 0.45, 0.55);
    coins(v, 4);
  },
  serveYellow: (v: Voice) => {
    for (const [i, n] of [76, 79, 84].entries()) mallet({ ...v, t: v.t + i * 0.06 }, n, 0.4, 0.5);
    coins(v, 2);
  },
  serveRed: (v: Voice) => {
    for (const [i, n] of [74, 79].entries()) mallet({ ...v, t: v.t + i * 0.08 }, n, 0.35, 0.5);
  },
  ask: (v: Voice) => {
    pluck(v, 74, 0.14, 0.45);
    pluck({ ...v, t: v.t + 0.08 }, 79, 0.2, 0.45);
  },
  cook: (v: Voice) => noise(v, { freq: 2400, to: 1500, len: 0.28, gain: 0.22, q: 0.8, attack: 0.03 }),
  cookOven: (v: Voice) => {
    // 烤爐入爐：輕扣爐門＋低溫熱風悶響（與平底鍋滋滋 cook 區分）
    tone(v, { freq: 220, to: 140, len: 0.075, gain: 0.3 });
    noise(v, { freq: 900, to: 420, len: 0.26, gain: 0.2, filter: 'lowpass', attack: 0.025 });
  },
  cookFryer: (v: Voice) => {
    // 炸鍋下籃：油面短促爆發泡聲＋細微金屬籃響
    noise(v, { freq: 3400, to: 2200, len: 0.32, gain: 0.24, filter: 'bandpass', q: 0.9, attack: 0.015 });
    tone(v, { freq: 1450, len: 0.045, gain: 0.08, delay: 0.01 });
  },
  // 指名結帳：像店裡的服務鈴，連按兩下，和訂單聲明顯不同
  call: (v: Voice) => {
    for (let i = 0; i < 2; i++) {
      mallet({ ...v, t: v.t + i * 0.2 }, 93, 0.5, 0.6);
      tone(v, { freq: 3520, len: 0.25, gain: 0.08, delay: i * 0.2 });
    }
  },
  collect: (v: Voice) => {
    mallet(v, 84, 0.3, 0.5);
    mallet({ ...v, t: v.t + 0.07 }, 91, 0.45, 0.55);
    coins(v, 5);
  },
  tip: (v: Voice) => coins({ ...v, t: Math.max(0, v.t - 0.2) }, 3),
  half: (v: Voice) => {
    for (const [i, n] of [72, 76, 79, 76, 84].entries()) mallet({ ...v, t: v.t + i * 0.11 }, n, 0.5, 0.5);
  },
  impatient: (v: Voice) => {
    // 客人快離開：低頻輕敲兩下＋微弱嘆氣，避開人聲與 warn（990Hz 急促三連嗶）
    tone(v, { freq: 250, to: 195, type: 'sine', attack: 0.012, len: 0.12, gain: 0.26 });
    noise(v, { freq: 620, len: 0.03, gain: 0.08, filter: 'bandpass', q: 1.4 });
    tone(v, { freq: 215, to: 165, type: 'sine', attack: 0.014, len: 0.15, gain: 0.24, delay: 0.18 });
    noise(v, { freq: 540, len: 0.035, gain: 0.07, filter: 'bandpass', q: 1.4, delay: 0.18 });
  },
  step: (v: Voice) => playStep(v, 0),
  miss: (v: Voice) => {
    tone(v, { freq: 330, to: 294, type: 'triangle', len: 0.22, gain: 0.45 });
    tone(v, { freq: 262, to: 208, type: 'triangle', len: 0.38, gain: 0.45, delay: 0.18 });
  },
  leave: (v: Voice) => {
    tone(v, { freq: 145, to: 78, len: 0.14, gain: 0.13 });
    noise(v, { freq: 260, len: 0.06, gain: 0.06, filter: 'lowpass' });
  },
  nope: (v: Voice) => {
    tone(v, { freq: 170, type: 'triangle', len: 0.07, gain: 0.45 });
    tone(v, { freq: 150, type: 'triangle', len: 0.09, gain: 0.45, delay: 0.09 });
  },
  rush: (v: Voice) => {
    for (let i = 0; i < 2; i++) {
      tone(v, { freq: 784, type: 'triangle', len: 0.12, gain: 0.45, delay: i * 0.22 });
      tone(v, { freq: 1047, type: 'triangle', len: 0.12, gain: 0.45, delay: i * 0.22 + 0.11 });
    }
  },
  end: (v: Voice) => {
    for (const n of [67, 72, 76])
      tone(v, { freq: 440 * 2 ** ((n - 69) / 12), type: 'triangle', len: 0.9, gain: 0.3 });
    noise(v, { freq: 6000, len: 0.6, gain: 0.12, filter: 'highpass' });
  },
  // 介面
  tap: (v: Voice) => tone(v, { freq: 620, to: 520, len: 0.045, gain: 0.3 }),
  back: (v: Voice) => tone(v, { freq: 480, to: 340, len: 0.07, gain: 0.3 }),
  ready: (v: Voice) => {
    pluck(v, 79, 0.2, 0.5);
    pluck({ ...v, t: v.t + 0.07 }, 84, 0.25, 0.5);
  },
  join: (v: Voice) => {
    pluck(v, 72, 0.2, 0.45);
    pluck({ ...v, t: v.t + 0.08 }, 76, 0.2, 0.45);
    pluck({ ...v, t: v.t + 0.16 }, 79, 0.3, 0.45);
  },
  gone: (v: Voice) => {
    pluck(v, 76, 0.2, 0.4);
    pluck({ ...v, t: v.t + 0.1 }, 69, 0.3, 0.4);
  },
  count: (v: Voice) => mallet(v, 72, 0.25, 0.7),
  go: (v: Voice) => {
    for (const n of [72, 79, 84]) mallet(v, n, 0.6, 0.5);
  },
  star: (v: Voice) => {
    for (const [i, n] of [84, 88, 91].entries()) mallet({ ...v, t: v.t + i * 0.05 }, n, 0.5, 0.55);
    noise(v, { freq: 7000, len: 0.35, gain: 0.08, filter: 'highpass' });
  },
  record: (v: Voice) => {
    for (const [i, n] of [72, 76, 79, 84, 88, 91].entries()) mallet({ ...v, t: v.t + i * 0.07 }, n, 0.6, 0.5);
  },
} as const;

function coins(v: Voice, count: number): void {
  for (let i = 0; i < count; i++) {
    tone(v, { freq: 1980 + i * 140, len: 0.12, gain: 0.12, delay: 0.24 + i * 0.07 });
  }
}

export type SfxName = keyof typeof SFX;
export const SFX_NAMES = Object.keys(SFX) as SfxName[];

export interface ChatterSyllable {
  delay: number;
  len: number;
  freq: number;
  to: number;
  gain: number;
}

export interface ChatterSpec {
  syllables: readonly ChatterSyllable[];
  /** 總長（秒），固定落在 0.6–1.2 秒之間 */
  duration: number;
}

/** 門聲主音的基準音量；說話聲必須嚴格低於它的一半 */
export const DOOR_GAIN = 0.36;

/**
 * 依客人編號產生 3–6 個短音節的嘰哩咕嚕規格（純函式）。
 * 頻率落在 170–280 Hz 避開通話人聲主要頻帶（300–3000 Hz），音量不到門聲的一半。
 */
export function chatterSpec(guestId: number): ChatterSpec {
  let seed = (Math.imul(guestId | 0, 2654435761) ^ 0x9e3779b9) >>> 0;
  const next = () => {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return seed / 4294967296;
  };
  const count = 3 + Math.floor(next() * 4);
  const baseFreq = 170 + next() * 90;
  const targetDuration = 0.65 + next() * 0.45;
  const slot = targetDuration / count;
  const syllables: ChatterSyllable[] = [];
  for (let i = 0; i < count; i++) {
    const len = Math.max(0.06, slot * (0.55 + next() * 0.2));
    const start = i === count - 1 ? Math.max(i * slot, targetDuration - len) : i * slot + next() * slot * 0.1;
    const freq = baseFreq * (0.9 + next() * 0.24);
    const to = Math.max(150, Math.min(295, freq * (0.88 + next() * 0.24)));
    const gain = 0.09 + next() * 0.04;
    syllables.push({ delay: start, len, freq, to, gain });
  }
  const last = syllables[syllables.length - 1]!;
  return { syllables, duration: last.delay + last.len };
}

/** 播放隨客人編號變化的柔和嘰哩咕嚕聲 */
export function playChatter(v: Voice, guestId: number): void {
  for (const s of chatterSpec(guestId).syllables) {
    tone(v, {
      freq: s.freq,
      to: s.to,
      type: 'sine',
      attack: 0.014,
      len: s.len,
      gain: s.gain,
      delay: s.delay,
    });
  }
}

/** 播放自己的極輕腳步聲；parity 讓左右腳音高微幅交替，減少機械感 */
export function playStep(v: Voice, parity = 0): void {
  const shift = parity % 2 === 0 ? 1 : 1.06;
  tone(v, { freq: 125 * shift, to: 78 * shift, type: 'sine', attack: 0.004, len: 0.045, gain: 0.09 });
  noise(v, { freq: 3400 * shift, len: 0.025, gain: 0.03, filter: 'highpass' });
}

/** 大家一定要聽到的聲音另外放大，讓它比背景音樂大約 8 dB（量法：tools/loudness） */
const TRIM: Partial<Record<SfxName, number>> = {
  door: 3,
  warn: 3.6,
  burnt: 3,
  fire: 3.2,
  rush: 2.6,
  order: 1.8,
};

export const playSfx = (name: SfxName, v: Voice): void =>
  SFX[name]({ ...v, gain: v.gain * (TRIM[name] ?? 1) });

/** 遊戲事件 → 音效；null 表示這個事件不出聲 */
export function sfxFor(e: GameEvent, ctx?: AudioEventContext): SfxName | null {
  const name = e.e as keyof EventMap;
  switch (name) {
    case 'guest':
      return 'door';
    case 'seat':
      return 'ask';
    case 'follow':
      return 'take';
    case 'unfollow':
      return 'put';
    case 'party':
      return 'half'; // 整桌客人的預告：和換菜單同一段提醒，大事都用這一段
    case 'bell':
      return (e.x as EventMap['bell'] | undefined)?.kind === 'ring' ? 'rush' : 'half';
    case 'take': {
      // 只有從飲料機／冰淇淋櫃取用才響專屬音；從檯面拿起改回一般拿取聲
      if (ctx?.stationKind === 'dispenser') {
        const p = (e.x as EventMap['take'] | undefined)?.p;
        if (p === 'cola' || p === 'winter-melon-tea' || p === 'soy-milk' || p === 'black-tea') return 'drink';
        if (p === 'ice-cream') return 'iceCream';
      }
      return 'take';
    }
    case 'plate': {
      const dish = (e.x as EventMap['plate'] | undefined)?.dish;
      if (ctx?.container === 'box' && dish) return 'pizzaBox';
      return dish ? 'dish' : 'plate';
    }
    case 'cook':
      if (ctx?.stationItem === 'bake') return 'cookOven';
      if (ctx?.stationItem === 'fry') return 'cookFryer';
      return 'cook';
    case 'cooked':
      if (ctx?.stationItem === 'bake') return 'cookedOven';
      if (ctx?.stationItem === 'fry') return 'cookedFryer';
      return 'cooked';
    case 'serve': {
      const { mood, more } = e.x as unknown as EventMap['serve'];
      if (more) return 'tip'; // 這位客人還有別的菜沒到：先給輕輕的金幣聲
      return mood === 'green' ? 'serveGreen' : mood === 'yellow' ? 'serveYellow' : 'serveRed';
    }
    default:
      return Object.hasOwn(SFX, name) ? (name as SfxName) : null;
  }
}

/** 只有動手的人自己需要聽到的聲音；隊友的動作放小聲，免得四個人時太吵 */
const PERSONAL: ReadonlySet<SfxName> = new Set([
  'take',
  'put',
  'plate',
  'pizzaBox',
  'cut',
  'bread',
  'washed',
  'trash',
  'nope',
  'ask',
  'cook',
  'cookOven',
  'cookFryer',
  'stock',
  'drink',
  'iceCream',
  'step',
]);

export function loudness(name: SfxName, mine: boolean): number {
  if (mine || !PERSONAL.has(name)) return 1;
  return name === 'nope' || name === 'step' ? 0 : 0.3;
}
