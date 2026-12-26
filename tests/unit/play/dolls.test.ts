import { expect, test } from 'vitest';
import dolls from '../../../assets/glb/characters/dolls.json' with { type: 'json' };
import { CHARACTERS } from '../../../src/client/play/model/looks.ts';
import { LOOK_OPTIONS } from '../../../src/shared/look.ts';

test('每個可以選的角色都有模型資料，選項數量和協定一樣', () => {
  expect(CHARACTERS).toHaveLength(LOOK_OPTIONS.who);
  for (const { id } of CHARACTERS) if (id) expect(Object.keys(dolls.sets), id).toContain(id);
});
