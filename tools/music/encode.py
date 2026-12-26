"""把無損循環轉成遊戲用的 AAC（m4a）。

用法：python3 tools/music/encode.py <無損循環資料夾> assets/music

每個檔前後各多接 PAD 秒的循環。編碼器會在開頭塞一小段空白，每個瀏覽器去掉的長度不同；
前後都有循環本身的聲音，播放時從 PAD 循環到 PAD + 循環秒數，就不受影響。
印出的秒數要和 src/client/audio/tracks.ts 的 loop 一致（有測試會比對檔名）。
"""
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

from songs import SONGS

PAD = 0.25
RATE = '112k'
# 高頻改成雜訊或合併左右聲道的省法會讓接點前後對不上，關掉
PLAIN = ['-aac_pns', '0', '-aac_is', '0']

src, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
for name in SONGS:
    path = next(p for p in (src / f'{name}.flac', src / f'{name}.wav') if p.exists())
    y, sr = sf.read(path)
    pad = round(PAD * sr)
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / 'loop.wav'
        sf.write(wav, np.concatenate([y[-pad:], y, y[:pad]]), sr, subtype='PCM_24')
        target = out / f'{name}.m4a'
        subprocess.run(
            ['ffmpeg', '-y', '-v', 'error', '-i', wav, '-map_metadata', '-1', '-fflags', '+bitexact',
             '-flags:a', '+bitexact', '-c:a', 'aac', '-b:a', RATE, *PLAIN, '-movflags', '+faststart', target],
            check=True)
    print(f'{name:22} loop {len(y) / sr:.6f} s  {target.stat().st_size / 1024:7.1f} KB')
