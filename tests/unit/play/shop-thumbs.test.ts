import { describe, expect, it } from 'vitest';
import { SHOP_LEVELS } from '../../../src/client/play/model/view.ts';
import { SHOP_THUMBS } from '../../../src/client/play/scene/shop-thumbs.ts';

/** 問題 25：有新店面的關卡，縮圖要是那間店，不能還是舊廚房的小場景 */
describe('新店面縮圖', () => {
  it('每一間新店面都有一張縮圖，沒有多也沒有少', () => {
    expect(Object.keys(SHOP_THUMBS).sort()).toEqual([...SHOP_LEVELS].sort());
  });
  it('每張都是自己的小圖檔', () => {
    const urls = Object.values(SHOP_THUMBS);
    expect(new Set(urls).size).toBe(urls.length);
    for (const url of urls) expect(url).toMatch(/\.webp/);
  });
});
