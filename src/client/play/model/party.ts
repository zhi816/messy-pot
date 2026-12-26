import { TICK_HZ } from '../../../shared/config.ts';
import type { Json } from '../../../shared/entities.ts';
import type { LevelMap } from '../../../shared/levels/types.ts';
import type { PartyWire, StationWire } from '../../../shared/sim/types.ts';
import { areaOf, asksOf, type Plan, planBubbles, type Sight, sceneryOf } from './bubble-plan.ts';
import { type Box, BUBBLE, cover, faceOf, framed, hudBoxes } from './bubbles.ts';
import { holdKeep } from './hold.ts';
import { wholeMap } from './seats.ts';
import { project, TOP, worldX, worldZ } from './view.ts';

/**
 * 整桌客人預告牌子的文案與擺位（W30）。純計算，不碰 DOM 或 three.js。
 * 同一桌所有文字狀態（兩位數倒數、一位數倒數、「先收桌」、「等位中」、「不來了」）共用固定尺寸與位置，
 * 倒數時不跳動；優先縮減內距（字仍 ≥12 px）並把牌子中心留在大桌上。
 */

export const PARTY_SIGN_MIN_FONT = 12;

export type PartySignState = 'count' | 'clean' | 'wait' | 'gone';

export interface PartySignView {
  key: string;
  table: number;
  size: number;
  seconds: number;
  state: PartySignState;
  clear: boolean;
  text: string;
  box: Box;
  fontSize: number;
}

export type PartySpotCache = Map<string, { box: Box; fontSize: number } | null>;

/** 後備檢查：若快照沒帶 wait 欄位，只在大桌真的有髒盤時回傳 true */
export function partyTableDirty(
  entities: ReadonlyMap<string, Json>,
  map: LevelMap,
  tableIndex: number,
): boolean {
  for (const s of map.stations) {
    if (s.table !== tableIndex) continue;
    const st = entities.get(s.id) as StationWire | undefined;
    if (st && (st.d ?? 0) > 0) return true;
  }
  return false;
}

/** 計算牌子文案：倒數中「6 位 12」，有髒盤「先收桌」，其他延後原因「等位中」，放棄後「不來了」 */
export function partySignText(
  wire: PartyWire,
  tick: number,
  tableDirty = false,
): { text: string; seconds: number; state: PartySignState; clear: boolean } {
  if (wire.gone === 1) {
    return { text: '不來了', seconds: 0, state: 'gone', clear: false };
  }
  const seconds = Math.max(0, Math.ceil((wire.k1 - tick) / TICK_HZ));
  if (tick >= wire.k1) {
    const clean = wire.wait === 'clean' || (!wire.wait && tableDirty);
    return {
      text: clean ? '先收桌' : '等位中',
      seconds: 0,
      state: clean ? 'clean' : 'wait',
      clear: clean,
    };
  }
  return { text: `${wire.size} 位 ${seconds}`, seconds, state: 'count', clear: false };
}

function measureTextWidth(text: string, fontSize: number): number {
  return [...text].reduce(
    (sum, ch) =>
      sum + (/[\u2e80-\uffef]/.test(ch) ? fontSize : ch === ' ' ? fontSize * 0.35 : fontSize * 0.65),
    0,
  );
}

/** 依整桌客人人數，取所有狀態中最長的文字來固定牌子寬度（避免倒數一位數／換字時跳位） */
export function partySignSize(
  size: number,
  u: number,
  padX = 11 * u,
  minH = 24,
): { w: number; h: number; fontSize: number } {
  const fontSize = Math.max(PARTY_SIGN_MIN_FONT, Math.round(12 * u));
  const longest = Math.max(
    measureTextWidth(`${size} 位 15`, fontSize),
    measureTextWidth('先收桌', fontSize),
    measureTextWidth('等位中', fontSize),
    measureTextWidth('不來了', fontSize),
  );
  const w = Math.ceil(longest + padX);
  const h = Math.max(minH, Math.round(minH * u));
  return { w, h, fontSize };
}

