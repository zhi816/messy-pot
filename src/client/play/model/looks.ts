import { CAST_SIZE, type Look } from '../../../shared/look.ts';

export interface Character {
  /** assets/glb/characters/dolls.json 裡的名字 */
  id: string;
  name: string;
}

/** 可以選的角色，第一個是 look.who = 1 */
export const CHARACTERS: readonly Character[] = [
  { id: 'egg', name: '荷包蛋' },
  { id: 'mushroom', name: '菇菇' },
  { id: 'tomato', name: '番茄' },
  { id: 'sprout', name: '小芽' },
  { id: 'icecream', name: '冰淇淋' },
  { id: 'chili', name: '辣椒' },
  { id: 'onigiri', name: '飯糰' },
  { id: 'shrimp', name: '炸蝦' },
];
/** 全部的造型，照角色架的順序 */
export const LOOKS: readonly Look[] = Array.from({ length: CAST_SIZE }, (_, i) => ({ who: i + 1 }));

/** 這個造型是哪一個角色。剛部署完那一下，伺服器還可能送來舊的編號，當成第一個 */
export const characterOf = (look: Look): Character => CHARACTERS[look.who - 1] ?? CHARACTERS[0]!;

/** 還不知道是誰的時候：空位和還沒拍好的朋友用這個角色的灰色剪影 */
export const SHADOW: Look = { who: 2 };

/** 每位玩家自己的代表色：名牌、頭像框、指名箭頭都用它 */
export const SEAT_COLORS = ['#ef5a45', '#3f8fbf', '#4fa35e', '#d9902f'] as const;
export const seatColor = (seat: number): string => SEAT_COLORS[seat % SEAT_COLORS.length] ?? SEAT_COLORS[0];
