import { recipeOf } from '../../../shared/recipes.ts';
import { partSteps } from './hud.ts';

/**
 * 今日菜單的牌子怎麼排：幾塊一行、每塊多寬、小圖多大。
 * 步驟多的菜（披薩、炸蝦）和菜多的關卡（最多七道）都要整個待在牌子裡，也不能蓋到下面那一欄。
 * 單位都是 rem；和 styles.css「今日菜單」那段的數字要一致，改了一邊就改另一邊。
 */
export const MENU = {
  /** 整塊招牌最寬多少：667 寬的手機扣掉左右留白 */
  width: 64,
  /** 最矮的手機畫面（Safari 有網址列、底下有橫條）留給牌子的高度 */
  height: 18.6,
  /** 牌子之間 */
  gap: 1,
  /** 牌子左右的木框 */
  side: 0.6,
  /** 一種食材（連同它的步驟）那一格的左右內距、小圖間距、上下內距、兩格之間 */
  prep: { side: 0.3, gap: 0.1, tall: 0.25, apart: 0.4 },
  /** 小圖的高是寬的幾倍 */
  ratio: 0.94,
} as const;

export interface MenuFit {
  /** 兩行時成品放在左邊、名字和步驟在右邊 */
  rows: 1 | 2;
  cols: number;
  /** 牌子寬 */
  card: number;
  /** 成品圖的寬 */
  dish: number;
  /** 步驟小圖的寬 */
  icon: number;
  /** 菜名字級 */
  name: number;
}

/** 這道菜每樣食材各有幾張小圖（食材自己＋每個步驟） */
const groupsOf = (dish: string): number[] => partSteps(dish).map((p) => 1 + p.steps.length);
const groupWidth = (icons: number, icon: number): number =>
  icons * icon + (icons - 1) * MENU.prep.gap + 2 * MENU.prep.side;

/** 步驟照順序排進這個寬度：排成幾行、最長那行多寬 */
export function stepLines(dish: string, icon: number, width: number): { lines: number; widest: number } {
  let lines = 1;
  let x = 0;
  let widest = 0;
  for (const n of groupsOf(dish)) {
    const w = groupWidth(n, icon);
    if (x > 0 && x + MENU.prep.apart + w > width) {
      lines++;
      x = 0;
    }
    x += (x > 0 ? MENU.prep.apart : 0) + w;
    widest = Math.max(widest, x);
  }
  return { lines, widest };
}

/** 菜名那一行多寬（中文一個字一個字級；「一次 4 份」小字另外算） */
export const nameWidth = (dish: string, size: number): number => {
  const { name, batch } = recipeOf(dish);
  return name.length * size + (batch > 1 ? 0.5 + 5 * 1.2 : 0);
};

/** 步驟和菜名可以用多寬 */
export const roomFor = (fit: MenuFit): number =>
  fit.card - 2 * MENU.side - (fit.rows === 2 ? fit.dish + 0.4 : 0);

/** 牌子多高 */
export function cardHeight(dish: string, fit: MenuFit): number {
  const { lines } = stepLines(dish, fit.icon, roomFor(fit));
  const steps = lines * (fit.icon * MENU.ratio + 2 * MENU.prep.tall) + (lines - 1) * MENU.prep.apart;
  const name = fit.name * 1.3;
  if (fit.rows === 2) return 1.4 + Math.max(fit.dish * 0.8, name + 0.2 + steps);
  return 1 + fit.dish * 0.78 + 0.3 + name + 0.4 + steps + 1.1;
}

const fits = (dishes: readonly string[], fit: MenuFit): boolean => {
  const width = roomFor(fit) + 1e-6;
  const tallest = Math.max(...dishes.map((d) => cardHeight(d, fit)));
  return (
    tallest * fit.rows + (fit.rows - 1) * MENU.gap <= MENU.height + 1e-6 &&
    dishes.every((d) => stepLines(d, fit.icon, width).widest <= width && nameWidth(d, fit.name) <= width)
  );
};

/** 小圖盡量大，成品圖再跟著縮，整塊放得下為止 */
export function menuFit(dishes: readonly string[]): MenuFit {
  const n = dishes.length;
  const rows = n > 4 ? 2 : 1;
  const cols = Math.ceil(n / rows);
  const most = Math.min(rows === 2 ? 22 : 26, (MENU.width - (cols - 1) * MENU.gap) / cols);
  const name = rows === 2 ? 1.6 : n === 4 ? 1.8 : 2.1;
  const dishSizes = rows === 2 ? [6.4, 5.6, 4.8, 4.2] : [11.2, 10.4, 9.6, 8.8];
  let last: MenuFit | null = null;
  for (let icon = 31; icon >= 18; icon--)
    for (const dish of dishSizes) {
      last = { rows, cols, card: most, dish, icon: icon / 10, name };
      if (!fits(dishes, last)) continue;
      // 一行就放得下時，牌子不用比內容寬太多
      if (rows === 1) {
        const need = Math.max(...dishes.map((d) => stepLines(d, last!.icon, roomFor(last!)).widest));
        last.card = Math.min(most, Math.max(need + 2 * MENU.side + 0.2, Math.min(most, 18.6)));
      }
      return last;
    }
  return last!;
}
