import { COMMON } from './legend.ts';
import type { LevelDef } from './types.ts';

/** 番茄小館：客人坐下來吃，第 3 關起要去桌邊點餐、上菜、收盤子 */
export const BISTRO: readonly LevelDef[] = [
  {
    id: 'first-plate',
    venue: 'bistro',
    name: '開胃第一盤',
    blurb: '番茄切一切，配上起司就能上菜',
    tier: 'intro',
    seconds: 180,
    teach: true,
    menu: [{ r: 'tomato-cheese', w: 16 }],
    map: [
      '##T#CC#Z##', //
      '#........#',
      'D..1..2..P',
      '#..3..4..#',
      '####G#####',
    ],
    legend: COMMON,
  },
  {
    id: 'noodle-pot',
    venue: 'bistro',
    name: '麵在鍋裡',
    blurb: '鍋子會自己煮，趁空檔去切番茄',
    tier: 'intro',
    seconds: 180,
    menu: [
      { r: 'tomato-noodle', w: 26, share: 3 },
      { r: 'tomato-cheese', w: 18, share: 2 },
    ],
    map: [
      '#T#Z#CC#N##', //
      '#.........#',
      'D..1...2..P',
      '#..3...4..P',
      '###SS##G###',
    ],
    legend: COMMON,
  },
  {
    id: 'take-a-seat',
    venue: 'bistro',
    name: '請坐請坐',
    blurb: '客人坐下了：先去點餐，吃完記得收盤子',
    tier: 'advanced',
    seconds: 240,
    dirty: true,
    menu: [
      { r: 'tomato-noodle', w: 36, share: 3 },
      { r: 'tomato-cheese', w: 28, share: 2 },
    ],
    map: [
      '#T#Z#N#CC#t##', //
      '#...........#',
      'D.1......t..t',
      '#....2......#',
      'S....3...t..t',
      'S.4.........#',
      '##W#R#G######',
    ],
    legend: COMMON,
  },
  {
    id: 'front-and-back',
    venue: 'bistro',
    name: '前場後場',
    blurb: '廚房和用餐區隔開了，有人煮、有人跑堂',
    tier: 'advanced',
    seconds: 240,
    dirty: true,
    fire: true,
    menu: [
      { r: 'tomato-noodle', w: 40, share: 3 },
      { r: 'tomato-cheese', w: 32, share: 2 },
    ],
    map: [
      '#T#Z#N##t##t##', //
      '#............#',
      'C.1....#.....t',
      'C......#..t..#',
      'D......#..t..t',
      'S.3....#.2...#',
      'S...........4t',
      '##W#R#G#######',
    ],
    legend: COMMON,
  },
  {
    id: 'big-tables',
    venue: 'bistro',
    name: '兩桌一起到',
    blurb: '備料和爐台隔著一道檯面，客人成雙成對來',
    tier: 'gimmick',
    seconds: 240,
    dirty: true,
    fire: true,
    burst: 2,
    menu: [
      { r: 'tomato-noodle', w: 42, share: 3 },
      { r: 'tomato-cheese', w: 34, share: 2 },
    ],
    map: [
      '#T#Z#N##S#S#t#', //
      '#.....#......#',
      'C.1...#...2..t',
      'C.....#......#',
      'C.3...#..t.4.t',
      '#.....=......#',
      'W.....#......t',
      '###G###R#DG#t#',
    ],
    legend: COMMON,
  },
  {
    id: 'second-room',
    venue: 'bistro',
    name: '加開第二區',
    blurb: '半場會多開一區座位，先想好誰去顧',
    tier: 'challenge',
    seconds: 240,
    dirty: true,
    fire: true,
    half: {},
    menu: [
      { r: 'tomato-noodle', w: 42 },
      { r: 'mushroom-noodle', w: 44 },
      { r: 'tomato-cheese', w: 34 },
    ],
    map: [
      '#T#Z#N#M#t##t#', //
      '#............#',
      'C.1....#.....t',
      'C......#..t..#',
      'D.3....#.2...t',
      'S......#..u..u',
      'S...........4#',
      '#A#A#W#RG#u#u#',
    ],
    legend: { ...COMMON, u: { kind: 'table', late: true } },
  },
];
