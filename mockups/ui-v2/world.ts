import { ExtrudeGeometry, type Group, Mesh, MeshStandardMaterial, PerspectiveCamera, Shape as Outline, Vector3 } from 'three';
import type { Json } from '../../src/shared/entities.ts';
import { LEVELS } from '../../src/shared/levels/index.ts';
import { parseLevel } from '../../src/shared/levels/parse.ts';
import type { LevelDef, LevelMap, Station, VenueId } from '../../src/shared/levels/types.ts';
import { DEFAULT_LOOK } from '../../src/shared/look.ts';
import { type Motion, poseAt } from '../../src/shared/motion.ts';
import { recipeOf } from '../../src/shared/recipes.ts';
import type { ChefWire } from '../../src/shared/sim/types.ts';
import type { ChefPose } from '../../src/client/contract.ts';
import { type Insets, PITCH, project, TILE, TOP, type View, FOV } from '../../src/client/play/model/view.ts';
import { loadKit } from '../../src/client/play/scene/assets.ts';
import { Chef } from '../../src/client/play/scene/chef.ts';
import { guestShape } from '../../src/client/play/scene/chef-model.ts';
import { dishShape, foodShape } from '../../src/client/play/scene/food.ts';
import type { Kit, Palette } from '../../src/client/play/scene/kit.ts';
import { buildKitchen } from '../../src/client/play/scene/kitchen.ts';
import { PlayView } from '../../src/client/play/scene/play-view.ts';
import { box, disc, fuse, put, type Shape } from '../../src/client/play/scene/shape.ts';
import { Stage } from '../../src/client/play/scene/stage.ts';
import { type CastV2, dress, loadPieces, newChef, v2Chef } from './cast.ts';
import { shoot, type Shot, portrait } from './photo.ts';
import { KITCHENS, type KitchenLook } from './kitchen-colors.ts';

/** 樣張用的 3D：沿用遊戲的舞台、零件和角色動作，只在這裡換顏色、換角色、拍照 */
export interface World {
  stage: Stage;
  kit: Kit;
  /** 成品 */
  food(id: string, px?: number): string;
  /** 食材箱裡的樣子。和成品分開拿：「radish-cake」既是料也是菜 */
  raw(id: string): string;
  /** 小圖的寬高比，排食譜欄用 */
  ratio(url: string): number;
  tool(name: Tool, px?: number): string;
  chef(who: Who): Chef;
  face(who: Who, w: number, h: number, o?: Shot): string;
  hat(who: Who, px?: number): string;
  star(on: boolean, px?: number): string;
  coin(px?: number): string;
  scene(level: string, w: number, h: number): string;
}

export type Tool = '切' | '煮' | '炒' | '煎' | '炸' | '裝';
export type Who = 'mushroom' | 'egg' | 'icecream' | 'tomato' | 'sprout' | 'painter' | 'cook';

/**
 * 牆降到檯面後面，露出來的部分約 0.95 公尺；等矮牆模型好了就不用沉下去。
 * 瀏覽器工具列還在的小手機（高度不到 350）再矮一點，把位置讓給格子。
 */
export const WALL_SHOWN = innerHeight < 350 ? 0.62 : 0.95;
export const WALL_SINK = 1.55 - WALL_SHOWN;
/** 牆板在第一排格子後緣再往後多少：取景要算到牆的頂邊，不是格子的邊 */
export const WALL_BACK = 0.29;

