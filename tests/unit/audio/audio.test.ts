import { describe, expect, it } from 'vitest';
import { loudness, SFX_NAMES, sfxFor } from '../../../src/client/audio/sfx.ts';
import { KITCHEN, LOBBY, notesAt, SONG_STEPS } from '../../../src/client/audio/song.ts';
import { LEVELS } from '../../../src/shared/levels/index.ts';
import type { GameEvent } from '../../../src/shared/protocol.ts';
import { play } from '../../helpers/play.ts';

describe('音效', () => {
  it('遊戲會發出的每種事件都有聲音', () => {
    const seen = new Map<string, GameEvent>();
    for (const level of LEVELS) for (const e of play(level, 3).events) seen.set(e.e, e);
    expect(seen.size).toBeGreaterThan(8);
    for (const e of seen.values()) expect(SFX_NAMES, e.e).toContain(sfxFor(e));
    for (const e of ['fire', 'out', 'miss', 'leave', 'warn', 'rush', 'burnt', 'trash']) {
      expect(sfxFor({ k: 0, e })).toBe(e);
    }
    expect(sfxFor({ k: 0, e: 'constructor' })).toBeNull();
  }, 60_000);

  it('隊友的小動作放小聲，做不到的提示只有自己聽到', () => {
    expect(loudness('take', true)).toBe(1);
    expect(loudness('take', false)).toBeLessThan(0.5);
    expect(loudness('nope', false)).toBe(0);
    expect(loudness('warn', false)).toBe(1);
  });
});

describe.each([
  ['廚房', KITCHEN],
  ['大廳', LOBBY],
])('音樂：%s', (_, song) => {
  it('旋律和和弦小節數相同，音高都在舒服的範圍，音不會超出小節', () => {
    expect(song.lead).toHaveLength(song.chords.length);
    for (const bar of song.lead) {
      for (const [at, n, len] of bar) {
        expect(at).toBeGreaterThanOrEqual(0);
        expect(at + len).toBeLessThanOrEqual(17);
        expect(n).toBeGreaterThanOrEqual(65);
        expect(n).toBeLessThanOrEqual(88);
      }
    }
  });

  it('循環無縫接回開頭；同時發聲數量有上限', () => {
    const steps = SONG_STEPS(song);
    expect(notesAt(song, steps)).toEqual(notesAt(song, 0));
    for (let s = 0; s < steps; s++) expect(notesAt(song, s, true).length).toBeLessThanOrEqual(12);
  });
});
