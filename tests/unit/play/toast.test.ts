import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { railHeight } from '../../../src/client/play/model/view.ts';

const css = readFileSync(new URL('../../../src/client/play/styles.css', import.meta.url), 'utf8');

describe('遊戲中的操作提示（試玩問題 26）', () => {
  // 食譜欄以上整片是廚房：人、名牌、訂單泡泡哪裡都可能在，只有食譜欄那一帶一定沒有
  const rule = css.match(/\n\.hud ~ \.toast\s*\{([^}]*)\}/)?.[1] ?? '';

  it.each([0.9, 1, 1.04, 1.5, 1.8])('放在食譜欄裡面，上緣不超出（介面倍率 %s）', (u) => {
    const rem = 10 * u;
    const gap = rule.match(/bottom:\s*calc\(var\(--low, 0px\) \+ ([\d.]+)rem\)/);
    const tall = rule.match(/height:\s*calc\(max\(4\.8rem, 44px\) - ([\d.]+)rem\)/);
    expect(gap, '.hud ~ .toast 的 bottom').not.toBeNull();
    expect(tall, '.hud ~ .toast 的 height').not.toBeNull();
    const bottom = Number(gap![1]) * rem;
    const height = Math.max(4.8 * rem, 44) - Number(tall![1]) * rem;
    expect(bottom + height).toBeLessThanOrEqual(railHeight(u));
    // 字要放得下
    expect(height).toBeGreaterThan(1.5 * rem * 1.4);
  });

  it('沒有哪一種關卡又把它抬回廚房裡', () => {
    expect(css).not.toMatch(/\.hud\.[\w-]+ ~ \.toast/);
  });

  it('不擋下面的食譜欄：點得穿', () => {
    expect(css).toMatch(/\.ui > \*\s*\{\s*pointer-events:\s*none/);
  });
});
