import type { LevelMap, Station } from '../../../shared/levels/types.ts';

/**
 * 櫃檯關的客人站在哪裡。規則裡的櫃檯單沒有位置，只在畫面上安排：
 * 先來的先站空的窗口，窗口不夠時站在旁邊等，有窗口空出來就遞補。
 */
export interface Stand {
  x: number;
  y: number;
  /** 靠著哪個窗口，用它決定站在哪一側、臉朝哪裡 */
  window: Station;
}

/** 叫人結帳的客人在名單裡的代號 */
export const PAYER = 'pay';
const atWindow = (s: Stand): boolean => s.x === s.window.x && s.y === s.window.y;

/** 所有可以站的位置：窗口在前，旁邊的在後 */
export function standsOf(map: LevelMap): Stand[] {
  const { w, h } = map.grid;
  const windows = map.stations.filter((s) => s.kind === 'serve');
  const stands: Stand[] = windows.map((s) => ({ x: s.x, y: s.y, window: s }));
  const taken = new Set(stands.map((s) => `${s.x},${s.y}`));
  const corners: Stand[] = [];
  for (const far of [1, 2, 3]) {
    for (const s of windows) {
      const across = s.y === 0 || s.y === h - 1;
      for (const step of [-far, far]) {
        const [x, y] = across ? [s.x + step, s.y] : [s.x, s.y + step];
        const last = across ? w - 1 : h - 1;
        const along = across ? x : y;
        if (along < 0 || along > last || taken.has(`${x},${y}`)) continue;
        taken.add(`${x},${y}`);
        // 角落離窗口遠，也容易和另一邊的人擠在一起，沒位子了才站
        (along === 0 || along === last ? corners : stands).push({ x, y, window: s });
      }
    }
  }
  // 下面的角落先站，上面的角落在分數和時間底下
  return [...stands, ...corners.sort((a, b) => b.y - a.y)];
}

export class Queue {
  private readonly at = new Map<string, Stand>();
  private readonly stands: readonly Stand[];

  constructor(map: LevelMap) {
    this.stands = standsOf(map);
  }

  /**
   * orders：照順序的單號。closed：這個窗口現在沒開。
   * payer：在這個窗口叫人結帳的客人，他不動，原本站在那裡的人讓開
   */
  update(
    orders: readonly string[],
    closed: (window: Station) => boolean,
    payer?: string,
  ): ReadonlyMap<string, Stand> {
    const till = this.stands.find((s) => atWindow(s) && s.window.id === payer);
    for (const [key, stand] of this.at)
      if (!orders.includes(key) || closed(stand.window) || stand === till) this.at.delete(key);
    if (till) this.at.set(PAYER, till);
    for (const key of orders) {
      const now = this.at.get(key);
      if (now && atWindow(now)) continue;
      const used = new Set(this.at.values());
      const free = this.stands.find((s) => !used.has(s) && !closed(s.window) && (!now || atWindow(s)));
      if (free) this.at.set(key, free);
    }
    return this.at;
  }
}
