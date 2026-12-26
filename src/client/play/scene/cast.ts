import type { Look } from '../../../shared/look.ts';
import { castId } from '../model/looks.ts';
import { type ChefModel, LIMBS, type Limb } from './chef-model.ts';
import type { Part } from './kit.ts';
import { type Colors, type Source, shaded } from './library.ts';
import { EMPTY, fuse, rgb, type Shape } from './shape.ts';

/**
 * 玩家可以選的公仔。首頁、大廳、換造型、廚房、結算和每一張頭像都從這裡拿，
 * 選了誰就到處都是誰，不看座位、也不看是哪一關。
 */

export type Gloss = Readonly<Record<string, number>>;

export interface DollBook {
  palettes: Readonly<Record<string, Colors>>;
  gloss: Readonly<Record<string, Gloss>>;
  stride: Readonly<Record<string, number>>;
  lift: Readonly<Record<string, number>>;
}
/** 公仔和客人的一塊零件：整塊兩個顏色 */
export function painted(part: Part, pal: Colors, gloss: Gloss): Shape {
  const { slot = '', slot2 = slot } = part.extras;
  const pair = {
    a: rgb(pal[slot] ?? '#ff00ff'),
    b: rgb(pal[slot2] ?? '#ff00ff'),
    ga: gloss[slot] ?? 0,
    gb: gloss[slot] ?? 0,
  };
  return shaded(part, (v) => ({ ...pair, mix: part.tag?.[v * 4 + 1] ?? 0 }));
}

/** 會各自轉動的幾塊，多一塊閉著的眼睛 */
export type DollModel = ChefModel & Record<'lids', ChefModel[Limb]>;
const JOINTS = [...LIMBS, 'lids'] as const;
export interface Doll {
  model: DollModel;
  /** 腳擺多大、頭往上抬多少（弧度） */
  stride: number;
  lift: number;
}

export function jointed(parts: readonly Part[], paint: (p: Part) => Shape): DollModel {
  const out = {} as DollModel;
  for (const joint of JOINTS) {
    const mine = parts.filter((p) => p.extras.group === joint);
    out[joint] = {
      shape: mine.length > 0 ? fuse(...mine.map(paint)) : EMPTY,
      pivot: mine[0]?.pivot ?? [0, 0, 0],
    };
  }
  return out;
}

export class Cast {
  private readonly made = new Map<string, Doll>();

  constructor(private readonly from: Source<DollBook>) {}

  /** 這個造型是哪一個公仔；自己搭配的沒有（用 chef-model.ts 的零件拼） */
  of(look: Look): Doll | null {
    const who = castId(look);
    if (who === null) return null;
    let doll = this.made.get(who);
    if (!doll) {
      const { parts, book } = this.from;
      const pal = book.palettes[who] ?? {};
      const mine = parts.filter(({ extras: { cat, var: part } }) => {
        if (cat === 'base') return true;
        // 戴著帽子：用壓在帽子下的那一頂頭髮
        return part === who && cat !== 'hairbare' && cat !== 'hairtop';
      });
      doll = {
        model: jointed(mine, (p) => painted(p, pal, book.gloss[p.extras.var ?? ''] ?? {})),
        stride: book.stride[who] ?? 1,
        lift: book.lift[who] ?? 0.12,
      };
      this.made.set(who, doll);
    }
    return doll;
  }
}
