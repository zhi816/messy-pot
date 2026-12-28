import { LEVELS, levelsOf } from '../../../shared/levels/index.ts';
import type { LevelDef, VenueId } from '../../../shared/levels/types.ts';
import type { Look } from '../../../shared/look.ts';
import { ingredientOf, isBreaded, isCut, parsePart, recipeOf, splitMix } from '../../../shared/recipes.ts';
import { BURNT, type Item } from '../../../shared/sim/types.ts';
import type { Box } from './bubbles.ts';
import { menuOf, type PartStep, partSteps } from './hud.ts';

/**
 * 介面的小圖都是拿遊戲裡的 3D 模型拍的（scene/pictures.ts），這裡決定每張叫什麼、哪些要先拍。
 * 直接寫餐點 id 就是那道菜；其他東西前面加種類，因為有些料和菜同名（蘿蔔糕）。
 */
export const rawPic = (ingredient: string): string => `raw:${ingredient}`;
export const toolPic = (step: string): string => `tool:${step}`;
export const warePic = (ware: string): string => `ware:${ware}`;
/** 用過的容器小圖（問題 56：髒盤圖標不能跟乾淨盤一樣） */
export const dirtyPic = (ware: string): string => `dirty:${ware}`;
/** 小圖的名字 → 哪個角色 */
export const lookOf = (key: string): Look => ({ who: Number(key) });
export const facePic = (look: Look): string => `face:${look.who}`;
/** 整個人，朋友格用 */
export const bodyPic = (look: Look): string => `body:${look.who}`;
/** 關卡縮圖 */
export const scenePic = (level: LevelDef): string => `scene:${level.id}`;
export const starPic = (on: boolean): string => (on ? 'star:on' : 'star:off');
export const COIN = 'coin';
export const BURNT_PIC = 'burnt';

/** 一樣料的小圖：食材箱裡的樣子；機器上拿的畫機器 */
export const partPic = (p: PartStep): string => (p.tap ? toolPic(p.tap) : rawPic(p.item));

/** 這一關才第一次出現的菜 */
export const newDishes = (level: LevelDef): string[] => {
  const before = new Set(LEVELS.slice(0, LEVELS.indexOf(level)).flatMap(menuOf));
  return menuOf(level).filter((id) => !before.has(id));
};
/** 場地招牌上的菜：最後才學會的那道 */
export const signatureOf = (venue: VenueId): string => {
  const levels = levelsOf(venue);
  return levels.flatMap(newDishes).at(-1) ?? menuOf(levels[0]!)[0]!;
};

/** 手上的東西用哪張圖。只用開局前拍好的那些，遊戲中才不會為了拍照卡一下 */
export function heldPic(item: Item, level: LevelDef): string {
  if (item.t === 'food') {
    if (item.p === BURNT) return BURNT_PIC;
    const { process, item: inner } = parsePart(item.p);
    // 要沾粉的料：生的、切好的、沾好粉的、炸好的各拍一張，手上拿的是哪一步一看就知道（問題 23、31）
    if (breadStages(level).includes(item.p)) return rawPic(item.p);
    // 兩段烤：生麵糰(raw:dough) → 預烤餅底／鋪料餅底(raw:bake(dough)) → 成品(菜名圖)
    const par = parbakeStages(level);
    if (par.length > 0) {
      if (par.includes(item.p)) return rawPic(item.p);
      if (!process && par.includes(splitMix(inner)[0]!)) return rawPic(splitMix(inner)[0]!);
      if (process) {
        const finished = menuOf(level).find((id) => {
          const { parts } = recipeOf(id);
          return parts.length === 1 && parts[0] === item.p;
        });
        if (finished) return finished;
      }
    }
    // 先組合再烤的（餅皮＋料）用底料的圖
    return rawPic(ingredientOf(splitMix(inner)[0]!));
  }
  const ware = warePic(level.container ?? 'plate');
  if (item.d) return dirtyPic(level.container ?? 'plate');
  if (item.c.length === 0) return ware;
  const has = (id: string) => item.c.every((p) => recipeOf(id).parts.includes(p));
  return menuOf(level).find(has) ?? ware;
}

