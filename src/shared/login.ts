/**
 * 登入 ID：玩家自己取的名字，換手機時輸入同一個就能找回紀錄。沒有密碼（ADR-0024）：
 * 只有幾位朋友在玩，也不存個資；所以紀錄只會變好、不提供刪除，被別人打對 ID 也弄不壞。
 */
export const LOGIN = { min: 1, max: 12 } as const;

/** 使用者輸入 → 顯示用的寫法：全形轉半形、去掉前後空白，大小寫照原樣。只收中文、英文、數字；不合法回傳 null */
export function parseLogin(input: unknown): string | null {
  if (typeof input !== 'string') return null;
  const id = input.slice(0, 100).normalize('NFKC').trim();
  const length = [...id].length;
  if (length < LOGIN.min || length > LOGIN.max) return null;
  return /^[\p{Script=Han}A-Za-z0-9]+$/u.test(id) ? id : null;
}

/** 比對用的寫法：大小寫不同算同一個 ID */
export const loginKey = (id: string): string => id.toLowerCase();
