import { type Grid, walkable } from '../../../shared/grid.ts';

/**
 * 廚師之間不會互相擋路，所以好幾個人可能站在同一格。
 * 規則上的位置不變，只在畫面上把站著的人錯開，才看得出這裡有幾個人。
 */
interface Standing {
  seat: number;
  x: number;
  y: number;
  moving: boolean;
}

/** 兩個人的距離小於這麼多格，就算站在一起 */
const TOGETHER = 0.45;
/** 往旁邊讓幾格。廚師約半格寬，讓這麼多就看得到彼此 */
const ASIDE = 0.46;
/** 讓位的順序：左右最清楚，再來是靠近鏡頭的一側，最後才是後面 */
const WAYS = [
  [1, 0],
  [-1, 0],
  [0, 1],
  [0, -1],
] as const;

/** 每個座位在畫面上要往旁邊讓多少（格）。自己不動，點哪裡就站哪裡 */
export function stepAside(
  chefs: readonly Standing[],
  me: number,
  grid: Grid,
): ReadonlyMap<number, { x: number; y: number }> {
  const out = new Map<number, { x: number; y: number }>();
  // 自己先占位置，其他人照座位順序；每個人看到的都穩定，不會每個畫格換來換去
  const still = chefs
    .filter((c) => !c.moving)
    .sort((a, b) => Number(b.seat === me) - Number(a.seat === me) || a.seat - b.seat);
  const placed: { x: number; y: number }[] = [];
  const near = (x: number, y: number) => placed.some((p) => Math.hypot(p.x - x, p.y - y) < TOGETHER);
  for (const c of still) {
    let at = { x: c.x, y: c.y };
    if (near(at.x, at.y)) {
      const spots = WAYS.map(([dx, dy]) => ({
        x: c.x + dx * ASIDE,
        y: c.y + dy * ASIDE,
        open: walkable(grid, Math.round(c.x) + dx, Math.round(c.y) + dy),
      })).filter((p) => !near(p.x, p.y));
      at = spots.find((p) => p.open) ?? spots[0] ?? at;
      out.set(c.seat, { x: at.x - c.x, y: at.y - c.y });
    }
    placed.push(at);
  }
  return out;
}
