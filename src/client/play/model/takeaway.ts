import type { Json } from '../../../shared/entities.ts';
import type { LevelDef, LevelMap, ScreenRect, Station } from '../../../shared/levels/types.ts';
import { recipeOf } from '../../../shared/recipes.ts';
import type { Item, OrderWire, StationWire } from '../../../shared/sim/types.ts';
import { project, TILE, type View, worldX, worldZ } from './view.ts';

/** 客人（外帶或坐著的）怎麼點、出餐口要不要提示（問題 86）。只讀畫面狀態，不改規則。 */

type Entities = ReadonlyMap<string, Json>;
interface Point {
  x: number;
  y: number;
}

/** 客人身體大約的高度（公尺）：腳到頭頂 */
const GUEST_TOP = 1.15;
const GUEST_HALF = 0.36;

/** 離這個站位最近的出餐口 */
export function windowFor(level: LevelDef, map: LevelMap, stand: number): Station | null {
  const spot = level.stand?.[stand];
  if (!spot) return null;
  let best: Station | null = null;
  let gap = Number.POSITIVE_INFINITY;
  for (const s of map.stations) {
    if (s.kind !== 'serve') continue;
    const d = Math.hypot(s.x - spot[0], s.y - spot[1]);
    if (d < gap) {
      best = s;
      gap = d;
    }
  }
  return best;
}

const ordersOf = (entities: Entities): OrderWire[] =>
  [...entities].filter(([key]) => key[0] === 'o').map(([, v]) => v as unknown as OrderWire);

/** 點某一張單（泡泡或客人本人）要去哪一個工作站 */
export function guestStation(level: LevelDef, map: LevelMap, order: OrderWire): string | null {
  if (order.at) return order.at;
  if (order.stand === undefined) return null;
  return windowFor(level, map, order.stand)?.id ?? null;
}

/**
 * 泡泡會蓋到後面的機器（2-4 的豆漿機）。手指底下是機器或檯面時照舊點機器，
 * 只有原本會點到地板、椅子、桌子、出餐口或什麼都沒有時，才算點客人。
 */
export const guestWins = (under: Station['kind'] | undefined): boolean =>
  under === undefined || under === 'chair' || under === 'table' || under === 'serve';

/**
 * 手指是不是點在某位客人身上。客人比桌面高，直接換算格子會變成點到後面的地板，
 * 廚師就走到別的地方去。回傳該去的工作站。
 */
export function guestAt(
  v: View,
  level: LevelDef,
  map: LevelMap,
  rect: ScreenRect,
  entities: Entities,
  at: Point,
): string | null {
  const [ox, oy, rw, rh] = rect;
  let best: string | null = null;
  let near = Number.POSITIVE_INFINITY;
  // 等結帳的客人（n）已經沒有訂單，也要點得到
  const call = entities.get('n') as unknown as OrderWire | undefined;
  for (const order of call ? [...ordersOf(entities), call] : ordersOf(entities)) {
    // 站起來去餐檯的客人不在位子上
    if (order.buf && order.buf.s !== 'plate' && order.buf.s !== 'think') continue;
    const chair = order.at ? map.byId.get(order.at) : undefined;
    const spot: readonly [number, number] | undefined = chair
      ? [chair.x, chair.y]
      : order.stand !== undefined
        ? level.stand?.[order.stand]
        : undefined;
    if (!spot) continue;
    const [gx, gy] = spot;
    // 另一區沒畫出來的客人不算；站位本來就在地圖外一格
    if (gx < ox - 1.5 || gx > ox + rw + 0.5 || gy < oy - 1.5 || gy > oy + rh + 0.5) continue;
    const [x, z] = [worldX(map.grid.w, gx), worldZ(map.grid.h, gy)];
    const foot = project(v, x, chair ? 0.45 : 0.2, z);
    const head = project(v, x, GUEST_TOP, z);
    const half = Math.abs(project(v, x + GUEST_HALF * TILE, GUEST_TOP, z).x - head.x);
    if (at.x < head.x - half || at.x > head.x + half || at.y < head.y - half * 0.3 || at.y > foot.y) continue;
    const d = Math.hypot(at.x - head.x, at.y - (head.y + foot.y) / 2);
    const id = guestStation(level, map, order);
    if (id && d < near) {
      best = id;
      near = d;
    }
  }
  return best;
}

/** 手上這樣東西是不是有人在等 */
export function fits(held: Item | undefined, order: OrderWire): boolean {
  if (!held) return false;
  return order.r.some((id, i) => {
    if ((order.got >> i) & 1) return false;
    const { parts } = recipeOf(id);
    if (held.t === 'food') return parts.length === 1 && parts[0] === held.p;
    return (
      held.t === 'plate' &&
      !held.d &&
      held.c.length === parts.length &&
      parts.every((part) => held.c.includes(part))
    );
  });
}

export interface WindowSign {
  station: Station;
  /** 手上的東西有外帶客人在等：框起來叫玩家交過去 */
  ready: boolean;
}

/** 有外帶客人在等的時候，每個出餐口要掛什麼牌子 */
export function windowSigns(
  level: LevelDef,
  map: LevelMap,
  entities: Entities,
  held: Item | undefined,
): WindowSign[] {
  if (!level.window?.length) return [];
  const takeout = ordersOf(entities).filter((o) => o.stand !== undefined && !o.at);
  if (takeout.length === 0) return [];
  const ready = takeout.some((o) => fits(held, o));
  return map.stations
    .filter((s) => s.kind === 'serve' && !(entities.get(s.id) as unknown as StationWire | undefined)?.off)
    .map((station) => ({ station, ready }));
}
