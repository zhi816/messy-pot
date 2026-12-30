import thumb11 from '../../../../assets/thumbs/1-1.webp?url';
import thumb12 from '../../../../assets/thumbs/1-2.webp?url';
import thumb13 from '../../../../assets/thumbs/1-3.webp?url';
import thumb14 from '../../../../assets/thumbs/1-4.webp?url';
import thumb15 from '../../../../assets/thumbs/1-5.webp?url';
import thumb16 from '../../../../assets/thumbs/1-6.webp?url';
import thumb21 from '../../../../assets/thumbs/2-1.webp?url';
import thumb22 from '../../../../assets/thumbs/2-2.webp?url';
import thumb23 from '../../../../assets/thumbs/2-3.webp?url';
import thumb24 from '../../../../assets/thumbs/2-4.webp?url';
import thumb25 from '../../../../assets/thumbs/2-5.webp?url';
import thumb26 from '../../../../assets/thumbs/2-6.webp?url';
import thumb36 from '../../../../assets/thumbs/3-6.webp?url';
import thumb41 from '../../../../assets/thumbs/4-1.webp?url';
import thumb42 from '../../../../assets/thumbs/4-2.webp?url';
import thumb43 from '../../../../assets/thumbs/4-3.webp?url';
import thumb44 from '../../../../assets/thumbs/4-4.webp?url';
import thumb45 from '../../../../assets/thumbs/4-5.webp?url';
import thumb46 from '../../../../assets/thumbs/4-6.webp?url';
import thumb51 from '../../../../assets/thumbs/5-1.webp?url';
import thumb52 from '../../../../assets/thumbs/5-2.webp?url';
import thumb53 from '../../../../assets/thumbs/5-3.webp?url';
import thumb54 from '../../../../assets/thumbs/5-4.webp?url';
import thumb55 from '../../../../assets/thumbs/5-5.webp?url';
import thumb56 from '../../../../assets/thumbs/5-6.webp?url';

/**
 * 有新店面的關卡，選關和今日菜單的縮圖就是那間店本身（問題 25）。
 * 店面模型進關才下載（ADR-0057），選關時為了拍縮圖把每一間都抓下來不划算，
 * 所以先用 tools/thumbs/make-thumbs.mjs 把新店面拍成小圖放著；店面改了就重跑那一支。
 * 還沒換新店面的關卡照舊用基本模型即時拍小場景（scene/diorama.ts）。
 * 名單要和 model/view.ts 的 SHOP_LEVELS 一樣，tests/unit/play/shop-thumbs.test.ts 擋著。
 */
export const SHOP_THUMBS: Readonly<Record<string, string>> = {
  '1-1': thumb11,
  '1-2': thumb12,
  '1-3': thumb13,
  '1-4': thumb14,
  '1-5': thumb15,
  '1-6': thumb16,
  '2-1': thumb21,
  '2-2': thumb22,
  '2-3': thumb23,
  '2-4': thumb24,
  '2-5': thumb25,
  '2-6': thumb26,
  '3-6': thumb36,
  '4-1': thumb41,
  '4-2': thumb42,
  '4-3': thumb43,
  '4-4': thumb44,
  '4-5': thumb45,
  '4-6': thumb46,
  '5-1': thumb51,
  '5-2': thumb52,
  '5-3': thumb53,
  '5-4': thumb54,
  '5-5': thumb55,
  '5-6': thumb56,
};
