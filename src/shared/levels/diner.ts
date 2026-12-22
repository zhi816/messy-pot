import { COMMON } from './legend.ts';
import type { LevelDef, StationDef } from './types.ts';

/** 兩個窗口：x 內用、y 外帶 */
const WINDOWS: Record<string, StationDef> = {
  ...COMMON,
  x: { kind: 'serve', tag: 'in' },
  y: { kind: 'serve', tag: 'out' },
};

/** 趕時間快餐：步驟短、東西多，要把主餐、薯條、飲料湊齊 */
export const DINER: readonly LevelDef[] = [
  {
    id: 'stacked-sandwich',
    venue: 'diner',
    name: '疊疊三明治',
    blurb: '麵包、起司、生菜，疊好就出餐',
    tier: 'intro',
    seconds: 180,
    teach: true,
    menu: [{ r: 'cheese-sandwich', w: 17 }],
    map: [
      '#B#Z#CC#L##', //
      '#.........#',
      'D..1...2..P',
      '#..3...4..#',
      '####G######',
    ],
    legend: COMMON,
  },
  {
    id: 'grill-and-fryer',
    venue: 'diner',
    name: '煎檯和炸鍋',
    blurb: '兩邊同時在煮，別顧了肉排忘了薯條',
    tier: 'intro',
    seconds: 180,
    menu: [
      { r: 'patty-burger', w: 20 },
      { r: 'fries', w: 20 },
    ],
    map: [
      '#B#Y#CC#J##', //
      '#.........#',
      'D..1...2..P',
      '#..3...4..P',
      '##AA#QQ#G##',
    ],
    legend: COMMON,
  },
  {
    id: 'combo-meal',
    venue: 'diner',
    name: '來份套餐',
    blurb: '主餐、薯條、飲料，少一樣都不能出',
    tier: 'advanced',
    seconds: 240,
    dirty: true,
    menu: [
      { r: 'burger-set', w: 38, share: 3 },
      { r: 'sandwich-set', w: 32, share: 2 },
    ],
    map: [
      '#B#Y#J#CC#L#Z#', //
      '#............#',
      'D.1........2.P',
      'U....####....P',
      'W.3........4.#',
      'R............G',
      '##AA##QQ##C###',
    ],
    legend: COMMON,
  },
  {
    id: 'eat-in-take-out',
    venue: 'diner',
    name: '內用外帶',
    blurb: '兩個窗口在兩頭，看清楚單子要送哪邊',
    tier: 'advanced',
    seconds: 240,
    dirty: true,
    fire: true,
    menu: [
      { r: 'burger-set', w: 42, share: 3 },
      { r: 'sandwich-set', w: 36, share: 2 },
    ],
    map: [
      '#B#Y#J#CC#L#Z#', //
      '#............#',
      'D.1........2.x',
      '#....####....#',
      'U....####....U',
      '#.3........4.#',
      'y............R',
      '##AA#QQ#W#C#G#',
    ],
    legend: WINDOWS,
  },
  {
    id: 'after-school',
    venue: 'diner',
    name: '放學人潮',
    blurb: '一邊煎炸、一邊組裝，隔著檯面接力',
    tier: 'gimmick',
    seconds: 240,
    dirty: true,
    fire: true,
    burst: 3,
    menu: [
      { r: 'burger-set', w: 42, share: 3 },
      { r: 'patty-burger', w: 28, share: 2 },
    ],
    map: [
      '#Y#J#CC##B#U##', //
      '#......#.....#',
      'A.1....#...2.P',
      'A......#.....P',
      'Q.3....#...4.#',
      'Q......=.....R',
      'W......#.....#',
      '##D#G#####G###',
    ],
    legend: COMMON,
  },
  {
    id: 'new-window',
    venue: 'diner',
    name: '主打換新',
    blurb: '半場加開外帶窗口，主打換成酥雞堡',
    tier: 'challenge',
    seconds: 240,
    dirty: true,
    fire: true,
    half: { swap: { 'burger-set': 'chicken-set' } },
    menu: [
      { r: 'burger-set', w: 42, share: 2 },
      { r: 'sandwich-set', w: 36, share: 1 },
      { r: 'fries', w: 26, share: 1 },
      { r: 'chicken-set', w: 46, share: 0 },
    ],
    map: [
      '#B#Y#J#k#L#Z##', //
      '#............#',
      'D.1........2.x',
      'C....####....#',
      'C....####....U',
      'C.3........4.#',
      'y............R',
      '#AA#QQQ#W#G#U#',
    ],
    legend: { ...WINDOWS, y: { kind: 'serve', tag: 'out', late: true } },
  },
];
