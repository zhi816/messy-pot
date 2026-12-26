"""用法：python3 audition.py <WAV 資料夾> <輸出資料夾>
試聽檔：整段循環一次，再接回開頭十幾秒後淡出，這樣聽得到接點。AAC，iPhone 可以直接播。"""
import glob
import os
import subprocess
import sys

import numpy as np
import soundfile as sf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from songs import SONGS  # noqa: E402

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
for p in sorted(glob.glob(src + '/*.wav')):
    x, sr = sf.read(p)
    loops = 2 if len(x) / sr < 30 else 1
    y = np.concatenate([x] * (loops + 1))[: len(x) * loops + 14 * sr]
    y[-4 * sr :] *= (np.linspace(1, 0, 4 * sr) ** 1.5)[:, None]
    name = SONGS[os.path.splitext(os.path.basename(p))[0]][0]
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f64le', '-ar', str(sr), '-ac', '2', '-i', '-', '-c:a', 'aac',
                    '-b:a', '192k', '-movflags', '+faststart', '-metadata', f'title={name}', f'{out}/{name}.m4a'],
                   input=y.astype('float64').tobytes(), check=True)