export async function makeWorld(canvas: HTMLCanvasElement, look: KitchenLook): Promise<World> {
  const stage = new Stage(canvas);
  const kit = await loadKit();
  const paletteOf = kit.palette.bind(kit);
  const pieceOf = kit.piece.bind(kit);
  const swap = KITCHENS[look];
  kit.palette = (venue: VenueId): Palette => {
    const p = paletteOf(venue);
    return swap ? { ...p, bg: swap.bg ?? p.bg, light: swap.light ?? p.light, pal: { ...p.pal, ...swap.pal } } : p;
  };
  kit.piece = (name, venue, flip) => {
    const s = pieceOf(name, venue, flip);
    return name.startsWith('wall') ? put(s, { y: -WALL_SINK }) : s;
  };

  const [v2, v3, castJson, meta] = await Promise.all([
    loadPieces('./.cache/chef-v2.glb'),
    loadPieces('./.cache/chefs-new.glb'),
    fetch('./.cache/cast-v2.json').then((r) => r.json()),
    fetch('./.cache/chefs-new.json').then((r) => r.json()),
  ]);
  const cast = castJson.cast as CastV2[];
  const old = { tomato: '小番茄', sprout: '小芽', painter: '小畫家', cook: '主廚' } as const;
  const modelOf = (who: Who) =>
    who in old
      ? v2Chef(v2, cast.find((c) => c.name === old[who as keyof typeof old])!)
      : newChef(v3, meta.palettes, who);

  const kept = new Map<string, string>();
  const once = (key: string, make: () => string) => {
    const old = kept.get(key);
    if (old) return old;
    const url = make();
    kept.set(key, url);
    return url;
  };

  /** 工作站的模型扣掉櫃子，只留檯面上的廚具 */
  const machine = (item: string): Shape => {
    const station = { id: 's0', kind: 'stove', item, x: 0, y: 0, cell: 0 } as unknown as Station;
    const map = {
      grid: { w: 1, h: 1, walk: [0] },
      stations: [station],
      byCell: new Map([[0, station]]),
      byId: new Map([['s0', station]]),
    } as unknown as LevelMap;
    const level = { venue: 'alley-diner', index: 1 } as unknown as LevelDef;
    const all = buildKitchen(kit, level, map).still;
    const size = (s: Shape) => s.p.length / 3;
    const skip = size(kit.piece('floor', 'alley-diner')) + size(kit.piece('counter', 'alley-diner'));
    const wall = kit.piece(['wall', 'wall_window', 'wall', 'wall_shelf'][1]!, 'alley-diner');
    const tail = size(wall) + size(box(TILE + 0.16, 0.3, TILE + 0.16, 0.06, '#000000'));
    return slice(all, skip, size(all) - tail);
  };
  const toolShape = (t: Tool): Shape => {
    if (t === '切') {
      // 現有砧板上的刀太小、板子又和底色接近，縮到 30 像素看不出來：樣張先換木色板、放大刀
      const board = put(box(0.62, 0.07, 0.42, 0.035, '#c98a52'), { y: 0.035 });
      const knife = fuse(
        put(box(0.44, 0.035, 0.17, 0.016, '#e4ebee'), { x: 0.06, y: 0.1, z: 0 }),
        put(box(0.26, 0.055, 0.075, 0.025, '#4f7185'), { x: -0.28, y: 0.105, z: -0.045 }),
      );
      return fuse(board, put(knife, { ry: 0.55, x: 0.02, y: 0.01 }));
    }
    if (t === '煮') return above(kit.piece('stove_pot', 'alley-diner'), 0.53);
    return above(machine({ 炒: 'stirfry', 煎: 'grill', 炸: 'fry', 裝: 'pour' }[t]), 0.45);
  };

  const gold = new MeshStandardMaterial({ color: '#f6b93b', roughness: 0.34, metalness: 0.05 });
  const dull = new MeshStandardMaterial({ color: '#d8c6a8', roughness: 0.8, metalness: 0 });
  const starMesh = (on: boolean): Mesh => {
    const o = new Outline();
    for (let k = 0; k < 10; k++) {
      const r = k % 2 ? 0.27 : 0.5;
      const a = Math.PI / 2 + (k * Math.PI) / 5;
      if (k === 0) o.moveTo(Math.cos(a) * r, Math.sin(a) * r);
      else o.lineTo(Math.cos(a) * r, Math.sin(a) * r);
    }
    o.closePath();
    const g = new ExtrudeGeometry(o, { depth: 0.1, bevelEnabled: true, bevelSize: 0.1, bevelThickness: 0.12, bevelSegments: 8, steps: 1 });
    g.center();
    return new Mesh(g, on ? gold : dull);
  };
  const shotOf = (mesh: Mesh, px: number, tilt = 0.18): string => {
    const g = stage.group(mesh) as Group;
    const cam = new PerspectiveCamera(20, 1, 0.1, 40);
    cam.position.set(0, Math.sin(tilt) * 3.75, Math.cos(tilt) * 3.75);
    cam.lookAt(0, 0, 0);
    const url = shoot(stage, g, px, px, cam);
    g.removeFromParent();
    return url;
  };

  /** stage.photo 拍的圖四周有空白，窄的東西（麵條、蔥）會小到看不清：裁到剛好 */
  const ratios = new Map<string, number>();
  const trimmed = (shape: Shape, px: number): string => {
    stage.photo(shape, px);
    const c = document.createElement('canvas');
    [c.width, c.height] = [px, px];
    const g = c.getContext('2d', { willReadFrequently: true })!;
    g.drawImage(stage.canvas, 0, 0);
    const { data } = g.getImageData(0, 0, px, px);
    let [l, t, r, b] = [px, px, 0, 0];
    for (let y = 0; y < px; y++)
      for (let x = 0; x < px; x++)
        if (data[(y * px + x) * 4 + 3]! > 10) [l, t, r, b] = [Math.min(l, x), Math.min(t, y), Math.max(r, x), Math.max(b, y)];
    const cut = document.createElement('canvas');
    [cut.width, cut.height] = [r - l + 1, b - t + 1];
    cut.getContext('2d')!.drawImage(c, -l, -t);
    const url = cut.toDataURL('image/png');
    ratios.set(url, cut.width / cut.height);
    return url;
  };

  const world: World = {
    ratio: (url) => ratios.get(url) ?? 1,
    raw: (id) => once(`raw:${id}`, () => trimmed(foodShape(kit, id), 160)),
    stage,
    kit,
    food: (id, px = 200) =>
      once(`food:${id}:${px}`, () => {
        const r = recipeOf(id);
        return trimmed(dishShape(kit, r.container, r.parts), px);
      }),
    tool: (name, px = 120) => once(`tool:${name}`, () => trimmed(ground(toolShape(name)), px)),
    chef: (who) => {
      const c = new Chef(stage, kit, DEFAULT_LOOK);
      dress(c, modelOf(who));
      return c;
    },
    face: (who, w, h, o) =>
      once(`face:${who}:${w}:${h}:${JSON.stringify(o ?? {})}`, () => portrait(stage, world.chef(who), w, h, o)),
    hat: (who, px = 160) =>
      once(`hat:${who}`, () => {
        const only = (list: typeof v2) => list.filter((q) => q.cat === 'hat' || q.cat === 'hairtop');
        const m = who in old
          ? v2Chef(only(v2), cast.find((c) => c.name === old[who as keyof typeof old])!)
          : newChef(only(v3), meta.palettes, who);
        return trimmed(ground(m.head.shape), px);
      }),
    star: (on, px = 160) => once(`star:${on}:${px}`, () => shotOf(starMesh(on), px)),
    coin: (px = 96) =>
      once('coin', () => {
        const c = fuse(disc(0.42, 0.13, '#f3b73f', 0.04, 0.42, 36), put(disc(0.27, 0.03, '#ffd877', 0.012, 0.27, 30), { y: 0.125 }));
        const m = stage.mesh(put(c, { rx: 1.15, ry: -0.35 }), stage.toy, false);
        return shotOf(m, px, 0);
      }),
    scene: (id, w, h) => once(`scene:${id}:${w}`, () => diorama(stage, kit, id, w, h)),
  };
  return world;
}

