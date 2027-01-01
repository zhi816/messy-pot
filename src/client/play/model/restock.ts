/**
 * 補貨提示（問題 98）：平常什麼都不畫，快賣完時框住倉庫裡要搬的那一箱，補完框就消失。
 */
import type { Json } from '../../../shared/entities.ts';
import type { LevelMap, Station } from '../../../shared/levels/types.ts';
import type { StationWire } from '../../../shared/sim/types.ts';

/** 剩不到一半才要補。搬一箱（半份上限以上）一定回到一半以上，框就會消失 */
export const lowStock = ({ n, cap }: { n: number; cap: number }): boolean => n * 2 < cap;

/** 現在要去搬的補貨箱 */
export function boxesToFetch(map: LevelMap, entities: ReadonlyMap<string, Json>): Station[] {
  const wire = (s: Station) => entities.get(s.id) as StationWire | undefined;
  const low = new Set(
    map.stations.flatMap((s) => {
      const stk = wire(s)?.stk;
      return stk && lowStock(stk) ? [stk.idx] : [];
    }),
  );
  return map.stations.filter((s) => s.kind === 'supply' && low.has(wire(s)?.pair ?? -1));
}
