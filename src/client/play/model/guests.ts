import { TICK_HZ } from '../../../shared/config.ts';
import type { Json } from '../../../shared/entities.ts';
import { cellOf, cellX, cellY, type Grid, walkable } from '../../../shared/grid.ts';
import {
  diningPath,
  GUEST_WALK_SPEED,
  guestPathFromCellToChair,
  guestPathToChair,
  guestPathToStand,
  guestWalkTicksForDistance,
  type Point2,
  pathDistance,
  studentPathToSlot,
} from '../../../shared/levels/guest-path.ts';
import type { LevelDef, LevelMap, Station } from '../../../shared/levels/types.ts';
import type {
  BellWire,
  CallWire,
  GuestWalkWire,
  OrderWire,
  Part,
  PendingCallWire,
  SeatedGroupWire,
  StationWire,
} from '../../../shared/sim/types.ts';
import { guestPoseOnPath } from './path-pose.ts';
import { TILE, worldX, worldZ } from './view.ts';
import { plateParts, type Walker, Walkers } from './walkers.ts';

export { guestPoseOnPath } from './path-pose.ts';

/**
 * 客人位置與方向的客戶端追蹤模型（ENTRANCE.md §1–§3）。
 * 只讀取伺服器的 w、o、p、n、s 實體與目前 tick，絕不自己猜入座時間或耐心。
 */

export type GuestPhase = 'entering' | 'seated' | 'fetching' | 'eating' | 'leaving' | 'turning-back';

export interface GuestPose {
  /** 追蹤鍵：in-flight 或 seated 用 g<seed>，離開／轉身用退出唯一鍵 */
  key: string;
  /** 外觀雜湊種子（同一位客人從進門到離開保持一致） */
  seed: number;
  x: number;
  y: number;
  /** 面朝方向（弧度，與 Chef / PlayView 同慣例：atan2(dx, dy)） */
  yaw: number;
  phase: GuestPhase;
  moving: boolean;
  /** 桌邊座位 station.id */
  at?: string;
  /** 櫃檯站位索引 */
  stand?: number;
  /** 自己夾菜：離開座位了（走去餐檯、在前面等、端盤子走回來） */
  away?: true;
  /** 手上盤子裡看得到的菜；空陣列是空盤，沒有盤子就沒有這一欄 */
  plate?: readonly Part[];
}

const EPS = 1e-6;
/**
 * 開工時就在的客人從門口走到位子要幾個 tick：照路線距離、客人速度 4 格/秒，
 * 跟其他進門客人一樣（問題 61，舊版固定 2 秒、長路衝刺）。只是畫面，訂單從第 0 個 tick 就算。
 */
export const openingWalkTicks = (path: readonly Point2[]): number =>
  guestWalkTicksForDistance(pathDistance(path));
const openingTicksCache = new Map<string, number>();
/** 開場客人走到這個座位／站位要幾個 tick（照路線距離，快取起來每幀都能問） */
export function openingGuestWalkTicks(
  level: LevelDef,
  map: LevelMap,
  at: string | undefined,
  stand: number | undefined,
): number {
  const key = `${level.id}:${at ?? ''}:${stand ?? ''}`;
  let ticks = openingTicksCache.get(key);
  if (ticks === undefined) {
    const chair = at ? map.byId.get(at) : undefined;
    const path = chair
      ? guestPathToChair(map, chair)
      : stand !== undefined && level.lane && level.stand?.[stand]
        ? guestPathToStand(level.lane, level.stand[stand]!, level.standFrom?.[stand])
        : [];
    ticks = path.length >= 2 ? openingWalkTicks(path) : 0;
    openingTicksCache.set(key, ticks);
  }
  return ticks;
}
/** 這張單的客人開工時就在，現在還在走進來（walkTicks 是他那條路線要走多久） */
export const walkingIn = (order: Pick<OrderWire, 'b'>, tick: number, walkTicks: number): boolean =>
  order.b === 0 && tick < walkTicks;
