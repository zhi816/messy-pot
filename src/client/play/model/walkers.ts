import type { Json } from '../../../shared/entities.ts';
import { cellX, cellY } from '../../../shared/grid.ts';
import { buffetSpots, guestPathBetweenCells, type Point2 } from '../../../shared/levels/guest-path.ts';
import type { LevelMap, Station } from '../../../shared/levels/types.ts';
import { recipeOf } from '../../../shared/recipes.ts';
import type { OrderWire, Part } from '../../../shared/sim/types.ts';
import { guestPoseOnPath } from './path-pose.ts';

/**
 * 自己夾菜的客人離開座位之後在哪裡：走去餐檯、站在餐檯前等、端著盤子走回來。
 * 站位格由伺服器決定並隨訂單 buf（at / c0）傳來，重連時照樣精準還原；
 * 舊存檔／舊快照未帶 at 與 c0 時，自動退回本機就近排位以維持向下相容。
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
      cells = buffetSpots(map, counter);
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

    // 伺服器已給站位格的直接同步；舊資料沒給（at / c0 皆無）才退回本機排位
    const used = new Set<number>();
    const heading = ([, o]: [string, OrderWire]) => o.buf!.s !== 'back';
    for (const [key, o] of orders.filter(heading)) {
      const buf = o.buf!;
      if (buf.at !== undefined && buf.to) {
        used.add(buf.at);
        this.spots.set(key, {
          counter: buf.to,
          cell: buf.at,
          ...(buf.c0 !== undefined ? { from: buf.c0 } : {}),
        });
        continue;
      }
      const spot = this.spots.get(key);
      if (spot && spot.counter === buf.to) used.add(spot.cell);
    }
    for (const [key, o] of orders.filter(heading)) {
      const buf = o.buf!;
      if (buf.at !== undefined) continue;
      const old = this.spots.get(key);
      const to = buf.to;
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
        ...(old && old.counter === buf.at0 ? { from: old.cell } : {}),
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
      const cell = buf.at ?? spot?.cell;
      if (cell === undefined || !to) return null;
      const [x, y] = pointOf(map, cell);
      return make(x, y, Math.atan2(to.x - x, to.y - y), false);
    }

    const from = buf.at0 ? map.byId.get(buf.at0) : undefined;
    if (!from || !to) return null;
    const seated = (s: Station) => s.id === chair.id;
    const fromCell = seated(from)
      ? undefined
      : (buf.c0 ??
        (buf.s === 'back' && spot?.counter === from.id ? spot.cell : spot?.from) ??
        this.cells(map, from)[0]);
    const toCell = seated(to) ? undefined : (buf.at ?? spot?.cell);
    const path = guestPathBetweenCells(map, from, to, fromCell, toCell);
    const pose = guestPoseOnPath(path, buf.k0 ?? tick, buf.k1 ?? tick, tick);
    const moving = pose.progress < 1;
    const yaw = moving || seated(to) ? pose.yaw : Math.atan2(to.x - pose.x, to.y - pose.y);
    return make(pose.x, pose.y, yaw, moving);
  }
}
