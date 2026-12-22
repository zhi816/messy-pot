import type { LevelDef, StationDef } from './types.ts';

/** 地圖共用的字元。會動的東西在各關自己的 legend 補充 */
const COMMON: Record<string, StationDef> = {
  '#': { kind: 'counter' },
  C: { kind: 'board' },
  S: { kind: 'stove', item: 'pot' },
  A: { kind: 'stove', item: 'pan' },
  P: { kind: 'serve' },
  D: { kind: 'plates' },
  R: { kind: 'return' },
  W: { kind: 'sink' },
  G: { kind: 'trash' },
  '=': { kind: 'door' },
  '^': { kind: 'belt', dir: 0 },
  '>': { kind: 'belt', dir: 1 },
  v: { kind: 'belt', dir: 2 },
  '<': { kind: 'belt', dir: 3 },
  T: { kind: 'box', item: 'tomato' },
  L: { kind: 'box', item: 'lettuce' },
  M: { kind: 'box', item: 'mushroom' },
  O: { kind: 'box', item: 'onion' },
  K: { kind: 'box', item: 'corn' },
  F: { kind: 'box', item: 'fish' },
  H: { kind: 'box', item: 'shrimp' },
  E: { kind: 'box', item: 'egg' },
  I: { kind: 'box', item: 'rice' },
  N: { kind: 'box', item: 'noodle' },
};

/**
 * 正式關卡，順序就是解鎖順序。每關只新增一個主要機制（docs/levels/README.md）。
 * 菜單的 w 是單人從頭做到出餐的估計秒數，用測試機器人量過後取整；設計說明見 docs/levels/。
 */
