import { NET, Q, TICK_HZ, TICK_MS } from '../config.ts';
import type { Entities, Json } from '../entities.ts';
import { cellOf, cellX, cellY, FACING_DX, FACING_DY, inGrid, standCells } from '../grid.ts';
import {
  diningBeside,
  farthestFreeStand,
  GUEST_WALK_PATIENCE_TICKS,
  guestPathBetweenCells,
  guestPathFromCellToChair,
  guestPathToChair,
  guestPathToStand,
  guestWalkTicksForDistance,
  pathDistance,
  pickBuffetSpot,
  studentPathToSlot,
} from '../levels/guest-path.ts';
import { atStation, canReach, planToStation } from '../levels/parse.ts';
import { Terrain } from '../levels/terrain.ts';
import type { LevelDef, LevelMap, Station } from '../levels/types.ts';
import {
  arrivalTick,
  cellAt,
  type Motion,
  motionAtCell,
  pathClear,
  planMove,
  poseAt,
  settle,
} from '../motion.ts';
import type { ChefStats, GameEvent, ScoreLines } from '../protocol.ts';
import { cookedPart, priceOf, REUSABLE, recipeOf } from '../recipes.ts';
import { drawWave } from './bell.ts';
import { cookTicks } from './cooking.ts';
import { besideTable, nearHost, REACH_SLACK, TABLE_REACH, TRAIL_MAX } from './escort.ts';
import { cleanStack, Kitchen, type StationState } from './kitchen.ts';
import {
  cycleOf,
  groupsForCrew,
  isEvery,
  type LevelPlan,
  lastCallTicks,
  marksFor,
  orderWork,
  partyMenu,
  patienceSeconds,
  planLevel,
  priceOfOrder,
  round5,
  simPatience,
  starsFor,
  tipFor,
} from './orders.ts';
import { RULES } from './rules.ts';
import {
  type BellStudentWire,
  type BellWire,
  type BoardWire,
  type BuffetStage,
  type CallWire,
  type ChefWire,
  type EventMap,
  emptyStats,
  type GuestWalkWire,
  type HostGroupWire,
  type Item,
  type OrderWire,
  type PartyWire,
  type PendingCallWire,
  type Process,
  type SeatedGroupWire,
  type StationWire,
  type TerrainWire,
} from './types.ts';

/**
 * 一局遊戲的權威模擬。只依 tick 前進，不碰時間、網路、畫面，所以能在 Durable Object、
 * 測試、客戶端裡跑出同樣結果。整個狀態可以轉成 JSON 存起來再接著跑。
 */
export interface ChefState {
  seat: number;
  m: Motion;
  /** 走到後要動手的工作站。had = 出發時那裡有東西可拿 */
  goal: { id: string; at: number; had: boolean } | null;
  hold: Item | null;
  /** 正在做的工作站（切、洗、滅火） */
  job: string | null;
  /** 按住動作鈕（RULES.autoWork = false 時才需要） */
  acting: boolean;
  /** 移動起點最多只能往回推到這個 tick（上次改變路線或動手的時間） */
  fence: number;
  /** 斷線的 tick；在線為 null */
  off: number | null;
  stats: ChefStats;
}

interface OrderState {
  id: number;
  /** 要哪幾樣，和哪幾樣已經送到（位元） */
  r: string[];
  got: number;
  b: number;
  n: number;
  /** 過期 tick；尚未開始計時為 null */
  d: number | null;
  /** 客人坐在哪張桌子 */
  at?: string;
  /** 櫃檯模式：客人站在第幾個 stand */
  stand?: number;
  /** 還沒有人去點餐 */
  ask?: true;
  hurry?: true;
  /** 吃完再點一輪 */
  again?: true;
  /** 續點客人保留第一張單的單號（顏色種子用） */
  guest?: number;
  /** 指名結帳：菜價先記在 held，收錢時才入帳 */
  named?: true;
  held: number;
  /** 第一樣送到的 tick */
  since?: number;
  /** 整桌客人的一位：第幾次（level.party 的索引）、耐心乘了多少 */
  party?: { i: number; slow: number };
  /** 帶位模式：屬於哪一組客人 */
  gid?: number;
  /** 路邊機車騎士（2-3）：不進店、不下車、送完即走不留髒盤 */
  curb?: true;
  /** 辦桌客（1-6） */
  feast?: true;
  /** 自助餐模式的進度，各階段見 sim/types.ts 的 OrderWire.buf */
  buffet?: {
    stage: BuffetStage;
    /** 客人手上有我們給的空盤（之後裝菜，也是他的那一個髒盤） */
    plate: boolean;
    target?: string;
    from?: string;
    /** 目標／目前佔用的餐檯站位格（walk / wait 時有效；離開或回座位時清掉） */
    spot?: number;
    /** 剛離開的餐檯站位格（換餐檯或回座位時記起點，確保路徑連貫） */
    fromSpot?: number;
    fromTick?: number;
    arrive?: number;
    minLeft: number;
  };
}

/** 正在結帳的那位客人 */
interface CallState {
  /** 對應原本訂單的客人編號 */
  id?: number;
  /** 續點客人保留第一張單的單號（顏色種子用） */
  guest?: number;
  at: string;
  /** 櫃檯模式：客人站在第幾個 stand */
  stand?: number;
  /** 被叫到的座位；null = 誰都可以收 */
  seat: number | null;
  /** 開始叫的 tick；在那之前客人還在吃 */
  k: number;
  g: number;
  /** 叫了沒 */
  on: boolean;
  /** 最後叫到的座位；開放給任何人之後也記得，下一位才輪得到別人 */
  asked: number | null;
  pay: number;
  tip: number;
}

/** 正在從門走進來的客人（已保留座位或站位，尚未入座與開始算耐心） */
interface ArrivalState {
  id: number;
  at?: string;
  stand?: number;
  /** 開門出發的 tick */
  open: number;
  /** 入座的 tick */
  seat: number;
  /** 整桌客人的一位：第幾次、點什麼 */
  party?: { i: number; r: string[] };
  /** 帶位模式：屬於哪一組客人，保留候位時開始倒數的耐心（整桌合點只在訂單錨點帶 dishes） */
  group?: { gid: number; dish?: string; dishes?: string[]; b: number; d: number; n: number; from: number };
}

/** 門口候位區的一組客人 */
interface HostGroupState {
  gid: number;
  sz: number;
  slot: number;
  b: number;
  d: number;
  n: number;
  dishes: string[];
  feast?: true;
  /** 正在帶這一組的廚師座位；trail 有值 = 已經接到、客人跟著走 */
  by?: number;
  trail?: number[];
}

/** 已入座（或正在走往桌子）的一組客人 */
interface SeatedGroupState {
  gid: number;
  tid: number;
  sz: number;
  fit: boolean;
  chairs: string[];
  /** 與 chairs 對應的客人編號（外觀種子與斷線重連一致） */
  ids: number[];
  /** 這組總共幾張訂單（整桌合點為 1，一人一份為 sz） */
  expectedOrders: number;
  served: number;
  paid: number;
  minLeft: number;
  feast?: true;
}

/** 辦桌進度（1-6） */
interface FeastState {
  phase: 'pending' | 'queued' | 'seated' | 'eating' | 'dirty' | 'done';
  gid?: number;
  course: number;
  totalPaid: number;
  totalTip?: number;
}

/** 預告中或正在進門的整桌客人；全部進門後就和一般客人一樣各自點餐、結帳 */
interface PartyState {
  i: number;
  table: number;
  size: number;
  /** 開始預告的 tick；null = 只是先不讓別人坐這一桌，還沒告訴玩家 */
  warned: number | null;
  /** 預定開門的 tick */
  due: number;
  /** 實際開門的 tick、第一位的編號、一張一位的椅子；null = 還沒開 */
  door: { k: number; first: number; chairs: string[]; menu: string[][] } | null;
  /** 已經進門幾位 */
  came: number;
}

/** 放棄後的整桌客人短暫顯示紀錄（純顯示用，不擋平常客人入座） */
interface PartyGoneState {
  i: number;
  table: number;
  size: number;
  k0: number;
  k1: number;
  until: number;
}

/** 校門口排隊或正在走過來的學生（2-5） */
interface StudentState {
  id: number;
  r: string;
  slot: number;
  k0: number;
  k1: number;
  wave: number;
}

/** 進行中的上課鐘波次（2-5） */
interface BellActiveState {
  wave: number;
  warn: number;
  at: number;
  total: number;
  got: number;
  lost: number;
}

/** 存檔欄位有變就加一；舊格式的局會放棄，不會載入到一半才壞 */
const SAVE_VERSION = 14;

export interface GameSave {
  v: typeof SAVE_VERSION;
  level: string;
  crew: number;
  tick: number;
  start: number;
  chefs: ChefState[];
  stations: [string, StationState][];
  /** 乾淨的容器數 */
  clean: number;
  /** 乾淨的碗數（有碗架 B 時用到） */
  cleanBowls?: number;
  /** 冷藏櫃已產出的小菜盤數 */
  coolerPlates?: number;
  orders: OrderState[];
  arrivals: ArrivalState[];
  /** 帶位模式：候位組、已入座組、開局種子與亂數狀態 */
  hostQueue?: HostGroupState[];
  seatedGroups?: SeatedGroupState[];
  nextGroupId?: number;
  nextArrivalTick?: number;
  seed?: number;
  rng?: number;
  /** 校門口上課鐘與攤位（2-5） */
  prepItems?: string[];
  stallItems?: string[];
  bellWaveNext?: number;
  bellActive?: BellActiveState | null;
  bellLastRing?: number | null;
  /** 已公布、還沒走進來的那一波要的餐 */
  bellOrder?: string[] | null;
  students?: StudentState[];
  nextStudentId?: number;
  /** 辦桌進度（1-6） */
  feastState?: FeastState | null;
  score: number;
  lines: ScoreLines;
  served: number;
  /** 2026-12-26 加的；更早的存檔沒有 */
  portions?: number;
  missed: number;
  /** 出單進度，見 Game.queue */
  queue: OrderQueue;
  /** 整桌客人：下一次是第幾次、現在正要來的那一桌、以及剛放棄要短暫顯示「不來了」的紀錄 */
  party: { next: number; now: PartyState | null; gone?: PartyGoneState };
  /** 燒焦已扣的分，等對應的客人離開時抵掉 */
  credits: BurntCredit[];
  /** 隊友斷線、正在補償的時間（tick），依當時的在線人數分開記 */
  short: Record<string, number>;
  /** 人數不足從哪個 tick 開始 */
  shortSince: number | null;
  /** 用過的容器回到水槽的 tick（returningBowls 為其中的碗） */
  returning: number[];
  returningBowls?: number[];
  idleSince: number | null;
  terrain: TerrainWire;
  /** 半場變化發生了沒 */
  half: boolean;
  call: CallState | null;
  /** 上一次指名：叫了誰（不是誰收的）、什麼時候收完 */
  lastCall: { seat: number; k: number } | null;
  over: boolean;
}

interface OrderQueue {
  /** 下一張要出的單（plan.orders 的索引） */
  next: number;
  /** 出單時間表整體往後（正）或往前（負）移了多少 tick */
  shift: number;
  /** 場上訂單低於開場數，從哪個 tick 開始 */
  lowSince: number | null;
  /** 半場前後各出了幾張（決定下一位點什麼） */
  taken: [number, number];
}

interface BurntCredit {
  /** 燒掉的那份料，例如 'boil(tomato+)' */
  part: string;
  /** 燒焦當下已經在等的訂單 */
  orders: number[];
}

export interface GameSummary {
  score: number;
  stars: number;
  marks: [number, number, number];
  /** 中途少了人，門檻比開局時低 */
  eased?: true;
  served: number;
  portions: number;
  missed: number;
  lines: ScoreLines;
  stats: Record<string, ChefStats>;
}

const BACKDATE_TICKS = Math.floor(NET.backdateMaxMs / TICK_MS);
/** 0 到 count-1 裡最前面的空位 */
function firstFree(count: number, taken: ReadonlySet<number>): number | undefined {
  for (let i = 0; i < count; i++) if (!taken.has(i)) return i;
  return undefined;
}

/** 所有單都處理完後，留一點時間看完最後的金幣動畫再結束 */
const WRAP_UP_TICKS = Math.round(2000 / TICK_MS);
export class Game {
  readonly map: LevelMap;
  readonly terrain: Terrain;
  readonly plan: LevelPlan;
  readonly chefs = new Map<number, ChefState>();
  readonly kitchen: Kitchen;
  tick = 0;
  over = false;
  /** 關卡開始計時的 tick */
  private start = 0;
  private readonly length: number;
  private orders: OrderState[] = [];
  private arrivals: ArrivalState[] = [];
  private hostQueue: HostGroupState[] = [];
  private seatedGroups: SeatedGroupState[] = [];
  private nextGroupId = 1;
  private nextArrivalTick = 0;
  private seed = 0x51a7beef;
  private rng = 0x51a7beef;
  private prepItems: string[] = [];
  private stallItems: string[] = [];
  private bellWaveNext = 0;
  private bellActive: BellActiveState | null = null;
  private bellLastRing: number | null = null;
  private bellOrder: string[] | null = null;
  private students: StudentState[] = [];
  private nextStudentId = 1;
  private feastState: FeastState | null = null;
  private queue: OrderQueue = { next: 0, shift: 0, lowSince: null, taken: [0, 0] };
  private party: GameSave['party'] = { next: 0, now: null };
  private credits: BurntCredit[] = [];
  /** 每次加減後立刻套用「不低於 0」，後面賺的不會被前面的負分吃掉 */
  score = 0;
  private lines: ScoreLines = { dishes: 0, tips: 0, left: 0, burnt: 0, late: 0 };
  private short: Record<string, number> = {};
  private shortSince: number | null = null;
  private served = 0;
  /** 送到客人手上的有幾樣（飲料也算）。一張單可以有好幾樣，和 served（做完幾張單）不同 */
  private portions = 0;
  private missed = 0;
  private returning: number[] = [];
  private returningBowls: number[] = [];
  private events: GameEvent[] = [];
  private idleSince: number | null = null;
  private ground: TerrainWire;
  private call: CallState | null = null;
  private lastCall: GameSave['lastCall'] = null;
  /** 第 n 格：一開始就是 n 個人的三條星線 */
  private readonly lineSets: readonly (readonly [number, number, number])[];
  /** 桌邊服務的桌子；送到出餐口的關卡是空的 */
  private readonly tables: readonly Station[];
  /** 每張椅子／每個站位從門走過去的 tick 數（一局內不變，不進存檔） */
  private readonly chairWalkTicks = new Map<string, number>();
  private readonly standWalkTicks = new Map<number, number>();

  constructor(
    readonly level: LevelDef,
    readonly crew = 1,
    seed?: number,
  ) {
    this.terrain = new Terrain(level);
    this.map = this.terrain.map;
    // 一個人玩：分隔廚房的小門一開始就開著
    this.ground = { ...this.terrain.initial(), door: crew === 1 ? 1 : 0 };
    this.terrain.update(this.ground, 0);
    this.plan = planLevel(level, crew);
    this.lineSets = Array.from({ length: crew + 1 }, (_, n) =>
      marksFor(level, Math.max(1, n), n === crew ? this.plan.max : planLevel(level, Math.max(1, n)).max),
    );
    const plates = level.seating?.mode === 'player' ? 10 : this.plan.plates;
    this.kitchen = new Kitchen(level, this.map.stations, plates, {
      solo: crew === 1,
      bowls: level.seating?.mode === 'player' ? 10 : undefined,
    });
    this.seed =
      seed !== undefined
        ? seed >>> 0
        : ((level.id.charCodeAt(0) * 73856093) ^ (crew * 19349663) ^ 0x51a7beef) >>> 0;
    this.rng = this.seed;
    const chairs = this.map.stations.filter((s) => s.kind === 'chair');
    this.tables = chairs.length > 0 ? chairs : this.map.stations.filter((s) => s.kind === 'table');
    this.length = Math.round((level.seconds * 1000) / TICK_MS);
    if (level.feast) this.feastState = { phase: 'pending', course: 0, totalPaid: 0 };
    if (this.isPlayerSeating) {
      this.nextArrivalTick = TICK_HZ;
    } else {
      this.releaseOrders();
    }
    this.events = [];
  }

  // ───────── 角色與意圖 ─────────

  addChef(seat: number): void {
    if (this.chefs.has(seat)) return;
    // 依加入順序而不是座位編號：分隔廚房才能讓兩側都有人
    const spawn = this.map.spawns[this.chefs.size % this.map.spawns.length]!;
    this.chefs.set(seat, {
      seat,
      m: motionAtCell(this.map.grid, spawn),
      goal: null,
      hold: null,
      job: null,
      acting: false,
      fence: this.tick,
      off: null,
      stats: emptyStats(),
    });
  }

  removeChef(seat: number): void {
    const chef = this.chefs.get(seat);
    if (!chef) return;
    this.releaseEscort(seat);
    this.leaveJob(chef);
    this.dropNow(chef);
    this.salvage(chef);
    this.chefs.delete(seat);
    this.openDoorIfStranded();
  }

  /** 人要消失了但沒有檯面可放：容器不能從廚房裡不見 */
  private salvage(chef: ChefState): void {
    const { hold } = chef;
    chef.hold = null;
    if (hold?.t !== 'plate') return;
    if (hold.d) this.kitchen.toSink(hold.d, hold.db ?? 0);
    else if (hold.k === 'bowl') this.kitchen.cleanBowls += hold.n ?? 1;
    else this.kitchen.clean += hold.n ?? 1;
  }

  /** 客戶端回報的 tick 只採信到合理範圍：不能早於上次改變，也不能晚於現在 */
  private startTick(chef: ChefState, claimed: number): number {
    return Math.max(chef.fence, this.tick - BACKDATE_TICKS, Math.min(claimed, this.tick));
  }

