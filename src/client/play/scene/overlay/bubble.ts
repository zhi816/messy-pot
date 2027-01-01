import { type Box, BUBBLE, bubbleTailLength, type Placed } from '../../model/bubbles.ts';
import { type CallView, callView, moodOf, type OrderView } from '../../model/hud.ts';
import { seatColor } from '../../model/looks.ts';
import { COIN, facePic } from '../../model/pictures.ts';
import type { Point } from '../../model/view.ts';
import type { Head, OverlayFrame } from './frame.ts';
import { CREAM, deep, INK, MOOD, PAPER, type Pen } from './pen.ts';

/** 點餐和結帳的泡泡怎麼畫（放哪裡在 places.ts） */

/** 蓋到客人的泡泡底色有多透（問題 91） */
const FADED = 0.55;

/** 一個泡泡放在哪、指著誰；faded：蓋到客人，底色淡掉 */
export type Bubbled = { head: Head; box: Placed; faded?: boolean };

export function callee(f: OverlayFrame, call: CallView): string {
  return call.seat === null ? '誰都可以' : (f.people.find((p) => p.seat === call.seat)?.name ?? '');
}

export function bubble(
  pen: Pen,
  f: OverlayFrame,
  { box, head, faded }: Bubbled,
  age: number,
  tone: keyof typeof MOOD | 'pay',
  inside: (box: Box) => void,
  late: boolean,
): void {
  const { c } = pen;
  const { u } = f;
  const call = tone === 'pay' ? callView(f.entities, f.tick) : null;
  const edge = tone !== 'pay' ? MOOD[tone] : call?.seat == null ? INK : deep(seatColor(call.seat));
  c.save();
  // 剛出現時彈一下；快要走人時左右晃，趕時間不只靠顏色
  const pop = Math.min(1, age / 0.18);
  const [cx, cy] = [box.x + box.w / 2, box.y + box.h / 2];
  c.translate(cx + (late ? Math.sin(pen.t * 24) * 1.6 : 0), cy);
  c.scale(0.7 + 0.3 * pop, 0.7 + 0.3 * pop);
  c.translate(-cx, -cy);
  // 沒地方可放、會蓋到客人時只淡掉底色，菜的圖和耐心照常畫
  if (faded) c.globalAlpha = FADED;
  shell(pen, box, box.side, head, edge, tone === 'pay' ? PAPER : CREAM, u, f.level.ui?.shortTail === true);
  c.globalAlpha = 1;
  inside(box);
  c.restore();
}

export function shell(
  pen: Pen,
  b: Box,
  side: Placed['side'],
  head: Point & { chin: number },
  edge: string,
  fill: string,
  u: number,
  shortTail = false,
) {
  const { c } = pen;
  const [t, k] = [7 * u, 14 * u];
  c.beginPath();
  c.roundRect(b.x, b.y, b.w, b.h, b.h / 2);
  // 尖角要和外框同一個方向（順時針），疊到的地方才不會被挖空
  const spike = (from: Point, tip: Point, to: Point) => {
    c.moveTo(from.x, from.y);
    c.lineTo(tip.x, tip.y);
    c.lineTo(to.x, to.y);
  };
  const long = bubbleTailLength(side, b, head, u, shortTail);
  if (side === 'above' || side === 'below') {
    const x = Math.min(b.x + b.w - k, Math.max(b.x + k, head.x));
    const tip = Math.min(x + long, Math.max(x - long, head.x));
    const [l, r] = [x - t, x + t];
    if (side === 'above') {
      const y = b.y + b.h - 1;
      spike({ x: r, y }, { x: tip, y: y + 1 + long }, { x: l, y });
    } else spike({ x: l, y: b.y + 1 }, { x: tip, y: b.y - long }, { x: r, y: b.y + 1 });
  } else {
    const y = b.y + b.h / 2;
    if (side === 'right') {
      const x = b.x + 4 * u;
      spike({ x, y: y + t }, { x: b.x - long, y }, { x, y: y - t });
    } else {
      const x = b.x + b.w - 4 * u;
      spike({ x, y: y - t }, { x: b.x + b.w + long, y }, { x, y: y + t });
    }
  }
  c.save();
  c.shadowColor = 'rgba(69,49,31,.45)';
  c.shadowBlur = 5 * u;
  c.shadowOffsetY = 2 * u;
  c.lineWidth = 5 * u;
  c.strokeStyle = edge;
  c.stroke();
  c.restore();
  c.fillStyle = fill;
  c.fill();
}

export function chip(pen: Pen, b: Box, pic: string, left: number, color: string, u: number): void {
  pen.picture(pic, b.x + b.w / 2, b.y + b.h / 2 - 0.5 * u, 26 * u, 24 * u);
  pen.patience(b.x + b.w - 4 * u, b.y + b.h - 4 * u, 6.5 * u, left, color);
}

