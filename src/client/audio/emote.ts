/**
 * 喊話的聲音（測試版，宇 2026-12-26 判 70 分先用，之後要換正式版）：
 * 八個角色各一條人聲音軌（assets/emotes-test/*.m4a），每條切成六句語氣。
 * 來源：Fish Audio 通用預設人聲（s2.1-pro-free，無 reference_id、非克隆特定真人）
 * 生成短句後逐角色升調柔化；商用條款尚未核對，正式版前必須確認或換授權聲音包。
 * 登記在 docs/art/ASSET_REGISTER.md；待辦見 docs/ISSUES.md 問題 9、10。
 */

import chiliUrl from '../../../assets/emotes-test/chili.m4a?url';
import eggUrl from '../../../assets/emotes-test/egg.m4a?url';
import icecreamUrl from '../../../assets/emotes-test/icecream.m4a?url';
import mushroomUrl from '../../../assets/emotes-test/mushroom.m4a?url';
import onigiriUrl from '../../../assets/emotes-test/onigiri.m4a?url';
import shrimpUrl from '../../../assets/emotes-test/shrimp.m4a?url';
import sproutUrl from '../../../assets/emotes-test/sprout.m4a?url';
import tomatoUrl from '../../../assets/emotes-test/tomato.m4a?url';
import type { Voice } from './voices.ts';

export interface EmoteCharacter {
  /** 和 play/model/looks.ts 的角色 id 一樣 */
  id: string;
  url: string;
  /** 六句在音軌裡的長度（秒），順序和 play/model/hud.ts 的 EMOTES 一樣 */
  slices: readonly number[];
}

/** 順序和 play/model/looks.ts 的 CHARACTERS 一樣；look.who 從 1 開始，所以查表要減 1 */
export const EMOTE_CAST: readonly EmoteCharacter[] = [
  { id: 'egg', url: eggUrl, slices: [0.872, 0.953, 0.752, 1.107, 0.878, 1.071] },
  { id: 'mushroom', url: mushroomUrl, slices: [0.994, 1.109, 0.852, 1.272, 1.006, 1.236] },
  { id: 'tomato', url: tomatoUrl, slices: [0.945, 1.046, 0.796, 1.202, 0.951, 1.167] },
  { id: 'sprout', url: sproutUrl, slices: [0.684, 0.743, 0.589, 0.855, 0.685, 0.835] },
  { id: 'icecream', url: icecreamUrl, slices: [0.674, 0.733, 0.587, 0.855, 0.667, 0.823] },
  { id: 'chili', url: chiliUrl, slices: [0.743, 0.817, 0.632, 0.943, 0.75, 0.911] },
  { id: 'onigiri', url: onigiriUrl, slices: [0.879, 0.972, 0.754, 1.12, 0.887, 1.092] },
  { id: 'shrimp', url: shrimpUrl, slices: [0.836, 0.937, 0.721, 1.073, 0.85, 1.037] },
];

/** 六句的語氣（生成參數：音高倍率、速度倍率、音量）；測試版之後換正式版照此重出 */
export const EMOTE_LINES = [
  { name: '我來切', pitch: 1.05, tempo: 1.08, gain: 1 },
  { name: '給我盤子', pitch: 1.1, tempo: 0.95, gain: 0.95 },
  { name: '快燒焦了', pitch: 1.18, tempo: 1.28, gain: 1.05 },
  { name: '幫我一下', pitch: 0.96, tempo: 0.82, gain: 0.9 },
  { name: '好耶', pitch: 1.14, tempo: 1.05, gain: 1 },
  { name: '抱歉', pitch: 0.88, tempo: 0.85, gain: 0.75 },
] as const;

const castOf = (who: number): EmoteCharacter => EMOTE_CAST[who - 1] ?? EMOTE_CAST[0]!;

/** 這句話要唸多久（秒） */
export function emoteDuration(who: number, line: number): number {
  return castOf(who).slices[line] ?? 0;
}

/** 整體音量：要比燒焦警告（warn）小聲 */
const LEVEL = 0.5;

const buffers = new WeakMap<BaseAudioContext, Map<string, Promise<AudioBuffer>>>();

function load(ctx: BaseAudioContext, c: EmoteCharacter): Promise<AudioBuffer> {
  let perCtx = buffers.get(ctx);
  if (!perCtx) {
    perCtx = new Map();
    buffers.set(ctx, perCtx);
  }
  let pending = perCtx.get(c.id);
  if (!pending) {
    pending = fetch(c.url, { priority: 'low' } as RequestInit)
      .then((res) => {
        if (!res.ok) throw new Error(`emote ${res.status}`);
        return res.arrayBuffer();
      })
      .then((data) => ctx.decodeAudioData(data));
    pending.catch(() => perCtx!.delete(c.id));
    perCtx.set(c.id, pending);
  }
  return pending;
}

/** 第一次碰畫面後先把八條音軌抓下來（合計約 350 KB），喊話時不用等 */
export function preloadEmotes(ctx: BaseAudioContext): void {
  for (const c of EMOTE_CAST) void load(ctx, c).catch(() => {});
}

function playSlice(v: Voice, c: EmoteCharacter, line: number, buffer: AudioBuffer): void {
  const offset = c.slices.slice(0, line).reduce((n, d) => n + d, 0);
  const duration = c.slices[line]!;
  const source = v.ctx.createBufferSource();
  source.buffer = buffer;
  const env = v.ctx.createGain();
  const at = Math.max(v.t, v.ctx.currentTime);
  env.gain.setValueAtTime(v.gain * LEVEL, at);
  env.gain.setValueAtTime(v.gain * LEVEL, at + Math.max(0, duration - 0.04));
  env.gain.linearRampToValueAtTime(0.0001, at + duration);
  source.connect(env).connect(v.out);
  source.start(at, offset, duration);
}

/**
 * 播一句喊話。who 是 look.who（1–8），line 是表情編號；
 * 認不得的角色用第一個角色的聲音，認不得的句子不出聲。
 * 音軌還沒下載好就等它好再播（第一次喊可能慢一點，preload 後就即時）。
 */
export function playEmote(v: Voice, who: number, line: number): void {
  const c = castOf(who);
  if (!EMOTE_LINES[line]) return;
  void load(v.ctx, c)
    .then((buffer) => playSlice(v, c, line, buffer))
    .catch(() => {});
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
