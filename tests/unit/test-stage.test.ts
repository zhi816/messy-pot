import { describe, expect, it } from 'vitest';
import {
  classifyFailures,
  fingerprint,
  grepFor,
  isLevelOnly,
  touchedLevels,
} from '../../scripts/test-stage.mjs';

const ls = (files: Record<string, string>) =>
  Object.entries(files)
    .map(([path, sha]) => `100644 ${sha} 0\t${path}`)
    .join('\0');

const failed = (title: string, message: string) => ({
  suites: [{ specs: [{ title, tests: [{ status: 'unexpected', results: [{ errors: [{ message }] }] }] }] }],
});

describe('分階段測試：什麼時候可以不重跑', () => {
  const base = { 'src/a.ts': '1', 'docs/RELEASES.md': '1', 'docs/ISSUES.md': '1' };
  const key = (over: Record<string, string>) => fingerprint(ls({ ...base, ...over }), '22');

  it('只改說明文件算同一份程式；程式、更新內容、玩法數值、Node 版本變了就不算', () => {
    expect(key({ 'docs/ISSUES.md': '2', 'docs/issues/1.jpg': '2' })).toBe(key({}));
    for (const path of ['src/a.ts', 'docs/RELEASES.md', 'docs/design/scoring.v1.json', 'tests/b.test.ts'])
      expect(key({ [path]: '2' }), path).not.toBe(key({}));
    expect(fingerprint(ls(base), '24')).not.toBe(key({}));
  });

  it('只有瀏覽器沒開起來才重跑，斷言失敗不行', () => {
    expect(classifyFailures(failed('甲', 'browser.newContext: Test timeout exceeded.'))).toEqual({
      openFailures: ['甲'],
      realFailures: [],
    });
    expect(classifyFailures(failed('乙', 'Error: expect(received).toBe(expected)')).realFailures).toEqual([
      '乙',
    ]);
    const both = 'browser.newContext: closed\nError: expect(received).toEqual(expected)';
    expect(classifyFailures(failed('丙', both)).realFailures).toEqual(['丙']);
    expect(classifyFailures({ errors: [{ message: 'webServer 起不來' }] }).realFailures).toHaveLength(1);
  });

  it('單一關卡：共用程式不算；瀏覽器只挑那一關，1-1 不會挑到 1-1x', () => {
    expect(isLevelOnly('art/redesign/maps/2-3.json')).toBe(true);
    expect(isLevelOnly('src/shared/levels/data.ts')).toBe(true);
    for (const path of ['src/client/play/scene/theme-model.ts', 'src/shared/levels/terrain.ts'])
      expect(isLevelOnly(path), path).toBe(false);
    expect(touchedLevels(['assets/glb/shops/2-3-lite.glb', 'src/a.ts'])).toEqual(['2-3']);
    const re = new RegExp(grepFor(['2-3'], ['play']));
    expect(re.test(' play.spec.ts 每一關 兩人玩完 2-3')).toBe(true);
    expect(re.test(' takeaway-tap.spec.ts 2-3：路邊機車')).toBe(true);
    expect(re.test(' late.spec.ts W31-1：3-6 校慶午餐')).toBe(false);
    expect(re.test(' play.spec.ts 第一次來的人')).toBe(true);
    expect(re.test(' two-screens.spec.ts 12-3')).toBe(false);
  });
});
