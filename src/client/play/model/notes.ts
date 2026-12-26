/** 建置時從 package.json 和 docs/RELEASES.md 帶進來（vite.config.ts、scripts/release-notes.mjs） */
declare const __VERSION__: string | undefined;
declare const __NOTES__: readonly Release[] | undefined;

export interface Release {
  version: string;
  date: string;
  items: readonly { kind: string; text: string }[];
}

export const VERSION = typeof __VERSION__ === 'undefined' ? '0.0.0' : __VERSION__;
export const NOTES: readonly Release[] = typeof __NOTES__ === 'undefined' ? [] : __NOTES__;
