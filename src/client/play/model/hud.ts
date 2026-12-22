import { TICK_HZ } from '../../../shared/config.ts';
import type { Json } from '../../../shared/entities.ts';
import { gateOf, isUnlocked, LEVELS, levelsOf, VENUES } from '../../../shared/levels/index.ts';
import type { LevelDef, VenueDef } from '../../../shared/levels/types.ts';
import type { GameEvent, ResultInfo } from '../../../shared/protocol.ts';
import { INGREDIENTS, ingredientOf, isCut, parsePart, recipeOf } from '../../../shared/recipes.ts';
import { type Mood, RULES } from '../../../shared/sim/rules.ts';
import {
  type BoardWire,
  BURNT,
  type CallWire,
  type EventMap,
  type Item,
  type OrderWire,
  type Part,
} from '../../../shared/sim/types.ts';
import type { LevelRecord } from '../../contract.ts';

/** 把遊戲狀態換成畫面要顯示的內容。純函式，不碰 DOM；玩家看到的字都在這裡或 ui/ */

type Entities = ReadonlyMap<string, Json>;
const read = <T>(entities: Entities, key: string): T | undefined =>
  entities.get(key) as unknown as T | undefined;

// ───────── 食物的名字 ─────────
const COOKED = { boil: '煮好的', stirfry: '炒好的', grill: '煎好的', fry: '炸好的' } as const;

export function partName(part: Part): string {
  if (part === BURNT) return '燒焦了';
  const { process, item } = parsePart(part);
  const name = INGREDIENTS[ingredientOf(item)] ?? item;
  if (process === 'pour') return '奶茶';
  if (process) return COOKED[process] + name;
  return isCut(item) ? `切好的${name}` : name;
}

export const itemName = (item: Item): string => {
  if (item.t === 'food') return partName(item.p);
  if (item.d) return '用過的盤子';
  return item.c.length === 0 ? '空盤' : item.c.map(partName).join('＋');
};

// ───────── 訂單 ─────────
/** 剩餘耐心比例 → 綠黃紅；和小費的分級一致 */
export const moodOf = (left: number): Mood =>
  RULES.tips.find((t) => left > t.patienceAbove)?.color ?? 'red';

export interface OrderView {
  key: string;
  dishes: { id: string; name: string; done: boolean }[];
  /** 剩餘耐心 0–1；教學關還沒開始倒數時是 1 */
  left: number;
  mood: Mood;
  /** 還沒有人去點餐：不知道要什麼 */
  asking: boolean;
  hurry: boolean;
  named: boolean;
  again: boolean;
  /** 在哪張桌子，櫃檯模式是 null */
  table: string | null;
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
        dishes: o.r.map((id, i) => ({ id, name: recipeOf(id).name, done: ((o.got >> i) & 1) === 1 })),
        left,
        mood: moodOf(left),
        asking: o.ask === 1,
        hurry: o.hurry === 1,
        named: o.named === 1,
        again: o.again === 1,
        table: o.at ?? null,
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
  seconds: number | null;
  stars: number;
  /** 下一顆星要幾分；已經三星是 null */
  next: number | null;
  /** 分數條 0–1，滿格 = 三星 */
  fill: number;
  /** 前兩顆星在分數條的位置 0–1 */
  notches: [number, number];
  rush: boolean;
  easy: boolean;
  /** 半場變化還有幾秒；不在預告時間內是 null */
  half: number | null;
}

export function boardView(entities: Entities, tick: number, level?: LevelDef): BoardView | null {
  const g = read<BoardWire>(entities, 'g');
  if (!g) return null;
  const [one, two, three] = g.marks;
  const stars = g.score >= three ? 3 : g.score >= two ? 2 : g.score >= one ? 1 : 0;
  const left = g.end === null ? null : Math.max(0, g.end - tick);
  const toHalf = g.half === undefined ? null : (g.half - tick) / TICK_HZ;
  const warn = level?.change?.warnSec ?? 10;
  return {
    score: g.score,
    seconds: left === null ? null : Math.ceil(left / TICK_HZ),
    stars,
    next: (g.marks as readonly number[])[stars] ?? null,
    fill: Math.min(1, g.score / Math.max(1, three)),
    notches: [one / Math.max(1, three), two / Math.max(1, three)],
    rush: left !== null && left <= RULES.rushTicks,
    easy: g.easy === 1,
    half: toHalf !== null && toHalf > 0 && toHalf <= warn ? Math.ceil(toHalf) : null,
  };
}

export const clock = (seconds: number): string =>
  `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;

/** 指名結帳：誰被叫到、還剩多少時間可以全拿 */
export interface CallView {
  at: string;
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
  none: '沒有乾淨的盤子了，快去洗',
  call: '客人叫的是別人',
  wait: '先等前面的客人結帳',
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
    case 'collect': {
      const late = Number(x.late ?? 0);
      return mine && late > 0 ? `來晚了，少收 $${late}` : null;
    }
    case 'call':
      return !mine && e.seat !== undefined ? `客人叫 ${nameOf(e.seat)} 去結帳` : null;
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
  /** 還沒解鎖時要先過哪一關 */
  need: string | null;
  stars: number;
  score: number | null;
}

/** unlocked：房間裡大家解鎖的聯集（伺服器算的）；星數只看自己的最佳紀錄 */
export function levelViews(
  venue: VenueDef['id'],
  unlocked: ReadonlySet<string> | null,
  records: ReadonlyMap<string, LevelRecord>,
): LevelView[] {
  const stars = Object.fromEntries([...records].map(([id, r]) => [id, r.stars]));
  return levelsOf(venue).map((level) => {
    const open = unlocked ? unlocked.has(level.id) : isUnlocked(level, stars, {});
    const mine = records.get(level.id);
    return {
      level,
      open,
      need: open ? null : (gateOf(level)?.name ?? null),
      stars: mine?.stars ?? 0,
      score: mine?.score ?? null,
    };
  });
}

export const totalStars = (records: ReadonlyMap<string, LevelRecord>): number =>
  LEVELS.reduce((sum, l) => sum + (records.get(l.id)?.stars ?? 0), 0);
export const MAX_STARS = LEVELS.length * 3;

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
    { label: `出餐 ${r.served} 份`, value: dishes },
    { label: '小費', value: tips },
    { label: '結帳來晚了', value: -late },
    { label: `客人離開 ${r.missed} 位`, value: -left },
    { label: '燒焦', value: -burnt },
  ];
  // 沒發生的扣分不列，免得看起來像做錯了什麼
  return all.filter((l, i) => i === 0 || l.value !== 0);
}

/** 每個人最亮眼的一件事：只誇獎、不排名（BENCHMARK §5） */
export function praise(r: ResultInfo, seat: number): string {
  const s = r.stats[seat];
  const fallback = '一起撐完全場';
  if (!s) return fallback;
  const all: [number, string][] = [
    [s.served * 1.3, `送出 ${s.served} 份餐`],
    [s.cooked * 1.1, `煮好 ${s.cooked} 鍋`],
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
