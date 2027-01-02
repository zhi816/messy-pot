import { type Box, cover, hudBoxes } from './bubbles.ts';
import type { ScreenEdge } from './screens.ts';
import { type Insets, type Point, railHeight } from './view.ts';

export interface HintScene {
  view: { width: number; height: number };
  u: number;
  safe: Insets;
  /** 手上有東西時右邊的「放下」（model/hold.ts） */
  hold?: Box;
  /** 2-5 右上的上課鐘和學生預訂單（model/hold.ts 的 bellBarBox） */
  bell?: Box;
}

/** 進度環、火候的半徑，連外框 */
const BADGE = 17;

/** 左上角的爐子剛好在分數底下時，火候往旁邊讓開，最近的那一邊 */
export function clearOfHud(at: Point, { view, u, safe }: HintScene): Point {
  const badge = (p: Point): Box => ({ x: p.x - BADGE, y: p.y - BADGE, w: BADGE * 2, h: BADGE * 2 });
  // 只看上緣的分數和時間；兩側的按鈕底下是檯面，不會有火候
  const [score, , clock] = hudBoxes(view.width, u, safe);
  for (const [hud, side] of [
    [score!, 1],
    [clock!, -1],
  ] as const) {
    if (cover(badge(at), hud) === 0) continue;
    const x = side > 0 ? hud.x + hud.w + BADGE : hud.x - BADGE;
    const y = hud.y + hud.h + BADGE;
    return Math.abs(x - at.x) < y - at.y ? { x, y: at.y } : { x: at.x, y };
  }
  return at;
}

/**
 * 另一區的邊緣提示放哪裡：貼著那一邊，左右兩邊讓開「喊話」「暫停」「放下」，
 * 上下兩邊讓開「客人叫你收錢」那一條。widths 是每一條的寬度。
 */
export function alertPlaces(
  widths: readonly number[],
  edge: ScreenEdge,
  { view, u, safe, hold, bell }: HintScene,
  strip: Box | null,
): Box[] {
  const h = Math.max(26 * u, 28);
  const gap = 6 * u;
  const between = gap * Math.max(0, widths.length - 1);

  if (edge === 'top' || edge === 'bottom') {
    const total = widths.reduce((sum, w) => sum + w, 0) + between;
    let x = Math.max(safe.left + 8 * u, (view.width - total) / 2);
    let y = edge === 'top' ? safe.top + 6 * u : view.height - safe.bottom - railHeight(u) - h - 8 * u;
    if (strip && cover({ x, y, w: total, h }, strip) > 0)
      y = edge === 'top' ? strip.y + strip.h + gap : strip.y - h - gap;
    if (edge === 'top') {
      // 問題 71：667×325 三枚膠囊置中會貼到右上計時卡。整排先夾進
      // 分數卡和計時卡之間的空檔；空檔塞不下整排就移到 HUD 下方。
      const [score, , clock] = hudBoxes(view.width, u, safe);
      const row = { x, y, w: total, h };
      if (score && clock && (cover(row, score) > 0 || cover(row, clock) > 0 || clock.x - (x + total) < gap)) {
        const left = score.x + score.w + gap;
        const right = clock.x - gap - total;
        if (right >= left) x = Math.min(Math.max(x, left), right);
        else y = Math.max(y, clock.y + clock.h + gap);
      }
    }
    return widths.map((w) => {
      const box = { x, y, w, h };
      x += w + gap;
      return box;
    });
  }

  const total = widths.length * h + between;
  const play = view.height - safe.top - safe.bottom - railHeight(u);
  // 右邊那一排排在預訂單下面（問題 104）
  const under = edge === 'right' && bell ? bell.y + bell.h + gap - safe.top : 0;
  const top = safe.top + Math.max(44 * u, (play - total) / 2, under);
  const hud = [...hudBoxes(view.width, u, safe), ...(hold ? [hold] : [])];
  return widths.map((w, i) => {
    const box = {
      x: edge === 'left' ? safe.left + 8 * u : view.width - safe.right - w - 8 * u,
      y: top + i * (h + gap),
      w,
      h,
    };
    for (const b of hud)
      if (cover(box, b) > 0)
        box.x = edge === 'left' ? Math.max(box.x, b.x + b.w + gap) : Math.min(box.x, b.x - w - gap);
    return box;
  });
}

/** 教學提示出現幾秒就淡掉；同一步卡了這麼久再出現一次 */
export const COACH_SHOWS = 6;
export const COACH_AGAIN = 14;
/** 這一句說了 seconds 秒，現在看不看得到 */
export const coachSeen = (seconds: number): boolean => seconds % COACH_AGAIN < COACH_SHOWS;

/** 「客人叫你收錢」那一條要讓開的東西：weight 越大越不能蓋（工作檯、食材箱最重） */
export interface StripAvoid {
  box: Box;
  weight: number;
}

/**
 * 「客人叫你收錢」那一條放哪裡（問題 49）：上緣、食譜欄上面，或中間找空的地方，
 * 挑蓋到工作檯、食材箱、客人、泡泡和爐火最少的位置，盡量靠上面中間。
 */
export function payStripPlace({ view, u, safe }: HintScene, avoid: readonly StripAvoid[]): Box {
  const size = { w: 134 * u, h: 27 * u };
  const top = safe.top + 5 * u;
  const low = view.height - safe.bottom - railHeight(u) - size.h - 10 * u;
  const [from, to] = [safe.left + 104 * u, view.width - safe.right - 98 * u - size.w];
  let [best, least]: [Box, number] = [{ ...size, x: from, y: top }, Number.POSITIVE_INFINITY];
  for (let y = top; y <= low; y += 6 * u) {
    for (let x = from; x <= to; x += 6 * u) {
      const box = { ...size, x, y };
      const middle = Math.abs(x + size.w / 2 - view.width / 2) * 0.1;
      // 靠上緣或食譜欄上面最順眼；停在中間要付出代價，蓋到東西更貴
      const edge = Math.min(y - top, low - y) * 0.6 + (y === top ? 0 : 30);
      const cost = avoid.reduce((sum, a) => sum + cover(box, a.box) * a.weight, 0) + middle + edge;
      if (cost < least) [best, least] = [box, cost];
    }
  }
  return best;
}
