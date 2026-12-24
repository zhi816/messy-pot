import type { Group, Mesh } from 'three';
import type { Json } from '../../../shared/entities.ts';
import type { Terrain } from '../../../shared/levels/terrain.ts';
import type { LevelDef, LevelMap, Station } from '../../../shared/levels/types.ts';
import { cookedPart, recipeOf } from '../../../shared/recipes.ts';
import { heatState } from '../../../shared/sim/cooking.ts';
import { RULES } from '../../../shared/sim/rules.ts';
import {
  BURNT,
  type CallWire,
  type ChefWire,
  type Item,
  type OrderWire,
  type Process,
  type StationWire,
  type TerrainWire,
} from '../../../shared/sim/types.ts';
import type { ChefPose } from '../../contract.ts';
import type { Side } from '../model/bubbles.ts';
import { stepAside } from '../model/crowd.ts';
import { seatColor } from '../model/looks.ts';
import { PAYER, Queue, type Stand } from '../model/queue.ts';
import { TILE, wallSink, worldX, worldZ } from '../model/view.ts';
import { type Act, Chef } from './chef.ts';
import { guestShape } from './chef-model.ts';
import { dirtyShape, dishShape, foodShape, itemShape, stackShape, type Ware } from './food.ts';
import type { Kit } from './kit.ts';
import { buildKitchen, type Seat, seatOf, topHeight } from './kitchen.ts';
import { box, disc, EMPTY, fuse, lathe, put, ring, type Shape } from './shape.ts';
import { geometryOf, type Stage } from './stage.ts';

/** 模型 → 顯示卡裡的形狀，同樣的東西只做一份 */
class Shelf {
  private readonly made = new Map<string, ReturnType<typeof geometryOf>>();
  get(key: string, make: () => Shape) {
    let g = this.made.get(key);
    if (!g) {
      g = geometryOf(make());
      this.made.set(key, g);
    }
    return g;
  }
  dispose(): void {
    for (const g of this.made.values()) g.dispose();
    this.made.clear();
  }
}

/** 一個位置上的東西：換了就彈一下，沒有就藏起來 */
class Slot {
  readonly mesh: Mesh;
  private key = '';
  private pop = 0;
  size = 1;
  constructor(
    private readonly shelf: Shelf,
    stage: Stage,
    parent: Group,
  ) {
    this.mesh = stage.mesh(EMPTY);
    this.mesh.geometry.dispose();
    this.mesh.visible = false;
    parent.add(this.mesh);
  }
  show(key: string, make: () => Shape): void {
    if (key === this.key) return;
    this.key = key;
    this.mesh.visible = key !== '';
    if (key === '') return;
    this.mesh.geometry = this.shelf.get(key, make);
    this.pop = 1;
  }
  get shown(): boolean {
    return this.key !== '';
  }
  hide(): void {
    this.show('', () => EMPTY);
  }
  tick(dt: number): void {
    if (this.pop > 0) this.pop = Math.max(0, this.pop - dt * 5);
    this.mesh.scale.setScalar(this.size * (1 + Math.sin(this.pop * Math.PI) * 0.28));
  }
}

/** 客人現在在哪裡，給頭上的泡泡用（公尺） */
export interface GuestAt {
  /** 單號；叫人結帳的是 PAYER；正在吃的是桌子的 id */
  id: string;
  x: number;
  /** 比站在地上高多少 */
  y: number;
  z: number;
  /** 桌子或窗口在他的哪一邊 */
  toward: Side;
}

/** 站在窗口外的客人比坐著的高 */
const STANDING = 0.2;