  move(seat: number, cell: number, claimed: number): boolean {
    const chef = this.chefs.get(seat);
    if (!chef || this.over) return false;
    const k = this.startTick(chef, claimed);
    const m = planMove(this.map.grid, chef.m, cell, k);
    if (!m) return false;
    this.releaseEscort(seat, true);
    this.leaveJob(chef);
    chef.m = m;
    chef.goal = null;
    chef.fence = k;
    return true;
  }

  interact(seat: number, stationId: string, claimed: number): boolean {
    const chef = this.chefs.get(seat);
    const station = this.map.byId.get(stationId);
    if (!chef || !station || this.over) return false;
    // 已經在這裡忙了：再點一次不要打斷
    if (chef.job === stationId) return true;
    const k = this.startTick(chef, claimed);
    const plan = planToStation(this.map.grid, chef.m, station, k);
    if (!plan) return false;
    this.releaseEscort(seat, true);
    this.leaveJob(chef);
    chef.m = plan.m;
    chef.goal = {
      id: stationId,
      at: plan.arrive,
      had: station.kind === 'prep' ? this.prepItems.length > 0 : this.kitchen.offers(station),
    };
    chef.fence = k;
    return true;
  }

  act(seat: number, on: boolean): boolean {
    const chef = this.chefs.get(seat);
    if (!chef) return false;
    chef.acting = on;
    if (chef.job) this.syncWork(chef.job);
    return true;
  }

  private get isPlayerSeating(): boolean {
    return this.level.seating?.mode === 'player';
  }

  private get eatTicks(): number {
    return Math.round((this.level.sim?.eatSec ?? RULES.eatTicks / TICK_HZ) * TICK_HZ);
  }

  private get feastReservedTid(): number | null {
    const f = this.level.feast;
    if (!f || !this.feastState || this.feastState.phase === 'done') return null;
    return f.table;
  }

  private feastCourseDish(course: number): string {
    const f = this.level.feast!;
    const raw = f.courses[course]?.[0] ?? 'main';
    if (raw === 'main') return this.kitchen.halved ? f.mainAfterChange : f.mainBeforeChange;
    return raw;
  }

  /** 帶位模式：伺服器權威原子操作，同一組或同一桌同時搶只有一人會成功 */
  seatGroup(seat: number, gid: number, tid: number): boolean {
    const seating = this.level.seating;
    const chef = this.chefs.get(seat);
    if (seating?.mode !== 'player' || !chef || this.over) {
      if (chef) this.emit('nope', { why: 'wrong' }, { seat });
      return false;
    }
    const gIdx = this.hostQueue.findIndex((g) => g.gid === gid);
    if (gIdx < 0) {
      this.emit('nope', { why: 'taken' }, { seat });
      return false;
    }
    const tableDef = this.level.tables?.[tid];
    const chairs = this.chairsOfTable(tid);
    if (!tableDef || chairs.length === 0) {
      this.emit('nope', { why: 'wrong' }, { seat });
      return false;
    }
    const group = this.hostQueue[gIdx]!;
    if (group.feast && this.level.feast && tid !== this.level.feast.table) {
      this.emit('nope', { why: 'wrong' }, { seat, id: chairs[0]!.id });
      return false;
    }
    if (!group.feast && this.feastReservedTid !== null && tid === this.feastReservedTid) {
      this.emit('nope', { why: 'taken' }, { seat, id: chairs[0]!.id });
      return false;
    }
    const seats = tableDef.seats ?? chairs.length;
    if (seats < group.sz) {
      this.emit('nope', { why: 'small' }, { seat, id: chairs[0]!.id });
      return false;
    }
    const status = this.tableStatus(tid);
    if (status === 'busy') {
      this.emit('nope', { why: 'taken' }, { seat, id: chairs[0]!.id });
      return false;
    }
    if (status === 'dirty' && seating.dirtyLocks) {
      this.emit('nope', { why: 'dirty' }, { seat, id: chairs[0]!.id });
      return false;
    }
    // 要自己帶著客人走到桌邊（問題 85）
    const here = poseAt(chef.m, this.tick);
    const near = besideTable(this.map, here.x / Q, here.y / Q, tid, TABLE_REACH + REACH_SLACK);
    if (group.by !== seat || !group.trail || !near) {
      const why = group.by !== undefined && group.by !== seat ? 'led' : 'near';
      this.emit('nope', { why }, { seat, id: chairs[0]!.id });
      return false;
    }
    this.hostQueue.splice(gIdx, 1);
    const fit = seats === group.sz;
    const fromCell = cellAt(this.map.grid, chef.m, this.tick);
    this.assignGroupToTable(group, tid, chairs, fromCell, fit);
    this.emit('seat', { gid, tid, fit }, { seat, id: chairs[0]!.id });
    return true;
  }

  /**
   * 帶位：認下一組候位客人（on = false 是放掉）。廚師用平常的走路意圖走過去，
   * 走到旁邊客人才開始跟；一位廚師一次一組，一組只能被一個人帶。
   */
  lead(seat: number, gid: number, on: boolean): boolean {
    const chef = this.chefs.get(seat);
    if (!this.isPlayerSeating || !chef || this.over) return false;
    const group = this.hostQueue.find((g) => g.gid === gid);
    if (!group) {
      this.emit('nope', { why: 'taken' }, { seat });
      return false;
    }
    if (group.by !== undefined && group.by !== seat) {
      this.emit('nope', { why: 'led' }, { seat });
      return false;
    }
    if (!on) {
      if (group.by === seat) this.letGo(group);
      return true;
    }
    if (group.by === seat) return true;
    this.releaseEscort(seat);
    group.by = seat;
    this.stepEscort();
    return true;
  }

  /** 放掉這位廚師正在帶（pendingOnly：只放還沒接到）的那一組 */
  private releaseEscort(seat: number, pendingOnly = false): void {
    for (const g of this.hostQueue) {
      if (g.by === seat && !(pendingOnly && g.trail)) this.letGo(g);
    }
  }

  private letGo(group: HostGroupState): void {
    const seat = group.by;
    if (group.trail && seat !== undefined) this.emit('unfollow', { gid: group.gid }, { seat });
    delete group.by;
    delete group.trail;
  }

  /** 廚師走到旁邊就開始跟；跟著的時候記下廚師走過的格子 */
  private stepEscort(): void {
    for (const g of this.hostQueue) {
      if (g.by === undefined) continue;
      const chef = this.chefs.get(g.by);
      if (!chef) {
        this.letGo(g);
        continue;
      }
      const cell = cellAt(this.map.grid, chef.m, this.tick);
      if (g.trail) {
        if (g.trail[g.trail.length - 1] !== cell) g.trail = [...g.trail, cell].slice(-TRAIL_MAX);
        continue;
      }
      const host = this.level.seating?.host?.[g.slot];
      if (!host) continue;
      const pose = poseAt(chef.m, this.tick);
      if (nearHost(pose.x / Q, pose.y / Q, host[0], host[1])) {
        const from = cellOf(this.map.grid, host[0], host[1]);
        g.trail = from === cell ? [cell] : [from, cell];
        this.emit('follow', { gid: g.gid }, { seat: g.by });
      } else if (!chef.m.w || this.tick >= arrivalTick(chef.m.w)) {
        // 停下來了卻沒走到客人旁邊：不要一直佔著
        this.letGo(g);
      }
    }
  }

  private chairsOfTable(tid: number): Station[] {
    return this.tables
      .filter((s) => s.table === tid && !this.kitchen.closed(s))
      .sort((a, b) => a.cell - b.cell);
  }

  private tableStatus(tid: number): 'free' | 'dirty' | 'busy' {
    const chairs = this.chairsOfTable(tid);
    if (chairs.length === 0) return 'busy';
    if (this.seatedGroups.some((g) => g.tid === tid)) return 'busy';
    for (const c of chairs) {
      const st = this.kitchen.at(c.id);
      if (
        this.orders.some((o) => o.at === c.id) ||
        this.arrivals.some((a) => a.at === c.id) ||
        this.call?.at === c.id ||
        st.eat !== undefined ||
        st.again
      ) {
        return 'busy';
      }
    }
    for (const c of chairs) {
      const st = this.kitchen.at(c.id);
      if (st.dirty > 0 || st.tip !== undefined) return 'dirty';
    }
    return 'free';
  }

  private assignGroupToTable(
    group: HostGroupState,
    tid: number,
    chairs: readonly Station[],
    fromCell: number,
    fit: boolean,
  ): void {
    const withDist = chairs.map((chair) => {
      const path = guestPathFromCellToChair(this.map, fromCell, chair);
      return { chair, dist: pathDistance(path) };
    });
    withDist.sort((a, b) => a.dist - b.dist || a.chair.cell - b.chair.cell);
    const picked = withDist.slice(0, group.sz);
    const wholeTable = Boolean(this.level.seating?.ordersPerTable);
    const ids = picked.map(() => this.queue.next++);
    this.seatedGroups.push({
      gid: group.gid,
      tid,
      sz: group.sz,
      fit,
      chairs: picked.map((p) => p.chair.id),
      ids,
      expectedOrders: wholeTable ? 1 : picked.length,
      served: 0,
      paid: 0,
      minLeft: 1,
      ...(group.feast ? { feast: true as const } : {}),
    });
    if (group.feast && this.feastState) this.feastState.phase = 'seated';
    picked.forEach(({ chair, dist }, idx) => {
      const walk = guestWalkTicksForDistance(dist);
      const id = ids[idx]!;
      const groupInfo = wholeTable
        ? {
            gid: group.gid,
            ...(idx === 0 ? { dishes: [...group.dishes] } : {}),
            b: group.b,
            d: group.d,
            n: group.n,
            from: fromCell,
          }
        : {
            gid: group.gid,
            dish: group.dishes[idx]!,
            b: group.b,
            d: group.d,
            n: group.n,
            from: fromCell,
          };
      this.arrivals.push({
        id,
        at: chair.id,
        open: this.tick,
        seat: this.tick + walk,
        group: groupInfo,
      });
      this.emit('guest', { id, at: chair.id, open: this.tick, seat: this.tick + walk }, { id: chair.id });
    });
  }

  /** 決定性偽亂數 [0, 1)，存進 GameSave 確保重連／重啟結果完全一致 */
  private nextRand(): number {
    this.rng = (this.rng + 0x6d2b79f5) >>> 0;
    let t = this.rng;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  }

  /** 走去最近的空檯面放下手上的東西 */
  drop(seat: number, claimed: number): boolean {
    const chef = this.chefs.get(seat);
    if (!chef?.hold) return false;
    const spot = this.freeCounter(chef);
    return spot !== null && this.interact(seat, spot.id, claimed);
  }

  /**
   * 斷線：停在原地、手停下來。夠久沒回來時，手上的東西會放到檯面、出單變慢、門檻下降
   * （docs/tech/NETWORK.md §8.2、docs/design/BENCHMARK.md §5.3），都由這裡依 tick 處理。
   */
  halt(seat: number): void {
    const chef = this.chefs.get(seat);
    if (!chef) return;
    this.releaseEscort(seat);
    this.leaveJob(chef);
    const pose = poseAt(chef.m, this.tick);
    chef.m = { x: Math.round(pose.x), y: Math.round(pose.y), f: chef.m.f, w: null };
    chef.goal = null;
    chef.acting = false;
    chef.fence = this.tick;
    chef.off ??= this.tick;
  }

  /** 回來了：接著玩 */
  resume(seat: number): void {
    const chef = this.chefs.get(seat);
    if (chef) chef.off = null;
  }

  // ───────── 每個 tick ─────────

  step(): void {
    if (this.over) return;
    this.tick++;
    this.stepTerrain();
    for (const chef of this.chefs.values()) {
      if (chef.goal && this.tick >= chef.goal.at) {
        const goal = chef.goal;
        chef.goal = null;
        // 用抵達的 tick 而不是現在：客戶端在抵達後馬上離開時，起點才不會被夾住
        chef.fence = goal.at;
        chef.m = settle(chef.m, this.tick);
        const station = this.map.byId.get(goal.id)!;
        const here = cellAt(this.map.grid, chef.m, this.tick);
        if (atStation(this.map.grid, here, station)) {
          this.arrive(chef, this.reachOnBelt(chef, station), goal.had);
        } else this.interact(chef.seat, goal.id, this.tick); // 流理台在路上移走了：追過去
      }
      // 路徑多留到「不可能再往回推」為止，晚到的意圖才能從當時走到一半的位置改道（ADR-0021）
      chef.m = settle(chef.m, this.tick - BACKDATE_TICKS);
      if (chef.off !== null && this.tick - chef.off >= RULES.dropHeldTicks) {
        if (this.tick - chef.off === RULES.dropHeldTicks) this.openDoorIfStranded();
        this.dropNow(chef);
      }
    }
    this.stepBelts();
    this.stepWork();
    this.stepHeat();
    this.stepPlates();
    this.stepTables();
    this.stepFeast();
    this.stepHalf();
    this.stepBuffet();
    this.stepShorthanded();
    this.stepCall();
    this.stepOrders();
    this.closeUpQueue();
    this.stepBell();
    this.stepClock();
  }

  // ───────── 校門口上課鐘、備餐檯 N、攤位架 J（2-5） ─────────

  private isStallDish(dish: string | null): dish is string {
    return dish !== null && Boolean(this.level.bell?.stallItems.includes(dish));
  }

  /** 走到備餐檯 N：空手一次端最多 carryMax 份；拿單份或 bundle 則放上去（只收攤位三樣） */
  private visitPrep(chef: ChefState, station: Station, had: boolean): void {
    const bell = this.level.bell;
    const at = { seat: chef.seat, id: station.id };
    if (!bell) {
      this.emit('nope', { why: 'wrong' }, at);
      return;
    }
    if (!chef.hold) {
      if (this.prepItems.length === 0) {
        this.emit('nope', { why: had ? 'taken' : 'wrong' }, at);
        return;
      }
      const take = this.prepItems.splice(0, bell.carryMax);
      chef.hold = { t: 'bundle', r: take };
      this.emit('take', {}, at);
      return;
    }
    if (chef.hold.t === 'bundle') {
      this.prepItems.push(...chef.hold.r);
      chef.hold = null;
      this.emit('put', {}, at);
      return;
    }
    const dish = this.kitchen.dishIn(chef.hold);
    if (!this.isStallDish(dish)) {
      this.emit('nope', { why: 'wrong' }, at);
      return;
    }
    const plated = chef.hold.t === 'plate';
    const isBowl = chef.hold.t === 'plate' && chef.hold.k === 'bowl';
    this.prepItems.push(dish);
    chef.hold = null;
    if (plated && !(this.level.wash && REUSABLE[this.level.container])) {
      if (isBowl) this.kitchen.cleanBowls++;
      else this.kitchen.clean++;
    }
    this.emit('put', { p: dish }, at);
  }

  /** 走到攤位架 J：把 bundle 或單份放上共用架（上限 stallCap=6），放不下就留在手上 */
  private visitStall(chef: ChefState, station: Station): void {
    const bell = this.level.bell;
    const at = { seat: chef.seat, id: station.id };
    if (!bell || !chef.hold) {
      this.emit('nope', { why: 'wrong' }, at);
      return;
    }
    const space = bell.stallCap - this.stallItems.length;
    if (chef.hold.t === 'bundle') {
      if (space <= 0) {
        this.emit('nope', { why: 'full' }, at);
        return;
      }
      const count = Math.min(chef.hold.r.length, space);
      const putItems = chef.hold.r.slice(0, count);
      const remain = chef.hold.r.slice(count);
      this.stallItems.push(...putItems);
      chef.hold = remain.length > 0 ? { t: 'bundle', r: remain } : null;
      this.emit('stock', { r: putItems[0]!, n: this.stallItems.length, cap: bell.stallCap }, at);
      return;
    }
    const dish = this.kitchen.dishIn(chef.hold);
    if (!this.isStallDish(dish)) {
      this.emit('nope', { why: 'wrong' }, at);
      return;
    }
    if (space <= 0) {
      this.emit('nope', { why: 'full' }, at);
      return;
    }
    const plated = chef.hold.t === 'plate';
    const isBowl = chef.hold.t === 'plate' && chef.hold.k === 'bowl';
    this.stallItems.push(dish);
    chef.hold = null;
    if (plated && !(this.level.wash && REUSABLE[this.level.container])) {
      if (isBowl) this.kitchen.cleanBowls++;
      else this.kitchen.clean++;
    }
    this.emit('stock', { r: dish, n: this.stallItems.length, cap: bell.stallCap }, at);
  }

  private studentWalkTicksToSlot(slot: number): number {
    const bell = this.level.bell!;
    const qxy = bell.queue[slot] ?? bell.queue[0]!;
    const dist = pathDistance(studentPathToSlot(this.map, bell.gate, qxy));
    return guestWalkTicksForDistance(Math.max(1, dist));
  }

  /** 學生走進來前 previewSec 秒，抽出這一波要什麼並公布。之前不抽，手機也就拿不到 */
  private planBellWave(): void {
    const bell = this.level.bell;
    const nextSec = bell?.atSec[this.bellWaveNext];
    if (!bell || nextSec === undefined || this.bellActive || this.bellOrder) return;
    const showSec = nextSec - bell.countdownSec - (bell.previewSec ?? 0);
    if (this.tick < this.start + Math.round(showSec * TICK_HZ)) return;
    this.bellOrder = drawWave(bell, this.crew, () => this.nextRand());
  }