/** 只留一段頂點 */
function slice(s: Shape, from: number, to: number): Shape {
  const i: number[] = [];
  for (let k = 0; k < s.i.length; k += 3) {
    const [a, b, c] = [s.i[k]!, s.i[k + 1]!, s.i[k + 2]!];
    if (Math.min(a, b, c) >= from && Math.max(a, b, c) < to) i.push(a - from, b - from, c - from);
  }
  return { p: s.p.slice(from * 3, to * 3), n: s.n.slice(from * 3, to * 3), c: s.c.slice(from * 3, to * 3), i: Uint32Array.from(i) };
}

/** 以相連的一塊為單位，只留整塊都在 y 以上的；沒用到的頂點一起丟掉，拍照才會對準 */
function above(s: Shape, y: number): Shape {
  const count = s.p.length / 3;
  const parent = Int32Array.from({ length: count }, (_, k) => k);
  const find = (k: number): number => {
    let r = k;
    while (parent[r] !== r) r = parent[r]!;
    while (parent[k] !== r) [parent[k], k] = [r, parent[k]!];
    return r;
  };
  const at = new Map<string, number>();
  for (let k = 0; k < count; k++) {
    const key = [0, 1, 2].map((j) => Math.round(s.p[k * 3 + j]! * 2000)).join();
    const same = at.get(key);
    if (same === undefined) at.set(key, k);
    else parent[find(k)] = find(same);
  }
  for (let k = 0; k < s.i.length; k += 3) {
    parent[find(s.i[k]!)] = find(s.i[k + 1]!);
    parent[find(s.i[k + 1]!)] = find(s.i[k + 2]!);
  }
  const low = new Float32Array(count).fill(99);
  for (let k = 0; k < count; k++) low[find(k)] = Math.min(low[find(k)]!, s.p[k * 3 + 1]!);
  const to = new Int32Array(count).fill(-1);
  const keep: number[] = [];
  for (let k = 0; k < count; k++) if (low[find(k)]! >= y) to[k] = keep.push(k) - 1;
  const pick = (a: Float32Array) => Float32Array.from(keep.flatMap((k) => [a[k * 3]!, a[k * 3 + 1]!, a[k * 3 + 2]!]));
  const i: number[] = [];
  for (let k = 0; k < s.i.length; k += 3) if (to[s.i[k]!]! >= 0) i.push(to[s.i[k]!]!, to[s.i[k + 1]!]!, to[s.i[k + 2]!]!);
  return { p: pick(s.p), n: pick(s.n), c: pick(s.c), i: Uint32Array.from(i) };
}

