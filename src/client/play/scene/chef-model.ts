import { DEFAULT_LOOK, type Look, randomLook } from '../../../shared/look.ts';
import { type Paint, paintOf, wearsPart } from '../model/looks.ts';
import type { Kit, Part } from './kit.ts';
import { EMPTY, fuse, type Pose, put, recolor, rgb, type Shape } from './shape.ts';
import { tuck } from './tuck.ts';

/** 頭的中心高度（char.py 的 HC） */
const HEAD_Y = 0.6;

/** 角色拆成會各自轉動的幾塊 */
export const LIMBS = ['body', 'head', 'eyes', 'armL', 'armR', 'legL', 'legR'] as const;
export type Limb = (typeof LIMBS)[number];

export type ChefModel = Record<Limb, { shape: Shape; pivot: readonly [number, number, number] }>;

type Paints = (slot: string) => Paint;

function assemble(kit: Kit, wears: (cat: string, part: string) => boolean, paint: Paints): ChefModel {
  const out = {} as ChefModel;
  for (const limb of LIMBS) {
    const parts = kit.chef.filter(
      (p) => p.extras.group === limb && wears(p.extras.cat ?? '', p.extras.var ?? ''),
    );
    const hats = parts.filter((p) => p.extras.cat === 'hat');
    const shapes = parts.map((p) => {
      const { color, shade } = paint(p.extras.slot ?? '');
      const shape = recolor({ p: p.p, n: p.n, i: p.i, c: p.p }, color, shade);
      const cat = p.extras.cat;
      if (hats.length === 0 || (cat !== 'hair' && cat !== 'base')) return shape;
      return lined(shape, hats, HEAD_Y - p.pivot[1], paint('hat').color);
    });
    out[limb] = {
      shape: shapes.length > 0 ? fuse(...shapes) : EMPTY,
      pivot: parts[0]?.pivot ?? [0, 0, 0],
    };
  }
  return out;
}

/** 帽子底下的頭髮和頭皮：收進帽子裡，並塗成帽子的顏色 */
function lined(shape: Shape, hats: readonly Part[], center: number, hat: string): Shape {
  const { p, inside } = tuck(shape.p, hats, center);
  const lining = rgb(hat, 0.86);
  const c = shape.c.map((v, k) => (inside[Math.floor(k / 3)] ? lining[k % 3]! : v));
  return { ...shape, p, c };
}

export const chefModel = (kit: Kit, look: Look): ChefModel =>
  assemble(
    kit,
    (cat, part) => wearsPart(look, cat, part),
    (slot) => paintOf(slot, look),
  );

const placed = (model: ChefModel, limb: Limb, turn: Partial<Pose> = {}): Shape => {
  const { shape, pivot } = model[limb];
  return put(shape, { x: pivot[0], y: pivot[1], z: pivot[2], ...turn });
};

/** 站著揮手的整個人，併成一塊，拍照用 */
export function wholeChef(kit: Kit, look: Look): Shape {
  const model = chefModel(kit, look);
  return fuse(...LIMBS.map((l) => placed(model, l, l === 'armR' ? { rx: -2.6, rz: -0.4 } : {})));
}

/** 只有帽子（和搭在上面的小花）；不戴帽的是空的 */
export function hatShape(kit: Kit, look: Look): Shape {
  const model = assemble(
    kit,
    (cat, part) => (cat === 'hat' || cat === 'acc') && wearsPart({ ...look, extra: 0 }, cat, part),
    (slot) => paintOf(slot, look),
  );
  return model.head.shape;
}

const SHIRTS = ['#8fc7e8', '#f7c95b', '#f2a0a0', '#a8d5a2', '#c9b3ea', '#f6b27a'];

/** 客人：不戴廚師帽、不穿圍裙。整個人併成一塊，因為他們只會輕輕晃。stands：站著，有腳；坐著的看不到腳 */
export function guestShape(kit: Kit, seed: number, stands = false): Shape {
  const look: Look = {
    ...DEFAULT_LOOK,
    ...randomLook(() => {
      seed = (seed * 16807) % 2147483647;
      return (seed & 0xffff) / 65536;
    }),
  };
  const shirt = SHIRTS[seed % SHIRTS.length]!;
  const hair = look.hair === 0 ? { ...look, hair: 1 } : look;
  const model = assemble(
    kit,
    (cat, part) => (cat === 'hat' ? false : cat === 'outfit' ? part === 'bib' : wearsPart(hair, cat, part)),
    (slot) =>
      slot === 'outfit' || slot === 'apron' || slot === 'apronDark'
        ? { color: shirt, shade: slot === 'outfit' ? 1 : 0.92 }
        : paintOf(slot, hair),
  );
  return fuse(
    ...LIMBS.filter((l) => stands || !l.startsWith('leg')).map((limb) => {
      const { shape, pivot } = model[limb];
      const reach = limb === 'armL' || limb === 'armR' ? (stands ? -0.35 : -0.9) : 0;
      return put(shape, { x: pivot[0], y: pivot[1], z: pivot[2], rx: reach });
    }),
  );
}
