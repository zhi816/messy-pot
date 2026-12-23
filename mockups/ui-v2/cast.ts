import { MeshStandardMaterial } from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { type BufferAttribute, type InterleavedBufferAttribute, Matrix3, Mesh, Vector3 } from 'three';
import { type ChefModel, LIMBS, type Limb } from '../../src/client/play/scene/chef-model.ts';
import type { Chef } from '../../src/client/play/scene/chef.ts';
import { EMPTY, fuse, rgb, type Shape } from '../../src/client/play/scene/shape.ts';
import { geometryOf } from '../../src/client/play/scene/stage.ts';

/**
 * 樣張專用：把「小廚師重做」分支上的角色穿到遊戲現有的骨架上。
 * 兩代模型共用同一組關節，所以只換形狀，動作沿用 src 的 Chef。
 */
type Attr = BufferAttribute | InterleavedBufferAttribute;
interface Piece {
  group: Limb;
  cat: string;
  var: string;
  slot: string;
  slot2?: string;
  p: Float32Array;
  n: Float32Array;
  i: Uint32Array;
  ao: Float32Array;
  mix: Float32Array;
  pivot: [number, number, number];
}

export async function loadPieces(url: string): Promise<Piece[]> {
  const { scene } = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(url);
  const out: Piece[] = [];
  scene.traverse((o) => {
    const u = o.userData as Record<string, string>;
    if (!u?.group) return;
    const mesh = (o instanceof Mesh ? o : o.children.find((c) => c instanceof Mesh)) as Mesh | undefined;
    if (!mesh) return;
    if (mesh !== o) mesh.updateMatrix();
    const m = mesh.matrix;
    const turn = new Matrix3().getNormalMatrix(m);
    const g = mesh.geometry;
    const v = new Vector3();
    const vec = (a: Attr, f: (v: Vector3) => Vector3) => {
      const r = new Float32Array(a.count * 3);
      for (let i = 0; i < a.count; i++) f(v.fromBufferAttribute(a as BufferAttribute, i)).toArray(r, i * 3);
      return r;
    };
    const same = mesh === o;
    const pos = g.attributes.position as Attr;
    const c = g.attributes.color as Attr | undefined;
    out.push({
      group: u.group as Limb,
      cat: u.cat ?? '',
      var: u.var ?? '',
      slot: u.slot ?? '',
      slot2: u.slot2,
      p: vec(pos, (x) => (same ? x : x.applyMatrix4(m))),
      n: vec(g.attributes.normal as Attr, (x) => (same ? x : x.applyMatrix3(turn)).normalize()),
      i: Uint32Array.from(g.index!.array),
      ao: Float32Array.from({ length: pos.count }, (_, k) => (c ? c.getX(k) : 1)),
      mix: Float32Array.from({ length: pos.count }, (_, k) => (c ? c.getY(k) : 0)),
      pivot: [o.position.x, o.position.y, o.position.z],
    });
  });
  return out;
}

/** 第三代（festive）：一整套造型共用同一個名字 */
const DARK = [0.68, 0.51, 0.46];
export function newChef(pieces: Piece[], palettes: Record<string, Record<string, string>>, set: string): ChefModel {
  const pal = palettes[set]!;
  return build(pieces, (q) => q.cat === 'base' || q.var === set, (q) => {
    const [a, b] = [rgb(pal[q.slot] ?? '#ff00ff'), rgb(pal[q.slot2 ?? q.slot] ?? pal[q.slot] ?? '#ff00ff')];
    const c = new Float32Array(q.p.length);
    for (let k = 0; k < q.ao.length; k++) {
      for (let j = 0; j < 3; j++) {
        c[k * 3 + j] = (a[j]! + (b[j]! - a[j]!) * q.mix[k]!) * (DARK[j]! + (1 - DARK[j]!) * q.ao[k]!);
      }
    }
    return c;
  });
}

