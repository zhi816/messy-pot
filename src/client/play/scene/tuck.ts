/** 只看位置和三角形，GLB 零件和上好色的形狀都可以用 */
interface Mesh {
  p: Float32Array;
  i: Uint32Array;
}

const [TURNS, TILTS] = [72, 36];
/** 頭髮至少離帽子外側這麼遠 */
const GAP = 0.014;

const cellOf = (x: number, y: number, z: number, r: number): number => {
  const turn = Math.floor(((Math.atan2(x, z) / Math.PI + 1) / 2) * TURNS) % TURNS;
  const tilt = Math.min(
    TILTS - 1,
    Math.floor((Math.acos(Math.max(-1, Math.min(1, y / r))) / Math.PI) * TILTS),
  );
  return tilt * TURNS + turn;
};

/** 從頭的中心往每個方向看，帽子最外面有多遠；0 = 那個方向沒有帽子 */
function reach(hats: readonly Mesh[], center: number): Float32Array {
  const far = new Float32Array(TURNS * TILTS);
  for (const { p, i } of hats) {
    for (let t = 0; t < i.length; t += 3) {
      const [a, b, c] = [i[t]! * 3, i[t + 1]! * 3, i[t + 2]! * 3];
      // 三角形比格子大，中間也要取點才不會漏格
      for (let u = 0; u <= 4; u++) {
        for (let v = 0; v <= 4 - u; v++) {
          const w = 4 - u - v;
          const at = (k: number) => (p[a + k]! * u + p[b + k]! * v + p[c + k]! * w) / 4;
          const [x, y, z] = [at(0), at(1) - center, at(2)];
          const r = Math.hypot(x, y, z);
          const cell = cellOf(x, y, z, r);
          if (r > far[cell]!) far[cell] = r;
        }
      }
    }
  }
  // 頭頂的格子很窄，三角形取的點不一定每格都有：同一圈有帽子就補滿
  for (let row = 0; row < 3; row++) {
    const ring = far.subarray(row * TURNS, (row + 1) * TURNS);
    const found = ring.filter((r) => r > 0);
    if (found.length < TURNS / 4) continue;
    const least = Math.min(...found);
    for (let k = 0; k < TURNS; k++) if (ring[k] === 0) ring[k] = least;
  }
  return far;
}

/** 一個方向附近幾格的帽子：edge = 旁邊有沒蓋到的格子，也就是靠近帽簷 */
function around(far: Float32Array, cell: number): { least: number; edge: boolean } {
  const [tilt, turn] = [Math.floor(cell / TURNS), cell % TURNS];
  let least = Number.POSITIVE_INFINITY;
  let edge = false;
  for (let a = -1; a <= 2; a++) {
    for (let b = -1; b <= 1; b++) {
      const row = Math.max(0, Math.min(TILTS - 1, tilt + a));
      const r = far[row * TURNS + ((turn + b + TURNS) % TURNS)]!;
      if (r === 0) edge = true;
      else if (a < 2) least = Math.min(least, r);
    }
  }
  return { least, edge };
}

/**
 * 戴上帽子：超出帽子表面的頂點往頭的中心收，帽子外面的不動。
 * inside 標出完全在帽子底下的頂點。帽圈和帽頂之間有縫，廚房又是從上往下看，
 * 所以這些頂點要塗成帽子的顏色當內襯，不然會看到裡面深色的頭髮。
 */
export function tuck(
  points: Float32Array,
  hats: readonly Mesh[],
  center: number,
): { p: Float32Array; inside: Uint8Array } {
  const far = reach(hats, center);
  const p = points.slice();
  const inside = new Uint8Array(p.length / 3);
  for (let k = 0; k < p.length; k += 3) {
    const [x, y, z] = [p[k]!, p[k + 1]! - center, p[k + 2]!];
    const r = Math.hypot(x, y, z);
    if (r === 0) continue;
    const cell = cellOf(x, y, z, r);
    if (far[cell] === 0) continue;
    const { least, edge } = around(far, cell);
    if (!edge) inside[k / 3] = 1;
    if (r <= least - GAP) continue;
    const s = (least - GAP) / r;
    p[k] = x * s;
    p[k + 1] = y * s + center;
    p[k + 2] = z * s;
  }
  return { p, inside };
}
