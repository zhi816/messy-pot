import type { Group, Material, Mesh } from 'three';
import { MOTION } from '../../../shared/config.ts';
import type { Json } from '../../../shared/entities.ts';
import { cellOf } from '../../../shared/grid.ts';
import { diningPath, GUEST_WALK_SPEED } from '../../../shared/levels/guest-path.ts';
import type { Terrain } from '../../../shared/levels/terrain.ts';
import type { LevelDef, LevelMap, ScreenRect, Station } from '../../../shared/levels/types.ts';
import { cookedPart, RECIPES, recipeOf } from '../../../shared/recipes.ts';
import { heatState } from '../../../shared/sim/cooking.ts';
import { RULES } from '../../../shared/sim/rules.ts';
import {
  type BellWire,
  BURNT,
  type ChefWire,
  type Item,
  type Part,
  type Process,
  type StationWire,
  type TerrainWire,
} from '../../../shared/sim/types.ts';
import type { ChefPose } from '../../contract.ts';
import { stepAside } from '../model/crowd.ts';
import { arrivalRoute, GuestTracker, nudgeGuestsFromChefs } from '../model/guests.ts';
import { seatColor } from '../model/looks.ts';
import { layoutTableExtras, layoutTablePlates, type PlateSpot, type TableExtras } from '../model/plates.ts';
import { hostGroupsOf, waitingOffsets } from '../model/seating.ts';
import {
  facing,
  isStand,
  type Place,
  placeId,
  placesOf,
  type Seat,
  shifted,
  standsIn,
  wholeMap,
} from '../model/seats.ts';
import { PEOPLE, TILE, WALL_TALL, wallFor, worldX, worldZ } from '../model/view.ts';
import { buffetTableDishes, type Walker } from '../model/walkers.ts';
import { type Act, Chef } from './chef.ts';
import {
  dirtyShape,
  dishBaseShape,
  dishFoodShape,
  dishShape,
  eatFoodScale,
  foodShape,
  itemShape,
  stackShape,
  type Ware,
  wareShape,
} from './food.ts';
import type { Kit } from './kit.ts';
import { buildKitchen, CHAIR, topHeight } from './kitchen.ts';
import { guestShape } from './old-guests.ts';
import { box, disc, EMPTY, fuse, lathe, put, ring, type Shape } from './shape.ts';
import { geometryOf, type Stage } from './stage.ts';
import {
  type GuestPose,
  KITCHEN_DRINK_SCALE,
  KITCHEN_PLATE_SCALE,
  type Theme,
  WALK_FRAMES,
} from './theme-model.ts';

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

/** 舊版店面水槽比較小，疊著的盤子跟著縮一點（盤架和廚房檯面另用 KITCHEN_PLATE_SCALE） */
const STACKED = 0.85;
/** 新店面盤架內凹（底 0.526、框緣 0.554），放大後的盤子墊高到框緣之上避免穿模 */

/** 廚房格位上容器（盤／碗／紙盒／防油紙／鐵盤）的縮放倍率；客人桌另由 model/plates.ts 計算 */
export function kitchenPlateScale(
  s: Pick<Station, 'kind'>,
  _ware: Ware,
  dirty: boolean,
  theme?: Pick<Theme, 'stack'>,
): number {
  if (s.kind === 'chair' || s.kind === 'table') return 1;
  if (s.kind === 'sink') return theme?.stack(s as Station, dirty) ?? STACKED;
  return theme?.stack(s as Station, dirty) ?? KITCHEN_PLATE_SCALE;
}

/** 不需盛盤的獨立飲品／冰品（可樂、冰淇淋、奶茶等）：僅放在非客人桌的工作檯上放大，端回客人桌恢復原尺寸 */
const COUNTER_DRINK_PARTS = new Set<string>(
  Object.values(RECIPES)
    .filter((r) => r.container === null || r.dispense)
    .flatMap((r) => (r.dispense ? [r.dispense.item, ...r.parts] : r.parts)),
);