/** 移到原點正上方，拍照才會置中 */
const ground = (s: Shape): Shape => {
  const [lo, hi] = [[99, 99, 99], [-99, -99, -99]];
  for (let k = 0; k < s.p.length; k++) {
    lo[k % 3] = Math.min(lo[k % 3]!, s.p[k]!);
    hi[k % 3] = Math.max(hi[k % 3]!, s.p[k]!);
  }
  return put(s, { x: -(lo[0]! + hi[0]!) / 2, y: -lo[1]!, z: -(lo[2]! + hi[2]!) / 2 });
};

// ───────── 關卡縮圖（暫代） ─────────
type Prop = [name: string, x: number, z: number, y?: number, s?: number, ry?: number];
interface Diorama {
  venue: VenueId;
  /** 前面一排：櫃子、設備；d: 開頭是成品，f: 是食材，g: 是客人 */
  props: Prop[];
  eye?: [number, number, number];
  at?: [number, number, number];
}
const A = 'alley-diner' as const;
const B = 'breakfast-shop' as const;
const G = 'granny-buffet' as const;
const row = (names: string[], z = 0): Prop[] => names.map((n, k) => [n, (k - (names.length - 1) / 2) * TILE, z]);
const DIORAMAS: Record<string, Diorama> = {
  '1-1': { venue: A, props: [...row(['wall', 'wall_window', 'wall'], -0.1), ...row(['counter', 'stove_pot', 'counter']), ['d:tomato-soup', -0.3, 0.8, 0, 3.4], ['f:tomato', 0.72, 0.1, 0.52, 1.7], ['f:tomato', 0.82, 0.95, 0, 2.2]] },
  '1-2': { venue: A, props: [...row(['wall', 'wall_shelf', 'wall'], -0.1), ...row(['counter', 'counter', 'stove_pot']), ['awning', -1.13, 0.42, 0.5, 1], ['awning', -0.38, 0.42, 0.5, 1], ['awning', 0.38, 0.42, 0.5, 1], ['awning', 1.13, 0.42, 0.5, 1], ['d:plain-noodles', 0.15, 0.9, 0, 3.2]] },
  '1-3': { venue: A, props: [...row(['wall_window', 'wall', 'wall_window'], -0.6), ['t', -0.62, 0.1], ['t', 0.66, 0.1], ['g:5', -0.62, -0.34], ['g:9', 0.66, -0.34], ['d:tomato-soup', -0.62, 0.1, 0.4, 1.1], ['d:braised-pork-rice', 0.66, 0.1, 0.4, 1.1]] },
  '1-4': { venue: A, props: [...row(['wall', 'wall_shelf', 'wall_window'], -0.1), ...row(['stove_pot', 'board', 'counter']), ['f:pork', 0.02, 0.02, 0.56, 1.3], ['d:braised-pork-rice', -0.42, 0.85, 0, 2.9], ['f:greens', 0.66, 0.05, 0.52, 1.8], ['d:stir-fried-greens', 0.62, 0.85, 0, 2.4]] },
  '1-5': { venue: A, props: [...row(['wall', 'wall_window', 'wall'], -0.1), ...row(['step', 'step', 'step'], 0), ['counter', -0.75, 0, 0.3], ['stove_pot', 0, 0, 0.3], ['counter', 0.75, 0, 0.3], ['d:plain-noodles', -0.3, 0.95, 0, 3.2], ['f:greens', 0.75, 0.95, 0, 2.2]] },
  '1-6': { venue: A, props: [...row(['wall_window', 'wall', 'wall_window'], -0.75), ['t', -0.78, 0.0], ['t', 0.78, 0.0], ['t', 0, 0.45], ['g:3', -0.78, -0.42], ['g:14', 0.78, -0.42], ['g:20', 0, -0.32], ['d:beef-noodles', 0, 0.45, 0.4, 1.3], ['d:braised-pork-rice', -0.78, 0, 0.4, 1.1], ['d:stir-fried-greens', 0.78, 0, 0.4, 1.1]] },
  '2-1': { venue: B, props: [...row(['wall', 'wall_window', 'wall'], -0.1), ...row(['counter', 'counter', 'counter']), ['d:grilled-toast', -0.45, 0.66, 0, 2.1], ['d:radish-cake', 0.6, 0.6, 0, 2]] },
  '2-2': { venue: B, props: [...row(['wall', 'wall_window', 'wall'], -0.1), ...row(['pass_bell', 'pass', 'pass_bell']), ['g:4', -0.6, 0.66], ['g:11', 0.02, 0.74], ['g:17', 0.62, 0.66]] },
  '2-3': { venue: B, props: [...row(['wall', 'wall_shelf', 'wall'], -0.1), ...row(['counter', 'counter', 'counter']), ['d:egg-pancake', -0.45, 0.66, 0, 2.1], ['d:milk-tea', 0.6, 0.6, 0, 2]] },
};

