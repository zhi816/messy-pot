import type { Json } from '../../../shared/entities.ts';
import type { LevelMap, Station } from '../../../shared/levels/types.ts';
import { cookTicks, heatState, workDone } from '../../../shared/sim/cooking.ts';
import type { CallWire, Process, StationWire } from '../../../shared/sim/types.ts';
import { guestBubbles, layoutBubbles, type PlacedBubble, pieSweep } from '../model/bubbles.ts';
import { callView, EMOTES } from '../model/hud.ts';
import { seatColor } from '../model/looks.ts';
import { type Point, project, type View, worldX, worldZ } from '../model/view.ts';
import { badgeHeight } from './kitchen.ts';

/**
 * 疊在 3D 上面的 2D 畫布：進度環、客人的泡泡、名牌、飄字。
 * 用畫布而不是幾十個 DOM 元素，手機上每個畫格重畫才夠快。
 * 狀態一律同時用形狀（勾、驚嘆號、火）和顏色表示，不只靠顏色。
 */

const INK = '#5a3b2e';
const CREAM = '#fffaf1';
export const MOOD = { green: '#5bb35f', yellow: '#eda928', red: '#e4503c' } as const;
/** 廚房裡名牌最寬多少：約兩格，走近時才不會疊成一團 */
const KITCHEN_NAME = 88;
const FONT = '"PingFang TC","Noto Sans TC","Microsoft JhengHei",system-ui,sans-serif';

export interface Person {
  seat: number;
  name: string;
  x: number;
  z: number;
  on: boolean;
}
interface Float {
  text: string;
  good: boolean;
  x: number;
  y: number;
  z: number;
  age: number;
}

export interface OverlayFrame {
  dt: number;
  tick: number;
  view: View;
  map: LevelMap;
  entities: ReadonlyMap<string, Json>;
  people: readonly Person[];
  me: number;
}

/** 圖示：餐點 id 或料 → 去背小圖 */
export type Icons = ReadonlyMap<string, HTMLImageElement>;

export class Overlay {
  private readonly c: CanvasRenderingContext2D;
  private floats: Float[] = [];
  private readonly bubbles = new Map<number, { id: number; left: number }>();
  private readonly shorts = new Map<string, string>();
  private t = 0;
  private step = 0;
  icons: Icons = new Map();

  constructor(private readonly canvas: HTMLCanvasElement) {
    this.c = canvas.getContext('2d')!;
  }

  float(text: string, good: boolean, x: number, y: number, z: number): void {
    // 同一個地方連續發生時往上錯開，不要疊在一起
    const crowd = this.floats.filter((f) => f.age < 0.5 && f.x === x && f.z === z).length;
    this.floats.push({ text, good, x, y: y + crowd * 0.2, z, age: 0 });
  }
  emote(seat: number, id: number): void {
    this.bubbles.set(seat, { id, left: 2.4 });
  }
  clear(): void {
    this.floats = [];
    this.bubbles.clear();
    this.c.setTransform(1, 0, 0, 1, 0, 0);
    this.c.clearRect(0, 0, this.canvas.width, this.canvas.height);
  }

  draw(f: OverlayFrame): void {
    this.begin(f.view, f.dt);
    const { w, h } = f.map.grid;
    const spot = (s: Station, y = badgeHeight(s)) => project(f.view, worldX(w, s.x), y, worldZ(h, s.y));

    for (const s of f.map.stations) {
      const wire = f.entities.get(s.id) as StationWire | undefined;
      if (wire) this.station(s, wire, f.tick, spot(s));
    }
    const guests = layoutBubbles(
      guestBubbles(
        f.view,
        f.map,
        f.entities,
        f.tick,
        (seat) => f.people.find((p) => p.seat === seat)?.name ?? '',
      ),
      f.view,
    );
    for (const bubble of guests) this.guest(bubble);
    this.callArrow(f, spot);
    this.names(f.view, f.people, f.me, KITCHEN_NAME);
    this.rise(f);
  }

  /** 大廳：只有名牌和表情。apart：兩個人站多開（公尺） */
  drawLineUp(view: View, people: readonly Person[], me: number, dt: number, apart: number): void {
    this.begin(view, dt);
    const gap = project(view, apart, 1.14, 0).x - project(view, 0, 1.14, 0).x;
    this.names(view, people, me, people.length > 1 ? gap - 8 : view.width / 2, people.length > 1 ? 0.86 : 1.08);
  }

  /** 太長的名字後面變成「…」。每個畫格都會問，所以記住算過的 */
  private short(name: string, size: number, max: number): string {
    const key = `${size}|${Math.round(max)}|${name}`;
    const known = this.shorts.get(key);
    if (known !== undefined) return known;
    this.c.font = `800 ${size}px ${FONT}`;
    const chars = [...name];
    let n = chars.length;
    const text = () => (n < chars.length ? `${chars.slice(0, n).join('')}…` : name);
    while (n > 1 && this.c.measureText(text()).width > max) n--;
    if (this.shorts.size > 60) this.shorts.clear();
    this.shorts.set(key, text());
    return text();
  }

