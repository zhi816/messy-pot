/**
 * 「加到主畫面」的教學要教哪一種（docs/decisions/0050-home-screen.md）。
 * 網頁在 iPhone 上不能自己叫全螢幕，也不能幫人按「加入主畫面」，只能教。
 */
export type HomeGuide =
  /** 用不到：電腦、已經從主畫面的圖示打開 */
  | { how: 'none' }
  /** iPhone、iPad 的瀏覽器。from 是分享藏在哪裡 */
  | { how: 'apple'; from: ShareAt }
  /** Messenger 這類 App 自己的瀏覽器：多半沒有「加入主畫面」，先換到真正的瀏覽器 */
  | { how: 'move'; to: 'Safari' | 'Chrome' }
  /** Android：瀏覽器給一鍵安裝就用一鍵，沒有就教選單 */
  | { how: 'android' };

/**
 * menu：網址左邊的 ≡ 裡（iOS 27 直的）；more：右下角的 ⋯ 裡（iOS 26 直的）；
 * bar：分享圖示直接看得到（橫的、舊版、把網址列放在上面的人）
 */
export type ShareAt = 'menu' | 'more' | 'bar';

export interface Device {
  ua: string;
  /** 已經是從圖示打開的 */
  standalone: boolean;
  touchPoints: number;
}

/** 常見 App 內建瀏覽器會在 UA 裡留名字 */
const IN_APP =
  /FBAN|FBAV|FB_IAB|FBIOS|Messenger|Instagram|\bLine\/|MicroMessenger|Discord|Twitter|TikTok|musical_ly|BytedanceWebview|Snapchat|Telegram/i;

export function homeGuide({ ua, standalone, touchPoints }: Device, portrait: boolean): HomeGuide {
  if (standalone) return { how: 'none' };
  // 新的 iPad 說自己是 Mac，只能從觸控點數分出來
  const apple = /iPhone|iPod|iPad/.test(ua) || (/Macintosh/.test(ua) && touchPoints > 1);
  if (apple) {
    // 每個能當瀏覽器用的（Safari、Chrome、Firefox、Edge）都會寫 Safari/；App 裡的網頁畫面沒有
    if (IN_APP.test(ua) || !/Safari\//.test(ua)) return { how: 'move', to: 'Safari' };
    const version = Number(/Version\/(\d+)/.exec(ua)?.[1] ?? 0);
    const phone = /iPhone|iPod/.test(ua);
    const from: ShareAt = !phone || !portrait || version < 26 ? 'bar' : version === 26 ? 'more' : 'menu';
    return { how: 'apple', from };
  }
  if (/Android/.test(ua)) {
    if (IN_APP.test(ua) || /; wv\)/.test(ua)) return { how: 'move', to: 'Chrome' };
    return { how: 'android' };
  }
  return { how: 'none' };
}
