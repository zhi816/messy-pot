import { readFileSync } from 'node:fs';
import { expect, it } from 'vitest';
import { uiChars } from '../../scripts/font-chars.mjs';

it('介面用到的字都在字型裡（少了就跑 scripts/font-subset.sh）', () => {
  const have = new Set(readFileSync('src/client/play/fonts/chars.txt', 'utf8'));
  expect([...uiChars()].filter((c) => !have.has(c)).join('')).toBe('');
});