/** 第二代（art/chef-v2）：art/presets/cast.json 的八位 */
export interface CastV2 {
  id: string;
  name: string;
  hat: string;
  hair: string;
  eyes: string;
  mouth: string;
  outfit: string;
  acc: string[];
  brows?: boolean;
  colors: Record<string, string>;
}
const FIXED: Record<string, string> = {
  ink: '#3d2a24', white: '#ffffff', mouth: '#9b3f3c', tongue: '#f48b84', shoe: '#8a5a44', sclera: '#fffdf8',
  pupil: '#2a1913', lid: '#5e2f25', freckle: '#d9937a', leafDark: '#3f8f45', yolk: '#ffbf2e', cone: '#e0a25e',
  coneDark: '#b97a3f', paint1: '#5fa3c8', paint2: '#f3c15a', paint3: '#ef6a52', button: '#f3c15a', leaf: '#68b85a',
  outfit: '#fffaf1', pants: '#6d5249', hat: '#fffaf1', accent: '#ef5a45',
};
const mixHex = (a: string, b: string, t: number) => {
  const at = (h: string, s: number) => (Number.parseInt(h.slice(1), 16) >> s) & 255;
  return `#${[16, 8, 0].map((s) => Math.round(at(a, s) + (at(b, s) - at(a, s)) * t).toString(16).padStart(2, '0')).join('')}`;
};
export function v2Chef(pieces: Piece[], c: CastV2, bare = false): ChefModel {
  const skin = c.colors.skin ?? '#ffd9bf';
  const pal: Record<string, string> = {
    ...FIXED, ...c.colors, blush: mixHex(skin, '#ff9e8e', 0.18), blush2: mixHex(skin, '#ff9e8e', 0.34),
    blush3: mixHex(skin, '#ff9e8e', 0.5), blush4: mixHex(skin, '#ff9e8e', 0.64), blushCore: mixHex(skin, '#ff9e8e', 0.78),
  };
  const wears = (q: Piece) =>
    q.cat === 'base' || q.cat === 'blush' || (q.cat === 'brows' ? c.brows === true : false) ||
    (q.cat === 'acc' ? c.acc.includes(q.var) : false) || (q.cat === 'hat' && !bare && q.var === c.hat) ||
    (['hair', 'eyes', 'mouth', 'outfit'].includes(q.cat) && (c as unknown as Record<string, string>)[q.cat] === q.var);
  return build(pieces, wears, (q) => {
    const col = rgb(pal[q.slot] ?? '#ff00ff');
    return Float32Array.from({ length: q.p.length }, (_, k) => col[k % 3]!);
  });
}

function build(pieces: Piece[], wears: (q: Piece) => boolean, paint: (q: Piece) => Float32Array): ChefModel {
  const out = {} as ChefModel;
  for (const limb of LIMBS) {
    const parts = pieces.filter((q) => q.group === limb && wears(q));
    out[limb] = {
      shape: parts.length ? fuse(...parts.map((q): Shape => ({ p: q.p, n: q.n, i: q.i, c: paint(q) }))) : EMPTY,
      pivot: (parts[0] ?? pieces.find((q) => q.group === limb))?.pivot ?? [0, 0, 0],
    };
  }
  return out;
}

const matte = new MeshStandardMaterial({ vertexColors: true, roughness: 0.6, metalness: 0 });

/** 把造型換到 src 的 Chef 上（樣張才直接碰它的內部） */
export function dress(chef: Chef, model: ChefModel): void {
  const c = chef as unknown as {
    meshes: Record<Limb, Mesh>;
    joints: Record<Limb, { position: Vector3 }>;
    rest: Record<Limb, readonly [number, number, number]>;
    blinkIn: number;
    phase: number;
  };
  c.blinkIn = 1e9;
  for (const limb of LIMBS) {
    const { shape, pivot } = model[limb];
    const base = limb === 'eyes' ? model.head.pivot : ([0, 0, 0] as const);
    c.rest[limb] = [pivot[0] - base[0], pivot[1] - base[1], pivot[2] - base[2]];
    c.joints[limb].position.set(...c.rest[limb]);
    c.meshes[limb].geometry = geometryOf(shape);
    c.meshes[limb].material = matte;
  }
}