/** 一位客人：來和離開時滑進滑出，吃東西會輕輕晃 */
class Guest {
  readonly slot: Slot;
  /** 出現的程度 0–1 */
  here = 0;
  constructor(
    shelf: Shelf,
    stage: Stage,
    parent: Group,
    private readonly kit: Kit,
  ) {
    this.slot = new Slot(shelf, stage, parent);
  }
  /** face：長相，沒給就維持原本的 */
  update(
    dt: number,
    time: number,
    at: Seat,
    present: boolean,
    face: number | undefined,
    eating = false,
  ): void {
    const { slot } = this;
    if (face !== undefined && this.here < 0.05) {
      const seed = face % 24;
      slot.show(`guest${seed}`, () => guestShape(this.kit, seed * 977 + 13));
    } else if (present && !slot.shown) slot.show('guest0', () => guestShape(this.kit, 13));
    this.here += ((present ? 1 : 0) - this.here) * Math.min(1, dt * 6);
    if (!present && this.here < 0.03) slot.hide();
    const away = 1 - this.here;
    const [dx, dz] = [-Math.sin(at.ry) * 0.4 * away, -Math.cos(at.ry) * 0.4 * away];
    const bounce = eating ? Math.abs(Math.sin(time * 5 + at.x)) * 0.02 : 0;
    slot.mesh.position.set(at.x + dx, at.y + bounce, at.z + dz);
    slot.mesh.rotation.set(0, at.ry + Math.sin(time * 1.4 + at.x) * 0.08, 0);
    slot.size = Math.max(0.001, this.here);
    if (slot.shown) slot.tick(dt);
  }
}

const coins = (): Shape =>
  fuse(
    ...[0, 1, 2].map((k) =>
      put(disc(0.075, 0.022, k % 2 ? '#ffe08a' : '#f7c95b', 0.007), {
        x: (k - 1) * 0.05,
        y: k * 0.024,
        z: (k % 2) * 0.05,
      }),
    ),
  );

const flame = (hex: string, h: number): Shape =>
  lathe(
    [
      [0, 0],
      [0.11 * h, 0.03 * h],
      [0.13 * h, 0.13 * h],
      [0.08 * h, 0.27 * h],
      [0, 0.44 * h],
    ],
    hex,
    10,
  );
const fire = (): Shape =>
  fuse(
    flame('#ff7a2f', 1.35),
    put(flame('#ff9a3d', 0.9), { x: 0.14, z: 0.05 }),
    put(flame('#ff9a3d', 0.85), { x: -0.14, z: 0.03 }),
    put(flame('#ffd75e', 0.9), { z: 0.09 }),
  );

/** 還沒開放：蓋著布，上面有一塊牌子 */
const cover = (s: Station): Shape => {
  const top = topHeight(s);
  return fuse(
    put(box(0.72, 0.05, 0.72, 0.02, '#d9cdb8'), { y: top + 0.03 }),
    put(box(0.36, 0.2, 0.04, 0.03, '#fffaf1'), { y: top + 0.19, z: 0.1, rx: -0.3 }),
    put(box(0.2, 0.035, 0.05, 0.01, '#ef5a45'), { y: top + 0.19, z: 0.115, rx: -0.3 }),
  );
};

const frameOf = (hex: string): Shape => {
  const r = TILE / 2 - 0.02;
  return fuse(
    ...[-1, 1].flatMap((k) => [
      put(box(r * 2 + 0.05, 0.03, 0.05, 0.012, hex), { z: k * r }),
      put(box(0.05, 0.03, r * 2 + 0.05, 0.012, hex), { x: k * r }),
    ]),
  );
};

const hash = (s: string): number => {
  let h = 7;
  for (const c of s) h = (h * 31 + c.charCodeAt(0)) % 2147483647;
  return h || 1;
};

interface Spot {
  station: Station;
  group: Group;
  item: Slot;
  cook: Slot;
  clean: Slot;
  dirty: Slot;
  extra: Slot;
  dishes: Slot[];
  guest: Guest;
  seat: Seat;
}

export interface Frame {
  dt: number;
  tick: number;
  chefs: readonly ChefPose[];
  entities: ReadonlyMap<string, Json>;
  terrain: Terrain | null;
  me: number;
}

