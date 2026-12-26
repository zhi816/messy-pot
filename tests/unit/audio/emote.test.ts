import { describe, expect, it } from 'vitest';
import {
  EMOTE_CAST,
  EMOTE_DUCK,
  EMOTE_LINES,
  EmoteGate,
  emoteDuration,
  playEmote,
} from '../../../src/client/audio/emote.ts';
import { EntranceAudioGate, WARN_DUCK_SEC } from '../../../src/client/audio/gate.ts';
import type { Voice } from '../../../src/client/audio/voices.ts';
import { EMOTES } from '../../../src/client/play/model/hud.ts';
import { CHARACTERS } from '../../../src/client/play/model/looks.ts';
import { EMOTES as EMOTE_COUNT } from '../../../src/shared/protocol.ts';

describe('喊話的聲音（測試版人聲，宇判 70 分先用，之後換正式版）', () => {
  it('角色和句子的編號跟畫面上的一樣', () => {
    expect(EMOTE_CAST.map((c) => c.id)).toEqual(CHARACTERS.map((c) => c.id));
    expect(EMOTE_CAST).toHaveLength(8);
    expect(EMOTE_LINES).toHaveLength(EMOTES.length);
    expect(EMOTE_LINES).toHaveLength(EMOTE_COUNT);
  });

  it('每個角色一條自己的音軌，六句切片齊全', () => {
    expect(new Set(EMOTE_CAST.map((c) => c.url)).size).toBe(8);
    for (const c of EMOTE_CAST) {
      expect(c.slices).toHaveLength(6);
      for (const d of c.slices) {
        expect(d).toBeGreaterThan(0.5);
        expect(d).toBeLessThan(1.35);
      }
    }
  });

  it('認不得的角色用第一個角色，認不得的句子長度 0 且不出聲', () => {
    expect(emoteDuration(99, 0)).toBe(emoteDuration(1, 0));
    expect(emoteDuration(0, 0)).toBe(emoteDuration(1, 0));
    expect(emoteDuration(1, 99)).toBe(0);
    const ctx = { currentTime: 0 } as unknown as BaseAudioContext;
    expect(() =>
      playEmote({ ctx, out: {} as AudioNode, t: 0, gain: 1 } satisfies Voice, 1, 99),
    ).not.toThrow();
  });

  it('快燒焦了比抱歉急：更快、更大聲、更短', () => {
    const [urgent, sorry] = [EMOTE_LINES[2]!, EMOTE_LINES[5]!];
    expect(urgent.tempo).toBeGreaterThan(sorry.tempo);
    expect(urgent.gain).toBeGreaterThan(sorry.gain);
    for (let who = 1; who <= 8; who++) {
      expect(emoteDuration(who, 2)).toBeLessThan(emoteDuration(who, 5));
    }
  });
});

describe('很多人一起喊', () => {
  it('一個比一個小聲，第四個不出聲，唸完就恢復', () => {
    const gate = new EmoteGate();
    const first = gate.decide(0, 0.5, false);
    const second = gate.decide(0.1, 0.5, false);
    const third = gate.decide(0.2, 0.5, false);
    expect(first).toBe(1);
    expect(second).toBeLessThan(first);
    expect(third).toBeLessThan(second);
    expect(gate.decide(0.3, 0.5, false)).toBe(0);
    expect(gate.decide(1, 0.5, false)).toBe(1);
  });

  it('警告聲剛響過時讓開', () => {
    expect(new EmoteGate().decide(0, 0.5, true)).toBe(EMOTE_DUCK);
    const entrance = new EntranceAudioGate();
    expect(entrance.warning(0)).toBe(false);
    entrance.decide({ e: 'warn', k: 1 }, 10);
    expect(entrance.warning(10.5)).toBe(true);
    expect(entrance.warning(10 + WARN_DUCK_SEC + 0.01)).toBe(false);
  });
});
