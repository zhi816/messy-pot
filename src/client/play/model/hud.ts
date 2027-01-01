import { Q, TICK_HZ } from '../../../shared/config.ts';
import type { Json } from '../../../shared/entities.ts';
import { gateOf, isOpen, LEVELS, levelById, levelsOf, VENUES } from '../../../shared/levels/index.ts';
import { isSoon } from '../../../shared/levels/release.ts';
import type { LevelDef, VenueDef } from '../../../shared/levels/types.ts';
import type { GameEvent, ResultInfo } from '../../../shared/protocol.ts';
import {
  type Container,
  INGREDIENTS,
  ingredientOf,
  isAssembled,
  isBreaded,
  isCut,
  parsePart,
  recipeById,
  recipeOf,
  splitMix,
} from '../../../shared/recipes.ts';
import { type Mood, RULES } from '../../../shared/sim/rules.ts';
import type { Process } from '../../../shared/sim/types.ts';
import {
  type BellWire,
  type BoardWire,
  BURNT,
  type CallWire,
  type ChefWire,
  type EventMap,
  type Item,
  type OrderWire,
  type Part,
  type StationWire,
} from '../../../shared/sim/types.ts';
import type { LevelRecord } from '../../contract.ts';
import { groupDishes } from './bubbles.ts';
import { LESSONS } from './lessons.ts';

/** 把遊戲狀態換成畫面要顯示的內容。純函式，不碰 DOM；玩家看到的字都在這裡或 ui/ */

type Entities = ReadonlyMap<string, Json>;
const read = <T>(entities: Entities, key: string): T | undefined =>
  entities.get(key) as unknown as T | undefined;

// ───────── 食物的名字 ─────────
const COOKED = { boil: '煮好的', stirfry: '炒好的', grill: '煎好的', fry: '炸好的', bake: '烤好的' } as const;

const pieceName = (p: Part): string => {
  const name = INGREDIENTS[ingredientOf(p)] ?? p;
  if (isBreaded(p)) return `裹粉的${isCut(p) ? '切好的' : ''}${name}`;
  if (isAssembled(p)) return `包好的${name}`;
  return isCut(p) ? `切好的${name}` : name;
};

export function partName(part: Part): string {
  if (part === BURNT) return '燒焦了';
  const { process, item } = parsePart(part);
  if (item.includes('&')) {
    const names = splitMix(item).map(pieceName).join('＋');
    return process && process !== 'pour' ? `${COOKED[process]}${names}` : names;
  }
  const name = INGREDIENTS[ingredientOf(item)] ?? item;
  if (process === 'pour') return '奶茶';
  if (process) return COOKED[process] + name;
  return isBreaded(item) || isAssembled(item) || isCut(item) ? pieceName(item) : name;
}

export const itemName = (item: Item): string => {
  if (item.t === 'food') {
    if (item.p.startsWith('box:')) {
      const dish = recipeById(item.p.slice(4))?.name;
      return dish ? `${dish}補貨箱` : '補貨箱';
    }
    return partName(item.p);
  }
  if (item.t === 'bundle') {
    return item.r.length === 1 ? (recipeById(item.r[0]!)?.name ?? item.r[0]!) : `備餐 ×${item.r.length}`;
  }
  const bowl = item.k === 'bowl' || (item.d !== undefined && item.db === item.d && item.d > 0);
  if (item.d) return bowl ? '用過的碗' : '用過的盤子';
  if (item.n) return bowl ? `乾淨碗 ×${item.n}` : `乾淨盤子 ×${item.n}`;
  return item.c.length === 0 ? (bowl ? '空碗' : '空盤') : item.c.map(partName).join('＋');
};

// ───────── 做法 ─────────
const STEPS = { boil: '煮', stirfry: '炒', grill: '煎', fry: '炸', pour: '裝', bake: '烤' } as const;
const WHERE = {
  boil: '鍋子',
  stirfry: '炒鍋',
  grill: '煎台',
  fry: '炸鍋',
  pour: '飲料機',
  bake: '烤箱',
} as const;
const WARE = { plate: '盤子', bowl: '碗', bag: '紙袋', pan: '鐵盤', box: '披薩盒' } as const;

export interface PartStep {
  /** 食材箱裡的樣子，拿來找小圖 */
  item: string;
  name: string;
  /** 依序要做的事：切、煮… */
  steps: string[];
  /** 不是食材箱拿的，是在機器上點一下就拿到：小圖畫機器 */
  tap?: string;
}

