import { existsSync, readdirSync, statSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { createMusic, nextBeat, PAD, smoothSeam } from '../../../src/client/audio/music.ts';
import { TRACKS, type TrackSet } from '../../../src/client/audio/tracks.ts';
import { LEVELS } from '../../../src/shared/levels/index.ts';

const DIR = resolve('assets/music');

describe('曲目表', () => {
  it('每個場地都有主曲和快版，快版比較快，大廳有自己的一首', () => {
    expect(TRACKS.lobby.main.url).toContain('lobby');
    for (const venue of new Set(LEVELS.map((l) => l.venue))) {
      const { main, rush } = TRACKS[venue];
      expect(main.url, venue).toContain(`${venue}.m4a`);
      expect(rush?.url, venue).toContain(`${venue}-rush.m4a`);
      expect(rush!.bpm, venue).toBeGreaterThan(main.bpm);
    }
  });

  it('檔案和曲目表一一對應，單首不超過 1 MB', () => {
    const names = Object.entries(TRACKS).flatMap(([id, t]) =>
      t.rush ? [`${id}.m4a`, `${id}-rush.m4a`] : [`${id}.m4a`],
    );
    expect(readdirSync(DIR).sort()).toEqual(names.sort());
    for (const name of names) {
      expect(existsSync(resolve(DIR, name)), name).toBe(true);
      expect(statSync(resolve(DIR, name)).size, name).toBeLessThan(1024 * 1024);
    }
  });
});

describe('接點', () => {
  it('對到下一個整拍，剛好在拍上就用這一拍', () => {
    expect(nextBeat(10, 120, 10.6)).toBeCloseTo(11);
    expect(nextBeat(10, 120, 11)).toBeCloseTo(11);
    expect(nextBeat(10, 120, 9)).toBeCloseTo(10);
  });

  it('循環最後一個取樣等於開頭前一個取樣，接回去波形連續', () => {
    const rate = 1000;
    const loop = 1;
    const data = Float32Array.from({ length: 1500 }, (_, i) => i / 1500);
    const before = data.slice();
    smoothSeam(data, rate, loop);
    const start = PAD * rate;
    const end = start + loop * rate;
    expect(data[end - 1]).toBeCloseTo(before[start - 1]!);
    // 只動接點前的 30 毫秒
    expect(data.slice(0, end - 30)).toEqual(before.slice(0, end - 30));
    expect(data.slice(end)).toEqual(before.slice(end));
  });
});

const A: TrackSet = {
  main: { url: 'a', loop: 8, bpm: 120 },
  rush: { url: 'a-rush', loop: 4, bpm: 150 },
};
const B: TrackSet = { main: { url: 'b', loop: 8, bpm: 100 } };

interface FakeSource {
  buffer: { url: string } | null;
  loop: boolean;
  loopStart: number;
  loopEnd: number;
  startedAt: number;
  offset: number;
  stoppedAt: number | null;
}

/** 只有音樂用得到的那幾樣 */
function setup(fail: ReadonlySet<string> = new Set()) {
  const sources: FakeSource[] = [];
  const loads: string[] = [];
  const param = () => ({ setValueAtTime() {}, setTargetAtTime() {} });
  const node = { connect: (to: unknown) => to, disconnect() {} };
  const ctx = {
    currentTime: 0,
    createGain: () => ({ ...node, gain: param() }),
    createBufferSource: () => {
      const s = {
        ...node,
        buffer: null,
        loop: false,
        loopStart: 0,
        loopEnd: 0,
        startedAt: -1,
        offset: -1,
        stoppedAt: null as number | null,
        start(at: number, offset: number) {
          s.startedAt = at;
          s.offset = offset;
        },
        stop(at: number) {
          s.stoppedAt = at;
        },
      };
      sources.push(s);
      return s;
    },
    decodeAudioData: async (bytes: ArrayBuffer) => ({
      url: new TextDecoder().decode(bytes),
      numberOfChannels: 0,
      sampleRate: 1000,
    }),
  };
  const music = createMusic(ctx as unknown as BaseAudioContext, node as unknown as AudioNode, async (url) => {
    loads.push(url);
    if (fail.has(url)) throw new Error('offline');
    return new TextEncoder().encode(url).buffer as ArrayBuffer;
  });
  const settle = () => new Promise((done) => setTimeout(done, 5));
  /** 還在響的 */
  const on = () => sources.filter((s) => s.stoppedAt === null).map((s) => s.buffer?.url);
  return { ctx, music, sources, loads, settle, on };
}

describe('背景音樂', () => {
  it('音樂關著：換場景也不下載', async () => {
    const t = setup();
    t.music.play(A, false);
    await t.settle();
    expect(t.loads).toEqual([]);
    expect(t.sources).toEqual([]);
  });

  it('打開後只下載這家店的，先主曲再快版，從多接的那段後面開始循環', async () => {
    const t = setup();
    t.music.hear(true);
    t.music.play(A, false);
    await t.settle();
    expect(t.loads).toEqual(['a', 'a-rush']);
    expect(t.on()).toEqual(['a']);
    expect(t.sources[0]).toMatchObject({ loop: true, loopStart: PAD, loopEnd: PAD + 8, offset: PAD });
  });

  it('最後 30 秒在下一拍換成快版，主曲停掉，不重新下載', async () => {
    const t = setup();
    t.music.hear(true);
    t.music.play(A, false);
    await t.settle();
    t.ctx.currentTime = 5.2;
    t.music.play(A, true);
    await t.settle();
    expect(t.on()).toEqual(['a-rush']);
    const [main, rush] = t.sources;
    const beats = (rush!.startedAt - main!.startedAt) / 0.5;
    expect(beats).toBeCloseTo(Math.round(beats));
    expect(rush!.startedAt).toBeGreaterThan(5.2);
    expect(rush!.startedAt).toBeLessThan(5.8);
    expect(t.loads).toEqual(['a', 'a-rush']);
  });

  it('快版下載失敗就繼續播主曲', async () => {
    const t = setup(new Set(['a-rush']));
    t.music.hear(true);
    t.music.play(A, false);
    await t.settle();
    t.music.play(A, true);
    await t.settle();
    expect(t.on()).toEqual(['a']);
  });

  it('換一家店：舊的停掉換新的；回來時不用再下載', async () => {
    const t = setup();
    t.music.hear(true);
    t.music.play(A, false);
    await t.settle();
    t.music.play(B, false);
    await t.settle();
    expect(t.on()).toEqual(['b']);
    t.music.play(A, false);
    await t.settle();
    expect(t.on()).toEqual(['a']);
    expect(t.loads).toEqual(['a', 'a-rush', 'b']);
  });

  it('還沒下載完就換店，只會播後來那一家', async () => {
    const t = setup();
    t.music.hear(true);
    t.music.play(A, false);
    t.music.play(B, false);
    await t.settle();
    expect(t.on()).toEqual(['b']);
    expect(t.sources).toHaveLength(1);
  });

  it('暫停就停，繼續時從停下的地方接著播，不重新下載', async () => {
    const t = setup();
    t.music.hear(true);
    t.music.play(A, false);
    await t.settle();
    const first = t.sources[0]!;
    // 播了一圈（8 秒）又 3 秒
    t.ctx.currentTime = first.startedAt + 11;
    t.music.hold(true);
    expect(t.on()).toEqual([]);
    t.ctx.currentTime += 60;
    t.music.hold(false);
    await t.settle();
    expect(t.on()).toEqual(['a']);
    expect(t.sources.at(-1)!.offset).toBeCloseTo(PAD + 3);
    expect(t.loads).toEqual(['a', 'a-rush']);
    // 接回去以後，快版照樣對在拍子上
    t.ctx.currentTime += 2.2;
    t.music.play(A, true);
    const [again, rush] = t.sources.slice(-2);
    const beats = (rush!.startedAt - (again!.startedAt - 3)) / 0.5;
    expect(beats).toBeCloseTo(Math.round(beats));
  });

  it('暫停時回大廳換了曲子：從頭播新的', async () => {
    const t = setup();
    t.music.hear(true);
    t.music.play(A, false);
    await t.settle();
    t.ctx.currentTime = 5;
    t.music.hold(true);
    t.music.play(B, false);
    await t.settle();
    expect(t.on()).toEqual([]);
    t.music.hold(false);
    await t.settle();
    expect(t.on()).toEqual(['b']);
    expect(t.sources.at(-1)!.offset).toBe(PAD);
  });

  it('關掉音樂或離開就停；全部下載失敗也不會出錯，下次再試', async () => {
    const t = setup();
    t.music.hear(true);
    t.music.play(A, false);
    await t.settle();
    t.music.hear(false);
    expect(t.on()).toEqual([]);

    const bad = setup(new Set(['b']));
    bad.music.hear(true);
    bad.music.play(B, false);
    await bad.settle();
    expect(bad.sources).toEqual([]);
    bad.music.play(null, false);
    bad.music.play(B, false);
    await bad.settle();
    expect(bad.loads).toEqual(['b', 'b']);
  });
});