export function order(
  pen: Pen,
  b: Box,
  o: OrderView,
  dishes: OrderView['dishes'],
  u: number,
  ware: string,
): void {
  const y = b.y + b.h / 2;
  const [first] = dishes;
  if (b.w < BUBBLE.one * u - 1 && first) {
    chip(pen, b, first.id, o.left, MOOD[o.mood], u);
    return;
  }
  pen.patience(b.x + 16 * u, y, 10 * u, o.left, MOOD[o.mood]);
  if (o.asking) {
    pen.text('點餐', b.x + 46 * u, y + 0.5 * u, 15 * u, INK);
  } else if (o.waiting === 'plate') {
    // 只有空盤和耐心：還不知道他要吃什麼
    pen.picture(ware, b.x + 43 * u, y, 31 * u, 28 * u);
  } else if (o.waiting === 'think') {
    pen.text('…', b.x + 43 * u, y - 3 * u, 20 * u, INK);
  } else {
    let x = b.x + 43 * u;
    for (const d of dishes) {
      pen.c.globalAlpha = d.done ? 0.35 : 1;
      pen.picture(d.id, x, y, 31 * u, 28 * u);
      pen.c.globalAlpha = 1;
      if (d.done) {
        pen.dot({ x, y }, 8 * u, MOOD.green, CREAM);
        pen.tickMark({ x, y }, 4 * u);
      }
      x += BUBBLE.more * u;
      if (d.more === undefined) continue;
      if (d.more > 0) pen.text(`×${d.more}`, x, y + 0.5 * u, 17 * u, INK);
      x += BUBBLE.more * u;
    }
  }
  if (!o.hurry) return;
  const { c } = pen;
  c.beginPath();
  c.roundRect(b.x + b.w - 18 * u, b.y + b.h - 13 * u, 16 * u, 13 * u, 6 * u);
  c.fillStyle = MOOD.red;
  c.fill();
  pen.text('急', b.x + b.w - 10 * u, b.y + b.h - 6 * u, 11 * u, CREAM);
}

export function pay(pen: Pen, b: Box, call: CallView, f: OverlayFrame): void {
  const { c } = pen;
  const { u } = f;
  const y = b.y + b.h / 2;
  const who = f.people.find((p) => p.seat === call.seat);
  // 排隊的位子只放得下小圓泡泡：畫頭像（誰都可以就畫金幣）
  if (b.w < BUBBLE.one * u - 1) {
    const pic = who?.look ? facePic(who.look) : COIN;
    chip(pen, b, pic, call.left, MOOD[moodOf(call.left)], u);
    return;
  }
  pen.patience(b.x + 16 * u, y, 10 * u, call.left, MOOD[moodOf(call.left)]);
  const [x, r] = [b.x + 43 * u, 12 * u];
  if (who?.look) {
    c.save();
    c.beginPath();
    c.arc(x, y, r, 0, Math.PI * 2);
    c.lineWidth = 3.5 * u;
    c.strokeStyle = deep(seatColor(who.seat));
    c.stroke();
    c.fillStyle = CREAM;
    c.fill();
    c.clip();
    pen.picture(facePic(who.look), x, y, r * 2, r * 2);
    c.restore();
    pen.picture(COIN, x + 11 * u, y - 10 * u, 14 * u, 14 * u);
  } else pen.picture(COIN, x, y, 24 * u, 24 * u);
  const room = b.x + b.w - (x + r + 4 * u) - 6 * u;
  c.textAlign = 'left';
  const color = who ? deep(seatColor(who.seat)) : INK;
  pen.text(pen.short(callee(f, call), 13 * u, room), x + r + 5 * u, y + 0.5 * u, 13 * u, color);
  c.textAlign = 'center';
}

export function drinkChip(pen: Pen, b: Box, dish: string, u: number): void {
  const [x, y] = [b.x + b.w / 2, b.y + b.h / 2];
  pen.capsule(x, y, b.w, b.h, CREAM, INK);
  pen.picture(dish, x, y, 26 * u, 23 * u);
}

export function called(pen: Pen, { x, y: top, w, h }: Box, f: OverlayFrame): void {
  const { c } = pen;
  const { u } = f;
  const y = top + Math.sin(pen.t * 6) * 1.2;
  c.beginPath();
  c.roundRect(x, y, w, h, 13 * u);
  c.lineWidth = 4 * u;
  c.strokeStyle = CREAM;
  c.stroke();
  c.fillStyle = deep(seatColor(f.me));
  c.fill();
  pen.picture(COIN, x + 20 * u, y + h / 2, 19 * u, 19 * u);
  pen.text('客人叫你收錢', x + 80 * u, y + h / 2 + 0.5 * u, 15 * u, CREAM);
}
