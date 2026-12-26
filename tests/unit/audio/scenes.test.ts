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
/** 分頁切到背景、切回來 */
let tab: (state: 'hidden' | 'visible') => void;
let context: FakeContext | null = null;
/** 這支手機存下來的東西 */
let saved: Map<string, string>;
const KEY = 'messy-pot/audio';
/** 重新打開遊戲 */
const reopen = () => {
  audio.dispose();
  songs = [];
  loads = [];
  context = null;
  audio = createAudio();
};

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
  constructor() {
    context = this;
  }
  state = 'running';
  currentTime = 0;
  sampleRate = 100;
  destination = node();
  createGain = node;
  createBiquadFilter = node;
  createDynamicsCompressor = node;
  createWaveShaper = node;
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
  resume = async () => {
    this.state = 'running';
  };
  suspend = async () => {
    this.state = 'suspended';
  };
  close = async () => {};
}

const settle = () => new Promise((done) => setTimeout(done, 5));
const playing = () => songs.filter((s) => !s.stopped).map((s) => s.file);

beforeEach(() => {
  songs = [];
  loads = [];
  vi.stubGlobal('AudioContext', FakeContext);
  saved = new Map();
  vi.stubGlobal('localStorage', {
    getItem: (k: string) => saved.get(k) ?? null,
    setItem: (k: string, v: string) => saved.set(k, v),
  });
  context = null;
  let changed = () => {};
  const page = {
    visibilityState: 'visible',
    addEventListener: (_: string, listener: () => void) => {
      changed = listener;
    },
    removeEventListener() {},
  };
  vi.stubGlobal('document', page);
  tab = (state) => {
    page.visibilityState = state;
    changed();
  };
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
  it('新玩家音樂和音效都開著；碰畫面之前沒有聲音裝置、不下載，碰了就放大廳的曲子', async () => {
    audio.scene('lobby');
    await settle();
    expect(audio.settings.value).toEqual({ music: 0.45, sfx: 0.6 });
    expect(context).toBeNull();
    expect(loads).toEqual([]);
    audio.unlock();
    await settle();
    expect(playing()).toEqual(['lobby.m4a']);
  });

  it('舊存檔音樂是 0 的，打開一次，音效照舊', () => {
    saved.set(KEY, JSON.stringify({ music: 0, sfx: 0.35 }));
    reopen();
    expect(audio.settings.value).toEqual({ music: 0.45, sfx: 0.35 });
    expect(JSON.parse(saved.get(KEY)!)).toEqual({ music: 0.45, sfx: 0.35, v: 2 });
  });

  it('舊存檔音樂本來就開著的，音量不動', () => {
    saved.set(KEY, JSON.stringify({ music: 0.8, sfx: 0 }));
    reopen();
    expect(audio.settings.value).toEqual({ music: 0.8, sfx: 0 });
    expect(JSON.parse(saved.get(KEY)!)).toEqual({ music: 0.8, sfx: 0, v: 2 });
  });

  for (const [from, before] of [
    ['新玩家', null],
    ['舊玩家', JSON.stringify({ music: 0, sfx: 0.6 })],
  ] as const) {
    it(`${from}自己關掉音樂，重開、再重開都還是關的`, async () => {
      if (before) saved.set(KEY, before);
      reopen();
      audio.set({ music: 0 });
      for (let i = 0; i < 2; i++) {
        reopen();
        audio.scene('lobby');
        audio.unlock();
        await settle();
        expect(audio.settings.value.music).toBe(0);
        expect(loads).toEqual([]);
        expect(playing()).toEqual([]);
      }
    });
  }

  it('在大廳按開馬上放大廳的曲子，按關就停', async () => {
    audio.set({ music: 0 });
    audio.scene('lobby');
    audio.unlock();
    audio.set({ music: 0.45 });
    await settle();
    expect(playing()).toEqual(['lobby.m4a']);
    audio.set({ music: 0 });
    expect(playing()).toEqual([]);
  });

  it('關卡中途按開，放的是那家店的曲子', async () => {
    audio.set({ music: 0 });
    audio.unlock();
    audio.scene('kitchen', 'bay-buffet');
    audio.set({ music: 0.45 });
    await settle();
    expect(playing()).toEqual(['bay-buffet.m4a']);
  });

  it('在暫停畫面打開音樂，馬上聽得到；沒去動它就不出聲', async () => {
    audio.set({ music: 0 });
    audio.unlock();
    audio.scene('kitchen', 'corner-pizza');
    audio.hold(true);
    await settle();
    expect(playing()).toEqual([]);
    audio.set({ music: 0.45 });
    await settle();
    expect(playing()).toEqual(['corner-pizza.m4a']);
    audio.set({ music: 0 });
    expect(playing()).toEqual([]);
  });

  it('音樂和音效分開：關一個不影響另一個', () => {
    audio.set({ music: 0.45 });
    expect(audio.settings.value).toEqual({ music: 0.45, sfx: 0.6 });
    audio.set({ sfx: 0 });
    expect(audio.settings.value).toEqual({ music: 0.45, sfx: 0 });
    audio.set({ music: 0, sfx: 0.6 });
    expect(audio.settings.value).toEqual({ music: 0, sfx: 0.6 });
  });

  const open = LEVELS.filter((l) => !isSoon(l.id));
  const song: Readonly<Record<string, string>> = { '4': 'corner-pizza', '5': 'bay-buffet' };
  for (const level of open) {
    it(`${level.id}：主曲、暫停、切到背景、最後 30 秒快版、回大廳`, async () => {
      const name = song[level.id[0]!] ?? level.venue;
      audio.set({ music: 0.45 });
      audio.unlock();
      audio.scene('lobby');
      await settle();
      audio.scene('kitchen', level.venue);
      await settle();
      expect(playing()).toEqual([`${name}.m4a`]);
      audio.hold(true);
      expect(playing()).toEqual([]);
      audio.hold(false);
      await settle();
      expect(playing()).toEqual([`${name}.m4a`]);
      // 切到背景整個聲音裝置停住，回來接著播
      tab('hidden');
      expect(context!.state).toBe('suspended');
      tab('visible');
      expect(context!.state).toBe('running');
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