/** 廚房格位上單一物品（spot.item）的縮放倍率：非客人桌上的容器（盤／碗／袋／盒／鐵盤）放大 1.3x、飲料／冰淇淋放大 1.8x；客人桌維持 1 */
export function kitchenItemScale(s: Pick<Station, 'kind'>, _ware: Ware, item: Item | undefined): number {
  if (s.kind === 'chair' || s.kind === 'table' || !item) return 1;
  if (item.t === 'food' && COUNTER_DRINK_PARTS.has(item.p)) return KITCHEN_DRINK_SCALE;
  return item.t === 'plate' ? KITCHEN_PLATE_SCALE : 1;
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
    material: Material = stage.toy,
  ) {
    this.mesh = stage.mesh(EMPTY, material);
    this.mesh.geometry.dispose();
    this.mesh.visible = false;
    parent.add(this.mesh);
  }
  /** 換成同一個東西的另一個姿勢：不彈 */
  swap(key: string, make: () => Shape): void {
    if (key === this.key) return;
    const fresh = this.key === '';
    this.show(key, make);
    if (!fresh) this.pop = 0;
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

/** 客人端盤子的位置：離身體中心往前多遠、離地多高、縮成幾倍（公尺） */
const CARRY = { ahead: 0.36, high: 0.4, size: 0.9 } as const;

/** 一位客人：走進門與走出門照路線走，坐下或站好時微微晃 */

class Guest {
  readonly slot: Slot;
  /** 出現的程度 0–1 */
  here = 0;
  private wasMoving = false;
  /** 自己夾菜時拿在手上的盤子 */
  readonly plate: Slot;
  constructor(
    shelf: Shelf,
    stage: Stage,
    parent: Group,
    private readonly kit: Kit,
    private readonly theme?: Theme,
  ) {
    this.slot = new Slot(shelf, stage, parent, theme && stage.glaze);
    this.plate = new Slot(shelf, stage, parent, theme && stage.glaze);
  }
  /** 盤子端在身前；parts 是盤子上的菜，沒有盤子給 undefined */
  carry(dt: number, at: Seat, parts: readonly Part[] | undefined): void {
    const { plate, kit } = this;
    if (!parts) {
      plate.hide();
      return;
    }
    plate.show(`carry:${parts.join('/')}`, () => wareShape(kit, 'plate', parts));
    plate.mesh.position.set(
      at.x + Math.sin(at.ry) * CARRY.ahead,
      CARRY.high,
      at.z + Math.cos(at.ry) * CARRY.ahead,
    );
    plate.size = CARRY.size;
    plate.tick(dt);
  }
  private pose(theme: Theme, face: number, pose: GuestPose): void {
    const color = theme.colorOf(face);
    this.slot.swap(`bean:${color}:${pose}`, () => theme.guest(color, pose));
  }
  /** face：長相。同一位客人從頭到尾都一樣，續點、吃飯、結帳也不換 */
  update(
    dt: number,
    time: number,
    at: Seat,
    present: boolean,
    face: number,
    stands: boolean,
    eating: boolean,
    moving: boolean,
  ) {
    const { slot, theme } = this;
    const seed = face % 24;
    // 每位客人眨眼的時間錯開
    const blinking = (time + face * 1.37) % 3.7 < 0.13;
    if (moving && present) {
      this.wasMoving = true;
      this.here = 1;
      if (theme) {
        const turn = (time * 10 + face) / (Math.PI * 2);
        this.pose(theme, face, Math.floor((turn - Math.floor(turn)) * WALK_FRAMES));
      } else slot.show(`guest${seed}true`, () => guestShape(this.kit, seed * 977 + 13, true));
      // 新客人的起伏和左右晃已經算在每一格裡
      const bob = theme ? 0 : Math.abs(Math.sin(time * 10 + face)) * 0.035;
      slot.mesh.position.set(at.x, at.y + bob, at.z);
      slot.mesh.rotation.set(0, at.ry + (theme ? 0 : Math.sin(time * 10 + face) * 0.08), 0);
      slot.size = theme ? 1 : PEOPLE;
      if (slot.shown) slot.tick(dt);
      return;
    }
    if (!present && this.wasMoving) {
      this.here = 0;
      slot.hide();
      return;
    }
    this.wasMoving = false;
    if (theme) {
      if (present) this.pose(theme, face, stands ? 0 : blinking ? 'blink' : 'sit');
    } else if (present)
      slot.show(`guest${seed}${stands}`, () => guestShape(this.kit, seed * 977 + 13, stands));
    this.here += ((present ? 1 : 0) - this.here) * Math.min(1, dt * 6);
    if (!present && this.here < 0.03) slot.hide();
    const away = 1 - this.here;
    const [dx, dz] = [-Math.sin(at.ry) * 0.4 * away, -Math.cos(at.ry) * 0.4 * away];
    const bounce = eating ? Math.abs(Math.sin(time * 5 + at.x)) * 0.02 : 0;
    // 新客人坐在椅面上的高度已經算在姿勢裡
    slot.mesh.position.set(at.x + dx, (theme ? 0 : at.y) + bounce, at.z + dz);
    slot.mesh.rotation.set(0, at.ry + Math.sin(time * 1.4 + at.x) * 0.08, 0);
    slot.size = Math.max(0.001, this.here * (theme ? 1 : PEOPLE));
    if (slot.shown) slot.tick(dt);
  }
}

interface HostFigure {
  guest: Guest;
  x: number;
  z: number;
  /** 已經離開候位格跟著廚師走 */
  out?: boolean;
}

interface HostParty {
  figures: HostFigure[];
  following: boolean;
  /** 帶位取消後走回候位區的路（世界座標） */
  back: (readonly [number, number])[][];
}

/** 跟著走的客人比廚師快一點，落後了才追得上 */
const FOLLOW_SPEED = MOTION.speed * TILE * 1.35;
/** 一口氣差這麼遠（重連、剛進畫面）就直接放過去 */
const SNAP = 2.5;
/** 客人剛進門走到候位區的速度，比跟著帶位員慢，看得出是走進來 */
const ARRIVE_SPEED = GUEST_WALK_SPEED * TILE;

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
  // 椅子只立一塊小牌子在椅面上；桌子和設備蓋一整塊布
  const chair = s.kind === 'chair';
  const top = chair ? CHAIR : topHeight(s) + 0.05;
  const sign = fuse(
    put(box(0.36, 0.2, 0.04, 0.03, '#fffaf1'), { y: top + 0.14, z: 0.1, rx: -0.3 }),
    put(box(0.2, 0.035, 0.05, 0.01, '#ef5a45'), { y: top + 0.14, z: 0.115, rx: -0.3 }),
  );
  return chair ? sign : fuse(put(box(0.72, 0.05, 0.72, 0.02, '#d9cdb8'), { y: top - 0.02 }), sign);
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

/** 盤子實際半徑（公尺：ware_plate 0.338 × kit.plate 1.2 ÷ 2） */
export const DIRTY_PLATE_RADIUS = (0.338 * 1.2) / 2;
/** 三枚硬幣外緣半徑（公尺） */
export const COIN_RADIUS = 0.125;
/** 髒盤與硬幣兩中心最小距離（公尺） */
export const MIN_DIRTY_TIP_GAP = 0.34;
/** 桌子放不下時髒盤縮小下限 */
export const MIN_DIRTY_SCALE = 0.72;

/**
 * 髒盤和小費同時在桌上時沿桌邊左右錯開，兩中心至少距離 0.34 m（不重疊）；
 * 桌面放不下時把髒盤縮小（最小 0.72 倍）；只有一樣時置中。
 * 純計算、可重複驗證，重連後看到的位置完全一樣。
 */
export function dirtyTipOffsets(
  plate: { x: number; z: number },
  hasDirty: boolean,
  hasTip: boolean,
  opts?: { baseScale?: number; maxSpan?: number },
): { dirty: { x: number; z: number }; tip: { x: number; z: number }; dirtyScale: number } {
  const baseScale = opts?.baseScale ?? 1;
  if (!hasDirty || !hasTip) {
    return {
      dirty: { x: plate.x, z: plate.z },
      tip: { x: plate.x, z: plate.z },
      dirtyScale: baseScale,
    };
  }
  let dirtyScale = baseScale;
  if (
    opts?.maxSpan !== undefined &&
    DIRTY_PLATE_RADIUS * baseScale + MIN_DIRTY_TIP_GAP + COIN_RADIUS > opts.maxSpan
  ) {
    dirtyScale = Math.max(
      MIN_DIRTY_SCALE,
      (opts.maxSpan - MIN_DIRTY_TIP_GAP - COIN_RADIUS) / DIRTY_PLATE_RADIUS,
    );
  } else {
    dirtyScale = Math.max(MIN_DIRTY_SCALE, baseScale);
  }
  const rDirty = DIRTY_PLATE_RADIUS * dirtyScale;
  const dist = Math.max(MIN_DIRTY_TIP_GAP, rDirty + COIN_RADIUS + 0.012);
  const tangent = Math.abs(plate.x) > Math.abs(plate.z) ? { x: 0, z: 1 } : { x: 1, z: 0 };
  // 依兩者外緣對稱置中，減少突出桌面邊緣的機會
  const dirtyShift = -(dist + COIN_RADIUS - rDirty) / 2;
  const tipShift = (dist + rDirty - COIN_RADIUS) / 2;
  return {
    dirty: { x: plate.x + tangent.x * dirtyShift, z: plate.z + tangent.z * dirtyShift },
    tip: { x: plate.x + tangent.x * tipShift, z: plate.z + tangent.z * tipShift },
    dirtyScale,
  };
}

interface Spot {
  station: Station;
  group: Group;
  item: Slot;
  cook: Slot;
  clean: Slot;
  dirty: Slot;
  extra: Slot;
  dishes: Slot[];
  dishFood: Slot[];
  /** 預先由 model/plates.ts 算好的各數量擺盤位置與縮放（索引 0..3） */
  dishLayouts: readonly (readonly PlateSpot[])[];
  /** 預先由 model/plates.ts 算好的髒盤與硬幣並排位置（依髒盤數 1..3） */
  dirtyExtras: Readonly<Record<1 | 2 | 3, TableExtras>>;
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
  private readonly places: ReadonlyMap<string, Place>;
  private readonly tracker: GuestTracker;
  private readonly guests = new Map<
    string,
    {
      guest: Guest;
      at: Seat;
      face: number;
      stands: boolean;
      eating: boolean;
      moving: boolean;
      plate: readonly Part[] | undefined;
    }
  >();
  /** 候位區站在地墊上的客人模型（h<gid>） */
  /** 候位客組的模型和他們現在站的位置（世界座標） */
  private readonly hostGuests = new Map<string, HostParty>();
  /** ax、ay：和別人站在一起時，畫面上往旁邊讓了多少（格） */
  private readonly chefs = new Map<
    number,
    { chef: Chef; mark: Mesh; held: Slot; yaw: number; ax: number; ay: number }
  >();
  private readonly tapMark: Mesh;
  private readonly aimMark: Mesh;
  private readonly doorLeaf: Group | null = null;
  /** 新店面的門：門片各自的軸和開多大，以及門後的街景 */
  private readonly leaves: { pivot: Group; open: number }[] = [];
  private doorView: Mesh | null = null;
  /** 除了 root 直接掛著的以外，要收掉的形狀 */
  private readonly extra: Mesh[] = [];
  private doorGlow: Mesh | null = null;
  private doorOpen = 0;
  private readonly wall: Mesh | null = null;
  /** 雙畫面店面的區域：每次只顯示鏡頭看著的那一區 */
  readonly zoneGroups: Group[] = [];
  private activeZone = 0;
  /** 換了新店面就用新店面那套料：場上的食物和小圖才會是同一個樣子 */
  private readonly kit: Kit;
  private readonly paint: Material;
  private readonly ware: Ware;
  private tapLeft = 0;
  private time = 0;

  constructor(
    private readonly stage: Stage,
    base: Kit,
    readonly level: LevelDef,
    readonly map: LevelMap,
    readonly theme?: Theme,
  ) {
    const kit = theme?.kit ?? base;
    this.kit = kit;
    this.paint = theme ? stage.glaze : stage.toy;
    this.ware = (level.container ?? 'plate') as Ware;
    this.places = new Map(placesOf(level, map).map((p) => [p.id, p]));
    this.tracker = new GuestTracker(level, map);
    const shop = theme?.build(level, map);
    if (shop) {
      this.root = stage.group();
      shop.zones.forEach((zone, i) => {
        const still = stage.mesh(zone.still, stage.glaze);
        const walls = stage.mesh(zone.walls, stage.glaze);
        walls.castShadow = false;
        const glass = stage.mesh(zone.glass, stage.glass, false);
        const shade = stage.mesh(zone.shade, stage.shade, false);
        [shade.renderOrder, glass.renderOrder] = [1, 2];
        const zg = stage.group(still, walls, shade, glass);
        this.extra.push(still, walls, shade, glass);
        if (zone.door) {
          const { door } = zone;
          const at = stage.group();
          at.position.set(door.x, 0, door.z);
          at.rotation.y = door.yaw;
          for (const { shape, hinge, open } of door.leaves) {
            const leaf = stage.mesh(shape, stage.glaze);
            const pivot = stage.group(leaf);
            pivot.position.set(...hinge);
            at.add(pivot);
            this.leaves.push({ pivot, open });
            this.extra.push(leaf);
          }
          this.doorView = stage.mesh(door.view, stage.outside, false);
          this.doorView.visible = false;
          this.doorGlow = stage.mesh(door.glow, stage.shine, false);
          this.doorGlow.visible = false;
          at.add(this.doorView, this.doorGlow);
          this.extra.push(this.doorView);
          zg.add(at);
        }
        zg.visible = i === this.activeZone;
        this.root.add(zg);
        this.zoneGroups.push(zg);
      });
    } else {
      const model = buildKitchen(kit, level, map);
      this.wall = stage.mesh(model.wall);
      this.root = stage.group(stage.mesh(model.still), this.wall);
      for (const [name, shape] of model.movers) {
        const g = stage.group(stage.mesh(shape));
        this.movers.set(name, g);
        this.root.add(g);
      }
    }
    for (const s of map.stations) this.spots.push(this.spotOf(s));
    this.tapMark = stage.mesh(put(ring(0.2, 0.022, '#ffffff', 28), { y: 0.02 }), stage.glow, false);
    this.aimMark = stage.mesh(frameOf('#ffe08a'), stage.glow, false);
    this.tapMark.visible = this.aimMark.visible = false;
    this.root.add(this.tapMark, this.aimMark);
    const { w, h } = map.grid;
    if (!shop && map.entrance) {
      const e = map.entrance;
      const pivot = stage.group();
      pivot.position.set(worldX(w, e.x), 0, worldZ(h, e.y));
      pivot.rotation.y = facing(map, e.x, e.y);
      const leaf = stage.group(
        stage.mesh(put(box(0.56, 0.86, 0.06, 0.015, '#c98a52'), { x: 0.28, y: 0.45 })),
      );
      leaf.position.set(-0.28, 0, 0);
      pivot.add(leaf);
      this.doorLeaf = leaf;
      this.doorGlow = stage.mesh(put(frameOf('#ffe08a'), { y: 0.05 }), stage.glow, false);
      this.doorGlow.position.set(worldX(w, e.x), 0, worldZ(h, e.y));
      this.doorGlow.visible = false;
      this.root.add(pivot, this.doorGlow);
    } else if (!shop && level.lane?.[0]) {
      const [lx, ly] = level.lane[0];
      this.doorGlow = stage.mesh(put(ring(0.28, 0.04, '#ffe08a', 24), { y: 0.04 }), stage.glow, false);
      this.doorGlow.position.set(worldX(w, lx), 0, worldZ(h, ly));
      this.doorGlow.visible = false;
      this.root.add(this.doorGlow);
    }
    stage.scene.add(this.root);
    const { bg, light } = kit.palette(level.venue);
    stage.mood(bg, light);
  }

  private spotOf(station: Station): Spot {
    const group = this.stage.group();
    const { w, h } = this.map.grid;
    group.position.set(worldX(w, station.x), 0, worldZ(h, station.y));
    (station.mover ? this.movers.get(station.mover)! : this.root).add(group);
    const slot = () => new Slot(this.shelf, this.stage, group, this.paint);
    const isSeat = station.kind === 'chair' || station.kind === 'table';
    const wholeTable =
      Boolean(this.level.seating?.ordersPerTable) &&
      station.kind === 'chair' &&
      station.table !== undefined &&
      this.level.tables?.[station.table] !== undefined;
    const center: PlateSpot = { x: 0, z: 0, scale: 0.95 };
    let dishLayouts: readonly (readonly PlateSpot[])[];
    let dirtyExtras: Record<1 | 2 | 3, TableExtras>;
    if (wholeTable) {
      const def = this.level.tables![station.table!]!;
      const [tw, th] = def.size;
      const cx = (def.at[0] + (tw - 1) / 2 - station.x) * TILE;
      const cz = (def.at[1] + (th - 1) / 2 - station.y) * TILE;
      const wide = tw >= 3;
      const mid = tw >= 2;
      dishLayouts = [
        [],
        [{ x: cx, z: cz, scale: 0.92 }],
        [
          { x: cx - (mid ? 0.28 : 0.17), z: cz, scale: mid ? 0.82 : 0.72 },
          { x: cx + (mid ? 0.28 : 0.17), z: cz, scale: mid ? 0.82 : 0.72 },
        ],
        mid
          ? [
              { x: cx - (wide ? 0.48 : 0.34), z: cz, scale: wide ? 0.76 : 0.68 },
              { x: cx, z: cz, scale: wide ? 0.76 : 0.68 },
              { x: cx + (wide ? 0.48 : 0.34), z: cz, scale: wide ? 0.76 : 0.68 },
            ]
          : [
              { x: cx - 0.16, z: cz - 0.11, scale: 0.66 },
              { x: cx + 0.16, z: cz - 0.11, scale: 0.66 },
              { x: cx, z: cz + 0.13, scale: 0.66 },
            ],
        wide
          ? [
              { x: cx - 0.56, z: cz, scale: 0.72 },
              { x: cx - 0.19, z: cz, scale: 0.72 },
              { x: cx + 0.19, z: cz, scale: 0.72 },
              { x: cx + 0.56, z: cz, scale: 0.72 },
            ]
          : [
              { x: cx - 0.22, z: cz - 0.15, scale: 0.66 },
              { x: cx + 0.22, z: cz - 0.15, scale: 0.66 },
              { x: cx - 0.22, z: cz + 0.15, scale: 0.66 },
              { x: cx + 0.22, z: cz + 0.15, scale: 0.66 },
            ],
      ];
      const off = (dScale: number) => dirtyTipOffsets({ x: cx, z: cz }, true, true, { baseScale: dScale });
      const e1 = off(0.85);
      const e2 = off(0.8);
      const e3 = off(0.76);
      dirtyExtras = {
        1: { dirty: { x: e1.dirty.x, z: e1.dirty.z, scale: e1.dirtyScale }, tip: e1.tip },
        2: { dirty: { x: e2.dirty.x, z: e2.dirty.z, scale: e2.dirtyScale }, tip: e2.tip },
        3: { dirty: { x: e3.dirty.x, z: e3.dirty.z, scale: e3.dirtyScale }, tip: e3.tip },
      };
    } else {
      dishLayouts = isSeat
        ? [
            [],
            layoutTablePlates(this.level, this.map, station, 1),
            layoutTablePlates(this.level, this.map, station, 2),
            layoutTablePlates(this.level, this.map, station, 3),
          ]
        : station.kind === 'prep' || station.kind === 'stall'
          ? [
              [],
              [{ x: 0, z: 0, scale: 1 }],
              [
                { x: -0.16, z: 0.02, scale: 0.9 },
                { x: 0.16, z: 0.02, scale: 0.9 },
              ],
              [
                { x: -0.17, z: 0.12, scale: 0.86 },
                { x: 0.17, z: 0.12, scale: 0.86 },
                { x: 0, z: -0.12, scale: 0.86 },
              ],
            ]
          : [[], [center], [center, center], [center, center, center]];
      const fallbackExtras: TableExtras = { dirty: { x: 0, z: 0, scale: STACKED }, tip: { x: 0, z: 0 } };
      dirtyExtras = isSeat
        ? {
            1: layoutTableExtras(this.level, this.map, station, 1),
            2: layoutTableExtras(this.level, this.map, station, 2),
            3: layoutTableExtras(this.level, this.map, station, 3),
          }
        : { 1: fallbackExtras, 2: fallbackExtras, 3: fallbackExtras };
    }
    const maxDishSlots = wholeTable ? 4 : 3;
    const spot: Spot = {
      station,
      group,
      item: slot(),
      cook: slot(),
      clean: slot(),
      dirty: slot(),
      extra: slot(),
      dishes: Array.from({ length: maxDishSlots }, () => slot()),
      dishFood: Array.from({ length: maxDishSlots }, () => slot()),
      dishLayouts,
      dirtyExtras,
    };
    const top = topHeight(station);
    spot.item.mesh.position.y = top;
    spot.cook.mesh.position.set(
      0,
      station.item === 'boil' ? 0.8 : station.item === 'pour' ? 0.545 : 0.6,
      station.item === 'pour' ? 0.14 : 0,
    );
    const sink = station.kind === 'sink';
    const rackTop = top; // 原盤子位沒有盤架，盤子直接放檯面高度
    spot.clean.mesh.position.set(sink ? 0.2 : 0, sink ? 0.6 : rackTop, sink ? -0.12 : 0);
    spot.dirty.mesh.position.set(sink ? -0.1 : 0, sink ? 0.46 : rackTop, sink ? 0.08 : 0);
    spot.extra.mesh.position.y = top;
    const single = dishLayouts[1]![0] ?? center;
    if (!sink) {
      spot.dirty.mesh.position.x = single.x;
      spot.dirty.mesh.position.z = single.z;
    }
    return spot;
  }

  /** 店面是分區建模的：另一區大部分沒畫出來（點擊要知道，見 shownRect） */
  get zoned(): boolean {
    return this.zoneGroups.length > 1;
  }

  /** 雙畫面店面：只顯示鏡頭看著的那一區 */
  showZone(index: number): void {
    this.activeZone = index;
    if (this.zoneGroups.length <= 1) return;
    this.zoneGroups.forEach((g, i) => {
      g.visible = i === index;
    });
  }

  /** 畫面變高變矮時，後牆露出多少跟著變；下半區不畫後牆 */
  fit(height: number, rect: ScreenRect = wholeMap(this.map)): void {
    // 新店面是一整間：四面牆固定高度，不沉下去
    if (this.theme || !this.wall) return;
    if (rect[1] > 0) {
      this.wall.visible = false;
      return;
    }
    const shown = wallFor(height, rect[3], standsIn(this.level, rect));
    this.wall.visible = shown > 0;
    this.wall.position.y = shown - WALL_TALL;
  }

  /** 有客人進門時打開門片並閃一下門框 */
  openDoor(): void {
    this.doorOpen = 1;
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
    const chef = new Chef(this.stage, this.kit, look, PEOPLE);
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
      held: new Slot(this.shelf, this.stage, chef.hand, this.paint),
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

    this.seat(f);
    this.drawHostQueue(f);
    for (const spot of this.spots) this.place(spot, f);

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

  /** 離開座位的客人在哪裡（訂單代號 → 格子座標） */
  get awayGuests(): ReadonlyMap<string, Walker> {
    return this.tracker.away;
  }

  /** 客人照伺服器路線從門走進來、坐好或站好、離開走同一扇門 */
  private seat(f: Frame): void {
    const { w, h } = this.map.grid;
    const here = new Set<string>();
    const taken = new Set<string>();
    const poses = nudgeGuestsFromChefs(this.tracker.update(f.entities, f.tick), f.chefs, this.map.grid);
    const leaving = new Set(poses.filter((p) => p.phase === 'leaving').map((p) => p.seed));
    for (const p of poses) {
      here.add(p.key);
      const old = this.guests.get(p.key);
      const guest = old?.guest ?? new Guest(this.shelf, this.stage, this.root, this.kit, this.theme);
      if (p.moving || p.away || p.key.startsWith('stu')) {
        if (this.map.entrance && Math.hypot(p.x - this.map.entrance.x, p.y - this.map.entrance.y) < 1.1) {
          this.doorOpen = Math.max(this.doorOpen, 0.85);
        }
        const at: Seat = { x: worldX(w, p.x), y: 0, z: worldZ(h, p.y), ry: p.yaw };
        this.guests.set(p.key, {
          guest,
          at,
          face: p.seed,
          stands: true,
          eating: false,
          moving: p.moving,
          plate: p.plate,
        });
        continue;
      }
      const id = placeId(p.at, p.stand);
      const place = this.places.get(id);
      if (!place) {
        here.delete(p.key);
        continue;
      }
      // 單子在前、等結帳的在後：站在同一處時，等結帳的往旁邊讓
      const at = taken.has(id) ? shifted(place) : place;
      taken.add(id);
      this.guests.set(p.key, {
        guest,
        at,
        face: p.seed,
        stands: isStand(at.id),
        eating: p.phase === 'eating',
        moving: false,
        plate: p.plate,
      });
    }
    for (const [key, { guest, at, face, stands, eating, moving, plate }] of this.guests) {
      const present = here.has(key);
      // 起身往外走的是另一個影子：座位上的這個馬上收，不然會看到兩個
      if (!present && leaving.has(face)) guest.slot.hide();
      guest.update(f.dt, this.time, at, present, face, stands, eating, moving);
      guest.carry(f.dt, at, present ? plate : undefined);
      if (present || guest.slot.shown) continue;
      guest.slot.mesh.removeFromParent();
      guest.plate.mesh.removeFromParent();
      this.guests.delete(key);
    }
  }

  private marks(f: Frame): void {
    this.tapLeft = Math.max(0, this.tapLeft - f.dt * 2.2);
    this.tapMark.visible = this.tapLeft > 0;
    this.tapMark.scale.setScalar(1.35 - this.tapLeft * 0.6);
    if (this.doorOpen > 0) this.doorOpen = Math.max(0, this.doorOpen - f.dt * 1.4);
    if (this.doorLeaf) this.doorLeaf.rotation.y = Math.sin(this.doorOpen * Math.PI * 0.5) * 1.25;
    for (const { pivot, open } of this.leaves)
      pivot.rotation.y = Math.sin(this.doorOpen * Math.PI * 0.5) * open;
    if (this.doorView) this.doorView.visible = this.doorOpen > 0.01;
    if (this.doorGlow) {
      this.doorGlow.visible = this.doorOpen > 0.05;
      if (this.doorGlow.visible && !this.theme)
        this.doorGlow.scale.setScalar(1 + Math.sin(this.time * 16) * 0.06);
    }
    const goal = (f.entities.get(`c${f.me}`) as ChefWire | undefined)?.g;
    const spot = goal ? this.spots.find((s) => s.station.id === goal) : undefined;
    this.aimMark.visible = spot !== undefined;
    if (spot) {
      const at = spot.group.position;
      this.aimMark.position.set(at.x, topHeight(spot.station) + 0.03 + Math.sin(this.time * 7) * 0.012, at.z);
    }
  }

  /** 候位區地墊上站著等待帶位的客組：1 人 1 位、2 人 2 位、4/6 人緊湊 3 位 */
  private drawHostQueue(f: Frame): void {
    const groups = hostGroupsOf(f.entities, this.level, f.tick, this.map, f.chefs);
    const alive = new Set<string>();
    const { w, h } = this.map.grid;
    for (const g of groups) {
      const key = `h${g.gid}`;
      alive.add(key);
      const layout = waitingOffsets(g.sz);
      const count = layout.length;
      let party = this.hostGuests.get(key);
      if (!party) {
        party = { figures: [], following: false, back: [] };
        this.hostGuests.set(key, party);
      }
      const [hx, hy] = this.level.seating!.host![g.slot]!;
      const stopped = party.following && !g.spots;
      party.following = g.spots !== undefined;
      for (let idx = 0; idx < count; idx++) {
        const [ox, oz] = layout[idx]!;
        const home: readonly [number, number] = [worldX(w, hx) + ox, worldZ(h, hy) + oz];
        // 還沒輪到跟上的人留在原地；跟上過的不會自己跳回候位格
        const spot = g.spots?.[idx];
        const target: readonly [number, number] = spot ? [worldX(w, spot.x), worldZ(h, spot.y)] : home;
        let figure = party.figures[idx];
        if (!figure) {
          const guest = new Guest(this.shelf, this.stage, this.root, this.kit, this.theme);
          figure = { guest, x: target[0], z: target[1] };
          party.figures[idx] = figure;
          // 剛到的客人從門外走進來；早就在等的（重新整理、換畫面）直接站定
          const route = arrivalRoute(this.map, g, f.tick, [hx, hy], idx);
          if (route) {
            [figure.x, figure.z] = route.from;
            party.back[idx] = [...route.via, home];
          }
        }
        if (stopped) party.back[idx] = this.wayBack(figure, hx, hy);
        if (!g.spots) figure.out = false;
        if (spot) {
          figure.out = true;
          party.back[idx] = [];
        }
        const route = party.back[idx] ?? [];
        while (route.length > 0 && Math.hypot(route[0]![0] - figure.x, route[0]![1] - figure.z) < 0.08) {
          route.shift();
        }
        const [tx, tz] = route[0] ?? (!spot && figure.out ? [figure.x, figure.z] : target);
        const [dx, dz] = [tx - figure.x, tz - figure.z];
        const far = Math.hypot(dx, dz);
        const speed = route.length > 0 && !spot ? ARRIVE_SPEED : FOLLOW_SPEED;
        const step = far > SNAP ? far : Math.min(far, speed * f.dt);
        const e = this.map.entrance;
        if (e && route.length > 0 && Math.hypot(figure.x - worldX(w, e.x), figure.z - worldZ(h, e.y)) < 0.9) {
          this.doorOpen = Math.max(this.doorOpen, 0.85);
        }
        if (far > 1e-4) {
          figure.x += (dx / far) * step;
          figure.z += (dz / far) * step;
        }
        const moving = far > 0.03;
        const ry = moving ? Math.atan2(dx, dz) : -Math.PI / 2;
        const at: Seat = { x: figure.x, y: 0, z: figure.z, ry };
        const { guest } = figure;
        guest.update(f.dt, this.time, at, true, g.gid * 17 + idx + 1, true, false, moving);
        guest.slot.mesh.scale.multiplyScalar(
          count >= 5 ? 0.72 : count >= 3 ? 0.78 : count === 2 ? 0.88 : 0.96,
        );
        guest.carry(f.dt, at, undefined);
      }
    }
    for (const [key, party] of this.hostGuests) {
      if (alive.has(key)) continue;
      for (const { guest } of party.figures) {
        guest.slot.mesh.removeFromParent();
        guest.plate.mesh.removeFromParent();
      }
      this.hostGuests.delete(key);
    }
  }

  /** 從現在站的地方沿外場地板走回候位格 */
  private wayBack(from: HostFigure, hx: number, hy: number): (readonly [number, number])[] {
    const { grid } = this.map;
    const [w, h] = [grid.w, grid.h];
    const cx = Math.round(from.x / TILE + (w - 1) / 2);
    const cy = Math.round(from.z / TILE + (h - 1) / 2);
    const path = diningPath(this.map, [cellOf(grid, cx, cy)], new Set([cellOf(grid, hx, hy)]));
    return path?.map(([x, y]) => [worldX(w, x), worldZ(h, y)] as const) ?? [];
  }

  private hold(slot: Slot, item: Item | undefined): void {
    if (item) {
      const ware = this.wareOfItem(item);
      slot.show(this.keyOf(item, ware), () => itemShape(this.kit, ware, item));
    } else slot.hide();
  }
  private wareOfItem(item: Item): Ware {
    return item.t === 'plate' &&
      (item.k === 'bowl' || (item.d !== undefined && item.db === item.d && item.d > 0))
      ? 'bowl'
      : this.ware;
  }
  private keyOf(item: Item, ware: Ware = this.wareOfItem(item)): string {
    if (item.t === 'food') return item.p;
    if (item.t === 'bundle') return `bundle:${item.r.join(',')}`;
    return `${ware}${item.d ?? ''}:${item.db ?? 0}:${item.c.join('/')}:${item.n ?? ''}`;
  }

  private place(spot: Spot, f: Frame): void {
    const { station: s } = spot;
    const isTable = s.kind === 'chair' || s.kind === 'table';
    const wire = (f.entities.get(s.id) ?? {}) as StationWire;

    this.hold(spot.item, wire.i);
    spot.item.size = kitchenItemScale(s, this.ware, wire.i);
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
    const cleanBowls = wire.nb ?? 0;
    const cleanWare: Ware =
      s.kind === 'bowls' || (s.kind === 'sink' && clean === 0 && cleanBowls > 0) ? 'bowl' : this.ware;
    const cleanCount = s.kind === 'sink' && clean === 0 ? cleanBowls : clean;
    if (cleanCount > 0 && (s.kind === 'plates' || s.kind === 'bowls' || s.kind === 'sink')) {
      const n = Math.min(cleanCount, 5);
      spot.clean.show(`${cleanWare}:stack${n}`, () => stackShape(this.kit, cleanWare, n));
      spot.clean.size = kitchenPlateScale(s, cleanWare, false, this.theme);
    } else spot.clean.hide();
    const dirty = wire.d ?? 0;
    const dirtyWare: Ware = dirty > 0 && wire.db === dirty ? 'bowl' : this.ware;
    const hasTip = Boolean(wire.tip && !wire.eat);
    const single = spot.dishLayouts[1]![0] ?? { x: 0, z: 0, scale: 0.95 };
    const ex = spot.dirtyExtras[Math.min(3, Math.max(1, dirty)) as 1 | 2 | 3];
    const dirtyAt = isTable
      ? hasTip
        ? ex.dirty
        : { x: single.x, z: single.z, scale: ex.dirty.scale }
      : null;
    const tipAt = isTable ? (dirty > 0 ? ex.tip : { x: single.x, z: single.z }) : { x: 0, z: 0 };
    if (dirty > 0) {
      const n = Math.min(dirty, 4);
      spot.dirty.show(`${dirtyWare}:dirty${n}`, () => dirtyShape(this.kit, dirtyWare, n));
      if (dirtyAt) {
        spot.dirty.size = dirtyAt.scale;
        spot.dirty.mesh.position.x = dirtyAt.x;
        spot.dirty.mesh.position.z = dirtyAt.z;
      } else {
        spot.dirty.size = kitchenPlateScale(s, dirtyWare, true, this.theme);
      }
    } else spot.dirty.hide();

    if (wire.fire) {
      spot.extra.show('fire', fire);
      spot.extra.mesh.scale.set(1, 1, 1);
      spot.extra.size = 1 + Math.sin(this.time * 17) * 0.12;
    } else if (wire.off) spot.extra.show(`cover${s.kind}`, () => put(cover(s), { y: -topHeight(s) }));
    else if (hasTip) spot.extra.show('tip', coins);
    else spot.extra.hide();
    const tip = wire.tip !== undefined && !wire.off && !wire.fire;
    spot.extra.mesh.position.x = tip ? tipAt.x : 0;
    spot.extra.mesh.position.z = tip ? tipAt.z : 0;

    if (s.kind === 'prep' || s.kind === 'stall') {
      const bellWire = f.entities.get('b') as unknown as BellWire | undefined;
      const list =
        s.kind === 'prep'
          ? (bellWire?.prep ?? [])
          : this.level.bell
            ? (() => {
                const idx = this.level.bell.stall.findIndex(([sx, sy]) => sx === s.x && sy === s.y);
                const all = bellWire?.stall ?? [];
                return idx === 0 ? all.slice(0, 3) : idx === 1 ? all.slice(3, 6) : all.slice(0, 3);
              })()
            : [];
      const shown = list.slice(0, 3);
      const layout = spot.dishLayouts[Math.min(spot.dishes.length, shown.length)]!;
      spot.dishes.forEach((slot, i) => {
        const foodSlot = spot.dishFood[i]!;
        const id = shown[i];
        if (!id) {
          slot.hide();
          foodSlot.hide();
          return;
        }
        const pos = layout[i] ?? single;
        const r = recipeOf(id);
        slot.show(`bell:${id}`, () => dishShape(this.kit, r.container, r.parts));
        slot.mesh.position.set(pos.x, topHeight(s) + 0.055, pos.z);
        slot.size = pos.scale * 1.15;
        foodSlot.hide();
      });
    } else if (s.kind === 'buffet') {
      const buf = wire.buf;
      if (buf && buf.stock > 0) {
        const r = recipeOf(buf.dish);
        spot.dishes[0]!.show(`dish:${buf.dish}`, () => dishShape(this.kit, r.container, r.parts));
        spot.dishes[0]!.mesh.position.set(0, topHeight(s), 0);
        spot.dishes[0]!.size = 0.95;
      } else {
        spot.dishes[0]!.hide();
      }
      spot.dishes[1]!.hide();
      spot.dishes[2]!.hide();
      for (const foodSlot of spot.dishFood) foodSlot.hide();
    } else {
      const on =
        this.level.service === 'buffet' && isTable
          ? buffetTableDishes(s.id, wire.on, f.entities)
          : (wire.on ?? []);
      const foodScale = eatFoodScale(wire.eat, f.tick);
      // 自助餐一位客人只拿一個盤子：所有非飲料的菜合在同一盤，避免疊成好幾盤
      type Entry =
        | { kind: 'buffet-plate'; key: string; parts: readonly string[] }
        | {
            kind: 'dish';
            id: string;
            container: ReturnType<typeof recipeOf>['container'];
            parts: readonly string[];
          };
      const entries: Entry[] = [];
      if (this.level.service === 'buffet') {
        const plated = on.filter((id) => recipeOf(id).container !== null);
        if (plated.length > 0) {
          const key = [...plated].sort().join('+');
          entries.push({
            kind: 'buffet-plate',
            key,
            parts: plated.flatMap((id) => recipeOf(id).parts),
          });
        }
        for (const id of on) {
          const r = recipeOf(id);
          if (r.container === null) entries.push({ kind: 'dish', id, container: null, parts: r.parts });
        }
      } else {
        for (const id of on) {
          const r = recipeOf(id);
          entries.push({ kind: 'dish', id, container: r.container, parts: r.parts });
        }
      }
      const layout = spot.dishLayouts[Math.min(spot.dishes.length, entries.length)]!;
      spot.dishes.forEach((slot, i) => {
        const foodSlot = spot.dishFood[i]!;
        const entry = entries[i];
        if (!entry) {
          slot.hide();
          foodSlot.hide();
          return;
        }
        const pos = layout[i] ?? single;
        const dishSize = pos.scale;
        if (entry.kind === 'buffet-plate') {
          slot.show(`dish-base:buffet`, () => dishBaseShape(this.kit, 'plate', entry.parts));
          slot.mesh.position.set(pos.x, topHeight(s), pos.z);
          slot.size = dishSize;
          if (foodScale > 0) {
            foodSlot.show(`dish-food:buffet:${entry.key}`, () =>
              dishFoodShape(this.kit, 'plate', entry.parts),
            );
            foodSlot.mesh.position.set(pos.x, topHeight(s) + 0.018 * dishSize * (1 - foodScale), pos.z);
            foodSlot.size = dishSize * foodScale;
          } else {
            foodSlot.hide();
          }
        } else if (entry.container !== null) {
          slot.show(`dish-base:${entry.id}`, () => dishBaseShape(this.kit, entry.container, entry.parts));
          slot.mesh.position.set(pos.x, topHeight(s), pos.z);
          slot.size = dishSize;
          if (foodScale > 0) {
            foodSlot.show(`dish-food:${entry.id}`, () =>
              dishFoodShape(this.kit, entry.container, entry.parts),
            );
            foodSlot.mesh.position.set(pos.x, topHeight(s) + 0.018 * dishSize * (1 - foodScale), pos.z);
            foodSlot.size = dishSize * foodScale;
          } else {
            foodSlot.hide();
          }
        } else {
          slot.hide();
          if (foodScale > 0) {
            foodSlot.show(`dish:${entry.id}`, () => dishShape(this.kit, null, entry.parts));
            foodSlot.mesh.position.set(pos.x, topHeight(s), pos.z);
            foodSlot.size = dishSize * foodScale;
          } else {
            foodSlot.hide();
          }
        }
      });
    }

    for (const slot of [
      spot.item,
      spot.cook,
      spot.clean,
      spot.dirty,
      spot.extra,
      ...spot.dishes,
      ...spot.dishFood,
    ]) {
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
    for (const c of this.doorLeaf?.children ?? []) {
      if ('geometry' in c) (c as Mesh).geometry.dispose();
    }
    this.doorGlow?.geometry.dispose();
    for (const { figures } of this.hostGuests.values()) {
      for (const { guest } of figures) {
        guest.slot.mesh.removeFromParent();
        guest.plate.mesh.removeFromParent();
      }
    }
    this.hostGuests.clear();
    for (const m of this.extra) m.geometry.dispose();
  }
}

/** 首頁和大廳的小舞台：一塊圓地毯 */
export const podium = (hex: string, edge: string): Shape =>
  fuse(
    put(disc(1.9, 0.08, edge, 0.03, 1.9, 48), { y: -0.09 }),
    put(disc(1.78, 0.02, hex, 0.008, 1.78, 48), { y: -0.02 }),
  );
