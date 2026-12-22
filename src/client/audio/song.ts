/**
 * 背景音樂的譜（自己寫的原創旋律）。以 16 分音符為一步，notesAt 給出某一步要彈的音，
 * 和播放器分開，方便測試與試聽。
 */
export type Part = 'lead' | 'comp' | 'bass' | 'shaker' | 'block' | 'hat';

export interface Note {
  part: Part;
  /** MIDI 音高；打擊樂不用 */
  n?: number;
  /** 長度（步） */
  len: number;
  vel: number;
}

export interface Song {
  bpm: number;
  /** 0.5 = 平均，越大越有搖擺感 */
  swing: number;
  /** 每小節的和弦：[低音, ...和弦音] */
  chords: readonly (readonly number[])[];
  /** 每小節的旋律：[第幾步, 音高, 長度] */
  lead: readonly (readonly (readonly [number, number, number])[])[];
  /** 伴奏與打擊樂出現在小節裡的哪些步 */
  comp: readonly number[];
  bass: readonly number[];
  shaker: readonly number[];
  block: readonly number[];
}

const C6 = [48, 60, 64, 67, 69];
const A7 = [45, 61, 64, 67];
const DM7 = [50, 60, 62, 65, 69];
const G7 = [43, 59, 62, 65];
const E7 = [40, 56, 62, 64, 68];
const F6 = [41, 60, 62, 65, 69];
const FM6 = [41, 60, 62, 65, 68];

/** 廚房：輕快、跳躍 */
export const KITCHEN: Song = {
  bpm: 112,
  swing: 0.58,
  chords: [C6, A7, DM7, G7, C6, E7, F6, G7, F6, FM6, C6, A7, DM7, G7, C6, G7],
  lead: [
    [
      [0, 76, 2],
      [3, 79, 2],
      [6, 81, 2],
      [8, 79, 2],
      [11, 76, 2],
      [14, 74, 2],
    ],
    [
      [0, 73, 3],
      [3, 76, 2],
      [6, 79, 3],
      [10, 76, 4],
    ],
    [
      [0, 77, 2],
      [3, 81, 2],
      [6, 84, 2],
      [8, 81, 2],
      [11, 77, 2],
      [14, 76, 2],
    ],
    [
      [0, 74, 3],
      [4, 71, 3],
      [8, 74, 2],
      [10, 77, 2],
      [12, 79, 3],
    ],
    [
      [0, 76, 2],
      [3, 79, 2],
      [6, 81, 2],
      [8, 84, 3],
      [11, 81, 2],
      [14, 79, 2],
    ],
    [
      [0, 80, 3],
      [3, 83, 2],
      [6, 80, 3],
      [10, 76, 4],
    ],
    [
      [0, 81, 2],
      [2, 84, 2],
      [4, 81, 3],
      [8, 77, 3],
      [11, 74, 3],
    ],
    [
      [0, 79, 3],
      [3, 74, 2],
      [6, 71, 4],
      [12, 67, 2],
      [14, 71, 2],
    ],
    [
      [0, 84, 5],
      [6, 81, 2],
      [8, 84, 5],
      [14, 86, 2],
    ],
    [
      [0, 84, 5],
      [6, 80, 2],
      [8, 77, 6],
    ],
    [
      [0, 79, 2],
      [3, 76, 2],
      [6, 79, 3],
      [10, 84, 4],
    ],
    [
      [0, 85, 3],
      [4, 81, 3],
      [8, 79, 3],
      [12, 76, 3],
    ],
    [
      [0, 77, 2],
      [2, 76, 2],
      [4, 77, 3],
      [8, 81, 3],
      [12, 86, 4],
    ],
    [
      [0, 83, 3],
      [4, 79, 3],
      [8, 77, 3],
      [12, 74, 3],
    ],
    [
      [0, 76, 2],
      [3, 79, 2],
      [6, 76, 2],
      [8, 72, 5],
    ],
    [
      [8, 67, 2],
      [10, 69, 2],
      [12, 71, 2],
      [14, 74, 2],
    ],
  ],
  comp: [4, 7, 12],
  bass: [0, 6, 8, 14],
  shaker: [0, 2, 4, 6, 8, 10, 12, 14],
  block: [3, 11],
};

const FMAJ7 = [41, 57, 60, 64, 65];
const DM9 = [38, 57, 60, 64, 65];
const BB6 = [46, 58, 62, 65, 67];
const C9 = [36, 58, 62, 64, 67];

/** 大廳與結算：慢一點、留白多，讓大家聊天 */
export const LOBBY: Song = {
  bpm: 86,
  swing: 0.54,
  chords: [FMAJ7, DM9, BB6, C9, FMAJ7, DM9, BB6, C9],
  lead: [
    [
      [0, 81, 4],
      [6, 79, 2],
      [8, 77, 6],
    ],
    [
      [4, 76, 3],
      [8, 77, 3],
      [12, 81, 4],
    ],
    [
      [0, 82, 4],
      [6, 81, 2],
      [8, 79, 6],
    ],
    [
      [4, 76, 3],
      [8, 74, 3],
      [12, 72, 4],
    ],
    [
      [0, 77, 3],
      [4, 81, 3],
      [8, 84, 6],
    ],
    [
      [0, 84, 3],
      [4, 81, 3],
      [8, 77, 6],
    ],
    [
      [0, 79, 3],
      [4, 77, 3],
      [8, 74, 6],
    ],
    [
      [0, 72, 3],
      [4, 74, 3],
      [8, 76, 6],
    ],
  ],
  comp: [2, 6, 10, 14],
  bass: [0, 8],
  shaker: [4, 12],
  block: [],
};

export const SONG_STEPS = (song: Song): number => song.chords.length * 16;

/** rush：最後 30 秒，多一層踩鑔，旋律加高八度疊音 */
export function notesAt(song: Song, step: number, rush = false): Note[] {
  const at = step % SONG_STEPS(song);
  const bar = Math.floor(at / 16);
  const s = at % 16;
  const [root, ...chord] = song.chords[bar]! as [number, ...number[]];
  const out: Note[] = [];
  for (const [when, n, len] of song.lead[bar]!) {
    if (when !== s) continue;
    out.push({ part: 'lead', n, len, vel: s % 4 === 0 ? 1 : 0.8 });
    if (rush) out.push({ part: 'lead', n: n + 12, len: 1, vel: 0.35 });
  }
  if (song.comp.includes(s)) for (const n of chord) out.push({ part: 'comp', n, len: 2, vel: 0.5 });
  const beat = song.bass.indexOf(s);
  if (beat >= 0)
    out.push({ part: 'bass', n: beat % 2 === 0 ? root : root + 7, len: 3, vel: beat === 0 ? 1 : 0.7 });
  if (song.shaker.includes(s)) out.push({ part: 'shaker', len: 1, vel: s % 4 === 0 ? 0.9 : 0.5 });
  if (song.block.includes(s)) out.push({ part: 'block', len: 1, vel: 0.6 });
  if (rush && s % 2 === 0) out.push({ part: 'hat', len: 1, vel: s % 4 === 2 ? 1 : 0.5 });
  return out;
}

/** 這一步離這一拍開頭多久（以「步」為單位）：偶數步準時，奇數步依 swing 延後 */
export const swingOffset = (song: Song, step: number): number =>
  step % 2 === 1 ? (song.swing - 0.5) * 2 : 0;
