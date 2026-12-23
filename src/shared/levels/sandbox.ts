import type { LevelDef } from './types.ts';

/** 移動測試用廚房：只有走路與工作站點擊，沒有玩法。不會出現在選關畫面。 */
export const SANDBOX: LevelDef = {
  id: 'sandbox',
  venue: 'alley-diner',
  index: 1,
  name: '試走廚房',
  blurb: '開發用',
  seconds: 180,
  map: [
    '#TTB#CC#SS#',
    '#.........P',
    'D.........P',
    '#...###...#',
    'W.........#',
    'W.........G',
    '###########',
  ],
  crates: {},
  spawns: [
    [2, 2],
    [8, 2],
    [2, 4],
    [8, 4],
  ],
  service: 'counter',
  container: 'plate',
  cycle: [['tomato-soup']],
  work: { 'tomato-soup': 20 },
  legend: {
    '#': { kind: 'counter' },
    T: { kind: 'box', item: 'tomato' },
    B: { kind: 'box', item: 'scallion' },
    G: { kind: 'trash' },
  },
};
