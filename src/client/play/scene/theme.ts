import dolls from '../../../../assets/glb/characters/dolls.json' with { type: 'json' };
import dollsUrl from '../../../../assets/glb/characters/dolls-lite.glb?url';
import dining from '../../../../assets/glb/dining/dining.json' with { type: 'json' };
import diningUrl from '../../../../assets/glb/dining/dining-lite.glb?url';
import guests from '../../../../assets/glb/guests/guests.json' with { type: 'json' };
import guestsUrl from '../../../../assets/glb/guests/guests-lite.glb?url';
import foods from '../../../../assets/glb/ingredients/foods.json' with { type: 'json' };
import foodsUrl from '../../../../assets/glb/ingredients/foods-lite.glb?url';
import fillersUrl from '../../../../assets/glb/shops/fillers.glb?url';
import shops from '../../../../assets/glb/shops/shops.json' with { type: 'json' };
import shopsUrl from '../../../../assets/glb/shops/shops-lite.glb?url';
import toolsUrl from '../../../../assets/glb/shops/tools.glb?url';
import tools from '../../../../assets/glb/shops/tools.json' with { type: 'json' };
import type { LevelDef } from '../../../shared/levels/types.ts';
import { glbLoader, readParts } from './assets.ts';
import type { Kit, Part } from './kit.ts';
import { isLonger, STRETCH } from './shop-stretch.ts';
import { type Book, type DollBook, type GuestBook, type ShopPlan, Theme } from './theme-model.ts';

/**
 * 新一套模型（店面、公仔、豆豆客人、桌椅、食物）的檔案。
 * 只有清單上的關卡會用到，進那一關才下載，不算在首次載入裡。
 */

const plans = shops.shops as unknown as Readonly<Record<string, ShopPlan>>;

let parts: Promise<Part[][]> | null = null;
const files = [shopsUrl, diningUrl, foodsUrl, dollsUrl, guestsUrl, fillersUrl, toolsUrl];
/** 七個檔案一起下載；失敗了下次再試 */
function download(): Promise<Part[][]> {
  if (!parts) {
    const loader = glbLoader();
    parts = Promise.all(files.map((url) => readParts(url, loader)));
    parts.catch(() => {
      parts = null;
    });
  }
  return parts;
}

/** 這一關的新店面。地圖和店面對不起來就不用，免得牆蓋在走道上 */
export async function loadTheme(base: Kit, level: LevelDef): Promise<Theme | null> {
  const plan = plans[level.id];
  if (!plan) return null;
  const longer = STRETCH[level.id];
  const fits =
    plan.map.join('\n') === level.map.join('\n') || (longer && isLonger(plan.map, level.map, longer));
  if (!fits) return null;
  const [shop, hall, food, doll, guest, fill, tool] = await download();
  return new Theme(base, level.id, plan, {
    shop: { parts: shop!, book: shops as unknown as Book },
    fillers: { parts: fill!, book: shops as unknown as Book },
    tools: { parts: tool!, book: tools as unknown as Book },
    dining: { parts: hall!, book: dining as unknown as Book },
    foods: { parts: food!, book: foods as unknown as Book },
    dolls: { parts: doll!, book: dolls as unknown as DollBook },
    guests: { parts: guest!, book: guests as unknown as GuestBook },
  });
}
