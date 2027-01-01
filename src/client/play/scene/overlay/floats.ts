import { project } from '../../model/view.ts';
import type { OverlayFrame } from './frame.ts';
import { CREAM, HEAT, INK, MOOD, type Pen } from './pen.ts';

/** 往上飄的分數字 */

interface Float {
  text: string;
  good: boolean;
  x: number;
  y: number;
  z: number;
  age: number;
}

export class Floats {
  private floats: Float[] = [];

  clear(): void {
    this.floats = [];
  }

  add(text: string, good: boolean, x: number, y: number, z: number): void {
    // 同一個地方連續發生時往上錯開，不要疊在一起
    const crowd = this.floats.filter((f) => f.age < 0.5 && f.x === x && f.z === z).length;
    this.floats.push({ text, good, x, y: y + crowd * 0.2, z, age: 0 });
  }

  rise(pen: Pen, f: OverlayFrame): void {
    this.floats = this.floats.filter((x) => x.age < 1.5);
    for (const x of this.floats) {
      x.age += f.dt;
      const at = project(f.view, x.x, x.y + x.age * 0.35, x.z);
      pen.c.globalAlpha = Math.min(1, (1.5 - x.age) * 2.5);
      const pop = x.age < 0.15 ? 0.7 + x.age * 3 : 1.15 - Math.min(0.15, x.age - 0.15);
      pen.text(x.text, at.x, at.y, 20 * pop, x.good ? HEAT : MOOD.red, x.good ? INK : CREAM);
      pen.c.globalAlpha = 1;
    }
  }
}
