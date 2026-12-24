import { MUSIC_ON, playNote } from '../../src/client/audio/index.ts';
import { playChatter, playSfx, SFX_NAMES, type SfxName } from '../../src/client/audio/sfx.ts';
import { KITCHEN, LOBBY, notesAt, type Song, swingOffset } from '../../src/client/audio/song.ts';
import { noiseBuffer, type Voice } from '../../src/client/audio/voices.ts';
import { SOUND_GROUPS, SOUND_LABELS, type SoundGroupId } from './labels.ts';

type LoopKey = 'chop' | 'water' | 'sizzle' | 'flame';
type MusicKey = 'lobby' | 'kitchen' | 'rush';

const LOOKAHEAD = 0.25;
const SEQ_GAP_MS = 780;

class SoundPreviewEngine {
  private ctx: AudioContext | null = null;
  private sfxGain: GainNode | null = null;
  private musicGain: GainNode | null = null;
  private musicBus: GainNode | null = null;
  private sfxVol = 0.6;
  private musicVol = MUSIC_ON;

  private readonly beds = new Map<'water' | 'sizzle' | 'flame', GainNode>();
  private chopTimer: number | null = null;
  private musicTimer: number | null = null;
  private activeSong: Song | null = null;
  private activeRush = false;
  private songStep = 0;
  private songNext = 0;

  ensure(): AudioContext {
    if (!this.ctx) {
      const session = (navigator as { audioSession?: { type: string } }).audioSession;
      if (session) session.type = 'ambient';
      const ctx = new AudioContext({ latencyHint: 'interactive' });
      const limiter = ctx.createDynamicsCompressor();
      limiter.threshold.value = -14;
      limiter.ratio.value = 6;
      limiter.connect(ctx.destination);

      const sfxGain = ctx.createGain();
      const musicGain = ctx.createGain();
      const musicBus = ctx.createGain();
      sfxGain.connect(limiter);
      musicBus.connect(musicGain);
      musicGain.connect(limiter);

      this.ctx = ctx;
      this.sfxGain = sfxGain;
      this.musicGain = musicGain;
      this.musicBus = musicBus;
      this.applyVolumes();

      const makeBed = (freq: number, q: number, type: BiquadFilterType): GainNode => {
        const src = ctx.createBufferSource();
        const filter = ctx.createBiquadFilter();
        const gain = ctx.createGain();
        src.buffer = noiseBuffer(ctx);
        src.loop = true;
        filter.type = type;
        filter.frequency.value = freq;
        filter.Q.value = q;
        gain.gain.value = 0;
        src.connect(filter).connect(gain).connect(sfxGain);
        src.start();
        return gain;
      };
      this.beds.set('sizzle', makeBed(6200, 0.6, 'highpass'));
      this.beds.set('water', makeBed(1500, 0.8, 'bandpass'));
      this.beds.set('flame', makeBed(420, 0.5, 'bandpass'));

      this.musicTimer = window.setInterval(() => this.scheduleMusic(), 80);
    }
    if (this.ctx.state !== 'running') {
      void this.ctx.resume().catch(() => {});
    }
    return this.ctx;
  }

  private applyVolumes(): void {
    if (!this.ctx || !this.sfxGain || !this.musicGain) return;
    this.sfxGain.gain.setTargetAtTime(this.sfxVol ** 2 * 0.9, this.ctx.currentTime, 0.02);
    this.musicGain.gain.setTargetAtTime(this.musicVol ** 2 * 0.55, this.ctx.currentTime, 0.04);
  }

  setSfxVolume(v: number): void {
    this.sfxVol = v;
    this.applyVolumes();
  }

  setMusicVolume(v: number): void {
    this.musicVol = v;
    this.applyVolumes();
  }

  play(name: SfxName, guestId: number): void {
    const ctx = this.ensure();
    if (!this.sfxGain) return;
    const v: Voice = { ctx, out: this.sfxGain, t: ctx.currentTime + 0.01, gain: 1 };
    if (name === 'chatter') playChatter(v, guestId);
    else playSfx(name, v);
  }