  /**
   * 2-5 上課鐘：
   * 1. 倒數開始（bellAt - countdownSec）一次派出該波學生從校門走進排隊格，要的就是公布的那幾樣；
   * 2. 先結算「已走到位且攤位架有貨」的學生自取（含打鐘當刻剛好放上的情況）；
   * 3. 再檢查打鐘（tick >= bellAt），還沒拿到的學生全部離開算流失。
   */
  private stepBell(): void {
    const bell = this.level.bell;
    if (!bell) return;
    const stallStation = this.map.stations.find((s) => s.kind === 'stall');
    const stallId = stallStation?.id;
    this.planBellWave();
    const nextSec = bell.atSec[this.bellWaveNext];
    if (!this.bellActive && nextSec !== undefined) {
      const bellAt = this.start + Math.round(nextSec * TICK_HZ);
      const warnAt = bellAt - Math.round(bell.countdownSec * TICK_HZ);
      if (this.tick >= warnAt) {
        const wave = this.bellWaveNext++;
        const order = this.bellOrder!;
        this.bellOrder = null;
        this.bellActive = { wave, warn: warnAt, at: bellAt, total: order.length, got: 0, lost: 0 };
        for (const [i, r] of order.entries()) {
          const slot = i % bell.queue.length;
          const k0 = this.tick + i * 8;
          const k1 = k0 + this.studentWalkTicksToSlot(slot);
          this.students.push({ id: this.nextStudentId++, r, slot, k0, k1, wave });
        }
        this.emit('bell', { wave, kind: 'warn' }, stallId ? { id: stallId } : {});
      }
    }
    // 先自取，確保打鐘同一 tick 剛好放到攤位架上的餐點算學生拿到
    for (const s of [...this.students]) {
      if (this.tick < s.k1) continue;
      const idx = this.stallItems.indexOf(s.r);
      if (idx < 0) continue;
      this.stallItems.splice(idx, 1);
      this.students = this.students.filter((x) => x !== s);
      if (this.bellActive && this.bellActive.wave === s.wave) this.bellActive.got++;
      this.served++;
      this.portions++;
      this.earn(priceOf(recipeOf(s.r)), 0);
      this.emit('pick', { r: s.r }, stallId ? { id: stallId } : {});
    }
    if (this.bellActive && this.tick >= this.bellActive.at) {
      const wave = this.bellActive.wave;
      const left = this.students.filter((s) => s.wave === wave);
      this.students = this.students.filter((s) => s.wave !== wave);
      this.bellActive.lost += left.length;
      this.missed += left.length;
      const lost = this.bellActive.lost;
      this.bellLastRing = this.tick;
      this.bellActive = null;
      this.emit('bell', { wave, kind: 'ring', lost }, stallId ? { id: stallId } : {});
    }
  }

  private arrive(chef: ChefState, station: Station, had: boolean): void {
    if (station.kind === 'chair' && !this.kitchen.closed(station)) {
      this.visitTable(chef, station, had);
      return;
    }
    if (station.kind === 'table' && !this.kitchen.closed(station)) {
      const seat =
        station.table !== undefined && this.tables.some((s) => s.kind === 'chair')
          ? this.chairForTable(chef, station.table)
          : station;
      if (!seat) {
        this.emit('nope', { why: 'order' }, { seat: chef.seat, id: station.id });
        return;
      }
      this.visitTable(chef, seat, had);
      return;
    }
    if (station.kind === 'prep') {
      this.visitPrep(chef, station, had);
      return;
    }
    if (station.kind === 'stall') {
      this.visitStall(chef, station);
      return;
    }
    if (station.kind === 'curb') {
      this.visitCurb(chef, station);
      return;
    }
    // 這個窗口的客人還沒結帳：先收錢，手上還有菜就接著出
    if (this.call?.at === station.id) {
      if (!this.collect(chef, station)) return;
      if (!this.kitchen.dishIn(chef.hold)) return;
    }
    const out = this.kitchen.use(chef, station, this.tick, had);
    const at = { seat: chef.seat, id: station.id };
    switch (out.do) {
      case 'nope':
        this.emit('nope', { why: out.why }, at);
        break;
      case 'take':
      case 'put':
        this.emit(out.do, out.p ? { p: out.p } : {}, at);
        break;
      case 'bread':
        this.emit('bread', { p: out.p }, at);
        break;
      case 'stock':
        this.emit('stock', { r: out.dish, n: out.n, cap: out.cap }, at);
        break;
      case 'work':
        if (out.put) this.emit('put', { p: out.put }, at);
        chef.job = station.id;
        this.syncWork(station.id);
        break;
      case 'plate': {
        chef.stats.plated++;
        const dish = this.kitchen.dishIn(chef.hold ?? this.kitchen.at(station.id).i);
        this.emit('plate', dish ? { dish } : {}, at);
        break;
      }
      case 'cook':
        chef.stats.cooked++;
        this.emit('cook', { p: out.p }, at);
        break;
      case 'trash':
        this.emit('trash', null, at);
        break;
      case 'serve':
        this.serve(chef, station, out.dish);
        break;
    }
  }

  /** 路邊機車騎士（2-3）：拿到對的袋子直接交付，收完即走不留髒盤 */
  private visitCurb(chef: ChefState, station: Station): void {
    const at = { seat: chef.seat, id: station.id };
    const order = this.orders.find((o) => o.curb && o.at === station.id);
    const dish = this.kitchen.dishIn(chef.hold);
    if (order && dish && this.wants(order, dish) >= 0) {
      const plated = chef.hold?.t === 'plate';
      const isBowl = chef.hold?.t === 'plate' && chef.hold.k === 'bowl';
      chef.hold = null;
      this.deliver(order, dish, chef, station);
      if (!plated) return;
      if (this.level.wash && REUSABLE[this.level.container]) {
        if (isBowl) this.returningBowls.push(this.tick + RULES.returnTicks);
        else this.returning.push(this.tick + RULES.returnTicks);
      } else if (isBowl) {
        this.kitchen.cleanBowls++;
      } else {
        this.kitchen.clean++;
      }
      return;
    }
    this.emit('nope', { why: order ? 'order' : 'wrong' }, at);
  }

  /** 端著一道菜到出餐口：給等最急的客人（混合窗口＋內用關卡只配給窗口單） */
  private serve(chef: ChefState, station: Station, dish: string): void {
    const at = { seat: chef.seat, id: station.id };
    const order = this.mostUrgent(dish, Boolean(this.level.flow?.window));
    if (!order) {
      this.emit('nope', { why: 'order' }, at);
      return;
    }
    const plated = chef.hold?.t === 'plate';
    const isBowl = chef.hold?.t === 'plate' && chef.hold.k === 'bowl';
    chef.hold = null;
    this.deliver(order, dish, chef, station);
    if (!plated) return;
    // 紙袋、披薩盒和不用洗的容器：直接補回架上（碗回碗架、盤回盤架）。要洗的過一下才回到水槽並區分碗盤
    if (this.level.wash && REUSABLE[this.level.container]) {
      if (isBowl) this.returningBowls.push(this.tick + RULES.returnTicks);
      else this.returning.push(this.tick + RULES.returnTicks);
    } else if (isBowl) {
      this.kitchen.cleanBowls++;
    } else {
      this.kitchen.clean++;
    }
  }

  /** 還差這道菜的單裡，剩餘耐心最少的 */
  private mostUrgent(dish: string, windowOnly = false): OrderState | undefined {
    return this.orders
      .filter((o) => (!windowOnly || o.at === undefined) && this.wants(o, dish) >= 0)
      .sort((a, b) => (a.d ?? a.b + a.n) - (b.d ?? b.b + b.n) || a.id - b.id)[0];
  }

  /** 這張單裡第幾樣還在等這道菜；沒有就 -1 */
  private wants(order: OrderState, dish: string): number {
    return order.r.findIndex((r, i) => r === dish && !(order.got & (1 << i)));
  }

  /**
   * 送到一樣：菜價先入帳；整張單齊了才有小費，照那一刻剩下的耐心算。
   * 指名結帳的客人全部留到收錢時才入帳（docs/design/BENCHMARK.md §4.5）。
   */
  private deliver(order: OrderState, dish: string, chef: ChefState, station: Station): void {
    order.got |= 1 << this.wants(order, dish);
    order.since ??= this.tick;
    const more = order.r.filter((_, i) => !(order.got & (1 << i))).length;
    const pay = priceOf(recipeOf(dish));
    const left = order.d === null ? 1 : (order.d - this.tick + RULES.tipGraceTicks) / order.n;
    const late = this.level.serveTogether && this.tick - order.since > RULES.togetherTicks;
    const full = tipFor(priceOfOrder(order.r), left);
    const tip = more > 0 || late ? 0 : full.tip;
    if (order.named) order.held += pay;
    else this.earn(pay, 0);
    chef.stats.served++;
    this.portions++;
    const st = this.kitchen.at(station.id);
    const group = order.gid !== undefined ? this.seatedGroups.find((g) => g.gid === order.gid) : undefined;
    if (group) group.paid += pay;
    if (more === 0) {
      this.orders = this.orders.filter((o) => o !== order);
      this.served++;
      const seated = station.kind === 'table' || station.kind === 'chair';
      if (group) {
        group.served++;
        group.minLeft = Math.min(group.minLeft, left);
        if (group.served >= group.expectedOrders) {
          const isFeast = Boolean(group.feast && this.level.feast && this.feastState);
          const eatTicks = isFeast ? Math.round(this.level.feast!.eatSec * TICK_HZ) : this.eatTicks;
          const done = this.tick + eatTicks;
          group.chairs.forEach((cid, idx) => {
            const cst = this.kitchen.at(cid);
            cst.eat = done;
            cst.guest = group.ids[idx] ?? order.guest ?? order.id;
          });
          const baseTip = tipFor(group.paid, group.minLeft).tip;
          const fitBonus = group.fit ? round5(group.paid * (this.level.seating?.fitTipBonus ?? 0)) : 0;
          if (isFeast) {
            const fs = this.feastState!;
            fs.totalPaid += group.paid;
            fs.totalTip = (fs.totalTip ?? 0) + baseTip + fitBonus;
            fs.phase = 'eating';
            if (fs.course + 1 >= this.level.feast!.courses.length) {
              const feastBonus = round5(fs.totalPaid * (this.level.feast!.bonusMul - 1));
              const totalTip = fs.totalTip + feastBonus;
              if (totalTip > 0) st.tip = { pay: totalTip, d: done + RULES.tipStaysTicks };
            }
          } else {
            const totalTip = baseTip + fitBonus;
            if (totalTip > 0) st.tip = { pay: totalTip, d: done + RULES.tipStaysTicks };
          }
          this.seatedGroups = this.seatedGroups.filter((g) => g !== group);
        }
      } else if (order.curb) {
        // 機車騎士收完立刻騎走，當場收小費，不佔用餐時間也不留髒盤
        this.earn(0, tip);
      } else {
        const done = this.tick + (seated ? this.eatTicks : RULES.named.counterDelayTicks);
        if (seated) {
          st.eat = done;
          st.guest = order.guest ?? order.id;
          if (order.again) st.again = true;
        }
        if (order.named) {
          this.call = {
            id: order.id,
            ...(order.guest !== undefined && order.guest !== order.id ? { guest: order.guest } : {}),
            at: station.id,
            ...(order.stand !== undefined ? { stand: order.stand } : {}),
            seat: null,
            k: done,
            g: 0,
            on: false,
            asked: null,
            pay: order.held,
            tip,
          };
        } else if (!seated) this.earn(0, tip);
        else if (tip > 0) st.tip = { pay: tip, d: done + RULES.tipStaysTicks };
      }
    }
    // 桌邊和指名的小費還沒拿到手，畫面先不跳數字（機車騎士當場收走）
    const paid =
      order.named || (!order.curb && (station.kind === 'table' || station.kind === 'chair')) ? 0 : tip;
    this.emit(
      'serve',
      { r: dish, pay: order.named ? 0 : pay, tip: paid, mood: full.mood, more },
      { seat: chef.seat, id: station.id },
    );
  }

  private earn(pay: number, tip: number): void {
    this.score += pay + tip;
    this.lines.dishes += pay;
    this.lines.tips += tip;
  }

  // ───────── 指名結帳（docs/design/BENCHMARK.md §4.5） ─────────

  /** 這一刻去收能拿多少 */
  private worth(call: CallState): number {
    const full = call.pay + call.tip;
    const over = call.on ? this.tick - call.k - call.g - RULES.tipGraceTicks : 0;
    if (over <= 0) return full;
    const { shrinkBy, shrinkTicks, floorRatio } = RULES.named;
    const floor = Math.min(full, round5(call.pay * floorRatio));
    return Math.max(floor, full - shrinkBy * Math.ceil(over / shrinkTicks));
  }

  private settleCall(call: CallState, seat?: number): void {
    const got = this.worth(call);
    this.earn(call.pay, call.tip);
    const late = call.pay + call.tip - got;
    this.score -= late;
    this.lines.late += late;
    this.lastCall = { seat: call.asked ?? this.lastCall?.seat ?? -1, k: this.tick };
    this.call = null;
    this.emit('collect', { pay: got, late }, { seat, id: call.at });
  }

  /** 有人走到客人面前；收到錢才回傳 true */
  private collect(chef: ChefState, station: Station): boolean {
    const call = this.call!;
    const mine = call.on && (call.seat === null || call.seat === chef.seat);
    if (mine) this.settleCall(call, chef.seat);
    else this.emit('nope', { why: call.on ? 'call' : 'wait' }, { seat: chef.seat, id: station.id });
    return mine;
  }

  private stepCall(): void {
    const { call } = this;
    if (!call || this.tick < call.k) return;
    // 還沒叫，或被叫到的人斷線了：叫下一位，重新計時
    const who = call.seat === null ? null : this.chefs.get(call.seat);
    const gone = who === undefined || (who !== null && who.off !== null);
    if (!call.on || gone) this.ring(call, call.asked ?? this.lastCall?.seat ?? -1);
    else if (call.seat !== null && this.tick - call.k >= RULES.named.anyoneTicks) call.seat = null;
  }

  /** 從 after 的下一個座位開始輪流叫；走不到的人跳過，沒有人能去就開放給任何人 */
  private ring(call: CallState, after: number): void {
    const station = this.map.byId.get(call.at)!;
    const seats = [...this.chefs.values()].filter((c) => c.off === null).sort((a, b) => a.seat - b.seat);
    if (seats.length === 0) return;
    const turn = [...seats.filter((c) => c.seat > after), ...seats.filter((c) => c.seat <= after)];
    call.on = true;
    call.k = this.tick;
    call.seat = null;
    call.g = RULES.named.graceTicks;
    for (const chef of turn) {
      const plan = planToStation(this.map.grid, chef.m, station, this.tick);
      if (!plan) continue;
      call.seat = chef.seat;
      call.asked = chef.seat;
      call.g += Math.round((plan.arrive - this.tick) * RULES.named.walkMargin);
      break;
    }
    this.emit('call', null, { seat: call.seat ?? undefined, id: call.at });
  }

  /** 下一位客人要不要指名結帳：第 4 關起、兩人以上連著、一次最多一位、和上一位隔開 */
  private callsNext(now: number): boolean {
    const { fromIndex, minConnected, firstTicks, gapTicks } = RULES.named;
    if (this.level.index < fromIndex || this.online < minConnected || now < firstTicks) return false;
    if (this.call || this.orders.some((o) => o.named)) return false;
    return !this.lastCall || this.tick - this.lastCall.k >= gapTicks(this.level.index);
  }

  // ───────── 桌邊模式（docs/design/BENCHMARK.md §2.4、§4.2） ─────────

  /** 點桌子時挑出該桌要服務的座位（ENTRANCE.md §2.3） */
  private chairForTable(chef: ChefState, tableIndex: number): Station | null {
    const chairs = this.tables.filter((s) => s.kind === 'chair' && s.table === tableIndex);
    const open = chairs.filter((s) => !this.kitchen.closed(s));
    const pool = open.length > 0 ? open : chairs;
    const due = (o: OrderState) => o.d ?? o.b + o.n;
    const callChair = pool.find(
      (c) =>
        this.call?.on && this.call.at === c.id && (this.call.seat === null || this.call.seat === chef.seat),
    );
    if (callChair) return callChair;
    const bufferChair = this.buffetChair(chef.hold, pool);
    if (bufferChair) return bufferChair;
    const dish = this.kitchen.dishIn(chef.hold);
    if (dish && this.level.service !== 'buffet') {
      const match = this.orders
        .filter((o) => pool.some((c) => c.id === o.at) && this.wants(o, dish) >= 0)
        .sort((a, b) => due(a) - due(b) || a.id - b.id)[0];
      return match ? pool.find((c) => c.id === match.at)! : null;
    }
    const ask = this.orders
      .filter((o) => pool.some((c) => c.id === o.at) && o.ask)
      .sort((a, b) => due(a) - due(b) || a.id - b.id)[0];
    if (ask) return pool.find((c) => c.id === ask.at)!;
    const cleanup = pool.find((c) => {
      const st = this.kitchen.at(c.id);
      return (st.tip && st.eat === undefined) || st.dirty > 0;
    });
    return cleanup ?? pool[0]!;
  }

  /** 自助餐的大桌：拿空盤找在等盤子的人，拿飲料找缺這杯的人；端錯東西也走到人面前才知道為什麼 */
  private buffetChair(held: Item | null, pool: readonly Station[]): Station | null {
    if (this.level.service !== 'buffet' || !held || (held.t === 'plate' && held.d)) return null;
    const here = this.orders
      .filter((o) => o.buffet && pool.some((c) => c.id === o.at))
      .sort((a, b) => (a.d ?? a.b + a.n) - (b.d ?? b.b + b.n) || a.id - b.id);
    const dish = this.kitchen.dishIn(held);
    const empty = held.t === 'plate' && held.c.length === 0;
    const match = empty
      ? here.find((o) => o.buffet!.stage === 'plate')
      : (here.find(
          (o) =>
            o.buffet!.stage !== 'plate' &&
            o.buffet!.stage !== 'think' &&
            dish !== null &&
            recipeOf(dish).container === null &&
            this.wants(o, dish) >= 0,
        ) ?? here[0]);
    return match ? pool.find((c) => c.id === match.at)! : null;
  }

