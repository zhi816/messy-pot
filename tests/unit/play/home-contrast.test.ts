import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';

/** 問題 54：首頁暱稱是奶油字落在白底上，幾乎看不到。字色和底色對比要守住。 */
const styles = readFileSync(new URL('../../../src/client/play/styles.css', import.meta.url), 'utf8');
const theme = readFileSync(new URL('../../../src/client/play/theme.css', import.meta.url), 'utf8');

function variable(name: string): string {
  const found = theme.match(new RegExp(`${name}:\\s*(#[0-9a-f]{6})`, 'i'));
  if (!found) throw new Error(`theme.css 沒有 ${name}`);
  return found[1]!;
}
function luminance(hex: string): number {
  const rgb = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
  const linear = rgb.map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
  return 0.2126 * linear[0]! + 0.7152 * linear[1]! + 0.0722 * linear[2]!;
}
function contrast(a: string, b: string): number {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi! + 0.05) / (lo! + 0.05);
}
function block(selector: string): string {
  const at = styles.indexOf(selector);
  if (at < 0) throw new Error(`styles.css 沒有 ${selector}`);
  return styles.slice(at, styles.indexOf('}', at));
}

describe('首頁文字對比（問題 54）', () => {
  it('暱稱輸入框是深字白底，不是繼承黑板的奶油字', () => {
    expect(block('.home .field:not([data-typing="true"]) input')).toContain('color: var(--ink)');
    expect(block('\ninput:not([type="range"])')).toContain('color: var(--ink)');
    expect(contrast(variable('--ink'), '#ffffff')).toBeGreaterThanOrEqual(4.5);
  });
  it('placeholder 不被瀏覽器再變淡', () => {
    const placeholder = block('input::placeholder');
    expect(placeholder).toContain('color: var(--ink-2)');
    expect(placeholder).toContain('opacity: 1');
    expect(contrast(variable('--ink-2'), '#ffffff')).toBeGreaterThanOrEqual(4.5);
  });
  it('暱稱標籤和房號提示字也夠深', () => {
    expect(block('.home .field > span')).toContain('color: var(--sage-ink)');
    expect(contrast(variable('--sage-ink'), variable('--sage-light'))).toBeGreaterThanOrEqual(4.5);
    expect(block('.cells i {')).toContain('color: var(--ink-2)');
  });
});
