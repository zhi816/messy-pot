"""把 CC0 真樂器錄音整理成取樣庫：找起音點、量實際音高和響度、存成快取。

用法：python3 -I bank.py <取樣來源資料夾> <快取資料夾>
來源見 THIRD_PARTY_NOTICES.md；錄音本身不進 repo。
"""
import glob
import os
import pickle
import re
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

SR = 44100
PC = {'c': 0, 'd': 2, 'e': 4, 'f': 5, 'g': 7, 'a': 9, 'b': 11}
V = 'VCSL/'
I = V + 'Idiophones/Struck Idiophones/'
O = 'VSCO-2-CE/'
D = 'karoryfer.big-rusty-drums/Samples/'

# 名稱: (檔案樣式, 抓音名, 抓力度, 諧波類型, 最長秒數)
NOTE = r'_([A-Ga-g][#b]?)(-?\d)'
PITCHED = {
    'piano': (V + 'Chordophones/Zithers/Upright Piano, Knight/Sustains/*.wav', NOTE, r'vl(\d)', 'h', 5),
    'guitar': ('karoryfer.shinyguitar/Samples/acoustic/*_vl*_rr*_1.wav', r'()([a-g]b?\d)_vl', r'vl(\d)', 'h', 4),
    'bass': ('karoryfer.sneakybass/Samples/pluck/*_rr*.wav', r'_([a-g]b?)(\d)_pluck', None, 'h', 3),
    'bassf': ('karoryfer.sneakybass/Samples/finger/*_rr*.wav', r'_([a-g]b?)(\d)_finger', None, 'h', 3),
    'vibes': (I + 'Vibraphone/Soft Mallets/*.wav', NOTE, r'_v(\d)', 'm', 6),
    'marimba': (I + 'Marimba/Marimba_hit*.wav', NOTE, r'_(soft|med|loud)', 'm', 2.5),
    'xylo': (I + 'Xylophone/Medium Mallets/*.wav', NOTE, r'_(pp|ff)', 'm', 1.5),
    'glock': (I + 'Glockenspiel/*.wav', NOTE, r'_(soft|medium|loud)', 'm', 3),
    'tranh': (V + 'Chordophones/Zithers/Dan Tranh/Normal/*.wav', r'/([A-Gb][#]?)(\d)_m?f', r'_(mf|ff|f)_', 'h', 4),
    'recorder': (V + 'Aerophones/Edge-blown Aerophones/Baroque Alto Recorder/SusVib/*.wav', NOTE, None, 'h', 5),
    'recstac': (V + 'Aerophones/Edge-blown Aerophones/Baroque Alto Recorder/Staccato/*.wav', NOTE, None, 'h', 1.5),
    'clar': (O + 'Woodwinds/Clarinet/susLong/*.wav', NOTE, r'_v(\d)', 'h', 5),
    'clarstac': (O + 'Woodwinds/Clarinet/stac/*.wav', NOTE, r'_v(\d)', 'h', 1.5),
    'flute': (O + 'Woodwinds/Flute/susvib/*.wav', NOTE, None, 'h', 5),
    'flutestac': (O + 'Woodwinds/Flute/stac/*.wav', NOTE, r'_v(\d)', 'h', 1.5),
    'bassoon': (O + 'Woodwinds/Bassoon/stac/*.wav', NOTE, r'_v(\d)', 'h', 1.5),
    'pizz': (O + 'Strings/Violin Section/Pizz/*.wav', NOTE, r'_v(\d)', 'h', 2),
    'vpizz': (O + 'Strings/Viola Section/pizz/*.wav', NOTE, r'_v(\d)', 'h', 2),
    'cpizz': (O + 'Strings/Cello Section/pizzT/*.wav', NOTE, r'_v(\d)', 'h', 2),
    'strings': (O + 'Strings/Violin Section/susVib/*.wav', NOTE, r'_v(\d)', 'h', 6),
    'violas': (O + 'Strings/Viola Section/susvib/*.wav', NOTE, r'_v(\d)', 'h', 6),
    'mute': (O + 'Brass/Trumpet/harmonM-sus/*.wav', NOTE, r'_v(\d)', 'h', 4),
    'strum': (V + 'Chordophones/Composite Chordophones/Strumstick/Finger/*.wav', NOTE, None, 'h', 3),
}
# 鼓組：各支麥克風照比例混在一起
HITS = {
    'kick': ([(D + 'kick_24/kick/kick/*.flac', 1.0), (D + 'kick_24/kick/oh/*.flac', 0.6)], r'vl(\d+)', 1.0),
    'brush': ([(D + 'snare_14/brush/top/*.flac', 1.0), (D + 'snare_14/brush/oh/*.flac', 0.8)], r'vl(\d+)', 1.0),
    'stir': ([(D + 'snare_14/bstir/top/*.wav', 1.0), (D + 'snare_14/bstir/oh/*.wav', 0.7)], r'dl(\d+)', 2.0),
    'side': ([(D + 'snare_14/sidestick/top/*.flac', 1.0), (D + 'snare_14/sidestick/oh/*.flac', 0.9)], r'vl(\d+)', 0.8),
    'snare': ([(D + 'snare_14/center/top/*.flac', 1.0), (D + 'snare_14/center/oh/*.flac', 0.9)], r'vl(\d+)', 1.0),
    'hat': ([(D + 'hihat_14/tc/cl/*.flac', 1.0), (D + 'hihat_14/tc/oh/*.flac', 0.6)], r'vl(\d+)', 0.6),
    'hatb': ([(D + 'hihat_14/tc_brush/cl/*.flac', 1.0), (D + 'hihat_14/tc_brush/oh/*.flac', 0.6)], r'vl(\d+)', 0.6),
    'hato': ([(D + 'hihat_14/qo/cl/*.flac', 1.0), (D + 'hihat_14/qo/oh/*.flac', 0.6)], r'vl(\d+)', 1.2),
    'chik': ([(D + 'hihat_14/chik/cl/*.flac', 1.0), (D + 'hihat_14/chik/oh/*.flac', 0.6)], r'vl(\d+)', 0.6),
    'ride': ([(D + 'ride_22/rd/cl/*.flac', 0.8), (D + 'ride_22/rd/oh/*.flac', 1.0)], r'vl(\d+)', 3.0),
    'rideb': ([(D + 'ride_22/brush/cl/*.flac', 0.8), (D + 'ride_22/brush/oh/*.flac', 1.0)], r'vl(\d+)', 2.5),
    'crashb': ([(D + 'crash_17/brush/cl/*.flac', 0.6), (D + 'crash_17/brush/oh/*.flac', 1.0)], r'vl(\d+)', 3.5),
    'shakerd': ([(I + 'Shaker, Small/Mid_ShakerHighFaster_Down*.wav', 1)], None, 0.5),
    'shakeru': ([(I + 'Shaker, Small/Mid_ShakerHighFaster_Up*.wav', 1)], None, 0.5),
    'clave': ([(I + 'Claves/Claves1_Hit*.wav', 1)], r'_v(\d)', 0.6),
    'wood': ([(I + 'Woodblock/wood_click3*.wav', 1)], r'vl(\d)', 0.6),
    'woodlo': ([(I + 'Woodblock/wood_click_*.wav', 1)], None, 0.6),
    'tamb': ([(I + 'Tambourine 1/Tamb1_Hit*.wav', 1)], r'_v(\d)', 0.8),
    'clap': ([(I + 'Claps/Clap_rr*.wav', 1)], None, 0.7),
    'tri': ([(I + 'Triangles/Triangle3_Hit_*.wav', 1)], r'_v(\d)', 2.5),
    'trim': ([(I + 'Triangles/Triangle3_HitFM_*.wav', 1)], r'_v(\d)', 0.5),
    'fcym': ([(I + 'Finger Cymbals/*.wav', 1)], None, 3.0),
    'guiro': ([(I + 'Guiro/Guiro_Hit*.wav', 1)], None, 0.5),
}
LAYER = {'soft': 1, 'pp': 1, 'med': 2, 'medium': 2, 'mf': 1, 'f': 2, 'loud': 3, 'ff': 3}