  /** 走到桌邊能做的事一次做完：收錢、點餐，然後上菜或收盤子 */
  private visitTable(chef: ChefState, table: Station, had: boolean): void {
    if (this.level.service === 'buffet') {
      this.visitBuffetTable(chef, table, had);
      return;
    }
    const st = this.kitchen.at(table.id);
    const at = { seat: chef.seat, id: table.id };
    const tableChairs =
      this.isPlayerSeating && this.level.seating?.ordersPerTable && table.table !== undefined
        ? this.chairsOfTable(table.table)
        : null;
    const order = tableChairs
      ? this.orders.find((o) => tableChairs.some((c) => c.id === o.at))
      : this.orders.find((o) => o.at === table.id);
    const orderStation = order?.at ? (this.map.byId.get(order.at) ?? table) : table;
    const orderSt = this.kitchen.at(orderStation.id);
    let did = this.collectTip(table, chef.seat);
    if (this.isPlayerSeating && table.table !== undefined) {
      for (const c of this.chairsOfTable(table.table)) {
        if (c.id !== table.id && this.collectTip(c, chef.seat)) did = true;
      }
    }
    if (this.call?.at === table.id && this.call.on) {
      if (this.call.seat === null || this.call.seat === chef.seat) did = this.collect(chef, table);
      else if (!order && st.dirty === 0) {
        this.collect(chef, table); // 搖頭：客人叫的是別人
        return;
      }
    }
    if (order?.ask) {
      delete order.ask;
      this.emit('ask', { r: [...order.r] }, at);
      this.soothe(order);
      did = true;
    }
    const dish = this.kitchen.dishIn(chef.hold);
    const totalDirty =
      this.isPlayerSeating && table.table !== undefined
        ? this.chairsOfTable(table.table).reduce((sum, c) => sum + this.kitchen.at(c.id).dirty, 0)
        : st.dirty;
    if (order && dish && this.wants(order, dish) >= 0) {
      orderSt.on = [...(orderSt.on ?? []), dish];
      chef.hold = null;
      this.deliver(order, dish, chef, orderStation);
    } else if (!chef.hold && totalDirty > 0) {
      if (this.isPlayerSeating && table.table !== undefined) {
        let d = 0;
        let db = 0;
        for (const c of this.chairsOfTable(table.table)) {
          const cst = this.kitchen.at(c.id);
          d += cst.dirty;
          db += cst.dirtyBowls ?? 0;
          cst.dirty = 0;
          delete cst.dirtyBowls;
        }
        chef.hold = db > 0 ? { t: 'plate', c: [], d, db } : { t: 'plate', c: [], d };
      } else {
        const db = st.dirtyBowls ?? 0;
        chef.hold = db > 0 ? { t: 'plate', c: [], d: st.dirty, db } : { t: 'plate', c: [], d: st.dirty };
        st.dirty = 0;
        delete st.dirtyBowls;
      }
      this.emit('take', {}, at);
    } else if (!did) {
      this.emit('nope', { why: order ? 'order' : had && !chef.hold ? 'taken' : 'wrong' }, at);
    }
  }

  /** 客人吃完才會留下小費 */
  private collectTip(table: Station, seat?: number): boolean {
    const st = this.kitchen.at(table.id);
    if (!st.tip || (st.eat !== undefined && seat !== undefined)) return false;
    const { pay } = st.tip;
    delete st.tip;
    this.earn(0, pay);
    this.emit('tip', { tip: pay }, { seat, id: table.id });
    return true;
  }

  private stepTables(): void {
    for (const table of this.tables) {
      const st = this.kitchen.at(table.id);
      if (st.eat !== undefined && this.tick >= st.eat) {
        delete st.eat;
        if (!st.again) delete st.guest;
        this.clearTable(st);
      }
      if (st.tip && this.tick > st.tip.d) delete st.tip;
    }
  }

  // ───────── 自助餐模式（docs/levels/drafts/classic.md §4） ─────────

  private visitBuffetTable(chef: ChefState, table: Station, had: boolean): void {
    const st = this.kitchen.at(table.id);
    const at = { seat: chef.seat, id: table.id };
    const order = this.orders.find((o) => o.at === table.id && o.buffet);
    let did = this.collectTip(table, chef.seat);
    if (this.call?.at === table.id && this.call.on) {
      if (this.call.seat === null || this.call.seat === chef.seat) did = this.collect(chef, table);
      else if (!order && st.dirty === 0) {
        this.collect(chef, table);
        return;
      }
    }
    const dirtyHeld = chef.hold?.t === 'plate' && chef.hold.d;
    if (order && chef.hold && chef.hold.t !== 'bundle' && !dirtyHeld && this.serveBuffet(chef, table, order))
      return;
    if (!chef.hold && st.dirty > 0) {
      chef.hold = { t: 'plate', c: [], d: st.dirty };
      st.dirty = 0;
      this.emit('take', {}, at);
      return;
    }
    if (!did) {
      this.emit('nope', { why: order ? 'order' : had && !chef.hold ? 'taken' : 'wrong' }, at);
    }
  }

  /**
   * 手上有東西走到自助餐客人的桌子：只收空盤（他在等盤子時）和飲料（他說要什麼以後，走開了也能放）。
   * 要他自己夾的菜不能端給他。回傳有沒有回應過了。
   */
  private serveBuffet(chef: ChefState, table: Station, order: OrderState): boolean {
    const at = { seat: chef.seat, id: table.id };
    const bf = order.buffet!;
    const held = chef.hold!;
    if (bf.stage === 'plate') {
      if (held.t === 'plate' && held.c.length === 0 && !held.d) {
        const left = (held.n ?? 1) - 1;
        chef.hold = left > 0 ? cleanStack(left) : null;
        bf.plate = true;
        chef.stats.served++;
        this.emit('put', {}, at);
        this.soothe(order);
        bf.minLeft = Math.min(bf.minLeft, this.patienceLeft(order));
        this.think(order);
      } else this.emit('nope', { why: 'plate' }, at);
      return true;
    }
    const empty = held.t === 'plate' && held.c.length === 0;
    if (empty) return false;
    if (bf.stage === 'think') {
      this.emit('nope', { why: 'thinking' }, at);
      return true;
    }
    const dish = this.kitchen.dishIn(held);
    if (dish && recipeOf(dish).container === null && this.wants(order, dish) >= 0) {
      order.got |= 1 << this.wants(order, dish);
      chef.hold = null;
      chef.stats.served++;
      stOn(this.kitchen.at(table.id), dish);
      const left = this.patienceLeft(order);
      bf.minLeft = Math.min(bf.minLeft, left);
      const more = order.r.filter((_, i) => !(order.got & (1 << i))).length;
      // 「more: 0」一單只報一次，由結算報；客人還沒回座時至少還差「坐下」這一步
      if (bf.stage === 'sit' && more === 0) this.finishBuffetOrder(order, chef.seat);
      else {
        const { mood } = tipFor(priceOfOrder(order.r), left);
        this.emit('serve', { r: dish, pay: 0, tip: 0, mood, more: Math.max(1, more) }, at);
      }
      return true;
    }
    this.emit('nope', { why: this.selfServed(order, held) ? 'self' : 'order' }, at);
    return true;
  }

  /** 手上的東西是不是這位客人要自己去夾的菜 */
  private selfServed(order: OrderState, held: Item): boolean {
    const parts = held.t === 'food' ? [held.p] : held.t === 'plate' ? held.c : held.r;
    return order.r.some((r) => {
      const rec = recipeOf(r);
      return rec.container !== null && parts.some((p) => rec.parts.includes(p));
    });
  }

  private patienceLeft(order: OrderState): number {
    if (order.d === null) return 1;
    return Math.min(1, Math.max(0, (order.d - this.tick + RULES.tipGraceTicks) / order.n));
  }

  /** 耐心重新算：這幾樣要做多久，就等多久 */
  private refill(order: OrderState, dishes: readonly string[]): void {
    const sec = patienceSeconds(orderWork(this.level, dishes), this.level, Boolean(order.hurry), this.crew);
    order.n = Math.round(sec * (order.party?.slow ?? 1) * TICK_HZ);
    order.b = this.tick;
    order.d = this.tick + order.n;
  }

  /** 想一下要吃什麼；這段時間不扣耐心 */
  private think(order: OrderState): void {
    order.buffet = {
      stage: 'think',
      plate: order.buffet!.plate,
      minLeft: order.buffet!.minLeft,
      fromTick: this.tick,
      arrive: this.tick + RULES.selfServe.thinkTicks,
    };
    order.d = null;
  }

  /** 想好了：說出要什麼，耐心從滿的開始，有要自己夾的就起身 */
  private decide(order: OrderState): void {
    this.refill(order, order.r);
    this.emit('ask', { r: [...order.r] }, { id: order.at! });
    if (this.plated(order) >= 0) this.advanceBuffetGuest(order, order.at!);
    else this.sitDown(order);
  }

  /** 第一樣還沒夾到、要他自己夾的菜；都夾到了是 -1 */
  private plated(order: OrderState): number {
    return order.r.findIndex((r, i) => !(order.got & (1 << i)) && recipeOf(r).container !== null);
  }

  /** 回到座位：東西都齊了就開動，還缺飲料就坐著等 */
  private sitDown(order: OrderState): void {
    const missing = order.r.filter((_, i) => !(order.got & (1 << i)));
    if (missing.length === 0) {
      this.finishBuffetOrder(order);
      return;
    }
    this.refill(order, missing);
    order.buffet = { stage: 'sit', plate: order.buffet!.plate, minLeft: order.buffet!.minLeft };
  }

  /** 目前已被其他去餐檯或等餐檯的客人佔用的站位格（即時從 orders 派生，防幽靈佔位） */
  private usedBuffetSpots(excludeOrderId?: number): Set<number> {
    const used = new Set<number>();
    for (const o of this.orders) {
      if (o.id === excludeOrderId) continue;
      const bf = o.buffet;
      if (bf && (bf.stage === 'walk' || bf.stage === 'wait') && bf.spot !== undefined) {
        used.add(bf.spot);
      }
    }
    return used;
  }

  /** 客人走外場地板：從座位或餐檯站位格走到另一個座位或餐檯站位格要幾個 tick */
  private guestWalkTicks(fromId: string, toId: string, fromCell?: number, toCell?: number): number {
    const a = this.map.byId.get(fromId);
    const b = this.map.byId.get(toId);
    if (!a || !b) return 1;
    return guestWalkTicksForDistance(pathDistance(guestPathBetweenCells(this.map, a, b, fromCell, toCell)));
  }

  /** 半場後入座：若新菜對應的餐檯還有未預定的舊菜，改點舊菜（classic.md §4） */
  private resolveBuffetDishes(r: string[]): string[] {
    if (this.level.service !== 'buffet' || !this.kitchen.halved) return r;
    const reserved = new Map<string, number>();
    for (const order of this.orders) {
      if (!order.buffet) continue;
      for (let i = 0; i < order.r.length; i++) {
        if (order.got & (1 << i)) continue;
        const d = order.r[i]!;
        reserved.set(d, (reserved.get(d) ?? 0) + 1);
      }
    }
    return r.map((dish) => {
      const candidate = this.map.stations.find((s) => {
        if (s.kind !== 'buffet') return false;
        const b = this.kitchen.at(s.id).buf;
        if (!b || b.next?.dish !== dish || b.stock <= 0) return false;
        const totalOld = this.map.stations.reduce((sum, st) => {
          const sb = this.kitchen.at(st.id).buf;
          return sum + (st.kind === 'buffet' && sb?.dish === b.dish ? sb.stock : 0);
        }, 0);
        return (reserved.get(b.dish) ?? 0) < totalOld;
      });
      if (!candidate) return dish;
      const oldDish = this.kitchen.at(candidate.id).buf!.dish;
      reserved.set(oldDish, (reserved.get(oldDish) ?? 0) + 1);
      return oldDish;
    });
  }

  private buffetStationFor(dish: string): Station | undefined {
    const current = this.map.stations.filter(
      (s) => s.kind === 'buffet' && this.kitchen.at(s.id).buf?.dish === dish,
    );
    if (current.length > 0) {
      return current.find((s) => (this.kitchen.at(s.id).buf?.stock ?? 0) > 0) ?? current[0];
    }
    const upcoming = this.map.stations.filter(
      (s) => s.kind === 'buffet' && this.kitchen.at(s.id).buf?.next?.dish === dish,
    );
    return upcoming.find((s) => (this.kitchen.at(s.id).buf?.stock ?? 0) > 0) ?? upcoming[0];
  }

  /** 出發去下一個要去的地方：下一道菜的餐檯，夾完了就回座位 */
  private advanceBuffetGuest(order: OrderState, fromId: string): void {
    const nextIdx = this.plated(order);
    const bf = order.buffet!;
    const fromSpot = fromId !== order.at ? bf.spot : undefined;
    let target = order.at!;
    let spot: number | undefined;
    if (nextIdx >= 0) {
      const counter = this.buffetStationFor(order.r[nextIdx]!);
      // 任何情況都不能沒夾到菜就算完成（classic.md §4）：找不到餐檯就原地等
      if (!counter) {
        order.buffet = {
          stage: 'wait',
          plate: bf.plate,
          minLeft: bf.minLeft,
          from: fromId,
          target: fromId,
          ...(bf.spot !== undefined ? { spot: bf.spot } : {}),
        };
        return;
      }
      target = counter.id;
      const fromStation = this.map.byId.get(fromId);
      const fromCells =
        fromSpot !== undefined ? [fromSpot] : fromStation ? diningBeside(this.map, fromStation) : [];
      spot = pickBuffetSpot(this.map, counter, fromCells, this.usedBuffetSpots(order.id));
    } else order.d = null;
    const walkTicks = this.guestWalkTicks(fromId, target, fromSpot, spot);
    // 問題 61：去餐檯走路變久不能偷吃耐心。耐心照舊最多扣 2.5 秒，
    // 超過的那段把截止往後延同樣長度；回座位本來就不扣（上面 d = null），
    // 進門耐心入座才起算、開門時間提早（releaseOrders），離開沒有訂單了。
    if (nextIdx >= 0 && order.d !== null) {
      order.d += Math.max(0, walkTicks - GUEST_WALK_PATIENCE_TICKS);
    }
    order.buffet = {
      stage: nextIdx >= 0 ? 'walk' : 'back',
      plate: bf.plate,
      minLeft: bf.minLeft,
      from: fromId,
      target,
      ...(spot !== undefined ? { spot } : {}),
      ...(fromSpot !== undefined ? { fromSpot } : {}),
      fromTick: this.tick,
      arrive: this.tick + walkTicks,
    };
  }

  private pickFromBuffet(order: OrderState, dishIdx: number, counterId: string): void {
    const st = this.kitchen.at(counterId);
    const buf = st.buf!;
    const dish = buf.dish;
    buf.stock--;
    order.got |= 1 << dishIdx;
    order.buffet!.minLeft = Math.min(order.buffet!.minLeft, this.patienceLeft(order));
    this.emit('pick', { r: dish }, { id: counterId });
    this.flipBuffetIfDrained(counterId);
    // 還有下一道要夾：耐心照那一道補滿
    const next = this.plated(order);
    if (next >= 0) this.refill(order, [order.r[next]!]);
    this.advanceBuffetGuest(order, counterId);
  }

  private finishBuffetOrder(order: OrderState, seat?: number): void {
    this.orders = this.orders.filter((o) => o !== order);
    this.served++;
    // 客人自己夾的菜和端過去的飲料，整張單完成時一起算（錢也是這時候入帳）
    this.portions += order.r.length;
    const totalPay = priceOfOrder(order.r);
    const full = tipFor(totalPay, order.buffet!.minLeft);
    const done = this.tick + RULES.eatTicks;
    const tableSt = this.kitchen.at(order.at!);
    tableSt.eat = done;
    tableSt.on = [...order.r];
    tableSt.guest = order.guest ?? order.id;
    if (order.again) tableSt.again = true;
    if (order.named) {
      this.call = {
        id: order.id,
        ...(order.guest !== undefined && order.guest !== order.id ? { guest: order.guest } : {}),
        at: order.at!,
        seat: null,
        k: done,
        g: 0,
        on: false,
        asked: null,
        pay: totalPay,
        tip: full.tip,
      };
    } else {
      this.earn(totalPay, 0);
      if (full.tip > 0) tableSt.tip = { pay: full.tip, d: done + RULES.tipStaysTicks };
    }
    this.emit(
      'serve',
      { r: order.r[0]!, pay: order.named ? 0 : totalPay, tip: 0, mood: full.mood, more: 0 },
      { seat, id: order.at! },
    );
  }

