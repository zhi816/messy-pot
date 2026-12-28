import type { Json } from '../../../shared/entities.ts';
import { cellOf, cellX, cellY } from '../../../shared/grid.ts';
import { diningBeside, diningPath, type Point2 } from '../../../shared/levels/guest-path.ts';
import type { LevelMap, Station } from '../../../shared/levels/types.ts';
import { recipeOf } from '../../../shared/recipes.ts';
import type { OrderWire, Part } from '../../../shared/sim/types.ts';
import { guestPoseOnPath } from './path-pose.ts';

/**
 * 自己夾菜的客人離開座位之後在哪裡：走去餐檯、站在餐檯前等、端著盤子走回來。
 * 只看伺服器給的訂單（buf）和目前的 tick，重連時照樣擺得出來。站位只是畫面，不影響規則，
 * 也不擋廚師：好幾位等同一座餐檯就往外排開。
 */

export interface Walker {
  /** 訂單代號 o<編號> */
  key: string;
  /** 他的座位 */
  at: string;
  x: number;
  y: number;
  yaw: number;
  moving: boolean;
}

/** 盤子上看得到的菜；手上沒有盤子（或已坐回座位等飲料，改放桌上，見問題 66）是 undefined */
export function plateParts(order: Pick<OrderWire, 'r' | 'got' | 'buf'>): Part[] | undefined {
  if (!order.buf?.p || order.buf.s === 'sit') return undefined;
  return order.r.flatMap((id, i) => {
    const r = recipeOf(id);
    return (order.got >> i) & 1 && r.container !== null ? r.parts : [];
  });
}

/** 自助餐桌面上要畫的菜：已上桌的（飲料或開動後整張單），加上坐回座位等飲料時先放上桌的盤裝菜（問題 66） */
export function buffetTableDishes(
  stationId: string,
  wireOn: readonly string[] | undefined,
  entities: ReadonlyMap<string, Json>,
): readonly string[] {
  const base = wireOn ?? [];
  for (const [key, value] of entities) {
    if (key[0] !== 'o') continue;
    const o = value as unknown as OrderWire;
    if (o.at !== stationId || o.buf?.s !== 'sit' || !o.buf.p) continue;
    const seated = o.r.filter((id, i) => ((o.got >> i) & 1) !== 0 && recipeOf(id).container !== null);
    if (seated.length === 0) return base;
    return base.length === 0 ? seated : [...base, ...seated];
  }
  return base;
}

/** 這一段他不在座位上 */
export const isAway = (order: Pick<OrderWire, 'buf'>): boolean =>
  order.buf?.s === 'walk' || order.buf?.s === 'wait' || order.buf?.s === 'back';

interface Spot {
  counter: string;
  cell: number;
  /** 走來這裡之前站的那一格（換餐檯時用） */
  from?: number;
}

/** 從餐檯前面那幾格往外數，外場地板由近到遠 */
function around(map: LevelMap, counter: Station): number[] {
  const { grid, floor } = map;
  const out = diningBeside(map, counter);
  const seen = new Set(out);
  for (let head = 0; head < out.length && out.length < 24; head++) {
    const x = cellX(grid, out[head]!);
    const y = cellY(grid, out[head]!);
    for (const [dx, dy] of [
      [0, 1],
      [0, -1],
      [1, 0],
      [-1, 0],
    ] as const) {
      const [nx, ny] = [x + dx, y + dy];
      if (nx < 0 || ny < 0 || nx >= grid.w || ny >= grid.h) continue;
      const cell = cellOf(grid, nx, ny);
      if (seen.has(cell) || floor[cell] !== 1 || grid.walk[cell] !== 1) continue;
      seen.add(cell);
      out.push(cell);
    }
  }
  return out;
}

const pointOf = (map: LevelMap, cell: number): Point2 => [cellX(map.grid, cell), cellY(map.grid, cell)];

export class Walkers {
  private readonly spots = new Map<string, Spot>();
  private readonly near = new Map<string, number[]>();

