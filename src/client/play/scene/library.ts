import type { Part } from './kit.ts';
import { EMPTY, rgb, type Shape } from './shape.ts';

/**
 * 新一套模型怎麼上色。顏色都在 json 裡，模型每個頂點只記（暗角, 色票編號 / 63, 往第二個顏色混多少）。
 * 食物每一關都用；店面和桌椅見 theme-model.ts。
 */

export type Colors = Readonly<Record<string, string>>;
export type Triple = readonly [number, number, number];

export interface ColorBook {
  slots: readonly string[];
  palette: Colors;
  blend: Colors;
  gloss: Readonly<Record<string, number>>;
  /** 有些顏色跟著場地換 */
  venues?: Readonly<Record<string, Colors>>;
}
export interface Source<B> {
  parts: readonly Part[];
  book: B;
}

/** 照不到光的地方偏暖，不是偏灰 */
const DARK: Triple = [0.68, 0.51, 0.46];

/** 一塊零件上色。of：這個頂點的兩個顏色、兩個亮度、混多少 */
export function shaded(
  part: Part,
  of: (v: number) => { a: Triple; b: Triple; ga: number; gb: number; mix: number },
): Shape {
  const n = part.p.length / 3;
  const c = new Float32Array(n * 3);
  const g = new Float32Array(n);
  for (let v = 0; v < n; v++) {
    const open = part.tag?.[v * 4] ?? 1;
    const { a, b, ga, gb, mix } = of(v);
    for (let k = 0; k < 3; k++)
      c[v * 3 + k] = (a[k]! + (b[k]! - a[k]!) * mix) * (DARK[k]! + (1 - DARK[k]!) * open);
    g[v] = ga + (gb - ga) * mix;
  }
  return { p: part.p, n: part.n, i: part.i, c, g };
}

/** 店面、桌椅、食物：上好色的零件，要用到才算 */
export class Library {
  private readonly parts: ReadonlyMap<string, Part>;
  private readonly made = new Map<string, Shape>();
  private readonly table: { a: Triple; b: Triple; ga: number; gb: number }[];

  constructor({ parts, book }: Source<ColorBook>, venue?: string, extra?: Colors) {
    this.parts = new Map(parts.map((p) => [p.name, p]));
    const pal = { ...book.palette, ...(venue && book.venues?.[venue]), ...extra };
    this.table = book.slots.map((slot) => {
      const second = book.blend[slot];
      const ga = book.gloss[slot] ?? 0;
      return {
        a: rgb(pal[slot] ?? '#ff00ff'),
        b: rgb(pal[second ?? slot] ?? '#ff00ff'),
        ga,
        gb: second ? (book.gloss[second] ?? ga) : ga,
      };
    });
  }
  has(name: string): boolean {
    return this.parts.has(name);
  }
  raw(name: string): Part | undefined {
    return this.parts.get(name);
  }
  get(name: string): Shape {
    let shape = this.made.get(name);
    if (!shape) {
      const part = this.parts.get(name);
      shape = part
        ? shaded(part, (v) => ({
            ...this.table[Math.round((part.tag?.[v * 4 + 1] ?? 0) * 63)]!,
            mix: part.tag?.[v * 4 + 2] ?? 0,
          }))
        : EMPTY;
      this.made.set(name, shape);
    }
    return shape;
  }
}
