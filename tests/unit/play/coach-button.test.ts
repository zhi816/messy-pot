import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';

const read = (path: string) =>
  readFileSync(new URL(`../../../src/client/play/${path}`, import.meta.url), 'utf8');

describe('換樓層提示按鈕的樣式', () => {
  it('它用的類別不和別處的樣式撞名（撞到 .go 時被撐成大按鈕，667 寬切掉「2F」）', () => {
    const names = /class=\{on \? '(coach[^']*)'/.exec(read('ui/kitchen.tsx'))?.[1]?.split(' ');
    expect(names?.[0]).toBe('coach');
    const css = read('styles.css').replace(/\/\*[\s\S]*?\*\//g, '');
    // 單獨一個類別的規則（.go {…}）會套到任何掛這個類別的元件
    const alone = new Set(
      [...css.matchAll(/([^{}]+)\{/g)]
        .flatMap((m) => m[1]!.split(','))
        .map((s) => /^\.([\w-]+)$/.exec(s.trim())?.[1])
        .filter(Boolean),
    );
    expect(alone.has('go')).toBe(true);
    expect(names!.slice(1).filter((n) => alone.has(n))).toEqual([]);
  });
});