/** 這一關要沾粉的料，從生的到炸好的每一步 */
const breadStages = (level: LevelDef): string[] =>
  menuOf(level)
    .flatMap((id) => recipeOf(id).parts)
    .flatMap((part) => {
      const { item } = parsePart(part);
      if (item.includes('&') || !isBreaded(item)) return [];
      const raw = ingredientOf(item);
      return [raw, ...(isCut(item) ? [`${raw}+`] : []), item, part];
    });

/** 這一關有兩段烘烤（如 bake(dough)）時的預烤半成品小圖 */
const parbakeStages = (level: LevelDef): string[] => [
  ...new Set(
    menuOf(level)
      .map((id) => recipeOf(id).assemble?.base)
      .filter((base): base is string => base !== undefined && parsePart(base).process !== null),
  ),
];

/** 這一關在遊戲中會用到的所有小圖，開局前拍完 */
export const levelPics = (level: LevelDef, looks: readonly Look[]): string[] => {
  const menu = menuOf(level);
  const parts = menu.flatMap(partSteps);
  return [
    ...menu,
    ...parts.flatMap((p) => [rawPic(p.item), partPic(p), ...p.steps.map(toolPic)]),
    ...breadStages(level).map(rawPic),
    ...parbakeStages(level).map(rawPic),
    warePic(level.container ?? 'plate'),
    dirtyPic(level.container ?? 'plate'),
    BURNT_PIC,
    COIN,
    starPic(true),
    starPic(false),
    ...looks.map(facePic),
  ];
};

/** 這張小圖拍多大（px）：關卡縮圖是橫的，整道菜在今日菜單上放得很大 */
export const photoSize = (key: string): readonly [number, number] =>
  key.startsWith('scene:') ? [300, 200] : key.includes(':') ? [160, 160] : [240, 240];

/**
 * 還沒拍的小圖。一格只拍得了幾張，先拍等在畫面上的，再來是等一下會用到的（soon），
 * 最後才是選關那三十張縮圖。排隊中又被要一次（選到的那關），就移到前面。
 */
export class PhotoQueue {
  private list: { key: string; rank: number }[] = [];
  private readonly asked = new Set<string>();

  get size(): number {
    return this.list.length;
  }
  want(key: string, soon = false): void {
    const at = this.list.findIndex((x) => x.key === key);
    if (at < 0 && this.asked.has(key)) return;
    const again = at >= 0;
    if (again && soon) return;
    if (again) this.list.splice(at, 1);
    this.add(key, soon ? 1 : key.startsWith('scene:') && !again ? 2 : 0);
  }
  /** 拍過也要重拍 */
  retake(key: string): void {
    if (!this.list.some((x) => x.key === key)) this.add(key, 0);
  }
  private add(key: string, rank: number): void {
    this.asked.add(key);
    const at = this.list.findIndex((x) => x.rank > rank);
    this.list.splice(at < 0 ? this.list.length : at, 0, { key, rank });
  }
  /** 接下來的 n 張，還留在隊伍裡 */
  next(n: number): string[] {
    return this.list.slice(0, n).map((x) => x.key);
  }
  take(): string {
    return this.list.shift()!.key;
  }
}

/** 把幾張小圖一排一排擺進畫布，擺不下的留到下一次。照順序，不跳過 */
export function layOut(sizes: readonly (readonly [number, number])[], width: number, height: number): Box[] {
  const out: Box[] = [];
  let [x, y, row] = [0, 0, 0];
  for (const [w, h] of sizes) {
    if (x + w > width) [x, y, row] = [0, y + row, 0];
    if (x + w > width || y + h > height) break;
    out.push({ x, y, w, h });
    x += w;
    row = Math.max(row, h);
  }
  return out;
}
