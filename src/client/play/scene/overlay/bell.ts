import type { ScreenRect } from '../../../../shared/levels/types.ts';
import type { BellWire } from '../../../../shared/sim/types.ts';
import { clearOfHud } from '../../model/hints.ts';
import { project, TILE, worldX, worldZ } from '../../model/view.ts';
import type { OverlayFrame } from './frame.ts';
import { CREAM, HEAT, INK, MOOD, type Pen } from './pen.ts';

/** 上課鐘關卡：備餐檯和攤位架的份數牌、排隊學生想要的餐 */

export function drawBellOverlays(pen: Pen, f: OverlayFrame, rect: ScreenRect): void {
  const bell = f.level.bell;
  const b = f.entities.get('b') as unknown as BellWire | undefined;
  if (!bell || !b) return;
  const [ox, oy, rw, rh] = rect;
  const { w, h } = f.map.grid;
  const { u } = f;
  const inRect = (x: number, y: number) => x >= ox && x <= ox + rw - 1 && y >= oy && y <= oy + rh - 1;
  // 備餐檯 N
  const [px, py] = bell.prep[0]!;
  if (inRect(px, py)) {
    const pos = clearOfHud(project(f.view, worldX(w, px), 0.62, worldZ(h, py) + TILE * 0.48), f);
    pen.capsule(pos.x, pos.y, 50 * u, 18 * u, b.prep.length > 0 ? HEAT : CREAM, INK);
    pen.text(`備餐 ${b.prep.length}`, pos.x, pos.y + 0.5 * u, 10.5 * u, INK);
  }
  // 攤位架 J（共用兩格，畫在正中央）
  const sx = bell.stall.reduce((sum, p) => sum + p[0], 0) / bell.stall.length;
  const sy = bell.stall.reduce((sum, p) => sum + p[1], 0) / bell.stall.length;
  if (bell.stall.some(([x, y]) => inRect(x, y))) {
    const pos = clearOfHud(project(f.view, worldX(w, sx), 0.85, worldZ(h, sy) - TILE * 0.25), f);
    const empty = b.stall.length === 0 && b.active;
    const full = b.stall.length >= b.cap;
    pen.capsule(
      pos.x,
      pos.y,
      58 * u,
      19 * u,
      empty ? MOOD.red : full ? '#e9ffe4' : CREAM,
      empty ? CREAM : full ? '#1f7a30' : INK,
    );
    pen.text(
      `攤位 ${b.stall.length}/${b.cap}`,
      pos.x,
      pos.y + 0.5 * u,
      10.5 * u,
      empty ? CREAM : full ? '#1f7a30' : INK,
    );
  }
  // 排隊／走進來的學生頭上小泡泡（只畫餐點圖示，精簡不擋人）
  const urgent = b.active && b.at - f.tick <= 10 * 20;
  for (const s of b.students) {
    if (f.tick < s.k1) continue;
    const qxy = bell.queue[s.slot] ?? bell.queue[0]!;
    if (!inRect(qxy[0], qxy[1])) continue;
    const head = project(f.view, worldX(w, qxy[0]), 1.08, worldZ(h, qxy[1]));
    const size = 24 * u;
    pen.capsule(head.x, head.y - 16 * u, size + 6 * u, size, CREAM, urgent ? MOOD.red : MOOD.green);
    pen.picture(s.r, head.x, head.y - 16 * u, 20 * u, 20 * u);
  }
}
