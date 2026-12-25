"""用法：python3 render.py <快取資料夾> <輸出資料夾> [檔名開頭…]
每首輸出一個無縫循環的 WAV，外加一行量測。試聽檔另外由 audition.py 做。"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import soundfile as sf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import QUAL, SR, Bank, at, loudness  # noqa: E402
from songs import SONGS  # noqa: E402


def db(x):
    return 20 * np.log10(np.sqrt(np.mean(x**2)) + 1e-9)


def bands(x):
    f = np.abs(np.fft.rfft(x.mean(axis=1))) ** 2
    hz = np.fft.rfftfreq(len(x), 1 / SR)
    tot = f.sum()
    return [round(float(10 * np.log10(f[(hz >= a) & (hz < b)].sum() / tot + 1e-9)), 1) for a, b in
            ((30, 120), (120, 400), (400, 1500), (1500, 5000), (5000, 16000))]


def audit(song, ch, leads):
    """旋律在正拍上和和弦打架的地方：半音高於和弦音（小九度），或根本不在音階裡。"""
    bad = []
    for k in leads:
        for beat, dur, n, v, *_ in song.tracks[k].notes:
            if dur < 0.75 and beat % 1:
                continue
            i, (b0, d, root, q) = at(ch, beat)
            rel = (n - root) % 12
            tones = {t % 12 for t in QUAL[q]} | {0}
            if rel not in tones and (rel - 1) % 12 in tones and not (rel == 1 and 'b9' in q):
                bad.append(f'{k}@{int(beat // 4) + 1}.{beat % 4 + 1:g}:{rel}/{q}')
    return bad


def run(args):
    name, bank, out = args
    s, ch, leads = SONGS[name][1](Bank(bank))
    y, st = s.mix()
    sf.write(f'{out}/{name}.wav', y, SR, subtype='PCM_24')
    lead = sum(st[k] for k in leads if k in st)
    rest = sum(v for k, v in st.items() if k not in leads)
    bar = int(s.n / s.bars)
    per = [round(float(db(y[i * bar : (i + 1) * bar])), 1) for i in range(s.bars)]
    w = int(0.05 * SR)
    seam = db(y[:w]) - db(y[-w:])
    jump = float(np.abs(y[0] - y[-1]).max())
    typ = float(np.percentile(np.abs(np.diff(y, axis=0)).max(axis=1), 99.9))
    mono = db(y.mean(axis=1)[:, None]) - db(y)
    lines = [f'{name}: {s.n / SR:.2f} 秒 {loudness(y):.1f} LUFS 峰值 {20 * np.log10(np.abs(y).max()):.1f} 動態 {20 * np.log10(np.abs(y).max()) - db(y):.1f}',
             f'  旋律比伴奏 {db(lead) - db(rest):+.1f} dB 頻段 {bands(y)} 單聲道 {mono:+.1f} 接點差 {jump:.4f}（一般 {typ:.4f}）',
             f'  每小節 {per}', f'  打架音 {audit(s, ch, leads)}',
             '  各軌 ' + ' '.join(f'{k}{loudness(v) if np.abs(v).max() > 0 else -99:.0f}' for k, v in st.items())]
    return '\n'.join(lines)


if __name__ == '__main__':
    bank, out, pick = sys.argv[1], sys.argv[2], sys.argv[3:]
    os.makedirs(out, exist_ok=True)
    names = [n for n in SONGS if not pick or any(n.startswith(p) for p in pick)]
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(run, [(n, bank, out) for n in names]):
            print(r, flush=True)