/** 一關的 3D 畫面：每個畫格把伺服器的狀態擺到位 */
export class PlayView {
  private readonly root: Group;
  private readonly shelf = new Shelf();
  private readonly spots: Spot[] = [];
  private readonly movers = new Map<string, Group>();
  private readonly queue: Queue;
  private stands: ReadonlyMap<string, Stand> = new Map();
  private readonly line = new Map<string, { guest: Guest; at: Seat }>();
  /** ax、ay：和別人站在一起時，畫面上往旁邊讓了多少（格） */
  private readonly chefs = new Map<
    number,
    { chef: Chef; mark: Mesh; held: Slot; yaw: number; ax: number; ay: number }
  >();
  private readonly tapMark: Mesh;
  private readonly aimMark: Mesh;
  private readonly wall: Mesh;
  private readonly ware: Ware;
  private readonly hasChairs: boolean;
  private tapLeft = 0;
  private time = 0;

  constructor(
    private readonly stage: Stage,
    private readonly kit: Kit,
    level: LevelDef,
    readonly map: LevelMap,
  ) {
    this.ware = (level.container ?? 'plate') as Ware;
    this.queue = new Queue(map);
    this.hasChairs = map.stations.some((s) => s.kind === 'chair');
    const model = buildKitchen(kit, level, map);
    this.wall = stage.mesh(model.wall);
    this.root = stage.group(stage.mesh(model.still), this.wall);
    for (const [name, shape] of model.movers) {
      const g = stage.group(stage.mesh(shape));
      this.movers.set(name, g);
      this.root.add(g);
    }
    for (const s of map.stations) this.spots.push(this.spotOf(s));
    this.tapMark = stage.mesh(put(ring(0.2, 0.022, '#ffffff', 28), { y: 0.02 }), stage.glow, false);
    this.aimMark = stage.mesh(frameOf('#ffe08a'), stage.glow, false);
    this.tapMark.visible = this.aimMark.visible = false;
    this.root.add(this.tapMark, this.aimMark);
    stage.scene.add(this.root);
    const { bg, light } = kit.palette(level.venue);
    stage.mood(bg, light);
  }

  private spotOf(station: Station): Spot {
    const group = this.stage.group();
    const { w, h } = this.map.grid;
    group.position.set(worldX(w, station.x), 0, worldZ(h, station.y));
    (station.mover ? this.movers.get(station.mover)! : this.root).add(group);
    const slot = () => new Slot(this.shelf, this.stage, group);
    const spot: Spot = {
      station,
      group,
      item: slot(),
      cook: slot(),
      clean: slot(),
      dirty: slot(),
      extra: slot(),
      dishes: [slot(), slot(), slot()],
      guest: new Guest(this.shelf, this.stage, group, this.kit),
      seat: seatOf(this.map, station),
    };
    const top = topHeight(station);
    spot.item.mesh.position.y = top;
    spot.cook.mesh.position.set(
      0,
      station.item === 'boil' ? 0.8 : station.item === 'pour' ? 0.545 : 0.6,
      station.item === 'pour' ? 0.14 : 0,
    );
    const sink = station.kind === 'sink';
    spot.clean.mesh.position.set(sink ? 0.2 : 0, sink ? 0.6 : top, sink ? -0.12 : 0);
    spot.dirty.mesh.position.set(sink ? -0.1 : 0, sink ? 0.46 : top, sink ? 0.08 : 0);
    spot.extra.mesh.position.y = top;
    return spot;
  }

  /** 畫面變高變矮時，後牆露出多少跟著變 */
  fit(height: number): void {
    this.wall.position.y = -wallSink(height);
  }

  /** 點下去的回饋：地板上一圈波紋 */
  tapped(cell: number): void {
    const { w, h } = this.map.grid;
    this.tapMark.position.set(worldX(w, cell % w), 0, worldZ(h, Math.floor(cell / w)));
    this.tapLeft = 1;
  }

  chef(seat: number): Chef | undefined {
    return this.chefs.get(seat)?.chef;
  }