/** 一道菜每樣料怎麼處理 */
export const partSteps = (recipe: string): PartStep[] => {
  const def = recipeOf(recipe);
  if (def.assemble) {
    const { needs, process } = def.assemble;
    return needs.map((part, i) => {
      const raw = ingredientOf(part);
      return {
        item: raw,
        name: INGREDIENTS[raw] ?? raw,
        steps: [...(isCut(part) ? ['切'] : []), ...(i === needs.length - 1 ? [STEPS[process]] : [])],
      };
    });
  }
  // 汽水機／紅茶機點一下就拿到：畫機器才知道去哪裡拿，杯子在成品圖上已經有了（問題 36）。
  // 每種飲料的機器長得不一樣，小圖畫的是那一台（問題 81）
  const d = def.dispense;
  const tap =
    d?.tile === 'L' || d?.tile === 'M' ? { tap: d.item === 'cola' ? '飲料機' : `飲料機:${d.item}` } : {};
  return def.parts.map((part) => {
    const { process, item } = parsePart(part);
    const raw = ingredientOf(item);
    return {
      item: raw,
      name: INGREDIENTS[raw] ?? raw,
      steps: [
        ...(isCut(item) ? ['切'] : []),
        ...(isAssembled(item) ? ['包'] : []),
        ...(isBreaded(item) ? ['沾粉'] : []),
        ...(process ? [STEPS[process]] : []),
      ],
      ...tap,
    };
  });
};

/** 最後裝在哪裡出餐；不用裝的是 null */
export const wareName = (recipe: string, override?: Container): string | null => {
  const { container } = recipeOf(recipe);
  if (container === null) return null;
  return WARE[override ?? container];
};

/** 這一關會出現的所有餐點，照第一次出現的順序 */
export const menuOf = (level: LevelDef): string[] => [
  ...new Set([...level.cycle, ...(level.change?.orderCycle ?? [])].flat()),
];

/** 先組合再烤的菜（披薩）：下一步點哪裡 */
function coachMix(entities: Entities, level: LevelDef, recipe: string, held: Item | undefined): string {
  const { assemble, parts, container } = recipeOf(recipe);
  const { base, needs, process } = assemble!;
  const name = (p: Part) => INGREDIENTS[ingredientOf(p)] ?? p;
  const oven = WHERE[process];
  const ware = container ? WARE[level.container ?? container] : null;
  const send = level.service === 'table' ? '端到客人的桌子' : '點出餐口送出去';
  const done = parts[0]!;
  const lacks = (p: Part) => needs.filter((n) => !splitMix(p).includes(n));

  if (held?.t === 'plate') {
    if (held.d) return '拿去水槽洗';
    return held.c.includes(done) ? send : `點烤好的${recipeOf(recipe).name}，把它盛起來`;
  }
  const out: Part[] = [];
  let [cooked, cooking, dish] = [false, false, false];
  for (const [key, value] of entities) {
    if (key[0] !== 's') continue;
    const s = value as unknown as StationWire;
    if (s.cook) {
      if (s.cook.k === undefined) cooked = true;
      else cooking = true;
    }
    if (s.i?.t === 'food' && s.i.p !== BURNT) out.push(s.i.p);
    if (s.i?.t === 'plate' && s.i.c.includes(done)) dish = true;
  }
  const doughs = out.filter((p) => splitMix(p)[0] === base);
  if (held?.t === 'food') {
    const { p } = held;
    if (p === BURNT) return '燒焦了，拿去垃圾桶丟掉';
    if (p === done) return ware ? `點${ware}，把料裝進去` : send;
    if (splitMix(p)[0] === base) {
      const next = lacks(p)[0];
      return next ? `放到空檯面上，再把${partName(next)}疊上去` : `點${oven}，放進去${STEPS[process]}`;
    }
    if (needs.includes(`${p}+`)) return '點砧板，會自動切好';
    return doughs.some((d) => lacks(d).includes(p))
      ? `點檯面上的${name(base)}，把${name(p)}疊上去`
      : `先放到空檯面上，再去拿${name(base)}`;
  }
  if (dish) return `點裝好的${ware ?? '餐點'}，再${send}`;
  if ((cooked || cooking) && ware) return `${STEPS[process]}好前先去拿一個${ware}`;
  // 最接近做好的那一份
  const best = [...doughs].sort((a, b) => lacks(a).length - lacks(b).length)[0];
  if (!best) return `點${name(base)}箱，拿一份${name(base)}`;
  const next = lacks(best)[0];
  if (!next) return `點疊好的${name(base)}，拿去${STEPS[process]}`;
  if (out.includes(next)) return `點${partName(next)}，拿去疊在${name(base)}上`;
  return `點${name(next)}箱，拿一份${name(next)}`;
}

