import { COMMON } from './legend.ts';
import type { LevelDef } from './types.ts';

const tray = (item: string) => ({ kind: 'serve', item }) as const;

/** 吃到飽大廳：不用盤子，做好直接補上餐檯；一鍋可以盛好幾份，先補再等客人來拿 */
export const BUFFET: readonly LevelDef[] = [
  {
    id: 'melon-refill',
    venue: 'buffet',
    name: '西瓜補貨中',
    blurb: '切好就放上餐檯，客人自己會拿',
    tier: 'intro',
    seconds: 180,
    teach: true,
    batch: 3,
    menu: [{ r: 'cool-melon', w: 8 }],
    map: [
      '##m#CCC#m##', //
      '#.........#',
      '#..1...2..a',
      '#..3...4..#',
      '####G######',
    ],
    legend: { ...COMMON, a: tray('cool-melon') },
  },
  {
    id: 'hot-trays',
    venue: 'buffet',
    name: '熱菜上桌',
    blurb: '一鍋炒三份，整鍋端去補',
    tier: 'intro',
    seconds: 180,
    batch: 3,
    menu: [
      { r: 'mushroom-stir', w: 8, share: 3 },
      { r: 'cool-melon', w: 8, share: 2 },
    ],
    map: [
      '#m#M#CC#m##', //
      '#.........a',
      '#..1...2..#',
      '#..3...4..b',
      '###AA##G###',
    ],
    legend: { ...COMMON, a: tray('cool-melon'), b: tray('mushroom-stir') },
  },
  {
    id: 'three-trays',
    venue: 'buffet',
    name: '哪格先空',
    blurb: '雞塊最快被拿光，先補快見底的那一格',
    tier: 'advanced',
    seconds: 240,
    batch: 3,
    menu: [
      { r: 'crispy-chicken', w: 8, share: 4 },
      { r: 'plain-rice', w: 7, share: 2 },
      { r: 'cucumber-bites', w: 8, share: 1 },
    ],
    map: [
      '#c#k#I#CCC###', //
      '#...........a',
      '#..1.....2..#',
      '#....###....b',
      '#..3.....4..#',
      '#...........d',
      '##QQ#S#G#####',
    ],
    legend: {
      ...COMMON,
      a: tray('crispy-chicken'),
      b: tray('plain-rice'),
      d: tray('cucumber-bites'),
    },
  },
  {
    id: 'round-buffet',
    venue: 'buffet',
    name: '中島餐檯',
    blurb: '餐檯在正中間，兩邊都補得到',
    tier: 'advanced',
    seconds: 240,
    batch: 3,
    fire: true,
    menu: [
      { r: 'crispy-chicken', w: 8, share: 3 },
      { r: 'mushroom-stir', w: 8, share: 2 },
      { r: 'cool-melon', w: 8, share: 2 },
    ],
    map: [
      '#m#M#CC##k#m##', //
      '#............#',
      '#.1...abd..2.#',
      '#............#',
      'C.3..####..4.Q',
      'C............Q',
      '###G##AA#C##G#',
    ],
    legend: {
      ...COMMON,
      a: tray('cool-melon'),
      b: tray('crispy-chicken'),
      d: tray('mushroom-stir'),
    },
  },
  {
    id: 'tour-bus',
    venue: 'buffet',
    name: '遊覽車來了',
    blurb: '一車客人同時到，靠輸送帶送菜過去',
    tier: 'gimmick',
    seconds: 240,
    batch: 3,
    fire: true,
    burst: 3,
    menu: [
      { r: 'crispy-chicken', w: 9, share: 3 },
      { r: 'cool-melon', w: 9, share: 3 },
      { r: 'plain-rice', w: 8, share: 2 },
    ],
    map: [
      '#m#k#I#CC#####', //
      '#......#.....a',
      'C.1...>>>..2.#',
      'C......#.....b',
      'Q......#.....#',
      'Q.3...<<<..4.d',
      '#............#',
      '##S#S#G#######',
    ],
    legend: {
      ...COMMON,
      a: tray('crispy-chicken'),
      b: tray('cool-melon'),
      d: tray('plain-rice'),
    },
  },
  {
    id: 'lunch-to-dinner',
    venue: 'buffet',
    name: '午餐換晚餐',
    blurb: '半場白飯換成炒蘑菇，別再煮飯了',
    tier: 'challenge',
    seconds: 240,
    batch: 3,
    fire: true,
    burst: 2,
    half: { swap: { 'plain-rice': 'mushroom-stir' } },
    menu: [
      { r: 'crispy-chicken', w: 9, share: 3 },
      { r: 'plain-rice', w: 8, share: 3 },
      { r: 'cool-melon', w: 9, share: 2 },
      { r: 'mushroom-stir', w: 9, share: 0 },
    ],
    map: [
      '#m#k#I#M#CCC##', //
      '#............a',
      'C.1...##...2.#',
      'C.....##.....b',
      '#.....##.....#',
      'Q.3...##...4.d',
      'Q............#',
      '##S#S#G#A#A#G#',
    ],
    legend: {
      ...COMMON,
      a: tray('crispy-chicken'),
      b: tray('plain-rice'),
      d: tray('cool-melon'),
    },
  },
];