  private stepBuffet(): void {
    if (this.level.service !== 'buffet') return;
    // 想好了的起身；不用盤子的店坐下就開始想
    for (const order of [...this.orders]) {
      const bf = order.buffet;
      if (bf?.stage === 'think' && this.tick >= (bf.arrive ?? 0)) this.decide(order);
    }
    // 走到了餐檯前
    for (const order of this.orders) {
      const bf = order.buffet;
      if (bf?.stage !== 'walk' || this.tick < (bf.arrive ?? 0)) continue;
      bf.stage = 'wait';
      delete bf.fromSpot;
      delete bf.fromTick;
      delete bf.arrive;
    }
    // 站在餐檯前等菜的人，最急的先夾
    const waiting = this.orders
      .filter((o) => o.buffet?.stage === 'wait')
      .sort((a, b) => (a.d ?? a.b + a.n) - (b.d ?? b.b + b.n) || a.id - b.id);
    for (const order of waiting) {
      const bf = order.buffet!;
      const nextIdx = this.plated(order);
      if (nextIdx < 0) {
        this.advanceBuffetGuest(order, bf.target ?? order.at!);
        continue;
      }
      let wanted = order.r[nextIdx]!;
      const here = bf.target ? this.kitchen.at(bf.target).buf : undefined;
      if (!here || (here.dish !== wanted && here.next?.dish !== wanted)) {
        const alt = this.buffetStationFor(wanted);
        // 換了一格餐檯：走過去
        if (alt && alt.id !== bf.target) this.advanceBuffetGuest(order, bf.target ?? order.at!);
        continue;
      }
      if (here.stock <= 0) {
        // 同一道菜別格有貨就換過去
        const alt = this.buffetStationFor(wanted);
        if (alt && alt.id !== bf.target && (this.kitchen.at(alt.id).buf?.stock ?? 0) > 0)
          this.advanceBuffetGuest(order, bf.target!);
        continue;
      }
      if (here.dish !== wanted) wanted = order.r[nextIdx] = here.dish;
      this.pickFromBuffet(order, nextIdx, bf.target!);
    }
    // 夾完走回座位
    for (const order of [...this.orders]) {
      const bf = order.buffet;
      if (bf?.stage === 'back' && this.tick >= (bf.arrive ?? 0)) this.sitDown(order);
    }
  }

  private flipBuffetIfDrained(stationId: string): void {
    const st = this.kitchen.at(stationId);
    const buf = st.buf;
    if (!buf?.next || buf.stock > 0) return;
    const oldDish = buf.dish;
    const next = buf.next;
    st.buf = { dish: next.dish, stock: 0, cap: next.cap };
    this.remapBuffetDish(oldDish, next.dish);
  }

  private remapBuffetDish(oldDish: string, newDish: string): void {
    const hasOldStock = this.map.stations.some((s) => {
      const b = this.kitchen.at(s.id).buf;
      return b?.dish === oldDish && b.stock > 0;
    });
    if (hasOldStock) return;
    for (const order of this.orders) {
      if (!order.buffet) continue;
      let changed = false;
      for (let i = 0; i < order.r.length; i++) {
        if (!(order.got & (1 << i)) && order.r[i] === oldDish) {
          order.r[i] = newDish;
          changed = true;
        }
      }
      if (changed && (order.buffet.stage === 'walk' || order.buffet.stage === 'wait')) {
        const nextIdx = order.r.findIndex(
          (r, i) => !(order.got & (1 << i)) && recipeOf(r).container !== null,
        );
        if (nextIdx >= 0) {
          const counter = this.buffetStationFor(order.r[nextIdx]!);
          if (counter && counter.id !== order.buffet.target) {
            if (order.buffet.stage === 'wait') {
              this.advanceBuffetGuest(order, order.buffet.target ?? order.at!);
            } else {
              const fromId = order.buffet.from ?? order.at!;
              const fromStation = this.map.byId.get(fromId);
              const fromCells =
                order.buffet.fromSpot !== undefined
                  ? [order.buffet.fromSpot]
                  : fromStation
                    ? diningBeside(this.map, fromStation)
                    : [];
              const spot = pickBuffetSpot(this.map, counter, fromCells, this.usedBuffetSpots(order.id));
              const walkTicks = this.guestWalkTicks(fromId, counter.id, order.buffet.fromSpot, spot);
              order.buffet.target = counter.id;
              if (spot !== undefined) order.buffet.spot = spot;
              order.buffet.arrive = (order.buffet.fromTick ?? this.tick) + walkTicks;
            }
          }
        }
      }
    }
  }

  /** 客人不吃了：桌上的菜變成用過的容器 */
  private clearTable(st: StationState): void {
    const on = st.on ?? [];
    const bowls =
      this.level.service === 'buffet' ? 0 : on.filter((r) => recipeOf(r).container === 'bowl').length;
    const plates =
      this.level.service === 'buffet'
        ? this.level.guestPlate && on.some((r) => recipeOf(r).container !== null)
          ? 1
          : 0
        : on.filter((r) => {
            const c = recipeOf(r).container;
            return c !== null && c !== 'bowl';
          }).length;
    delete st.on;
    if (this.level.wash && REUSABLE[this.level.container]) {
      st.dirty += plates + bowls;
      if (bowls > 0) st.dirtyBowls = (st.dirtyBowls ?? 0) + bowls;
    } else {
      this.kitchen.clean += plates;
      this.kitchen.cleanBowls += bowls;
    }
  }

  /** 空桌：沒有客人（含正在走進來的）、小費和盤子也收走了。輪流坐，不會老是同一張 */
  private freeTable(order: number): Station | null {
    const taken = (t: Station) =>
      this.orders.some((o) => o.at === t.id) ||
      this.arrivals.some((a) => a.at === t.id) ||
      this.call?.at === t.id;
    // 要續點的客人吃完了：下一張單就是他的，桌上還有盤子也沒關係
    const again = this.tables.find((t) => {
      const st = this.kitchen.at(t.id);
      return st.again && st.eat === undefined && !taken(t);
    });
    if (again) return again;
    const n = this.tables.length;
    const kept = this.party.now?.table; // 預告要給整桌客人的那一桌
    for (let i = 0; i < n; i++) {
      const table = this.tables[(order + i) % n]!;
      if (kept !== undefined && table.table === kept) continue;
      if (this.isClean(table) && !taken(table) && !this.kitchen.closed(table)) return table;
    }
    return null;
  }

  /** 沒有人在吃，盤子和小費也收走了 */
  private isClean(table: Station): boolean {
    const st = this.kitchen.at(table.id);
    return !(st.again || st.eat !== undefined || st.dirty > 0 || st.tip !== undefined);
  }

  // ───────── 半場變化 ─────────

  private get halfAt(): number | null {
    const { change } = this.level;
    return change ? this.start + change.atSec * TICK_HZ : null;
  }

  private stepHalf(): void {
    if (this.kitchen.halved || this.halfAt === null || this.tick < this.halfAt) return;
    this.kitchen.halved = true;
    if (this.level.change?.buffet) {
      for (const [slot, nextDef] of Object.entries(this.level.change.buffet)) {
        for (const s of this.map.stations) {
          if (s.kind !== 'buffet' || s.slot !== slot) continue;
          const st = this.kitchen.at(s.id);
          if (!st.buf) continue;
          if (st.buf.stock === 0) {
            const oldDish = st.buf.dish;
            st.buf = { dish: nextDef.dish, stock: 0, cap: nextDef.cap };
            this.remapBuffetDish(oldDish, nextDef.dish);
          } else {
            st.buf.next = { dish: nextDef.dish, cap: nextDef.cap };
          }
        }
      }
    }
    this.emit('half', null, {});
  }

  // ───────── 需要站著的工作 ─────────

  private leaveJob(chef: ChefState): void {
    const id = chef.job;
    if (!id) return;
    chef.job = null;
    this.syncWork(id);
  }

  /** 依「現在有沒有人在做」讓進度前進或停住 */
  private syncWork(id: string): void {
    const st = this.kitchen.at(id);
    if (!st.w) return;
    const busy = [...this.chefs.values()].some((c) => c.job === id && (RULES.autoWork || c.acting));
    if (busy && st.w.k === undefined) st.w.k = this.tick;
    if (!busy && st.w.k !== undefined) {
      st.w = { d: Math.min(st.w.n, st.w.d + this.tick - st.w.k), n: st.w.n };
    }
  }

  private stepWork(): void {
    for (const [id, st] of this.kitchen.state) {
      const w = st.w;
      if (!w || w.k === undefined || w.d + this.tick - w.k < w.n) continue;
      const workers = [...this.chefs.values()].filter((c) => c.job === id);
      const seat = workers[0]?.seat;
      st.w = null;
      if (st.fire) {
        st.fire = false;
        for (const c of workers) c.stats.fires++;
        this.emit('out', null, { seat, id });
      } else if (st.i?.t === 'food') {
        const station = this.map.byId.get(id);
        const nextP = station?.kind === 'assemble' ? `${st.i.p}~` : `${st.i.p}+`;
        st.i = { t: 'food', p: nextP };
        if (workers[0]) workers[0].stats.cut++;
        this.emit('cut', { p: st.i.p }, { seat, id });
      } else if (st.i?.t === 'plate' && !st.i.d && st.i.c.length === 1) {
        const station = this.map.byId.get(id);
        const cut = station?.kind === 'assemble' ? `${st.i.c[0]!}~` : `${st.i.c[0]!}+`;
        st.i = { ...st.i, c: [cut] };
        if (workers[0]) workers[0].stats.cut++;
        this.emit('cut', { p: cut }, { seat, id });
      } else if (st.dirty > 0) {
        st.dirty--;
        if (st.dirtyBowls && st.dirtyBowls > 0) {
          st.dirtyBowls--;
          if (st.dirtyBowls === 0) delete st.dirtyBowls;
          st.doneBowls = (st.doneBowls ?? 0) + 1;
        } else {
          st.done = (st.done ?? 0) + 1;
        }
        if (workers[0]) workers[0].stats.washed++;
        this.emit('washed', null, { seat, id });
        if (st.dirty > 0) {
          st.w = { d: 0, n: RULES.washTicks, k: this.tick };
          continue;
        }
        // 整疊洗完：直接拿在洗的人手上，要放哪裡自己決定；混合時先拿盤子，碗留在水槽
        const washer = workers[0];
        if (washer && !washer.hold) {
          if (st.done) {
            washer.hold = cleanStack(st.done);
            delete st.done;
          } else if (st.doneBowls) {
            washer.hold = cleanStack(st.doneBowls, 'bowl');
            delete st.doneBowls;
          }
        }
      }
      for (const c of workers) c.job = null;
    }
  }

  // ───────── 爐火 ─────────

  private stepHeat(): void {
    for (const station of this.map.stations) {
      if (station.kind !== 'stove') continue;
      const st = this.kitchen.at(station.id);
      if (st.cook?.k === undefined || st.fire) continue;
      const process = station.item as Process;
      const over = this.tick - st.cook.k - cookTicks(process);
      const at = { id: station.id };
      if (over === 0) this.emit('cooked', null, at);
      if (process === 'pour') continue;
      if (over === RULES.warnTicks) this.emit('warn', null, at);
      else if (over === RULES.burnTicks) this.chargeBurnt(cookedPart(process, st.cook.p), station.id);
      else if (this.level.fire && over >= RULES.burnTicks + RULES.fireTicks) {
        // 滅了火鍋子也清空了
        st.cook = null;
        st.fire = true;
        st.w = { d: 0, n: RULES.douseTicks };
        this.emit('fire', null, at);
      }
    }
  }

  /** 扣分，回傳實際扣到的（總分不低於 0） */
  private deduct(points: number): number {
    const next = Math.max(RULES.scoreFloor, this.score - points);
    const taken = this.score - next;
    this.score = next;
    return taken;
  }

  /** 這張單還沒送到的菜裡，有沒有用到這份料 */
  private needs(order: OrderState, part: string): boolean {
    return order.r.some((r, i) => !(order.got & (1 << i)) && recipeOf(r).parts.includes(part));
  }

  private chargeBurnt(part: string, id: string): void {
    this.lines.burnt += this.deduct(RULES.burntPenalty);
    const waiting = this.orders.filter((o) => this.needs(o, part)).map((o) => o.id);
    if (waiting.length > 0) this.credits.push({ part, orders: waiting });
    this.emit('burnt', { pay: -RULES.burntPenalty }, { id });
  }

  // ───────── 會動的地形 ─────────

  private stepTerrain(): void {
    if (!this.terrain.dynamic) return;
    this.ground = this.terrain.advance(this.ground, this.tick);
    if (!this.terrain.update(this.ground, this.tick)) return;
    // 地形變了：路還通就照走，不通就重新找路，被壓到的人先移到旁邊
    const { grid } = this.map;
    for (const chef of this.chefs.values()) {
      if (chef.job) {
        const station = this.map.byId.get(chef.job)!;
        const here = cellAt(grid, chef.m, this.tick);
        if (!standCells(grid, station.cell).some((s) => s.cell === here)) this.leaveJob(chef);
      }
      if (pathClear(grid, chef.m, this.tick)) continue;
      const goal = chef.goal;
      if (goal && this.interact(chef.seat, goal.id, this.tick)) continue;
      const path = chef.m.w?.p;
      const x = path ? path[path.length - 2]! : chef.m.x;
      const y = path ? path[path.length - 1]! : chef.m.y;
      this.move(chef.seat, cellOf(grid, Math.round(x / Q), Math.round(y / Q)), this.tick);
    }
  }

  /** 小門兩側只要有一側沒有人在，就打開並保持打開，剩下的人才玩得下去 */
  private openDoorIfStranded(): void {
    if (this.ground.door || !this.map.stations.some((s) => s.kind === 'door')) return;
    const active = [...this.chefs.values()].filter((c) => c.off === null);
    if (active.length === 0) return;
    const cells = active.map((c) => cellAt(this.map.grid, c.m, this.tick));
    const everywhere = this.map.stations.every(
      (s) =>
        s.kind === 'door' ||
        standCells(this.map.grid, s.cell).length === 0 ||
        cells.some((c) => canReach(this.map, c, s)),
    );
    if (!everywhere) this.ground = { ...this.ground, door: 1 };
  }

  // ───────── 輸送帶 ─────────

  private beltNext(station: Station): Station | null {
    const x = station.x + FACING_DX[station.dir ?? 1];
    const y = station.y + FACING_DY[station.dir ?? 1];
    if (!inGrid(this.map.grid, x, y)) return null;
    const next = this.map.byCell.get(cellOf(this.map.grid, x, y));
    return next && (next.kind === 'belt' || next.kind === 'counter') ? next : null;
  }

  private stepBelts(): void {
    if (this.tick % RULES.beltTicks !== 0) return;
    const belts = this.map.stations.filter((s) => s.kind === 'belt' && this.kitchen.at(s.id).i);
    if (belts.length === 0) return;
    // 前面空著，或前面的東西這一輪也會往前走，才能前進；繞成一圈的輸送帶會整圈一起動
    const verdict = new Map<string, boolean>();
    const claimed = new Set<string>();
    const canMove = (s: Station): boolean => {
      const known = verdict.get(s.id);
      if (known !== undefined) return known;
      verdict.set(s.id, true);
      const next = this.beltNext(s);
      const ok =
        next !== null &&
        !claimed.has(next.id) &&
        (this.kitchen.at(next.id).i === null || (next.kind === 'belt' && canMove(next)));
      if (ok) claimed.add(next.id);
      verdict.set(s.id, ok);
      return ok;
    };
    const moves = belts
      .filter(canMove)
      .map((s) => ({ to: this.beltNext(s)!, item: this.kitchen.at(s.id).i! }));
    for (const s of belts) if (verdict.get(s.id)) this.clearBelt(s);
    for (const { to, item } of moves) {
      const st = this.kitchen.at(to.id);
      st.i = item;
      st.m = this.tick;
    }
  }

  private clearBelt(station: Station): void {
    const st = this.kitchen.at(station.id);
    st.i = null;
    delete st.m;
  }

  /** 伸手時東西剛好被帶到下一格：還是讓他拿到，不要求玩家抓毫秒 */
  private reachOnBelt(chef: ChefState, station: Station): Station {
    if (station.kind !== 'belt' || chef.hold || this.kitchen.at(station.id).i) return station;
    const next = this.beltNext(station);
    const moved = next ? this.kitchen.at(next.id) : null;
    return next && moved?.i && moved.m !== undefined && this.tick - moved.m < RULES.beltTicks
      ? next
      : station;
  }

  // ───────── 盤子、訂單、計時 ─────────

  private stepPlates(): void {
    while (this.returning.length > 0 && this.tick >= this.returning[0]!) {
      this.returning.shift();
      this.kitchen.toSink(1);
    }
    while (this.returningBowls.length > 0 && this.tick >= this.returningBowls[0]!) {
      this.returningBowls.shift();
      this.kitchen.toSink(1, 1);
    }
  }

  private get online(): number {
    let n = 0;
    for (const c of this.chefs.values()) if (c.off === null) n++;
    return n;
  }

  /** 隊友斷線超過寬限時間，正在補償 */
  private get shorthanded(): boolean {
    return this.shortSince !== null && this.tick - this.shortSince >= RULES.compensateTicks;
  }

  /** 目前適用的人數：平常照開始時的人數，補償中照在線人數 */
  private get pace(): number {
    return this.shorthanded ? Math.max(1, this.online) : this.crew;
  }

  /** 隊友斷線的補償：出單變慢、星線往「一開始就少人」的那組靠（docs/design/BENCHMARK.md §5.3、ADR-0029） */
  private stepShorthanded(): void {
    if (this.online >= this.crew) this.shortSince = null;
    else this.shortSince ??= this.tick;
    if (!this.shorthanded) return;
    const lost = 1 - RULES.power(this.pace) / RULES.power(this.crew);
    this.queue.shift += lost;
    this.addShort(1);
    // 超過新上限的訂單，先取消剛開門還在走的，再處理最晚入座的，不扣分（帶位關依整組計算，不拆散同桌）
    if (this.isPlayerSeating) return;
    while (this.orders.length + this.arrivals.length > this.mostGuests()) {
      if (this.arrivals.length > 0) {
        const latest = this.arrivals.reduce((a, b) => (b.id > a.id ? b : a));
        this.arrivals = this.arrivals.filter((a) => a !== latest);
        continue;
      }
      const last = this.orders.reduce((a, b) => (b.b > a.b || (b.b === a.b && b.id > a.id) ? b : a));
      this.dismiss(last);
      this.emit('leave', { r: last.r }, last.at ? { id: last.at } : {});
    }
  }

