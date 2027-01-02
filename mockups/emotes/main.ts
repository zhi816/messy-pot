/** 喊話聲試聽頁：直接用遊戲的聲音程式，音量鏈和遊戲一樣。 */
import { EMOTE_CAST, EmoteGate, emoteDuration, playEmote } from '../../src/client/audio/emote.ts';
import { playSfx } from '../../src/client/audio/sfx.ts';
import { EMOTES } from '../../src/client/play/model/hud.ts';
import { CHARACTERS } from '../../src/client/play/model/looks.ts';

/** 性別和聲音的感覺，只給試聽頁看 */
const NOTES: Record<string, string> = {
  egg: '男・暖暖懶懶',
  mushroom: '女・軟軟悶悶',
  tomato: '女・亮又彈',
  sprout: '男・尖尖的小弟弟',
  icecream: '女・高又清甜',
  chili: '男・衝、沙啞',
  onigiri: '男・低低圓圓',
  shrimp: '男・脆脆鼻音',
};
/** 列的順序就是 look.who（1–8，和 CHARACTERS 同順序） */
export const ORDER = [1, 2, 3, 4, 5, 6, 7, 8];
const GAP = 0.8;

let ctx: AudioContext | null = null;
let out: GainNode | null = null;
let volume = 0.6;
let gate = new EmoteGate();
let warnedAt = -10;

function audio(): { ctx: AudioContext; out: GainNode } {
  if (!ctx) {
    ctx = new AudioContext({ latencyHint: 'interactive' });
    const limiter = ctx.createDynamicsCompressor();
    limiter.threshold.value = -14;
    limiter.ratio.value = 6;
    limiter.connect(ctx.destination);
    out = ctx.createGain();
    out.gain.value = volume ** 2 * 0.9;
    out.connect(limiter);
  }
  void ctx.resume();
  return { ctx, out: out! };
}

function shout(line: number, who: number, delay = 0): void {
  const a = audio();
  const t = a.ctx.currentTime + 0.02 + delay;
  const gain = gate.decide(t, emoteDuration(who, line), t - warnedAt >= 0 && t - warnedAt < 1.1);
  if (gain > 0) playEmote({ ctx: a.ctx, out: a.out, t, gain }, who, line);
}

function warn(delay = 0): void {
  const a = audio();
  warnedAt = a.ctx.currentTime + 0.02 + delay;
  playSfx('warn', { ctx: a.ctx, out: a.out, t: warnedAt, gain: 1 });
}

function button(label: string, onClick: () => void, parent: HTMLElement): void {
  const b = document.createElement('button');
  b.type = 'button';
  b.textContent = label;
  b.addEventListener('click', onClick);
  parent.append(b);
}

function page(): void {
  const tools = document.getElementById('tools')!;
  button('燒焦警告（比較用）', () => warn(), tools);
  button('四個人一起連喊', () => {
    gate = new EmoteGate();
    for (let round = 0; round < 3; round++) {
      for (const [i, who] of [1, 3, 6, 7].entries()) shout((round + i) % 6, who, round * 1.0 + i * 0.12);
    }
  }, tools);
  button('喊到一半燒焦警告響', () => {
    gate = new EmoteGate();
    warn(0.4);
    for (const [i, who] of [1, 2, 8, 5].entries()) shout(2, who, i * 0.3);
  }, tools);
  const slider = document.getElementById('volume') as HTMLInputElement;
  slider.addEventListener('input', () => {
    volume = Number(slider.value);
    if (out) out.gain.value = volume ** 2 * 0.9;
  });

  const grid = document.getElementById('cast')!;
  for (const who of ORDER) {
    const row = document.createElement('section');
    const name = document.createElement('h2');
    name.textContent = CHARACTERS[who - 1]!.name;
    const note = document.createElement('small');
    note.textContent = NOTES[EMOTE_CAST[who - 1]!.id]!;
    name.append(' ', note);
    const buttons = document.createElement('div');
    for (const [line, e] of EMOTES.entries()) {
      button(`${e.icon} ${e.text}`, () => {
        gate = new EmoteGate();
        shout(line, who);
      }, buttons);
    }
    button('▶ 六句連播', () => {
      gate = new EmoteGate();
      for (const line of EMOTES.keys()) shout(line, who, line * GAP);
    }, buttons);
    row.append(name, buttons);
    grid.append(row);
  }
}

/** 匯出音檔用：一個角色的六句照順序排好，回傳取樣值 */
async function render(who: number): Promise<number[]> {
  const rate = 32000;
  const off = new OfflineAudioContext(1, Math.ceil(rate * (GAP * EMOTES.length + 0.1)), rate);
  for (const line of EMOTES.keys()) {
    playEmote({ ctx: off, out: off.destination, t: 0.05 + line * GAP, gain: 1 }, who, line);
  }
  return Array.from((await off.startRendering()).getChannelData(0));
}

/** 匯出音檔用：四個人連喊三輪（和「四個人一起連喊」按鈕同一組），音量照 EmoteGate 壓，第四個同時喊不出聲 */
async function renderChorus(): Promise<number[]> {
  const rate = 32000;
  const off = new OfflineAudioContext(1, Math.ceil(rate * 3.4), rate);
  const crowd = new EmoteGate();
  for (let round = 0; round < 3; round++) {
    for (const [i, who] of [1, 3, 6, 7].entries()) {
      const line = (round + i) % 6;
      const t = 0.05 + round * 1.0 + i * 0.12;
      const gain = crowd.decide(t, emoteDuration(who, line), false);
      if (gain > 0) playEmote({ ctx: off, out: off.destination, t, gain }, who, line);
    }
  }
  return Array.from((await off.startRendering()).getChannelData(0));
}

Object.assign(window, {
  emotePreview: { render, renderChorus, ids: ORDER.map((who) => [who, EMOTE_CAST[who - 1]!.id]) },
});
page();