/** 超過這個 tick 跳躍（3 秒）視為重連或時間回捲：清空進行中的離開動畫、直接對齊快照 */
const RECONNECT_JUMP_TICKS = 60;
const NUDGE_NEAR = 0.45;
const NUDGE_DIST = 0.28;
const NUDGE_DIRS: readonly (readonly [number, number])[] = [
  [1, 0],
  [-1, 0],
  [0, 1],
  [0, -1],
];

/**
 * 把走到一半的客人從當下位置沿已經走過的路徑點原路反轉回門口（path[0]）。
 * 用於隊友斷線等狀況取消在途客人時，讓客人轉身走出去而非憑空消失。
 */
export function reversePartialPath(
  path: readonly Point2[],
  k0: number,
  k1: number,
  tick: number,
): readonly Point2[] {
  if (path.length <= 1) return [...path];
  const total = pathDistance(path);
  const progress = Math.min(1, Math.max(0, (tick - k0) / Math.max(1, k1 - k0)));
  if (progress <= EPS || total <= EPS) return [path[0]!];
  if (progress >= 1 - EPS) return [...path].reverse();

  const target = progress * total;
  let acc = 0;
  for (let i = 1; i < path.length; i++) {
    const a = path[i - 1]!;
    const b = path[i]!;
    const len = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (acc + len >= target - EPS || i === path.length - 1) {
      const r = len > EPS ? Math.min(1, Math.max(0, (target - acc) / len)) : 0;
      const cur: Point2 = [a[0] + (b[0] - a[0]) * r, a[1] + (b[1] - a[1]) * r];
      const out: Point2[] = [cur];
      for (let j = i - 1; j >= 0; j--) {
        const pt = path[j]!;
        const prev = out[out.length - 1]!;
        if (Math.hypot(pt[0] - prev[0], pt[1] - prev[1]) > EPS) out.push(pt);
      }
      return out;
    }
    acc += len;
  }
  return [...path].reverse();
}

/** 椅子上坐定時面朝對應的桌子 */
export function seatFacingYaw(map: LevelMap, chair: Station): number {
  if (chair.tableCell !== undefined) {
    const tx = cellX(map.grid, chair.tableCell);
    const ty = cellY(map.grid, chair.tableCell);
    if (tx !== chair.x || ty !== chair.y) return Math.atan2(tx - chair.x, ty - chair.y);
  }
  const cx = (map.grid.w - 1) / 2;
  const cy = (map.grid.h - 1) / 2;
  return Math.atan2(cx - chair.x, cy - chair.y);
}

/** 櫃檯站位面朝最近的出餐口 */
export function standFacingYaw(map: LevelMap, point: Point2): number {
  let best: Station | null = null;
  let bestDist = Number.POSITIVE_INFINITY;
  for (const s of map.stations) {
    if (s.kind !== 'serve') continue;
    const d = Math.hypot(s.x - point[0], s.y - point[1]);
    if (d < bestDist) {
      bestDist = d;
      best = s;
    }
  }
  const tx = best ? best.x : (map.grid.w - 1) / 2;
  const ty = best ? best.y : (map.grid.h - 1) / 2;
  return Math.atan2(tx - point[0], ty - point[1]);
}

/**
 * 外帶排隊的朝向（問題 86）：站在鏡頭這一側的客人如果面向窗口，只看得到後腦勺，
 * 改成轉 45 度朝隊伍前面，看得到臉。其他位置照舊面向窗口。
 */
export function queueYaw(map: LevelMap, point: Point2): number {
  const dist = (s: Station) => Math.hypot(s.x - point[0], s.y - point[1]);
  const window = map.stations.filter((s) => s.kind === 'serve').sort((a, b) => dist(a) - dist(b))[0];
  if (!window || window.y > point[1] - 0.5) return standFacingYaw(map, point);
  return (window.x > point[0] + 0.25 ? 1 : -1) * 0.25 * Math.PI;
}

