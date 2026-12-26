import { fuse, type Pose, put, type Shape } from './shape.ts';

/** 角色拆成會各自轉動的幾塊 */
export const LIMBS = ['body', 'head', 'eyes', 'armL', 'armR', 'legL', 'legR'] as const;
export type Limb = (typeof LIMBS)[number];

export type ChefModel = Record<Limb, { shape: Shape; pivot: readonly [number, number, number] }>;

const placed = (model: ChefModel, limb: Limb, turn: Partial<Pose> = {}): Shape => {
  const { shape, pivot } = model[limb];
  return put(shape, { x: pivot[0], y: pivot[1], z: pivot[2], ...turn });
};

/** 站著揮手的整個人，併成一塊，拍照用 */
export function wholeBody(model: ChefModel): Shape {
  return fuse(...LIMBS.map((l) => placed(model, l, l === 'armR' ? { rx: -2.6, rz: -0.4 } : {})));
}
