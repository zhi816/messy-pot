import { parseLevel } from '../../../shared/levels/parse.ts';
import type { LevelDef, LevelMap, ScreenRect } from '../../../shared/levels/types.ts';
import { asksOf, planBubbles, type Sight, sceneryOf } from './bubble-plan.ts';
import { type Box, BUBBLE, cover, faceOf, framed, hudBoxes } from './bubbles.ts';
import { alertPlaces } from './hints.ts';
import { bellBarBox, cameraSafe, holdKeep } from './hold.ts';
import { createScreenLayout } from './screens.ts';
import { standsIn, wholeMap } from './seats.ts';
import {
  fitScreen,
  type Insets,
  project,
  railHeight,
  SHOP_LEVELS,
  TILE,
  TOP,
  type View,
  worldX,
  worldZ,
} from './view.ts';

/**
 * 教學提示放在哪裡（試玩問題 4）：每一關照地圖和畫面大小找一塊沒有東西的地方，整關固定。
 * 不蓋工作站（提示指的東西一定是其中之一）、客人和泡泡、門、分數時間按鈕、食譜欄；
 * 盡量也不蓋人走得到的地板（角色和名字在那裡）。
 */
export const COACH = { w: 256, font: 13 } as const;

/**
 * 句子裡可以換行的地方：「的」後面，和這些字前面。照提示的句型訂的（瀏覽器內建的分詞
 * 對繁體中文不準），新句子放不下時 coach.test.ts 會擋下來
 */
const BREAKS = /(?<=的)|(?=[拿放把再疊給丟送空去])/u;

/**
 * 提示怎麼換行：回傳「句子（逗號分開）→ 不能拆開的小段」。先在逗號換行，句子太長才在小段
 * 之間換。單獨一個字（把、再）跟著後面那一段走
 */
export function coachParts(text: string): string[][] {
  return text.split(/(?<=，)/).map((clause) => {
    const parts: string[] = [];
    let lead = '';
    for (const piece of clause.split(BREAKS)) {
      if ([...piece].length === 1) lead += piece;
      else {
        parts.push(lead + piece);
        lead = '';
      }
    }
    if (lead) parts.push(lead);
    return parts;
  });
}

/** 框的大小（乘介面倍率前）：一行、兩行、三行、窄的三行和四行。放得下的話用前面的 */
const SIZES = [
  [COACH.w, 27],
  [172, 44],
  [128, 60],
  [112, 60],
  [103, 60],
  [103, 76],
] as const;

export interface CoachScene {
  /** 一定不能蓋 */
  hard: Box[];
  /** 盡量不蓋：人走得到的地方 */
  floor: Box[];
  /** 食譜欄上緣 */
  bottom: number;
}

/** 一格從地面到 high 公尺高，在畫面上的框 */
function cell(view: View, rect: ScreenRect, x: number, y: number, high: number): Box {
  const [ox, oy, w, h] = rect;
  const [cx, cz] = [worldX(w, x - ox), worldZ(h, y - oy)];
  const xs: number[] = [];
  const ys: number[] = [];
  for (const dx of [-0.5, 0.5])
    for (const dz of [-0.5, 0.5])
      for (const up of [0, high]) {
        const p = project(view, cx + dx * TILE, up, cz + dz * TILE);
        xs.push(p.x);
        ys.push(p.y);
      }
  const [left, top] = [Math.min(...xs), Math.min(...ys)];
  return { x: left, y: top, w: Math.max(...xs) - left, h: Math.max(...ys) - top };
}