interface ActiveWalk {
  id: number;
  at?: string;
  stand?: number;
  k0: number;
  k1: number;
  path: readonly Point2[];
  /** 走到一半排隊往前補：從當時的位置改走去新站位 */
  turned?: true;
}

interface TableOccupant {
  seed: number;
  path: readonly Point2[];
  x: number;
  y: number;
  faceYaw: number;
  at: string;
  /** 不在座位上時的位置：生氣走人要從這裡走 */
  away?: Point2;
}

interface CounterOccupant {
  id: number;
  seed: number;
  stand: number;
  path: readonly Point2[];
  x: number;
  y: number;
  faceYaw: number;
}

interface ExitWalk {
  key: string;
  seed: number;
  phase: 'leaving' | 'turning-back';
  path: readonly Point2[];
  k0: number;
  k1: number;
  at?: string;
  stand?: number;
}

/** 追蹤整場每位客人的進門、入座、吃飯／續點／等結帳、離開與半路取消折返 */
export class GuestTracker {
  private readonly chairPaths = new Map<string, readonly Point2[]>();
  private readonly standPaths = new Map<number, readonly Point2[]>();
  private readonly activeWalks = new Map<number, ActiveWalk>();
  private readonly tableOccupants = new Map<string, TableOccupant>();
  private readonly counterOccupants = new Map<number, CounterOccupant>();
  private readonly exits: ExitWalk[] = [];
  private prevTick: number | null = null;
  private exitSeq = 0;
  private readonly walkers = new Walkers();
  /** 這一刻離開座位的客人（訂單代號 → 位置）：泡泡跟著他 */
  away: ReadonlyMap<string, Walker> = new Map();

  constructor(
    private readonly level: LevelDef,
    private readonly map: LevelMap,
  ) {
    for (const st of map.stations) {
      if (st.kind === 'chair' || st.kind === 'table') {
        this.chairPaths.set(st.id, guestPathToChair(map, st));
      }
    }
    if (level.lane && level.stand) {
      for (let i = 0; i < level.stand.length; i++) {
        this.standPaths.set(i, guestPathToStand(level.lane, level.stand[i]!, level.standFrom?.[i]));
      }
    }
  }

  reset(): void {
    this.activeWalks.clear();
    this.tableOccupants.clear();
    this.counterOccupants.clear();
    this.exits.length = 0;
    this.prevTick = null;
    this.walkers.reset();
    this.away = new Map();
  }

  /** 人不在座位上就走人：從站的地方沿外場地板走到門口 */
  private exitFrom(from: Point2, chairPath: readonly Point2[]): readonly Point2[] {
    const { grid, entrance } = this.map;
    if (!entrance) return [...chairPath].reverse();
    const cell = cellOf(grid, Math.round(from[0]), Math.round(from[1]));
    const found = diningPath(this.map, [cell], new Set([entrance.cell]));
    return found ? [from, ...found] : [from, ...[...chairPath].reverse()];
  }

  private pathFor(at?: string, stand?: number, from?: number): readonly Point2[] {
    if (at) {
      if (from !== undefined) {
        const key = `${from}:${at}`;
        const cached = this.chairPaths.get(key);
        if (cached) return cached;
        const st = this.map.byId.get(at);
        if (st) {
          const p = guestPathFromCellToChair(this.map, from, st);
          this.chairPaths.set(key, p);
          return p;
        }
      }
      const cached = this.chairPaths.get(at);
      if (cached) return cached;
      const st = this.map.byId.get(at);
      if (st) {
        const p = guestPathToChair(this.map, st);
        this.chairPaths.set(at, p);
        return p;
      }
    }
    if (stand !== undefined) {
      const cached = this.standPaths.get(stand);
      if (cached) return cached;
      const pt = this.level.stand?.[stand];
      if (pt) return [pt];
    }
    return [];
  }

