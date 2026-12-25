import { TICK_HZ } from '../../../shared/config.ts';
import type { Json } from '../../../shared/entities.ts';
import type { LevelMap } from '../../../shared/levels/types.ts';
import type {
  CallWire,
  GuestWalkWire,
  OrderWire,
  PartyWire,
  StationWire,
} from '../../../shared/sim/types.ts';
import { areaOf, asksOf, type Plan, planBubbles, type Sight, sceneryOf } from './bubble-plan.ts';
import { type Box, BUBBLE, cover, faceOf, framed, hudBoxes } from './bubbles.ts';
import { wholeMap } from './seats.ts';
import { project, TOP, worldX, worldZ } from './view.ts';

/**
 * 整桌客人預告牌子的文案與擺位（W30）。純計算，不碰 DOM 或 three.js。
 * 667×375 時字至少 12 px，避開所有客人的臉、桌上的盤子、訂單與結帳泡泡、門、餐檯存量與角落按鈕。
 */

export const PARTY_SIGN_MIN_FONT = 12;

export interface PartySignView {
  key: string;
  table: number;
  size: number;
  seconds: number;
  clear: boolean;
  text: string;
  box: Box;
  fontSize: number;
}

/** 後備檢查：若快照沒帶 wait 欄位，由現場實體判斷該張大桌是否還沒收乾淨 */
export function partyTableDirty(
  entities: ReadonlyMap<string, Json>,
  map: LevelMap,
  tableIndex: number,
): boolean {
  const chairIds = new Set<string>();
  for (const s of map.stations) {
    if (s.table !== tableIndex) continue;
    chairIds.add(s.id);
    const st = entities.get(s.id) as StationWire | undefined;
    if (st && ((st.d ?? 0) > 0 || st.eat !== undefined || st.again === 1 || st.tip !== undefined)) {
      return true;
    }
  }
  const call = entities.get('n') as unknown as CallWire | undefined;
  if (call?.at && chairIds.has(call.at)) return true;
  for (const [key, value] of entities) {
    if (key[0] === 'o') {
      const o = value as unknown as OrderWire;
      if (o.at && chairIds.has(o.at)) return true;
    } else if (key[0] === 'w') {
      const w = value as unknown as GuestWalkWire;
      if (w.at && chairIds.has(w.at)) return true;
    }
  }
  return false;
}

/** 計算牌子上顯示的文字：倒數中「6 位 12」，倒數完但桌子還沒收好「先收桌」 */
export function partySignText(
  wire: PartyWire,
  tick: number,
  tableDirty = false,
): { text: string; seconds: number; clear: boolean } {
  const seconds = Math.max(0, Math.ceil((wire.k1 - tick) / TICK_HZ));
  const clear = tick >= wire.k1 && (wire.wait === 'clean' || (!wire.wait && tableDirty));
  const text = clear ? '先收桌' : `${wire.size} 位 ${seconds}`;
  return { text, seconds, clear };
}

/** 估算牌子尺寸與字級（667×375 時字至少 12 px） */
export function partySignSize(text: string, u: number): { w: number; h: number; fontSize: number } {
  const fontSize = Math.max(PARTY_SIGN_MIN_FONT, Math.round(12 * u));
  const textW = [...text].reduce(
    (sum, ch) =>
      sum + (/[\u2e80-\uffef]/.test(ch) ? fontSize : ch === ' ' ? fontSize * 0.35 : fontSize * 0.65),
    0,
  );
  const w = Math.max(Math.round(52 * u), Math.ceil(textW + 11 * u));
  const h = Math.max(24, Math.round(24 * u));
  return { w, h, fontSize };
}

/** 替大桌預告牌挑選離桌面最近、且不蓋住任何重要元素的位置 */
export function placePartySign(
  sight: Sight,
  tableIndex: number,
  text: string,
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
  const { w, h, fontSize } = partySignSize(text, sight.u);
  const { u, view, safe } = sight;

  const asks = asksOf(sight);
  const { plates, door, stocks } = sceneryOf(sight);
  const p = plan ?? planBubbles(sight);
  const keep: Box[] = [
    ...asks.map((a) => faceOf(a, u)),
    ...plates.map((pl) => pl.box),
    ...(door ? [door] : []),
    ...stocks,
    ...hudBoxes(view.width, u, safe),
    ...[...p.orders.values(), ...p.pays.values(), ...p.spares.values()].map((b) =>
      framed(b, BUBBLE.edge * u),
    ),
  ];

  const area = areaOf(sight);
  const edge = BUBBLE.edge * u;
  const step = Math.max(3, Math.round(4 * u));
  const maxX = Math.round(180 * u);
  const maxY = Math.round(120 * u);

  const candidates: Array<{ cx: number; cy: number; dist: number }> = [];
  for (let dy = -maxY; dy <= maxY; dy += step) {
    for (let dx = -maxX; dx <= maxX; dx += step) {
      candidates.push({ cx: anchor.x + dx, cy: anchor.y + dy, dist: dx * dx + dy * dy });
    }
  }
  candidates.sort((a, b) => a.dist - b.dist);

  let fallback: Box | null = null;
  let leastOverlap = Number.POSITIVE_INFINITY;

  for (const cand of candidates) {
    const box: Box = { x: cand.cx - w / 2, y: cand.cy - h / 2, w, h };
    const outer = framed(box, edge);
    if (
      outer.x < area.x ||
      outer.x + outer.w > area.x + area.w ||
      outer.y < area.y ||
      outer.y + outer.h > area.y + area.h
    ) {
      continue;
    }
    let overlap = 0;
    for (const k of keep) {
      const hit = cover(outer, k);
      if (hit > 0) {
        overlap += hit;
        if (overlap >= leastOverlap) break;
      }
    }
    if (overlap === 0) return { box, fontSize };
    if (overlap < leastOverlap) {
      leastOverlap = overlap;
      fallback = box;
    }
  }

  return fallback ? { box: fallback, fontSize } : null;
}

/** 算出目前畫面上要畫出的所有大桌預告牌子 */
export function partySignViews(
  sight: Sight,
  entities: ReadonlyMap<string, Json>,
  tick: number,
  plan?: Plan,
): PartySignView[] {
  const out: PartySignView[] = [];
  for (const [key, value] of entities) {
    if (!/^t\d+$/.test(key)) continue;
    const wire = value as unknown as PartyWire;
    if (wire.in > 0) continue;
    const dirty = partyTableDirty(entities, sight.map, wire.table);
    const { text, seconds, clear } = partySignText(wire, tick, dirty);
    const placed = placePartySign(sight, wire.table, text, plan);
    if (!placed) continue;
    out.push({
      key,
      table: wire.table,
      size: wire.size,
      seconds,
      clear,
      text,
      box: placed.box,
      fontSize: placed.fontSize,
    });
  }
  return out;
}
