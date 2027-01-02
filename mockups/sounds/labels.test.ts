import assert from 'node:assert/strict';
import test from 'node:test';
import { SFX_NAMES } from '../../src/client/audio/sfx.ts';
import { SOUND_GROUPS, SOUND_LABELS } from './labels.ts';

test('每個 SFX_NAMES 音效都有中文名稱、說明與有效分組', () => {
  const validGroups = new Set(SOUND_GROUPS.map((g) => g.id));
  const missing: string[] = [];

  for (const name of SFX_NAMES) {
    const meta = SOUND_LABELS[name];
    if (!meta || !meta.label.trim() || !meta.when.trim() || !validGroups.has(meta.group)) {
      missing.push(name);
    }
  }

  assert.deepEqual(missing, [], `以下音效缺少中文名稱或有效分組：${missing.join(', ')}`);
});

test('SOUND_LABELS 沒有多餘的過期鍵值', () => {
  const validNames = new Set<string>(SFX_NAMES);
  const extra = Object.keys(SOUND_LABELS).filter((k) => !validNames.has(k));
  assert.deepEqual(extra, [], `SOUND_LABELS 有不在 SFX_NAMES 裡的鍵：${extra.join(', ')}`);
});
