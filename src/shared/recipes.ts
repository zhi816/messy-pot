import { RULES } from './sim/rules.ts';
import type { Part, Ware } from './sim/types.ts';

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
  bread: { id: 'bread', name: '麵包', cut: false },
  cheese: { id: 'cheese', name: '起司', cut: false },
  patty: { id: 'patty', name: '肉排', cut: false },
  potato: { id: 'potato', name: '馬鈴薯', cut: true },
  soda: { id: 'soda', name: '氣泡飲', cut: false },
  cucumber: { id: 'cucumber', name: '小黃瓜', cut: true },
  melon: { id: 'melon', name: '西瓜', cut: true },
  chicken: { id: 'chicken', name: '雞肉', cut: true },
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
  // 番茄小館
  'tomato-cheese': { id: 'tomato-cheese', name: '番茄起司冷盤', parts: ['cheese', 'tomato+'] },
  'mushroom-noodle': { id: 'mushroom-noodle', name: '香煎蘑菇麵', parts: ['pan(mushroom+)', 'pot(noodle)'] },
  // 吃到飽大廳：一道菜只有一份料，整鍋或整盤直接補上餐檯
  'cool-melon': { id: 'cool-melon', name: '冰涼西瓜', parts: ['melon+'] },
  'cucumber-bites': { id: 'cucumber-bites', name: '爽脆小黃瓜', parts: ['cucumber+'] },
  'plain-rice': { id: 'plain-rice', name: '粒粒白飯', parts: ['pot(rice)'] },
  'mushroom-stir': { id: 'mushroom-stir', name: '大鍋炒蘑菇', parts: ['pan(mushroom+)'] },
  'crispy-chicken': { id: 'crispy-chicken', name: '酥酥雞塊', parts: ['fry(chicken+)'] },
  // 趕時間快餐
  'cheese-sandwich': {
    id: 'cheese-sandwich',
    name: '清脆起司三明治',
    parts: ['bread', 'cheese', 'lettuce+'],
  },
  'patty-burger': { id: 'patty-burger', name: '現煎肉排堡', parts: ['bread', 'pan(patty)'] },
  fries: { id: 'fries', name: '金黃薯條', parts: ['fry(potato+)'] },
  'burger-set': {
    id: 'burger-set',
    name: '肉排堡套餐',
    parts: ['bread', 'fry(potato+)', 'pan(patty)', 'soda'],
  },
  'chicken-set': {
    id: 'chicken-set',
    name: '酥雞堡套餐',
    parts: ['bread', 'fry(chicken+)', 'fry(potato+)', 'soda'],
  },
  'sandwich-set': {
    id: 'sandwich-set',
    name: '三明治套餐',
    parts: ['bread', 'cheese', 'lettuce+', 'soda'],
  },
} as const satisfies Record<string, RecipeDef>;
export type RecipeId = keyof typeof RECIPES;

export const recipeById = (id: string): RecipeDef | undefined => (RECIPES as Record<string, RecipeDef>)[id];

const PART = /^(pot|pan|fry)\((.+)\)$/;

/** 'pot(corn+,onion+)' → { ware: 'pot', items: ['corn+','onion+'] }；沒下鍋的料 ware = null */
export function parsePart(part: Part): { ware: Ware | null; items: string[] } {
  const m = PART.exec(part);
  return m ? { ware: m[1] as Ware, items: m[2]!.split(',') } : { ware: null, items: [part] };
}

export const cookedPart = (ware: Ware, items: string[]): Part => `${ware}(${[...items].sort().join(',')})`;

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
