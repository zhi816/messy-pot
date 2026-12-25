import { levelById } from '../../../shared/levels/index.ts';
import { DEFAULT_LOOK, type Look } from '../../../shared/look.ts';
import { recipeById } from '../../../shared/recipes.ts';
import { BURNT } from '../../../shared/sim/types.ts';
import { lookOf } from '../model/pictures.ts';
import { chefModel, hatShape, wholeBody } from './chef-model.ts';
import { dioramaShape } from './diorama.ts';
import { dishShape, foodShape, type Ware, wareShape } from './food.ts';
import type { Kit } from './kit.ts';
import { toolShape } from './kitchen.ts';
import { disc, fuse, put, type Shape, star } from './shape.ts';

/** 拍一張小圖要的東西 */
export interface Shot {
  shape: Shape;
  /** 俯角（弧度）；沒寫就和廚房裡看東西的角度差不多 */
  pitch?: number;
  /** 固定拍這個範圍（中心高度、半徑，公尺）；沒寫就拍整個再裁到剛好 */
  frame?: { y: number; r: number };
  /** 人臉用皮膚的材質；公仔和廚房裡一樣，每個地方亮度不同 */
  material?: 'skin' | 'glaze';
  /** 一整個場景：鏡頭放哪裡、看哪裡、寬是高的幾倍。有影子，不裁邊 */
  scene?: { eye: readonly [number, number, number]; at: readonly [number, number, number]; ratio: number };
}

/** 公仔的大頭照拍多大：帽子最高的也放得下 */
const DOLL_FACE = { y: 0.68, r: 0.4 };

const coin = (): Shape =>
  put(
    fuse(
      disc(0.42, 0.13, '#f3b73f', 0.04, 0.42, 36),
      put(disc(0.27, 0.03, '#ffd877', 0.012, 0.27, 30), { y: 0.125 }),
    ),
    { rx: 1.15, ry: -0.35 },
  );

const face = (kit: Kit, look: Look): Shot => {
  const doll = kit.cast.of(look);
  const { head, eyes } = doll?.model ?? chefModel(kit, look);
  const at = (part: typeof head) => put(part.shape, { x: part.pivot[0], y: part.pivot[1], z: part.pivot[2] });
  return {
    shape: fuse(at(head), at(eyes)),
    pitch: 0.05,
    frame: doll ? DOLL_FACE : { y: 0.68, r: 0.4 },
    material: doll ? 'glaze' : 'skin',
  };
};
const body = (kit: Kit, look: Look): Shot => {
  const doll = kit.cast.of(look);
  return {
    shape: wholeBody(doll?.model ?? chefModel(kit, look)),
    pitch: 0.08,
    material: doll ? 'glaze' : 'skin',
  };
};

/** 小圖的名字（model/pictures.ts）→ 要拍什麼 */
export function shotOf(kit: Kit, key: string): Shot {
  const cut = key.indexOf(':');
  const [kind, name] = cut < 0 ? [key, ''] : [key.slice(0, cut), key.slice(cut + 1)];
  switch (kind) {
    case 'raw':
      return { shape: foodShape(kit, name) };
    case 'tool':
      return { shape: toolShape(kit, name) };
    case 'ware':
      return { shape: wareShape(kit, name as Ware, []) };
    case 'burnt':
      return { shape: foodShape(kit, BURNT) };
    case 'coin':
      return { shape: coin(), pitch: 0 };
    case 'star':
      return { shape: star(0.5, 0.2, name === 'on' ? '#f6b93b' : '#d8c6a8'), pitch: 0.18 };
    case 'face':
      return face(kit, lookOf(name));
    case 'body':
      return body(kit, lookOf(name));
    case 'hat': {
      const [hat, hatColor] = name.split('-').map(Number) as [number, number];
      return { shape: hatShape(kit, { ...DEFAULT_LOOK, hat, hatColor }), pitch: 0.2 };
    }
    case 'scene':
      return {
        shape: dioramaShape(kit, levelById(name)!),
        scene: { eye: [0.35, 2.05, 4.1], at: [0, 0.38, 0.12], ratio: 1.5 },
      };
    default: {
      const dish = recipeById(key);
      return { shape: dish ? dishShape(kit, dish.container, dish.parts) : foodShape(kit, key) };
    }
  }
}