/** 自助餐：先給坐下的客人空盤，再把餐檯補滿 */
function coachBuffet(entities: Entities, held: Item | undefined): string {
  const stock: { dish: string; stock: number }[] = [];
  const out: Part[] = [];
  const cooked: Part[] = [];
  const cooking: Part[] = [];
  let waits = false;
  for (const [key, value] of entities) {
    if (key[0] === 'o') {
      const { buf } = value as unknown as OrderWire;
      if (buf?.s === 'plate' && !buf.p) waits = true;
    }
    if (key[0] !== 's') continue;
    const s = value as unknown as StationWire;
    if (s.buf) stock.push(s.buf);
    if (s.cook) (s.cook.k === undefined ? cooked : cooking).push(s.cook.p);
    if (s.i?.t === 'food' && s.i.p !== BURNT) out.push(s.i.p);
  }
  const dishes = stock.map(({ dish, stock }) => {
    const { name, parts } = recipeOf(dish);
    const { process, item } = parsePart(parts[0]!);
    const raw = ingredientOf(item);
    return { name, done: parts[0]!, process, item, raw, food: INGREDIENTS[raw] ?? raw, stock };
  });
  const fill = (part: Part) => {
    const d = dishes.find((x) => x.done === part);
    return d ? `點餐檯補${d.name}，不用盤子一次3份` : '現在用不到，拿去垃圾桶';
  };
  if (held?.t === 'plate') {
    if (held.d) return '拿去水槽洗';
    if (held.c.length > 0) return fill(held.c[0]!);
    return waits ? '把空盤端給坐下的客人，他會自己去夾' : '等下一位客人坐下，再把空盤給他';
  }
  if (held?.t === 'food') {
    if (held.p === BURNT) return '燒焦了，拿去垃圾桶丟掉';
    if (parsePart(held.p).process) return fill(held.p);
    const d = dishes.find((x) => x.raw === ingredientOf(held.p));
    if (d && isCut(d.item) && !isCut(held.p)) return '點砧板，會自動切好';
    return d?.process ? `點${WHERE[d.process]}，放進去${STEPS[d.process]}` : fill(held.p);
  }
  if (waits) return '點盤子堆，拿一個空盤給坐下的客人';
  const ready = dishes.find((d) => cooked.includes(d.item));
  if (ready?.process) return `點${WHERE[ready.process]}，拿起${STEPS[ready.process]}好的${ready.name}`;
  const cut = dishes.find((d) => isCut(d.item) && out.includes(d.item));
  if (cut) return `點砧板，拿起切好的${cut.food}`;
  // 先做最缺、而且還沒有人在煮的
  const busy = (d: (typeof dishes)[number]) => Number(cooking.includes(d.item));
  const [next] = [...dishes].sort((a, b) => busy(a) - busy(b) || a.stock - b.stock);
  return next ? `點${next.food}箱，做${next.name}來補餐檯` : '看哪一格餐檯空了，先補那一道';
}

/** 哪些關卡畫面上要有教學提示框：教學關、分兩個畫面的關卡（試玩問題 53）、有新玩法的關卡（問題 83） */
export const showsCoach = (level: LevelDef): boolean =>
  level.teach === true || (level.screens?.length ?? 0) >= 2 || level.id in LESSONS;

/**
 * 雙畫面關開局先教換區（試玩問題 53）：4-5、4-6 不是教學關，以前開局完全沒提示，
 * 今日菜單也沒提點門去另一區。只看場上狀態：人還在出生那一區、第一道菜還沒送出時說；
 * 自己走過門墊到另一區就學會了，不再說（照教學提示的消失規則：淡掉、卡住再出現）。
 */
/** 雙畫面關卡是否靠樓梯換層（1-5、1-6、2-6），而非門墊 */
const hasStairs = (level: LevelDef): boolean => level.map.some((row) => row.includes('X'));

/** 空間較密的雙畫面關卡使用短句換區提示，避免蓋住時鐘、候位客人、工作檯或玩家 */
export const SHORT_COACH_LEVELS: ReadonlySet<string> = new Set(['1-4', '1-5', '1-6', '2-6']);

/** 整間一個模型的雙畫面店：另一區畫面上就看得到、沒有畫門墊，直接點那邊就走過去（問題 84） */
export const OPEN_VIEW_LEVELS: ReadonlySet<string> = new Set(['1-4', '2-5']);

