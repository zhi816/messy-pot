import type { ScreenRect, Station } from '../../../../shared/levels/types.ts';
import { cookTicks, heatState, workDone } from '../../../../shared/sim/cooking.ts';
import type { Process, StationWire } from '../../../../shared/sim/types.ts';
import { stockBadgeBox } from '../../model/bubble-plan.ts';
import { type Box, framed } from '../../model/bubbles.ts';
import { clearOfHud } from '../../model/hints.ts';
import { stockPic } from '../../model/pictures.ts';
import { stockPairColor } from '../../model/seating.ts';
import { type Point, project, TILE, worldX, worldZ } from '../../model/view.ts';
import { badgeHeight } from '../kitchen.ts';
import type { OverlayFrame } from './frame.ts';
import { CREAM, FONT, HEAT, INK, MOOD, type Pen, WATER } from './pen.ts';

/** 工作站上面畫的東西：火候和進度、自助餐數量牌、冷藏櫃和飲料機的存量牌 */

/** 檯面上那一疊、水槽裡洗好還沒拿走的，有幾個乾淨的 */
const cleanOn = (s: Station, wire: StationWire): number =>
  s.kind === 'sink' ? (wire.n ?? 0) : wire.i?.t === 'plate' ? (wire.i.n ?? 0) : 0;

/** 自助餐數量牌的框：往廚房側挪，不蓋菜盤（問題 45，model/bubble-plan.ts 算） */
export function stockBox(f: OverlayFrame, s: Station): Box {
  const { w, h } = f.map.grid;
  return stockBadgeBox(f.view, f.map, s, f.u, [worldX(w, s.x), worldZ(h, s.y)]);
}

/** 火候、進度畫在哪裡：東西正上方，被分數擋到就讓開。數量牌回傳牌子中心 */
export function badgeAt(f: OverlayFrame, s: Station): Point {
  if (s.kind === 'buffet') {
    const box = stockBox(f, s);
    return { x: box.x + box.w / 2, y: box.y + box.h / 2 };
  }
  const { w, h } = f.map.grid;
  return clearOfHud(project(f.view, worldX(w, s.x), badgeHeight(s), worldZ(h, s.y)), f);
}

/** 正在顯示存量牌的工作站（R 冷藏櫃、有存量的 L 飲料機）位置 */
export function stockPillAt(f: OverlayFrame, s: Station): Point {
  const { w, h } = f.map.grid;
  const p = project(f.view, worldX(w, s.x), 0.28, worldZ(h, s.y) + TILE * 0.42);
  return clearOfHud(p, f);
}

/** 存量牌（R 冷藏櫃、有存量的 L 飲料機）永遠畫在廚師名牌、手持物泡泡與喊話之後 */
export function drawStockPills(pen: Pen, f: OverlayFrame, rect: ScreenRect): void {
  const [ox, oy, rw, rh] = rect;
  const { u } = f;
  for (const s of f.map.stations) {
    if (s.x < ox || s.x > ox + rw - 1 || s.y < oy || s.y > oy + rh - 1) continue;
    const wire = f.entities.get(s.id) as StationWire | undefined;
    if (!wire?.stk) continue;
    const { n, cap, idx, item } = wire.stk;
    const empty = n === 0;
    const pair = stockPairColor(item, idx);
    const at = stockPillAt(f, s);
    const pulse = empty ? 1 + Math.sin(pen.t * 10) * 0.08 : 1;
    // 小圖和數字中間留空，牌子寬度照字寬算，數字不會被小圖壓到（問題 82）
    const label = `${n}/${cap}`;
    const size = 11.5 * u;
    pen.c.font = `900 ${size}px ${FONT}`;
    const textW = pen.c.measureText(label).width;
    const pic = 20 * u * pulse;
    const gap = 2.5 * u;
    const content = pic + gap + textW;
    const pw = Math.max(40 * u * pulse, content + 7 * u);
    const ph = 20 * u * pulse;
    // 左右緊鄰的兩塊往兩邊讓開，後畫的那塊才不會壓到前一塊的份數
    let shift = 0;
    for (const o of f.map.stations) {
      if (o.y !== s.y || Math.abs(o.x - s.x) !== 1) continue;
      if (!(f.entities.get(o.id) as StationWire | undefined)?.stk) continue;
      const apart = Math.abs(stockPillAt(f, o).x - at.x);
      shift += Math.sign(s.x - o.x) * Math.max(0, (pw + 3 * u - apart) / 2);
    }
    const pos = { x: at.x + shift, y: at.y };
    const fill = empty ? MOOD.red : n === 1 ? HEAT : CREAM;
    const border = empty ? CREAM : pair.edge;
    pen.capsule(pos.x, pos.y, pw, ph, fill, border);
    // 左邊是存的那一樣，右邊是還剩幾份
    const left = pos.x - content / 2;
    pen.picture(stockPic(item), left + pic / 2, pos.y, pic, pic);
    pen.text(label, left + pic + gap + textW / 2, pos.y + 0.5 * u, size, empty ? CREAM : INK);
  }
}