  private begin(v: View, dt: number): void {
    this.t += dt;
    this.step = dt;
    const dpr = Math.min(2.5, window.devicePixelRatio || 1);
    const [w, h] = [Math.round(v.width * dpr), Math.round(v.height * dpr)];
    if (this.canvas.width !== w || this.canvas.height !== h) {
      this.canvas.width = w;
      this.canvas.height = h;
    }
    this.c.setTransform(dpr, 0, 0, dpr, 0, 0);
    this.c.clearRect(0, 0, v.width, v.height);
    this.c.lineCap = this.c.lineJoin = 'round';
    this.c.textAlign = 'center';
    this.c.textBaseline = 'middle';
  }

  // ───────── 小零件 ─────────
  private dot(at: Point, r: number, fill: string, edge = INK): void {
    const { c } = this;
    c.beginPath();
    c.arc(at.x, at.y, r, 0, Math.PI * 2);
    c.fillStyle = fill;
    c.fill();
    c.lineWidth = 2;
    c.strokeStyle = edge;
    c.stroke();
  }
  /** 從 12 點鐘方向順時針填滿的圓環 */
  private pie(at: Point, r: number, part: number, color: string): void {
    const { c } = this;
    c.beginPath();
    c.arc(at.x, at.y, r, 0, Math.PI * 2);
    c.lineWidth = 5;
    c.strokeStyle = 'rgba(255,250,241,.92)';
    c.stroke();
    if (part <= 0) return;
    c.beginPath();
    c.arc(at.x, at.y, r, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * Math.min(1, part));
    c.strokeStyle = color;
    c.lineWidth = 4;
    c.stroke();
  }
  /** 耐心圓餅：從 12 點鐘順時針畫出剩下的那一塊，顏色跟綠黃紅一起變 */
  private patiencePie(at: Point, r: number, left: number, color: string): void {
    const { c } = this;
    const sweep = pieSweep(left);
    c.beginPath();
    c.arc(at.x, at.y, r, 0, Math.PI * 2);
    c.fillStyle = 'rgba(90,59,46,.14)';
    c.fill();
    if (sweep > 0) {
      c.beginPath();
      c.moveTo(at.x, at.y);
      c.arc(at.x, at.y, r - 1.2, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * sweep);
      c.closePath();
      c.fillStyle = color;
      c.fill();
    }
    c.beginPath();
    c.arc(at.x, at.y, r, 0, Math.PI * 2);
    c.lineWidth = 1.8;
    c.strokeStyle = INK;
    c.stroke();
    c.beginPath();
    c.arc(at.x, at.y, r * 0.34, 0, Math.PI * 2);
    c.fillStyle = CREAM;
    c.fill();
  }
  private capsule(
    x: number,
    y: number,
    w: number,
    h: number,
    fill: string,
    edge: string,
    tail?: number,
    tipX = x,
  ): void {
    const { c } = this;
    const r = Math.min(h / 2, 12);
    c.beginPath();
    c.roundRect(x - w / 2, y - h / 2, w, h, r);
    if (tail) {
      const tx = Math.min(x + w / 2 - 8, Math.max(x - w / 2 + 8, tipX));
      c.moveTo(tx - 5, y + h / 2 - 1);
      c.lineTo(tipX, y + h / 2 + tail);
      c.lineTo(tx + 5, y + h / 2 - 1);
    }
    c.lineWidth = 3;
    c.strokeStyle = edge;
    c.stroke();
    c.fillStyle = fill;
    c.fill();
  }
  private text(s: string, x: number, y: number, size: number, fill: string, edge?: string): void {
    const { c } = this;
    c.font = `800 ${size}px ${FONT}`;
    if (edge) {
      c.lineWidth = Math.max(3, size * 0.24);
      c.strokeStyle = edge;
      c.strokeText(s, x, y);
    }
    c.fillStyle = fill;
    c.fillText(s, x, y);
  }
  private tickMark(at: Point, size: number): void {
    const { c } = this;
    c.beginPath();
    c.moveTo(at.x - size, at.y);
    c.lineTo(at.x - size * 0.25, at.y + size * 0.7);
    c.lineTo(at.x + size, at.y - size * 0.7);
    c.strokeStyle = CREAM;
    c.lineWidth = 3.5;
    c.stroke();
  }