  playGuestChatter(guestId: number): void {
    const ctx = this.ensure();
    if (!this.sfxGain) return;
    playChatter({ ctx, out: this.sfxGain, t: ctx.currentTime + 0.01, gain: 1 }, guestId);
  }

  setLoop(key: LoopKey, on: boolean): void {
    const ctx = this.ensure();
    if (key === 'chop') {
      if (this.chopTimer !== null) {
        window.clearInterval(this.chopTimer);
        this.chopTimer = null;
      }
      if (on && this.sfxGain) {
        const hit = () => {
          if (!this.ctx || !this.sfxGain) return;
          playSfx('chop', { ctx: this.ctx, out: this.sfxGain, t: this.ctx.currentTime + 0.005, gain: 0.6 });
        };
        hit();
        this.chopTimer = window.setInterval(hit, 260);
      }
      return;
    }
    const bed = this.beds.get(key);
    if (!bed) return;
    const level = key === 'sizzle' ? 0.02 : key === 'water' ? 0.07 : 0.22;
    bed.gain.setTargetAtTime(on ? level : 0, ctx.currentTime, 0.12);
  }

  setMusic(key: MusicKey | null): void {
    const ctx = this.ensure();
    const want = key === null ? null : key === 'lobby' ? LOBBY : KITCHEN;
    this.activeRush = key === 'rush';
    if (want !== this.activeSong) {
      this.activeSong = want;
      this.songStep = 0;
      this.songNext = ctx.currentTime + 0.08;
    }
    if (this.musicBus) {
      this.musicBus.gain.cancelScheduledValues(ctx.currentTime);
      this.musicBus.gain.setTargetAtTime(want ? 1 : 0, ctx.currentTime, 0.08);
    }
    if (want) this.scheduleMusic();
  }

  private scheduleMusic(): void {
    const ctx = this.ctx;
    const song = this.activeSong;
    if (!ctx || !song || !this.musicBus || ctx.state !== 'running' || this.musicVol <= 0) return;
    if (this.songNext < ctx.currentTime) this.songNext = ctx.currentTime + 0.05;
    while (this.songNext < ctx.currentTime + LOOKAHEAD) {
      const len = 60 / (song.bpm * (this.activeRush ? 1.24 : 1)) / 4;
      const t = this.songNext + swingOffset(song, this.songStep) * len;
      for (const note of notesAt(song, this.songStep, this.activeRush)) {
        playNote({ ctx, out: this.musicBus, t, gain: note.vel }, note, len);
      }
      this.songNext += len;
      this.songStep++;
    }
  }

  stopAll(): void {
    this.setLoop('chop', false);
    this.setLoop('water', false);
    this.setLoop('sizzle', false);
    this.setLoop('flame', false);
    this.setMusic(null);
  }

  dispose(): void {
    this.stopAll();
    if (this.musicTimer !== null) {
      window.clearInterval(this.musicTimer);
      this.musicTimer = null;
    }
  }
}

const engine = new SoundPreviewEngine();
const statusText = document.getElementById('status-text')!;
const stopAllBtn = document.getElementById('stop-all')!;
const sfxVolInput = document.getElementById('sfx-vol') as HTMLInputElement;
const sfxVolVal = document.getElementById('sfx-vol-val')!;
const musicVolInput = document.getElementById('music-vol') as HTMLInputElement;
const musicVolVal = document.getElementById('music-vol-val')!;
const guestSelect = document.getElementById('guest-id') as HTMLSelectElement;
const guestPlayBtn = document.getElementById('guest-play')!;
const guestRandomBtn = document.getElementById('guest-random')!;
const loopsEl = document.getElementById('loops')!;
const groupsEl = document.getElementById('groups')!;