  /** 角色頭頂在世界座標的位置，名牌與表情用。沒上場的人（等下一關）沒有 */
  headOf(seat: number): { x: number; z: number } | null {
    const c = this.chefs.get(seat);
    return c?.chef.root.visible ? { x: c.chef.root.position.x, z: c.chef.root.position.z } : null;
  }

  dress(seat: number, look: Parameters<Chef['wear']>[0]): void {
    const old = this.chefs.get(seat);
    if (old) {
      old.chef.wear(look);
      return;
    }
    const chef = new Chef(this.stage, this.kit, look);
    this.root.add(chef.root);
    const mark = this.stage.mesh(
      put(ring(0.27, 0.02, seatColor(seat), 28), { y: 0.012 }),
      this.stage.glow,
      false,
    );
    chef.root.add(mark);
    this.chefs.set(seat, {
      chef,
      mark,
      held: new Slot(this.shelf, this.stage, chef.hand),
      yaw: 0,
      ax: 0,
      ay: 0,
    });
  }

  update(f: Frame): void {
    this.time += f.dt;
    const { w, h } = this.map.grid;
    const moving = f.entities.get('m') as TerrainWire | undefined;
    for (const [name, group] of this.movers) {
      const o = moving && f.terrain ? f.terrain.offsetAt(moving, name, f.tick) : { x: 0, y: 0 };
      group.position.set(o.x * TILE, 0, o.y * TILE);
    }

    const guests = new Map<string, number>();
    const line: string[] = [];
    for (const [key, value] of f.entities) {
      if (key[0] !== 'o') continue;
      const o = value as unknown as OrderWire;
      if (o.at) guests.set(o.at, hash(o.at + key));
      else line.push(key);
    }
    this.lineUp(line, f);
    const call = f.entities.get('n') as CallWire | undefined;
    if (call && !guests.has(call.at)) guests.set(call.at, hash(call.at));
    for (const spot of this.spots) this.place(spot, f, guests.get(spot.station.id));

    const seen = new Set<number>();
    const aside = stepAside(f.chefs, f.me, this.map.grid);
    const ease = Math.min(1, f.dt * 9);
    for (const p of f.chefs) {
      const c = this.chefs.get(p.seat);
      if (!c) continue;
      seen.add(p.seat);
      const wire = f.entities.get(`c${p.seat}`) as ChefWire | undefined;
      const job = wire?.j ? this.map.byId.get(wire.j) : undefined;
      if (job && !p.moving) c.yaw = Math.atan2(job.x - p.x, job.y - p.y);
      else if (p.dx || p.dy) c.yaw = Math.atan2(p.dx, p.dy);
      const act: Act = !job || p.moving ? null : job.kind === 'board' ? 'chop' : 'wash';
      this.hold(c.held, wire?.h);
      c.held.tick(f.dt);
      const to = aside.get(p.seat);
      c.ax += ((to?.x ?? 0) - c.ax) * ease;
      c.ay += ((to?.y ?? 0) - c.ay) * ease;
      c.chef.root.visible = true;
      c.chef.update(f.dt, {
        x: worldX(w, p.x + c.ax),
        z: worldZ(h, p.y + c.ay),
        yaw: c.yaw,
        moving: p.moving,
        carrying: wire?.h !== undefined,
        act,
      });
    }
    for (const [seat, c] of this.chefs) if (!seen.has(seat)) c.chef.root.visible = false;

    this.marks(f);
  }

