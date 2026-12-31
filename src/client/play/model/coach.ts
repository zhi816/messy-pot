import { parseLevel } from '../../../shared/levels/parse.ts';
import type { LevelDef, LevelMap, ScreenRect } from '../../../shared/levels/types.ts';
import { asksOf, planBubbles, type Sight, sceneryOf } from './bubble-plan.ts';
import { type Box, BUBBLE, cover, faceOf, framed, hudBoxes } from './bubbles.ts';
import { alertPlaces } from './hints.ts';
import { bellBarBox, cameraSafe, holdKeep } from './hold.ts';
import { SHORT_COACH_LEVELS } from './hud.ts';
import { createScreenLayout } from './screens.ts';
import { type HostGroupView, layoutHostBadges } from './seating.ts';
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
const BREAKS = /(?<=的)|(?=[拿放把再疊給丟送空去那])/u;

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

/** 短句換區提示（SHORT_COACH_LEVELS，如「點樓梯去2F」「點門墊去內用」）用的精簡框尺寸 */
const SHORT_SIZES = [
  [96, 27],
  [88, 27],
  [80, 27],
  [62, 44],
] as const;

export interface CoachScene {
  /** 一定不能蓋（以下各非走道層的聯集，供既有測試檢查） */
  hard: Box[];
  /** 第一優先：分數、時間、暫停、喊話、「放下」、上課鐘倒數條 */
  hud: Box[];
  /** 第二優先：候位客人與人數牌、內用／外帶客人臉與泡泡 */
  guests: Box[];
  /** 第三優先：雙畫面 1～3 顆邊緣提示（置中於分數與時間之間） */
  alerts: Box[];
  /** 第四優先：工作站、門與檯面 */
  stations: Box[];
  /** 第五優先：雙畫面 5 顆邊緣提示（塞不下時會移到時間下方） */
  alertsWide: Box[];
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
  const hud: Box[] = [
    ...hudBoxes(width, u, safe),
    holdKeep(level, { width, height }, u, safe),
    ...(level.bell ? [bellBarBox(width, u, safe)] : []),
  ];
  const guests: Box[] = [];
  const alerts: Box[] = [];
  const alertsWide: Box[] = [];
  const stations: Box[] = [];
  // 雙畫面關：另一區的邊緣提示那一排也讓開（問題 53），1／3 顆（分數與時間之間）與 5 顆（移到時間下方）分層避讓
  if (layout.split) {
    const edges = layout.split.axis === 'y' ? (['top', 'bottom'] as const) : (['left', 'right'] as const);
    for (const edge of edges) {
      for (const n of [1, 3])
        alerts.push(...alertPlaces(Array(n).fill(130 * u), edge, { view: { width, height }, u, safe }, null));
      alertsWide.push(
        ...alertPlaces(Array(5).fill(130 * u), edge, { view: { width, height }, u, safe }, null),
      );
    }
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
    const [ox, oy, rw, rh] = rect;
    // 與 overlay.ts（f.localView ?? f.view）及 cell() 的局部座標一致，所有雙畫面關一律用 local
    const view = local;
    // 帶位關的候位客人與人數牌：layoutHostBadges 與 overlay.ts 一致使用 world 座標
    if (level.seating?.mode === 'player' && level.seating.host?.length) {
      const hostNow: HostGroupView[] = level.seating.host
        .map((p, slot) => ({
          gid: slot + 1,
          sz: 2,
          slot,
          x: p[0],
          y: p[1],
          b: 0,
          d: 100,
          n: 100,
          left: 1,
          mood: 'green' as const,
        }))
        .filter((g) => g.x >= ox && g.x <= ox + rw - 1 && g.y >= oy && g.y <= oy + rh - 1);
      for (const hb of layoutHostBadges(hostNow, world, map, u, safe, null)) {
        guests.push(hb.badgeBox, hb.hitBox);
      }
      for (const p of level.seating.host) {
        if (p[0] >= ox && p[0] < ox + rw && p[1] >= oy && p[1] < oy + rh)
          guests.push(cell(view, rect, p[0], p[1], 0.96));
      }
    }
    // 新店面的客人比較高大，泡泡也跟著高一點：兩種都避開
    for (const tall of [0, 0.1]) {
      const sight: Sight = { level, map, view, u, safe, rect, tall };
      const plan = planBubbles(sight);
      for (const ask of asksOf(sight)) guests.push(faceOf(ask, u));
      for (const slots of [plan.orders, plan.pays, plan.spares])
        for (const slot of slots.values()) guests.push(framed(slot, BUBBLE.edge * u));
      const { door } = sceneryOf(sight);
      if (door) stations.push(door);
    }
    const here = (x: number, y: number) => x >= ox && x < ox + rw && y >= oy && y < oy + rh;
    // 雙畫面關也避開玩家出生點，確保開局提示不蓋住角色
    if (layout.split) {
      for (const sp of level.spawns) {
        if (here(sp[0], sp[1])) guests.push(cell(view, rect, sp[0], sp[1], 1.1));
      }
    }
    // 檯面上方再高一點：進度圈和「還有幾份」的牌子浮在那裡
    for (const s of map.stations) if (here(s.x, s.y)) stations.push(cell(view, rect, s.x, s.y, TOP + 0.3));
    for (let y = oy; y < oy + rh; y++)
      for (let x = ox; x < ox + rw; x++)
        if (map.grid.walk[y * w + x] === 1) floor.push(cell(view, rect, x, y, 0.9));
  }
  const hard = [...hud, ...guests, ...alerts, ...stations, ...alertsWide];
  return {
    hard,
    hud,
    guests,
    alerts,
    stations,
    alertsWide,
    floor,
    bottom: height - safe.bottom - railHeight(u) - 7 * u,
  };
}

