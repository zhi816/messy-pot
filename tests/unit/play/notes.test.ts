import { expect, it } from 'vitest';
import { readNotes, readVersion, releaseNotes } from '../../../scripts/release-notes.mjs';

it('首頁的版本在更新內容裡，而且是最新的一筆', () => {
  const notes = readNotes();
  expect(notes[0]?.version).toBe(readVersion());
  expect(notes.map((r) => r.version)).toContain('0.1.0');
});

it('遊戲裡只看得到玩家用得到的字：沒有工作編號、反引號、檔名', () => {
  for (const r of readNotes())
    for (const { text } of r.items)
      expect(text, r.version).not.toMatch(/`|\*|問題 \d|\bW\d|\.(json|glb|ts|webmanifest)\b/);
});

it('「內部」的行不收，只有內部的版本整筆不出現', () => {
  const md = [
    '## 總表',
    '### 9.9.9（不是更新內容）',
    '- **新增**：不該出現',
    '## 更新內容',
    '### 0.2.0（2027-01-02）',
    '- **新增**：`4-1` 換新店面（問題 3、W12）（很大）',
    '- **內部**：拆檔案',
    '### 0.1.9（2027-01-01）',
    '- **內部**：只有內部',
  ].join('\n');
  expect(releaseNotes(md)).toEqual([
    { version: '0.2.0', date: '2027-01-02', items: [{ kind: '新增', text: '4-1 換新店面（很大）' }] },
  ]);
});
