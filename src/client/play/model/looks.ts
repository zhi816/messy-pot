import { LOOK_KEYS, LOOK_OPTIONS, type Look, type LookKey } from '../../../shared/look.ts';

/**
 * 外觀的每個選項對應到 assets/glb/characters/chef.glb 的哪個零件、哪個顏色。
 * 協定只傳小整數（src/shared/look.ts），名稱與顏色都在這裡。
 */
export const SKIN = ['#ffe3cf', '#fbd3b5', '#f1bf97', '#dca07a', '#b97b57', '#8a5a40', '#6e4632', '#f6cdbd'];
export const HAIR = ['#5a3b2e', '#2f2423', '#8c5a3c', '#d79a5b', '#f4d58d', '#f19a8a'];
export const HAT = ['#fffaf1', '#ef5a45', '#f7c95b', '#8bc79b', '#5fa3c8', '#ffd3cc', '#b9a3dc', '#6b4f43'];
export const APRON = ['#ef6a52', '#5fa3c8', '#7dbb6f', '#f2bd4f', '#e98cab', '#8b6fc4', '#6b4f43', '#fffaf1'];
/** 領巾、蝴蝶結、小花的顏色：和圍裙一組，不管配哪種頭髮都看得到 */
const ACCENT = ['#5fa3c8', '#f2bd4f', '#ef6a52', '#ef6a52', '#5fa3c8', '#f2bd4f', '#ef6a52', '#ef6a52'];

/** 可以選的角色，順序就是 look.who。id 是 assets/glb/characters/dolls.json 裡的名字；null 是用下面那些零件自己搭配 */
export const CHARACTERS: readonly { id: string | null; name: string }[] = [
  { id: null, name: '自己搭配' },
  { id: 'egg', name: '荷包蛋' },
  { id: 'mushroom', name: '菇菇' },
  { id: 'tomato', name: '番茄' },
  { id: 'sprout', name: '小芽' },
  { id: 'icecream', name: '冰淇淋' },
  { id: 'chili', name: '辣椒' },
  { id: 'onigiri', name: '飯糰' },
  { id: 'shrimp', name: '炸蝦' },
];
/** 這個造型是哪一個公仔；自己搭配的是 null */
export const castId = (look: Look): string | null => CHARACTERS[look.who]!.id;
/** 名牌上寫什麼：公仔寫名字，自己搭配的寫帽子 */
export const outfitName = (look: Look): string =>
  castId(look) === null ? HATS[look.hat]!.name : CHARACTERS[look.who]!.name;

interface Face {
  name: string;
  eyes: string;
  mouth: string;
  brows?: true;
}
const FACES: readonly Face[] = [
  { name: '微笑', eyes: 'round', mouth: 'smile' },
  { name: '亮晶晶', eyes: 'sparkle', mouth: 'open' },
  { name: '笑瞇瞇', eyes: 'happy', mouth: 'cat' },
  { name: '睏睏的', eyes: 'sleepy', mouth: 'pout' },
  { name: '貓嘴', eyes: 'round', mouth: 'cat', brows: true },
  { name: '哈哈笑', eyes: 'happy', mouth: 'open' },
];

const HAIRS: readonly { name: string; part: string | null }[] = [
  { name: '沒有', part: null },
  { name: '圓圓頭', part: 'bob' },
  { name: '雙丸子', part: 'buns' },
  { name: '呆毛', part: 'tuft' },
  { name: '側馬尾', part: 'pony' },
  { name: '丸子＋瀏海', part: 'buns+tuft' },
];

/** 帽子 8 種：5 頂原本的，加上 3 種搭法 */
const HATS: readonly { name: string; part: string | null; with?: string }[] = [
  { name: '蓬蓬廚師帽', part: 'toque' },
  { name: '高廚師帽', part: 'tall' },
  { name: '點點頭巾', part: 'bandana' },
  { name: '蘑菇帽', part: 'mushroom' },
  { name: '番茄帽', part: 'tomato' },
  { name: '不戴帽', part: null },
  { name: '小花頭巾', part: 'bandana', with: 'flower' },
  { name: '小花高帽', part: 'tall', with: 'flower' },
];

const EXTRAS: readonly { name: string; part: string | null }[] = [
  { name: '沒有', part: null },
  { name: '小領巾', part: 'scarf' },
  { name: '蝴蝶結', part: 'bow' },
  { name: '圓眼鏡', part: 'glasses' },
  { name: '小花夾', part: 'flower' },
];

