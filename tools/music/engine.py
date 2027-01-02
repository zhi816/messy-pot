"""把樂譜變成聲音：選取樣、擺時間、混音、收尾成無縫循環。

整首曲子當成一個圓來算（濾波和殘響都是循環的），所以最後一拍的尾音會自然接回第一拍。
"""
import pickle
import re

import numpy as np
from scipy.signal import freqz, lfilter

SR = 44100
PC = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}


def midi(name: str) -> int:
    m = re.fullmatch(r'([A-G])([#b]?)(\d)', name)
    return PC[m[1]] + {'#': 1, 'b': -1, '': 0}[m[2]] + 12 * (int(m[3]) + 1)


# 各樂器的個性：r 放開後的尾音秒數、exp 力度曲線、jit 每位樂手的鬆緊（毫秒）
FEEL = {
    'piano': dict(r=0.18, jit=5), 'guitar': dict(r=0.12, jit=4), 'bass': dict(r=0.09, jit=4),
    'bassf': dict(r=0.08, jit=3.5), 'vibes': dict(r=0.45, jit=6), 'marimba': dict(r=0.6, jit=4),
    'xylo': dict(r=0.5, jit=3), 'glock': dict(r=1.2, jit=4), 'tranh': dict(r=0.35, jit=5),
    'recorder': dict(r=0.07, jit=6, wind=1), 'recstac': dict(r=0.08, jit=4),
    'clar': dict(r=0.06, jit=6, wind=1), 'clarstac': dict(r=0.08, jit=4),
    'flute': dict(r=0.09, jit=6, wind=1), 'flutestac': dict(r=0.1, jit=4),
    'bassoon': dict(r=0.08, jit=4), 'pizz': dict(r=0.4, jit=5), 'vpizz': dict(r=0.4, jit=5),
    'cpizz': dict(r=0.4, jit=5), 'strings': dict(r=0.35, jit=8, wind=1),
    'violas': dict(r=0.35, jit=8, wind=1), 'mute': dict(r=0.08, jit=6, wind=1),
    'strum': dict(r=0.2, jit=4),
}