  /** 走到一半換了站位：從現在的位置照走路速度接著走，不跳到新站位的起點（問題 100） */
  private turnedWalk(w: GuestWalkWire): ActiveWalk | undefined {
    const before = this.activeWalks.get(w.id);
    const to = w.stand !== undefined ? this.level.stand?.[w.stand] : undefined;
    if (!before || !to || before.stand === undefined || this.prevTick === null) return undefined;
    if (before.stand === w.stand) return before.turned ? before : undefined;
    const now = guestPoseOnPath(before.path, before.k0, before.k1, this.prevTick);
    const path: readonly Point2[] = [[now.x, now.y], to];
    const k1 = this.prevTick + guestWalkTicksForDistance(pathDistance(path));
    return { id: w.id, stand: w.stand!, k0: this.prevTick, k1, path, turned: true };
  }

  /** 從站位那側離開：起點是另外指定的就走回街上，其餘照原路走回去 */
  private standExit(from: Point2, back: readonly Point2[]): readonly Point2[] {
    const street = this.level.standFrom && this.level.lane?.[0];
    return street ? [from, street] : back;
  }

  private faceFor(at?: string, stand?: number): number {
    if (at) {
      const st = this.map.byId.get(at);
      if (st) return seatFacingYaw(this.map, st);
    }
    if (stand !== undefined && this.level.stand?.[stand]) {
      const point = this.level.stand[stand]!;
      return this.level.window ? queueYaw(this.map, point) : standFacingYaw(this.map, point);
    }
    return 0;
  }

  private isSeatStation(id: string): boolean {
    const kind = this.map.byId.get(id)?.kind;
    return kind === 'chair' || kind === 'table';
  }

  private prevCounterIdAtStand(stand: number): number | undefined {
    for (const occ of this.counterOccupants.values()) {
      if (occ.stand === stand) return occ.id;
    }
    return undefined;
  }

  private pushExit(
    seed: number,
    phase: 'leaving' | 'turning-back',
    path: readonly Point2[],
    startTick: number,
    at?: string,
    stand?: number,
  ): void {
    const dist = pathDistance(path);
    if (path.length < 2 || dist <= EPS) return;
    const walkTicks = guestWalkTicksForDistance(dist);
    this.exits.push({
      key: `${phase === 'leaving' ? 'l' : 't'}${++this.exitSeq}`,
      seed,
      phase,
      path,
      k0: startTick,
      k1: startTick + walkTicks,
      ...(at !== undefined ? { at } : {}),
      ...(stand !== undefined ? { stand } : {}),
    });
  }

