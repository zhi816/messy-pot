/**
 * 有新店面的關卡，一關一筆。新增一間店在這裡加一行，素材照名字放，其他名單都從這裡算：
 * assets/glb/shops/<關>-lite.glb、<關>.json，assets/thumbs/<關>.webp。
 * 這裡不匯入任何素材，Node 直接讀得到（tools/thumbs/make-thumbs.mjs 用它）。
 * 哪幾關開放是另一份（src/shared/levels/release.ts，伺服器也要讀）。
 */
export interface Shop {
  /**
   * 和哪一組共用模型一起載：tools 是共用廚具 tools.glb，tables 是大桌 tables-lite.glb。
   * 不等於關卡是不是雙畫面：1-4、2-5 有兩個畫面，用的是 tools。
   */
  shared: 'tools' | 'tables';
  /** 下載失敗或地圖不符時退回簡單畫面，不擋遊玩（1、2 主題重設計的店）；沒寫的停在「再試一次」 */
  fallback?: true;
}

export const SHOPS: Readonly<Record<string, Shop>> = {
  '1-1': { shared: 'tools', fallback: true },
  '1-2': { shared: 'tools', fallback: true },
  '1-3': { shared: 'tools', fallback: true },
  '1-4': { shared: 'tools', fallback: true },
  '1-5': { shared: 'tables', fallback: true },
  '1-6': { shared: 'tables', fallback: true },
  '2-1': { shared: 'tools', fallback: true },
  '2-2': { shared: 'tools', fallback: true },
  '2-3': { shared: 'tools', fallback: true },
  '2-4': { shared: 'tools', fallback: true },
  '2-5': { shared: 'tools', fallback: true },
  '2-6': { shared: 'tables', fallback: true },
  '3-6': { shared: 'tables' },
  '4-1': { shared: 'tools' },
  '4-2': { shared: 'tools' },
  '4-3': { shared: 'tools' },
  '4-4': { shared: 'tools' },
  '4-5': { shared: 'tables' },
  '4-6': { shared: 'tables' },
  '5-1': { shared: 'tools' },
  '5-2': { shared: 'tools' },
  '5-3': { shared: 'tools' },
  '5-4': { shared: 'tools' },
  '5-5': { shared: 'tables' },
  '5-6': { shared: 'tables' },
};

export const SHOP_LEVELS: ReadonlySet<string> = new Set(Object.keys(SHOPS));

export const FALLBACK_SHOPS: ReadonlySet<string> = new Set(
  Object.keys(SHOPS).filter((id) => SHOPS[id]!.fallback),
);