  /** 櫃檯關的客人：站在窗口外，換位子時走過去 */
  private lineUp(orders: string[], f: Frame): void {
    orders.sort((a, b) => Number(a.slice(1)) - Number(b.slice(1)));
    const call = f.entities.get('n') as CallWire | undefined;
    this.stands = this.queue.update(
      orders,
      (s) => (f.entities.get(s.id) as StationWire | undefined)?.off === 1,
      call?.at,
    );
    for (const [key, stand] of this.stands) {
      const to = this.standAt(stand);
      const old = this.line.get(key);
      if (!old) {
        this.line.set(key, { guest: new Guest(this.shelf, this.stage, this.root, this.kit), at: to });
        continue;
      }
      const step = Math.min(1, f.dt * 5);
      old.at = { ...to, x: old.at.x + (to.x - old.at.x) * step, z: old.at.z + (to.z - old.at.z) * step };
    }
    for (const [key, { guest, at }] of this.line) {
      const present = this.stands.has(key);
      const face = key === PAYER && call ? `${call.at}${call.k}` : key;
      guest.update(f.dt, this.time, at, present, present ? hash(face) : undefined);
      if (present || guest.slot.shown) continue;
      guest.slot.mesh.removeFromParent();
      this.line.delete(key);
    }
  }
  private standAt({ x, y, window }: Stand): Seat {
    const { w, h } = this.map.grid;
    const seat = seatOf(this.map, window);
    return { x: worldX(w, x) + seat.x, y: seat.y + STANDING, z: worldZ(h, y) + seat.z, ry: seat.ry };
  }

  /** 場上每位客人的位置：等點餐、等菜、叫人結帳、正在吃 */
  guests(entities: Frame['entities']): GuestAt[] {
    const out: GuestAt[] = [];
    const add = (id: string, at: Seat) => {
      const [dx, dz] = [Math.sin(at.ry), Math.cos(at.ry)];
      const toward: Side =
        Math.abs(dx) > Math.abs(dz) ? (dx > 0 ? 'right' : 'left') : dz > 0 ? 'below' : 'above';
      out.push({ id, x: at.x, y: at.y, z: at.z, toward });
    };
    const { w, h } = this.map.grid;
    const table = (id: string, key: string) => {
      const s = this.map.byId.get(id);
      if (!s) return;
      const seat = seatOf(this.map, s);
      add(key, { ...seat, x: worldX(w, s.x) + seat.x, z: worldZ(h, s.y) + seat.z });
    };
    for (const [key, value] of entities) {
      const { at } = value as unknown as OrderWire;
      if (key[0] === 'o' && at) table(at, key);
      if (key[0] === 's' && (value as unknown as StationWire).eat !== undefined) table(key, key);
    }
    for (const [key, stand] of this.stands) add(key, this.standAt(stand));
    const call = entities.get('n') as CallWire | undefined;
    if (call && !this.stands.has(PAYER)) table(call.at, PAYER);
    return out;
  }

  private marks(f: Frame): void {
    this.tapLeft = Math.max(0, this.tapLeft - f.dt * 2.2);
    this.tapMark.visible = this.tapLeft > 0;
    this.tapMark.scale.setScalar(1.35 - this.tapLeft * 0.6);
    const goal = (f.entities.get(`c${f.me}`) as ChefWire | undefined)?.g;
    const spot = goal ? this.spots.find((s) => s.station.id === goal) : undefined;
    this.aimMark.visible = spot !== undefined;
    if (spot) {
      const at = spot.group.position;
      this.aimMark.position.set(at.x, topHeight(spot.station) + 0.03 + Math.sin(this.time * 7) * 0.012, at.z);
    }
  }

  private hold(slot: Slot, item: Item | undefined): void {
    if (item) slot.show(this.keyOf(item), () => itemShape(this.kit, this.ware, item));
    else slot.hide();
  }
  private keyOf(item: Item): string {
    return item.t === 'food' ? item.p : `${this.ware}${item.d ?? ''}:${item.c.join('/')}`;
  }

