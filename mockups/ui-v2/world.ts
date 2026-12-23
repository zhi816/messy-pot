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
import { fitView, type Insets, TILE, type View } from '../../src/client/play/model/view.ts';
import { loadKit } from '../../src/client/play/scene/assets.ts';
import { Chef } from '../../src/client/play/scene/chef.ts';
import { guestShape } from '../../src/client/play/scene/chef-model.ts';
import { dishShape, foodShape } from '../../src/client/play/scene/food.ts';
import type { Kit, Palette } from '../../src/client/play/scene/kit.ts';
import { toolShape } from '../../src/client/play/scene/kitchen.ts';
import { PlayView } from '../../src/client/play/scene/play-view.ts';
import { box, disc, fuse, put, type Shape } from '../../src/client/play/scene/shape.ts';
import { Stage } from '../../src/client/play/scene/stage.ts';
import { dress, loadPieces, newChef } from './cast.ts';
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
export type Who = 'mushroom' | 'egg' | 'icecream' | 'chili';

export async function makeWorld(canvas: HTMLCanvasElement, look: KitchenLook): Promise<World> {
  const stage = new Stage(canvas);
  const kit = await loadKit();
  const paletteOf = kit.palette.bind(kit);
  const swap = KITCHENS[look];
  kit.palette = (venue: VenueId): Palette => {
    const p = paletteOf(venue);
    return swap ? { ...p, bg: swap.bg ?? p.bg, light: swap.light ?? p.light, pal: { ...p.pal, ...swap.pal } } : p;
  };

  const [pieces, meta] = await Promise.all([
    loadPieces('./.cache/chefs.glb'),
    fetch('./.cache/chefs.json').then((r) => r.json()),
  ]);
  const modelOf = (who: Who) => newChef(pieces, meta.palettes, who);

  const kept = new Map<string, string>();
  const once = (key: string, make: () => string) => {
    const old = kept.get(key);
    if (old) return old;
    const url = make();
    kept.set(key, url);
    return url;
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

  const ratios = new Map<string, number>();
  const trimmed = (shape: Shape, px: number): string => {
    const { url, ratio } = stage.photo({ shape }, px);
    ratios.set(url, ratio);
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
    tool: (name, px = 120) => once(`tool:${name}`, () => trimmed(toolShape(kit, name), px)),
    chef: (who) => {
      const c = new Chef(stage, kit, DEFAULT_LOOK);
      dress(c, modelOf(who));
      return c;
    },
    face: (who, w, h, o) =>
      once(`face:${who}:${w}:${h}:${JSON.stringify(o ?? {})}`, () => portrait(stage, world.chef(who), w, h, o)),
    hat: (who, px = 160) =>
      once(`hat:${who}`, () => {
        const m = newChef(pieces.filter((q) => q.cat === 'hat'), meta.palettes, who);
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
    if (n.startsWith('wall')) return put(kit.piece(n, d.venue), { y: -0.34 });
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
  const view = fitView(size.w, size.h, size.pad, map.grid.w, map.grid.h);
  play.fit(size.h);
  stage.look(view, Math.hypot(map.grid.w, map.grid.h) * 0.42);
  stage.render();
  return { view, map, level, play, poses };
}
