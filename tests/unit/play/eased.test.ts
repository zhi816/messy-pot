import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';

const result = readFileSync(new URL('../../../src/client/play/ui/result.tsx', import.meta.url), 'utf8');

describe('門檻有降，結帳單說一聲（試玩問題 37）', () => {
  it('畫面上只有伺服器說有降時才寫', () => {
    expect(result).toMatch(/\{r\.eased && <p class="eased">有人斷線/);
  });
});