  update(entities: ReadonlyMap<string, Json>, tick: number): GuestPose[] {
    const jumped =
      this.prevTick !== null && (tick < this.prevTick || tick - this.prevTick > RECONNECT_JUMP_TICKS);
    if (jumped) {
      this.activeWalks.clear();
      this.tableOccupants.clear();
      this.counterOccupants.clear();
      this.exits.length = 0;
      this.walkers.reset();
    }
    this.away = this.walkers.update(this.map, entities, tick);

    const walksNow = new Map<number, ActiveWalk>();
    const tableOrders = new Map<
      string,
      { seed: number; explicit: boolean; coming: boolean; key: string; plate: readonly Part[] | undefined }
    >();
    const seatGuestSeeds = new Map<string, number>();
    const counterNow = new Map<number, { stand: number; coming: boolean; seed: number; explicit: boolean }>();
    const seatedOrderIds = new Set<number>();
    const eatingSeats = new Set<string>();
    const againSeats = new Set<string>();
    const seatedGroups: SeatedGroupWire[] = [];

    const call = entities.get('n') as unknown as CallWire | undefined;
    const pending = entities.get('p') as unknown as PendingCallWire | undefined;

    for (const [key, value] of entities) {
      const tag = key[0];
      if (tag === 'w') {
        const w = value as unknown as GuestWalkWire;
        walksNow.set(
          w.id,
          this.turnedWalk(w) ?? {
            id: w.id,
            ...(w.at !== undefined ? { at: w.at } : {}),
            ...(w.stand !== undefined ? { stand: w.stand } : {}),
            k0: w.k0,
            k1: w.k1,
            path: this.pathFor(w.at, w.stand, w.from),
          },
        );
      } else if (tag === 'o') {
        const id = Number(key.slice(1));
        seatedOrderIds.add(id);
        const o = value as unknown as OrderWire;
        const seed = o.guest ?? id;
        const explicit = o.guest !== undefined;
        const coming = o.b === 0;
        if (o.at && this.isSeatStation(o.at))
          tableOrders.set(o.at, { seed, explicit, coming, key, plate: plateParts(o) });
        else if (o.stand !== undefined) counterNow.set(id, { stand: o.stand, coming, seed, explicit });
      } else if (tag === 'q') {
        seatedGroups.push(value as unknown as SeatedGroupWire);
      } else if (tag === 's') {
        const wire = value as unknown as StationWire;
        if (wire.eat !== undefined && this.isSeatStation(key)) eatingSeats.add(key);
        if (wire.again === 1 && this.isSeatStation(key)) againSeats.add(key);
        if (
          (wire.eat !== undefined || wire.again === 1) &&
          wire.guest !== undefined &&
          this.isSeatStation(key)
        ) {
          seatGuestSeeds.set(key, wire.guest);
        }
      }
    }

    // 櫃檯客人拿到餐後、還沒開始點名結帳前的 2 秒（實體 p）
    if (pending) {
      counterNow.set(pending.id, {
        stand: pending.stand,
        coming: false,
        seed: pending.id,
        explicit: false,
      });
    }

    // 叫人中的櫃檯客人（n.stand !== undefined），絕對不在出餐口冒出假客人
    if (call && call.stand !== undefined) {
      const id = call.id ?? this.prevCounterIdAtStand(call.stand) ?? hashKey(`n:${call.stand}`);
      counterNow.set(id, {
        stand: call.stand,
        coming: false,
        seed: call.guest ?? id,
        explicit: call.guest !== undefined,
      });
    }

    // 整桌合點模式：q<gid> 內的非錨點座位在走完路後沒有 o<id>，用 q<gid> 保留所有同桌客人與原外觀種子
    const walkingChairs = new Set<string>();
    for (const w of walksNow.values()) if (w.at) walkingChairs.add(w.at);
    for (const sg of seatedGroups) {
      sg.chairs.forEach((cid, idx) => {
        if (!this.isSeatStation(cid) || walkingChairs.has(cid)) return;
        const seed = sg.ids[idx] ?? sg.gid * 100 + idx;
        seatedOrderIds.add(seed);
        if (!tableOrders.has(cid)) {
          tableOrders.set(cid, {
            seed,
            explicit: true,
            coming: false,
            key: `q${sg.gid}:${idx}`,
            plate: undefined,
          });
        }
      });
    }

    // 桌邊佔位集合：訂單、整桌入座、吃飯中、續點等待中（again === 1）、桌邊點名結帳
    const presentChairs = new Set<string>([...tableOrders.keys(), ...eatingSeats, ...againSeats]);
    if (call && call.stand === undefined && this.isSeatStation(call.at)) {
      presentChairs.add(call.at);
    }

    // 1. 走到一半被取消的客人（w<id> 消失且沒有出現在桌邊訂單或櫃檯佔位）
    if (!jumped && this.prevTick !== null) {
      for (const [id, prev] of this.activeWalks) {
        if (!walksNow.has(id) && !seatedOrderIds.has(id) && !counterNow.has(id)) {
          const rev = reversePartialPath(prev.path, prev.k0, prev.k1, this.prevTick);
          const path = prev.stand !== undefined ? this.standExit(rev[0]!, rev) : rev;
          this.pushExit(id, 'turning-back', path, tick, prev.at, prev.stand);
        }
      }
    }

    // 2. 桌邊離開判斷
    if (!jumped && this.prevTick !== null) {
      for (const [chairId, occ] of this.tableOccupants) {
        if (!presentChairs.has(chairId)) {
          const path = occ.away ? this.exitFrom(occ.away, occ.path) : [...occ.path].reverse();
          this.pushExit(occ.seed, 'leaving', path, tick, occ.at, undefined);
        }
      }
    }

    // 3. 櫃檯離開判斷（依客人 id 追蹤，共站時也不互相覆蓋）
    if (!jumped && this.prevTick !== null) {
      for (const [id, occ] of this.counterOccupants) {
        if (!counterNow.has(id)) {
          const path = this.standExit([occ.x, occ.y], [...occ.path].reverse());
          this.pushExit(occ.seed, 'leaving', path, tick, undefined, occ.stand);
        }
      }
    }

    const nextTableOccupants = new Map<string, TableOccupant>();
    const nextCounterOccupants = new Map<number, CounterOccupant>();
    const out: GuestPose[] = [];

    // 輸出桌邊客人
    for (const chairId of presentChairs) {
      const prev = this.tableOccupants.get(chairId);
      const orderInfo = tableOrders.get(chairId);
      const seatSeed = seatGuestSeeds.get(chairId);
      const path = prev?.path ?? this.pathFor(chairId, undefined);
      const end = path[path.length - 1];
      const x = end ? end[0] : (prev?.x ?? 0);
      const y = end ? end[1] : (prev?.y ?? 0);
      const faceYaw = prev?.faceYaw ?? this.faceFor(chairId, undefined);
      const callAtChair = call && call.stand === undefined && call.at === chairId ? call : undefined;
      const callId = callAtChair?.id;
      const explicitSeed = orderInfo?.explicit
        ? orderInfo.seed
        : callAtChair?.guest !== undefined
          ? callAtChair.guest
          : seatSeed;
      // 續點、吃飯、結帳沿用同一位客人的外觀種子；伺服器有帶 guest 時優先採用，讓中途重連者顏色一致
      const seed = explicitSeed ?? prev?.seed ?? orderInfo?.seed ?? callId ?? hashKey(chairId);

      const walker = orderInfo ? this.away.get(orderInfo.key) : undefined;
      const plate = orderInfo?.plate;
      nextTableOccupants.set(chairId, {
        seed,
        path,
        x,
        y,
        faceYaw,
        at: chairId,
        ...(walker ? { away: [walker.x, walker.y] as const } : {}),
      });

      if (walker) {
        out.push({
          key: `g${seed}`,
          seed,
          x: walker.x,
          y: walker.y,
          yaw: walker.yaw,
          phase: 'fetching',
          moving: walker.moving,
          at: chairId,
          away: true,
          ...(plate ? { plate } : {}),
        });
      } else if (orderInfo?.coming && path.length >= 2 && tick < openingWalkTicks(path)) {
        const pose = guestPoseOnPath(path, 0, openingWalkTicks(path), tick);
        out.push({
          key: `g${seed}`,
          seed,
          x: pose.x,
          y: pose.y,
          yaw: pose.yaw,
          phase: 'entering',
          moving: true,
          at: chairId,
        });
      } else {
        const phase: GuestPose['phase'] =
          orderInfo === undefined && eatingSeats.has(chairId) ? 'eating' : 'seated';
        out.push({
          key: `g${seed}`,
          seed,
          x,
          y,
          yaw: faceYaw,
          phase,
          moving: false,
          at: chairId,
          ...(plate ? { plate } : {}),
        });
      }
    }

    // 輸出櫃檯客人
    for (const [id, info] of counterNow) {
      const prev = this.counterOccupants.get(id);
      const path = prev?.stand === info.stand ? prev.path : this.pathFor(undefined, info.stand);
      const end = path[path.length - 1];
      let x = end ? end[0] : (prev?.x ?? 0);
      let y = end ? end[1] : (prev?.y ?? 0);
      const faceYaw = prev?.stand === info.stand ? prev.faceYaw : this.faceFor(undefined, info.stand);
      let yaw = faceYaw;
      const seed = info.explicit ? info.seed : (prev?.seed ?? info.seed);
      // 排隊往前補：用走的移到新位置（問題 86）
      let shuffling = false;
      const walk = this.activeWalks.get(id);
      const last =
        prev ??
        (walk?.turned && this.prevTick !== null
          ? guestPoseOnPath(walk.path, walk.k0, walk.k1, this.prevTick)
          : undefined);
      if (last && !info.coming && this.prevTick !== null) {
        const gap = Math.hypot(x - last.x, y - last.y);
        const step = (Math.max(0, tick - this.prevTick) / TICK_HZ) * GUEST_WALK_SPEED;
        if (gap > step + EPS) {
          shuffling = true;
          yaw = Math.atan2(x - last.x, y - last.y);
          x = last.x + ((x - last.x) * step) / gap;
          y = last.y + ((y - last.y) * step) / gap;
        }
      }

      nextCounterOccupants.set(id, {
        id,
        seed,
        stand: info.stand,
        path,
        x,
        y,
        faceYaw,
      });

      if (info.coming && path.length >= 2 && tick < openingWalkTicks(path)) {
        const pose = guestPoseOnPath(path, 0, openingWalkTicks(path), tick);
        out.push({
          key: `g${seed}`,
          seed,
          x: pose.x,
          y: pose.y,
          yaw: pose.yaw,
          phase: 'entering',
          moving: true,
          stand: info.stand,
        });
      } else {
        out.push({
          key: `g${seed}`,
          seed,
          x,
          y,
          yaw,
          phase: 'seated',
          moving: shuffling,
          stand: info.stand,
        });
      }
    }

    // 4. 正在走進門的客人（w<id>）
    for (const w of walksNow.values()) {
      const pose = guestPoseOnPath(w.path, w.k0, w.k1, tick);
      out.push({
        key: `g${w.id}`,
        seed: w.id,
        x: pose.x,
        y: pose.y,
        yaw: pose.yaw,
        phase: 'entering',
        moving: true,
        ...(w.at !== undefined ? { at: w.at } : {}),
        ...(w.stand !== undefined ? { stand: w.stand } : {}),
      });
    }

    // 5. 離開與折返走出去的客人
    for (let i = this.exits.length - 1; i >= 0; i--) {
      const ex = this.exits[i]!;
      if (tick >= ex.k1) {
        this.exits.splice(i, 1);
        continue;
      }
      const pose = guestPoseOnPath(ex.path, ex.k0, ex.k1, tick);
      out.push({
        key: ex.key,
        seed: ex.seed,
        x: pose.x,
        y: pose.y,
        yaw: pose.yaw,
        phase: ex.phase,
        moving: true,
        ...(ex.at !== undefined ? { at: ex.at } : {}),
        ...(ex.stand !== undefined ? { stand: ex.stand } : {}),
      });
    }

    // 6. 校門口學生（2-5）：從 bell.gate 走進排隊格，面朝攤位等待自取
    const bellWire = entities.get('b') as unknown as BellWire | undefined;
    if (bellWire && this.level.bell) {
      for (const s of bellWire.students) {
        const qxy = this.level.bell.queue[s.slot] ?? this.level.bell.queue[0]!;
        const path = studentPathToSlot(this.map, this.level.bell.gate, qxy);
        const seed = 7000 + s.id;
        if (tick < s.k1) {
          const pose = guestPoseOnPath(path, s.k0, s.k1, tick);
          out.push({
            key: `stu${s.id}`,
            seed,
            x: pose.x,
            y: pose.y,
            yaw: pose.yaw,
            phase: 'entering',
            moving: true,
          });
        } else {
          out.push({
            key: `stu${s.id}`,
            seed,
            x: qxy[0],
            y: qxy[1],
            yaw: -Math.PI / 2,
            phase: 'seated',
            moving: false,
          });
        }
      }
    }

    this.activeWalks.clear();
    for (const [id, w] of walksNow) this.activeWalks.set(id, w);
    this.tableOccupants.clear();
    for (const [k, o] of nextTableOccupants) this.tableOccupants.set(k, o);
    this.counterOccupants.clear();
    for (const [id, o] of nextCounterOccupants) this.counterOccupants.set(id, o);
    this.prevTick = tick;

    return out;
  }
}