def load(path: str, seconds: float) -> np.ndarray:
    x, sr = sf.read(path, dtype='float32', always_2d=True, frames=int((seconds + 1.5) * 96000))
    if x.shape[1] == 1:
        x = np.repeat(x, 2, axis=1)
    x = x[:, :2]
    if sr != SR:
        g = np.gcd(sr, SR)
        x = resample_poly(x, SR // g, sr // g, axis=0).astype('float32')
    return x


def onset(x: np.ndarray, rel: float = 0.05) -> int:
    e = np.abs(x).max(axis=1)
    k = 64
    env = e[: len(e) // k * k].reshape(-1, k).max(axis=1)
    peak = env[: int(1.2 * SR / k)].max()
    return max(0, int(np.argmax(env > peak * rel)) * k - 48)


def finish(x: np.ndarray, at: int, seconds: float) -> np.ndarray:
    x = x[at : at + int(seconds * SR)].copy()
    f = min(len(x) // 4, int(0.15 * SR))
    x[-f:] *= np.linspace(1, 0, f)[:, None] ** 2
    x[:32] *= np.linspace(0, 1, 32)[:, None]
    return x


def loud(x: np.ndarray, win: float = 0.25) -> float:
    """最響的一段的 RMS，用來把各顆錄音調成一樣大聲。"""
    n = min(len(x), int(win * SR))
    e = np.cumsum((x**2).mean(axis=1))
    if len(e) <= n:
        return float(np.sqrt(e[-1] / max(1, len(e))))
    return float(np.sqrt((e[n:] - e[:-n]).max() / n))


def pitch(x: np.ndarray, kind: str, named: int) -> tuple[int, float]:
    """回傳 (八度差, 音分差)。各音色庫的八度寫法不同，所以用量的。"""
    m = x.mean(axis=1)
    a = m[int(0.06 * SR) : int(0.9 * SR)]
    if len(a) < 4000:
        a = m
    n = 1 << 18
    spec = np.abs(np.fft.rfft(a * np.hanning(len(a)), n))
    df = SR / n
    best = (-1.0, 0, 0.0)
    harm = [1, 2, 3, 4, 5, 6] if kind == 'h' else [1]
    for octave in (-12, 0, 12, 24):
        f = 440 * 2 ** ((named + octave - 69) / 12)
        if f < 28 or f > 5000:
            continue
        cents = np.arange(-70, 71, 2)
        score = np.zeros(len(cents))
        for h in harm:
            idx = np.round(f * h * 2 ** (cents / 1200) / df).astype(int)
            idx = np.minimum(idx, len(spec) - 1)
            score += np.log(spec[idx] + 1e-3 * spec.max())
        score /= len(harm)
        i = int(np.argmax(score))
        if score[i] > best[0] or best[0] == -1.0:
            best = (score[i], octave, float(cents[i]))
    return best[1], best[2]


def one(job):
    name, path, midi, layer, kind, secs = job
    x = load(path, secs)
    at = onset(x, 0.12 if name in ('clar', 'flute', 'recorder', 'strings', 'violas', 'mute') else 0.05)
    x = finish(x, at, secs)
    o, c = pitch(x, kind, midi)
    return name, midi, layer, o, c, loud(x), x, os.path.basename(path)


def build(root: str, out: str) -> None:
    os.makedirs(out, exist_ok=True)
    jobs = []
    for name, (pat, nre, vre, kind, secs) in PITCHED.items():
        for p in sorted(glob.glob(os.path.join(root, pat))):
            m = re.search(nre, p)
            if not m:
                continue
            tok = (m.group(1) + m.group(2)).lower()
            pc, acc, octv = re.match(r'([a-g])([#b]?)(-?\d)', tok).groups()
            midi = PC[pc] + {'#': 1, 'b': -1, '': 0}[acc] + 12 * (int(octv) + 1)
            layer = 1
            if vre:
                g = re.search(vre, os.path.basename(p)).group(1)
                layer = LAYER[g] if g in LAYER else int(g)
            jobs.append((name, p, midi, layer, kind, secs))
    bank: dict[str, list] = {}
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(one, jobs, chunksize=8):
            bank.setdefault(r[0], []).append(r[1:])
    for name, rows in bank.items():
        octs = [r[2] for r in rows]
        octave = max(set(octs), key=octs.count)
        good = [r for r in rows if r[2] == octave]
        mid = float(np.median([r[3] for r in good]))
        notes = []
        for midi, layer, o, c, lv, x, f in rows:
            cents = c if o == octave and abs(c) < 66 else mid
            notes.append(dict(midi=midi + octave, layer=layer, cents=cents, loud=lv, x=x, file=f))
        pickle.dump(notes, open(f'{out}/{name}.pkl', 'wb'))
        ms = sorted({n['midi'] for n in notes})
        print(f"{name:10s} {len(notes):3d} 顆 八度 {octave:+d} 一致 {len(good)}/{len(rows)} 音域 {ms[0]}-{ms[-1]} "
              f"音分中位 {mid:+.0f} 範圍 {min(n['cents'] for n in notes):+.0f}..{max(n['cents'] for n in notes):+.0f}")
    for name, (mics, vre, secs) in HITS.items():
        hits = []
        first = sorted(glob.glob(os.path.join(root, mics[0][0])))
        for p in first:
            base = os.path.basename(p)
            mix, at = None, 0
            for pat, g in mics:
                q = p if pat == mics[0][0] else os.path.join(root, os.path.dirname(pat), base)
                if not os.path.exists(q):
                    continue
                y = load(q, secs) * g
                if mix is None:
                    mix, at = y, onset(y)
                else:
                    n = min(len(mix), len(y))
                    mix = mix[:n] + y[:n]
            x = finish(mix, at, secs)
            layer = int(re.search(vre, base).group(1)) if vre else 1
            hits.append(dict(layer=layer, loud=loud(x, 0.05), x=x, file=base))
        pickle.dump(hits, open(f'{out}/{name}.pkl', 'wb'))
        print(f"{name:10s} {len(hits):3d} 下 層 {sorted({h['layer'] for h in hits})}")


if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