const slots = new Map<string, Box>();

/** 這一關這個畫面大小，提示放的框。字在框裡置中，短的句子不會占滿 */
export function coachSlot(level: LevelDef, width: number, height: number, u: number, safe: Insets): Box {
  const key = [level.id, width, height, u, safe.top, safe.right, safe.bottom, safe.left].join(' ');
  let slot = slots.get(key);
  if (!slot) {
    const sizes = SHORT_COACH_LEVELS.has(level.id) ? SHORT_SIZES : SIZES;
    slot = findSlot(coachScene(level, width, height, u, safe), width, u, safe, sizes);
    slots.set(key, slot);
  }
  return slot;
}

function scoreBox(
  box: Box,
  layers: readonly (readonly Box[])[],
  limit: readonly number[] | null,
): number[] | null {
  const out = new Array<number>(layers.length);
  let tied = limit !== null;
  for (let i = 0; i < layers.length; i++) {
    const list = layers[i]!;
    let sum = 0;
    for (let j = 0; j < list.length; j++) {
      sum += cover(box, list[j]!);
      if (tied && sum > limit![i]!) return null;
    }
    out[i] = sum;
    if (tied && sum < limit![i]!) tied = false;
  }
  return out;
}

function isBetterCost(a: readonly number[], b: readonly number[]): boolean {
  for (let i = 0; i < a.length; i++) {
    if (a[i] !== b[i]) return a[i]! < b[i]!;
  }
  return false;
}

function findSlot(
  scene: CoachScene,
  width: number,
  u: number,
  safe: Insets,
  sizes: readonly (readonly [number, number])[] = SIZES,
): Box {
  const middle = (safe.left + width - safe.right) / 2;
  // 嚴格分層字典序避讓：時間分數按鈕 > 客人與泡泡（含出生點） > 1～3 顆邊緣提示 > 工作檯與門 > 5 顆邊緣提示 > 走道
  const layers = [scene.hud, scene.guests, scene.alerts, scene.stations, scene.alertsWide, scene.floor];
  let fallback: { box: Box; cost: number[] } | null = null;
  for (const [sw, sh] of sizes) {
    const [w, h] = [sw * u, sh * u];
    let best: { box: Box; cost: number[]; far: number } | null = null;
    for (let y = safe.top + 4; y + h <= scene.bottom; y += 2)
      for (let x = safe.left + 4; x + w <= width - safe.right - 4; x += 2) {
        const box = { x, y, w, h };
        // 越靠上緣正中間越好：眼睛習慣往那裡找
        const far = y * 0.5 + Math.abs(x + w / 2 - middle) * 0.2;
        const cost = scoreBox(box, layers, best?.cost ?? null);
        if (!cost) continue;
        if (!best || isBetterCost(cost, best.cost) || (!isBetterCost(best.cost, cost) && far < best.far)) {
          best = { box, cost, far };
        }
      }
    if (!best) continue;
    if (best.cost.every((v) => v === 0)) return best.box;
    if (!fallback || isBetterCost(best.cost, fallback.cost)) fallback = best;
  }
  return fallback!.box;
}