function zoneCoach(level: LevelDef, chef: ChefWire, me: number): string | null {
  const screens = level.screens;
  if (!screens || screens.length < 2) return null;
  const tool = hasStairs(level) ? '樓梯' : '門墊';
  const short = SHORT_COACH_LEVELS.has(level.id);
  const tail = short ? '' : '，兩區換著做';
  const go = (zone: string) =>
    OPEN_VIEW_LEVELS.has(level.id) ? `點${zone}那邊${tail}` : `點${tool}去${zone}${tail}`;
  const [a, b] = [screens[0]!, screens[1]!];
  // 兩區共用的那一排／欄就是門墊排；座標在共用排上還沒換過去
  const seamY = Math.max(a[1], b[1]);
  const seamX = Math.max(a[0], b[0]);
  const stacked = seamY === Math.min(a[1] + a[3] - 1, b[1] + b[3] - 1);
  const sideBySide = seamX === Math.min(a[0] + a[2] - 1, b[0] + b[2] - 1);
  if (!stacked && !sideBySide) return go('另一區');
  const seam = stacked ? seamY : seamX;
  const low = stacked ? (a[1] < b[1] ? 0 : 1) : a[0] < b[0] ? 0 : 1;
  const side = (x: number, y: number): number | null => {
    const at = stacked ? y : x;
    return at < seam - 0.45 ? low : at > seam + 0.45 ? 1 - low : null;
  };
  const spawn = level.spawns[me];
  const from = spawn ? side(spawn[0], spawn[1]) : null;
  const now = side(chef.x / Q, chef.y / Q);
  if (from !== null && now !== null && now !== from) return null;
  const other = 1 - (now ?? from ?? low);
  const zone = level.zones?.find((z) => side(z.cell[0], z.cell[1]) === other)?.name;
  return go(zone ?? '另一區');
}

/**
 * 教學關的一句提示：下一步點哪裡。只看場上狀態，不記進度，所以誰做、先做哪一步都不會講錯。
 * 送出第一道菜之後就不再提示。雙畫面關不是教學關時，開局只教點門墊換區（問題 53）。
 */
export function coachLine(entities: Entities, level: LevelDef, me: number): string | null {
  const board = read<BoardWire>(entities, 'g');
  const recipe = level.cycle[0]?.[0];
  const chef = read<ChefWire>(entities, `c${me}`);
  if (!recipe || !chef || !board || board.served > 0) return null;
  const zone = zoneCoach(level, chef, me);
  if (zone) return zone;
  if (!level.teach) return null;
  if (chef.h?.t === 'plate' && chef.h.n && level.service !== 'buffet') return '把盤子放到盤架或空檯面';
  if (level.service === 'buffet') return coachBuffet(entities, chef.h);
  if (level.service === 'table' && !chef.h)
    for (const [key, value] of entities)
      if (key[0] === 'o' && (value as unknown as OrderWire).ask) return '點客人的桌子，先幫他點餐';
  if (recipeOf(recipe).assemble) return coachMix(entities, level, recipe, chef.h);
  const { parts, container } = recipeOf(recipe);
  const part = parts[0]!;
  const { process, item } = parsePart(part);
  const raw = INGREDIENTS[ingredientOf(item)] ?? item;
  const send = level.service === 'table' ? '端到客人的桌子' : '點出餐口送出去';
  const ware = container ? WARE[container] : null;

  const held = chef.h;
  if (held?.t === 'plate') {
    if (held.d) return '拿去水槽洗';
    const missing = parts.find((p) => !held.c.includes(p));
    if (!missing) return send;
    const next = parsePart(missing).process;
    return next ? `點煮好的${WHERE[next]}，把它盛起來` : `再去拿${partName(missing)}`;
  }
  if (held?.t === 'food') {
    if (held.p === BURNT) return '燒焦了，拿去垃圾桶丟掉';
    if (!isCut(held.p) && isCut(item)) return '點砧板，會自動切好';
    if (!parsePart(held.p).process && process) return `點${WHERE[process]}，放進去${STEPS[process]}`;
    return ware ? `點${ware}，把料裝進去` : send;
  }
  let [cooked, cooking, cut, dish] = [false, false, false, false];
  for (const [key, value] of entities) {
    if (key[0] !== 's') continue;
    const s = value as unknown as StationWire;
    if (s.cook) {
      if (s.cook.k === undefined) cooked = true;
      else cooking = true;
    }
    if (s.i?.t === 'food' && s.i.p === item && isCut(item)) cut = true;
    if (s.i?.t === 'plate' && !s.i.d && s.i.c.length > 0) dish = true;
  }
  if (dish) return `點裝好的${ware ?? '餐點'}，再${send}`;
  if ((cooked || cooking) && ware) return `煮好前先去拿一個${ware}`;
  if (cut) return `點砧板，拿起切好的${raw}`;
  if (recipeOf(recipe).dispense) return `點${raw}機，拿一份${raw}`;
  return `點${raw}箱，拿一份${raw}`;
}

