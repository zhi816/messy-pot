import type { ScreenRect } from '../../../../shared/levels/types.ts';
import { besideTable } from '../../../../shared/sim/escort.ts';
import type { Box } from '../../model/bubbles.ts';
import { seatColor } from '../../model/looks.ts';
import type { PartySignView } from '../../model/party.ts';
import {
  type HostBadgeLayout,
  hostGroupsOf,
  layoutHostBadges,
  tableSeatInfos,
  tableWorldRect,
} from '../../model/seating.ts';
import { project } from '../../model/view.ts';
import type { OverlayFrame } from './frame.ts';
import { CREAM, deep, FONT, HEAT, INK, MOOD, type Pen } from './pen.ts';

/** 帶位關卡：可坐的桌子和提示、候位組的人數牌、大桌預告牌子 */

type PromptIcon = 'down' | 'ring' | 'cross';

export function drawSeatTables(
  pen: Pen,
  f: OverlayFrame,
  rect: ScreenRect,
): { prompts: { tid: number; box: Box }[]; boxes: Box[] } {
  const prompts: { tid: number; box: Box }[] = [];
  const boxes: Box[] = [];
  const [ox, oy, rw, rh] = rect;
  // 只有自己帶著客人走時才高亮，而且只高亮走近的桌子（問題 85）
  const mine = hostGroupsOf(f.entities, f.level, f.tick, f.map, f.chefs).find((g) => g.by === f.me);
  const chef = f.chefs?.find((p) => p.seat === f.me);
  const selected = mine?.spots && chef ? mine : null;
  const infos = tableSeatInfos(f.level, f.map, f.entities, selected?.sz ?? null);
  const { c, u } = { c: pen.c, u: f.u };
  const pulse = 0.5 + 0.5 * Math.sin(pen.t * 8);

  for (const info of infos) {
    const [tx, ty] = info.def.at;
    const [tw, th] = info.def.size;
    if (tx + tw - 1 < ox || tx > ox + rw - 1 || ty + th - 1 < oy || ty > oy + rh - 1) continue;
    const near = selected !== null && besideTable(f.map, chef!.x, chef!.y, info.tid);
    if (!near) info.highlight = null;
    // 辦桌客只能坐辦桌那張大桌
    else if (selected!.feast && info.tid !== f.level.feast?.table) info.highlight = 'dim';
    const wr = tableWorldRect(f.map, info.def);
    const corners = [
      project(f.view, wr.minX, 0.415, wr.minZ),
      project(f.view, wr.maxX, 0.415, wr.minZ),
      project(f.view, wr.maxX, 0.415, wr.maxZ),
      project(f.view, wr.minX, 0.415, wr.maxZ),
    ];
    const trace = () => {
      c.beginPath();
      c.moveTo(corners[0]!.x, corners[0]!.y);
      for (let i = 1; i < 4; i++) c.lineTo(corners[i]!.x, corners[i]!.y);
      c.closePath();
    };
    const midX = (corners[0]!.x + corners[2]!.x) / 2;
    const midY = (corners[0]!.y + corners[2]!.y) / 2;

    if (info.highlight === 'dim') {
      c.save();
      trace();
      c.fillStyle = 'rgba(34, 24, 16, 0.46)';
      c.fill();
      c.lineWidth = 2 * u;
      c.strokeStyle = 'rgba(34, 24, 16, 0.35)';
      c.stroke();
      c.restore();
    } else if (info.highlight === 'dirty') {
      c.save();
      trace();
      c.fillStyle = 'rgba(240, 140, 43, 0.24)';
      c.fill();
      c.lineWidth = 3.5 * u;
      c.strokeStyle = '#f08c2b';
      c.stroke();
      c.restore();
    } else if (info.highlight === 'fit') {
      c.save();
      trace();
      c.fillStyle = 'rgba(73, 178, 76, 0.22)';
      c.fill();
      c.lineWidth = 3.5 * u;
      c.strokeStyle = '#38a349';
      c.stroke();
      c.restore();
    } else if (info.highlight === 'exact') {
      c.save();
      trace();
      c.fillStyle = `rgba(116, 255, 110, ${0.26 + pulse * 0.14})`;
      c.fill();
      c.shadowColor = '#7eff6a';
      c.shadowBlur = (8 + pulse * 6) * u;
      c.lineWidth = 5 * u;
      c.strokeStyle = '#7eff6a';
      c.stroke();
      c.shadowBlur = 0;
      c.lineWidth = 2.5 * u;
      c.strokeStyle = '#1f7a30';
      c.stroke();
      c.restore();
    }

    // 走近才出現的提示：圖示加短字，不只靠顏色
    const prompt: readonly [PromptIcon, string] | null =
      info.highlight === 'exact'
        ? ['down', '帶到這裡・剛好']
        : info.highlight === 'fit'
          ? ['down', '帶到這裡']
          : info.highlight === 'dirty'
            ? ['ring', '先收碗盤']
            : info.highlight === 'dim' && info.status !== 'busy'
              ? ['cross', '坐不下']
              : null;
    if (!prompt) continue;
    const [tagColor, tagFill] =
      info.highlight === 'exact'
        ? ['#1f7a30', '#e9ffe4']
        : info.highlight === 'fit'
          ? ['#38a349', CREAM]
          : info.highlight === 'dirty'
            ? ['#c76810', '#fff1de']
            : ['#5c4b3c', '#d4cabd'];
    const [kind, label] = prompt;
    const size = 11 * u;
    pen.c.font = `900 ${size}px ${FONT}`;
    const icon = 13 * u;
    const bw = pen.c.measureText(label).width + icon + 14 * u;
    const bh = 22 * u;
    const by = Math.min(f.view.height - 56 * u, Math.max(f.safe.top + 12 * u, midY));
    c.save();
    c.globalAlpha = info.highlight === 'dim' ? 0.72 : 1;
    pen.capsule(midX, by, bw, bh, tagFill, tagColor);
    pen.text(label, midX + icon / 2, by + 0.5 * u, size, tagColor);
    const box = { x: midX - bw / 2, y: by - bh / 2, w: bw, h: bh };
    promptIcon(pen, kind, box.x + 7 * u + icon / 2 - 2 * u, by, 4 * u, tagColor);
    boxes.push(box);
    if (info.highlight === 'exact' || info.highlight === 'fit') {
      prompts.push({ tid: info.tid, box });
    }
    c.restore();
  }
  return { prompts, boxes };
}

