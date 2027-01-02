import { readdirSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';

const at = (path: string) => new URL(`../../../src/client/play/${path}`, import.meta.url);
const css = readFileSync(at('styles.css'), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '');
const ui = readdirSync(at('ui/'))
  .filter((f) => f.endsWith('.tsx'))
  .map((f) => readFileSync(at(`ui/${f}`), 'utf8'))
  .join('\n');

/**
 * 直拿按「直接橫著玩」時整個遊戲轉 90°，但 touch-action 的方向照手機螢幕算：
 * 只寫 pan-y 的清單，手指順著清單滑不動（試玩問題 40）。實際用手勢滑在 tests/e2e/scroll.spec.ts
 */
describe('清單轉 90° 也滑得動（試玩問題 40）', () => {
  it('沒有只允許一個方向的清單', () => {
    expect(css.match(/touch-action:\s*pan-[xy]\s*;/g)).toBeNull();
    expect(ui.match(/touchAction:\s*'pan-[xy]'/g)).toBeNull();
  });

  it('能捲的清單不把另一個方向鎖住：轉 90° 後整個滑不動', () => {
    for (const [, selector, body] of css.matchAll(/([^{}]+)\{([^{}]*)\}/g))
      if (/overflow(-[xy])?:\s*(auto|scroll)/.test(body!))
        expect(body, selector!.trim()).not.toMatch(/overflow(-[xy])?:\s*(hidden|clip)/);
  });

  it('每一個能捲的地方兩個方向都允許', () => {
    const scrolls = [...css.matchAll(/([^{}]+)\{([^{}]*)\}/g)].filter(([, , body]) =>
      /overflow(-[xy])?:\s*(auto|scroll)/.test(body!),
    );
    expect(scrolls.length).toBeGreaterThanOrEqual(5);
    for (const [, selector, body] of scrolls)
      expect(body, selector!.trim()).toMatch(/touch-action:\s*pan-x pan-y;/);
    // 寫在元件裡的捲動也一樣
    expect((ui.match(/overflow[XY]:\s*'auto'/g) ?? []).length).toBe(
      (ui.match(/touchAction:\s*'pan-x pan-y'/g) ?? []).length,
    );
  });
});
