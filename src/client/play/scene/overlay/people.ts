import type { Box, Placed } from '../../model/bubbles.ts';
import { EMOTES } from '../../model/hud.ts';
import { seatColor } from '../../model/looks.ts';
import {
  boardTops,
  bodyBox,
  leaderOf,
  placeHeld,
  placeShouts,
  placeTags,
  SHOUT_H,
} from '../../model/tags.ts';
import { cellPixels, type Point, project, TOP, type View, worldX, worldZ } from '../../model/view.ts';
import { shell } from './bubble.ts';
import type { Head, OverlayFrame, Person } from './frame.ts';
import { CREAM, deep, FONT, INK, type Pen } from './pen.ts';

/** 跟著人走的東西：名牌、指回本人的線、手上拿的小圖、喊話 */

/** 廚房裡名牌最寬多少：約兩格，走近時才不會疊成一團 */
const KITCHEN_NAME = 88;

export class People {
  /** 誰正在喊哪一句、還剩幾秒 */
  private readonly bubbles = new Map<number, { id: number; left: number }>();
  /** 名牌、喊話、手持物上一格放哪裡：沒被擋到就不換位置 */
  private readonly spots = new Map<number, number>();
  private readonly shoutSpots = new Map<number, number>();
  private readonly heldSpots = new Map<number, number>();

  constructor(private readonly pen: Pen) {}

  emote(seat: number, id: number): void {
    this.bubbles.set(seat, { id, left: 2.6 });
    this.shoutSpots.delete(seat);
  }

  clear(): void {
    this.bubbles.clear();
    this.spots.clear();
    this.heldSpots.clear();
    this.shoutSpots.clear();
  }

  /** 一塊名牌。自己的是深底白字，別人是淺底，底下一條座位顏色。ring：拉了指線的，外框也用座位顏色 */
  tag(x: number, y: number, label: string, w: number, p: Person, me: boolean, u: number, ring = false): void {
    const { c } = this.pen;
    const h = 15 * u;
    c.globalAlpha = p.on ? 1 : 0.75;
    c.beginPath();
    c.roundRect(x - w / 2, y, w, h, 7 * u);
    c.fillStyle = me ? deep(seatColor(p.seat)) : 'rgba(255,253,247,.94)';
    c.fill();
    if (!me) {
      c.save();
      c.clip();
      c.fillStyle = seatColor(p.seat);
      c.fillRect(x - w / 2, y + h - 2.4 * u, w, 2.4 * u);
      c.restore();
    }
    if (ring) {
      c.beginPath();
      c.roundRect(x - w / 2, y, w, h, 7 * u);
      c.lineWidth = 1.8 * u;
      c.strokeStyle = me ? CREAM : seatColor(p.seat);
      c.stroke();
    }
    this.pen.text(label, x, y + 7 * u, 11 * u, me ? CREAM : INK);
    c.globalAlpha = 1;
  }

  /** 名牌指回本人的線：座位顏色，白邊，尾端一個點 */
  private leader({ from, to }: { from: Point; to: Point }, color: string, u: number): void {
    const { c } = this.pen;
    for (const [width, ink] of [
      [4 * u, CREAM],
      [2 * u, color],
    ] as const) {
      c.beginPath();
      c.moveTo(from.x, from.y);
      c.lineTo(to.x, to.y);
      c.lineWidth = width;
      c.strokeStyle = ink;
      c.stroke();
    }
    this.pen.dot(to, 3 * u, color, CREAM);
  }

  /** 廚房裡的名牌：平常在腳下，被泡泡或別人擋到就換到頭上或旁邊 */
  tags(f: OverlayFrame, busy: readonly Box[]): Box[] {
    const { u, view } = f;
    const mine = (p: Person) => Number(p.seat === f.me);
    const people = [...f.people].sort((a, b) => mine(b) - mine(a));
    const labels = people.map((p) =>
      p.on
        ? this.pen.short(p.name, 11 * u, KITCHEN_NAME * u)
        : `${this.pen.short(p.name, 11 * u, 50 * u)} 斷線`,
    );
    this.pen.c.font = `900 ${11 * u}px ${FONT}`;
    const boxes = placeTags(
      people.map((p, i) => ({ ...p, w: this.pen.c.measureText(labels[i]!).width + 10 * u })),
      {
        view,
        u,
        bottom: f.safe.bottom,
        size: f.size ?? 1,
        taken: busy,
        boards: boardTops(view, f.map),
      },
      this.spots,
    );
    const bodies = people.map((p) => bodyBox(view, p.x, p.z, f.size ?? 1));
    const leads = boxes.map((box, i) =>
      leaderOf(
        box,
        bodies[i]!,
        bodies.filter((_, k) => k !== i),
        u,
      ),
    );
    // 先畫全部的指線，名牌蓋在上面
    for (const [i, lead] of leads.entries()) if (lead) this.leader(lead, seatColor(people[i]!.seat), u);
    for (const [i, p] of people.entries()) {
      const box = boxes[i]!;
      this.tag(box.x + box.w / 2, box.y, labels[i]!, box.w, p, p.seat === f.me, u, leads[i] !== null);
    }
    return boxes;
  }