function promptIcon(pen: Pen, kind: PromptIcon, x: number, y: number, r: number, color: string) {
  const { c } = pen;
  c.save();
  c.beginPath();
  if (kind === 'down') {
    c.moveTo(x - r, y - r * 0.7);
    c.lineTo(x + r, y - r * 0.7);
    c.lineTo(x, y + r * 0.9);
    c.closePath();
    c.fillStyle = color;
    c.fill();
  } else {
    if (kind === 'ring') c.arc(x, y, r * 0.85, 0, Math.PI * 2);
    else {
      c.moveTo(x - r * 0.8, y - r * 0.8);
      c.lineTo(x + r * 0.8, y + r * 0.8);
      c.moveTo(x + r * 0.8, y - r * 0.8);
      c.lineTo(x - r * 0.8, y + r * 0.8);
    }
    c.lineWidth = r * 0.5;
    c.strokeStyle = color;
    c.stroke();
  }
  c.restore();
}

export function drawHostBadges(pen: Pen, f: OverlayFrame, rect: ScreenRect): HostBadgeLayout[] {
  const [ox, oy, rw, rh] = rect;
  const groups = hostGroupsOf(f.entities, f.level, f.tick, f.map, f.chefs).filter((g) => {
    const [x, y] = [Math.round(g.x), Math.round(g.y)];
    return x >= ox && x <= ox + rw - 1 && y >= oy && y <= oy + rh - 1;
  });
  const { c, u } = { c: pen.c, u: f.u };
  const mine = groups.find((g) => g.by === f.me);
  const laid = layoutHostBadges(groups, f.view, f.map, u, f.safe, mine?.gid ?? null);
  for (const item of laid) {
    const { badgeBox: b, selected, scale, mood, left, sz } = item;
    const bx = b.x + b.w / 2;
    const by = b.y + b.h / 2;
    const bw = b.w;
    c.save();
    if (selected) {
      c.shadowColor = '#f4b63f';
      c.shadowBlur = 9 * u;
    }
    pen.capsule(bx, by, bw, b.h, selected ? '#fff6d8' : CREAM, selected ? MOOD.green : MOOD[mood]);
    c.shadowBlur = 0;
    // 小箭頭指向候位組客人（跟著走的組牌子就在頭上或腳下，不用箭頭）
    if (!item.following) {
      c.beginPath();
      c.moveTo(bx + bw / 2 - 1, by - 4 * u);
      c.lineTo(bx + bw / 2 + 6 * u, by);
      c.lineTo(bx + bw / 2 - 1, by + 4 * u);
      c.closePath();
      c.fillStyle = selected ? MOOD.green : MOOD[mood];
      c.fill();
    }
    const host = item.leader;
    if (host === undefined) {
      pen.patience(bx - bw * 0.26, by, 6.6 * u * scale, left, MOOD[mood]);
      pen.text(`${sz}人`, bx + bw * 0.16, by + 0.5 * u, 11 * u * scale, INK);
    } else {
      // 誰在帶哪一組：自己的可以點掉（✕），別人的寫名字、用他的顏色
      pen.patience(bx - bw * 0.34, by, 6.6 * u * scale, left, MOOD[mood]);
      const name = f.people.find((p) => p.seat === host)?.name ?? `${host + 1}P`;
      const label = host === f.me ? `${sz}人 ✕` : `${sz}人 ${pen.short(name, 10 * u, 24 * u)}`;
      const color = host === f.me ? INK : deep(seatColor(host));
      pen.text(label, bx + bw * 0.14, by + 0.5 * u, 10 * u * scale, color);
    }
    c.restore();
  }
  return laid;
}

/** 大桌預告牌子 */
export function drawPartySigns(pen: Pen, signs: readonly PartySignView[], u: number): void {
  for (const sign of signs) {
    const { box } = sign;
    pen.capsule(box.x + box.w / 2, box.y + box.h / 2, box.w, box.h, sign.clear ? HEAT : CREAM, INK);
    pen.text(sign.text, box.x + box.w / 2, box.y + box.h / 2 + 0.5 * u, sign.fontSize, INK);
  }
}