let seqTimer: number | null = null;
let playingBtn: HTMLButtonElement | null = null;
const btnByName = new Map<SfxName, HTMLButtonElement>();
const loopState: Record<LoopKey, boolean> = { chop: false, water: false, sizzle: false, flame: false };
let activeMusic: MusicKey | null = null;
const toggleButtons = new Map<string, HTMLButtonElement>();

const setStatus = (msg: string) => {
  statusText.textContent = msg;
};

const highlight = (btn: HTMLButtonElement | null, ms = 650) => {
  playingBtn?.classList.remove('playing');
  playingBtn = btn;
  if (!btn) return;
  btn.classList.add('playing');
  window.setTimeout(() => {
    if (playingBtn === btn) {
      btn.classList.remove('playing');
      playingBtn = null;
    }
  }, ms);
};

const stopSequence = () => {
  if (seqTimer !== null) {
    window.clearTimeout(seqTimer);
    seqTimer = null;
  }
};

const syncToggleUi = () => {
  for (const key of ['chop', 'water', 'sizzle', 'flame'] as const) {
    const btn = toggleButtons.get(key);
    if (!btn) continue;
    const on = loopState[key];
    btn.setAttribute('aria-pressed', String(on));
    const st = btn.querySelector('.state');
    if (st) st.textContent = on ? '開' : '關';
  }
  for (const key of ['lobby', 'kitchen', 'rush'] as const) {
    const btn = toggleButtons.get(`music:${key}`);
    if (!btn) continue;
    const on = activeMusic === key;
    btn.setAttribute('aria-pressed', String(on));
    const st = btn.querySelector('.state');
    if (st) st.textContent = on ? '播放中' : '關';
  }
};

// 初始化音量滑桿
sfxVolInput.value = '0.6';
sfxVolVal.textContent = '60%';
musicVolInput.value = String(MUSIC_ON);
musicVolVal.textContent = `${Math.round(MUSIC_ON * 100)}%`;

sfxVolInput.addEventListener('input', () => {
  const v = Number(sfxVolInput.value);
  sfxVolVal.textContent = `${Math.round(v * 100)}%`;
  engine.setSfxVolume(v);
});

musicVolInput.addEventListener('input', () => {
  const v = Number(musicVolInput.value);
  musicVolVal.textContent = `${Math.round(v * 100)}%`;
  engine.setMusicVolume(v);
});

// 初始化客人編號選單
for (let i = 1; i <= 12; i++) {
  const opt = document.createElement('option');
  opt.value = String(i);
  opt.textContent = `客人 #${i}`;
  guestSelect.appendChild(opt);
}

const currentGuestId = () => Number(guestSelect.value) || 1;

guestPlayBtn.addEventListener('click', () => {
  const id = currentGuestId();
  engine.playGuestChatter(id);
  setStatus(`播放：客人 #${id} 講話聲`);
});

guestRandomBtn.addEventListener('click', () => {
  const next = 1 + Math.floor(Math.random() * 12);
  guestSelect.value = String(next);
  engine.playGuestChatter(next);
  setStatus(`播放：客人 #${next} 講話聲`);
});

// 持續聲音與兩首音樂開關
const loopDefs: Array<{ id: LoopKey; label: string }> = [
  { id: 'chop', label: '切菜持續聲' },
  { id: 'water', label: '洗盤水流聲' },
  { id: 'sizzle', label: '鍋具滋滋聲' },
  { id: 'flame', label: '火焰燃燒聲' },
];

for (const def of loopDefs) {
  const btn = document.createElement('button');
  btn.type = 'button';
  btn.className = 'toggle-btn';
  btn.setAttribute('aria-pressed', 'false');
  btn.innerHTML = `<span>${def.label}</span><span class="state">關</span>`;
  btn.addEventListener('click', () => {
    const next = !loopState[def.id];
    loopState[def.id] = next;
    engine.setLoop(def.id, next);
    syncToggleUi();
    setStatus(`${def.label}：${next ? '開' : '關'}`);
  });
  loopsEl.appendChild(btn);
  toggleButtons.set(def.id, btn);
}