  /** 場上最多幾位客人。整桌客人本來就會超過平常的上限，還在的時候不能因此被請走 */
  private mostGuests(): number {
    const group = [...this.orders, ...this.arrivals].find((o) => o.party)?.party;
    const def = group && this.level.party?.[group.i];
    const usual = RULES.limit(this.pace);
    if (!def) return usual;
    return Math.max(usual, RULES.party.size(def.size, this.pace) + RULES.party.othersMax(this.pace));
  }

  private addShort(ticks: number): void {
    this.short[this.pace] = (this.short[this.pace] ?? 0) + ticks;
  }

  /**
   * 櫃檯關的空站位：有外帶窗口的關卡，站位表就是排隊順序（第一個在出餐口正前方），挑最前面的空位；
   * 其他櫃檯關挑離門最遠的。先避開等結帳的客人，全滿才退回照舊不減少客人
   */
  private freeStand(): number | undefined {
    const { lane, stand, window } = this.level;
    if (!lane || !stand) return undefined;
    const pick = (taken: ReadonlySet<number>): number | undefined =>
      window?.length ? firstFree(stand.length, taken) : farthestFreeStand(lane, stand, taken);
    const used = new Set<number>();
    for (const o of this.orders) if (o.stand !== undefined) used.add(o.stand);
    for (const a of this.arrivals) if (a.stand !== undefined) used.add(a.stand);
    if (this.call?.stand !== undefined && !used.has(this.call.stand)) {
      const withCall = new Set(used);
      withCall.add(this.call.stand);
      const preferred = pick(withCall);
      if (preferred !== undefined) return preferred;
    }
    return pick(used);
  }

  /** 外帶排隊：前面的人走了，後面照原本順序往前補。等結帳的客人留在原地（問題 86） */
  private closeUpQueue(): void {
    const { window, stand } = this.level;
    if (!window?.length || !stand) return;
    const queue = [...this.orders, ...this.arrivals]
      .filter((o): o is typeof o & { stand: number } => o.stand !== undefined)
      .sort((a, b) => a.stand - b.stand || a.id - b.id);
    const taken = new Set<number>();
    if (this.call?.stand !== undefined) taken.add(this.call.stand);
    for (const guest of queue) {
      const next = firstFree(stand.length, taken);
      if (next === undefined || next > guest.stand) {
        taken.add(guest.stand);
        continue;
      }
      guest.stand = next;
      taken.add(next);
    }
  }

  private get hasEntrance(): boolean {
    if (this.tables.length > 0) return this.map.entrance !== undefined;
    return this.level.lane !== undefined && this.level.stand !== undefined;
  }

  /** 客人從門走到座位／站位需要的 tick */
  private guestEntranceTicks(seat: Station | null, stand: number | undefined): number {
    if (seat && this.map.entrance !== undefined) {
      let ticks = this.chairWalkTicks.get(seat.id);
      if (ticks === undefined) {
        ticks = guestWalkTicksForDistance(pathDistance(guestPathToChair(this.map, seat)));
        this.chairWalkTicks.set(seat.id, ticks);
      }
      return ticks;
    }
    if (stand !== undefined && this.level.lane && this.level.stand) {
      let ticks = this.standWalkTicks.get(stand);
      if (ticks === undefined) {
        ticks = guestWalkTicksForDistance(
          pathDistance(
            guestPathToStand(this.level.lane, this.level.stand[stand]!, this.level.standFrom?.[stand]),
          ),
        );
        this.standWalkTicks.set(stand, ticks);
      }
      return ticks;
    }
    return 0;
  }

  /** 沒等齊就離開：指名的客人照付已經送到的，桌上的菜變成用過的盤子 */
  private dismiss(order: OrderState): void {
    this.orders = this.orders.filter((o) => o !== order);
    if (order.held > 0) this.earn(order.held, 0);
    if (order.buffet && order.at) {
      const st = this.kitchen.at(order.at);
      delete st.on;
      if (order.buffet.plate) {
        if (this.level.wash && REUSABLE[this.level.container]) st.dirty += 1;
        else this.kitchen.clean += 1;
      }
      return;
    }
    if (order.at && !order.curb) this.clearTable(this.kitchen.at(order.at));
  }

  private stepOrders(): void {
    // 先讓走到座位的客人入座：耐心從這一刻開始算（ENTRANCE.md §3）
    if (this.arrivals.length > 0) {
      const due = this.arrivals.filter((a) => this.tick >= a.seat).sort((a, b) => a.id - b.id);
      if (due.length > 0) {
        const done = new Set(due);
        this.arrivals = this.arrivals.filter((a) => !done.has(a));
        for (const a of due) {
          if (a.group) {
            const r = a.group.dishes ?? (a.group.dish ? [a.group.dish] : null);
            if (!r) continue;
            const sg = this.seatedGroups.find((g) => g.gid === a.group!.gid);
            this.orders.push({
              id: a.id,
              r: [...r],
              got: 0,
              b: a.group.b,
              d: a.group.d,
              n: a.group.n,
              held: 0,
              at: a.at,
              gid: a.group.gid,
              ...(sg?.feast ? { feast: true as const } : {}),
            });
            this.emit('order', { r: [...r] }, a.at ? { id: a.at } : {});
          } else this.seatGuest(a.id, a.at, a.stand, a.party);
        }
      }
    }
    const missedGroups = new Set<number>();
    for (const order of [...this.orders]) {
      // 多留一點點時間，讓網路差的人在邊界上不吃虧
      if (order.d === null || this.tick <= order.d + RULES.tipGraceTicks) continue;
      if (order.gid !== undefined && missedGroups.has(order.gid)) {
        this.dismiss(order);
        continue;
      }
      let timedOutGroup: SeatedGroupState | undefined;
      if (order.gid !== undefined) {
        missedGroups.add(order.gid);
        timedOutGroup = this.seatedGroups.find((g) => g.gid === order.gid);
        this.seatedGroups = this.seatedGroups.filter((g) => g.gid !== order.gid);
      }
      this.dismiss(order);
      if (timedOutGroup) {
        if (timedOutGroup.feast && this.feastState) this.feastState.phase = 'done';
        // 整組逾時：同一桌所有椅子上已上的菜都要轉成髒碗盤，鎖住桌子且碗盤總數守恆
        for (const cid of timedOutGroup.chairs) {
          const cst = this.kitchen.at(cid);
          delete cst.eat;
          delete cst.again;
          delete cst.guest;
          this.clearTable(cst);
        }
      }
      this.missed++;
      // 這位客人在等的東西剛才燒焦、已經扣過分：同一個失誤合計不超過上限
      const paid = this.credits.findIndex((c) => c.orders.includes(order.id) && this.needs(order, c.part));
      if (paid >= 0) this.credits.splice(paid, 1);
      const pay =
        paid >= 0
          ? Math.min(RULES.leavePenalty, RULES.maxPenaltyPerMistake - RULES.burntPenalty)
          : RULES.leavePenalty;
      this.lines.left += this.deduct(pay);
      this.emit('miss', { r: order.r, pay: 0 - pay }, order.at ? { id: order.at } : {});
    }
    if (this.isPlayerSeating) {
      this.stepSeating();
      return;
    }
    this.stepParty();
    this.releaseOrders();
  }

  /** 帶位模式：候位耐心倒數、出新客組、1 人組自動坐空的 1 人桌 */
  private stepSeating(): void {
    const seating = this.level.seating;
    const groupWeights = groupsForCrew(seating, this.crew);
    if (seating?.mode !== 'player' || !seating.host?.length || !groupWeights) return;
    const queueMax = seating.queueMax ?? 0;
    const maxGroupsList = seating.maxGroups ?? [];
    const queuePatience = seating.queuePatience ?? {};
    for (const g of [...this.hostQueue]) {
      if (this.tick <= g.d + RULES.tipGraceTicks) continue;
      this.hostQueue = this.hostQueue.filter((x) => x !== g);
      if (g.feast && this.feastState) this.feastState.phase = 'done';
      this.missed++;
      this.lines.left += this.deduct(RULES.leavePenalty);
      const spot = seating.host[g.slot] ?? seating.host[0]!;
      this.emit(
        'miss',
        { r: g.dishes, pay: -RULES.leavePenalty },
        { id: `s${cellOf(this.map.grid, spot[0], spot[1])}` },
      );
    }
    this.stepEscort();
    const now = this.tick - this.start;
    if (this.tick < this.nextArrivalTick || this.tooLate(now)) return;
    if (this.hostQueue.length >= queueMax) {
      this.nextArrivalTick = this.tick + TICK_HZ;
      return;
    }
    const maxGroups = maxGroupsList[Math.min(Math.max(this.pace, 1), maxGroupsList.length) - 1] ?? 6;
    const busyTables = (this.level.tables ?? []).filter((_, tid) => this.tableStatus(tid) === 'busy').length;
    const presentGroups = this.hostQueue.length + busyTables;
    if (presentGroups >= maxGroups) {
      this.nextArrivalTick = this.tick + TICK_HZ;
      return;
    }
    // 候位區已有一組「所有空桌（含髒桌）都坐不下」時，暫停出新組
    const freeAny = (this.level.tables ?? [])
      .map((t, tid) => ({ seats: t.seats ?? this.chairsOfTable(tid).length, status: this.tableStatus(tid) }))
      .filter((t) => t.status !== 'busy');
    if (this.hostQueue.some((g) => !freeAny.some((t) => t.seats >= g.sz))) {
      this.nextArrivalTick = this.tick + TICK_HZ;
      return;
    }

    const soloRelief = this.level.soloRelief === true && this.crew === 1;
    let sz = this.drawGroupSize(groupWeights, soloRelief);
    // 6 人組同時最多 1 組；6 人桌有人或被辦桌預訂時改出 4 人組
    if (sz >= 6) {
      const sixPresent = this.hostQueue.some((g) => g.sz >= 6) || this.seatedGroups.some((g) => g.sz >= 6);
      const sixTables = (this.level.tables ?? [])
        .map((t, tid) => ({ tid, seats: t.seats ?? this.chairsOfTable(tid).length }))
        .filter((t) => t.seats >= 6);
      const sixBusy =
        sixTables.length > 0 &&
        sixTables.every((t) => this.tableStatus(t.tid) === 'busy' || t.tid === this.feastReservedTid);
      if (sixPresent || sixBusy || this.feastReservedTid !== null) sz = 4;
    }

    const cycle =
      this.kitchen.halved && this.level.change?.orderCycle ? this.level.change.orderCycle : this.level.cycle;
    const opts = seating.ordersPerTable?.[String(sz)];
    const dishCount = opts && opts.length > 0 ? opts[Math.floor(this.nextRand() * opts.length)]! : sz;
    const dishes = Array.from(
      { length: dishCount },
      () => cycle[Math.floor(this.nextRand() * cycle.length)]![0]!,
    );
    const basePat = simPatience(this.level.sim?.patienceSec, this.crew, 105);
    const patMul =
      (soloRelief ? 1.3 : 1) * (sz === 1 ? (queuePatience['1'] ?? 1.4) : (queuePatience.other ?? 1));
    const n = Math.round(basePat * patMul * TICK_HZ);
    const gid = this.nextGroupId++;

    const usedSlots = new Set(this.hostQueue.map((g) => g.slot));
    const slot = seating.host.findIndex((_, i) => !usedSlots.has(i));
    const hostIdx = Math.max(slot, 0);
    const hostGroup: HostGroupState = {
      gid,
      sz,
      slot: hostIdx,
      b: this.tick,
      d: this.tick + n,
      n,
      dishes,
    };

    const ivMap = this.level.sim?.arrivalIntervalSec ?? {};
    const baseInterval = ivMap[String(this.crew)] ?? ivMap['2'] ?? 25;
    const feastMul =
      this.level.feast &&
      this.feastState &&
      (this.feastState.phase === 'queued' ||
        this.feastState.phase === 'seated' ||
        this.feastState.phase === 'eating' ||
        this.feastState.phase === 'dirty')
        ? this.level.feast.regularIntervalMulWhileActive
        : 1;
    const interval = baseInterval * (soloRelief ? 1.2 : 1) * feastMul;
    const jitter = 0.7 + 0.6 * this.nextRand();
    this.nextArrivalTick = this.tick + Math.max(TICK_HZ * 3, Math.round(interval * jitter * TICK_HZ));

    // 1 人組：有空的乾淨 1 人桌時自動入座（挑離門最近的）
    if (sz === 1) {
      const soloTable = (this.level.tables ?? [])
        .map((t, tid) => ({
          tid,
          seats: t.seats ?? this.chairsOfTable(tid).length,
          chairs: this.chairsOfTable(tid),
        }))
        .filter((t) => t.seats === 1 && this.tableStatus(t.tid) === 'free' && t.chairs.length > 0)
        .sort(
          (a, b) =>
            this.guestEntranceTicks(a.chairs[0]!, undefined) -
            this.guestEntranceTicks(b.chairs[0]!, undefined),
        )[0];
      if (soloTable && this.map.entrance) {
        this.assignGroupToTable(hostGroup, soloTable.tid, soloTable.chairs, this.map.entrance.cell, true);
        return;
      }
    }
    this.hostQueue.push(hostGroup);
  }

  private drawGroupSize(weights: Readonly<Record<string, number>>, soloRelief: boolean): number {
    const entries = Object.entries(weights).map(([k, w]) => {
      const sz = Number(k);
      return [sz, sz >= 5 && soloRelief ? w * 0.5 : w] as const;
    });
    const total = entries.reduce((sum, [, w]) => sum + w, 0);
    let r = this.nextRand() * total;
    for (const [sz, w] of entries) {
      r -= w;
      if (r <= 0) return sz;
    }
    return entries[entries.length - 1]![0];
  }

  // ───────── 整桌客人一起到（docs/design/BENCHMARK.md §4.6） ─────────

  /** 目前可用來給整桌客人坐的空椅子 */
  private partyFreeChairs(table: number): Station[] {
    return this.tables.filter(
      (t) =>
        t.table === table &&
        this.isClean(t) &&
        !this.kitchen.closed(t) &&
        this.call?.at !== t.id &&
        !this.orders.some((o) => o.at === t.id) &&
        !this.arrivals.some((a) => a.at === t.id),
    );
  }

  /** 這張大桌上是否真的有髒盤需要收（不含還在點餐、用餐或場上其他客人太多） */
  private partyTableHasDirty(table: number): boolean {
    return this.tables.some(
      (t) => t.table === table && !this.kitchen.closed(t) && this.kitchen.at(t.id).dirty > 0,
    );
  }

  /** 先預告並留桌，時間到、桌子空了才開門，一位接一位走進來 */
  private stepParty(): void {
    const defs = this.level.party;
    if (!defs) return;
    const rules = RULES.party;
    const p = this.party;
    if (p.gone && this.tick >= p.gone.until) delete p.gone;
    if (!p.now) {
      const def = defs[p.next];
      const due = def ? this.start + Math.round(def.atSec * TICK_HZ) : 0;
      if (!def || this.tick < due - rules.holdTicks) return;
      p.now = { i: p.next++, table: def.table, size: 0, warned: null, due, door: null, came: 0 };
    }

    const now = p.now;
    const giveUp = () => {
      if (now.warned !== null) {
        p.gone = {
          i: now.i,
          table: now.table,
          size: now.size,
          k0: now.warned,
          k1: now.due,
          until: this.tick + 4 * TICK_HZ,
        };
      }
      p.now = null; // 桌子一直空不出來：不來了，名額還給平常的客人
    };
    const chairs = this.tables.filter((t) => t.table === now.table && !this.kitchen.closed(t));
    if (!now.door) {
      // 留桌之後，那一桌的客人吃完就走，不再點第二輪；不然桌子空不出來
      for (const t of chairs) delete this.kitchen.at(t.id).again;
      // 開門前有人斷線或回來，來幾位就跟著改
      if (now.warned !== null) now.size = Math.min(chairs.length, rules.size(defs[now.i]!.size, this.pace));
    }
    if (now.warned === null) {
      if (this.tick < now.due - rules.warnTicks) return;
      now.size = Math.min(chairs.length, rules.size(defs[now.i]!.size, this.pace));
      now.warned = this.tick;
      if (now.size === 0) {
        p.now = null;
        return;
      }
      const { i, table, size, due } = now;
      this.emit('party', { party: i, table, size, open: due }, { id: chairs[0]!.id });
    }

    if (!now.door) {
      if (this.tick < now.due) return;
      const left = this.start + this.length - this.tick;
      if (this.tick >= now.due + rules.giveUpTicks || left < rules.lastEntryTicks) {
        giveUp();
        return;
      }
      const others = this.orders.length + this.arrivals.length;
      const free = this.partyFreeChairs(now.table);
      if (free.length < now.size || others > rules.othersMax(this.pace)) return;
      const q = this.queue;
      const half = this.kitchen.halved ? 1 : 0;
      const menu = partyMenu(cycleOf(this.level, half, this.pace), q.taken[half]).map((r) => [...r]);
      const seats = free.slice(0, now.size);
      // 最後坐下的那一位也要有時間做完，不然整桌都不來了
      const lastSeat = Math.max(
        ...seats.map((t, n) => n * rules.doorGapTicks + this.guestEntranceTicks(t, undefined)),
      );
      const work = Math.max(...menu.map((r) => orderWork(this.level, r))) * TICK_HZ;
      if (left < lastSeat + work) {
        giveUp();
        return;
      }
      now.door = { k: this.tick, first: q.next, chairs: seats.map((t) => t.id), menu };
      // 用掉接下來的名額：這一波之後會空一陣子，整關的總人數不變
      q.next += now.size;
      q.taken[half] += menu.length;
    }

    const { k, first, chairs: seats, menu } = now.door;
    while (now.came < now.size && this.tick >= k + now.came * rules.doorGapTicks) {
      const n = now.came++;
      const seat = this.map.byId.get(seats[n]!)!;
      const at = this.tick + this.guestEntranceTicks(seat, undefined);
      const id = first + n;
      const guest = { id, at: seat.id, open: this.tick, seat: at };
      this.arrivals.push({ ...guest, party: { i: now.i, r: menu[n % menu.length]! } });
      this.emit('guest', guest, { id: seat.id });
    }
    if (now.came >= now.size) p.now = null;
  }

