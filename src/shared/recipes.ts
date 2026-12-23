import catalog from '../../docs/levels/data/catalog.json' with { type: 'json' };
import { RULES } from './sim/rules.ts';
import type { Part, Process } from './sim/types.ts';

/**
 * 食材與食譜。資料來源是 docs/levels/data/catalog.json（和關卡計算腳本共用），這裡只換成遊戲用的寫法。
 * Part 的寫法見 sim/types.ts：'pork' 生的、'pork+' 切好的、'boil(pork+)' 煮好的一份。
 */
export type Container = 'plate' | 'bag' | 'pan';

export interface RecipeDef {
  id: string;
  name: string;
  /** 裝在哪裡出餐；null = 不用裝（飲料的杯子本身就是容器） */
  container: Container | null;
  /** 煮一次可以盛幾份 */
  batch: number;
  /** 要湊齊的料（順序不拘） */
  parts: Part[];
}

interface RawRecipe {
  name: string;
  container: string;
  batch?: number;
  parts: { item: string; steps: string[] }[];
}

const toPart = ({ item, steps }: RawRecipe['parts'][number]): Part =>
  steps.reduce((part, step) => (step === 'chop' ? `${part}+` : `${step}(${part})`), item);

/** 食材 id → 中文名 */
export const INGREDIENTS: Readonly<Record<string, string>> = catalog.items;

export const RECIPES: Readonly<Record<string, RecipeDef>> = Object.fromEntries(
  Object.entries(catalog.recipes as Record<string, RawRecipe>).map(([id, r]) => [
    id,
    {
      id,
      name: r.name,
      container: r.container === 'none' ? null : (r.container as Container),
      batch: r.batch ?? 1,
      parts: r.parts.map(toPart).sort(),
    },
  ]),
);

export const recipeById = (id: string): RecipeDef | undefined => RECIPES[id];

export function recipeOf(id: string): RecipeDef {
  const def = RECIPES[id];
  if (!def) throw new Error(`沒有這道食譜：${id}`);
  return def;
}

const PART = /^(boil|stirfry|grill|fry|pour)\((.+)\)$/;

/** 'boil(pork+)' → { process: 'boil', item: 'pork+' }；沒下鍋的料 process = null */
export function parsePart(part: Part): { process: Process | null; item: string } {
  const m = PART.exec(part);
  return m ? { process: m[1] as Process, item: m[2]! } : { process: null, item: part };
}

export const cookedPart = (process: Process, item: string): Part => `${process}(${item})`;

/** 去掉切好的記號 */
export const ingredientOf = (item: string): string => item.replace(/\+$/, '');
export const isCut = (item: string): boolean => item.endsWith('+');

/** 一份料的價錢＝10 ＋ 5 × 加工次數。整張單的菜價是各份料的總和（BENCHMARK §5.1） */
export function pricePart(part: Part): number {
  const { process, item } = parsePart(part);
  return RULES.pricePerIngredient + RULES.pricePerStep * ((isCut(item) ? 1 : 0) + (process ? 1 : 0));
}

export const priceOf = (recipe: RecipeDef): number => recipe.parts.reduce((sum, p) => sum + pricePart(p), 0);
