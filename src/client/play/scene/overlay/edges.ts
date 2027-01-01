import { type Box, cover } from '../../model/bubbles.ts';
import { alertPlaces } from '../../model/hints.ts';
import { seatColor } from '../../model/looks.ts';
import type { OffScreenAlert, ScreenEdge } from '../../model/screens.ts';
import { project } from '../../model/view.ts';
import type { Bubbled } from './bubble.ts';
import { type OverlayFrame, PAYER } from './frame.ts';
import { CREAM, deep, FONT, HEAT, INK, MOOD, PAPER, type Pen } from './pen.ts';

/** 指向畫面外或遠處的提示：叫你收錢的箭頭、另一區的邊緣提示 */

export function arrow(pen: Pen, f: OverlayFrame, now: ReadonlyMap<string, Bubbled>): void {
  const me = f.people.find((p) => p.seat === f.me);
  const to = now.get(PAYER)?.head;
  if (!me || !to) return;
  const { u } = f;
  const from = project(f.view, me.x, 0.3, me.z);
  const [dx, dy] = [to.x - from.x, to.y - from.y];
  if (Math.hypot(dx, dy) < 80 * u) return;
  const { c } = pen;
  const a = Math.atan2(dy, dx);
  const near = {
    x: from.x + Math.cos(a) * 50 * u - 24 * u,
    y: from.y + Math.sin(a) * 50 * u - 24 * u,
    w: 48 * u,
    h: 48 * u,
  };
  // 被泡泡蓋住一半的箭頭看不懂；這時候已經在客人旁邊了
  if ([...now.values()].some((b) => cover(b.box, near) > 0)) return;
  for (let i = 0; i < 3; i++) {
    const d = (32 + i * 12 + ((pen.t * 24) % 12)) * u;
    c.save();
    c.translate(from.x + Math.cos(a) * d, from.y + Math.sin(a) * d);
    c.rotate(a);
    c.beginPath();
    c.moveTo(-4 * u, -7 * u);
    c.lineTo(5 * u, 0);
    c.lineTo(-4 * u, 7 * u);
    c.lineWidth = 7 * u;
    c.strokeStyle = CREAM;
    c.stroke();
    c.lineWidth = 4 * u;
    c.strokeStyle = deep(seatColor(f.me));
    c.stroke();
    c.restore();
  }
}

export function drawAlerts(
  pen: Pen,
  f: OverlayFrame,
  alerts: readonly OffScreenAlert[],
  strip: Box | null,
): Box[] {
  const { c } = pen;
  const { u } = f;
  const edge = alerts[0]!.edge;
  const chev = 10 * u;
  const hits: Box[] = [];
  c.font = `900 ${12 * u}px ${FONT}`;
  const widths = alerts.map((a) => c.measureText(a.label).width + chev + 22 * u);

  const drawChevron = (cx: number, cy: number, dir: ScreenEdge, color: string) => {
    c.save();
    c.translate(cx, cy);
    const r = 4 * u;
    const rot =
      dir === 'right' ? 0 : dir === 'left' ? Math.PI : dir === 'bottom' ? Math.PI / 2 : -Math.PI / 2;
    c.rotate(rot);
    c.beginPath();
    c.moveTo(-r * 0.6, -r);
    c.lineTo(r * 0.8, 0);
    c.lineTo(-r * 0.6, r);
    c.lineWidth = 2.4 * u;
    c.strokeStyle = color;
    c.stroke();
    c.restore();
  };

  const drawOne = (a: OffScreenAlert, { x, y, w, h }: Box) => {
    const pulse = a.urgent || a.kind === 'burn' ? Math.sin(pen.t * 10) * 1.4 : 0;
    const bx = x + (edge === 'left' || edge === 'right' ? pulse : 0);
    const by = y + (edge === 'top' || edge === 'bottom' ? pulse : 0);
    const partyClear = a.kind === 'party' && a.urgent;
    const fill = partyClear
      ? HEAT
      : a.urgent
        ? deep(seatColor(f.me))
        : a.kind === 'burn'
          ? MOOD.red
          : a.kind === 'call'
            ? PAPER
            : CREAM;
    const ink = partyClear ? INK : a.urgent || a.kind === 'burn' ? CREAM : INK;
    const border = partyClear ? INK : a.urgent ? CREAM : a.kind === 'burn' ? CREAM : INK;
    pen.capsule(bx + w / 2, by + h / 2, w, h, fill, border);
    const onRight = edge === 'right';
    const chevX = onRight ? bx + w - 12 * u : bx + 12 * u;
    drawChevron(chevX, by + h / 2, edge, ink);
    const textX = onRight ? bx + (w - chev - 8 * u) / 2 : bx + chev + 8 * u + (w - chev - 8 * u) / 2;
    pen.text(a.label, textX, by + h / 2 + 0.5 * u, 12 * u, ink);
    const hitW = Math.max(44, w);
    const hitH = Math.max(44, h);
    hits.push({
      x: x + w / 2 - hitW / 2,
      y: y + h / 2 - hitH / 2,
      w: hitW,
      h: hitH,
    });
  };

  const places = alertPlaces(widths, edge, f, strip);
  for (const [i, a] of alerts.entries()) drawOne(a, places[i]!);
  return hits;
}
