// 介面用到哪些字：從程式裡的文字和關卡資料收集，給 font-subset.sh 和測試用（tests/unit/font.test.ts）。
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join } from 'node:path';

// play.html 不算：裡面看得到的只有載入畫面，那時遊戲字型還沒下載，本來就用系統字型
const ROOTS = ['src/client', 'src/shared', 'docs/levels/data'];

const files = (path) =>
  statSync(path).isDirectory() ? readdirSync(path).flatMap((name) => files(join(path, name))) : [path];

/** 關卡資料裡只給檢查工具看的說明，不會顯示 */
const notes = (text) => text.replace(/^\s*"(lockedMap|waitShop)":.*$/gm, '');

/** 註解不會出現在畫面上，不必放進字型 */
const visible = (text) => text.replace(/\/\*[\s\S]*?\*\//g, '').replace(/(^|\s)\/\/.*$/gm, '');

export function uiChars() {
  const found = new Set();
  for (let c = 0x20; c < 0x7f; c++) found.add(String.fromCharCode(c));
  for (const file of ROOTS.flatMap(files)) {
    if (!/\.(tsx?|json)$/.test(file)) continue;
    const text = readFileSync(file, 'utf8');
    // 表情符號交給系統字型畫
    for (const c of file.endsWith('.json') ? notes(text) : visible(text)) {
      if (c > '\x7f' && !/\p{Extended_Pictographic}|\p{Cc}|\p{Cf}|\uFE0F/u.test(c)) found.add(c);
    }
  }
  return [...found].sort().join('');
}

if (process.argv[1]?.endsWith('font-chars.mjs')) process.stdout.write(uiChars());