class Bank:
    def __init__(self, folder: str):
        self.folder, self.data = folder, {}

    def get(self, name: str):
        if name not in self.data:
            rows = pickle.load(open(f'{self.folder}/{name}.pkl', 'rb'))
            for d in rows:
                # 真樂器起音有快有慢：量出多久才聽得到，彈的時候提早那麼多
                e = np.abs(d['x'][: SR // 2]).max(axis=1)
                e = np.convolve(e[: len(e) // 220 * 220].reshape(-1, 220).max(axis=1), np.ones(3) / 3, 'same')
                d['rise'] = min(0.12, float(np.argmax(e > 0.6 * e.max())) * 220 / SR) * 0.75
            self.data[name] = rows
        return self.data[name]


class Track:
    def __init__(self, inst, gain=0.0, pan=0.0, send=0.15, hp=0, lp=0, eq=(), late=0.0):
        self.inst, self.gain, self.pan, self.send = inst, gain, pan, send
        self.hp, self.lp, self.eq, self.late = hp, lp, eq, late
        self.notes = []


class Song:
    def __init__(self, bpm, bars, bank, swing=0.5, swing16=0.5, seed=1, room=0.9):
        self.bpm, self.bars, self.bank = bpm, bars, bank
        self.swing, self.swing16, self.room = swing, swing16, room
        self.rng = np.random.default_rng(seed)
        self.tracks: dict[str, Track] = {}
        self.levels: dict[str, float] = {}
        self.beats = bars * 4
        self.n = int(round(self.beats * 60 / bpm * SR))

    def track(self, key, *a, **k):
        self.tracks[key] = Track(*a, **k)
        return self.tracks[key]

    def time(self, beat: float) -> float:
        b, f = divmod(beat, 1.0)
        s = self.swing
        f = f * 2 * s if f < 0.5 else s + (f - 0.5) * 2 * (1 - s)
        if self.swing16 != 0.5:
            h, g = divmod(f * 2, 1.0)
            t = self.swing16
            g = g * 2 * t if g < 0.5 else t + (g - 0.5) * 2 * (1 - t)
            f = (h + g) / 2
        return (b + f) * 60 / self.bpm

    def add(self, key, beat, dur, note, vel=0.7, slur=False, shift=0.0):
        """note 是 MIDI 音高；鼓組填 0。shift 是秒。"""
        self.tracks[key].notes.append((beat, dur, note, vel, slur, shift))

    # ---- 旋律記譜： C5/1.5 音/拍數，r 休止，後面可接 . 短 ~ 連 > 重 , 輕
    def line(self, key, text, start_bar=0, vel=0.72, up=0, arch=0.1, short=None):
        beat = start_bar * 4.0
        out = []
        for i, bar in enumerate(b for b in text.split('|') if b.strip()):
            total = 0.0
            for tok in bar.split():
                m = re.fullmatch(r'(r|[A-G][#b]?\d)/([\d.]*\d)([.~>,]*)', tok)
                if not m:
                    raise ValueError(f'看不懂 {tok}')
                dur = float(m[2])
                if m[1] != 'r':
                    f = m[3]
                    # 四小節一口氣：中間稍強、句尾收
                    pos = ((i % 4) * 4 + total) / 16
                    v = vel + arch * (np.sin(np.pi * min(1, pos * 1.15)) - 0.5)
                    v += 0.12 * ('>' in f) - 0.16 * (',' in f) + (0.03 if total % 1 == 0 else 0)
                    k = short if ('.' in f and short) else key
                    out.append((k, beat + total, dur * (0.5 if '.' in f else 1.0), midi(m[1]) + up, v, '~' in f))
                total += dur
            if abs(total - 4) > 1e-6:
                raise ValueError(f'第 {start_bar + i + 1} 小節有 {total} 拍：{bar}')
            beat += 4
        for k, b, d, n, v, s in out:
            self.add(k, b, d, n, float(np.clip(v, 0.1, 1)), s)
        return out

    # ---- 算出一軌
    def _render(self, t: Track) -> np.ndarray:
        buf = np.zeros((self.n, 2), dtype='float64')
        data = self.bank.get(t.inst)
        feel = FEEL.get(t.inst, dict(r=0.1, jit=2.5))
        pitched = 'midi' in data[0]
        drift, last = 0.0, {}
        notes = sorted(t.notes)
        layers = sorted({d['layer'] for d in data})
        for i, (beat, dur, note, vel, slur, shift) in enumerate(notes):
            # 鬆緊會慢慢漂、再拉回來，不是每個音各抖各的
            drift = drift * 0.6 + self.rng.normal(0, feel['jit'] / 1000 * 0.7)
            at = self.time(beat) + np.clip(drift, -0.014, 0.014) + t.late + shift
            v = float(np.clip(vel * (1 + self.rng.normal(0, 0.04)), 0.05, 1.0))
            want = layers[min(len(layers) - 1, int(v * len(layers)))]
            if pitched:
                near = min(abs(d['midi'] - note) for d in data)
                pool = [d for d in data if abs(d['midi'] - note) == near]
                near = min(abs(d['layer'] - want) for d in pool)
                pool = [d for d in pool if abs(d['layer'] - want) == near]
            else:
                near = min(abs(d['layer'] - want) for d in data)
                pool = [d for d in data if abs(d['layer'] - want) == near]
            pool.sort(key=lambda d: d['file'])
            k = (note, want)
            last[k] = (last.get(k, int(self.rng.integers(0, 8))) + 1) % len(pool)
            d = pool[last[k]]
            x = d['x']
            if pitched and not (slur and feel.get('wind')):
                at -= d['rise']
            skip = 0
            length = (self.time(beat + dur) - self.time(beat)) if dur else 99
            if slur and feel.get('wind'):
                skip = int(0.09 * SR)
            if pitched:
                rate = 2 ** ((note - d['midi'] - d['cents'] / 100) / 12)
                want_n = int((length + feel['r'] + 0.02) * SR)
                pos = skip + np.arange(want_n) * rate
                pos = pos[pos < len(x) - 3]
                j = pos.astype(int)
                f = (pos - j)[:, None]
                a, b, c, e = x[np.maximum(j - 1, 0)], x[j], x[j + 1], x[j + 2]
                y = b + 0.5 * f * (c - a + f * (2 * a - 5 * b + 4 * c - e + f * (3 * (b - c) + e - a)))
                if slur and feel.get('wind'):
                    m = int(0.035 * SR)
                    y[:m] *= np.linspace(0, 1, min(m, len(y)))[:, None]
                rel = int(feel['r'] * SR)
                stop = int(length * SR)
                if len(y) > stop:
                    q = len(y) - stop
                    y[stop:] *= (np.exp(-np.arange(q) / max(1, rel / 4.5)) * np.linspace(1, 0, q))[:, None]
            else:
                y = x.astype('float64').copy()
                if dur:
                    stop = int(length * SR)
                    if len(y) > stop:
                        q = min(len(y) - stop, int(0.08 * SR))
                        y = y[: stop + q]
                        y[stop:] *= np.linspace(1, 0, q)[:, None]
            g = 0.1 / max(d['loud'], 1e-4) * v**1.5
            y = y * g
            s = int(round(at * SR)) % self.n
            while len(y):
                m = min(len(y), self.n - s)
                buf[s : s + m] += y[:m]
                y, s = y[m:], 0
        return buf

    def _shape(self, buf, t: Track):
        """循環的等化：直接在頻域乘上濾波器的反應。"""
        f = np.fft.rfft(buf, axis=0)
        w = np.linspace(0, np.pi, len(f))
        h = np.ones(len(f), dtype=complex)
        if t.hp:
            for b, a in [biquad('hp', t.hp, 0.71)]:
                h *= freqz(b, a, w)[1]
        if t.lp:
            b, a = biquad('lp', t.lp, 0.71)
            h *= freqz(b, a, w)[1]
        for kind, fr, gain, q in t.eq:
            b, a = biquad(kind, fr, q, gain)
            h *= freqz(b, a, w)[1]
        return np.fft.irfft(f * h[:, None], len(buf), axis=0)

    def stems(self):
        out = {}
        for k, t in self.tracks.items():
            if not t.notes:
                continue
            x = self._shape(self._render(t), t) * 10 ** (t.gain / 20)
            # 樂器錄音本身是立體聲：先收窄再擺位置
            mid, side = x.mean(axis=1), (x[:, 0] - x[:, 1]) / 2 * 0.6
            p = (t.pan + 1) * np.pi / 4
            out[k] = np.stack([mid * np.cos(p) * 1.414 + side, mid * np.sin(p) * 1.414 - side], axis=1)
        return out

    def balance(self, levels):
        """各軌相對主旋律的響度（只算有在演奏的時候）。用量的，不用猜推桿。"""
        self.levels = levels

    def mix(self, lufs=-16.0):
        st = self.stems()
        for k, x in st.items():
            if k in self.levels:
                g = 10 ** ((-24 + self.levels[k] - loudness(x)) / 20)
                st[k] = x * g
        dry = sum(st.values())
        send = sum(x * self.tracks[k].send for k, x in st.items())
        ir = room(self.room)
        wet = np.stack(
            [np.fft.irfft(np.fft.rfft(send[:, c]) * np.fft.rfft(ir[:, c], self.n), self.n) for c in (0, 1)], axis=1
        )
        # 母帶等化：手機喇叭沒有低頻，把低音收一點、空氣感提一點
        f = np.fft.rfft(dry + wet, axis=0)
        w = np.linspace(0, np.pi, len(f))
        h = np.ones(len(f), dtype=complex)
        for b, a in (biquad('hp', 35), biquad('ls', 110, 0.7, -2.0), biquad('pk', 320, 0.8, -1.5), biquad('pk', 2600, 0.6, 1.5), biquad('hs', 5000, 0.7, 4.0)):
            h *= freqz(b, a, w)[1]
        y = np.fft.irfft(f * h[:, None], self.n, axis=0)
        y3 = np.tile(y, (3, 1))
        y3 *= 10 ** ((-18 - loudness(y)) / 20)
        y3 = glue(y3)
        y3 *= 10 ** ((lufs - loudness(y3[self.n : 2 * self.n])) / 20)
        y3 = limit(y3)
        return y3[self.n : 2 * self.n], st


def biquad(kind, f, q=0.71, gain=0.0):
    w = 2 * np.pi * f / SR
    c, al, A = np.cos(w), np.sin(w) / (2 * q), 10 ** (gain / 40)
    if kind == 'lp':
        b, a = [(1 - c) / 2, 1 - c, (1 - c) / 2], [1 + al, -2 * c, 1 - al]
    elif kind == 'hp':
        b, a = [(1 + c) / 2, -(1 + c), (1 + c) / 2], [1 + al, -2 * c, 1 - al]
    elif kind == 'pk':
        b, a = [1 + al * A, -2 * c, 1 - al * A], [1 + al / A, -2 * c, 1 - al / A]
    else:
        s = 2 * np.sqrt(A) * al
        k = 1 if kind == 'ls' else -1
        b = [A * ((A + 1) - k * (A - 1) * c + s), k * 2 * A * ((A - 1) - k * (A + 1) * c), A * ((A + 1) - k * (A - 1) * c - s)]
        a = [(A + 1) + k * (A - 1) * c + s, -k * 2 * ((A - 1) + k * (A + 1) * c), (A + 1) + k * (A - 1) * c - s]
    b, a = np.array(b), np.array(a)
    return b / a[0], a / a[0]


def room(seconds: float) -> np.ndarray:
    """自己算的小房間殘響：幾個早期反射，加上高頻先衰減的尾巴。"""
    rng = np.random.default_rng(7)
    n = int(seconds * 1.3 * SR)
    t = np.arange(n) / SR
    out = np.zeros((n, 2))
    for lo, hi, k in ((150, 700, 1.0), (700, 2500, 0.85), (2500, 7000, 0.5)):
        x = rng.normal(size=(n, 2))
        b, a = biquad('hp', lo)
        x = lfilter(b, a, x, axis=0)
        b, a = biquad('lp', hi)
        x = lfilter(b, a, x, axis=0)
        x /= np.sqrt((x**2).mean())
        out += x * (np.exp(-6.9 * t / (seconds * k)) * k)[:, None]
    ramp = np.clip((t - 0.012) / 0.03, 0, 1)
    out *= ramp[:, None]
    out /= np.sqrt((out**2).sum(axis=0))
    for ms, g, c in ((11, 0.3, 0), (14, 0.28, 1), (19, 0.22, 1), (23, 0.2, 0), (31, 0.15, 0), (36, 0.14, 1)):
        out[int(ms / 1000 * SR), c] += g
    return out


def kweight(x):
    b, a = biquad('hs', 1500, 0.71, 4.0)
    y = lfilter(b, a, x, axis=0)
    b, a = biquad('hp', 38, 0.5)
    return lfilter(b, a, y, axis=0)


def loudness(x) -> float:
    y = kweight(x)
    n, h = int(0.4 * SR), int(0.1 * SR)
    c = np.concatenate([[0], np.cumsum((y**2).sum(axis=1))])
    i = np.arange(0, len(y) - n, h)
    p = (c[i + n] - c[i]) / n
    p = p[p > 10 ** ((-70 + 0.691) / 10)]
    p = p[p > p.mean() / 10]
    return float(-0.691 + 10 * np.log10(p.mean()))


def smooth(gain, up, down):
    """gain 往下（壓）快、往上（放）慢。每 32 點算一次。"""
    k = 32
    g = gain[: len(gain) // k * k].reshape(-1, k).min(axis=1)
    ca, cr = np.exp(-k / (down * SR)), np.exp(-k / (up * SR))
    out, s = np.empty(len(g)), 1.0
    for i, v in enumerate(g):
        c = ca if v < s else cr
        s = c * s + (1 - c) * v
        out[i] = s
    return np.interp(np.arange(len(gain)), np.arange(len(out)) * k + k / 2, out)


def glue(x, thr=-17.0, ratio=1.7):
    """輕輕黏在一起的壓縮，只收一兩分貝。"""
    e = np.sqrt(lfilter([1 - 0.9995], [1, -0.9995], (x**2).mean(axis=1)))
    over = np.maximum(0, 20 * np.log10(e + 1e-9) - thr)
    g = 10 ** (-over * (1 - 1 / ratio) / 20)
    y = x * smooth(g, 0.25, 0.02)[:, None]
    return np.tanh(y * 0.9) / 0.9


def limit(x, top=-1.8):
    lim = 10 ** (top / 20)
    peak = np.abs(x).max(axis=1)
    k = int(0.004 * SR)
    from scipy.ndimage import maximum_filter1d

    g = np.minimum(1, lim / np.maximum(maximum_filter1d(peak, 2 * k + 1), 1e-9))
    g = np.minimum(smooth(g, 0.12, 0.0008), 1)
    return np.clip(x * g[:, None], -lim, lim)


# ---------------------------------------------------------------- 和弦
QUAL = {
    'maj9': [4, 7, 11, 14], '6': [4, 7, 9, 14], '69': [4, 9, 14, 7], 'm9': [3, 7, 10, 14], 'm7': [3, 7, 10, 12],
    'm6': [3, 7, 9, 14], 'm': [0, 3, 7, 14], '9': [4, 10, 14, 7], '13': [4, 10, 14, 21], '7b9': [4, 10, 13, 19],
    '9#11': [4, 10, 14, 18], '13sus': [5, 10, 14, 21], '13b9': [4, 10, 13, 21], 'm7b5': [3, 6, 10, 12], 'maj7': [4, 7, 11, 12],
}


def chord(sym: str):
    m = re.fullmatch(r'([A-G][#b]?)(.*)', sym)
    root = PC[m[1][0]] + {'#': 1, 'b': -1, '': 0}[m[1][1:]]
    return root % 12, m[2]


def parse(text: str):
    """「Fmaj9 | Gm9 C13」→ [(拍, 長度, 根音, 性質)]"""
    out = []
    for i, bar in enumerate(b for b in text.split('|') if b.strip()):
        cs = bar.split()
        for j, c in enumerate(cs):
            out.append((i * 4 + j * 4 / len(cs), 4 / len(cs), *chord(c)))
    return out


def voicings(chords, lo=53, hi=72, size=4):
    """聲部走最近的路，手感像真的樂手在換和弦。"""
    prev, out = None, []
    for _, _, root, q in chords:
        pcs = [(root + i) % 12 for i in QUAL[q]][:size]
        best = None
        for base in range(lo, lo + 13):
            v = sorted(base + ((p - base) % 12) for p in pcs)
            if v[-1] > hi + 3:
                continue
            for k in range(len(v)):
                w = sorted(v[k:] + [n + 12 for n in v[:k]])
                if w[0] < lo or w[-1] > hi:
                    continue
                gaps = np.diff(w)
                cost = 3 * sum(g == 1 for g in gaps) + (2 if w[0] < 55 else 0) + 0.15 * abs(np.mean(w) - (lo + hi) / 2)
                if prev:
                    cost += sum(min(abs(a - b) for b in prev) for a in w) + 0.5 * abs(w[-1] - prev[-1])
                    # 最高音一直不動會變成嗡嗡的長音，稍微推它走一步
                    cost += 2.5 * (w[-1] == prev[-1]) + 1.0 * (w[0] == prev[0])
                if best is None or cost < best[0]:
                    best = (cost, w)
        prev = best[1]
        out.append(best[1])
    return out


def at(chords, beat):
    beat = beat % (chords[-1][0] + chords[-1][1])
    for i, c in enumerate(chords):
        if c[0] <= beat < c[0] + c[1]:
            return i, c
    raise IndexError(beat)


def walk(rng, chords, lo=31, hi=50, start=0, end=None):
    """走路低音：一拍和弦音，換和弦前一拍用靠近音帶過去。"""
    out, cur = [], 38
    end = end or chords[-1][0] + chords[-1][1]
    inside = [c for c in chords if start <= c[0] < end]

    def near(pc, ref):
        c = [n for n in range(lo, hi + 1) if n % 12 == pc % 12]
        return min(c, key=lambda n: abs(n - ref) + (3 if n == ref else 0))

    for i, (b, d, root, q) in enumerate(inside):
        nxt = inside[(i + 1) % len(inside)]
        r = near(root, cur)
        tgt = near(nxt[2], r)
        third, fifth = QUAL[q][0] if q[:1] != 'm' or q.startswith('maj') else 3, 6 if q == 'm7b5' else 7
        if d == 4:
            up = r < 40 if rng.random() < 0.8 else r >= 40
            mid = [near(root + third, r + (4 if up else -8)), near(root + fifth, r + (7 if up else -5))]
            if rng.random() < 0.35:
                mid = [near(root + 2, r + 2), near(root + third, r + third)]
            ap = tgt + (1 if rng.random() < 0.45 else -1) if tgt != r else near(root + fifth, r)
            seq = [r, *mid, ap]
        else:
            seq = [r, tgt + (-1 if rng.random() < 0.5 else 1) if tgt != r else near(root + fifth, r)]
        for k, n in enumerate(seq):
            out.append((b + k, int(np.clip(n, lo - 1, hi + 1))))
        cur = seq[-1]
    return out