export function station(
  pen: Pen,
  s: Station,
  wire: StationWire,
  tick: number,
  at: Point,
  u: number,
  cell: number,
): void {
  if (s.kind === 'buffet' && wire.buf) {
    const { stock, cap } = wire.buf;
    const empty = stock === 0;
    const { dish } = wire.buf;
    const pulse = empty ? 1 + Math.sin(pen.t * 10) * 0.06 : 1;
    // 牌子往廚房側挪開菜盤（問題 45），at 是牌子中心。左邊是菜的小圖，右邊是還剩幾份
    const pw = Math.min(46 * u, cell - 4) * pulse;
    const ph = 20 * u * pulse;
    const py = at.y;
    pen.capsule(at.x, py, pw, ph, empty ? MOOD.red : stock === 1 ? HEAT : CREAM, empty ? CREAM : INK);
    const pic = Math.min(20 * u, pw * 0.48);
    pen.picture(dish, at.x - pw / 2 + pic * 0.56, py, pic, pic);
    // 數字置中在小圖右邊剩下的地方，不壓到圖
    const size = Math.min(12.5 * u, pw * 0.285);
    pen.text(`${stock}/${cap}`, at.x + pw * 0.265, py + 0.5 * u, size, empty ? CREAM : INK);
    return;
  }
  if (wire.fire) {
    const pulse = 1 + Math.sin(pen.t * 10) * 0.12;
    pen.dot({ x: at.x, y: at.y - 14 }, 12 * pulse, MOOD.red);
    pen.text('!', at.x, at.y - 13, 17, CREAM);
    if (wire.w) pen.pie({ x: at.x, y: at.y - 14 }, 17, workDone(wire.w, tick) / wire.w.n, WATER);
    return;
  }
  if (wire.w) {
    const done = workDone(wire.w, tick) / wire.w.n;
    if (done > 0) pen.pie(at, 13, done, s.kind === 'sink' ? WATER : MOOD.green);
    return;
  }
  // 疊著幾個乾淨的：3D 的盤子／碗很薄，看不出幾個，標數字
  if (s.kind === 'sink' && (wire.n ?? 0) > 0 && (wire.nb ?? 0) > 0) {
    pen.text(`盤${wire.n} 碗${wire.nb}`, at.x, at.y, 11.5 * u, CREAM, INK);
  } else {
    const stacked = s.kind === 'sink' ? (wire.n ?? 0) + (wire.nb ?? 0) : cleanOn(s, wire);
    if (stacked > 1) pen.text(`×${stacked}`, at.x, at.y, 14 * u, CREAM, INK);
  }
  if (!wire.cook || !s.item) return;
  const process = s.item as Process;
  const state = heatState(process, wire.cook, tick);
  if (state === 'cooking') {
    pen.pie(at, 14, (tick - (wire.cook.k ?? tick)) / cookTicks(process), MOOD.yellow);
  } else if (state === 'done') {
    pen.dot({ x: at.x + 12, y: at.y - 8 }, 9, MOOD.green, CREAM);
    pen.tickMark({ x: at.x + 12, y: at.y - 8 }, 4.5);
    if (wire.cook.s > 1) pen.text(`×${wire.cook.s}`, at.x - 12, at.y - 8, 13, CREAM, INK);
  } else if (state === 'warn') {
    if (Math.sin(pen.t * 14) > -0.35) {
      const p = { x: at.x, y: at.y - 10 };
      const { c } = pen;
      c.beginPath();
      c.moveTo(p.x, p.y - 13);
      c.lineTo(p.x + 14, p.y + 11);
      c.lineTo(p.x - 14, p.y + 11);
      c.closePath();
      c.fillStyle = HEAT;
      c.fill();
      c.strokeStyle = INK;
      c.lineWidth = 2.5;
      c.stroke();
      pen.text('!', p.x, p.y + 3, 16, MOOD.red);
    }
  } else pen.text('✕', at.x, at.y - 6, 18, MOOD.red, CREAM);
}

/** 正在顯示火候、進度或餐檯／冷藏櫃存量的工作站，名牌不要蓋住 */
export function badges(f: OverlayFrame): Box[] {
  const { map, entities } = f;
  const out: Box[] = [];
  for (const s of map.stations) {
    const wire = entities.get(s.id) as StationWire | undefined;
    if (!wire?.cook && !wire?.stk && !(s.kind === 'buffet' && wire?.buf) && !(wire && cleanOn(s, wire) > 1))
      continue;
    if (wire?.stk) {
      const p = stockPillAt(f, s);
      out.push({ x: p.x - 26 * f.u, y: p.y - 13 * f.u, w: 52 * f.u, h: 26 * f.u });
      continue;
    }
    if (s.kind === 'buffet') {
      out.push(framed(stockBox(f, s), 2));
      continue;
    }
    const p = badgeAt(f, s);
    out.push({ x: p.x - 20, y: p.y - 14, w: 40, h: 28 });
  }
  return out;
}
