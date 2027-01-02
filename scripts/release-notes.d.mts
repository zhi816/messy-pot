export interface Release {
  version: string;
  date: string;
  items: { kind: string; text: string }[];
}
/** 把 docs/RELEASES.md 的內容整理成遊戲裡的「更新內容」，新的在前面 */
export function releaseNotes(md: string): Release[];
export function readNotes(): Release[];
/** package.json 的版本 */
export function readVersion(): string;
