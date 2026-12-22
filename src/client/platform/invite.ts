import type { Platform, ShareResult } from '../contract.ts';
import { roomFromPath } from '../net/seat-store.ts';

const TITLE = '一鍋亂';
const TEXT = '廚房快失控了，快來幫忙！點連結直接進房。';

export interface InviteParts {
  location: () => Pick<Location, 'origin' | 'pathname' | 'search' | 'hash'>;
  replaceUrl: (url: string) => void;
  navigator: () => Partial<Pick<Navigator, 'share' | 'canShare' | 'clipboard'>>;
  /** 舊方法：選取一段文字再執行複製指令 */
  legacyCopy: (text: string) => boolean;
}

/** 有些內建瀏覽器沒有 clipboard API，或不給權限；execCommand 雖然舊，但到處都能用 */
export function browserLegacyCopy(text: string): boolean {
  const box = document.createElement('textarea');
  box.value = text;
  box.readOnly = true; // 不要彈出鍵盤
  box.style.cssText = 'position:fixed;top:0;left:0;opacity:0;font-size:16px';
  document.body.append(box);
  try {
    box.select();
    box.setSelectionRange(0, text.length); // iOS 的 select() 不一定選得到
    return document.execCommand('copy');
  } catch {
    return false;
  } finally {
    box.remove();
  }
}

export function createInvite(parts: InviteParts): Platform['invite'] {
  // 從房號重新組出連結，不從目前網址複製：網址的 # 後面有座位憑證，不能分享出去
  const link = (code: string) => `${parts.location().origin}/r/${code}`;

  const copy = async (text: string): Promise<ShareResult> => {
    try {
      const { clipboard } = parts.navigator();
      if (clipboard) {
        await clipboard.writeText(text);
        return 'copied';
      }
    } catch {
      // 沒有權限：改用舊方法
    }
    return parts.legacyCopy(text) ? 'copied' : 'failed';
  };

  return {
    link,
    async share(code) {
      const url = link(code);
      const data = { title: TITLE, text: TEXT, url };
      const nav = parts.navigator();
      if (nav.share && (nav.canShare?.(data) ?? true)) {
        try {
          await nav.share(data);
          return 'shared';
        } catch (error) {
          if ((error as { name?: string } | null)?.name === 'AbortError') return 'cancelled';
        }
      }
      return copy(url);
    },
    roomFromUrl: () => roomFromPath(parts.location().pathname),
    setUrl(code) {
      const at = parts.location();
      // 同一個房間要留著 # 後面的座位憑證，重新整理才回得到原座位；換房或離開就丟掉
      const hash = code !== null && roomFromPath(at.pathname) === code ? at.hash : '';
      const url = `${code === null ? '/' : `/r/${code}`}${at.search}${hash}`;
      if (url === at.pathname + at.search + at.hash) return;
      try {
        parts.replaceUrl(url);
      } catch {
        // Safari 短時間改太多次會拒絕；網址沒更新不影響遊戲
      }
    },
  };
}
