import type { Part } from './kit.ts';

/**
 * 臉上的細線條：瞇眼、睏眼、眉毛、微笑、貓嘴。
 *
 * old-guests.glb 裡這五個零件的位置不對：art/blender/char.py 的 face_arc 投影到臉上時，
 * 把起點沿法線推了 0.2，兩眼就擠到臉中央、嘴巴跑到鼻子上。這裡用同一組參數重新算，
 * 蓋掉檔案裡的版本；模型修好重新匯出後，整個檔案可以刪掉。
 */

/** 頭是橢球，下半臉稍微鼓出來（char.py 的 HC、HR 與臉頰）；座標已換成 y 朝上、z 朝鏡頭 */
const HEAD = { y: 0.6, rx: 0.275, ry: 0.245, rz: 0.25 };

/** 臉的表面在 (x, y) 這一點有多凸 */
export function faceDepth(x: number, y: number): number {
  const up = y - HEAD.y;
  const cheek = Math.max(0, (-up - 0.05) / 0.2);
  const inside = 1 - (x / (HEAD.rx * (1 + 0.06 * cheek))) ** 2 - (up / HEAD.ry) ** 2;
  return HEAD.rz * (1 + 0.03 * cheek) * Math.sqrt(Math.max(0, inside));
}

function normalAt(x: number, y: number): [number, number, number] {
  const e = 0.002;
  const dx = (faceDepth(x + e, y) - faceDepth(x - e, y)) / (2 * e);
  const dy = (faceDepth(x, y + e) - faceDepth(x, y - e)) / (2 * e);
  const len = Math.hypot(dx, dy, 1);
  return [-dx / len, -dy / len, 1 / len];
}

/** 圓心、半徑、線的粗細，從幾度畫到幾度（0° 在右、90° 在上） */
interface Arc {
  x: number;
  y: number;
  R: number;
  r: number;
  from: number;
  to: number;
}

const pair = (arc: Arc): Arc[] => [arc, { ...arc, x: -arc.x }];

const LINES: Readonly<Record<string, readonly Arc[]>> = {
  eyes_sleepy: pair({ x: 0.105, y: 0.54, R: 0.03, r: 0.0075, from: 198, to: 342 }),
  eyes_happy: pair({ x: 0.105, y: 0.533, R: 0.032, r: 0.0085, from: 22, to: 158 }),
  mouth_smile: [{ x: 0, y: 0.482, R: 0.024, r: 0.0065, from: 207, to: 333 }],
  mouth_cat: pair({ x: 0.0125, y: 0.476, R: 0.0125, r: 0.0055, from: 180, to: 360 }),
  brows: pair({ x: 0.105, y: 0.625, R: 0.03, r: 0.006, from: 45, to: 135 }),
};

const AROUND = 8;
const ALONG = 14;

/** 一條貼在臉上、兩頭磨圓的管子 */
function tube(arc: Arc, pivot: Part['pivot'], p: number[], n: number[], idx: number[]): void {
  const base = p.length / 3;
  // 兩端各多幾圈收成半球
  const caps = [90, 60, 30];
  const rings = [
    ...caps.map((c) => ({ t: 0, cap: -c })),
    ...Array.from({ length: ALONG + 1 }, (_, k) => ({ t: k / ALONG, cap: 0 })),
    ...caps.map((_, k) => ({ t: 1, cap: caps[caps.length - 1 - k]! })),
  ];
  for (const { t, cap } of rings) {
    const a = ((arc.from + (arc.to - arc.from) * t) * Math.PI) / 180;
    const c = (cap * Math.PI) / 180;
    const [out, along] = [Math.cos(c), Math.sin(c)];
    const [cos, sin] = [Math.cos(a), Math.sin(a)];
    // 弧線在 (cos, sin) 方向往外、沿 (-sin, cos) 前進
    const x = arc.x + cos * arc.R - sin * along * arc.r;
    const y = arc.y + sin * arc.R + cos * along * arc.r;
    const face = normalAt(x, y);
    const z = faceDepth(x, y) + 0.004;
    for (let k = 0; k < AROUND; k++) {
      const b = (k / AROUND) * Math.PI * 2;
      const [side, lift] = [Math.cos(b) * out, Math.sin(b) * out];
      const dir = [
        cos * side + face[0] * lift - sin * along,
        sin * side + face[1] * lift + cos * along,
        face[2] * lift,
      ];
      const len = Math.hypot(dir[0]!, dir[1]!, dir[2]!) || 1;
      n.push(dir[0]! / len, dir[1]! / len, dir[2]! / len);
      const [w, h] = [side * arc.r, lift * arc.r * 0.6];
      const [px, py] = [x + cos * w, y + sin * w];
      // 往旁邊的那一點也要貼著臉，不然外側會陷進去
      const pz = z + (faceDepth(px, py) - faceDepth(x, y));
      p.push(px + face[0] * h - pivot[0], py + face[1] * h - pivot[1], pz + face[2] * h - pivot[2]);
    }
  }
  for (let j = 0; j < rings.length - 1; j++) {
    for (let k = 0; k < AROUND; k++) {
      const [a, b] = [base + j * AROUND + k, base + j * AROUND + ((k + 1) % AROUND)];
      idx.push(a, a + AROUND, b, b, a + AROUND, b + AROUND);
    }
  }
}

export function fixFace(part: Part): Part {
  const arcs = LINES[part.name];
  if (!arcs) return part;
  const p: number[] = [];
  const n: number[] = [];
  const i: number[] = [];
  for (const arc of arcs) tube(arc, part.pivot, p, n, i);
  return { ...part, p: new Float32Array(p), n: new Float32Array(n), i: new Uint32Array(i) };
}