export const CAMPAIGN: readonly LevelDef[] = [
  {
    id: 'first-soup',
    name: '第一鍋湯',
    blurb: '切一切、煮一煮，端出你的第一鍋',
    tier: 'intro',
    seconds: 180,
    teach: true,
    menu: [{ r: 'tomato-soup', w: 20 }],
    map: [
      '##T#CC#SS##', //
      '#.........#',
      'D..1...2..P',
      '#..3...4..#',
      '#####G#####',
    ],
    legend: COMMON,
  },
  {
    id: 'salad-morning',
    name: '沙拉早晨',
    blurb: '兩樣食材裝一盤，分工最快',
    tier: 'intro',
    seconds: 180,
    menu: [
      { r: 'garden-salad', w: 20, share: 3 },
      { r: 'tomato-soup', w: 20, share: 2 },
    ],
    map: [
      '#L#T#CC#C##', //
      '#....1....#',
      'D..2...3..P',
      '#....4....#',
      '##SS###G###',
    ],
    legend: COMMON,
  },
  {
    id: 'plate-hill',
    name: '盤子山',
    blurb: '盤子會用完，別忘了有人要洗',
    tier: 'advanced',
    seconds: 240,
    dirty: true,
    menu: [
      { r: 'corn-soup', w: 30, share: 3 },
      { r: 'tomato-soup', w: 24, share: 2 },
    ],
    map: [
      '#K##O##CC#T#', //
      '#..........#',
      'D.1......2.P',
      '#...####...#',
      'W.3......4.P',
      'R..........G',
      '###SS##S####',
    ],
    legend: COMMON,
  },
  {
    id: 'mind-the-fire',
    name: '小心火燭',
    blurb: '湯放太久會燒起來，快去滅火',
    tier: 'advanced',
    seconds: 240,
    dirty: true,
    fire: true,
    menu: [
      { r: 'mushroom-soup', w: 32, share: 3 },
      { r: 'garden-salad', w: 26, share: 2 },
    ],
    map: [
      '##M#O##L#T##', //
      '#..........#',
      'C.1..##..2.P',
      'C....##....P',
      '#.3..##..4.D',
      'G..........W',
      '##S#S#S###R#',
    ],
    legend: COMMON,
  },
  {
    id: 'pot-and-pan',
    name: '雙鍋齊下',
    blurb: '一邊煮飯一邊煎，兩樣都好了才裝盤',
    tier: 'advanced',
    seconds: 240,
    dirty: true,
    fire: true,
    menu: [
      { r: 'egg-rice', w: 28 },
      { r: 'fish-bowl', w: 32 },
    ],
    map: [
      '#E##I##F##C#', //
      '#..........C',
      'D.1..2.....#',
      '#..##AA##..P',
      'W..3...4...P',
      'R..........G',
      '###S##S#####',
    ],
    legend: COMMON,
  },
  {
    id: 'over-the-wall',
    name: '隔牆有菜',
    blurb: '廚房被切成兩半，隔著檯面傳給隊友',
    tier: 'gimmick',
    seconds: 240,
    dirty: true,
    fire: true,
    menu: [
      { r: 'mushroom-soup', w: 34, share: 3 },
      { r: 'tomato-soup', w: 28, share: 2 },
    ],
    map: [
      '#M#O#T##S#S##', //
      '#.....#.....#',
      'C.1...#...2.P',
      'C.....#.....P',
      '#.3...#...4.D',
      'W.....=.....R',
      '###G#####G###',
    ],
    legend: COMMON,
  },
  {
    id: 'belt-express',
    name: '轉轉送菜帶',
    blurb: '放上輸送帶，讓食材自己過去',
    tier: 'gimmick',
    seconds: 240,
    dirty: true,
    fire: true,
    menu: [
      { r: 'fish-salad', w: 34, share: 3 },
      { r: 'garden-salad', w: 28, share: 2 },
    ],
    map: [
      '#F#L#T##AA###', //
      '#...........#',
      'C.1.......2.P',
      'C.>>>>>>>>#.P',
      '#.3.......4.D',
      'W...........R',
      '###G##C######',
    ],
    legend: COMMON,
  },
  {
    id: 'sliding-kitchen',
    name: '滑來滑去',
    blurb: '中間的流理台會自己移動，看準再走',
    tier: 'gimmick',
    seconds: 240,
    dirty: true,
    fire: true,
    menu: [
      { r: 'shrimp-noodle', w: 34 },
      { r: 'tomato-noodle', w: 28 },
    ],
    map: [
      '#H#N#T##C#C##', //
      '#...........#',
      'D.1..xax..2.P',
      '#...........P',
      'W.3.......4.#',
      'R...........G',
      '###S#S#A#A###',
    ],
    legend: {
      ...COMMON,
      x: { kind: 'counter', mover: 'island' },
      a: { kind: 'stove', item: 'pan', mover: 'island' },
    },
    movers: { island: { dx: 0, dy: 2, rest: 18, travel: 2 } },
  },
  {
    id: 'three-heads',
    name: '三頭六臂',
    blurb: '三種菜同時來，先講好誰做什麼',
    tier: 'challenge',
    seconds: 240,
    dirty: true,
    fire: true,
    menu: [
      { r: 'shrimp-noodle', w: 34 },
      { r: 'fish-bowl', w: 34 },
      { r: 'corn-soup', w: 32 },
    ],
    map: [
      '#H#F#K#O#N#I#', //
      '#...........#',
      'C.1..####..2P',
      'C....SSAA...P',
      'D.3.......4.#',
      'W...........R',
      '##G##S#A#C###',
    ],
    legend: COMMON,
  },
  {
    id: 'messy-pot',
    name: '一鍋亂',
    blurb: '輸送帶、隔間、三種菜，全部一起來',
    tier: 'challenge',
    seconds: 240,
    dirty: true,
    fire: true,
    menu: [
      { r: 'shrimp-noodle', w: 38 },
      { r: 'mushroom-soup', w: 36 },
      { r: 'garden-salad', w: 30 },
    ],
    map: [
      '#M#O#L##H#N##', //
      '#.....#.....#',
      'C.1.>>>>..2.P',
      'C.....=.....P',
      'T.3.<<<<..4.D',
      'W.....#.....R',
      '##G##C#SGSAA#',
    ],
    legend: COMMON,
  },
];
