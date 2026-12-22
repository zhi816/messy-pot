import type { LevelDef } from './types.ts';

/** 移動測試用廚房：只有走路與工作站點擊，沒有玩法。正式關卡等 docs/design/BENCHMARK.md。 */
export const SANDBOX: LevelDef = {
  id: 'sandbox',
  name: '試走廚房',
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
    B: { kind: 'box', item: 'bread' },
    C: { kind: 'board' },
    S: { kind: 'stove' },
    P: { kind: 'serve' },
    D: { kind: 'plates' },
    W: { kind: 'sink' },
    G: { kind: 'trash' },
  },
};