/** 走路中的客人靠廚師太近時，畫面上輕微往旁邊讓一點（不改規則位置） */
export function nudgeGuestsFromChefs(
  guests: readonly GuestPose[],
  chefs: readonly { x: number; y: number }[],
  grid: Grid,
): GuestPose[] {
  if (chefs.length === 0) return [...guests];
  return guests.map((g) => {
    if (!g.moving && !g.away) return g;
    const hit = chefs.find((c) => Math.hypot(c.x - g.x, c.y - g.y) < NUDGE_NEAR);
    if (!hit) return g;
    for (const [dx, dy] of NUDGE_DIRS) {
      const nx = g.x + dx * NUDGE_DIST;
      const ny = g.y + dy * NUDGE_DIST;
      if (Math.hypot(hit.x - nx, hit.y - ny) < NUDGE_NEAR) continue;
      if (walkable(grid, Math.round(nx), Math.round(ny))) return { ...g, x: nx, y: ny };
    }
    // 站位在牆外（櫃檯關卡）：直接往遠離廚師的方向微讓
    const dist = Math.hypot(g.x - hit.x, g.y - hit.y);
    const ux = dist > EPS ? (g.x - hit.x) / dist : 1;
    const uy = dist > EPS ? (g.y - hit.y) / dist : 0;
    return { ...g, x: g.x + ux * NUDGE_DIST, y: g.y + uy * NUDGE_DIST };
  });
}

