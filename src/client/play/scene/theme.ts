import dining from '../../../../assets/glb/dining/dining.json' with { type: 'json' };
import diningUrl from '../../../../assets/glb/dining/dining-lite.glb?url';
import guests from '../../../../assets/glb/guests/guests.json' with { type: 'json' };
import guestsUrl from '../../../../assets/glb/guests/guests-lite.glb?url';
import tablesUrl from '../../../../assets/glb/shops/tables-lite.glb?url';
import toolsUrl from '../../../../assets/glb/shops/tools.glb?url';
import tools from '../../../../assets/glb/shops/tools.json' with { type: 'json' };
import type { LevelDef } from '../../../shared/levels/types.ts';
import { SHOPS, type Shop } from '../shops.ts';
import { glbLoader, readParts } from './assets.ts';
import type { Kit, Part } from './kit.ts';
import { type Book, type GuestBook, type ShopPlan, Theme, withShopPropRepairs } from './theme-model.ts';

/**
 * 新一套模型（店面、豆豆客人、桌椅）的檔案。
 * 只有清單上的關卡會用到，進那一關才下載，不算在首次載入裡。
 * 哪些關有店面、和哪一組共用模型一起載，登記在 ../shops.ts；
 * 每間走自己的 <關卡>-lite.glb 和 <關卡>.json，檔案照名字找。
 */

interface ShopFile {
  book: Book;
  plan: ShopPlan;
  parts: Part[];
}

interface ShopSpec {
  shared: Shop['shared'];
  url: string;
  loadBook: () => Promise<{ default: unknown }>;
}

const SHOP_DIR = '../../../../assets/glb/shops/';
const shopUrls = import.meta.glob<string>('../../../../assets/glb/shops/[0-9]-[0-9]-lite.glb', {
  query: '?url',
  import: 'default',
  eager: true,
});
/** 店面的 JSON 進那一關才下載 */
const shopBooks = import.meta.glob<{ default: unknown }>('../../../../assets/glb/shops/[0-9]-[0-9].json');

function specOf(id: string): ShopSpec | undefined {
  if (!Object.hasOwn(SHOPS, id)) return undefined;
  return {
    shared: SHOPS[id]!.shared,
    url: shopUrls[`${SHOP_DIR}${id}-lite.glb`]!,
    loadBook: shopBooks[`${SHOP_DIR}${id}.json`]!,
  };
}

let sharedParts: Promise<readonly [Part[], Part[]]> | null = null;
let toolsParts: Promise<Part[]> | null = null;
let tablesData: Promise<{ parts: Part[]; book: Book }> | null = null;
const shopCache = new Map<string, Promise<ShopFile>>();

/** 桌椅、客人兩份共用檔案；失敗了下次再試 */
function loadShared(): Promise<readonly [Part[], Part[]]> {
  if (!sharedParts) {
    const loader = glbLoader();
    sharedParts = Promise.all([diningUrl, guestsUrl].map((url) => readParts(url, loader))).then(
      ([d, g]) => [d!, g!] as const,
    );
    sharedParts.catch(() => {
      sharedParts = null;
    });
  }
  return sharedParts;
}

function loadTools(): Promise<Part[]> {
  if (!toolsParts) {
    const loader = glbLoader();
    toolsParts = readParts(toolsUrl, loader);
    toolsParts.catch(() => {
      toolsParts = null;
    });
  }
  return toolsParts;
}

function loadTables(): Promise<{ parts: Part[]; book: Book }> {
  if (!tablesData) {
    const loader = glbLoader();
    tablesData = Promise.all([
      readParts(tablesUrl, loader),
      import('../../../../assets/glb/shops/tables.json', { with: { type: 'json' } }),
    ]).then(([parts, mod]) => ({ parts, book: mod.default as unknown as Book }));
    tablesData.catch(() => {
      tablesData = null;
    });
  }
  return tablesData;
}

