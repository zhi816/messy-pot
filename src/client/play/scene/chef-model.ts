import { DEFAULT_LOOK, type Look, randomLook } from '../../../shared/look.ts';
import { type Paint, paintOf, wearsPart } from '../model/looks.ts';
import type { Kit } from './kit.ts';
import { EMPTY, fuse, put, recolor, type Shape } from './shape.ts';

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
    const shapes = parts.map((p) => {
      const { color, shade } = paint(p.extras.slot ?? '');
      return recolor({ p: p.p, n: p.n, i: p.i, c: p.p }, color, shade);
    });
    out[limb] = {
      shape: shapes.length > 0 ? fuse(...shapes) : EMPTY,
      pivot: parts[0]?.pivot ?? [0, 0, 0],
    };
  }
  return out;
}

export const chefModel = (kit: Kit, look: Look): ChefModel =>
  assemble(
    kit,
    (cat, part) => wearsPart(look, cat, part),
    (slot) => paintOf(slot, look),
  );

const SHIRTS = ['#8fc7e8', '#f7c95b', '#f2a0a0', '#a8d5a2', '#c9b3ea', '#f6b27a'];

/** 坐著的客人：不戴廚師帽、不穿圍裙。整個人併成一塊，因為他們只會輕輕晃 */
export function guestShape(kit: Kit, seed: number): Shape {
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
    ...LIMBS.filter((l) => !l.startsWith('leg')).map((limb) => {
      const { shape, pivot } = model[limb];
      const reach = limb === 'armL' || limb === 'armR' ? -0.9 : 0;
      return put(shape, { x: pivot[0], y: pivot[1], z: pivot[2], rx: reach });
    }),
  );
}
