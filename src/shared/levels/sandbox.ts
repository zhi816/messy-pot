import type { LevelDef } from './types.ts';

/** 移動測試用廚房：只有走路與工作站點擊，沒有玩法。不會出現在選關畫面。 */
export const SANDBOX: LevelDef = {
  id: 'sandbox',
  venue: 'home',
  name: '試走廚房',
  blurb: '開發用',
  tier: 'intro',
  seconds: 180,
  menu: [{ r: 'tomato-soup', w: 20 }],
  map: [
    '#TTB#CC#SS#',
    '#.........P',
    'D.1.....2.P',
    '#...###...#',
    'W.3.....4.#',
    'W.........G',
    '###########',
  ],
  legend: {
    '#': { kind: 'counter' },
    T: { kind: 'box', item: 'tomato' },
    B: { kind: 'box', item: 'lettuce' },
    C: { kind: 'board' },
    S: { kind: 'stove', item: 'pot' },
    P: { kind: 'serve' },
    D: { kind: 'plates' },
    W: { kind: 'sink' },
    G: { kind: 'trash' },
  },
};