// ───────── 訂單 ─────────
/** 剩餘耐心比例 → 綠黃紅；和小費的分級一致 */
export const moodOf = (left: number): Mood => RULES.tips.find((t) => left > t.patienceAbove)?.color ?? 'red';

export interface OrderView {
  key: string;
  /** more：一批一樣的東西還差幾份，畫成「×幾」；一份一份的沒有 */
  dishes: { id: string; name: string; done: boolean; more?: number }[];
  /** 剩餘耐心 0–1；教學關還沒開始倒數時是 1 */
  left: number;
  mood: Mood;
  /** 還沒有人去點餐：不知道要什麼 */
  asking: boolean;
  hurry: boolean;
  again: boolean;
  /** 坐哪張椅子，櫃檯模式是 null */
  table: string | null;
  /** 櫃檯模式：站在第幾個站位 */
  stand: number | undefined;
  /** 哪個 tick 出現的 */
  born: number;
  /** 自己夾菜的店：還在等空盤、正在想；其他時候（和其他店）沒有 */
  waiting?: 'plate' | 'think';
}

export function orderViews(entities: Entities, tick: number): OrderView[] {
  const out: { n: number; view: OrderView }[] = [];
  for (const [key, value] of entities) {
    if (key[0] !== 'o') continue;
    const o = value as unknown as OrderWire;
    const left = o.d === null ? 1 : Math.min(1, Math.max(0, (o.d - tick) / Math.max(1, o.n)));
    out.push({
      n: Number(key.slice(1)),
      view: {
        key,
        dishes: groupDishes(o.r).map(({ id, at }) => {
          const more = at.filter((i) => ((o.got >> i) & 1) === 0).length;
          return { id, name: recipeOf(id).name, done: more === 0, ...(at.length > 1 && { more }) };
        }),
        left,
        mood: moodOf(left),
        asking: o.ask === 1,
        hurry: o.hurry === 1,
        again: o.again === 1,
        table: o.at ?? null,
        stand: o.stand,
        born: o.b,
        ...((o.buf?.s === 'plate' || o.buf?.s === 'think') && { waiting: o.buf.s }),
      },
    });
  }
  // 照出現順序排：位置不跳來跳去，才記得住哪張是誰的
  return out.sort((a, b) => a.n - b.n).map((o) => o.view);
}

// ───────── 分數與時間 ─────────
export interface BoardView {
  score: number;
  /** 剩餘秒數；還沒開始計時是 null */
  seconds: number;
  stars: number;
  /** 下一顆星要幾分；已經三星是 null */
  next: number | null;
  /** 分數條 0–1：三顆星平均排開，每一段各自往上爬，門檻靠得再近也不會疊在一起 */
  fill: number;
  rush: boolean;
  easy: boolean;
  /** 半場變化還有幾秒；不在預告時間內是 null */
  half: number | null;
}

function climb(score: number, marks: readonly number[]): number {
  let from = 0;
  for (const [k, to] of marks.entries()) {
    if (score < to) return (k + Math.max(0, score - from) / Math.max(1, to - from)) / marks.length;
    from = to;
  }
  return 1;
}

export function boardView(entities: Entities, tick: number, level?: LevelDef): BoardView | null {
  const g = read<BoardWire>(entities, 'g');
  if (!g) return null;
  const [one, two, three] = g.marks;
  const stars = g.score >= three ? 3 : g.score >= two ? 2 : g.score >= one ? 1 : 0;
  const left = Math.max(0, g.end - tick);
  const toHalf = g.half === undefined ? null : (g.half - tick) / TICK_HZ;
  const warn = level?.change?.warnSec ?? 10;
  return {
    score: g.score,
    seconds: Math.ceil(left / TICK_HZ),
    stars,
    next: (g.marks as readonly number[])[stars] ?? null,
    fill: climb(g.score, g.marks),
    rush: left <= RULES.rushTicks,
    easy: g.easy === 1,
    half: toHalf !== null && toHalf > 0 && toHalf <= warn ? Math.ceil(toHalf) : null,
  };
}

/** 這一局的三條星線；廚房的狀態還沒到就是 null */
export const marksOf = (entities: Entities): readonly number[] | null =>
  read<BoardWire>(entities, 'g')?.marks ?? null;