function diorama(stage: Stage, kit: Kit, id: string, w: number, h: number): string {
  const d = DIORAMAS[id];
  if (!d) return '';
  const table = fuse(
    disc(0.17, 0.03, '#8e5f36', 0.012, 0.13),
    put(disc(0.05, 0.33, '#a9743f', 0.012), { y: 0.02 }),
    put(disc(0.34, 0.05, '#dba66b', 0.02, 0.34, 26), { y: 0.33 }),
    put(disc(0.3, 0.022, kit.palette(d.venue).pal.awning ?? '#ef6a52', 0.009, 0.29, 26), { y: 0.375 }),
  );
  const shapeOf = (n: string): Shape => {
    if (n === 't') return table;
    if (n.startsWith('d:')) {
      const r = recipeOf(n.slice(2));
      return dishShape(kit, r.container, r.parts);
    }
    if (n.startsWith('f:')) return foodShape(kit, n.slice(2));
    if (n.startsWith('g:')) return guestShape(kit, Number(n.slice(2)) * 977 + 13);
    // 縮圖的牆要看得到，補回沉下去的高度再縮矮
    if (n.startsWith('wall')) return put(kit.piece(n, d.venue), { y: WALL_SINK - 0.34 });
    return kit.piece(n, d.venue);
  };
  const shapes: Shape[] = [];
  for (let x = -3; x <= 3; x++)
    for (let z = -1; z <= 2; z++) shapes.push(put(kit.piece('floor', d.venue, (x + z) % 2 !== 0), { x: x * TILE, z: z * TILE }));
  const walls = d.props.filter(([n]) => n.startsWith('wall'));
  // 左右各多一片，寬一點的縮圖才不會看到牆的盡頭
  for (const side of [-1, 1]) if (walls.length) shapes.push(put(shapeOf('wall'), { x: side * 2 * TILE, z: walls[0]![2] }));
  if (d.props.some(([n]) => ['counter', 'pass', 'stove_pot'].includes(n)) && d.props.every(([n]) => n !== 'step'))
    for (const side of [-1, 1]) shapes.push(put(shapeOf('counter'), { x: side * 2 * TILE, z: 0 }));
  for (const [n, x, z, y = 0, s = 1, ry = 0] of d.props) shapes.push(put(shapeOf(n), { x, z, y, s, ry }));
  const g = stage.group(stage.mesh(fuse(...shapes))) as Group;
  const cam = new PerspectiveCamera(24, w / h, 0.1, 40);
  cam.position.set(...(d.eye ?? [0.35, 2.05, 4.1]));
  cam.lookAt(new Vector3(...(d.at ?? [0, 0.38, 0.12])));
  const url = shoot(stage, g, w, h, cam);
  g.removeFromParent();
  return url;
}

