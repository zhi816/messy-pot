import { LEVELS, levelsOf } from '../../../shared/levels/index.ts';
import type { LevelDef, VenueId } from '../../../shared/levels/types.ts';
import { DEFAULT_LOOK, type Look, parseLook } from '../../../shared/look.ts';
import { ingredientOf, parsePart, recipeOf, splitMix } from '../../../shared/recipes.ts';
import { BURNT, type Item } from '../../../shared/sim/types.ts';
import type { Box } from './bubbles.ts';
import { menuOf, partSteps } from './hud.ts';

/**
 * 介面的小圖都是拿遊戲裡的 3D 模型拍的（scene/pictures.ts），這裡決定每張叫什麼、哪些要先拍。
 * 直接寫餐點 id 就是那道菜；其他東西前面加種類，因為有些料和菜同名（蘿蔔糕）。
 */
export const rawPic = (ingredient: string): string => `raw:${ingredient}`;
export const toolPic = (step: string): string => `tool:${step}`;
export const warePic = (ware: string): string => `ware:${ware}`;
/** 造型寫進小圖的名字。公仔只看是哪一個，身上藏著的零件選項不同也是同一張圖 */
const lookKey = (look: Look): string => (look.who === 0 ? JSON.stringify(look) : String(look.who));
export function lookOf(key: string): Look {
  const saved: unknown = JSON.parse(key);
  return typeof saved === 'number' ? { ...DEFAULT_LOOK, who: saved } : parseLook(saved);
}
export const facePic = (look: Look): string => `face:${lookKey(look)}`;
/** 整個人，朋友格用 */
export const bodyPic = (look: Look): string => `body:${lookKey(look)}`;
export const hatPic = (look: Look, hat: number): string => `hat:${hat}-${look.hatColor}`;
/** 關卡縮圖 */
export const scenePic = (level: LevelDef): string => `scene:${level.id}`;
export const starPic = (on: boolean): string => (on ? 'star:on' : 'star:off');
export const COIN = 'coin';
export const BURNT_PIC = 'burnt';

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
  // 先組合再烤的（餅皮＋料）用底料的圖
  if (item.t === 'food')
    return item.p === BURNT ? BURNT_PIC : rawPic(ingredientOf(splitMix(parsePart(item.p).item)[0]!));
  const ware = warePic(level.container ?? 'plate');
  if (item.d || item.c.length === 0) return ware;
  const has = (id: string) => item.c.every((p) => recipeOf(id).parts.includes(p));
  return menuOf(level).find(has) ?? ware;
}

/** 這一關在遊戲中會用到的所有小圖，開局前拍完 */
export const levelPics = (level: LevelDef, looks: readonly Look[]): string[] => {
  const menu = menuOf(level);
  const parts = menu.flatMap(partSteps);
  return [
    ...menu,
    ...parts.flatMap((p) => [rawPic(p.item), ...p.steps.map(toolPic)]),
    warePic(level.container ?? 'plate'),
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
