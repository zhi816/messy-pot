import type { Json } from '../../../shared/entities.ts';
import type { LevelMap, Station } from '../../../shared/levels/types.ts';
import { cookTicks, heatState, workDone } from '../../../shared/sim/cooking.ts';
import type { CallWire, Process, StationWire } from '../../../shared/sim/types.ts';
import { callView, EMOTES, orderViews } from '../model/hud.ts';
import { seatColor } from '../model/looks.ts';
import { type Point, project, type View, worldX, worldZ } from '../model/view.ts';
import { badgeHeight, seatOf } from './kitchen.ts';

/**
 * 疊在 3D 上面的 2D 畫布：進度環、客人的泡泡、名牌、飄字。
 * 用畫布而不是幾十個 DOM 元素，手機上每個畫格重畫才夠快。
 * 狀態一律同時用形狀（勾、驚嘆號、火）和顏色表示，不只靠顏色。
 */

/** 顏色和字型都讀介面的變數（theme.css），換配色時畫布跟著換 */
let INK = '';
let CREAM = '';
let WATER = '';
let HEAT = '';
let FONT = '';
const MOOD = { green: '', yellow: '', red: '' };
function readTheme(): void {
  const css = getComputedStyle(document.documentElement);
  const pick = (name: string): string => css.getPropertyValue(name).trim();
  INK = pick('--ink');
  CREAM = pick('--enamel');
  WATER = pick('--mist-deep');
  HEAT = pick('--yolk');
  FONT = pick('--font');
  Object.assign(MOOD, { green: pick('--scallion'), yellow: pick('--soon'), red: pick('--tomato') });
}
/** 廚房裡名牌最寬多少：約兩格，走近時才不會疊成一團 */
const KITCHEN_NAME = 88;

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

