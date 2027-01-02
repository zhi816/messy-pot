import { Q } from '../../../shared/config.ts';
import type { Json } from '../../../shared/entities.ts';
import { LEVELS } from '../../../shared/levels/index.ts';
import type { LevelDef, LevelMap, Station } from '../../../shared/levels/types.ts';
import type { GameEvent } from '../../../shared/protocol.ts';
import { recipeOf } from '../../../shared/recipes.ts';
import { besideTable } from '../../../shared/sim/escort.ts';
import type {
  BellWire,
  BoardWire,
  ChefWire,
  HostGroupWire,
  Item,
  OrderWire,
  SeatedGroupWire,
  StationWire,
} from '../../../shared/sim/types.ts';
import { preorderOf } from './preorder.ts';
import { lowStock } from './restock.ts';
import { tableSeatInfos } from './seating.ts';

/**
 * 新玩法的教學（問題 83）：每種玩法在第一次出現的那一關教，照玩家現在做到哪一步講下一步，
 * 並框出要點的東西。親手做過一次就算學會，這次開著遊戲的期間不再講。
 */
export type LessonKey =
  'restock' | 'table' | 'dishes' | 'seat' | 'dumbwaiter' | 'feast' | 'window' | 'assemble' | 'curb' | 'bell';

/**
 * 哪一關教什麼，從關卡資料的 ui.lessons 收出來；同一關排前面的先講。
 * 用小框提示的關（ui.shortZoneHint，coach.ts 的 SHORT_SIZES）一行只放得下 5 個字左右。
 */
export const LESSONS: Readonly<Record<string, readonly LessonKey[]>> = Object.fromEntries(
  LEVELS.flatMap((l) => (l.ui?.lessons ? [[l.id, l.ui.lessons as readonly LessonKey[]]] : [])),
);

/** 要框起來的一格；floor = 框在地板上（候位客人），其他框在工作檯面 */
export interface Mark {
  x: number;
  y: number;
  floor?: boolean;
}

export interface Lesson {
  key: LessonKey;
  text: string;
  marks: readonly Mark[];
}

export interface LessonScene {
  entities: ReadonlyMap<string, Json>;
  level: LevelDef;
  map: LevelMap;
  me: number;
  learned: ReadonlySet<LessonKey>;
}

/** 這個事件代表自己學會了哪一項；不是自己做的、和教學無關的回 null */
export function learnedFrom(
  e: GameEvent,
  station: Station | undefined,
  me: number,
  level: LevelDef,
): LessonKey | null {
  if (e.seat !== me) return null;
  const kind = station?.kind;
  // 辦桌那張大桌收過一次碗盤，就知道要收完才上下一道
  if (e.e === 'take' && level.feast && station?.table === level.feast.table) return 'feast';
  if (e.e === 'seat') return 'seat';
  if (e.e === 'washed') return 'dishes';
  if (e.e === 'stock') return kind === 'stall' ? 'bell' : kind === 'buffet' ? null : 'restock';
  if (e.e === 'serve')
    return kind === 'curb'
      ? 'curb'
      : kind === 'serve'
        ? 'window'
        : kind === 'table' || kind === 'chair'
          ? 'table'
          : null;
  if ((e.e === 'put' || e.e === 'take') && kind === 'dumbwaiter') return 'dumbwaiter';
  if ((e.e === 'take' || e.e === 'plate') && kind === 'assemble') return 'assemble';
  return null;
}