  // ───────── 工作站 ─────────
  private station(s: Station, wire: StationWire, tick: number, at: Point): void {
    if (wire.fire) {
      const pulse = 1 + Math.sin(this.t * 10) * 0.12;
      this.dot({ x: at.x, y: at.y - 14 }, 12 * pulse, MOOD.red);
      this.text('!', at.x, at.y - 13, 17, CREAM);
      if (wire.w) this.pie({ x: at.x, y: at.y - 14 }, 17, workDone(wire.w, tick) / wire.w.n, '#4aa3df');
      return;
    }
    if (wire.w) {
      const done = workDone(wire.w, tick) / wire.w.n;
      if (done > 0) this.pie(at, 13, done, s.kind === 'sink' ? '#4aa3df' : MOOD.green);
      return;
    }
    if (!wire.cook || !s.item) return;
    const process = s.item as Process;
    const state = heatState(process, wire.cook, tick);
    if (state === 'cooking') {
      this.pie(at, 14, (tick - (wire.cook.k ?? tick)) / cookTicks(process), '#f29a2e');
    } else if (state === 'done') {
      this.dot({ x: at.x + 12, y: at.y - 8 }, 9, MOOD.green, CREAM);
      this.tickMark({ x: at.x + 12, y: at.y - 8 }, 4.5);
      if (wire.cook.s > 1) this.text(`×${wire.cook.s}`, at.x - 12, at.y - 8, 13, CREAM, INK);
    } else if (state === 'warn') {
      if (Math.sin(this.t * 14) > -0.35) {
        const p = { x: at.x, y: at.y - 10 };
        const { c } = this;
        c.beginPath();
        c.moveTo(p.x, p.y - 13);
        c.lineTo(p.x + 14, p.y + 11);
        c.lineTo(p.x - 14, p.y + 11);
        c.closePath();
        c.fillStyle = '#ffd34d';
        c.fill();
        c.strokeStyle = INK;
        c.lineWidth = 2.5;
        c.stroke();
        this.text('!', p.x, p.y + 3, 16, MOOD.red);
      }
    } else this.text('✕', at.x, at.y - 6, 18, MOOD.red, CREAM);
  }

  // ───────── 客人 ─────────
  private guest(b: PlacedBubble): void {
    const edge = MOOD[b.mood];
    this.capsule(b.x, b.y, b.w, b.h, CREAM, edge, b.tail, b.head.x);
    if (b.kind === 'ask') {
      this.text('!', b.x - 10, b.y - 1 + Math.sin(this.t * 6) * 1.2, 22, MOOD.red);
      this.patiencePie({ x: b.x + 12, y: b.y }, 9, b.left, edge);
    } else if (b.kind === 'order' && b.order) {
      const dishes = b.order.dishes;
      const pieR = 9;
      const left = b.x - b.w / 2 + 8;
      dishes.forEach((d, i) => {
        const cx = left + 12 + i * 24;
        const icon = this.icons.get(d.id);
        this.c.globalAlpha = d.done ? 0.38 : 1;
        if (icon?.complete && icon.naturalWidth > 0) this.c.drawImage(icon, cx - 12, b.y - 13, 24, 24);
        this.c.globalAlpha = 1;
        if (d.done) {
          this.dot({ x: cx + 7, y: b.y - 8 }, 6.5, MOOD.green, CREAM);
          this.tickMark({ x: cx + 7, y: b.y - 8 }, 3.2);
        }
      });
      this.patiencePie({ x: b.x + b.w / 2 - 14, y: b.y }, pieR, b.left, edge);
    } else if (b.kind === 'plates') {
      this.plateIcon({ x: b.x - 8, y: b.y + 1 });
      this.text(b.plates > 1 ? `×${b.plates}` : '收', b.x + 12, b.y + 1, 13, INK);
    } else if (b.kind === 'call') {
      const label = this.short(b.callName ?? '', 13, b.w - 28);
      this.text(label, b.x - 6, b.y, 13, INK);
      this.patiencePie({ x: b.x + b.w / 2 - 13, y: b.y }, 8.5, b.callLeft ?? b.left, edge);
    }
    if (b.hurry) this.badge('急', b.x + b.w / 2 - 2, b.y - b.h / 2 + 2, MOOD.red);
    else if (b.named && b.kind !== 'call') this.badge('指名', b.x + b.w / 2 - 2, b.y - b.h / 2 + 2, '#8b6fc4');
  }

  private badge(text: string, x: number, y: number, fill: string): void {
    const { c } = this;
    c.font = `800 11px ${FONT}`;
    const w = c.measureText(text).width + 10;
    c.beginPath();
    c.roundRect(x - w / 2, y - 8, w, 16, 8);
    c.fillStyle = fill;
    c.fill();
    this.text(text, x, y + 0.5, 11, CREAM);
  }

