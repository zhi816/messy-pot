import { SHOP_LEVELS } from '../shops.ts';

/**
 * 有新店面的關卡，選關和今日菜單的縮圖就是那間店本身（問題 25）。
 * 店面模型進關才下載（ADR-0057），選關時為了拍縮圖把每一間都抓下來不划算，
 * 所以先用 tools/thumbs/make-thumbs.mjs 把新店面拍成小圖放著；店面改了就重跑那一支。
 * 還沒換新店面的關卡照舊用基本模型即時拍小場景（scene/diorama.ts）。
 * 哪些關有店面登記在 ../shops.ts，圖照名字找；缺圖由 tests/unit/play/shop-thumbs.test.ts 擋著。
 */
const files = import.meta.glob<string>('../../../../assets/thumbs/[0-9]-[0-9].webp', {
  query: '?url',
  import: 'default',
  eager: true,
});

export const SHOP_THUMBS: Readonly<Record<string, string>> = Object.fromEntries(
  [...SHOP_LEVELS].map((id) => [id, files[`../../../../assets/thumbs/${id}.webp`]!]),
);
