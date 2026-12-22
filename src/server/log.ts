type Fields = Record<string, string | number | boolean | null | undefined>;

/**
 * 結構化紀錄，給 Workers Logs 查詢用。
 * 紀錄裡不能有個資：不要傳入玩家 ID、登入 ID、密鑰、暱稱、房號、IP。
 */
export function log(level: 'info' | 'warn' | 'error', event: string, fields: Fields = {}): void {
  console[level](JSON.stringify({ event, ...fields }));
}

export const errorText = (err: unknown): string =>
  err instanceof Error ? `${err.name}: ${err.message}` : 'unknown';