export function coachScene(
  level: LevelDef,
  width: number,
  height: number,
  u: number,
  safe: Insets,
): CoachScene {
  const map: LevelMap = parseLevel(level);
  const { w, h } = map.grid;
  const layout = createScreenLayout(level, map);
  const hard: Box[] = [
    ...hudBoxes(width, u, safe),
    holdKeep(level, { width, height }, u, safe),
    ...(level.bell ? [bellBarBox(width, u, safe)] : []),
  ];
  // 雙畫面關：另一區的邊緣提示那一排也讓開（問題 53），換區提示不疊在門邊指示上
  if (layout.split) {
    const edges = layout.split.axis === 'y' ? (['top', 'bottom'] as const) : (['left', 'right'] as const);
    for (const edge of edges)
      hard.push(...alertPlaces(Array(5).fill(130 * u), edge, { view: { width, height }, u, safe }, null));
  }
  const floor: Box[] = [];
  for (const rect of layout.split ? layout.screens : [wholeMap(map)]) {
    const { local, world } = fitScreen(
      width,
      height,
      u,
      cameraSafe(level, width, height, u, safe),
      [w, h],
      rect,
      standsIn(level, rect),
      SHOP_LEVELS.has(level.id),
    );
    // 帶位雙畫面（1-4）與校門口雙畫面（2-5）用 local 對齊實際繪製座標；其餘舊雙畫面關維持原狀不動
    const view = level.seating?.mode === 'player' || level.bell ? local : world;
    // 新店面的客人比較高大，泡泡也跟著高一點：兩種都避開
    for (const tall of [0, 0.1]) {
      const sight: Sight = { level, map, view, u, safe, rect, tall };
      const plan = planBubbles(sight);
      for (const ask of asksOf(sight)) hard.push(faceOf(ask, u));
      for (const slots of [plan.orders, plan.pays, plan.spares])
        for (const slot of slots.values()) hard.push(framed(slot, BUBBLE.edge * u));
      const { door } = sceneryOf(sight);
      if (door) hard.push(door);
    }
    const [ox, oy, rw, rh] = rect;
    const here = (x: number, y: number) => x >= ox && x < ox + rw && y >= oy && y < oy + rh;
    // 檯面上方再高一點：進度圈和「還有幾份」的牌子浮在那裡
    for (const s of map.stations) if (here(s.x, s.y)) hard.push(cell(view, rect, s.x, s.y, TOP + 0.3));
    for (let y = oy; y < oy + rh; y++)
      for (let x = ox; x < ox + rw; x++)
        if (map.grid.walk[y * w + x] === 1) floor.push(cell(view, rect, x, y, 0.9));
  }
  return { hard, floor, bottom: height - safe.bottom - railHeight(u) - 7 * u };
}

const slots = new Map<string, Box>();

/** 這一關這個畫面大小，提示放的框。字在框裡置中，短的句子不會占滿 */
export function coachSlot(level: LevelDef, width: number, height: number, u: number, safe: Insets): Box {
  const key = [level.id, width, height, u, safe.top, safe.right, safe.bottom, safe.left].join(' ');
  let slot = slots.get(key);
  if (!slot) {
    slot = findSlot(coachScene(level, width, height, u, safe), width, u, safe);
    slots.set(key, slot);
  }
  return slot;
}

function findSlot({ hard, floor, bottom }: CoachScene, width: number, u: number, safe: Insets): Box {
  const middle = (safe.left + width - safe.right) / 2;
  // 蓋到不能蓋的東西貴一萬倍：地板蓋再多也不能換蓋工作站／泡泡（廚房往左推後 1-6 曾因此選到蓋硬物的位置）
  // 已經比目前最好的貴就不用算完
  const price = (box: Box, limit: number): number => {
    let cost = 0;
    for (let i = 0; cost <= limit && i < hard.length; i++) cost += cover(box, hard[i]!) * 10_000;
    for (let i = 0; cost <= limit && i < floor.length; i++) cost += cover(box, floor[i]!);
    return cost;
  };
  let fallback: { box: Box; cost: number } | null = null;
  for (const [sw, sh] of SIZES) {
    const [w, h] = [sw * u, sh * u];
    let best: { box: Box; cost: number; far: number } | null = null;
    for (let y = safe.top + 4; y + h <= bottom; y += 2)
      for (let x = safe.left + 4; x + w <= width - safe.right - 4; x += 2) {
        const box = { x, y, w, h };
        // 越靠上緣正中間越好：眼睛習慣往那裡找
        const far = y * 0.5 + Math.abs(x + w / 2 - middle) * 0.2;
        const limit: number = best?.cost ?? Number.POSITIVE_INFINITY;
        const cost = price(box, limit);
        if (cost < limit || (cost === limit && far < best!.far)) best = { box, cost, far };
      }
    if (!best) continue;
    if (best.cost === 0) return best.box;
    if (!fallback || best.cost < fallback.cost) fallback = best;
  }
  return fallback!.box;
}
