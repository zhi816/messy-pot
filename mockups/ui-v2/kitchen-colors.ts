/** 廚房配色的試驗：只在樣張換色票，不動 src 與模型檔。now = 目前遊戲的顏色 */
export type KitchenLook = 'now' | 'calm';
export const KITCHENS: Record<KitchenLook, { bg?: string; light?: string; pal: Record<string, string> } | null> = {
  now: null,
  calm: {
    bg: '#e9e2d2',
    light: '#fff3e2',
    pal: {
      floorA: '#f6eedd',
      floorB: '#d6dfcd',
      wall: '#f6ecd9',
      wainscot: '#b9c9b4',
      wainTop: '#a3b79f',
      cab: '#a9c0cc',
      cabDoor: '#bfd1da',
      top: '#e5bb8a',
      woodDark: '#b98d62',
      stove: '#7d93a0',
      awning: '#d97e5c',
      bin: '#a9bca4',
      binLid: '#8ea58c',
      jar1: '#e5a184',
    },
  },
};
