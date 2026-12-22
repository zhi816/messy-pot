import { RULES } from './sim/rules.ts';
import type { Part } from './sim/types.ts';

/** 食材。cut = 可以切 */
export interface IngredientDef {
  id: string;
  name: string;
  cut: boolean;
}

export const INGREDIENTS = {
  tomato: { id: 'tomato', name: '番茄', cut: true },
  lettuce: { id: 'lettuce', name: '生菜', cut: true },
  mushroom: { id: 'mushroom', name: '蘑菇', cut: true },
  onion: { id: 'onion', name: '洋蔥', cut: true },
  corn: { id: 'corn', name: '玉米', cut: true },
  fish: { id: 'fish', name: '魚', cut: true },
  shrimp: { id: 'shrimp', name: '蝦子', cut: true },
  egg: { id: 'egg', name: '雞蛋', cut: false },
  rice: { id: 'rice', name: '白米', cut: false },
  noodle: { id: 'noodle', name: '麵條', cut: false },
} as const satisfies Record<string, IngredientDef>;
export type IngredientId = keyof typeof INGREDIENTS;

/** 一道菜＝盤子上要有的幾份料（順序不拘）。Part 的寫法見 sim/types.ts */
export interface RecipeDef {
  id: string;
  name: string;
  parts: Part[];
}

export const RECIPES = {
  'tomato-soup': { id: 'tomato-soup', name: '紅通通番茄湯', parts: ['pot(tomato+)'] },
  'garden-salad': { id: 'garden-salad', name: '早安沙拉', parts: ['lettuce+', 'tomato+'] },
  'mushroom-soup': { id: 'mushroom-soup', name: '雙菇暖暖湯', parts: ['pot(mushroom+,onion+)'] },
  'corn-soup': { id: 'corn-soup', name: '黃金玉米湯', parts: ['pot(corn+,onion+)'] },
  'fish-bowl': { id: 'fish-bowl', name: '香煎魚排飯', parts: ['pan(fish+)', 'pot(rice)'] },
  'egg-rice': { id: 'egg-rice', name: '太陽蛋蓋飯', parts: ['pan(egg)', 'pot(rice)'] },
  'shrimp-noodle': { id: 'shrimp-noodle', name: '鮮蝦拌麵', parts: ['pan(shrimp+)', 'pot(noodle)'] },
  'tomato-noodle': { id: 'tomato-noodle', name: '番茄拌麵', parts: ['pot(noodle)', 'tomato+'] },
  'fish-salad': { id: 'fish-salad', name: '海風沙拉', parts: ['lettuce+', 'pan(fish+)'] },
} as const satisfies Record<string, RecipeDef>;
export type RecipeId = keyof typeof RECIPES;

export const recipeById = (id: string): RecipeDef | undefined => (RECIPES as Record<string, RecipeDef>)[id];

const PART = /^(pot|pan)\((.+)\)$/;

/** 'pot(corn+,onion+)' → { ware: 'pot', items: ['corn+','onion+'] }；沒下鍋的料 ware = null */
export function parsePart(part: Part): { ware: 'pot' | 'pan' | null; items: string[] } {
  const m = PART.exec(part);
  return m ? { ware: m[1] as 'pot' | 'pan', items: m[2]!.split(',') } : { ware: null, items: [part] };
}

export const cookedPart = (ware: 'pot' | 'pan', items: string[]): Part =>
  `${ware}(${[...items].sort().join(',')})`;

/** 去掉切好的記號 */
export const ingredientOf = (item: string): string => item.replace(/\+$/, '');
export const isCut = (item: string): boolean => item.endsWith('+');

/** 菜價 = 10 × 食材數 + 5 × 加工次數（每切一樣、每煮一鍋各算一次） */
export function priceOf(recipe: RecipeDef): number {
  let ingredients = 0;
  let steps = 0;
  for (const part of recipe.parts) {
    const { ware, items } = parsePart(part);
    ingredients += items.length;
    steps += items.filter(isCut).length + (ware ? 1 : 0);
  }
  return RULES.pricePerIngredient * ingredients + RULES.pricePerStep * steps;
}