/** 投影整張大桌的桌面範圍（用來檢查牌子中心是否留在大桌上） */
export function tableBounds(sight: Sight, tableIndex: number): Box | null {
  const tbl = sight.level.tables?.[tableIndex];
  if (!tbl) return null;
  const rect = sight.rect ?? wholeMap(sight.map);
  const [ox, oy, rw, rh] = rect;
  const x0 = tbl.at[0] - 0.5;
  const y0 = tbl.at[1] - 0.5;
  const x1 = tbl.at[0] + tbl.size[0] - 0.5;
  const y1 = tbl.at[1] + tbl.size[1] - 0.5;
  const corners = [
    project(sight.view, worldX(rw, x0 - ox), TOP, worldZ(rh, y0 - oy)),
    project(sight.view, worldX(rw, x1 - ox), TOP, worldZ(rh, y0 - oy)),
    project(sight.view, worldX(rw, x0 - ox), TOP, worldZ(rh, y1 - oy)),
    project(sight.view, worldX(rw, x1 - ox), TOP, worldZ(rh, y1 - oy)),
  ];
  const minX = Math.min(...corners.map((p) => p.x));
  const maxX = Math.max(...corners.map((p) => p.x));
  const minY = Math.min(...corners.map((p) => p.y));
  const maxY = Math.max(...corners.map((p) => p.y));
  return { x: minX, y: minY, w: maxX - minX, h: maxY - minY };
}

