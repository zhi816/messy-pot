import { afterEach, describe, expect, it, vi } from 'vitest';
import { EMOTE_CAST, EMOTE_LINES, playEmote } from '../../src/client/audio/emote.ts';
import type { Voice } from '../../src/client/audio/voices.ts';
import { EMOTES } from '../../src/client/play/model/hud.ts';
import { CHARACTERS } from '../../src/client/play/model/looks.ts';

/** 表情要出聲（問題 9），而且每個角色聲音不一樣（問題 10）。好不好聽只能用耳朵聽 */
afterEach(() => vi.unstubAllGlobals());

/** 真的呼叫 playEmote，記下抓了哪一條音軌、從第幾秒播多久 */
async function shout(who: number, line: number) {
  const fetched: string[] = [];
  const played: { offset: number; duration: number }[] = [];
  vi.stubGlobal('fetch', async (url: string) => {
    fetched.push(url);
    return { ok: true, arrayBuffer: async () => new ArrayBuffer(8) };
  });
  const node = () => ({ connect: (to: unknown) => to });
  const ctx = {
    currentTime: 0,
    decodeAudioData: async () => ({}),
    createGain: () => ({
      ...node(),
      gain: { setValueAtTime: () => {}, linearRampToValueAtTime: () => {} },
    }),
    createBufferSource: () => ({
      ...node(),
      buffer: null,
      start: (_at: number, offset: number, duration: number) => played.push({ offset, duration }),
    }),
  };
  playEmote({ ctx, out: {}, t: 0, gain: 1 } as unknown as Voice, who, line);
  await vi.waitFor(() => expect(played).toHaveLength(1));
  return { url: fetched[0]!, ...played[0]! };
}

describe('喊話的聲音（問題 9、10）', () => {
  it('八個角色各有一條自己的音軌，六句都有長度', () => {
    expect(EMOTE_CAST.map((c) => c.id)).toEqual(CHARACTERS.map((c) => c.id));
    expect(new Set(EMOTE_CAST.map((c) => c.url)).size).toBe(CHARACTERS.length);
    expect(EMOTE_LINES).toHaveLength(EMOTES.length);
    for (const c of EMOTE_CAST)
      expect(
        c.slices.every((s) => s > 0.2),
        c.id,
      ).toBe(true);
  });

  it('喊一句就真的播出那個角色音軌裡的那一段', async () => {
    const urls = new Set<string>();
    for (let who = 1; who <= CHARACTERS.length; who++) {
      const c = EMOTE_CAST[who - 1]!;
      for (const line of [0, 2, 5]) {
        const heard = await shout(who, line);
        expect(heard.url, `${who}`).toBe(c.url);
        expect(heard.offset).toBeCloseTo(c.slices.slice(0, line).reduce((a, b) => a + b, 0));
        expect(heard.duration).toBe(c.slices[line]);
        urls.add(heard.url);
      }
    }
    expect(urls.size).toBe(CHARACTERS.length);
  });
});