/** 小圖：名字見 model/pictures.ts */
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
    readTheme();
    this.c = canvas.getContext('2d')!;
    // 字型晚一點才載好：量過的寬度要重算
    document.fonts?.addEventListener('loadingdone', () => this.shorts.clear());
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
    for (const o of orderViews(f.entities, f.tick)) {
      const s = o.table ? f.map.byId.get(o.table) : undefined;
      if (!s) continue;
      // 客人坐在桌子外側，泡泡要對準人，不能對準桌心
      const seat = seatOf(f.map, s);
      const at = project(f.view, worldX(w, s.x) + seat.x, 1.08 + seat.y, worldZ(h, s.y) + seat.z);
      this.order(at, o, f.view);
    }
    this.call(f, spot);
    this.names(f.view, f.people, f.me, KITCHEN_NAME);
    this.rise(f);
  }

  /** 大廳：只有名牌和表情。apart：兩個人站多開（公尺） */
  drawLineUp(view: View, people: readonly Person[], me: number, dt: number, apart: number): void {
    this.begin(view, dt);
    const gap = project(view, apart, 1.14, 0).x - project(view, 0, 1.14, 0).x;
    this.names(
      view,
      people,
      me,
      people.length > 1 ? gap - 8 : view.width / 2,
      people.length > 1 ? 0.86 : 1.08,
    );
  }

  /** 太長的名字後面變成「…」。每個畫格都會問，所以記住算過的 */
  private short(name: string, size: number, max: number): string {
    const key = `${size}|${Math.round(max)}|${name}`;
    const known = this.shorts.get(key);
    if (known !== undefined) return known;
    this.c.font = `900 ${size}px ${FONT}`;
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
    c.strokeStyle = 'rgba(255,253,247,.92)';
    c.stroke();
    if (part <= 0) return;
    c.beginPath();
    c.arc(at.x, at.y, r, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * Math.min(1, part));
    c.strokeStyle = color;
    c.lineWidth = 4;
    c.stroke();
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
    c.font = `900 ${size}px ${FONT}`;
    if (edge) {
      c.lineWidth = Math.max(3, size * 0.24);
      c.strokeStyle = edge;
      c.strokeText(s, x, y);
    }
    c.fillStyle = fill;
    c.fillText(s, x, y);
  }
  /** 小圖放進 w×h 的框裡，中心在 (x, y)，不變形 */
  private picture(key: string, x: number, y: number, w: number, h: number): void {
    const icon = this.icons.get(key);
    if (!icon?.complete || icon.naturalWidth === 0) return;
    const s = Math.min(w / icon.naturalWidth, h / icon.naturalHeight);
    const [iw, ih] = [icon.naturalWidth * s, icon.naturalHeight * s];
    this.c.drawImage(icon, x - iw / 2, y - ih / 2, iw, ih);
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
      if (wire.w) this.pie({ x: at.x, y: at.y - 14 }, 17, workDone(wire.w, tick) / wire.w.n, WATER);
      return;
    }
    if (wire.w) {
      const done = workDone(wire.w, tick) / wire.w.n;
      if (done > 0) this.pie(at, 13, done, s.kind === 'sink' ? WATER : MOOD.green);
      return;
    }
    if (!wire.cook || !s.item) return;
    const process = s.item as Process;
    const state = heatState(process, wire.cook, tick);
    if (state === 'cooking') {
      this.pie(at, 14, (tick - (wire.cook.k ?? tick)) / cookTicks(process), MOOD.yellow);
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
        c.fillStyle = HEAT;
        c.fill();
        c.strokeStyle = INK;
        c.lineWidth = 2.5;
        c.stroke();
        this.text('!', p.x, p.y + 3, 16, MOOD.red);
      }
    } else this.text('✕', at.x, at.y - 6, 18, MOOD.red, CREAM);
  }

  // ───────── 客人 ─────────
  private order(at: Point, o: ReturnType<typeof orderViews>[number], v: View): void {
    const size = 24;
    const items = o.asking ? 1 : o.dishes.length;
    const w = items * size + 12;
    // 靠邊的桌子泡泡往內推，不要超出畫面
    const x = Math.min(v.width - w / 2 - 4, Math.max(w / 2 + 4, at.x));
    const y = Math.max(40, at.y - 26);
    const tail = Math.max(8, at.y - (y + 17));
    this.capsule(x, y, w, 34, CREAM, MOOD[o.mood], tail, at.x);
    if (o.asking) {
      this.text('!', x, y - 2 + Math.sin(this.t * 6) * 1.5, 21, MOOD.red);
    } else {
      o.dishes.forEach((d, i) => {
        const cx = x - w / 2 + 6 + size * (i + 0.5);
        this.c.globalAlpha = d.done ? 0.35 : 1;
        this.picture(d.id, cx, y - 4, 26, 24);
        this.c.globalAlpha = 1;
        if (d.done) {
          this.dot({ x: cx, y: y - 4 }, 7, MOOD.green, CREAM);
          this.tickMark({ x: cx, y: y - 4 }, 3.5);
        }
      });
    }
    // 耐心條
    const { c } = this;
    c.fillStyle = 'rgba(69,49,31,.18)';
    c.beginPath();
    c.roundRect(x - w / 2 + 6, y + 9, w - 12, 5, 2.5);
    c.fill();
    c.fillStyle = MOOD[o.mood];
    c.beginPath();
    c.roundRect(x - w / 2 + 6, y + 9, Math.max(3, (w - 12) * o.left), 5, 2.5);
    c.fill();
    if (o.hurry) this.text('急', x + w / 2 - 1, y - 16, 12, CREAM, MOOD.red);
  }

  private call(f: OverlayFrame, spot: (s: Station, y?: number) => Point): void {
    const n = callView(f.entities, f.tick);
    const s = n && f.map.byId.get((f.entities.get('n') as unknown as CallWire).at);
    if (!n || !s) return;
    const at = spot(s, 1.1);
    const mine = n.seat === f.me || n.seat === null;
    const name = n.seat === null ? '誰都可以' : (f.people.find((p) => p.seat === n.seat)?.name ?? '');
    const label = `${mine && n.seat !== null ? '你' : name}來結帳 $${n.money}`;
    this.c.font = `900 13px ${FONT}`;
    const w = this.c.measureText(label).width + 20;
    const x = Math.min(f.view.width - w / 2 - 6, Math.max(w / 2 + 6, at.x));
    const y = Math.max(40, at.y - 24 + (mine ? Math.sin(this.t * 8) * 3 : 0));
    const color = n.seat === null ? INK : seatColor(n.seat);
    const tail = Math.max(6, at.y - (y + 13));
    this.capsule(x, y, w, 26, color, CREAM, tail, at.x);
    this.text(label, x, y + 1, 13, CREAM);
    this.c.fillStyle = CREAM;
    this.c.fillRect(x - w / 2 + 10, y + 9, (w - 20) * n.left, 2.5);
    if (n.seat === f.me) this.arrow(f, at);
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
      this.c.font = `900 ${size}px ${FONT}`;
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
      this.c.font = `900 14px ${FONT}`;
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
      this.text(x.text, at.x, at.y, 20 * pop, x.good ? HEAT : MOOD.red, x.good ? INK : CREAM);
      this.c.globalAlpha = 1;
    }
  }
}
