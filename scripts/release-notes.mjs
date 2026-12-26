// 把 docs/RELEASES.md 的「更新內容」整理成遊戲裡看的樣子（首頁右下角的版本號點開就是）。
// 只收「新增、修正、調整」；「內部」和其他開頭的行只留在文件裡。問題編號、工作編號、反引號拿掉。
import { readFileSync } from 'node:fs';

const KINDS = ['新增', '修正', '調整'];
const plain = (text) =>
  text
    .replace(/（[^（）]*(?:問題|PR|W)\s*\d[^（）]*）/g, '')
    .replace(/[`*]/g, '')
    .trim();

/** 新的在前面：[{ version, date, items: [{ kind, text }] }] */
export function releaseNotes(md) {
  const part = md.split(/^## /m).find((s) => s.startsWith('更新內容')) ?? '';
  return part
    .split(/^### /m)
    .slice(1)
    .map((block) => {
      const [title = '', ...lines] = block.split('\n');
      const [, version, date] = /^(\d+(?:\.\d+)+)(?:（(.+)）)?/.exec(title.trim()) ?? [];
      const items = lines.flatMap((line) => {
        const [, kind, text] = /^- \*\*(.+?)\*\*：(.+)$/.exec(line.trim()) ?? [];
        return KINDS.includes(kind) ? [{ kind, text: plain(text) }] : [];
      });
      return { version, date: date ?? '', items };
    })
    .filter((r) => r.version && r.items.length > 0);
}

export const readNotes = () =>
  releaseNotes(readFileSync(new URL('../docs/RELEASES.md', import.meta.url), 'utf8'));
export const readVersion = () =>
  JSON.parse(readFileSync(new URL('../package.json', import.meta.url), 'utf8')).version;