function loadShop(id: string, spec: ShopSpec): Promise<ShopFile> {
  let entry = shopCache.get(id);
  if (!entry) {
    const loader = glbLoader();
    entry = Promise.all([readParts(spec.url, loader), spec.loadBook()]).then(([parts, mod]) => {
      const raw = mod.default as unknown as Book & { shops: Readonly<Record<string, ShopPlan>> };
      // 載入時修正：4-4 地板紅線框（問題 50）、重建店面的窯底／食材箱／飲料機（見 theme-model）
      return {
        parts: withShopPropRepairs(id, parts, raw),
        book: raw,
        plan: raw.shops[id]!,
      };
    });
    entry.catch(() => {
      shopCache.delete(id);
    });
    shopCache.set(id, entry);
  }
  return entry;
}

/**
 * 換店並確認新畫面顯示完成後，釋放非本關的店面模型快取。
 * 共用廚具（tools.glb）在 keep 仍有任一間用它的店時保留，一間都沒有就放掉。
 * 共用的桌椅、客人（sharedParts）與大桌（tablesData）保留，避免下次切回重複下載。
 */
export function releaseOtherShops(keepIds: string | ReadonlySet<string> | null): void {
  const keep =
    keepIds === null ? new Set<string>() : typeof keepIds === 'string' ? new Set([keepIds]) : keepIds;
  if (![...keep].some((id) => specOf(id)?.shared === 'tools')) toolsParts = null;
  for (const id of [...shopCache.keys()]) {
    if (!keep.has(id)) shopCache.delete(id);
  }
}

/** 目前仍留在快取裡的店面關卡 ID（供單元測試檢查） */
export function cachedShopIds(): string[] {
  return [...shopCache.keys()];
}

/** 共用桌椅、客人是否仍在快取中（供單元測試檢查） */
export function hasSharedCache(): boolean {
  return sharedParts !== null;
}

/**
 * 只把這一關的店面檔抓進瀏覽器快取，不解開、不佔記憶體：結算時先抓下一關。
 */
export async function preloadShop(id: string): Promise<void> {
  const spec = specOf(id);
  if (!spec) return;
  const urls = [spec.url, diningUrl, guestsUrl, spec.shared === 'tools' ? toolsUrl : tablesUrl];
  await Promise.all(
    urls.map(async (url) => {
      const response = await fetch(url, { priority: 'low' });
      await response.arrayBuffer();
    }),
  );
}

/** 這一關的新店面。地圖和店面對不起來就不用，免得牆蓋在走道上 */
export async function loadTheme(
  base: Kit,
  level: LevelDef,
  step: (done: number, total: number) => void = () => {},
): Promise<Theme | null> {
  // 進度只算模型檔：抓完幾個就報幾個
  let done = 0;
  const total = 4;
  const count = <T>(files: number, loading: Promise<T>): Promise<T> =>
    loading.then((value) => {
      done += files;
      step(done, total);
      return value;
    });
  step(done, total);
  const spec = specOf(level.id);
  if (!spec) return null;
  if (spec.shared === 'tools') {
    const [[hall, guest], tool, shop] = await Promise.all([
      count(2, loadShared()),
      count(1, loadTools()),
      count(1, loadShop(level.id, spec)),
    ]);
    if (!shop.plan || shop.plan.map.join('\n') !== level.map.join('\n')) return null;
    return new Theme(base, level.id, shop.plan, {
      shop: { parts: shop.parts, book: shop.book },
      tools: { parts: tool, book: tools as unknown as Book },
      dining: { parts: hall, book: dining as unknown as Book },
      guests: { parts: guest, book: guests as unknown as GuestBook },
    });
  }
  const [[hall, guest], table, shop] = await Promise.all([
    count(2, loadShared()),
    count(1, loadTables()),
    count(1, loadShop(level.id, spec)),
  ]);
  if (!shop.plan || shop.plan.map.join('\n') !== level.map.join('\n')) return null;
  return new Theme(base, level.id, shop.plan, {
    shop: { parts: shop.parts, book: shop.book },
    dining: { parts: hall, book: dining as unknown as Book },
    tables: table,
    guests: { parts: guest, book: guests as unknown as GuestBook },
  });
}
