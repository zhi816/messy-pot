import type { LevelDef } from '../levels/types.ts';
import { cookedPart, parsePart, recipeById } from '../recipes.ts';
import { RULES } from './rules.ts';
import type { Cookware, Item, Part, Ware, Work } from './types.ts';

/** 菜單查詢與鍋具狀態。都是純函式：伺服器用來判定，客戶端用來畫進度與提示。 */

export type HeatState = 'idle' | 'cooking' | 'done' | 'warn' | 'burnt';

export const heatOf = (ware: Cookware, tick: number): number =>
  ware.b + (ware.k === undefined ? 0 : Math.max(0, tick - ware.k));

export function heatState(ware: Cookware, tick: number): HeatState {
  const heat = heatOf(ware, tick);
  if (heat === 0 && ware.k === undefined) return 'idle';
  if (heat < RULES.cookTicks) return 'cooking';
  if (heat < RULES.cookTicks + RULES.warnTicks) return 'done';
  if (heat < RULES.cookTicks + RULES.burnTicks) return 'warn';
  return 'burnt';
}

export const isReady = (ware: Cookware, tick: number): boolean => {
  const s = heatState(ware, tick);
  return s === 'done' || s === 'warn';
};

export const workDone = (w: Work, tick: number): number =>
  Math.min(w.n, w.d + (w.k === undefined ? 0 : Math.max(0, tick - w.k)));

/** a 裡的每一樣，b 都有（含重複數量） */
function within(a: readonly string[], b: readonly string[]): boolean {
  const rest = [...b];
  return a.every((x) => {
    const i = rest.indexOf(x);
    if (i < 0) return false;
    rest.splice(i, 1);
    return true;
  });
}

/** 這一關的菜單決定哪些組合合理，避免做出沒有人點的東西 */
export class Menu {
  /** 每道菜盤子上要有的料 */
  private readonly dishes: { id: string; parts: Part[] }[];
  /** 每種鍋具煮得出來的組合 */
  private readonly pots: { ware: Ware; items: string[] }[] = [];

  constructor(level: LevelDef) {
    this.dishes = level.menu.map((m) => {
      const recipe = recipeById(m.r);
      if (!recipe) throw new Error(`關卡 ${level.id} 用了不存在的食譜 ${m.r}`);
      return { id: recipe.id, parts: [...recipe.parts].sort() };
    });
    for (const dish of this.dishes) {
      for (const part of dish.parts) {
        const { ware, items } = parsePart(part);
        if (ware) this.pots.push({ ware, items });
      }
    }
  }

  /** 盤子可不可以再加這些料 */
  canPlate(plate: readonly Part[], add: readonly Part[]): boolean {
    const all = [...plate, ...add];
    return this.dishes.some((d) => within(all, d.parts));
  }

  canCook(ware: Cookware, item: Part): boolean {
    if (ware.b > 0 || ware.k !== undefined) return false;
    const all = [...ware.c, item];
    return this.pots.some((p) => p.ware === ware.t && within(all, p.items));
  }

  /** 料齊了，可以開始煮 */
  isComplete(ware: Cookware): boolean {
    return this.pots.some(
      (p) => p.ware === ware.t && p.items.length === ware.c.length && within(ware.c, p.items),
    );
  }

  /** 盤子上的料剛好是哪一道菜 */
  dishOf(plate: readonly Part[]): string | null {
    return this.dishes.find((d) => d.parts.length === plate.length && within(plate, d.parts))?.id ?? null;
  }

  /** 每種鍋具會用到的組合（關卡檢查用） */
  get combos(): readonly { ware: Ware; items: string[] }[] {
    return this.pots;
  }
}

export const servingOf = (ware: Cookware): Part => cookedPart(ware.t, ware.c);

export const isWare = (item: Item | null | undefined): item is Cookware =>
  item?.t === 'pot' || item?.t === 'pan' || item?.t === 'fry';
