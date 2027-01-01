import type { ScreenRect } from '../../../../shared/levels/types.ts';
import type { ChefWire } from '../../../../shared/sim/types.ts';
import { SIGN } from '../../model/bubble-plan.ts';
import { windowSigns } from '../../model/takeaway.ts';
import { project, TILE, TOP, worldX, worldZ } from '../../model/view.ts';
import type { OverlayFrame } from './frame.ts';
import { CREAM, INK, type Pen } from './pen.ts';

/** 畫在地上和檯面的框：教學框選、要補貨的箱子、外帶窗口 */

/** 教學框選的顏色 */
const MARK = '#ffd34d';

export function drawMarks(pen: Pen, f: OverlayFrame, [ox, oy, rw, rh]: ScreenRect): void {
  const { c } = pen;
  const { w, h } = f.map.grid;
  const half = (TILE / 2) * (0.92 + 0.06 * Math.sin(pen.t * 5));
  for (const m of f.marks ?? []) {
    if (m.x < ox || m.x > ox + rw - 1 || m.y < oy || m.y > oy + rh - 1) continue;
    const [x, z] = [worldX(w, m.x), worldZ(h, m.y)];
    const height = m.floor ? 0.03 : TOP;
    const corners = [
      [-half, -half],
      [half, -half],
      [half, half],
      [-half, half],
    ].map(([dx, dz]) => project(f.view, x + dx!, height, z + dz!));
    c.beginPath();
    for (const [i, p] of corners.entries()) {
      if (i === 0) c.moveTo(p.x, p.y);
      else c.lineTo(p.x, p.y);
    }
    c.closePath();
    c.lineJoin = 'round';
    c.lineWidth = 5 * f.u;
    c.strokeStyle = INK;
    c.stroke();
    c.lineWidth = 2.6 * f.u;
    c.strokeStyle = MARK;
    c.stroke();
  }
}

export function drawWindows(pen: Pen, f: OverlayFrame, [ox, oy, rw, rh]: ScreenRect): void {
  const chef = f.entities.get(`c${f.me}`) as unknown as ChefWire | undefined;
  const signs = windowSigns(f.level, f.map, f.entities, chef?.h).filter(
    ({ station: s }) => s.x >= ox && s.x <= ox + rw - 1 && s.y >= oy && s.y <= oy + rh - 1,
  );
  if (signs.length === 0) return;
  drawMarks(pen, { ...f, marks: signs.filter((w) => w.ready).map((w) => w.station) }, [ox, oy, rw, rh]);
  const { w, h } = f.map.grid;
  const { u } = f;
  for (const { station: s, ready } of signs) {
    const at = project(f.view, worldX(w, s.x), TOP, worldZ(h, s.y) + SIGN.down);
    const text = ready ? '交這裡' : '外帶';
    const [bw, bh] = [(ready ? SIGN.w : 30) * u, SIGN.h * u];
    pen.capsule(at.x, at.y, bw, bh, ready ? MARK : CREAM, INK);
    pen.text(text, at.x, at.y + 0.5 * u, 10 * u, INK);
  }
}