  /** 大廳和結算：站成一排，名牌在頭上 */
  names(v: View, people: readonly Person[], me: number, max: number, y: number): void {
    const u = Math.max(1, v.height / 375);
    for (const p of people) {
      const at = project(v, p.x, y, p.z);
      const label = this.pen.short(p.name, 11 * u, max - 10 * u);
      this.pen.c.font = `900 ${11 * u}px ${FONT}`;
      const w = this.pen.c.measureText(label).width + 10 * u;
      const x = Math.min(v.width - w / 2 - 2, Math.max(w / 2 + 2, at.x));
      this.tag(x, at.y - 16 * u, label, w, p, p.seat === me, u);
      if (!p.on) this.pen.text('斷線', x, at.y - 24 * u, 11 * u, INK, CREAM);
      const says = this.says(p);
      if (!says) continue;
      const wide = this.saysWidth(says, u);
      const left = Math.min(v.width - wide - 4, Math.max(4, at.x - wide / 2));
      // 名牌上面，斷線的字再上去
      const up = Math.max(4, at.y - (p.on ? 26 : 38) * u - SHOUT_H * u);
      const head = { x: at.x, y: at.y - (p.on ? 17 : 29) * u, chin: at.y };
      const box: Placed = { id: String(p.seat), side: 'above', x: left, y: up, w: wide, h: SHOUT_H * u };
      for (const words of [false, true]) this.shout(p, box, head, u, words);
    }
    this.hush();
  }

  private says(p: Person): string | null {
    const e = EMOTES[this.bubbles.get(p.seat)?.id ?? -1];
    return e ? `${e.icon} ${e.text}` : null;
  }
  private saysWidth(label: string, u: number): number {
    this.pen.c.font = `900 ${13 * u}px ${FONT}`;
    return this.pen.c.measureText(label).width + 22 * u;
  }

  /** 每個人手上拿的東西：頭上一顆圓的小圖，外圈是座位顏色（問題 31） */
  held(f: OverlayFrame, tags: readonly Box[], busy: readonly Box[]): Box[] {
    const { u, view, safe } = f;
    const holding = f.people.filter((p) => p.holds);
    const boxes = placeHeld(
      holding.map((p) => ({ ...p, w: 0 })),
      f.people.map((p) => ({ ...p, w: 0 })),
      { view, u, size: f.size ?? 1, bottom: safe.bottom, taken: [...busy, ...tags] },
      this.heldSpots,
    );
    const bodies = holding.map((p) => bodyBox(view, p.x, p.z, f.size ?? 1));
    for (const [i, p] of holding.entries()) {
      const b = boxes[i]!;
      const [x, y] = [b.x + b.w / 2, b.y + b.h / 2];
      // 被擠到離本人遠了，拉一條線指回去
      const lead = leaderOf(
        b,
        bodies[i]!,
        bodies.filter((_, k) => k !== i),
        u,
      );
      if (lead) this.leader(lead, seatColor(p.seat), u);
      const { c } = this.pen;
      c.beginPath();
      c.arc(x, y, b.w / 2, 0, Math.PI * 2);
      c.fillStyle = CREAM;
      c.fill();
      c.lineWidth = 2.2 * u;
      c.strokeStyle = seatColor(p.seat);
      c.stroke();
      this.pen.picture(p.holds!, x, y, b.w * 0.82, b.h * 0.82);
    }
    return boxes;
  }

  /** 廚房裡的喊話：讓開名牌、訂單、按鈕、別人和食材箱 */
  shouts(f: OverlayFrame, tags: readonly Box[], busy: () => readonly Box[]): void {
    const { u, view, safe, map } = f;
    const size = f.size ?? 1;
    const loud = f.people.filter((p) => this.says(p));
    if (loud.length > 0) {
      const cell = cellPixels(view);
      const crates = map.stations
        .filter((s) => s.kind === 'box')
        .map((s) => project(view, worldX(map.grid.w, s.x), TOP, worldZ(map.grid.h, s.y)))
        .map((p) => ({ x: p.x - cell * 0.4, y: p.y - cell * 0.5, w: cell * 0.8, h: cell * 0.8 }));
      const placed = placeShouts(
        loud.map((p) => ({ ...p, w: this.saysWidth(this.says(p)!, u) })),
        f.people.map((p) => ({ ...p, w: 0 })),
        {
          view,
          u,
          size,
          bottom: safe.bottom,
          left: safe.left,
          right: safe.right,
          taken: [...busy(), ...tags],
          crates,
        },
        this.shoutSpots,
      );
      const heads = loud.map((p) => {
        const top = project(view, p.x, 1.02 * size, p.z);
        const foot = project(view, p.x, 0, p.z);
        return { ...top, chin: top.y + (foot.y - top.y) * 0.62 };
      });
      // 先畫全部的尖角，再把泡泡蓋上去：擠在一起時，別人的尖角才不會劃過字
      for (const words of [false, true])
        for (const [i, p] of loud.entries()) this.shout(p, placed[i]!, heads[i]!, u, words);
    }
    this.hush();
  }

  /** 一句喊話：座位顏色的外框，尖角指著說話的人，最後淡掉。words 是第二遍：只畫泡泡本身和字 */
  private shout(p: Person, box: Placed, head: Head, u: number, words: boolean): void {
    const label = this.says(p);
    if (!label) return;
    this.pen.c.save();
    this.pen.c.globalAlpha = Math.min(1, this.bubbles.get(p.seat)!.left / 0.3);
    if (words) {
      const edge = 2.5 * u;
      this.pen.c.beginPath();
      this.pen.c.roundRect(box.x - edge, box.y - edge, box.w + edge * 2, box.h + edge * 2, box.h / 2 + edge);
      this.pen.c.clip();
    }
    shell(this.pen, box, box.side, head, seatColor(p.seat), CREAM, u);
    if (words) this.pen.text(label, box.x + box.w / 2, box.y + box.h / 2 + 0.5 * u, 13 * u, INK);
    this.pen.c.restore();
  }

  private hush(): void {
    for (const [seat, b] of this.bubbles) {
      b.left -= this.pen.step;
      if (b.left > 0) continue;
      this.bubbles.delete(seat);
      this.shoutSpots.delete(seat);
    }
  }
}