  private plateIcon(at: Point): void {
    const { c } = this;
    c.beginPath();
    c.ellipse(at.x, at.y + 2, 11, 5.5, 0, 0, Math.PI * 2);
    c.fillStyle = '#f3e2c4';
    c.fill();
    c.lineWidth = 1.8;
    c.strokeStyle = INK;
    c.stroke();
    c.beginPath();
    c.ellipse(at.x, at.y, 7.5, 3.4, 0, 0, Math.PI * 2);
    c.stroke();
  }

  private callArrow(f: OverlayFrame, spot: (s: Station, y?: number) => Point): void {
    const n = callView(f.entities, f.tick);
    const s = n && f.map.byId.get((f.entities.get('n') as unknown as CallWire).at);
    if (!n || !s || n.seat !== f.me) return;
    this.arrow(f, spot(s, 1.1));
  }

  /** 從自己指向叫你的客人 */
  private arrow(f: OverlayFrame, to: Point): void {
    const me = f.people.find((p) => p.seat === f.me);
    if (!me) return;
    const from = project(f.view, me.x, 0.4, me.z);
    const [dx, dy] = [to.x - from.x, to.y - from.y];
    const len = Math.hypot(dx, dy);
    if (len < 70) return;
    const { c } = this;
    const a = Math.atan2(dy, dx);
    for (let i = 0; i < 3; i++) {
      const d = 40 + i * 13 + ((this.t * 26) % 13);
      c.save();
      c.translate(from.x + Math.cos(a) * d, from.y + Math.sin(a) * d);
      c.rotate(a);
      c.beginPath();
      c.moveTo(-4, -7);
      c.lineTo(5, 0);
      c.lineTo(-4, 7);
      c.lineWidth = 7;
      c.strokeStyle = CREAM;
      c.stroke();
      c.lineWidth = 4;
      c.strokeStyle = seatColor(f.me);
      c.stroke();
      c.restore();
    }
  }

  // ───────── 人 ─────────
  private names(v: View, people: readonly Person[], me: number, max: number, y = 1.02): void {
    // 自己的名牌先占位置；和已經畫的疊到就往上移，不蓋住彼此
    const taken: { x: number; y: number; half: number }[] = [];
    for (const p of [...people].sort((a, b) => Number(b.seat === me) - Number(a.seat === me))) {
      const at = project(v, p.x, y, p.z);
      const size = p.seat === me ? 13 : 12;
      // 斷線是另一行小字，名字才不會更擠
      const label = this.short(p.name, size, max);
      this.c.font = `800 ${size}px ${FONT}`;
      const half = this.c.measureText(label).width / 2 + 4;
      const nameX = Math.min(v.width - half, Math.max(half, at.x));
      const tall = p.on ? 14 : 27;
      const hit = () =>
        taken.find((t) => Math.abs(t.x - nameX) < t.half + half - 4 && t.y > at.y - tall && t.y < at.y + 14);
      for (let t = hit(), n = 0; t && n < 4; t = hit(), n++) at.y = t.y - 14;
      taken.push({ x: nameX, y: at.y, half });
      if (!p.on) taken.push({ x: nameX, y: at.y - 13, half: 14 });
      this.c.globalAlpha = p.on ? 1 : 0.65;
      this.text(label, nameX, at.y - 8, size, seatColor(p.seat), CREAM);
      if (!p.on) this.text('斷線', nameX, at.y - 22, 11, INK, CREAM);
      this.c.globalAlpha = 1;
      const b = this.bubbles.get(p.seat);
      const e = b && EMOTES[b.id];
      if (!b || !e) continue;
      const label2 = `${e.icon} ${e.text}`;
      this.c.font = `800 14px ${FONT}`;
      const w = this.c.measureText(label2).width + 22;
      const x = Math.min(v.width - w / 2 - 6, Math.max(w / 2 + 6, at.x));
      const top = Math.max(40, at.y - 34);
      const tail = Math.max(6, at.y - (top + 14));
      this.capsule(x, top, w, 28, CREAM, seatColor(p.seat), tail, at.x);
      this.text(label2, x, top + 1, 14, INK);
    }
    for (const [seat, b] of this.bubbles) {
      b.left -= this.step;
      if (b.left <= 0) this.bubbles.delete(seat);
    }
  }

  private rise(f: OverlayFrame): void {
    this.floats = this.floats.filter((x) => x.age < 1.5);
    for (const x of this.floats) {
      x.age += f.dt;
      const at = project(f.view, x.x, x.y + x.age * 0.35, x.z);
      this.c.globalAlpha = Math.min(1, (1.5 - x.age) * 2.5);
      const pop = x.age < 0.15 ? 0.7 + x.age * 3 : 1.15 - Math.min(0.15, x.age - 0.15);
      this.text(x.text, at.x, at.y, 20 * pop, x.good ? '#f7b52c' : MOOD.red, x.good ? INK : CREAM);
      this.c.globalAlpha = 1;
    }
  }
}