/** 替大桌預告牌挑選固定位置：優先縮減內距並讓中心留在大桌內，避免跳位與離開大桌 */
export function placePartySign(
  sight: Sight,
  tableIndex: number,
  size: number,
  plan?: Plan,
): { box: Box; fontSize: number } | null {
  const tbl = sight.level.tables?.[tableIndex];
  if (!tbl) return null;
  const rect = sight.rect ?? wholeMap(sight.map);
  const [ox, oy, rw, rh] = rect;
  const gx = tbl.at[0] + (tbl.size[0] - 1) / 2;
  const gy = tbl.at[1] + (tbl.size[1] - 1) / 2;
  if (gx < ox || gx > ox + rw - 1 || gy < oy || gy > oy + rh - 1) return null;

  const anchor = project(sight.view, worldX(rw, gx - ox), TOP, worldZ(rh, gy - oy));
  const bounds = tableBounds(sight, tableIndex)!;
  const { u, view, safe } = sight;

  const asks = asksOf(sight);
  const { plates, door, stocks } = sceneryOf(sight);
  const p = plan ?? planBubbles(sight);
  // 自己這桌的椅子盤子、臉和泡泡不算障礙：牌子本來就擺在這張桌上，
  // 把它們算進去會逼牌子離開桌面（或落到保底位置疊到別的東西）
  const own = new Set(sight.map.stations.filter((s) => s.table === tableIndex).map((s) => s.id));
  const keep: Box[] = [
    ...asks.filter((a) => !own.has(a.id)).map((a) => faceOf(a, u)),
    ...plates.filter((pl) => !own.has(pl.id)).map((pl) => pl.box),
    ...(door ? [door] : []),
    ...stocks,
    ...hudBoxes(view.width, u, safe),
    holdKeep(sight.level, view, u, safe),
    ...[...p.orders.values(), ...p.pays.values(), ...p.spares.values()]
      .filter((b) => !own.has(b.id))
      .map((b) => framed(b, BUBBLE.edge * u)),
  ];

  const area = areaOf(sight);
  const edge = BUBBLE.edge * u;
  const step = Math.max(2, Math.round(3 * u));
  const isSmallTable = tbl.size[0] <= 2 && tbl.size[1] <= 2;

  const fitIn = (
    w: number,
    h: number,
    fontSize: number,
    allowBox: Box,
    useEdge = edge,
  ): { box: Box; fontSize: number } | null => {
    const candidates: Array<{ cx: number; cy: number; dist: number }> = [];
    for (let cy = allowBox.y; cy <= allowBox.y + allowBox.h + 0.01; cy += step) {
      for (let cx = allowBox.x; cx <= allowBox.x + allowBox.w + 0.01; cx += step) {
        const dx = cx - anchor.x;
        const dy = cy - anchor.y;
        candidates.push({ cx, cy, dist: dx * dx + dy * dy });
      }
    }
    candidates.sort((a, b) => a.dist - b.dist);
    for (const cand of candidates) {
      const box: Box = { x: cand.cx - w / 2, y: cand.cy - h / 2, w, h };
      const outer = framed(box, useEdge);
      if (
        outer.x < area.x ||
        outer.x + outer.w > area.x + area.w ||
        outer.y < area.y ||
        outer.y + outer.h > area.y + area.h
      ) {
        continue;
      }
      if (keep.every((k) => cover(outer, k) === 0)) {
        return { box, fontSize };
      }
    }
    return null;
  };

  // 先在正常 → 緊湊內距下嚴格要求中心落在大桌範圍內（字級永遠 ≥12 px）
  const passes: Array<{ padX: number; minH: number; edgeMul: number }> = [
    { padX: 11 * u, minH: 24, edgeMul: 1 },
    { padX: 6 * u, minH: 21, edgeMul: 0.7 },
    { padX: 3 * u, minH: 18, edgeMul: 0.4 },
    { padX: 2 * u, minH: 16, edgeMul: 0.15 },
  ];
  for (const pass of passes) {
    const { w, h, fontSize } = partySignSize(size, u, pass.padX, pass.minH);
    const hit = fitIn(w, h, fontSize, bounds, edge * pass.edgeMul);
    if (hit) return hit;
  }

  // 2×2 的小大桌（如 1-5）桌面窄，允許中心貼著桌邊（往外擴半個最小邊長內）
  if (isSmallTable) {
    const pad = Math.min(bounds.w, bounds.h) * 0.45;
    const expanded: Box = {
      x: bounds.x - pad,
      y: bounds.y - pad,
      w: bounds.w + pad * 2,
      h: bounds.h + pad * 2,
    };
    for (const pass of passes) {
      const { w, h, fontSize } = partySignSize(size, u, pass.padX, pass.minH);
      const hit = fitIn(w, h, fontSize, expanded, edge * pass.edgeMul);
      if (hit) return hit;
    }
  }

  // 最後保底：挑離桌面中心最近且重疊最小的合法位置
  const { w, h, fontSize } = partySignSize(size, u, 3 * u, 18);
  const maxX = Math.round(180 * u);
  const maxY = Math.round(120 * u);
  const fallbackBox: Box = {
    x: bounds.x + bounds.w / 2 - w / 2,
    y: bounds.y + bounds.h / 2 - h / 2,
    w,
    h,
  };
  let best = fallbackBox;
  let leastOverlap = Number.POSITIVE_INFINITY;
  let bestDist = Number.POSITIVE_INFINITY;
  for (let dy = -maxY; dy <= maxY; dy += Math.max(4, step)) {
    for (let dx = -maxX; dx <= maxX; dx += Math.max(4, step)) {
      const box: Box = { x: anchor.x + dx - w / 2, y: anchor.y + dy - h / 2, w, h };
      const outer = framed(box, edge);
      if (
        outer.x < area.x ||
        outer.x + outer.w > area.x + area.w ||
        outer.y < area.y ||
        outer.y + outer.h > area.y + area.h
      ) {
        continue;
      }
      const overlap = keep.reduce((sum, k) => sum + cover(outer, k), 0);
      const dist = dx * dx + dy * dy;
      if (overlap < leastOverlap || (overlap === leastOverlap && dist < bestDist)) {
        leastOverlap = overlap;
        bestDist = dist;
        best = box;
      }
    }
  }
  return { box: best, fontSize };
}

/** 算出目前畫面上要畫出的所有大桌預告牌子（可傳入快取避免每格重算） */
export function partySignViews(
  sight: Sight,
  entities: ReadonlyMap<string, Json>,
  tick: number,
  plan?: Plan,
  cache?: PartySpotCache,
): PartySignView[] {
  const out: PartySignView[] = [];
  for (const [key, value] of entities) {
    if (!/^t\d+$/.test(key)) continue;
    const wire = value as unknown as PartyWire;
    if (wire.in > 0) continue;
    const dirty = partyTableDirty(entities, sight.map, wire.table);
    const { text, seconds, state, clear } = partySignText(wire, tick, dirty);
    const cacheKey = `${wire.table}|${wire.size}`;
    let placed: { box: Box; fontSize: number } | null;
    if (cache?.has(cacheKey)) {
      placed = cache.get(cacheKey)!;
    } else {
      placed = placePartySign(sight, wire.table, wire.size, plan);
      cache?.set(cacheKey, placed);
    }
    if (!placed) continue;
    out.push({
      key,
      table: wire.table,
      size: wire.size,
      seconds,
      state,
      clear,
      text,
      box: placed.box,
      fontSize: placed.fontSize,
    });
  }
  return out;
}
