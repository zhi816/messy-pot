import { expect, test } from 'vitest';
import dolls from '../../../assets/glb/characters/dolls.json' with { type: 'json' };
import { CHARACTERS } from '../../../src/client/play/model/looks.ts';
import { CAST_SIZE } from '../../../src/shared/look.ts';

test('每個可以選的角色都有模型資料，選項數量和協定一樣', () => {
  expect(CHARACTERS).toHaveLength(CAST_SIZE);
  for (const { id } of CHARACTERS) expect(Object.keys(dolls.sets), id).toContain(id);
});
