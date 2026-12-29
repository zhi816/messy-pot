import type { LevelDef } from '../levels/types.ts';
import {
  type Container,
  INGREDIENTS,
  ingredientOf,
  isAssembled,
  isBreaded,
  isCut,
  mixParts,
  parsePart,
  type RecipeDef,
  recipeOf,
  splitMix,
} from '../recipes.ts';
import { RULES } from './rules.ts';
import { BURNT, type Cooking, type Part, type Process, type Work } from './types.ts';

/** 菜單查詢與火候。都是純函式：伺服器用來判定，客戶端用來畫進度與提示。 */

export type HeatState = 'cooking' | 'done' | 'warn' | 'burnt';

export const cookTicks = (process: Process): number =>
  process === 'pour' ? RULES.pourTicks : RULES.cookTicks;

export function heatState(process: Process, c: Cooking, tick: number): HeatState {
  if (c.k === undefined) return 'done';
  const over = tick - c.k - cookTicks(process);
  if (over < 0) return 'cooking';
  if (process === 'pour' || over < RULES.warnTicks) return 'done';
  return over < RULES.burnTicks ? 'warn' : 'burnt';
}

export const isReady = (process: Process, c: Cooking, tick: number): boolean => {
  const s = heatState(process, c, tick);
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

/** 這一關的菜單（含半場後的）決定哪些組合合理，避免做出沒有人點的東西 */
export class Menu {
  readonly dishes: readonly RecipeDef[];
  /** 'boil/pork+' → 一次可以盛幾份 */
  private readonly batches = new Map<string, number>();
  private readonly cuts = new Set<Part>();
  private readonly breads = new Set<Part>();
  private readonly assembles = new Set<Part>();

  constructor(level: LevelDef) {
    const ids = new Set([...level.cycle, ...(level.change?.orderCycle ?? [])].flat());
    this.dishes = [...ids].map(recipeOf);
    for (const dish of this.dishes) {
      for (const part of dish.parts) {
        const { process, item } = parsePart(part);
        for (const piece of splitMix(item)) {
          if (isBreaded(piece)) {
            const pre = piece.slice(0, -1);
            this.breads.add(pre);
            if (isCut(pre)) this.cuts.add(ingredientOf(pre));
          } else if (isAssembled(piece)) {
            this.assembles.add(ingredientOf(piece));
          } else if (isCut(piece)) {
            this.cuts.add(ingredientOf(piece));
          }
        }
        if (!process) continue;
        const key = `${process}/${item}`;
        this.batches.set(key, Math.max(this.batches.get(key) ?? 1, dish.batch));
      }
    }
  }

  /** 生的、而且菜單裡有切過的寫法 */
  canCut(p: Part): boolean {
    return p in INGREDIENTS && this.cuts.has(p);
  }

  /** 生的、而且菜單裡要在組裝檯 A 包的食材（例如飯糰白飯） */
  canAssemble(p: Part): boolean {
    return p in INGREDIENTS && this.assembles.has(p);
  }

  /** 這份料在菜單裡下一步是不是沾粉 */
  canBread(p: Part): boolean {
    return this.breads.has(p);
  }

  /** 這個設備煮不煮這樣料；可以的話回傳能盛幾份 */
  canCook(process: Process, item: Part): number {
    return this.batches.get(`${process}/${item}`) ?? 0;
  }

  /** 先組合再烤：把 addItem 疊到 baseItem 上；可以的話回傳合併後的規範化 Part，不行回傳 null */
  canCombine(baseItem: Part, addItem: Part): Part | null {
    if (
      baseItem === BURNT ||
      addItem === BURNT ||
      parsePart(baseItem).process !== null ||
      parsePart(addItem).process !== null
    ) {
      return null;
    }
    const basePieces = splitMix(baseItem);
    const addPieces = splitMix(addItem);
    const all = [...basePieces, ...addPieces];
    const match = this.dishes.find(
      (d) => d.assemble && basePieces[0] === d.assemble.base && within(all, d.assemble.needs),
    );
    return match ? mixParts(match.assemble!.base, [...basePieces.slice(1), ...addPieces]) : null;
  }

  /** 這份生料是不是某道「先組合再烤」料理的半成品（還沒湊齊不能進烤箱） */
  isIncomplete(process: Process, item: Part): boolean {
    if (item === BURNT || parsePart(item).process !== null) return false;
    const pieces = splitMix(item);
    return this.dishes.some(
      (d) =>
        d.assemble?.process === process &&
        pieces[0] === d.assemble.base &&
        pieces.length < d.assemble.needs.length &&
        within(pieces, d.assemble.needs),
    );
  }

  /** 容器裡可不可以再加這些料；有給 container 時也會檢查碗或盤是否相符 */
  canPlate(plate: readonly Part[], add: readonly Part[], container?: Container): boolean {
    const all = [...plate, ...add];
    return this.dishes.some(
      (d) =>
        d.container !== null &&
        (container === undefined || d.containers.includes(container)) &&
        within(all, d.parts),
    );
  }

  /** 容器裡的料剛好是哪一道菜 */
  dishOf(plate: readonly Part[], container?: Container): string | null {
    const dish = this.dishes.find(
      (d) =>
        d.container !== null &&
        (container === undefined || d.containers.includes(container)) &&
        d.parts.length === plate.length &&
        within(plate, d.parts),
    );
    return dish?.id ?? null;
  }

  /** 不用裝就能出的（飲料） */
  directDish(p: Part): string | null {
    const dish = this.dishes.find((d) => d.container === null && d.parts.length === 1 && d.parts[0] === p);
    return dish?.id ?? null;
  }
}