function hashKey(s: string): number {
  let h = 7;
  for (const c of s) h = (h * 31 + c.charCodeAt(0)) % 2147483647;
  return h || 1;
}

/** 帶位客人剛到的判定：進隊伍不久才走進來，重新整理網頁時已經在等的人不重走 */
export const JUST_ARRIVED_TICKS = TICK_HZ * 3;

/**
 * 剛到的候位客人要走的路（世界座標）：第 idx 位從門外晚一點的位置出發，
 * 經過門口、沿地板走到自己的等候格前一格。早就在等、已經被帶走、
 * 沒有門或走不到的回 null（直接站定）。
 */
export function arrivalRoute(
  map: LevelMap,
  group: { b: number; spots?: unknown },
  tick: number,
  host: readonly [number, number],
  idx: number,
): { from: readonly [number, number]; via: (readonly [number, number])[] } | null {
  const { entrance, grid } = map;
  if (!entrance || group.spots || tick - group.b >= JUST_ARRIVED_TICKS) return null;
  const { w, h } = grid;
  const path = diningPath(map, [entrance.cell], new Set([cellOf(grid, host[0], host[1])]));
  if (!path) return null;
  const door: readonly [number, number] = [worldX(w, entrance.x), worldZ(h, entrance.y)];
  const [ox, oz] = [
    entrance.x === 0 ? -1 : entrance.x === w - 1 ? 1 : 0,
    entrance.y === 0 ? -1 : entrance.y === h - 1 ? 1 : 0,
  ];
  // 靠鏡頭那扇門開在格子前緣，起點要退到前緣外面
  const back = TILE * ((oz > 0 ? 1.15 : 0.7) + idx * 0.6);
  return {
    from: [door[0] + ox * back, door[1] + oz * back],
    via: [door, ...path.slice(1, -1).map(([x, y]) => [worldX(w, x), worldZ(h, y)] as const)],
  };
}
