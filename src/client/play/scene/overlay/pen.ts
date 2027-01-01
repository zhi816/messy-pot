import type { Point, View } from '../../model/view.ts';

/** 畫布的畫筆：主題的顏色和字型、目前時間、最基本的幾種畫法。其他檔案都拿它畫 */

/** 顏色和字型都讀介面的變數（theme.css），換配色時畫布跟著換 */
export let INK = '';
export let CREAM = '';
export let WATER = '';
export let HEAT = '';
export let PAPER = '';
export let DIM = '';
export let FONT = '';
export const MOOD = { green: '', yellow: '', red: '' };
function readTheme(): void {
  const css = getComputedStyle(document.documentElement);
  const pick = (name: string): string => css.getPropertyValue(name).trim();
  INK = pick('--ink');
  CREAM = pick('--enamel');
  WATER = pick('--mist-deep');
  HEAT = pick('--yolk');
  PAPER = pick('--pay');
  DIM = pick('--cream-edge');
  FONT = pick('--font');
  Object.assign(MOOD, { green: pick('--scallion'), yellow: pick('--soon'), red: pick('--tomato') });
}
/** 座位顏色加深，白字放在上面、或當字的顏色才看得清楚 */
export const deep = (hex: string): string => {
  const part = (at: number, dark: number) =>
    Math.round(Number.parseInt(hex.slice(at, at + 2), 16) * 0.78 + dark * 0.22);
  return `rgb(${part(1, 27)} ${part(3, 18)} ${part(5, 10)})`;
};

/** 小圖：名字見 model/pictures.ts */
export type Icons = ReadonlyMap<string, HTMLImageElement>;

export class Pen {
  readonly c: CanvasRenderingContext2D;
  private readonly shorts = new Map<string, string>();
  /** 開始畫到現在幾秒、這一格過了幾秒 */
  t = 0;
  step = 0;
  icons: Icons = new Map();

  constructor(private readonly canvas: HTMLCanvasElement) {
    readTheme();
    this.c = canvas.getContext('2d')!;
    // 字型晚一點才載好：量過的寬度要重算
    document.fonts?.addEventListener('loadingdone', () => this.shorts.clear());
  }

  /** 全部擦掉 */
  wipe(): void {
    this.c.setTransform(1, 0, 0, 1, 0, 0);
    this.c.clearRect(0, 0, this.canvas.width, this.canvas.height);
  }

  /** 太長的名字後面變成「…」。每個畫格都會問，所以記住算過的 */
  short(name: string, size: number, max: number): string {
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

  begin(v: View, dt: number): void {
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

  dot(at: Point, r: number, fill: string, edge = INK): void {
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
  pie(at: Point, r: number, part: number, color: string): void {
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

  capsule(x: number, y: number, w: number, h: number, fill: string, edge: string): void {
    const { c } = this;
    const r = Math.min(h / 2, 12);
    c.beginPath();
    c.roundRect(x - w / 2, y - h / 2, w, h, r);
    c.lineWidth = 3;
    c.strokeStyle = edge;
    c.stroke();
    c.fillStyle = fill;
    c.fill();
  }

  text(s: string, x: number, y: number, size: number, fill: string, edge?: string): void {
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
  picture(key: string, x: number, y: number, w: number, h: number): void {
    const icon = this.icons.get(key);
    if (!icon?.complete || icon.naturalWidth === 0) return;
    const s = Math.min(w / icon.naturalWidth, h / icon.naturalHeight);
    const [iw, ih] = [icon.naturalWidth * s, icon.naturalHeight * s];
    this.c.drawImage(icon, x - iw / 2, y - ih / 2, iw, ih);
  }

  tickMark(at: Point, size: number): void {
    const { c } = this;
    c.beginPath();
    c.moveTo(at.x - size, at.y);
    c.lineTo(at.x - size * 0.25, at.y + size * 0.7);
    c.lineTo(at.x + size, at.y - size * 0.7);
    c.strokeStyle = CREAM;
    c.lineWidth = 3.5;
    c.stroke();
  }

  /** 耐心圓餅：剩多少就剩多大一塊 */
  patience(x: number, y: number, r: number, left: number, color: string): void {
    const { c } = this;
    c.beginPath();
    c.arc(x, y, r, 0, Math.PI * 2);
    c.fillStyle = DIM;
    c.fill();
    c.strokeStyle = 'rgba(69,49,31,.35)';
    c.lineWidth = 1.5;
    c.stroke();
    if (left <= 0) return;
    c.beginPath();
    c.moveTo(x, y);
    // 從 12 點鐘方向順時針吃掉
    c.arc(x, y, r, -Math.PI / 2 + Math.PI * 2 * (1 - left), Math.PI * 1.5);
    c.closePath();
    c.fillStyle = color;
    c.fill();
  }
}
