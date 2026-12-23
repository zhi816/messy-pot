/** 伺服器位置：預設和網頁同一個網域；分開部署時在建置時設定 VITE_API_ORIGIN。 */
export function apiOrigin(): string {
  const configured = import.meta.env?.VITE_API_ORIGIN as string | undefined;
  return (configured || location.origin).replace(/\/+$/, '');
}

/** open = 從邀請連結進來或剛建立房間：房間若已過期，請伺服器重新打開 */
export function roomUrl(origin: string, code: string, open: boolean): string {
  return `${origin.replace(/^http/, 'ws')}/room/${encodeURIComponent(code)}${open ? '?open=1' : ''}`;
}
