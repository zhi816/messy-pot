import { type Ambience, createLoops, MUSIC_ON, musicGain as musicLevel } from '../../src/client/audio/index.ts';
import { createMusic, type Music } from '../../src/client/audio/music.ts';
import { playChatter, playSfx, SFX_NAMES, type SfxName } from '../../src/client/audio/sfx.ts';
import { TRACKS } from '../../src/client/audio/tracks.ts';
import type { Voice } from '../../src/client/audio/voices.ts';
import { SOUND_GROUPS, SOUND_LABELS, type SoundGroupId } from './labels.ts';

type LoopKey = 'chop' | 'water' | 'pan' | 'oven' | 'fryer' | 'flame';
type Place = keyof typeof TRACKS;
type MusicKey = `${Place}/${'main' | 'rush'}`;

const ALL_LOOPS: readonly LoopKey[] = ['chop', 'water', 'pan', 'oven', 'fryer', 'flame'];

const SEQ_GAP_MS = 780;

class SoundPreviewEngine {
  private ctx: AudioContext | null = null;
  private sfxGain: GainNode | null = null;
  private musicGain: GainNode | null = null;
  private loops: ((a: Ambience) => void) | null = null;
  private player: Music | null = null;
  private chopTimer: number | null = null;
  private sfxVol = 0.6;
  private musicVol = MUSIC_ON;
  private loopOn: Record<LoopKey, boolean> = {
    chop: false,
    water: false,
    pan: false,
    oven: false,
    fryer: false,
    flame: false,
  };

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
      sfxGain.connect(limiter);
      musicGain.connect(limiter);

      this.ctx = ctx;
      this.sfxGain = sfxGain;
      this.musicGain = musicGain;
      // 直接共用遊戲的 createLoops 與 createMusic
      this.loops = createLoops(ctx, sfxGain);
      this.player = createMusic(ctx, musicGain);
      this.applyVolumes();
    }
    if (this.ctx.state !== 'running') {
      void this.ctx.resume().catch(() => {});
    }
    return this.ctx;
  }

  private applyVolumes(): void {
    if (!this.ctx || !this.sfxGain || !this.musicGain) return;
    this.sfxGain.gain.setTargetAtTime(this.sfxVol ** 2 * 0.9, this.ctx.currentTime, 0.02);
    this.musicGain.gain.setTargetAtTime(musicLevel(this.musicVol), this.ctx.currentTime, 0.04);
    this.player?.hear(this.musicVol > 0);
  }

  private pushAmbience(): void {
    this.loops?.({
      chopping: this.loopOn.chop ? 1 : 0,
      washing: this.loopOn.water ? 1 : 0,
      pan: this.loopOn.pan ? 1 : 0,
      oven: this.loopOn.oven ? 1 : 0,
      fryer: this.loopOn.fryer ? 1 : 0,
      fire: this.loopOn.flame ? 1 : 0,
    });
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
    this.ensure();
    this.loopOn[key] = on;
    if (key === 'chop') {
      if (this.chopTimer !== null) {
        window.clearInterval(this.chopTimer);
        this.chopTimer = null;
      }
      if (on) {
        this.pushAmbience();
        this.chopTimer = window.setInterval(() => this.pushAmbience(), 120);
        return;
      }
    }
    this.pushAmbience();
  }

  setMusic(key: MusicKey | null): void {
    this.ensure();
    const [place, kind] = (key ?? '/').split('/') as [Place, string];
    this.player?.play(key ? TRACKS[place] : null, kind === 'rush');
  }

  stopAll(): void {
    for (const key of ALL_LOOPS) this.setLoop(key, false);
    this.setMusic(null);
  }

  dispose(): void {
    this.stopAll();
    this.player?.stop();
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
const loopState: Record<LoopKey, boolean> = {
  chop: false,
  water: false,
  pan: false,
  oven: false,
  fryer: false,
  flame: false,
};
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

const PLACES: Record<Place, string> = {
  lobby: '大廳',
  'corner-pizza': '街角披薩',
  'bay-buffet': '港邊自助餐',
  'alley-diner': '巷口小館',
  'breakfast-shop': '早安早餐店',
  'granny-buffet': '阿嬤自助餐',
};
const musicDefs = (Object.keys(PLACES) as Place[]).flatMap((place): { id: MusicKey; label: string }[] => [
  { id: `${place}/main`, label: `${PLACES[place]}音樂` },
  ...(TRACKS[place].rush ? [{ id: `${place}/rush` as const, label: `${PLACES[place]}最後 30 秒` }] : []),
]);

const syncToggleUi = () => {
  for (const key of ALL_LOOPS) {
    const btn = toggleButtons.get(key);
    if (!btn) continue;
    const on = loopState[key];
    btn.setAttribute('aria-pressed', String(on));
    const st = btn.querySelector('.state');
    if (st) st.textContent = on ? '開' : '關';
  }
  for (const { id: key } of musicDefs) {
    const btn = toggleButtons.get(`music:${key}`);
    if (!btn) continue;
    const on = activeMusic === key;
    btn.setAttribute('aria-pressed', String(on));
    const st = btn.querySelector('.state');
    if (st) st.textContent = on ? '播放中' : '關';
  }
};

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

const loopDefs: Array<{ id: LoopKey; label: string }> = [
  { id: 'chop', label: '切菜持續聲' },
  { id: 'water', label: '洗盤水流聲' },
  { id: 'pan', label: '平底鍋滋滋聲' },
  { id: 'oven', label: '烤爐烘烤聲' },
  { id: 'fryer', label: '炸鍋油炸聲' },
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
