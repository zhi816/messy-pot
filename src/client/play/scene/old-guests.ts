import { type ChefModel, LIMBS } from './chef-model.ts';
import type { Kit } from './kit.ts';
import { EMPTY, fuse, put, recolor, type Shape } from './shape.ts';

/**
 * 還沒換新店面的關卡和關卡縮圖用的舊客人，用零件拼成。等每一關都換成新店面的客人（theme.ts 的 guest），
 * 這個檔案、face-lines.ts 和 assets/glb/guests/old-guests.glb 就可以一起刪掉。
 */

const SKIN = ['#ffe3cf', '#fbd3b5', '#f1bf97', '#dca07a', '#b97b57', '#8a5a40', '#6e4632', '#f6cdbd'];
const HAIR = ['#5a3b2e', '#2f2423', '#8c5a3c', '#d79a5b', '#f4d58d', '#f19a8a'];
/** 領巾、蝴蝶結、小花的顏色 */
const ACCENT = ['#5fa3c8', '#f2bd4f', '#ef6a52', '#ef6a52', '#5fa3c8', '#f2bd4f', '#ef6a52', '#ef6a52'];
const SHIRTS = ['#8fc7e8', '#f7c95b', '#f2a0a0', '#a8d5a2', '#c9b3ea', '#f6b27a'];
const FACES: readonly { eyes: string; mouth: string; brows?: true }[] = [
  { eyes: 'round', mouth: 'smile' },
  { eyes: 'sparkle', mouth: 'open' },
  { eyes: 'happy', mouth: 'cat' },
  { eyes: 'sleepy', mouth: 'pout' },
  { eyes: 'round', mouth: 'cat', brows: true },
  { eyes: 'happy', mouth: 'open' },
];
const HAIRS: readonly (readonly string[])[] = [
  ['bob'],
  ['bob'],
  ['buns'],
  ['tuft'],
  ['pony'],
  ['buns', 'tuft'],
];
const EXTRAS = [null, 'scarf', 'bow', 'glasses', 'flower'];
/** 模型裡沒有上色資訊，只有「這塊是什麼」 */
const FIXED: Readonly<Record<string, string>> = {
  ink: '#3d2a24',
  white: '#ffffff',
  mouth: '#9b3f3c',
  tongue: '#f48b84',
  blush: '#ff9e8e',
  shoe: '#8a5a44',
  button: '#f3c15a',
  leaf: '#68b85a',
  pants: '#6d5249',
};

/** 一位客人，整個人併成一塊，因為他們只會輕輕晃。stands：站著，有腳；坐著的看不到腳 */
export function guestShape(kit: Kit, seed: number, stands = false): Shape {
  const roll = (n: number): number => {
    seed = (seed * 16807) % 2147483647;
    return Math.min(n - 1, Math.floor(((seed & 0xffff) / 65536) * n));
  };
  const skin = SKIN[roll(8)]!;
  const face = FACES[roll(6)]!;
  const hair = HAIRS[roll(6)]!;
  const hairColor = HAIR[roll(6)]!;
  // 中間空兩次：以前是帽子和帽子顏色。留著，同一個號碼的客人才會長得和以前一樣
  roll(8);
  roll(8);
  const accent = ACCENT[roll(8)]!;
  const extra = EXTRAS[roll(5)]!;
  const shirt = SHIRTS[seed % SHIRTS.length]!;

  const wears = (cat = '', part = ''): boolean => {
    switch (cat) {
      case 'base':
      case 'blush':
      case 'outfit':
        return true;
      case 'hair':
        return hair.includes(part);
      case 'eyes':
        return face.eyes === part;
      case 'mouth':
        return face.mouth === part;
      case 'brows':
        return face.brows === true;
      default:
        return cat === 'acc' && part === extra;
    }
  };
  const paint = (slot = ''): readonly [color: string, shade: number] => {
    switch (slot) {
      case 'skin':
        return [skin, 1];
      case 'hair':
        return [hairColor, 1];
      case 'hairdark':
        return [hairColor, 0.6];
      case 'accent':
        return [accent, 1];
      case 'outfit':
        return [shirt, 1];
      case 'apron':
      case 'apronDark':
        return [shirt, 0.92];
      default:
        return [FIXED[slot] ?? '#ff00ff', 1];
    }
  };

  const model = {} as ChefModel;
  for (const limb of LIMBS) {
    const parts = kit.oldGuests.filter(
      ({ extras }) => extras.group === limb && wears(extras.cat, extras.var),
    );
    const shapes = parts.map((p) => recolor({ p: p.p, n: p.n, i: p.i, c: p.p }, ...paint(p.extras.slot)));
    model[limb] = {
      shape: shapes.length > 0 ? fuse(...shapes) : EMPTY,
      pivot: parts[0]?.pivot ?? [0, 0, 0],
    };
  }
  return fuse(
    ...LIMBS.filter((l) => stands || !l.startsWith('leg')).map((limb) => {
      const { shape, pivot } = model[limb];
      const reach = limb === 'armL' || limb === 'armR' ? (stands ? -0.35 : -0.9) : 0;
      return put(shape, { x: pivot[0], y: pivot[1], z: pivot[2], rx: reach });
    }),
  );
}