  /** 同桌有人點到餐了：還沒點到的人知道快輪到自己，耐心再長一點。越後面點的越長 */
  private soothe(asked: OrderState): void {
    if (!asked.party) return;
    for (const o of this.orders) {
      if (o === asked || o.party?.i !== asked.party.i) continue;
      if (!o.ask && !(o.buffet?.stage === 'plate' && !o.buffet.plate)) continue;
      const base = o.n / o.party.slow;
      o.party.slow += RULES.party.patienceStep(this.pace);
      o.n = Math.round(base * o.party.slow);
      if (o.d !== null) o.d = o.b + o.n;
    }
  }

  /** 一般客人現在還能進來到第幾位：整桌客人要來之前先放慢，進門時先不放別人 */
  private guestLimit(): number {
    const usual = RULES.limit(this.pace);
    const { now } = this.party;
    if (!now || now.warned === null) return usual;
    return now.door ? 0 : Math.min(usual, RULES.party.othersMax(this.pace));
  }

  /** 辦桌事件（1-6）：預訂 6 人桌 → 到時進候位 → 一道道吃 6 秒收盤再出下一道 → 全套獎勵 */
  private stepFeast(): void {
    const f = this.level.feast;
    const fs = this.feastState;
    if (!f || !fs || fs.phase === 'done') return;
    if (fs.phase === 'pending') {
      const atSec = f.atSec[String(this.crew)] ?? f.atSec['2'] ?? 40;
      if (this.tick - this.start < Math.round(atSec * TICK_HZ)) return;
      const seating = this.level.seating;
      const usedSlots = new Set(this.hostQueue.map((g) => g.slot));
      const slot = seating?.host?.findIndex((_, i) => !usedSlots.has(i)) ?? 0;
      const gid = this.nextGroupId++;
      const solo = this.level.soloRelief === true && this.crew === 1;
      const n = Math.round(f.coursePatience * (solo ? 1.3 : 1) * TICK_HZ);
      const dish = this.feastCourseDish(0);
      this.hostQueue.push({
        gid,
        sz: f.size,
        slot: Math.max(slot, 0),
        b: this.tick,
        d: this.tick + n,
        n,
        dishes: [dish],
        feast: true,
      });
      fs.phase = 'queued';
      fs.gid = gid;
      fs.course = 0;
      const chairs = this.chairsOfTable(f.table);
      this.emit(
        'party',
        { party: 0, table: f.table, size: f.size, open: this.tick },
        chairs[0] ? { id: chairs[0].id } : {},
      );
      return;
    }
    if (fs.phase === 'eating') {
      const chairs = this.chairsOfTable(f.table);
      if (chairs.some((c) => this.kitchen.at(c.id).eat !== undefined)) return;
      fs.phase = fs.course + 1 >= f.courses.length ? 'done' : 'dirty';
      return;
    }
    if (fs.phase === 'dirty') {
      if (this.tableStatus(f.table) !== 'free') return;
      fs.course++;
      const dish = this.feastCourseDish(fs.course);
      const chairs = this.chairsOfTable(f.table);
      const anchor = chairs[0];
      if (!anchor || fs.gid === undefined) {
        fs.phase = 'done';
        return;
      }
      const solo = this.level.soloRelief === true && this.crew === 1;
      const n = Math.round(f.coursePatience * (solo ? 1.3 : 1) * TICK_HZ);
      const ids = chairs.map((_, i) => 9000 + fs.course * 10 + i);
      this.seatedGroups.push({
        gid: fs.gid,
        tid: f.table,
        sz: f.size,
        fit: true,
        chairs: chairs.map((c) => c.id),
        ids,
        expectedOrders: 1,
        served: 0,
        paid: 0,
        minLeft: 1,
        feast: true,
      });
      this.orders.push({
        id: 9000 + fs.course * 10,
        r: [dish],
        got: 0,
        b: this.tick,
        d: this.tick + n,
        n,
        held: 0,
        at: anchor.id,
        gid: fs.gid,
        feast: true,
      });
      fs.phase = 'seated';
      this.emit('order', { r: [dish] }, { id: anchor.id });
    }
  }

  /** 客人真的坐下／站定位：建訂單、開始算耐心 */
  private seatGuest(
    id: number,
    at: string | undefined,
    stand: number | undefined,
    party?: ArrivalState['party'],
    curb = false,
  ): void {
    const q = this.queue;
    const half = this.kitchen.halved ? 1 : 0;
    const now = this.tick - this.start;
    const nowSec = now / TICK_HZ;
    const activeRush = this.level.rush?.find((ru) => nowSec >= ru.fromSec && nowSec < ru.toSec);
    const cycle = cycleOf(this.level, half, this.pace);
    const isBuffet = this.level.service === 'buffet';
    let raw: string[];
    if (curb && this.level.curb) {
      const [lo, hi] = this.level.curb.items;
      const cnt = lo + (Math.abs((this.seed ^ Math.imul(id + 1, 0x9e3779b1)) >>> 0) % (hi - lo + 1));
      raw = Array.from({ length: cnt }, () => [...cycle[q.taken[half]++ % cycle.length]!][0]!);
    } else if (party) {
      raw = party.r;
    } else {
      raw = [...cycle[q.taken[half]++ % cycle.length]!];
      if (activeRush?.items === 1 && raw.length > 1) raw = [raw[0]!];
    }
    const r = isBuffet ? this.resolveBuffetDishes(raw) : raw;
    // 整桌客人不趕時間、也不續點：人多就已經夠忙了
    const hurry = !party && !curb && isEvery(id, this.level.hurryEvery);
    // 自己夾菜的店要先給空盤；只喝飲料或不用盤子的店直接開始想
    const needsPlate =
      isBuffet && Boolean(this.level.guestPlate) && r.some((d) => recipeOf(d).container !== null);
    const channel = curb
      ? 'curb'
      : stand !== undefined || (this.tables.length === 0 && this.level.window)
        ? 'window'
        : 'dine';
    const n = Math.round(
      (needsPlate
        ? RULES.selfServe.plateSec *
          RULES.stage(this.level.index).patienceFactor *
          (hurry ? RULES.hurryFactor : 1)
        : patienceSeconds(orderWork(this.level, r), this.level, hurry, this.crew, channel)) * TICK_HZ,
    );
    const named = this.callsNext(now);
    const seat = at ? this.map.byId.get(at) : undefined;
    // 剛續點過的客人不會再續一次
    const second = seat !== undefined && this.kitchen.at(seat.id).again === true;
    const firstGuest = second ? this.kitchen.at(seat.id).guest : undefined;
    if (seat) {
      delete this.kitchen.at(seat.id).again;
      delete this.kitchen.at(seat.id).guest;
    }
    this.orders.push({
      id,
      r,
      got: 0,
      b: this.tick,
      n,
      d: this.tick + n,
      held: 0,
      ...(firstGuest !== undefined ? { guest: firstGuest } : {}),
      ...(seat && !isBuffet && !curb ? { at: seat.id, ask: true as const } : {}),
      ...(seat && curb ? { at: seat.id, curb: true as const } : {}),
      ...(seat && isBuffet
        ? {
            at: seat.id,
            buffet: needsPlate
              ? { stage: 'plate' as const, plate: false, minLeft: 1 }
              : {
                  stage: 'think' as const,
                  plate: false,
                  minLeft: 1,
                  fromTick: this.tick,
                  arrive: this.tick + RULES.selfServe.thinkTicks,
                },
          }
        : {}),
      ...(stand !== undefined ? { stand } : {}),
      ...(hurry ? { hurry: true as const } : {}),
      ...(party ? { party: { i: party.i, slow: 1 } } : {}),
      ...(seat && !party && !second && isEvery(id, this.level.secondRoundEvery)
        ? { again: true as const }
        : {}),
      ...(named ? { named: true as const } : {}),
    });
    if (isBuffet && !needsPlate) this.orders[this.orders.length - 1]!.d = null;
    this.emit('order', { r: [...r] }, seat ? { id: seat.id } : {});
  }

  /** 目前佔用中的內用桌數（訂單、進門途中、待結帳去重計算） */
  private occupiedTableCount(): number {
    const ids = new Set<number>();
    for (const o of this.orders) {
      const tid = o.at ? this.map.byId.get(o.at)?.table : undefined;
      if (tid !== undefined) ids.add(tid);
    }
    for (const a of this.arrivals) {
      const tid = a.at ? this.map.byId.get(a.at)?.table : undefined;
      if (tid !== undefined) ids.add(tid);
    }
    if (this.call?.at) {
      const tid = this.map.byId.get(this.call.at)?.table;
      if (tid !== undefined) ids.add(tid);
    }
    return ids.size;
  }

  /** 混合窗口、內用與機車（2-2、2-3、2-4、2-6）：依 seed 與單號決定管道；尖峰指定 flow 時優先 */
  private flowChoice(orderIdx: number): 'window' | 'dine' | 'curb' {
    const nowSec = (this.tick - this.start) / TICK_HZ;
    const rush = this.level.rush?.find((ru) => nowSec >= ru.fromSec && nowSec < ru.toSec);
    if (rush?.flow) return rush.flow;
    const flow = this.level.flow;
    if (!flow) return this.tables.length > 0 ? 'dine' : 'window';
    let h = (this.seed ^ Math.imul(orderIdx + 1, 0x9e3779b1)) >>> 0;
    h = Math.imul(h ^ (h >>> 16), 0x85ebca6b) >>> 0;
    h = Math.imul(h ^ (h >>> 13), 0xc2b2ae35) >>> 0;
    const r = ((h ^ (h >>> 16)) >>> 0) / 4294967296;
    const curbW = flow.curb ?? 0;
    const total = flow.window + flow.dine + curbW;
    if (total <= 0) return 'window';
    if (r < curbW / total) return 'curb';
    if (r < (curbW + flow.dine) / total) return 'dine';
    return 'window';
  }

  private freeCurb(): Station | null {
    return (
      this.map.stations.find(
        (s) =>
          s.kind === 'curb' &&
          !this.orders.some((o) => o.at === s.id) &&
          !this.arrivals.some((a) => a.at === s.id),
      ) ?? null
    );
  }

  /** 決定性抽出客組大小（不消耗 rng，讓客滿 break 時下一 tick 結果一致） */
  private drawGroupSizeByHash(orderIdx: number, weights: Readonly<Record<string, number>>): number {
    const entries = Object.entries(weights).map(([k, w]) => [Number(k), w] as const);
    const total = entries.reduce((sum, [, w]) => sum + w, 0);
    let h = (this.seed ^ Math.imul(orderIdx + 1, 0x85ebca6b) ^ 0x4b1d5a39) >>> 0;
    h = Math.imul(h ^ (h >>> 16), 0xc2b2ae35) >>> 0;
    h = Math.imul(h ^ (h >>> 13), 0x27d4eb2f) >>> 0;
    let r = (((h ^ (h >>> 16)) >>> 0) / 4294967296) * total;
    for (const [sz, w] of entries) {
      r -= w;
      if (r <= 0) return sz;
    }
    return entries[entries.length - 1]![0];
  }

  /** 自動／自行入座：挑坐得下的最小空桌（避開整桌預訂桌，同大輪流） */
  private pickFreeTableForGroup(sz: number, orderIdx: number): { tid: number; chairs: Station[] } | null {
    const tables = this.level.tables ?? [];
    const n = tables.length;
    const kept = this.party.now?.table;
    const cands: { tid: number; seats: number; chairs: Station[]; order: number }[] = [];
    for (let tid = 0; tid < n; tid++) {
      if (kept !== undefined && tid === kept) continue;
      if (this.tableStatus(tid) !== 'free') continue;
      const chairs = this.chairsOfTable(tid);
      if (chairs.length === 0) continue;
      const seats = tables[tid]!.seats ?? chairs.length;
      if (seats < sz) continue;
      cands.push({ tid, seats, chairs, order: (tid - (orderIdx % n) + n) % n });
    }
    cands.sort((a, b) => a.seats - b.seats || a.order - b.order);
    const best = cands[0];
    return best ? { tid: best.tid, chairs: best.chairs } : null;
  }

  /** 到時間就開門或入座；滿了就延後，不跳過；場上太空就提早來 */
  private releaseOrders(): void {
    const q = this.queue;
    const now = this.tick - this.start;
    if (this.orders.length + this.arrivals.length >= RULES.opening(this.pace)) {
      q.lowSince = null;
    } else {
      const floor = this.arrivals.reduce((m, a) => Math.max(m, a.seat), this.tick);
      q.lowSince ??= floor;
    }

    if (this.tooLate(now)) return;
    const useEntrance = this.hasEntrance;
    const rate = this.shorthanded ? RULES.power(this.pace) / RULES.power(this.crew) : 1;
    const groupWeights = !this.isPlayerSeating ? groupsForCrew(this.level.seating, this.crew) : undefined;
    const maxTableSeats = (this.level.tables ?? []).reduce(
      (m, t, tid) => Math.max(m, t.seats ?? this.chairsOfTable(tid).length),
      0,
    );
    const maxTableGroups =
      !this.isPlayerSeating && this.level.seating?.maxGroups?.length
        ? (this.level.seating.maxGroups[
            Math.min(Math.max(this.pace, 1), this.level.seating.maxGroups.length) - 1
          ] ?? Number.POSITIVE_INFINITY)
        : Number.POSITIVE_INFINITY;
    const bypassLimit = Boolean(this.level.flow || groupWeights);
    while (
      q.next < this.plan.at.length &&
      (bypassLimit || this.orders.length + this.arrivals.length < this.guestLimit())
    ) {
      let seat: Station | null = null;
      let groupSeats: Station[] | null = null;
      let curbSpot: Station | null = null;
      let stand: number | undefined;
      if (this.level.flow) {
        const want = this.flowChoice(q.next);
        if (want === 'curb') {
          curbSpot = this.freeCurb();
          if (!curbSpot) break; // 機車停靠格滿了就等空位，不改去窗口或內用
        } else if (want === 'dine') {
          if (this.occupiedTableCount() >= maxTableGroups) break;
          if (groupWeights && maxTableSeats > 0) {
            const sz = Math.min(this.drawGroupSizeByHash(q.next, groupWeights), maxTableSeats);
            const picked = this.pickFreeTableForGroup(sz, q.next);
            if (!picked) break;
            groupSeats = picked.chairs.slice(0, sz);
            seat = groupSeats[0]!;
          } else {
            seat = this.freeTable(q.next);
            if (!seat) break;
          }
        } else {
          // 窗口站滿就在外面等窗口空出來，不改坐內用桌
          stand = this.freeStand();
          if (stand === undefined) break;
        }
      } else if (this.tables.length > 0) {
        if (this.occupiedTableCount() >= maxTableGroups) break;
        if (groupWeights && maxTableSeats > 0) {
          const sz = Math.min(this.drawGroupSizeByHash(q.next, groupWeights), maxTableSeats);
          const picked = this.pickFreeTableForGroup(sz, q.next);
          if (!picked) break;
          groupSeats = picked.chairs.slice(0, sz);
          seat = groupSeats[0]!;
        } else {
          seat = this.freeTable(q.next);
          if (!seat) break; // 客滿：等有人收桌子
        }
      } else {
        stand = this.freeStand();
        if (this.level.stand && stand === undefined) break;
      }

      const due = this.plan.at[q.next]! + q.shift;
      const again = !groupSeats && seat !== null && this.kitchen.at(seat.id).again === true;
      const instant = curbSpot !== null || !useEntrance || again || (this.tick === 0 && due === 0);

      if (instant) {
        const early =
          now >= this.plan.prepTicks && q.lowSince !== null && this.tick - q.lowSince >= RULES.refillTicks;
        if (due > now && !early) break;
        if (due > now) q.shift -= due - now; // 後面的單跟著往前移
        const slotIdx = q.next++;
        if (early) q.lowSince = this.tick;
        if (curbSpot) {
          this.seatGuest(slotIdx * 10, curbSpot.id, undefined, undefined, true);
        } else if (groupSeats) {
          groupSeats.forEach((ch, m) => {
            this.seatGuest(slotIdx * 10 + m, ch.id, undefined);
          });
        } else {
          this.seatGuest(bypassLimit ? slotIdx * 10 : slotIdx, seat?.id, stand);
        }
        continue;
      }

      const walk = groupSeats
        ? Math.max(...groupSeats.map((ch) => this.guestEntranceTicks(ch, undefined)))
        : this.guestEntranceTicks(seat, stand);
      const schedSeat = this.start + due;
      const schedETA = this.tick + (schedSeat - this.tick) / rate;
      const schedOpen = schedETA - walk;
      const rawEarlySeat = q.lowSince !== null ? q.lowSince + RULES.refillTicks : Number.POSITIVE_INFINITY;
      // 若有人斷線，且這張補單入座時已經進入缺人補償，就依補償後的人數決定是否還需要提早補單
      const futurePace =
        this.shortSince !== null && rawEarlySeat >= this.shortSince + RULES.compensateTicks
          ? Math.max(1, this.online)
          : this.pace;
      const earlySeat =
        now >= this.plan.prepTicks && this.orders.length + this.arrivals.length < RULES.opening(futurePace)
          ? rawEarlySeat
          : Number.POSITIVE_INFINITY;
      const earlyOpen = earlySeat - walk;
      const isEarly = earlyOpen < schedOpen;
      const openTick = Math.min(schedOpen, earlyOpen);
      if (this.tick < openTick) break;
      const targetSeat = isEarly ? earlySeat : Math.round(schedETA);
      const actualSeat = Math.max(targetSeat, this.tick + walk);
      const groupExtra = groupSeats ? groupSeats.length - 1 : 0;
      const memberPlan = groupSeats
        ? groupSeats.map((ch, m) => {
            const chWalk = this.guestEntranceTicks(ch, undefined);
            const open = this.tick + m * 8;
            const arrive = open + chWalk;
            return { ch, m, open, arrive };
          })
        : null;
      const lastArrive = memberPlan ? Math.max(...memberPlan.map((x) => x.arrive)) : actualSeat;
      // 最後 30 秒內且須留足整組每道菜的製作時間才開門迎客（ENTRANCE.md §3）
      if (this.tooLate(lastArrive - this.start, groupExtra)) break;
      if (isEarly) q.shift -= Math.max(0, schedSeat - actualSeat);
      const slotIdx = q.next++;
      if (memberPlan) {
        for (const { ch, m, open, arrive } of memberPlan) {
          const id = slotIdx * 10 + m;
          this.arrivals.push({ id, at: ch.id, open, seat: arrive });
          this.emit('guest', { id, at: ch.id, open, seat: arrive }, { id: ch.id });
        }
      } else {
        const id = bypassLimit ? slotIdx * 10 : slotIdx;
        this.arrivals.push({
          id,
          ...(seat ? { at: seat.id } : {}),
          ...(stand !== undefined ? { stand } : {}),
          open: this.tick,
          seat: actualSeat,
        });
        this.emit(
          'guest',
          {
            id,
            ...(seat ? { at: seat.id } : {}),
            ...(stand !== undefined ? { stand } : {}),
            open: this.tick,
            seat: actualSeat,
          },
          seat ? { id: seat.id } : {},
        );
      }
      if (this.orders.length + this.arrivals.length >= RULES.opening(this.pace)) q.lowSince = null;
      else if (isEarly) q.lowSince = actualSeat;
    }
  }