/** 編輯畫面的一排選項：swatch = 色票，否則用文字 */
export interface LookRow {
  key: LookKey;
  title: string;
  options: { label: string; swatch?: string }[];
}

const swatches = (title: string, colors: readonly string[]) =>
  colors.map((swatch, i) => ({ label: `${title} ${i + 1}`, swatch }));
const names = (list: readonly { name: string }[]) => list.map((v) => ({ label: v.name }));

/** 不戴帽沒有東西可以拍 */
export const hasHat = (hat: number): boolean => HATS[hat]!.part !== null;

export const LOOK_ROWS: readonly LookRow[] = [
  { key: 'who', title: '角色', options: names(CHARACTERS) },
  { key: 'hat', title: '帽子', options: names(HATS) },
  { key: 'hatColor', title: '帽子顏色', options: swatches('帽子顏色', HAT) },
  { key: 'apron', title: '圍裙', options: swatches('圍裙', APRON) },
  { key: 'face', title: '表情', options: names(FACES) },
  { key: 'hair', title: '髮型', options: names(HAIRS) },
  { key: 'hairColor', title: '髮色', options: swatches('髮色', HAIR) },
  { key: 'skin', title: '膚色', options: swatches('膚色', SKIN) },
  { key: 'extra', title: '配件', options: names(EXTRAS) },
];

/** 公仔的衣服帽子是一整套，只有自己搭配才有其他選項 */
export const rowsFor = (look: Look): readonly LookRow[] =>
  castId(look) === null ? LOOK_ROWS : LOOK_ROWS.filter((r) => r.key === 'who');

/** 模型裡沒有上色資訊，只有「這塊是什麼」；顏色由外觀決定，其餘固定 */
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
  outfit: '#fffaf1',
};

export interface Paint {
  color: string;
  /** 亮度倍率，用來做同色系的深色 */
  shade: number;
}

export function paintOf(slot: string, look: Look): Paint {
  switch (slot) {
    case 'skin':
      return { color: SKIN[look.skin]!, shade: 1 };
    case 'hair':
      return { color: HAIR[look.hairColor]!, shade: 1 };
    case 'hairdark':
      return { color: HAIR[look.hairColor]!, shade: 0.6 };
    case 'hat':
      return { color: HAT[look.hatColor]!, shade: 1 };
    case 'apron':
      return { color: APRON[look.apron]!, shade: 1 };
    case 'accent':
      return { color: ACCENT[look.apron]!, shade: 1 };
    case 'apronDark':
      return { color: APRON[look.apron]!, shade: 0.82 };
    default:
      return { color: FIXED[slot] ?? '#ff00ff', shade: 1 };
  }
}

/** 這個零件（cat 種類、part 樣式）在這個外觀裡要不要出現 */
export function wearsPart(look: Look, cat: string, part: string): boolean {
  const face = FACES[look.face]!;
  const hat = HATS[look.hat]!;
  switch (cat) {
    case 'base':
    case 'blush':
      return true;
    case 'hair':
      return (HAIRS[look.hair]!.part ?? '').split('+').includes(part);
    case 'hat':
      return hat.part === part;
    case 'outfit':
      return part === 'coatapron';
    case 'eyes':
      return face.eyes === part;
    case 'mouth':
      return face.mouth === part;
    case 'brows':
      return face.brows === true;
    case 'acc':
      return EXTRAS[look.extra]!.part === part || hat.with === part;
    default:
      return false;
  }
}

/** 會眨的眼睛（瞇著的不眨） */
export const blinks = (look: Look): boolean => ['round', 'sparkle'].includes(FACES[look.face]!.eyes);

/** 每位玩家自己的代表色：名牌、頭像框、指名箭頭都用它 */
export const SEAT_COLORS = ['#ef5a45', '#3f8fbf', '#4fa35e', '#d9902f'] as const;
export const seatColor = (seat: number): string => SEAT_COLORS[seat % SEAT_COLORS.length] ?? SEAT_COLORS[0];

/** 選項數量要和協定一致；對不上代表漏補零件 */
export const missingLooks = (): LookKey[] =>
  LOOK_KEYS.filter((k) => LOOK_ROWS.find((r) => r.key === k)?.options.length !== LOOK_OPTIONS[k]);