/** 校門口上課鐘狀態（2-5：店面與校門口兩個畫面都顯示） */
export interface BellView {
  wave: number;
  active: boolean;
  ringing: boolean;
  urgent: boolean;
  /** 倒數中＝距離打鐘剩幾秒；等待中＝距離下次倒數剩幾秒 */
  seconds: number;
  /** 倒數進度 0–1 */
  progress: number;
  total: number;
  got: number;
  lost: number;
  students: number;
  prep: number;
  stall: number;
  cap: number;
}

export function bellView(entities: Entities, tick: number): BellView | null {
  const b = read<BellWire>(entities, 'b');
  if (!b) return null;
  const ringing = b.ring !== undefined && tick - b.ring < 3 * TICK_HZ;
  const leftSec = Math.max(0, Math.ceil((b.at - tick) / TICK_HZ));
  const nextWarnSec = Math.max(0, Math.ceil((b.warn - tick) / TICK_HZ));
  const span = Math.max(1, b.at - b.warn);
  const progress = b.active ? Math.min(1, Math.max(0, (tick - b.warn) / span)) : 0;
  return {
    wave: b.wave,
    active: b.active,
    ringing,
    urgent: b.active && leftSec <= 10,
    seconds: b.active ? leftSec : nextWarnSec,
    progress,
    total: b.total,
    got: b.got,
    lost: b.lost,
    students: b.students.length,
    prep: b.prep.length,
    stall: b.stall.length,
    cap: b.cap,
  };
}

/** 這一關怎麼做生意，一句話。單數位置（第 2、4…段）是要加粗的動作 */
export const howTo = (level: LevelDef): string[] => {
  let base: string[];
  if (level.bell) {
    base = ['做好飯糰、豆漿、三明治放', '備餐檯', '，一次端', '3份', '搬到', '攤位', '給學生自取'];
  } else if (level.seating?.mode === 'player') {
    base = ['點候位客', '帶位', '，走到桌邊', '入座', '；剛好坐滿小費多三成，吃完', '收碗盤'];
  } else if (level.flow?.window) {
    base = ['外帶做好', '點窗外客人', '交給他，內用走到桌邊', '點餐', '，做好', '端過去'];
  } else if (level.service === 'table') base = ['走到桌邊', '點餐', '，做好', '端過去', '，吃完', '收盤子'];
  else if (level.service === 'buffet') {
    const drinks = menuOf(level).some((id) => recipeOf(id).container === null);
    const own = level.guestPlate
      ? ['客人坐下先給', '空盤', '，他選好了自己夾，我們做好', '直接點餐檯補', '，不用盤子，一次補', '3份']
      : ['客人選好了', '自己到餐檯夾', '，我們做好', '直接點餐檯補', '，不用盤子，一次補', '3份'];
    base = drinks ? [...own, '；飲料', '放到他桌上'] : own;
  } else {
    const { container } = level;
    const pack = container === 'bag' || container === 'box' ? `，做好裝進${WARE[container]}，` : '，做好';
    base = ['看客人', '頭上的單', pack, '端到出餐口'];
  }
  // 第一次遇到補貨的那一關，今日菜單先講（問題 83）
  if (LESSONS[level.id]?.includes('restock')) base = [...base, '；賣完要', '搬箱補貨'];
  // 今日菜單也要先講換區（試玩問題 53）：雙畫面關補一句點門墊或樓梯，單畫面關不出現
  return (level.screens?.length ?? 0) >= 2
    ? [
        ...base,
        hasStairs(level) ? '；點樓梯' : OPEN_VIEW_LEVELS.has(level.id) ? '；點另一邊' : '；點門墊',
        '換區',
      ]
    : base;
};

/** 載入時看的提示，挑一句 */
export const tipsFor = (level: LevelDef): string[] => [
  howTo(level).join(''),
  '泡泡上的圓圈是客人的耐心，變紅的先做',
  '鍋子裡的東西煮好要趕快拿，放太久會燒焦',
];