  /**
   * 剩下的時間不夠做下一張單：不收新單了。照這張單算，免得出一張一定做不完的。
   * 問題 61：客人走路變久，開門到入座之間菜單輪次會被先入座的人拿走，
   * 所以要看「還在走的客人＋這位」可能拿到的最重一張（半場前後都算），
   * 不能只看現在輪到的那張，不然入座時拿到更重的菜、剩下的時間不夠做。
   */
  private tooLate(now: number, extra = 0): boolean {
    const half = this.kitchen.halved ? 1 : 0;
    const window = this.arrivals.length + 1 + extra;
    let next = 0;
    for (const h of half === 0 ? ([0, 1] as const) : ([1] as const)) {
      const cycle = cycleOf(this.level, h, this.pace);
      for (let i = 0; i < window; i++) {
        const dish = cycle[(this.queue.taken[h] + i) % cycle.length]!;
        next = Math.max(next, orderWork(this.level, dish) * TICK_HZ);
      }
    }
    return this.length - now < Math.max(lastCallTicks(this.level, half, this.pace), next);
  }

  private stepClock(): void {
    const now = this.tick - this.start;
    if (now === this.length - RULES.rushTicks) this.emit('rush', null, {});
    // 不會再有新單、場上也清空了：不用乾等時間到
    const nothingLeft =
      this.orders.length === 0 &&
      this.arrivals.length === 0 &&
      this.hostQueue.length === 0 &&
      this.students.length === 0 &&
      this.bellWaveNext >= (this.level.bell?.atSec.length ?? 0) &&
      (!this.feastState || this.feastState.phase === 'done') &&
      this.party.now === null &&
      this.call === null &&
      this.tooLate(now);
    if (!nothingLeft) this.idleSince = null;
    else this.idleSince ??= this.tick;
    const wrappedUp = this.idleSince !== null && this.tick - this.idleSince >= WRAP_UP_TICKS;
    if (now >= this.length || wrappedUp) {
      // 提早收工不能比等到時間到吃虧：剩下的時間也算人數不足
      if (this.shorthanded) this.addShort(Math.max(0, this.length - now));
      // 桌上還沒過期的小費、還沒收的帳自動入帳
      if (this.call) this.settleCall(this.call);
      for (const order of this.orders) if (order.held > 0) this.earn(order.held, 0);
      for (const table of this.tables) this.collectTip(table);
      this.over = true;
      this.emit('end', null, {});
    }
  }

  // ───────── 斷線時放下手上的東西 ─────────

  private freeCounter(chef: ChefState): Station | null {
    const pose = poseAt(chef.m, this.tick);
    const from = cellAt(this.map.grid, chef.m, this.tick);
    let best: Station | null = null;
    let bestDistance = Number.POSITIVE_INFINITY;
    for (const s of this.map.stations) {
      if (s.kind !== 'counter' || this.kitchen.at(s.id).i) continue;
      const dx = cellX(this.map.grid, s.cell) - pose.x / Q;
      const dy = cellY(this.map.grid, s.cell) - pose.y / Q;
      const distance = dx * dx + dy * dy;
      if (distance < bestDistance && canReach(this.map, from, s)) {
        best = s;
        bestDistance = distance;
      }
    }
    return best;
  }

  private dropNow(chef: ChefState): void {
    if (!chef.hold) return;
    if (chef.hold.t === 'bundle') {
      this.prepItems.push(...chef.hold.r);
      chef.hold = null;
      const prepSt = this.map.stations.find((s) => s.kind === 'prep');
      this.emit('put', {}, { seat: chef.seat, ...(prepSt ? { id: prepSt.id } : {}) });
      return;
    }
    const spot = this.freeCounter(chef);
    if (!spot) return;
    this.kitchen.at(spot.id).i = chef.hold;
    chef.hold = null;
    this.emit('put', {}, { seat: chef.seat, id: spot.id });
  }

  // ───────── 輸出 ─────────

  private emit<K extends keyof EventMap>(e: K, x: EventMap[K], at: { seat?: number; id?: string }): void {
    const event: GameEvent = { k: this.tick, e };
    if (at.seat !== undefined) event.seat = at.seat;
    if (at.id !== undefined) event.id = at.id;
    if (x !== null && Object.keys(x).length > 0) event.x = x as Json;
    this.events.push(event);
  }

  /** 取出累積的事件 */
  takeEvents(): GameEvent[] {
    const out = this.events;
    this.events = [];
    return out;
  }

  /** 三條星線。隊友斷線的時間佔幾成，就往「一開始只有這些人」的線靠幾成，只降不升 */
  get marks(): [number, number, number] {
    const full = this.lineSets[this.crew]!;
    const short = Object.entries(this.short);
    if (short.length === 0) return [...full];
    return full.map((line, i) => {
      let lower = 0;
      for (const [crew, ticks] of short) {
        lower += Math.max(0, line - this.lineSets[Number(crew)]![i]!) * Math.min(1, ticks / this.length);
      }
      return round5(line - lower);
    }) as [number, number, number];
  }

  entities(): Entities {
    const out: Record<
      string,
      | ChefWire
      | StationWire
      | OrderWire
      | HostGroupWire
      | SeatedGroupWire
      | GuestWalkWire
      | PartyWire
      | PendingCallWire
      | CallWire
      | BellWire
      | BoardWire
      | TerrainWire
    > = {};
    for (const chef of this.chefs.values()) {
      const wire: ChefWire = { x: chef.m.x, y: chef.m.y, f: chef.m.f };
      if (chef.m.w) wire.w = chef.m.w;
      if (chef.hold) wire.h = chef.hold;
      if (chef.goal) wire.g = chef.goal.id;
      if (chef.job) wire.j = chef.job;
      out[`c${chef.seat}`] = wire;
    }
    for (const station of this.map.stations) {
      const wire = this.kitchen.wire(station);
      if (wire) out[station.id] = wire;
    }
    if (this.terrain.dynamic) out.m = this.ground;
    for (const o of this.orders) {
      const wire: OrderWire = { r: o.r, got: o.got, b: o.b, d: o.d, n: o.n };
      if (o.guest !== undefined && o.guest !== o.id) wire.guest = o.guest;
      if (o.at) wire.at = o.at;
      if (o.gid !== undefined) wire.gid = o.gid;
      if (o.curb) wire.curb = 1;
      if (o.feast) wire.feast = 1;
      if (o.stand !== undefined) wire.stand = o.stand;
      if (o.party) wire.party = o.party.i;
      if (o.ask) wire.ask = 1;
      if (o.hurry) wire.hurry = 1;
      if (o.again) wire.again = 1;
      if (o.named) wire.named = 1;
      if (this.level.serveTogether && o.since !== undefined) wire.since = o.since;
      if (o.buffet) {
        const bf = o.buffet;
        wire.buf = {
          s: bf.stage,
          ...(bf.plate ? { p: 1 as const } : {}),
          ...(bf.target ? { to: bf.target } : {}),
          ...(bf.from ? { at0: bf.from } : {}),
          ...(bf.spot !== undefined ? { at: bf.spot } : {}),
          ...(bf.fromSpot !== undefined ? { c0: bf.fromSpot } : {}),
          ...(bf.fromTick !== undefined ? { k0: bf.fromTick } : {}),
          ...(bf.arrive !== undefined ? { k1: bf.arrive } : {}),
        };
      }
      out[`o${o.id}`] = wire;
    }
    for (const g of this.hostQueue) {
      out[`h${g.gid}`] = {
        gid: g.gid,
        sz: g.sz,
        slot: g.slot,
        b: g.b,
        d: g.d,
        n: g.n,
        ...(g.feast ? { feast: 1 as const } : {}),
        ...(g.by !== undefined ? { by: g.by } : {}),
        ...(g.trail ? { tr: [...g.trail] } : {}),
      };
    }
    for (const g of this.seatedGroups) {
      out[`q${g.gid}`] = {
        gid: g.gid,
        tid: g.tid,
        sz: g.sz,
        chairs: [...g.chairs],
        ids: [...g.ids],
        ...(g.feast ? { feast: 1 as const } : {}),
      };
    }
    for (const a of this.arrivals) {
      out[`w${a.id}`] = {
        id: a.id,
        ...(a.at ? { at: a.at } : {}),
        ...(a.stand !== undefined ? { stand: a.stand } : {}),
        k0: a.open,
        k1: a.seat,
        ...(a.group ? { from: a.group.from } : {}),
        ...(a.party ? { party: a.party.i } : {}),
      };
    }
    const group = this.party.now;
    if (group && group.warned !== null) {
      const delayed = group.came === 0 && this.tick >= group.due;
      const wait: PartyWire['wait'] = delayed
        ? this.partyTableHasDirty(group.table)
          ? 'clean'
          : 'wait'
        : undefined;
      out[`t${group.i}`] = {
        table: group.table,
        size: group.size,
        k0: group.warned,
        k1: group.due,
        in: group.came,
        ...(wait ? { wait } : {}),
      };
    }
    const gone = this.party.gone;
    if (gone && this.tick < gone.until && !out[`t${gone.i}`]) {
      out[`t${gone.i}`] = {
        table: gone.table,
        size: gone.size,
        k0: gone.k0,
        k1: gone.k1,
        in: 0,
        gone: 1,
      };
    }
    if (this.call?.on) {
      const { id, guest, at, stand, seat, k, g, pay, tip } = this.call;
      out.n = {
        ...(id !== undefined ? { id } : {}),
        ...(guest !== undefined ? { guest } : {}),
        at,
        ...(stand !== undefined ? { stand } : {}),
        seat,
        k,
        g,
        pay,
        tip,
      };
    } else if (this.call && this.call.stand !== undefined) {
      out.p = { id: this.call.id ?? 0, stand: this.call.stand };
    }
    if (this.level.bell) {
      const bell = this.level.bell;
      const nextSec = bell.atSec[this.bellWaveNext];
      const active = this.bellActive;
      const wave = active ? active.wave : this.bellWaveNext;
      const at = active
        ? active.at
        : nextSec !== undefined
          ? this.start + Math.round(nextSec * TICK_HZ)
          : this.start + this.length;
      const warn = active ? active.warn : at - Math.round(bell.countdownSec * TICK_HZ);
      const students: BellStudentWire[] = this.students.map((s) => ({ ...s }));
      const wire: BellWire = {
        wave,
        warn,
        at,
        active: active !== null,
        total: active?.total ?? 0,
        got: active?.got ?? 0,
        lost: active?.lost ?? 0,
        ...(this.bellLastRing !== null && this.tick - this.bellLastRing < 3 * TICK_HZ
          ? { ring: this.bellLastRing }
          : {}),
        prep: [...this.prepItems],
        stall: [...this.stallItems],
        cap: bell.stallCap,
        students,
        ...(this.bellOrder ? { order: [...this.bellOrder] } : {}),
      };
      out.b = wire;
    }
    const board: BoardWire = {
      score: this.score,
      end: this.start + this.length,
      len: this.length,
      marks: this.marks,
      served: this.served,
      missed: this.missed,
    };
    if (this.shorthanded) board.easy = 1;
    if (this.halfAt !== null) board.half = this.halfAt;
    out.g = board;
    return out as unknown as Entities;
  }

  summary(): GameSummary {
    const stats: Record<string, ChefStats> = {};
    for (const c of this.chefs.values()) stats[c.seat] = c.stats;
    return {
      score: this.score,
      stars: starsFor(this.score, this.marks),
      marks: this.marks,
      ...(this.marks.some((mark, i) => mark < this.lineSets[this.crew]![i]!) ? { eased: true as const } : {}),
      served: this.served,
      portions: this.portions,
      missed: this.missed,
      lines: this.lines,
      stats,
    };
  }

  save(): GameSave {
    return {
      v: SAVE_VERSION,
      level: this.level.id,
      crew: this.crew,
      tick: this.tick,
      start: this.start,
      chefs: [...this.chefs.values()],
      stations: [...this.kitchen.state],
      clean: this.kitchen.clean,
      ...(this.kitchen.hasBowls ? { cleanBowls: this.kitchen.cleanBowls } : {}),
      ...(this.kitchen.coolerPlates > 0 ? { coolerPlates: this.kitchen.coolerPlates } : {}),
      orders: this.orders,
      arrivals: this.arrivals,
      ...(this.isPlayerSeating || this.level.bell || this.level.flow
        ? {
            hostQueue: this.hostQueue,
            seatedGroups: this.seatedGroups,
            nextGroupId: this.nextGroupId,
            nextArrivalTick: this.nextArrivalTick,
            seed: this.seed,
            rng: this.rng,
          }
        : {}),
      ...(this.level.bell
        ? {
            prepItems: this.prepItems,
            stallItems: this.stallItems,
            bellWaveNext: this.bellWaveNext,
            bellActive: this.bellActive,
            bellLastRing: this.bellLastRing,
            bellOrder: this.bellOrder,
            students: this.students,
            nextStudentId: this.nextStudentId,
          }
        : {}),
      ...(this.feastState ? { feastState: this.feastState } : {}),
      score: this.score,
      lines: this.lines,
      queue: this.queue,
      party: this.party,
      credits: this.credits,
      short: this.short,
      shortSince: this.shortSince,
      served: this.served,
      portions: this.portions,
      missed: this.missed,
      returning: this.returning,
      ...(this.returningBowls.length > 0 ? { returningBowls: this.returningBowls } : {}),
      idleSince: this.idleSince,
      terrain: this.ground,
      half: this.kitchen.halved,
      call: this.call,
      lastCall: this.lastCall,
      over: this.over,
    };
  }

  static load(level: LevelDef, data: GameSave): Game {
    if (data.v !== SAVE_VERSION) throw new Error(`存檔格式 ${data.v}，需要 ${SAVE_VERSION}`);
    // 複製一份，避免和呼叫端共用物件
    const d = structuredClone(data);
    const game = new Game(level, d.crew, d.seed);
    game.tick = d.tick;
    game.start = d.start;
    for (const chef of d.chefs) game.chefs.set(chef.seat, chef);
    for (const [id, st] of d.stations) game.kitchen.state.set(id, st);
    game.orders = d.orders;
    game.arrivals = d.arrivals;
    game.score = d.score;
    game.lines = d.lines;
    game.queue = d.queue;
    game.party = d.party;
    game.credits = d.credits;
    game.short = d.short;
    game.shortSince = d.shortSince;
    game.served = d.served;
    // 改版那一刻正在玩的舊存檔沒有這一欄
    game.portions = d.portions ?? d.served;
    game.missed = d.missed;
    game.returning = d.returning;
    game.returningBowls = d.returningBowls ?? [];
    game.idleSince = d.idleSince;
    game.kitchen.halved = d.half;
    game.kitchen.clean = d.clean;
    if (d.cleanBowls !== undefined) game.kitchen.cleanBowls = d.cleanBowls;
    if (d.coolerPlates !== undefined) game.kitchen.coolerPlates = d.coolerPlates;
    game.hostQueue = d.hostQueue ?? [];
    game.seatedGroups = d.seatedGroups ?? [];
    game.nextGroupId = d.nextGroupId ?? 1;
    game.nextArrivalTick = d.nextArrivalTick ?? 0;
    if (d.rng !== undefined) game.rng = d.rng;
    game.prepItems = d.prepItems ?? [];
    game.stallItems = d.stallItems ?? [];
    game.bellWaveNext = d.bellWaveNext ?? 0;
    game.bellActive = d.bellActive ?? null;
    game.bellLastRing = d.bellLastRing ?? null;
    game.bellOrder = d.bellOrder ?? null;
    game.students = d.students ?? [];
    game.nextStudentId = d.nextStudentId ?? 1;
    game.feastState = d.feastState ?? null;
    game.call = d.call;
    game.lastCall = d.lastCall;
    game.ground = d.terrain;
    game.terrain.update(game.ground, game.tick);
    game.over = d.over;
    return game;
  }
}

/** 桌上多一樣 */
function stOn(st: StationState, dish: string): void {
  st.on = [...(st.on ?? []), dish];
}
