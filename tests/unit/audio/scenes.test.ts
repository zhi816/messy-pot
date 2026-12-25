import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { createAudio, type GameAudio } from '../../../src/client/audio/index.ts';
import { LEVELS } from '../../../src/shared/levels/index.ts';
import { isSoon } from '../../../src/shared/levels/release.ts';

/** 整個聲音系統接起來：哪一關放哪一首、最後 30 秒換快版、離開就停 */

interface Song {
  file: string;
  stopped: boolean;
}
let songs: Song[] = [];
let loads: string[] = [];
let audio: GameAudio;

const param = () => ({ value: 0, setValueAtTime() {}, setTargetAtTime() {} });
const node = () => ({
  connect: (to: unknown) => to,
  disconnect() {},
  gain: param(),
  frequency: param(),
  Q: param(),
  threshold: param(),
  ratio: param(),
});

class FakeContext {
  state = 'running';
  currentTime = 0;
  sampleRate = 100;
  destination = node();
  createGain = node;
  createBiquadFilter = node;
  createDynamicsCompressor = node;
  createBuffer = () => ({ getChannelData: () => new Float32Array(200) });
  createBufferSource = () => {
    let song: Song | null = null;
    const source = {
      ...node(),
      buffer: null as { file?: string } | null,
      start() {
        // 環境聲用的雜訊沒有檔名，不算音樂
        if (!source.buffer?.file) return;
        song = { file: source.buffer.file, stopped: false };
        songs.push(song);
      },
      stop() {
        if (song) song.stopped = true;
      },
    };
    return source;
  };
  decodeAudioData = async (bytes: ArrayBuffer) => ({
    file: new TextDecoder().decode(bytes),
    numberOfChannels: 0,
    sampleRate: 100,
  });
  resume = async () => {};
  suspend = async () => {};
  close = async () => {};
}

const settle = () => new Promise((done) => setTimeout(done, 5));
const playing = () => songs.filter((s) => !s.stopped).map((s) => s.file);

beforeEach(() => {
  songs = [];
  loads = [];
  vi.stubGlobal('AudioContext', FakeContext);
  vi.stubGlobal('document', {
    visibilityState: 'visible',
    addEventListener() {},
    removeEventListener() {},
  });
  vi.stubGlobal('fetch', async (url: string) => {
    const file = url.split('/').at(-1)!.split('?')[0]!;
    loads.push(file);
    return { ok: true, arrayBuffer: async () => new TextEncoder().encode(file).buffer };
  });
  audio = createAudio();
});
afterEach(() => {
  audio.dispose();
  vi.unstubAllGlobals();
});

describe('音樂跟著畫面換', () => {
  it('預設關閉：逛大廳、玩一關都不下載', async () => {
    audio.scene('lobby');
    audio.unlock();
    audio.scene('kitchen', 'corner-pizza');
    audio.scene('rush');
    await settle();
    expect(audio.settings.value.music).toBe(0);
    expect(loads).toEqual([]);
    expect(playing()).toEqual([]);
  });

  it('在大廳按開馬上放大廳的曲子，按關就停', async () => {
    audio.scene('lobby');
    audio.unlock();
    audio.set({ music: 0.45 });
    await settle();
    expect(playing()).toEqual(['lobby.m4a']);
    audio.set({ music: 0 });
    expect(playing()).toEqual([]);
  });

  it('關卡中途按開，放的是那家店的曲子', async () => {
    audio.unlock();
    audio.scene('kitchen', 'bay-buffet');
    audio.set({ music: 0.45 });
    await settle();
    expect(playing()).toEqual(['bay-buffet.m4a']);
  });

  const open = LEVELS.filter((l) => !isSoon(l.id));
  const song: Readonly<Record<string, string>> = { '4': 'corner-pizza', '5': 'bay-buffet' };
  for (const level of open) {
    it(`${level.id}：主曲、最後 30 秒快版、回大廳`, async () => {
      const name = song[level.id[0]!] ?? level.venue;
      audio.set({ music: 0.45 });
      audio.unlock();
      audio.scene('lobby');
      await settle();
      audio.scene('kitchen', level.venue);
      await settle();
      expect(playing()).toEqual([`${name}.m4a`]);
      audio.scene('rush');
      expect(playing()).toEqual([`${name}-rush.m4a`]);
      // 有人進出或暫停時房間會更新，不要退回主曲
      audio.scene('kitchen', level.venue);
      expect(playing()).toEqual([`${name}-rush.m4a`]);
      audio.scene('lobby');
      await settle();
      expect(playing()).toEqual(['lobby.m4a']);
    });
  }
});
