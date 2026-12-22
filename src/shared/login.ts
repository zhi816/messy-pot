/**
 * 登入 ID：玩家自己取的名字，換手機時輸入同一個就能找回紀錄。沒有密碼（ADR-0024）：
 * 只有幾位朋友在玩，也不存個資；所以紀錄只會變好、不提供刪除，被別人打對 ID 也弄不壞。
 */
export const LOGIN = { min: 2, max: 16 } as const;

/** 使用者輸入 → 標準寫法：全形轉半形、不分大小寫、去掉空白。只收文字、數字、- 和 _；不合法回傳 null */
export function parseLogin(input: unknown): string | null {
  if (typeof input !== 'string') return null;
  const id = input.slice(0, 100).normalize('NFKC').toLowerCase().replace(/\s+/g, '');
  const length = [...id].length;
  if (length < LOGIN.min || length > LOGIN.max) return null;
  return /^[\p{L}\p{M}\p{N}_-]+$/u.test(id) ? id : null;
}