  reset(): void {
    this.spots.clear();
  }

  private cells(map: LevelMap, counter: Station): number[] {
    let cells = this.near.get(counter.id);
    if (!cells) {
      cells = around(map, counter);
      this.near.set(counter.id, cells);
    }
    return cells;
  }

  update(map: LevelMap, entities: ReadonlyMap<string, Json>, tick: number): Map<string, Walker> {
    const orders: [string, OrderWire][] = [];
    for (const [key, value] of entities) {
      if (key[0] !== 'o') continue;
      const o = value as unknown as OrderWire;
      if (o.at && isAway(o)) orders.push([key, o]);
    }
    orders.sort((a, b) => Number(a[0].slice(1)) - Number(b[0].slice(1)));

    // 走了的人把位子讓出來
    for (const key of this.spots.keys()) if (!orders.some(([k]) => k === key)) this.spots.delete(key);
    // 已經有位子的不挪，新來的挑最近的空位
    const used = new Set<number>();
    const heading = ([, o]: [string, OrderWire]) => o.buf!.s !== 'back';
    for (const [key, o] of orders.filter(heading)) {
      const spot = this.spots.get(key);
      if (spot && spot.counter === o.buf!.to) used.add(spot.cell);
    }
    for (const [key, o] of orders.filter(heading)) {
      const old = this.spots.get(key);
      const to = o.buf!.to;
      if (!to || old?.counter === to) continue;
      const counter = map.byId.get(to);
      if (!counter) continue;
      const cells = this.cells(map, counter);
      const cell = cells.find((c) => !used.has(c)) ?? cells[0];
      if (cell === undefined) continue;
      used.add(cell);
      this.spots.set(key, {
        counter: to,
        cell,
        ...(old && old.counter === o.buf!.at0 ? { from: old.cell } : {}),
      });
    }

    const out = new Map<string, Walker>();
    for (const [key, o] of orders) {
      const walker = this.place(map, key, o, tick);
      if (walker) out.set(key, walker);
    }
    return out;
  }

  private place(map: LevelMap, key: string, o: OrderWire, tick: number): Walker | null {
    const buf = o.buf!;
    const chair = map.byId.get(o.at!);
    const to = buf.to ? map.byId.get(buf.to) : undefined;
    if (!chair) return null;
    const spot = this.spots.get(key);
    const make = (x: number, y: number, yaw: number, moving: boolean): Walker => ({
      key,
      at: o.at!,
      x,
      y,
      yaw,
      moving,
    });

    if (buf.s === 'wait') {
      if (!spot || !to) return null;
      const [x, y] = pointOf(map, spot.cell);
      return make(x, y, Math.atan2(to.x - x, to.y - y), false);
    }

    const from = buf.at0 ? map.byId.get(buf.at0) : undefined;
    if (!from || !to) return null;
    const seated = (s: Station) => s.id === chair.id;
    // 起點：座位旁邊的地板，或剛才在餐檯前站的那一格
    const start = seated(from)
      ? diningBeside(map, from)
      : [
          (buf.s === 'back' && spot?.counter === from.id ? spot.cell : spot?.from) ??
            this.cells(map, from)[0]!,
        ];
    const end = seated(to) ? diningBeside(map, to) : spot ? [spot.cell] : diningBeside(map, to);
    const found = diningPath(map, start, new Set(end));
    const path: Point2[] = found ?? [
      [from.x, from.y],
      [to.x, to.y],
    ];
    if (found && seated(from)) path.unshift([from.x, from.y]);
    if (found && seated(to)) path.push([to.x, to.y]);
    const pose = guestPoseOnPath(path, buf.k0 ?? tick, buf.k1 ?? tick, tick);
    const moving = pose.progress < 1;
    const yaw = moving || seated(to) ? pose.yaw : Math.atan2(to.x - pose.x, to.y - pose.y);
    return make(pose.x, pose.y, yaw, moving);
  }
}