export const clock = (seconds: number): string =>
  `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;

/** 指名結帳：誰被叫到、還剩多少時間可以全拿 */
export interface CallView {
  at: string;
  /** 櫃檯模式：站在第幾個站位 */
  stand: number | undefined;
  seat: number | null;
  /** 全額拿的剩餘時間 0–1 */
  left: number;
  money: number;
}

export function callView(entities: Entities, tick: number): CallView | null {
  const n = read<CallWire>(entities, 'n');
  if (!n) return null;
  return {
    at: n.at,
    stand: n.stand,
    seat: n.seat,
    left: Math.min(1, Math.max(0, 1 - (tick - n.k) / Math.max(1, n.g))),
    money: n.pay + n.tip,
  };
}

// ───────── 事件 → 提示與飄字 ─────────
const NOPE: Readonly<Record<EventMap['nope']['why'], string>> = {
  taken: '那裡已經有東西了',
  wrong: '這個放不進去',
  order: '現在沒有人點這道',
  far: '走不過去',
  closed: '半場才開放',
  busy: '還在煮，等一下',
  none: '這裡沒有乾淨的盤子，去拿洗好的或快去洗',
  call: '客人叫的是別人',
  wait: '先等前面的客人結帳',
  incomplete: '料還沒組齊，組好再進烤箱',
  full: '餐檯已經滿了',
  stack: '手上是一疊盤子，先放到盤架或空檯面',
  cut: '先切一切',
  bread: '先沾粉',
  plate: '先給他一個空盤',
  self: '這道放到餐檯，客人自己夾',
  thinking: '他還在看菜單',
  small: '這桌位子不夠坐',
  dirty: '桌子還沒收，先收碗盤再帶位',
  near: '走到那張桌子旁邊才能入座',
  led: '別人正在帶這一組',
  empty: '沒貨了，去倉庫搬箱補貨',
  'need-bowl': '這道要用碗裝',
  'need-plate': '這道要用盤子裝',
};

const detail = (e: GameEvent): Record<string, unknown> =>
  typeof e.x === 'object' && e.x !== null && !Array.isArray(e.x) ? (e.x as Record<string, unknown>) : {};

/** 要給自己看的一句提示；null = 不用說 */
export function toastOf(e: GameEvent, me: number, nameOf: (seat: number) => string): string | null {
  const mine = e.seat === me;
  const x = detail(e);
  switch (e.e as keyof EventMap) {
    case 'nope':
      return mine || e.seat === undefined ? (NOPE[x.why as keyof typeof NOPE] ?? null) : null;
    case 'fire':
      return '著火了！走過去滅火';
    case 'rush':
      return '最後 30 秒！';
    case 'party':
      return `一桌 ${Number(x.size)} 位客人快到了，先把大桌收好`;
    case 'collect': {
      const late = Number(x.late ?? 0);
      return mine && late > 0 ? `來晚了，少收 $${late}` : null;
    }
    case 'call':
      return !mine && e.seat !== undefined ? `客人叫 ${nameOf(e.seat)} 去結帳` : null;
    case 'bell':
      return x.kind === 'warn'
        ? '上課鐘快響了！快把備餐搬到攤位'
        : `打鐘了！沒拿到的學生離開（${Number(x.lost ?? 0)} 位）`;
    default:
      return null;
  }
}

/** 地圖上飄起來的數字：+45、−5 */
export function floatOf(e: GameEvent): { text: string; good: boolean } | null {
  const x = detail(e);
  const num = (key: string) => (typeof x[key] === 'number' ? (x[key] as number) : 0);
  const gain = (n: number) => (n > 0 ? { text: `+${n}`, good: true } : null);
  const loss = (n: number) => (n ? { text: `−${Math.abs(n)}`, good: false } : null);
  switch (e.e as keyof EventMap) {
    case 'serve':
      return gain(num('pay') + num('tip'));
    case 'collect':
      return gain(num('pay'));
    case 'tip':
      return gain(num('tip'));
    case 'burnt':
    case 'miss':
      return loss(num('pay'));
    default:
      return null;
  }
}

// ───────── 選關 ─────────
export interface LevelView {
  level: LevelDef;
  open: boolean;
  /** 還沒做完，顯示「即將開放」 */
  soon: boolean;
  /** 還沒解鎖時要先過哪一關 */
  need: string | null;
  stars: number;
  score: number | null;
}

/** unlocked：房間裡大家解鎖的聯集（伺服器算的）；星數只看自己的最佳紀錄 */
/** 關卡卡片上的難度。每個場地第幾關決定忙碌程度（scoring.v1.json 的 stages） */
const HARD = ['入門', '簡單', '普通', '普通', '困難', '困難'] as const;
export const hardOf = (level: LevelDef): string => HARD[Math.min(level.index, HARD.length) - 1]!;

export function levelViews(
  venue: VenueDef['id'],
  unlocked: ReadonlySet<string> | null,
  records: ReadonlyMap<string, LevelRecord>,
): LevelView[] {
  const stars = Object.fromEntries([...records].map(([id, r]) => [id, r.stars]));
  return levelsOf(venue).map((level) => {
    const open = unlocked ? unlocked.has(level.id) : isOpen(level, stars, {});
    const soon = !open && isSoon(level.id);
    const mine = records.get(level.id);
    return {
      level,
      open,
      soon,
      need: open || soon ? null : (gateOf(level)?.name ?? null),
      stars: mine?.stars ?? 0,
      score: mine?.score ?? null,
    };
  });
}

/** 大廳清單裡，這一關後面第一個開得了的關卡 */
export function nextOpen(
  id: string,
  unlocked: ReadonlySet<string> | null,
  records: ReadonlyMap<string, LevelRecord>,
): LevelDef | undefined {
  const cards = VENUES.flatMap((v) => levelViews(v.id, unlocked, records));
  const at = cards.findIndex((c) => c.level.id === id);
  return at < 0 ? undefined : cards.slice(at + 1).find((c) => c.open)?.level;
}

export const totalStars = (records: ReadonlyMap<string, LevelRecord>): number =>
  LEVELS.reduce((sum, l) => sum + (records.get(l.id)?.stars ?? 0), 0);
/** 現在拿得到的星數上限，不算還沒開放的關卡 */
export const MAX_STARS = LEVELS.filter((l) => !isSoon(l.id)).length * 3;

export const venueOf = (level: LevelDef | undefined): VenueDef =>
  VENUES.find((v) => v.id === level?.venue) ?? VENUES[0]!;

// ───────── 結算 ─────────
export interface ResultLine {
  label: string;
  value: number;
}

export function resultLines(r: ResultInfo): ResultLine[] {
  const { dishes, tips, late, left, burnt } = r.lines;
  const all: ResultLine[] = [
    // 和每個人「送出幾份」同一種算法：一樣一份，飲料也算
    { label: `出餐 ${r.portions ?? r.served} 份`, value: dishes },
    { label: '小費', value: tips },
    { label: '結帳來晚了', value: -late },
    { label: `客人離開 ${r.missed} 位`, value: -left },
    { label: '燒焦', value: -burnt },
  ];
  // 沒發生的扣分不列，免得看起來像做錯了什麼
  return all.filter((l, i) => i === 0 || l.value !== 0);
}

/** 下鍋幾次，照這一關實際的做法說：披薩店不是「煮好 3 鍋」（試玩問題 39） */
const DONE_TIMES: Partial<Record<Process, (n: number) => string>> = {
  boil: (n) => `煮好 ${n} 鍋`,
  bake: (n) => `烤好 ${n} 個披薩`,
  fry: (n) => `炸好 ${n} 份`,
  grill: (n) => `煎好 ${n} 份`,
  stirfry: (n) => `炒好 ${n} 份`,
};

export function cookedLine(level: LevelDef | undefined, n: number): string {
  const used = new Set<Process>();
  for (const id of level ? menuOf(level) : []) {
    const { assemble, parts } = recipeOf(id);
    if (assemble) used.add(assemble.process);
    for (const part of parts) {
      const { process } = parsePart(part);
      // 飲料機裝飲料不算下鍋
      if (process && process !== 'pour') used.add(process);
    }
  }
  const [only, more] = used;
  // 一關有兩種以上的做法，就不指哪一種
  return (only && !more && DONE_TIMES[only]?.(n)) || `下廚 ${n} 次`;
}

/** 每個人最亮眼的一件事：只誇獎、不排名（BENCHMARK §5） */
export function praise(r: ResultInfo, seat: number): string {
  const s = r.stats[seat];
  const fallback = r.crew <= 1 ? '獨自撐完全場' : '一起撐完全場';
  if (!s) return fallback;
  // 自助餐的菜是客人自己夾的，我們送的是空盤和飲料，不能寫成幾份餐
  const level = levelById(r.level);
  const buffet = level?.service === 'buffet';
  const all: [number, string][] = [
    [s.served * 1.3, buffet ? `送盤子飲料 ${s.served} 次` : `送出 ${s.served} 份餐`],
    [s.cooked * 1.1, cookedLine(level, s.cooked)],
    [s.cut, `切了 ${s.cut} 次`],
    [s.plated * 0.9, `裝了 ${s.plated} 盤`],
    [s.washed, `洗了 ${s.washed} 個盤子`],
    [s.fires * 4, `滅了 ${s.fires} 次火`],
  ];
  const best = all.reduce((a, b) => (b[0] > a[0] ? b : a));
  return best[0] > 0 ? best[1] : fallback;
}

/** 快捷表情。編號就是協定裡的 id；字要短，忙的時候一眼看懂 */
export const EMOTES = [
  { icon: '🔪', text: '我來切！' },
  { icon: '🍽️', text: '給我盤子' },
  { icon: '🔥', text: '快燒焦了' },
  { icon: '🙋', text: '幫我一下' },
  { icon: '🎉', text: '好耶！' },
  { icon: '🙏', text: '抱歉！' },
] as const;
