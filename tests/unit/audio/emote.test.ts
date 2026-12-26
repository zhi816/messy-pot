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

/** 只記下建了幾個振盪器、音高多少，夠用來比較誰和誰不一樣 */
function record(who: number, line: number): string {
  const log: string[] = [];
  const param = (name: string) => ({
    set value(v: number) {
      log.push(`${name}=${v.toFixed(1)}`);
    },
    setValueAtTime: (v: number) => log.push(`${name}@${v.toFixed(1)}`),
    exponentialRampToValueAtTime: (v: number) => log.push(`${name}>${v.toFixed(1)}`),
  });
  const node = () => ({
    connect: (to: unknown) => to,
    start() {},
    stop() {},
    type: '',
    loop: false,
    buffer: null,
    frequency: param('f'),
    gain: param('g'),
    Q: param('q'),
  });
  const ctx = {
    sampleRate: 100,
    createOscillator: node,
    createGain: node,
    createBiquadFilter: node,
    createBufferSource: node,
    createBuffer: () => ({ getChannelData: () => new Float32Array(100) }),
  } as unknown as BaseAudioContext;
  playEmote({ ctx, out: node() as unknown as AudioNode, t: 0, gain: 1 } satisfies Voice, who, line);
  return log.join(' ');
}

describe('喊話的聲音', () => {
  it('角色和句子的編號跟畫面上的一樣', () => {
    expect(EMOTE_CAST.map((c) => c.id)).toEqual(CHARACTERS.map((c) => c.id));
    expect(EMOTE_CAST).toHaveLength(8);
    expect(EMOTE_LINES).toHaveLength(EMOTES.length);
    expect(EMOTE_LINES).toHaveLength(EMOTE_COUNT);
  });

  it('每一句大約半秒', () => {
    for (let who = 1; who <= EMOTE_CAST.length; who++) {
      for (let line = 0; line < EMOTE_LINES.length; line++) {
        const d = emoteDuration(who, line);
        expect(d).toBeGreaterThan(0.35);
        expect(d).toBeLessThan(0.65);
      }
    }
  });

  it('同一句話八個角色各不相同，同一個角色六句也各不相同', () => {
    const all = EMOTE_CAST.flatMap((_, i) => EMOTE_LINES.map((_line, line) => record(i + 1, line)));
    expect(new Set(all).size).toBe(all.length);
  });

  it('認不得的角色用第一個角色的聲音，認不得的句子不出聲', () => {
    expect(record(99, 0)).toBe(record(1, 0));
    expect(record(0, 0)).toBe(record(1, 0));
    expect(record(1, 99)).toBe('');
  });

  it('快燒焦了比抱歉急：音節多、唸得密', () => {
    const [urgent, sorry] = [EMOTE_LINES[2]!, EMOTE_LINES[5]!];
    expect(urgent.syllables.length).toBeGreaterThan(sorry.syllables.length);
    expect(urgent.gain).toBeGreaterThan(sorry.gain);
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