/** 手上拿的東西能不能交給點了 dishes 的客人 */
function serves(held: Item | undefined, dishes: readonly string[]): boolean {
  if (!held) return false;
  return dishes.some((id) => {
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

/** 手上是做好、可以端出去的東西 */
function finished(held: Item | undefined, level: LevelDef): boolean {
  if (!held) return false;
  return serves(held, level.cycle.flat());
}

/** 兩個畫面的關卡：這一格和廚師是不是在同一個畫面（共用的那一排算兩邊都在） */
function together(level: LevelDef, chef: ChefWire, x: number, y: number): boolean {
  const screens = level.screens;
  if (!screens || screens.length < 2) return true;
  const [cx, cy] = [Math.round(chef.x / Q), Math.round(chef.y / Q)];
  return screens.some(
    ([sx, sy, w, h]) =>
      x >= sx && x < sx + w && y >= sy && y < sy + h && cx >= sx && cx < sx + w && cy >= sy && cy < sy + h,
  );
}

interface State extends LessonScene {
  chef: ChefWire;
  board: BoardWire;
  wires: readonly (readonly [Station, StationWire])[];
  orders: readonly OrderWire[];
}

type Step = Omit<Lesson, 'key'> | null;

const step = (text: string, marks: readonly Station[] | readonly Mark[] = []): Step => ({
  text,
  marks: marks.map((m) => ('floor' in m ? m : { x: m.x, y: m.y })),
});

const chairs = (s: State, orders: readonly OrderWire[]): Station[] =>
  orders.flatMap((o) => (o.at ? (s.map.byId.get(o.at) ?? []) : []));

const hostWaiting = (s: State): HostGroupWire[] =>
  [...s.entities].filter(([key]) => key[0] === 'h').map(([, v]) => v as unknown as HostGroupWire);

const hostMark = (s: State, g: HostGroupWire): Mark[] => {
  const cell = s.level.seating?.host?.[g.slot];
  return cell ? [{ x: cell[0], y: cell[1], floor: true }] : [];
};

/** 正在帶這一組：去接 → 帶到桌邊 → 點桌子入座 */
function escortStep(s: State, g: HostGroupWire): Step {
  if (!g.tr) return step('走過去接人', hostMark(s, g));
  const infos = tableSeatInfos(s.level, s.map, s.entities, g.sz).filter(
    (t) => !g.feast || t.tid === s.level.feast?.table,
  );
  const open = infos.filter((t) => t.highlight === 'exact' || t.highlight === 'fit');
  if (open.length === 0) {
    const dirty = infos.filter((t) => t.highlight === 'dirty').flatMap((t) => t.chairs);
    return dirty.length > 0 ? step('先收碗盤', dirty) : null;
  }
  // 桌子上已經有「帶到這裡」的提示，不再把每張椅子框起來
  const near = open.some((t) => besideTable(s.map, s.chef.x / Q, s.chef.y / Q, t.tid));
  if (near) return step(g.feast ? '點大桌入座' : '點桌子入座');
  return step(g.feast ? '帶到大桌邊' : '帶到桌邊');
}

const HOW: Readonly<Record<LessonKey, (s: State) => Step>> = {
  restock: (s) => {
    const held = s.chef.h;
    const stocks = s.wires.filter(([, w]) => w.stk);
    if (held?.t === 'food' && held.p.startsWith('box:')) {
      const item = held.p.slice(4);
      const into = stocks.filter(([, w]) => w.stk!.item === item && w.stk!.n < w.stk!.cap);
      if (into.length === 0) return null;
      const kind = into[0]![0].kind === 'dispenser' ? '飲料機' : '冷藏櫃';
      return step(
        `把箱子放進${kind}補貨`,
        into.map(([st]) => st),
      );
    }
    if (held) return null;
    const boxesFor = (idx: number) =>
      s.wires.filter(([st, w]) => st.kind === 'supply' && w.pair === idx).map(([st]) => st);
    const [low] = stocks.filter(([, w]) => lowStock(w.stk!)).sort((a, b) => a[1].stk!.n - b[1].stk!.n);
    if (low) return step('快賣完了，去搬框起來的那箱', boxesFor(low[1].stk!.idx));
    if (s.board.served > 0) return null;
    // 還不用補：只講，不框（問題 98，平常箱子上沒有框）
    return step('賣完時，來搬箱子補貨');
  },

  seat: (s) => {
    const groups = hostWaiting(s).filter((g) => !g.feast);
    if (groups.length === 0) return null;
    const mine = groups.find((g) => g.by === s.me);
    if (mine) return escortStep(s, mine);
    const cells = groups.flatMap((g) => (g.by === undefined ? hostMark(s, g) : []));
    const [first] = cells;
    if (!first) return null;
    if (!together(s.level, s.chef, first.x, first.y)) return step('去內用帶位');
    return step('點客人去接', cells);
  },

  table: (s) => {
    const asking = s.orders.filter((o) => o.ask && o.at);
    if (!s.chef.h && asking.length > 0) return step('點客人的座位，先幫他點餐', chairs(s, asking));
    const wanting = s.orders.filter((o) => !o.ask && o.at && serves(s.chef.h, o.r));
    return wanting.length > 0 ? step('端到點這道菜的客人座位', chairs(s, wanting)) : null;
  },

  dishes: (s) => {
    const held = s.chef.h;
    if (held?.t === 'plate' && held.d)
      return step(
        '拿到水槽，站著等它洗好',
        s.map.stations.filter((st) => st.kind === 'sink'),
      );
    if (held) return null;
    const dirty = s.wires.filter(([st, w]) => (st.kind === 'table' || st.kind === 'chair') && (w.d ?? 0) > 0);
    return dirty.length > 0
      ? step(
          '客人吃完了，點桌子收碗盤',
          dirty.map(([st]) => st),
        )
      : null;
  },

  dumbwaiter: (s) => {
    // 要這道菜的客人全在另一層才教；同一層有人要，直接端過去就好
    const wanting = s.orders.filter((o) => !o.ask && o.at && serves(s.chef.h, o.r));
    const across = chairs(s, wanting).every((c) => !together(s.level, s.chef, c.x, c.y));
    return wanting.length > 0 && across
      ? step(
          '放上送菜梯',
          s.map.stations.filter((st) => st.kind === 'dumbwaiter'),
        )
      : null;
  },

  feast: (s) => {
    const waiting = hostWaiting(s).find((g) => g.feast);
    if (waiting) {
      if (waiting.by === s.me) return escortStep(s, waiting);
      const [cell] = waiting.by === undefined ? hostMark(s, waiting) : [];
      if (!cell) return null;
      if (!together(s.level, s.chef, cell.x, cell.y)) return step('去帶辦桌客');
      return step('接辦桌客', [cell]);
    }
    const seated = [...s.entities]
      .filter(([key]) => key[0] === 'q')
      .map(([, v]) => v as unknown as SeatedGroupWire)
      .find((g) => g.feast);
    if (!seated) return null;
    const dirty = s.wires.filter(([st, w]) => st.table === seated.tid && (w.d ?? 0) > 0);
    return dirty.length > 0
      ? step(
          '快收碗盤',
          dirty.map(([st]) => st),
        )
      : null;
  },

  window: (s) => {
    const takeout = s.orders.filter((o) => o.stand !== undefined && !o.at);
    if (takeout.length === 0) return null;
    const counters = s.map.stations.filter((st) => st.kind === 'serve');
    return takeout.some((o) => serves(s.chef.h, o.r))
      ? step('點窗外客人，把餐交給他', counters)
      : step('窗外客人要外帶，做好點他交餐', counters);
  },

  assemble: (s) => {
    if (!s.orders.some((o) => o.r.includes('rice-ball'))) return null;
    const boards = s.map.stations.filter((st) => st.kind === 'assemble');
    const held = s.chef.h;
    if (held?.t === 'food' && held.p === 'rice') return step('白飯放上組裝檯，站著做好', boards);
    if (held) return null;
    return step(
      '做飯糰，先拿白飯去組裝檯',
      s.map.stations.filter((st) => st.kind === 'box' && st.item === 'rice'),
    );
  },

  // 講最急的那一台要什麼、看哪裡（問題 89）
  curb: (s) => {
    const due = (o: OrderWire) => o.d ?? o.b + o.n;
    const rider = s.orders.filter((o) => o.curb && o.at).sort((a, b) => due(a) - due(b))[0];
    if (!rider) return null;
    const missing = rider.r.filter((_, i) => !((rider.got >> i) & 1));
    const wanted = [...new Set(missing.map((id) => recipeOf(id).name))].join('和');
    return serves(s.chef.h, missing)
      ? step('點路邊機車，把餐交給他', chairs(s, [rider]))
      : step(`機車要${wanted}，看車上泡泡`, chairs(s, [rider]));
  },

  bell: (s) => {
    const bell = s.entities.get('b') as unknown as BellWire | undefined;
    const def = s.level.bell;
    if (!bell || !def) return null;
    const held = s.chef.h;
    const prep = s.map.stations.filter((st) => st.kind === 'prep');
    const stall = s.map.stations.filter((st) => st.kind === 'stall');
    if (held?.t === 'bundle') {
      return step('放上攤位架，學生自己拿', stall);
    }
    // 順序：看預訂單公布 → 照數量備餐 → 搬到攤位（問題 104）
    const order = preorderOf(s.entities, bell);
    const short = order.some((item) => item.short > 0);
    const wanted = serves(
      held,
      order.map((item) => item.id),
    );
    if (finished(held, s.level) && (bell.active || wanted)) return step('給學生的先放上備餐檯', prep);
    const first = bell.stall.length === 0 && s.board.served === 0;
    const more = bell.wave < s.level.bell!.atSec.length;
    if (first && more && !bell.active && !order.length) return step('等右上出現學生預訂單');
    if (first && short && !bell.active) return step('看預訂單，把要的份數放備餐檯', prep);
    if (!held && bell.prep.length > 0) return step('點備餐檯端餐，搬去攤位', prep);
    return first && short ? step('打鐘前做好，放上備餐檯', prep) : null;
  },
};

/** 現在要講哪一步；這一關沒有要教的、或現在沒有相關的事，回 null */
export function lessonStep(scene: LessonScene): Lesson | null {
  const keys = LESSONS[scene.level.id];
  if (!keys) return null;
  const chef = scene.entities.get(`c${scene.me}`) as unknown as ChefWire | undefined;
  const board = scene.entities.get('g') as unknown as BoardWire | undefined;
  if (!chef || !board) return null;
  const wires = scene.map.stations.flatMap((st) => {
    const wire = scene.entities.get(st.id) as StationWire | undefined;
    return wire ? [[st, wire] as const] : [];
  });
  const orders = [...scene.entities]
    .filter(([key]) => key[0] === 'o')
    .map(([, v]) => v as unknown as OrderWire);
  const state: State = { ...scene, chef, board, wires, orders };
  for (const key of keys) {
    if (scene.learned.has(key)) continue;
    const found = HOW[key](state);
    if (found) return { key, ...found };
  }
  return null;
}
