import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { LEVELS } from '../../src/shared/levels/index.ts';
import { docName, levelDoc, levelIndex } from '../helpers/level-docs.ts';

const DIR = `${import.meta.dirname}/../../docs/levels`;

/** 文件和關卡資料不一致就失敗；改完關卡跑 `npm run docs:levels` 更新 */
describe('關卡文件', () => {
  it.each(LEVELS.map((l, i) => [docName(l, i + 1), l, i + 1] as const))('%s', async (name, level, no) => {
    await expect(levelDoc(level, no)).toMatchFileSnapshot(`${DIR}/${name}`);
  });

  it('README 的關卡清單', async () => {
    const path = `${DIR}/README.md`;
    await expect(levelIndex(LEVELS, readFileSync(path, 'utf8'))).toMatchFileSnapshot(path);
  });
});