const musicDefs: Array<{ id: MusicKey; label: string }> = [
  { id: 'lobby', label: '大廳音樂' },
  { id: 'kitchen', label: '廚房音樂' },
  { id: 'rush', label: '廚房音樂（衝刺）' },
];

for (const def of musicDefs) {
  const btn = document.createElement('button');
  btn.type = 'button';
  btn.className = 'toggle-btn';
  btn.setAttribute('aria-pressed', 'false');
  btn.innerHTML = `<span>${def.label}</span><span class="state">關</span>`;
  btn.addEventListener('click', () => {
    activeMusic = activeMusic === def.id ? null : def.id;
    engine.setMusic(activeMusic);
    syncToggleUi();
    setStatus(activeMusic ? `播放：${def.label}` : '已停止背景音樂');
  });
  loopsEl.appendChild(btn);
  toggleButtons.set(`music:${def.id}`, btn);
}

// 依 SFX_NAMES 動態產生六組按鈕
const byGroup = new Map<SoundGroupId, SfxName[]>();
for (const g of SOUND_GROUPS) byGroup.set(g.id, []);
for (const name of SFX_NAMES) {
  const meta = SOUND_LABELS[name];
  const groupId: SoundGroupId = meta?.group ?? 'menu';
  byGroup.get(groupId)!.push(name);
}

for (const g of SOUND_GROUPS) {
  const names = byGroup.get(g.id) ?? [];
  if (names.length === 0) continue;

  const section = document.createElement('section');
  section.className = 'panel';

  const head = document.createElement('div');
  head.className = 'group-head';
  head.innerHTML = `<div><h2 class="group-title">${g.title}（${names.length}）</h2><p class="group-desc">${g.desc}</p></div>`;

  const playGroupBtn = document.createElement('button');
  playGroupBtn.type = 'button';
  playGroupBtn.className = 'small-btn primary';
  playGroupBtn.textContent = '連續播放這一組';
  playGroupBtn.addEventListener('click', () => {
    stopSequence();
    let idx = 0;
    const step = () => {
      if (idx >= names.length) {
        seqTimer = null;
        setStatus(`「${g.title}」連續播放結束`);
        return;
      }
      const name = names[idx++]!;
      const label = SOUND_LABELS[name]?.label ?? name;
      engine.play(name, currentGuestId());
      highlight(btnByName.get(name) ?? null, SEQ_GAP_MS - 80);
      setStatus(`連續播放（${g.title} ${idx}/${names.length}）：${label}`);
      seqTimer = window.setTimeout(step, SEQ_GAP_MS);
    };
    step();
  });
  head.appendChild(playGroupBtn);
  section.appendChild(head);

  const grid = document.createElement('div');
  grid.className = 'sfx-grid';
  for (const name of names) {
    const meta = SOUND_LABELS[name] ?? { group: g.id, label: name, when: '尚未填寫說明' };
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'sfx-btn';
    btn.innerHTML = `<span class="sfx-name"><span>${meta.label}</span><span class="sfx-id">${name}</span></span><span class="sfx-when">${meta.when}</span>`;
    btn.addEventListener('click', () => {
      stopSequence();
      engine.play(name, currentGuestId());
      highlight(btn);
      setStatus(`播放：${meta.label}（${name}）`);
    });
    grid.appendChild(btn);
    btnByName.set(name, btn);
  }
  section.appendChild(grid);
  groupsEl.appendChild(section);
}

stopAllBtn.addEventListener('click', () => {
  stopSequence();
  engine.stopAll();
  for (const key of ['chop', 'water', 'sizzle', 'flame'] as const) loopState[key] = false;
  activeMusic = null;
  syncToggleUi();
  setStatus('已停止所有聲音');
});

window.addEventListener('beforeunload', () => engine.dispose());
