import { readdirSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { SHOP_THUMBS } from '../../../src/client/play/scene/shop-thumbs.ts';
import { FALLBACK_SHOPS, SHOP_LEVELS, SHOPS } from '../../../src/client/play/shops.ts';
import { levelById } from '../../../src/shared/levels/index.ts';

/** 店面素材照檔名帶入（import.meta.glob），所以名單和檔案要一一對上 */
const named = (dir: string, pattern: RegExp) =>
  readdirSync(dir)
    .flatMap((file) => pattern.exec(file)?.[1] ?? [])
    .sort();

describe('店面登記', () => {
  const ids = Object.keys(SHOPS).sort();

  it.each([
    ['模型', 'assets/glb/shops', /^(\d-\d)-lite\.glb$/],
    ['模型說明', 'assets/glb/shops', /^(\d-\d)\.json$/],
    ['縮圖', 'assets/thumbs', /^(\d-\d)\.webp$/],
  ])('每一間都有%s，也沒有沒登記的檔案', (_what, dir, pattern) => {
    expect(named(dir, pattern)).toEqual(ids);
  });

  it('登記的都是有的關卡', () => {
    for (const id of ids) expect(levelById(id)?.id).toBe(id);
  });

  it('縮圖一關對一張，沒有拿錯', () => {
    for (const id of SHOP_LEVELS) expect(SHOP_THUMBS[id]).toContain(`${id}.webp`);
  });

  it('下載失敗能退回簡單畫面的，是 1、2 主題那 12 間', () => {
    expect([...FALLBACK_SHOPS].sort()).toEqual(ids.filter((id) => /^[12]-/.test(id)));
  });
});