  private place(spot: Spot, f: Frame, guest: number | undefined): void {
    const { station: s } = spot;
    const wire = (f.entities.get(s.id) ?? {}) as StationWire;

    this.hold(spot.item, wire.i);
    if (s.kind === 'belt') {
      // 東西從上一格滑進來
      const late = wire.m === undefined ? 0 : 1 - Math.min(1, (f.tick - wire.m) / (RULES.beltTicks * 0.6));
      const [dx, dy] = (
        [
          [0, -1],
          [1, 0],
          [0, 1],
          [-1, 0],
        ] as const
      )[s.dir ?? 1]!;
      spot.item.mesh.position.x = -dx * TILE * late;
      spot.item.mesh.position.z = -dy * TILE * late;
    }

    if (wire.cook && s.item) {
      const process = s.item as Process;
      const { p } = wire.cook;
      const state = heatState(process, wire.cook, f.tick);
      const part = state === 'burnt' ? BURNT : state === 'cooking' ? p : cookedPart(process, p);
      spot.cook.show(part, () => foodShape(this.kit, part));
      const busy = state === 'cooking' || state === 'warn';
      spot.cook.size = process === 'pour' ? 1 : 1.35;
      spot.cook.mesh.rotation.y = busy && process === 'stirfry' ? Math.sin(this.time * 9) * 0.5 : 0;
      if (process === 'boil') spot.cook.mesh.position.y = 0.82 + (busy ? Math.sin(this.time * 6) * 0.018 : 0);
    } else spot.cook.hide();

    const clean = wire.n ?? 0;
    if (clean > 0 && (s.kind === 'plates' || s.kind === 'sink')) {
      const n = Math.min(clean, 5);
      spot.clean.show(`stack${n}`, () => stackShape(this.kit, this.ware, n));
    } else spot.clean.hide();
    const dirty = wire.d ?? 0;
    if (dirty > 0) {
      const n = Math.min(dirty, 4);
      spot.dirty.show(`dirty${n}`, () => dirtyShape(this.kit, this.ware, n));
    } else spot.dirty.hide();

    if (wire.fire) {
      spot.extra.show('fire', fire);
      spot.extra.mesh.scale.set(1, 1, 1);
      spot.extra.size = 1 + Math.sin(this.time * 17) * 0.12;
    } else if (wire.off) spot.extra.show(`cover${s.kind}`, () => put(cover(s), { y: -topHeight(s) }));
    else if (wire.tip && !wire.eat) spot.extra.show('tip', coins);
    else spot.extra.hide();

    const on = wire.on ?? [];
    spot.dishes.forEach((slot, i) => {
      const id = on[i];
      if (id === undefined) slot.hide();
      else {
        const r = recipeOf(id);
        slot.show(`dish:${id}`, () => dishShape(this.kit, r.container, r.parts));
        const a = (i / Math.max(1, on.length)) * Math.PI * 2;
        const far = on.length > 1 ? 0.14 : 0;
        slot.mesh.position.set(Math.sin(a) * far, topHeight(s), Math.cos(a) * far);
        slot.size = on.length > 1 ? 0.72 : 0.95;
      }
    });

    if (s.kind === 'chair' || (s.kind === 'table' && !this.hasChairs)) {
      const present = guest !== undefined || wire.eat !== undefined;
      spot.guest.update(f.dt, this.time, spot.seat, present, guest, wire.eat !== undefined);
    }
    for (const slot of [spot.item, spot.cook, spot.clean, spot.dirty, spot.extra, ...spot.dishes]) {
      if (slot.shown) slot.tick(f.dt);
    }
  }

  dispose(): void {
    this.root.removeFromParent();
    this.shelf.dispose();
    for (const { chef, mark } of this.chefs.values()) {
      chef.dispose();
      mark.geometry.dispose();
    }
    for (const child of [this.root, ...this.movers.values()]) {
      for (const c of child.children) if ('geometry' in c) (c as Mesh).geometry.dispose();
    }
  }
}

/** 首頁和大廳的小舞台：一塊圓地毯 */
export const podium = (hex: string, edge: string): Shape =>
  fuse(
    put(disc(1.9, 0.08, edge, 0.03, 1.9, 48), { y: -0.09 }),
    put(disc(1.78, 0.02, hex, 0.008, 1.78, 48), { y: -0.02 }),
  );
