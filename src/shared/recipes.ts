import catalog from '../../docs/levels/data/catalog.json' with { type: 'json' };
import { RULES } from './sim/rules.ts';
import type { Part, Process } from './sim/types.ts';

/**
 * 食材與食譜。資料來源是 docs/levels/data/catalog.json（和關卡計算腳本共用），這裡只換成遊戲用的寫法。
 * Part 的寫法見 sim/types.ts：'pork' 生的、'pork+' 切好的、'boil(pork+)' 煮好的一份。
 */
export type Container = 'plate' | 'bowl' | 'bag' | 'pan' | 'box';

/** 容器是不是可回收（要洗）；紙袋、披薩盒用完即丟 */
export const REUSABLE: Readonly<Record<Container, boolean>> = Object.fromEntries(
  Object.entries(catalog.containers as Record<string, { reusable: boolean }>)
    .filter(([id]) => id !== 'none')
    .map(([id, c]) => [id, c.reusable]),
) as Record<Container, boolean>;

/** 先組合再烤的規則：底料先放，配料疊上去（順序不拘），湊齊全部才進烤箱 */
export interface AssembleDef {
  base: Part;
  /** 依 catalog 順序排列的所有料（含底料），例如 ['dough', 'tomato+', 'mozzarella+'] */
  needs: readonly Part[];
  process: Process;
}

/** 點一下就拿到的供應機（如可樂機 L）；之後加新飲料只改資料 */
export interface DispenseDef {
  /** 供應機地圖字元，例如 'L'（飲料機） */
  tile: string;
  /** 產出的料，例如 'cola' */
  item: Part;
  /** 兩步飲料（如之後的珍珠奶茶）手上須先拿著的料；省略＝空手點一下就給 */
  needs?: Part;
}

export interface RecipeDef {
  id: string;
  name: string;
  /** 裝在哪裡出餐；null = 不用裝（飲料的杯子本身就是容器） */
  container: Container | null;
  /** 允許的容器（外帶披薩同時允許 plate 與 box） */
  containers: readonly Container[];
  /** 煮一次可以盛幾份 */
  batch: number;
  /** 要湊齊的料（順序不拘） */
  parts: Part[];
  /** 先組合再進烤箱的食譜才有 */
  assemble?: AssembleDef;
  /** 由即時供應機直接取得的食譜才有 */
  dispense?: DispenseDef;
}

interface RawRecipe {
  name: string;
  container: string;
  containers?: string[];
  batch?: number;
  base?: string;
  cook?: string;
  dispense?: DispenseDef;
  parts: { item: string; steps: string[] }[];
}

const toPart = ({ item, steps }: RawRecipe['parts'][number]): Part =>
  steps.reduce(
    (part, step) =>
      step === 'chop'
        ? `${part}+`
        : step === 'bread'
          ? `${part}^`
          : step === 'assemble'
            ? `${part}~`
            : `${step}(${part})`,
    item,
  );

/** 把底料和配料合成規範化的字串（底料在前、配料照字母排，順序不拘） */
export function mixParts(base: Part, toppings: readonly Part[]): Part {
  return toppings.length === 0 ? base : [base, ...[...toppings].sort()].join('&');
}

/** 拆開組合後的料：'dough&mozzarella+&tomato+' → ['dough', 'mozzarella+', 'tomato+'] */
export const splitMix = (part: Part): Part[] => part.split('&');

/** 食材 id → 中文名 */
export const INGREDIENTS: Readonly<Record<string, string>> = catalog.items;

export const cookedPart = (process: Process, item: string): Part => `${process}(${item})`;

export const RECIPES: Readonly<Record<string, RecipeDef>> = Object.fromEntries(
  Object.entries(catalog.recipes as Record<string, RawRecipe>).map(([id, r]) => {
    const rawParts = r.parts.map(toPart);
    const container = r.container === 'none' ? null : (r.container as Container);
    const containers: readonly Container[] =
      r.container === 'none' ? [] : r.containers ? (r.containers as Container[]) : [container!];
    if (r.cook) {
      const base = r.base ?? rawParts[0]!;
      const baseIdx = rawParts.indexOf(base);
      if (baseIdx < 0) throw new Error(`食譜 ${id} 的 base「${base}」不在 parts 裡`);
      const toppings = rawParts.filter((_, idx) => idx !== baseIdx);
      const process = r.cook as Process;
      return [
        id,
        {
          id,
          name: r.name,
          container,
          containers,
          batch: r.batch ?? 1,
          parts: [cookedPart(process, mixParts(base, toppings))],
          assemble: { base, needs: rawParts, process },
          ...(r.dispense ? { dispense: r.dispense } : {}),
        },
      ];
    }
    return [
      id,
      {
        id,
        name: r.name,
        container,
        containers,
        batch: r.batch ?? 1,
        parts: [...rawParts].sort(),
        ...(r.dispense ? { dispense: r.dispense } : {}),
      },
    ];
  }),
);

export const recipeById = (id: string): RecipeDef | undefined => RECIPES[id];

export function recipeOf(id: string): RecipeDef {
  const def = RECIPES[id];
  if (!def) throw new Error(`沒有這道食譜：${id}`);
  return def;
}

const PART = /^(boil|stirfry|grill|fry|pour|bake)\((.+)\)$/;

/** 'boil(pork+)' → { process: 'boil', item: 'pork+' }；沒下鍋的料 process = null */
export function parsePart(part: Part): { process: Process | null; item: string } {
  const m = PART.exec(part);
  return m ? { process: m[1] as Process, item: m[2]! } : { process: null, item: part };
}

/** 去掉切好、沾粉與包好的記號 */
export const ingredientOf = (item: string): string => item.replace(/[~+^]+$/, '');
export const isAssembled = (item: string): boolean => item.endsWith('~');
export const isBreaded = (item: string): boolean => item.endsWith('^');
export const isCut = (item: string): boolean => item.replace(/\^$/, '').endsWith('+');

/** 一份料的價錢＝10 ＋ 5 × 加工次數。整張單的菜價是各份料的總和（BENCHMARK §5.1） */
export function pricePart(part: Part): number {
  const { process, item } = parsePart(part);
  const pieces = splitMix(item);
  const cuts = pieces.reduce((sum, x) => sum + (isCut(x) ? 1 : 0), 0);
  const breads = pieces.reduce((sum, x) => sum + (isBreaded(x) ? 1 : 0), 0);
  const wraps = pieces.reduce((sum, x) => sum + (isAssembled(x) ? 1 : 0), 0);
  return (
    RULES.pricePerIngredient * pieces.length +
    RULES.pricePerStep * (cuts + breads + wraps + (process ? 1 : 0))
  );
}

export const priceOf = (recipe: RecipeDef): number => recipe.parts.reduce((sum, p) => sum + pricePart(p), 0);