// ───────── 廚房背景 ─────────
/** 和 src 的 fitView 一樣的算法，只多了「牆要露出多高」，整面牆才不會被切掉 */
export function fitKitchen(width: number, height: number, pad: Insets, w: number, h: number, wall: number): View {
  const [hx, hz] = [(w * TILE) / 2, (h * TILE) / 2];
  const corners = [-hx, hx].flatMap((x): [number, number, number][] => [
    [x, 0, hz],
    [x, TOP, hz],
    [x, 0, -hz],
    [x, wall, -hz - WALL_BACK],
  ]);
  const focal = height / 2 / Math.tan((FOV * Math.PI) / 360);
  const free = { w: width - pad.left - pad.right, h: height - pad.top - pad.bottom };
  const at = (d: number): View => ({
    pitch: PITCH, width, height, focal, eye: { x: 0, y: d * Math.sin(PITCH), z: d * Math.cos(PITCH) }, shift: { x: 0, y: 0 },
  });
  const extent = (v: View) => {
    const pts = corners.map((c) => project(v, ...c));
    const [xs, ys] = [pts.map((p) => p.x), pts.map((p) => p.y)];
    return { l: Math.min(...xs), r: Math.max(...xs), t: Math.min(...ys), b: Math.max(...ys) };
  };
  let [near, far] = [Math.max(...corners.map((c) => Math.hypot(...c))) + 0.5, 200];
  for (let k = 0; k < 40; k++) {
    const mid = (near + far) / 2;
    const b = extent(at(mid));
    if (b.r - b.l <= free.w && b.b - b.t <= free.h) far = mid;
    else near = mid;
  }
  const view = at(far);
  const b = extent(view);
  view.shift = { x: pad.left + free.w / 2 - (b.l + b.r) / 2, y: pad.top + free.h / 2 - (b.t + b.b) / 2 };
  return view;
}

export interface Snapshot {
  tick: number;
  entities: Record<string, Json>;
}
export interface Seat {
  name: string;
  who: Who;
}
export interface KitchenShot {
  view: View;
  map: LevelMap;
  level: LevelDef;
  play: PlayView;
  poses: ChefPose[];
}

/** 把一個真實時刻擺進 3D 廚房，畫一張靜止畫面 */
export function drawKitchen(
  world: World,
  id: string,
  snap: Snapshot | null,
  seats: readonly Seat[],
  size: { w: number; h: number; pad: Insets },
): KitchenShot {
  const { stage, kit } = world;
  const level = LEVELS.find((l) => l.id === id)!;
  const map = parseLevel(level);
  const play = new PlayView(stage, kit, level, map);
  const entities = new Map(Object.entries(snap?.entities ?? {}));
  const tick = snap?.tick ?? 0;
  const poses = seats.flatMap((_, seat): ChefPose[] => {
    const c = entities.get(`c${seat}`) as unknown as ChefWire | undefined;
    if (!c) return [];
    const at = poseAt({ x: c.x, y: c.y, f: c.f, w: c.w ?? null } as Motion, tick);
    return [{ seat, ...at, x: at.x / 256, y: at.y / 256 }];
  });
  seats.forEach((s, i) => {
    play.dress(i, DEFAULT_LOOK);
    const chef = play.chef(i);
    if (chef) {
      const other = world.chef(s.who) as unknown as { meshes: Record<string, Mesh>; joints: Record<string, { position: Vector3 }>; rest: object };
      const mine = chef as unknown as typeof other & { blinkIn: number };
      mine.blinkIn = 1e9;
      mine.rest = other.rest;
      for (const limb of Object.keys(other.meshes)) {
        mine.meshes[limb]!.geometry = other.meshes[limb]!.geometry;
        mine.meshes[limb]!.material = other.meshes[limb]!.material;
        mine.joints[limb]!.position.copy(other.joints[limb]!.position);
      }
    }
  });
  // 往前推幾格，讓客人坐好、動作到位
  for (let k = 0; k < 50; k++) play.update({ dt: 1 / 30, tick, chefs: poses, entities, terrain: null, me: 0 });
  const view = fitKitchen(size.w, size.h, size.pad, map.grid.w, map.grid.h, WALL_SHOWN);
  stage.look(view, Math.hypot(map.grid.w, map.grid.h) * 0.42);
  stage.render();
  return { view, map, level, play, poses };
}
