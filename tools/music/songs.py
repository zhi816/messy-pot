"""一鍋亂的背景音樂：原創曲譜和編曲。旋律逐音寫在這裡，沒有取用任何現成曲子。"""
import numpy as np

from engine import Song, midi, parse, voicings, at, walk, QUAL


def near(pc, ref):
    return ref + ((pc - ref + 6) % 12) - 6


def grace(s, key, beat, notes, target_vel, step=0.045):
    """裝飾音：主音前面快速帶上來的幾顆。"""
    for i, n in enumerate(notes):
        s.add(key, beat, 0.2, midi(n), target_vel * (0.55 + 0.1 * i), shift=-(len(notes) - i) * step)


# 相對主旋律（0）的響度。鼓是輕的，但手機喇叭上要聽得到拍子。
LEVEL = {
    'bass': -4, 'guitar': -7, 'piano': -5, 'violas': -11.5, 'strings': -11.5, 'pizz': -8.5, 'vpizz': -9.5, 'cpizz': -12,
    'osti': -7, 'xylo': -8, 'glock': -13, 'kick': -13, 'side': -13, 'brush': -12, 'stir': -21, 'chik': -18,
    'hat': -16, 'ride': -16, 'crash': -19, 'shd': -17, 'shu': -19, 'clap': -17, 'wood': -17, 'woodl': -19,
    'clave': -21, 'guiro': -21, 'tri': -24, 'trim': -25, 'fcym': -24, 'tamb': -20, 'ghost': -25,
}


def levels(leads, **more):
    return {**LEVEL, **{k: 0 for k in leads}, **more}


# ------------------------------------------------------------ 1 大廳：開店前的咖啡
def lobby(bank):
    s = Song(112, 32, bank, seed=11, room=1.0)
    s.track('vibes', 'vibes', -2.0, 0.12, 0.26, hp=180, eq=[('pk', 500, -2, 0.9), ('hs', 5000, 2, 0.7)])
    s.track('flute', 'flute', -2.5, -0.12, 0.28, hp=230, eq=[('pk', 2600, -2, 1.0)])
    s.track('guitar', 'guitar', -7.0, -0.38, 0.12, hp=140, eq=[('pk', 260, -3, 0.9), ('hs', 4500, 2.5, 0.7)])
    s.track('piano', 'piano', -11.5, 0.42, 0.24, hp=200, eq=[('pk', 350, -3, 0.8)])
    s.track('violas', 'violas', -15.5, 0.3, 0.35, hp=220, lp=6000)
    s.track('strings', 'strings', -17.0, -0.3, 0.35, hp=260, lp=7000)
    s.track('bass', 'bass', -4.0, 0, 0.04, hp=38, lp=3800, eq=[('pk', 90, 1.0, 0.8), ('pk', 280, -3, 0.9), ('pk', 900, 5, 0.8)])
    s.track('side', 'side', -18.0, 0.2, 0.2, hp=300)
    s.track('brush', 'brush', -21.0, 0.05, 0.12, hp=250)
    s.track('shd', 'shakerd', -23.0, 0.45, 0.1, hp=2500)
    s.track('shu', 'shakeru', -25.0, 0.45, 0.1, hp=2500)
    s.track('kick', 'kick', -17.0, 0, 0.03, hp=40, lp=2500)
    s.track('glock', 'glock', -23.0, -0.4, 0.4, hp=800)
    s.track('tri', 'tri', -29.0, 0.5, 0.3, hp=2000)
    s.track('crash', 'crashb', -27.0, -0.35, 0.25, hp=500)

    A1 = 'Fmaj9 | Eb9#11 | Dm9 | G13 | Gm9 | C13 | Fmaj9 Dm9 | Gm9 C13 |'
    A2 = 'Fmaj9 | Eb9#11 | Dm9 | G13 | Gm9 | C13 | Fmaj9 | Cm9 F13 |'
    B = 'Bbmaj9 | Bbm6 | Am7 | D7b9 | Gm9 | Bbm6 | Am7 D7b9 | Gm9 C13 |'
    A3 = 'Fmaj9 | Eb9#11 | Dm9 | G13 | Gm9 | C13 | Fmaj9 Dm9 | Gm9 C13sus |'
    ch = parse(A1 + A2 + B + A3)
    vo = voicings(ch, 52, 70)

    tune = ('r/.5 C5/.5 A4/.5 C5/.5 E5/1.5 D5/.5 | C5/1 A4/.5 G4/1.5 r/1 |'
            'r/.5 A4/.5 F4/.5 A4/.5 C5/1.5 B4/.5 | A4/1 F4/.5 E4/1.5 r/1 |'
            'r/.5 D5/.5 Bb4/.5 D5/.5 F5/1.5 E5/.5 | D5/1 Bb4/.5 A4/1.5 r/1 |')
    a1 = tune + 'r/.5 G4/.5 A4/.5 C5/.5 E5/1 D5/1 | C5/1.5 D5/.5 r/2 |'
    a2 = ('r/.5 C5/.5 A4/.5 C5/.5 E5/1.5 D5/.5~ | C5/1~ A4/.5 G4/1.5 r/1 |'
          'r/.5 A4/.5 F4/.5 A4/.5 C5/1 D5/.5~ E5/.5~ | F5/1 E5/.5~ D5/1.5 r/1 |'
          'r/.5 D5/.5 Bb4/.5 D5/.5 F5/1 G5/.5~ F5/.5~ | E5/1 D5/.5~ A4/1.5 r/1 |'
          'r/.5 G4/.5 A4/.5 C5/.5 F5/2 | Eb5/1 D5/.5~ C5/1.5 r/1 |')
    b = ('D5/2.5 C5/.5 D5/.5~ F5/.5~ | Db5/2.5 C5/.5 Bb4/.5~ C5/.5~ | C5/1 B4/.5~ A4/1 r/.5 E4/.5 G4/.5~ | '
         'A4/1 C5/.5~ Eb5/1.5 D5/1~ |')
    b2 = ('D5/2.5 C5/.5 D5/.5 F5/.5 | Db5/2.5 F5/.5 G5/.5 F5/.5 | E5/1.5 C5/.5 A4/1 Eb5/.5 D5/.5 | D5/1 Bb4/.5 A4/1.5 r/1 |')
    s.line('vibes', a1, 0, 0.62)
    s.line('flute', a2, 8, 0.62)
    s.line('flute', b, 16, 0.6)
    s.line('vibes', b2, 20, 0.66)
    s.line('vibes', a1, 24, 0.6)
    # 最後一段長笛在上方唱長音，和鐵琴對話
    s.line('flute', 'r/2 G5/2 | F5/1.5 Eb5/.5~ C5/2~ | r/2 A5/2 | G5/1.5 F5/.5~ E5/2~ | r/2 A5/1 G5/1~ | E5/1.5 D5/.5~ C5/2~ | C5/2 r/2 | r/4 |', 24, 0.5)
    # 鋼琴只在句尾回一句
    for bar, txt in ((1, 'r/3 F5/.5, G5/.5,'), (3, 'r/2.5 B4/.5, D5/.5, E5/.5,'), (5, 'r/3 E5/.5, G5/.5,'),
                     (7, 'r/2 F5/.5, E5/.5, D5/.5, Bb4/.5,'), (9, 'r/3 A5/.5, F5/.5,'), (13, 'r/2.5 Bb4/.5, D5/.5, E5/.5,'),
                     (15, 'r/2.5 Eb5/.5, G5/.5, A5/.5,'), (19, 'r/2.5 F#5/.5, A5/.5, C6/.5,'), (23, 'r/2.5 E5/.5, G5/.5, Bb5/.5,'),
                     (31, 'r/2 F5/.5, G5/.5, Bb5/.5, A5/.5,')):
        s.line('piano', txt, bar, 0.62)
    # 吉他：兩小節一輪的切分，每八小節換一種
    pats = [([0, 1, 2.5], [0, 1.5, 3]), ([0, 1.5, 2.5], [.5, 1.5, 3]), ([0, 1, 2.5, 3.5], [1, 2.5]), ([0, 1, 2.5], [.5, 1.5, 3])]
    for bar in range(32):
        for p in pats[bar // 8][bar % 2]:
            i, c = at(ch, bar * 4 + p + (0.5 if p % 1 else 0))
            for k, n in enumerate(vo[i]):
                s.add('guitar', bar * 4 + p, 0.42 if p % 1 else 0.7, n, 0.52 + 0.08 * (p == 0) + 0.03 * k, shift=0.007 * k)
    # 低音：附點帶五度，句尾用靠近音
    ref = 36
    for i, (b0, d, root, q) in enumerate(ch):
        r = near(root, 36)
        r = r + 12 if r < 31 else r
        f = r + (6 if q == 'm7b5' else 7)
        f = f - 12 if f > 45 else f
        nx = near(ch[(i + 1) % len(ch)][2], r)
        nx = nx + 12 if nx < 31 else nx
        if d == 4:
            s.add('bass', b0, 1.4, r, 0.74)
            s.add('bass', b0 + 1.5, 0.45, f, 0.56)
            s.add('bass', b0 + 2, 1.4, f, 0.68)
            s.add('bass', b0 + 3.5, 0.45, nx + (1 if (i % 3) else -1) if i % 2 else r, 0.5)
        else:
            s.add('bass', b0, 1.4, r, 0.72)
            s.add('bass', b0 + 1.5, 0.45, f if i % 2 else nx + 1, 0.52)
    # 弦樂：B 段和最後一段鋪底，只拉兩個引導音
    for i, (b0, d, root, q) in enumerate(ch):
        if 64 <= b0 < 96 or b0 >= 96:
            a, bb = sorted(near((root + x) % 12, 60) for x in (QUAL[q][0], QUAL[q][2]))
            s.add('violas', b0, d * 0.98, a, 0.5, slur=i % 4 != 0)
            s.add('strings', b0, d * 0.98, bb + (12 if bb < 58 else 0), 0.45, slur=i % 4 != 0)
    # 打擊
    for bar in range(32):
        soft = 0.85 if bar < 8 else 1.0
        for e in range(8):
            t = bar * 4 + e / 2
            s.add('shd' if e % 2 == 0 else 'shu', t, 0, 0, (0.62 if e % 4 == 2 else 0.5) * soft)
        for h in ([0, 3, 6] if bar % 2 == 0 else [2, 5]):
            if bar >= 4:
                s.add('side', bar * 4 + h / 2, 0, 0, 0.45 * soft)
        for h, v in ((0, 0.5), (1.5, 0.3), (2, 0.42), (3.5, 0.3)):
            s.add('kick', bar * 4 + h, 0, 0, v * soft)
        if bar >= 8:
            for h, v in ((1, 0.35), (3, 0.42)):
                s.add('brush', bar * 4 + h, 0, 0, v)
        if bar in (15, 23, 31):
            for k, h in enumerate((3, 3.25, 3.5, 3.75)):
                s.add('brush', bar * 4 + h, 0, 0, 0.35 + 0.07 * k)
        if bar in (0, 16, 24):
            s.add('crash', bar * 4, 0, 0, 0.35)
        if bar in (8, 20, 28):
            s.add('tri', bar * 4, 0, 0, 0.4)
    for bar, ns in ((16, ('F5', 'A5', 'D6')), (24, ('G5', 'C6', 'E6'))):
        for k, n in enumerate(ns):
            s.add('glock', bar * 4 + k * 0.5, 1.5, midi(n), 0.45)
    s.balance(levels(['vibes', 'flute'], piano=-4.5))
    return s, ch, ['vibes', 'flute']


# ------------------------------------------------------------ 2 披薩館：麵團在天上轉
PIZZA_A = 'G6 | G6 E7b9 | Am7 | D9 | Bm7 E7b9 | A9 | Am7 D9 | G6 D13 |'
PIZZA_A2 = 'G6 | G6 E7b9 | Am7 | D9 | Bm7 E7b9 | A9 | Am7 D9 | G6 D7b9 |'
PIZZA_B = 'Gm | Gm | Cm7 | D7b9 | Gm | Eb9 | Am7b5 | D7b9 |'
PIZZA_T1 = ('B4/.5. B4/.5. r/.5 D5/.5 E5/.5~ D5/.5~ B4/1 | G4/.5 A4/.5 B4/.5 r/.5 G#4/1. B4/1 |'
            'C5/.5. C5/.5. r/.5 E5/.5 F#5/.5~ E5/.5~ C5/1 | A4/.5 B4/.5 C5/.5 r/.5 F#4/1. r/1 |'
            'D5/.5 F#5/.5~ A5/.5~ F#5/.5 F5/.5 D5/.5~ B4/.5~ G#4/.5 | A4/.5 C#5/.5~ E5/.5~ G5/1 F#5/.5~ E5/1~ |'
            'r/.5 E5/.5 C5/.5~ A4/.5~ F#4/.5 A4/.5~ C5/.5~ E5/.5 |')
PIZZA_T2 = ('B4/.5. B4/.5. r/.5 D5/.5 G5/.5~ F#5/.5~ E5/1 | D5/.5 B4/.5 G4/.5 r/.5 G#4/1. B4/1 |'
            'C5/.5. C5/.5. r/.5 E5/.5 A5/.5~ G5/.5~ E5/1 | F#5/.5 E5/.5 C5/.5 r/.5 A4/1. r/1 |'
            'D5/.5 E5/.5~ F#5/.5~ A5/.5 G#5/.5 F5/.5~ D5/.5~ B4/.5 | C#5/1 E5/.5~ G5/1 F#5/.5~ E5/1~ |'
            'C5/.5 E5/.5~ A5/.5~ G5/.5 F#5/.5 E5/.5~ C5/.5~ A4/.5 |')
PIZZA_TB = ('D5/.5. D5/.5. Eb5/.5 D5/.5~ C5/.5 Bb4/.5~ A4/.5 Bb4/.5~ | G4/1. D5/1. G5/1> r/1 |'
            'C5/.5. C5/.5. D5/.5 C5/.5~ Bb4/.5 A4/.5~ G4/.5 A4/.5~ | F#4/1. A4/1. C5/.5 Eb5/.5~ D5/1~ |'
            'D5/.5. D5/.5. Eb5/.5 D5/.5~ C5/.5 Bb4/.5~ A4/.5 Bb4/.5~ | G4/1. Bb4/1. Db5/1> r/1 |'
            'C5/.5 Eb5/.5~ G5/.5~ Eb5/.5 C5/.5 A4/.5~ G4/.5~ A4/.5 | F#4/.5 A4/.5~ C5/.5~ Eb5/.5 D5/1.> r/1 |')


def swing_band(s, ch, vo, start, bars, bassline, comp='pompe', drums=1.0, up=0):
    """節奏組：吉他一拍一刷、低音、刷子鼓。"""
    for bar in range(start, start + bars):
        for bt in range(4):
            i, c = at(ch, bar * 4 + bt)
            v = vo[i][:4]
            off = bt % 2
            for k, n in enumerate(v if not off else v[::-1] if bar % 4 == 3 else v):
                s.add('guitar', bar * 4 + bt, 0.26 if off else 0.5, n, (0.62 if off else 0.5), shift=0.006 * k)
        if bar % 4 == 3:
            i, c = at(ch, bar * 4 + 3.5)
            for k, n in enumerate(vo[i][:4]):
                s.add('guitar', bar * 4 + 3.5, 0.2, n, 0.45, shift=0.006 * k)
        for h, v in ((0, 0.42), (1, 0.62), (2, 0.42), (3, 0.62)):
            s.add('brush', bar * 4 + h, 0, 0, v * drums)
        for h in (1.5, 3.5):
            s.add('brush', bar * 4 + h, 0, 0, 0.3 * drums)
        s.add('stir', bar * 4, 1.9, 0, 0.5 * drums)
        s.add('stir', bar * 4 + 2, 1.9, 0, 0.5 * drums)
        for h in (1, 3):
            s.add('chik', bar * 4 + h, 0, 0, 0.5 * drums)
        for h in (0, 2):
            s.add('kick', bar * 4 + h, 0, 0, 0.42 * drums)
    if bassline == 'two':
        for i, (b0, d, root, q) in enumerate(ch):
            if not start * 4 <= b0 < (start + bars) * 4:
                continue
            r = near(root, 38 + (1 if i % 2 else -1))
            r = r + 12 if r < 31 else r
            f = r - 5 if r - 5 >= 31 else r + 7
            f = f - 1 if q == 'm7b5' and f > r else f + (-1 if q == 'm7b5' else 0) if q == 'm7b5' else f
            s.add('bass', b0, 0.9, r, 0.76)
            if d == 4:
                s.add('bass', b0 + 2, 0.9, f, 0.68)
                nx = near(ch[(i + 1) % len(ch)][2], r)
                nx = nx + 12 if nx < 31 else nx
                s.add('bass', b0 + 3.5, 0.4, nx + (1 if i % 2 else -1), 0.45)
    else:
        for b, n in walk(s.rng, ch, start=start * 4, end=(start + bars) * 4):
            s.add('bass', b, 0.92, n, 0.74 if b % 2 == 0 else 0.68)


def pizza_tracks(s):
    s.track('clar', 'clar', -1.5, -0.08, 0.2, hp=200, eq=[('pk', 1300, -1.5, 0.9), ('hs', 5000, 2, 0.7)], late=0.008)
    s.track('clst', 'clarstac', -2.0, -0.08, 0.2, hp=200, eq=[('hs', 5000, 2, 0.7)], late=0.006)
    s.track('pizz', 'pizz', -8.0, 0.35, 0.28, hp=200)
    s.track('vpizz', 'vpizz', -9.0, 0.45, 0.28, hp=180)
    s.track('strum', 'strum', -6.5, 0.28, 0.16, hp=220, eq=[('hs', 5000, 1.5, 0.7)])
    s.track('solo', 'guitar', -5.0, 0.18, 0.18, hp=180, eq=[('pk', 280, -2, 0.9), ('hs', 4000, 3, 0.7)])
    s.track('piano', 'piano', -10.5, 0.4, 0.2, hp=220, eq=[('pk', 350, -3, 0.8)])
    s.track('guitar', 'guitar', -10.5, -0.4, 0.1, hp=170, eq=[('pk', 280, -3, 0.9), ('hs', 4000, 3, 0.7)])
    s.track('bass', 'bass', -3.5, 0, 0.04, hp=38, lp=3800, eq=[('pk', 280, -3, 0.9), ('pk', 900, 5, 0.8)])
    s.track('brush', 'brush', -17.0, 0.08, 0.12, hp=200)
    s.track('stir', 'stir', -23.0, 0.08, 0.1, hp=400)
    s.track('chik', 'chik', -21.0, 0.3, 0.1, hp=600)
    s.track('kick', 'kick', -17.5, 0, 0.03, hp=40, lp=2500)
    s.track('ride', 'rideb', -23.0, -0.3, 0.12, hp=500)
    s.track('crash', 'crashb', -25.0, -0.35, 0.22, hp=400)
    s.track('xylo', 'xylo', -12.0, 0.2, 0.2, hp=500, lp=9000)
    s.track('wood', 'wood', -22.0, -0.45, 0.2, hp=400)
    s.track('tamb', 'tamb', -24.0, 0.5, 0.12, hp=2500)


def pizza(bank):
    s = Song(136, 32, bank, swing=0.62, seed=22, room=0.75)
    pizza_tracks(s)
    ch = parse(PIZZA_A + PIZZA_A2 + PIZZA_B + PIZZA_A)
    vo = voicings(ch, 52, 69)
    s.line('clar', PIZZA_T1 + 'D5/.5. B4/.5 G4/1. r/2 |', 0, 0.66, short='clst')
    # 第二段換吉他唱，豎笛只在句尾接話
    s.line('solo', PIZZA_T2 + 'B4/.5. A4/.5 G4/1. r/2 |', 8, 0.72)
    s.line('clar', 'r/4 | r/4 | r/4 | r/2.5 C5/.5 D5/.5~ F#5/.5~ | A5/1~ r/3 | r/4 | r/4 | r/2 D5/.5 E5/.5~ F#5/.5~ A5/.5~ |', 8, 0.5)
    # 小調的 B 段：撥弦樂器像曼陀林，豎笛低八度墊
    s.line('strum', PIZZA_TB, 16, 0.74)
    s.line('clar', 'r/3 D5/1 | Bb4/2 r/2 | r/3 Eb5/1~ | D5/2 r/2 | r/3 G4/1~ | Bb4/1 Db5/1~ G5/1~ r/1 | Eb5/2 C5/2~ | A4/1 r/3 |', 16, 0.5)
    s.line('clar', PIZZA_T1 + 'B4/.5. A4/.5 G4/1. r/2 |', 24, 0.7, short='clst')
    # 撥弦在第三、四拍之間點綴
    for bar in list(range(0, 8)) + list(range(24, 32)):
        i, c = at(ch, bar * 4 + 2)
        v = [n + 12 for n in vo[i][1:4]]
        if bar % 2 == 1:
            for h, n in ((2.5, v[0]), (3, v[1]), (3.5, v[2])):
                s.add('pizz', bar * 4 + h, 0.3, n, 0.55)
        elif bar >= 24:
            for h in (1.5, 2.5):
                s.add('pizz', bar * 4 + h, 0.3, v[-1], 0.5)
                s.add('vpizz', bar * 4 + h, 0.3, v[0], 0.5)
    # 鋼琴反拍
    for bar in range(8, 24):
        for h in ((1.5,) if bar % 2 == 0 else (0.5, 2.5)):
            i, c = at(ch, bar * 4 + h + 0.5)
            for n in vo[i][:3]:
                s.add('piano', bar * 4 + h, 0.3, n + 12 if n < 58 else n, 0.52)
    swing_band(s, ch, vo, 0, 8, 'two', drums=0.85)
    swing_band(s, ch, vo, 8, 8, 'walk', drums=0.95)
    swing_band(s, ch, vo, 16, 8, 'two', drums=0.9)
    swing_band(s, ch, vo, 24, 8, 'walk', drums=1.0)
    for bar in list(range(8, 16)) + list(range(24, 32)):
        for h, v in ((0, .5), (1, .6), (1.5, .4), (2, .5), (3, .6), (3.5, .4)):
            s.add('ride', bar * 4 + h, 0, 0, v)
    for bar in (0, 8, 16, 24):
        s.add('crash', bar * 4, 0, 0, 0.4)
    for bar in range(16, 24):
        for h in (0, 1.5, 3):
            s.add('wood', bar * 4 + h, 0, 0, 0.45)
    for bar in (7, 15, 23, 31):
        for k, h in enumerate((2, 2.5, 3, 3.33, 3.67)):
            s.add('brush', bar * 4 + h, 0, 0, 0.45 + 0.07 * k)
    s.balance(levels(['clar', 'clst', 'solo'], strum=-1))
    return s, ch, ['clar', 'clst', 'solo', 'strum']


# ------------------------------------------------------------ 披薩館最後 30 秒：同一首，換檔
def pizza_rush(bank):
    s = Song(168, 16, bank, swing=0.58, seed=55, room=0.6)
    pizza_tracks(s)
    s.track('hat', 'hatb', -20.0, 0.35, 0.08, hp=1500)
    s.track('clap', 'clap', -20.0, -0.15, 0.18, hp=500)
    s.track('cpizz', 'cpizz', -10.0, -0.3, 0.2, hp=90)
    up = 2
    ch0 = parse(PIZZA_A2 + PIZZA_B)
    ch = [(b, d, (r + up) % 12, q) for b, d, r, q in ch0]
    vo = voicings(ch, 52, 69)
    s.line('clar', PIZZA_T2 + 'B4/.5. A4/.5 G4/1. r/1 F#4/1 |', 0, 0.76, up=up, short='clst')
    s.line('xylo', PIZZA_T2 + 'B4/.5. A4/.5 G4/1. r/2 |', 0, 0.55, up=up + 12)
    s.line('strum', PIZZA_TB, 8, 0.8, up=up)
    s.line('clar', PIZZA_TB, 8, 0.66, up=up, short='clst')
    swing_band(s, ch, vo, 0, 16, 'walk', drums=1.05)
    for bar in range(16):
        for h in (0.5, 1.5, 2.5, 3.5):
            i, c = at(ch, bar * 4 + h)
            s.add('pizz', bar * 4 + h, 0.25, vo[i][-1] + 12, 0.5)
            s.add('vpizz', bar * 4 + h, 0.25, vo[i][1] + 12, 0.5)
        for h in range(8):
            s.add('hat', bar * 4 + h / 2, 0, 0, 0.6 if h % 2 else 0.45)
        for h in (1, 3):
            s.add('clap', bar * 4 + h, 0, 0, 0.55)
            s.add('tamb', bar * 4 + h, 0, 0, 0.6)
        if bar % 4 == 3:
            for k, h in enumerate((2.5, 3, 3.33, 3.67)):
                s.add('brush', bar * 4 + h, 0, 0, 0.6 + 0.07 * k)
        if bar % 8 == 0:
            s.add('crash', bar * 4, 0, 0, 0.6)
        for h in ((0, 1.5, 3) if bar % 2 == 0 else (1, 2.5)):
            s.add('wood', bar * 4 + h, 0, 0, 0.5)
    s.balance(levels(['clar', 'clst'], strum=-1, brush=-13, hat=-18))
    return s, ch, ['clar', 'clst', 'strum', 'xylo']


# ------------------------------------------------------------ 3 港邊自助餐：海風補菜
HARBOUR_A = 'Dmaj9 | Bm7 | Gmaj9 | A13sus A13 | Dmaj9 | F#m7 B7b9 | Em9 | A13sus A13 |'
HARBOUR_B = 'Gmaj9 | F#m7 | Em9 | Am7 D13 | Gmaj9 | C9#11 | F#m7 B7b9 | Em9 A13 |'
HARBOUR_T1 = ('F#5/.75 A5/.75~ F#5/.5 E5/1 D5/.5 E5/.5~ | F#5/1.5 D5/.5~ B4/1~ r/1 | D5/.75 F#5/.75~ D5/.5 B4/1 A4/.5 B4/.5~ |'
    'C#5/1.5 D5/.5~ E5/1~ r/1 | F#5/.75 A5/.75~ F#5/.5 E5/1 F#5/.5 A5/.5~ | C#6/1.5 B5/.5~ A5/1~ F#5/1 |'
    'G5/.75 F#5/.75~ E5/.5 D5/1 E5/.5 G5/.5~ | F#5/1.5 E5/.5~ r/2 |')
HARBOUR_T2 = ('r/.5 B4/.5 D5/.5 F#5/.5 A5/.75 F#5/.75 D5/.5 | r/.5 A4/.5 C#5/.5 E5/.5 A5/.75 E5/.75 C#5/.5 |'
    'r/.5 G4/.5 B4/.5 D5/.5 F#5/.75 D5/.75 B4/.5 | A4/1.5 B4/.5 C5/1 r/1 |'
    'r/.5 B4/.5 D5/.5 F#5/.5 A5/.75 B5/.75 A5/.5 | F#5/1.5 E5/.5 D5/1 Bb4/1 |'
    'A4/.5 C#5/.5 E5/.5 A5/.5 F#5/.5 D#5/.5 C5/.5 A4/.5 | G4/.5 B4/.5 D5/.5 F#5/.5 E5/1 r/1 |')


def harbour_tracks(s):
    s.track('flute', 'flute', -2.0, -0.1, 0.24, hp=280, eq=[('pk', 2800, -2, 1.0)])
    s.track('mari', 'marimba', -3.0, 0.16, 0.2, hp=150, eq=[('pk', 400, -2, 0.9), ('hs', 4000, 3, 0.7)])
    s.track('osti', 'marimba', -11.0, -0.42, 0.18, hp=160, eq=[('hs', 4000, 3, 0.7)])
    s.track('vibes', 'vibes', -14.5, 0.4, 0.3, hp=250)
    s.track('guitar', 'guitar', -9.5, 0.45, 0.1, hp=220, eq=[('pk', 300, -3, 0.9), ('hs', 4000, 3.5, 0.7)])
    s.track('bass', 'bassf', -3.0, 0, 0.03, hp=40, lp=3800, eq=[('pk', 280, -3, 0.9), ('pk', 900, 5, 0.8)])
    s.track('glock', 'glock', -21.0, -0.35, 0.35, hp=900)
    s.track('shd', 'shakerd', -21.5, 0.35, 0.08, hp=2500)
    s.track('shu', 'shakeru', -23.5, 0.35, 0.08, hp=2500)
    s.track('kick', 'kick', -13.5, 0, 0.03, hp=40, lp=4000)
    s.track('side', 'side', -16.0, 0.12, 0.18, hp=300)
    s.track('clave', 'clave', -26.0, -0.5, 0.25, hp=600)
    s.track('trim', 'trim', -28.0, 0.55, 0.15, hp=3000)
    s.track('tri', 'tri', -29.0, 0.55, 0.2, hp=3000)
    s.track('guiro', 'guiro', -25.0, -0.4, 0.12, hp=1000)
    s.track('clap', 'clap', -23.0, -0.2, 0.2, hp=600)
    s.track('crash', 'crashb', -26.0, -0.35, 0.22, hp=500)


def harbour(bank):
    s = Song(106, 24, bank, seed=33, room=0.85)
    harbour_tracks(s)
    ch = parse(HARBOUR_A + HARBOUR_B + HARBOUR_A)
    vo = voicings(ch, 54, 71)
    s.line('flute', HARBOUR_T1, 0, 0.64)
    s.line('mari', HARBOUR_T2, 8, 0.74)
    s.line('flute', 'r/4 | r/4 | r/4 | r/2.5 E5/.5 F#5/.5~ A5/.5~ | B5/2~ r/2 | r/4 | r/4 | r/2.5 C#5/.5 E5/.5~ G5/.5~ |', 8, 0.5)
    s.line('flute', HARBOUR_T1, 16, 0.68)
    s.line('mari', HARBOUR_T1, 16, 0.55, up=-12)
    # 木琴一直滾動的底：一小節十六格切成 3 3 4 3 3
    for bar in range(24):
        if 8 <= bar < 16 and bar % 2 == 1:
            continue
        for k, g in enumerate((0, 3, 6, 10, 13)):
            i, c = at(ch, bar * 4 + g / 4)
            v = vo[i]
            n = v[[0, 2, 1, 3, 2][k] % len(v)]
            s.add('osti', bar * 4 + g / 4, 0.5, n, 0.55 + 0.1 * (k == 0))
    for i, (b0, d, root, q) in enumerate(ch):
        if b0 >= 32:
            for k, n in enumerate(vo[i][1:]):
                s.add('vibes', b0, d * 0.95, n, 0.42, shift=0.012 * k)
        r = near(root, 38)
        r = r + 12 if r < 33 else r
        f = r + 7 if r + 7 <= 47 else r - 5
        nx = near(ch[(i + 1) % len(ch)][2], r)
        nx = nx + 12 if nx < 33 else nx
        if d == 4:
            for h, ln, n, v in ((0, 1.2, r, .76), (1.5, .4, f, .62), (2.5, .9, r + 12 if r < 40 else f, .66), (3.5, .4, nx + (2 if nx < r else -1), .5)):
                s.add('bass', b0 + h, ln, n, v)
        else:
            s.add('bass', b0, 1.2, r, 0.74)
            s.add('bass', b0 + 1.5, 0.4, f, 0.58)
    for bar in range(24):
        for h in (0.5, 1.5, 2.5, 3.5):
            if bar % 4 == 3 and h == 3.5:
                continue
            i, c = at(ch, bar * 4 + h)
            for k, n in enumerate(vo[i][1:]):
                s.add('guitar', bar * 4 + h, 0.2, n, 0.55 if h in (1.5, 3.5) else 0.45, shift=0.005 * k)
        for g in range(16):
            v = (0.62, 0.36, 0.5, 0.38)[g % 4]
            s.add('shd' if g % 2 == 0 else 'shu', bar * 4 + g / 4, 0, 0, v)
        for h, v in ((0, .55), (1.5, .4), (2.5, .5)):
            s.add('kick', bar * 4 + h, 0, 0, v)
        for h in (1, 3):
            s.add('side', bar * 4 + h, 0, 0, 0.55)
        if bar >= 8:
            for g in ((0, 6, 12) if bar % 2 == 0 else (4, 8)):
                s.add('clave', bar * 4 + g / 4, 0, 0, 0.5)
            for h in (0.5, 1.5, 2.5, 3.5):
                s.add('trim', bar * 4 + h, 0, 0, 0.5)
        if bar % 4 == 3:
            s.add('guiro', bar * 4 + 3.5, 0, 0, 0.6)
        if bar >= 16:
            s.add('clap', bar * 4 + 3, 0, 0, 0.5)
        if bar % 8 == 0:
            s.add('crash', bar * 4, 0, 0, 0.45)
            s.add('tri', bar * 4, 0, 0, 0.5)
    for bar, ns in ((7, ('A5', 'C#6', 'E6')), (15, ('A5', 'B5', 'E6')), (19, ('E6', 'C#6', 'A5'))):
        for k, n in enumerate(ns):
            s.add('glock', bar * 4 + 2.5 + k * 0.5, 1, midi(n), 0.5)
    s.balance(levels(['flute', 'mari'], vibes=-11.5, kick=-12))
    return s, ch, ['flute', 'mari']


# ------------------------------------------------------------ 4 巷口小館：巷子裡的熱湯
ALLEY_A = 'Fmaj9 | G6 | Em7 | Am9 | Fmaj9 | G6 | C69 | Em7 G13sus |'
ALLEY_B = 'Dm9 | G13 | Em7 | Am9 | Dm9 | E7b9 | Am9 | G13sus |'
ALLEY_T1 = ('A4/.5 C5/.5 D5/.5 E5/1 D5/.5 C5/.5 A4/.5 | D5/1.5 C5/.5 G4/1 r/1 | G4/.5 A4/.5 D5/.5 E5/1 G5/.5 E5/.5 D5/.5 |'
    'E5/1.5 D5/.5 C5/1 r/1 | A5/.75 G5/.25 E5/.5 D5/1 C5/.5 D5/.5 E5/.5 | D5/1.5 G4/.5 A4/.5 D5/.5 E5/.5 D5/.5 |'
    'C5/1.5 D5/.5 E5/.5 G5/.5 A5/1 | G5/1.5 E5/.5 D5/1 r/1 |')
ALLEY_T2 = ('A5/1.5 G5/.5~ E5/.5~ D5/.5~ E5/1~ | D5/2 r/.5 B4/.5 D5/.5~ E5/.5~ | G5/1.5 E5/.5~ D5/.5~ B4/.5~ D5/1~ | C5/2.5 r/1.5 |'
    'A4/.5 C5/.5~ D5/.5~ F5/1 E5/.5~ D5/1~ | E5/1.5 F5/.5~ E5/.5~ D5/.5~ B4/1~ | C5/1 B4/.5~ A4/1.5 r/1 | r/.5 G4/.5 A4/.5~ C5/.5~ D5/1 r/1 |')


def alley_tracks(s):
    s.track('tranh', 'tranh', -2.0, 0.12, 0.2, hp=160, eq=[('pk', 2500, -1.5, 0.9), ('hs', 6000, 1, 0.7)])
    s.track('rec', 'recorder', -4.5, -0.14, 0.26, hp=300, eq=[('pk', 2200, -2, 0.9)])
    s.track('guitar', 'guitar', -9.5, -0.42, 0.12, hp=180, eq=[('pk', 280, -3, 0.9), ('hs', 4000, 3, 0.7)])
    s.track('vibes', 'vibes', -13.5, 0.38, 0.28, hp=220)
    s.track('bass', 'bassf', -2.5, 0, 0.03, hp=38, lp=3800, eq=[('pk', 280, -3, 0.9), ('pk', 900, 5, 0.8)])
    s.track('kick', 'kick', -11.5, 0, 0.03, hp=38, lp=5000)
    s.track('side', 'side', -14.0, 0.1, 0.2, hp=280)
    s.track('ghost', 'brush', -24.0, 0.1, 0.1, hp=300)
    s.track('hat', 'hatb', -20.0, 0.35, 0.06, hp=1500)
    s.track('wood', 'wood', -21.0, -0.45, 0.24, hp=400)
    s.track('woodl', 'woodlo', -23.0, -0.3, 0.24, hp=300)
    s.track('clap', 'clap', -22.0, 0.25, 0.22, hp=500)
    s.track('fcym', 'fcym', -30.0, 0.5, 0.3, hp=2500)
    s.track('pizz', 'pizz', -11.0, 0.45, 0.26, hp=200)
    s.track('crash', 'crashb', -27.0, -0.35, 0.22, hp=500)


def alley(bank):
    s = Song(94, 24, bank, swing16=0.56, seed=44, room=0.85)
    alley_tracks(s)
    ch = parse(ALLEY_A + ALLEY_B + ALLEY_A)
    vo = voicings(ch, 53, 70)
    s.line('tranh', ALLEY_T1, 0, 0.74)
    s.line('rec', HARBOUR_T2, 8, 0.66)
    s.line('tranh', ALLEY_T1, 16, 0.76)
    # 直笛在最後一段接古箏的句尾
    s.line('rec', 'r/4 | r/2 D5/.5 E5/.5~ G5/1~ | r/4 | r/2 E5/.5 G5/.5~ A5/1~ | r/4 | r/4 | r/1 G4/.5 A4/.5~ C5/2~ | r/4 |', 16, 0.56)
    # 古箏的刮奏和倚音
    grace(s, 'tranh', 0, ('E4', 'G4'), 0.6)
    grace(s, 'tranh', 16, ('D5', 'E5', 'G5'), 0.6)
    grace(s, 'tranh', 64, ('C4', 'D4', 'E4', 'G4'), 0.6)
    grace(s, 'tranh', 80, ('D5', 'E5', 'G5'), 0.6)
    for bar, ns in ((9, 'G5 E5 D5 B4'), (11, 'E5 D5 C5 A4'), (15, 'D4 G4 A4 C5')):
        for k, n in enumerate(ns.split()):
            s.add('tranh', bar * 4 + 2 + k * 0.5, 0.6, midi(n), 0.5)
    for bar in range(24):
        i, c = at(ch, bar * 4)
        # 吉他悶音切分
        for h, ln in (((0.75, .2), (1.5, .3), (2.75, .2), (3.5, .25)) if bar % 2 == 0 else ((0.75, .2), (1.5, .3), (3, .3))):
            i2, _ = at(ch, bar * 4 + h)
            for k, n in enumerate(vo[i2][1:]):
                s.add('guitar', bar * 4 + h, ln, n, 0.55, shift=0.005 * k)
        for h, v in ((0, .66), (1.75, .4), (2.5, .58)):
            s.add('kick', bar * 4 + h, 0, 0, v)
        for h in (1, 3):
            s.add('side', bar * 4 + h, 0, 0, 0.62)
            if bar >= 16:
                s.add('clap', bar * 4 + h, 0, 0, 0.45)
        for h in (1.75, 2.25, 3.75):
            s.add('ghost', bar * 4 + h, 0, 0, 0.3)
        for g in range(16):
            if g % 2 == 0 or g in (7, 11) or bar >= 8 and g in (3, 15):
                s.add('hat', bar * 4 + g / 4, 0, 0, (0.62, 0.3, 0.46, 0.34)[g % 4])
        if bar % 2 == 1:
            for g, k in ((10, 'wood'), (12, 'wood'), (13, 'woodl'), (14, 'wood')):
                s.add(k, bar * 4 + g / 4, 0, 0, 0.55)
        if bar % 8 == 0:
            s.add('crash', bar * 4, 0, 0, 0.45)
        if bar % 4 == 0:
            s.add('fcym', bar * 4, 0, 0, 0.5)
        if bar % 8 == 7:
            for k, h in enumerate((3, 3.25, 3.5, 3.75)):
                s.add('woodl' if k % 2 else 'wood', bar * 4 + h, 0, 0, 0.55 + 0.05 * k)
    for i, (b0, d, root, q) in enumerate(ch):
        r = near(root, 36)
        r = r + 12 if r < 28 else r
        nx = near(ch[(i + 1) % len(ch)][2], r)
        o = r + 12
        f = r + 7
        if d == 4:
            cell = ((0, .7, r, .8), (.75, .2, r, .42), (1.5, .45, f, .6), (2.5, .5, o, .66), (3, .4, f, .5), (3.5, .4, nx + (2 if nx <= r else -1), .55))
            if i % 4 == 3:
                cell = ((0, 1.3, r, .8), (2, .4, o, .6), (2.5, .4, f, .6), (3, .4, r + 5, .5), (3.5, .4, nx + 2 if nx <= r else nx - 1, .55))
        else:
            cell = ((0, .7, r, .78), (.75, .2, r, .42), (1.5, .4, nx + (1 if nx < r else -1), .55))
        for h, ln, n, v in cell:
            s.add('bass', b0 + h, ln, n, v)
        if b0 >= 32:
            for k, n in enumerate(vo[i][1:]):
                s.add('vibes', b0, d * 0.95, n, 0.42, shift=0.012 * k)
    for bar in range(16, 24):
        i, c = at(ch, bar * 4)
        for h, k in ((0.5, 1), (1, 2), (2, 3), (2.5, 2)):
            s.add('pizz', bar * 4 + h, 0.3, vo[i][k] + 12, 0.45)
    s.balance(levels(['tranh'], rec=-1.5, vibes=-11.5, kick=-10, side=-12, guitar=-7.5))
    return s, ch, ['tranh', 'rec']


# ------------------------------------------------------------ 5 早安早餐店：鐵門拉開
BREAKFAST_A = 'Bb6 | D7b9 | Gm9 | Bb9 | Ebmaj9 | Ebm6 | Cm9 F13 | Bb6 F13sus |'
BREAKFAST_B = 'Ebmaj9 | Dm7 | Cm9 F13 | Bbmaj9 | Ebmaj9 | D7b9 | Gm9 C9 | F13sus F13 |'
BREAKFAST_T1 = (
    'D5/.5. F5/.5. G5/.5 F5/1 D5/.5 Bb4/.5. C5/.5 | D5/.5. F#5/.5. A5/.5 F#5/1 Eb5/.5 D5/1. |'
    'Bb5/.5. A5/.5. G5/.5 D5/1 F5/.5 G5/.5. A5/.5 | F5/1.5 D5/.5 Bb4/1. r/1 |'
    'G5/.5. F5/.5. Eb5/.5 G5/1 Bb5/.5 G5/.5. F5/.5 | Gb5/.5. F5/.5. Eb5/.5 C5/1 Eb5/.5 F5/.5. Gb5/.5 |'
    'G5/.5 F5/.5. Eb5/.5 D5/.5 A4/.5. C5/.5 D5/.5 F5/.5 | Bb4/.5. D5/.5. Bb4/1. r/2 |')
BREAKFAST_T2 = (
    'D6/1.5 Bb5/.5 G5/1 F5/.5 G5/.5 | C6/1.5 A5/.5 F5/1 D5/.5 F5/.5 | Eb5/.5 G5/.5 Bb5/.5 C6/.5 A5/1 G5/.5 F5/.5 | F5/2 D5/.5 r/1.5 |'
    'D6/1.5 Bb5/.5 G5/1 Bb5/.5 D6/.5 | C6/1 A5/.5 F#5/1 Eb5/.5 D5/1 | Bb4/.5 D5/.5 F5/.5 A5/.5 G5/.5 E5/.5 D5/1 | C5/.5 D5/.5 Eb5/.5 F5/.5 A5/1 r/1 |')


def breakfast_tracks(s):
    s.track('flute', 'flute', -2.0, -0.12, 0.22, hp=280, eq=[('pk', 2800, -2, 1.0)])
    s.track('flst', 'flutestac', -2.0, -0.12, 0.22, hp=280, eq=[('pk', 2800, -2, 1.0)])
    s.track('keys', 'piano', -4.0, 0.14, 0.2, hp=180, eq=[('pk', 350, -3, 0.8), ('hs', 4500, 2.5, 0.7)])
    s.track('piano', 'piano', -11.0, 0.42, 0.2, hp=200, eq=[('pk', 350, -3, 0.8)])
    s.track('pizz', 'pizz', -9.0, -0.4, 0.26, hp=200)
    s.track('vpizz', 'vpizz', -9.0, 0.36, 0.26, hp=180)
    s.track('guitar', 'guitar', -10.0, 0.46, 0.1, hp=200, eq=[('pk', 280, -3, 0.9), ('hs', 4000, 3, 0.7)])
    s.track('xylo', 'xylo', -13.0, 0.22, 0.2, hp=500, lp=9000)
    s.track('glock', 'glock', -22.0, -0.35, 0.35, hp=900)
    s.track('strings', 'strings', -17.0, -0.25, 0.35, hp=260, lp=7000)
    s.track('bass', 'bass', -3.5, 0, 0.04, hp=38, lp=3800, eq=[('pk', 280, -3, 0.9), ('pk', 900, 5, 0.8)])
    s.track('kick', 'kick', -14.0, 0, 0.03, hp=40, lp=4000)
    s.track('side', 'side', -16.0, 0.1, 0.18, hp=300)
    s.track('shd', 'shakerd', -21.5, 0.35, 0.08, hp=2500)
    s.track('shu', 'shakeru', -23.5, 0.35, 0.08, hp=2500)
    s.track('clap', 'clap', -23.0, -0.2, 0.2, hp=600)
    s.track('wood', 'wood', -22.0, -0.45, 0.2, hp=400)
    s.track('tri', 'tri', -28.0, 0.5, 0.3, hp=2500)
    s.track('crash', 'crashb', -26.0, -0.35, 0.22, hp=500)


def breakfast(bank):
    s = Song(124, 24, bank, seed=66, room=0.75)
    breakfast_tracks(s)
    ch = parse(BREAKFAST_A + BREAKFAST_B + BREAKFAST_A)
    vo = voicings(ch, 53, 70)
    s.line('flute', BREAKFAST_T1, 0, 0.64, short='flst')
    s.line('keys', BREAKFAST_T2, 8, 0.7)
    s.line('flute', 'r/4 | r/4 | r/4 | r/2 F5/.5 A5/.5~ C6/1~ | Bb5/2 r/2 | r/4 | r/4 | r/2.5 C5/.5 Eb5/.5~ F5/.5~ |', 8, 0.48)
    s.line('flute', BREAKFAST_T1, 16, 0.68, short='flst')
    s.line('keys', BREAKFAST_T1, 16, 0.5, up=-12)
    # 鋼琴在句尾回話，像煎台「叮」一聲接一聲
    for bar, txt in ((3, 'r/2.5 D5/.5, F5/.5, Ab5/.5,'), (7, 'r/2 C5/.5, Eb5/.5, G5/.5, A5/.5,'), (19, 'r/2.5 D6/.5, F5/.5, Ab5/.5,')):
        s.line('piano', txt, bar, 0.6)
    for bar in range(24):
        mid = 8 <= bar < 16
        # 撥弦：八分音符上上下下，早上的忙碌感
        for e in range(8):
            i, c = at(ch, bar * 4 + e / 2)
            n = vo[i][(0, 2, 1, 3, 2, 1, 3, 2)[e]]
            if mid and e % 2 == 0:
                continue
            s.add('pizz' if e % 2 == 0 else 'vpizz', bar * 4 + e / 2, 0.3, n + (12 if n < 60 else 0), 0.5 + 0.08 * (e == 0))
        # 吉他反拍
        for h in (0.5, 1.5, 2.5, 3.5) if bar % 2 == 0 else (0.5, 1.5, 3, 3.5):
            i, c = at(ch, bar * 4 + h)
            for k, n in enumerate(vo[i][1:]):
                s.add('guitar', bar * 4 + h, 0.2, n, 0.55 if h in (1.5, 3.5) else 0.46, shift=0.005 * k)
        for g in range(16):
            s.add('shd' if g % 2 == 0 else 'shu', bar * 4 + g / 4, 0, 0, (0.55, 0.3, 0.46, 0.34)[g % 4])
        for h, v in ((0, .55), (2, .45), (2.5, .36)) if bar % 2 == 0 else ((0, .55), (1.5, .36), (2, .45)):
            s.add('kick', bar * 4 + h, 0, 0, v)
        for h in (1, 3):
            s.add('side', bar * 4 + h, 0, 0, 0.52)
            if bar >= 16:
                s.add('clap', bar * 4 + h, 0, 0, 0.42)
        if mid:
            for h in ((0.5, 2) if bar % 2 == 0 else (1.5, 3.5)):
                s.add('wood', bar * 4 + h, 0, 0, 0.45)
        if bar % 8 == 7:
            for k, h in enumerate((3, 3.25, 3.5, 3.75)):
                s.add('side', bar * 4 + h, 0, 0, 0.32 + 0.08 * k)
        if bar % 8 == 0:
            s.add('crash', bar * 4, 0, 0, 0.42)
            s.add('tri', bar * 4, 0, 0, 0.45)
    for i, (b0, d, root, q) in enumerate(ch):
        r = near(root, 36)
        r = r + 12 if r < 31 else r
        f = r + 7 if r + 7 <= 46 else r - 5
        nx = near(ch[(i + 1) % len(ch)][2], r)
        nx = nx + 12 if nx < 31 else nx
        if d == 4:
            for h, ln, n, v in ((0, .8, r, .78), (1, .4, f, .5), (1.5, .4, r + 12, .55), (2, .8, f, .68), (3, .4, r, .5), (3.5, .4, nx + (1 if nx < r else -1), .52)):
                s.add('bass', b0 + h, ln, n, v)
        else:
            s.add('bass', b0, .8, r, .76)
            s.add('bass', b0 + 1, .4, f, .55)
            s.add('bass', b0 + 1.5, .4, nx + (1 if nx < r else -1), .52)
        if 32 <= b0 < 64:
            a = near((root + QUAL[q][0]) % 12, 64)
            s.add('strings', b0, d * 0.98, a, 0.45, slur=i % 4 != 0)
    for bar, ns in ((7, ('F5', 'Bb5', 'D6')), (15, ('A5', 'C6', 'F6')), (21, ('Eb6', 'C6', 'Gb5'))):
        for k, n in enumerate(ns):
            s.add('glock', bar * 4 + 2.5 + k * 0.5, 1, midi(n), 0.48)
    s.balance(levels(['flute', 'flst', 'keys'], piano=-6, kick=-12))
    return s, ch, ['flute', 'flst', 'keys']


# ------------------------------------------------------------ 6 阿嬤自助餐：大鍋飯香
GRANNY_A = 'Eb6 | Cm9 | Abmaj9 | Bb13 | Eb6 | C7b9 | Fm9 Bb13 | Eb6 Bb13sus |'
GRANNY_B = 'Abmaj9 | Abm6 | Gm7 | C7b9 | Fm9 | F9 | Bb13sus | Bb7b9 |'
GRANNY_T1 = (
    'Bb4/1 C5/.5 Bb4/.5 G4/1 Eb5/1 | D5/.5 Eb5/.5 C5/1 Bb4/1.5 r/.5 | C5/1 Eb5/.5 C5/.5 Bb4/1 G4/1 | Ab4/.5 Bb4/.5 G4/1 F4/1.5 r/.5 |'
    'Bb4/1 C5/.5 Eb5/.5 F5/1 G5/1 | G5/1 F5/.5 E5/.5 Db5/1 C5/1 | Ab4/.5 C5/.5 Eb5/1 D5/.5 C5/.5 G4/1 | Bb4/.5 G4/.5 Eb4/1 r/2 |')
GRANNY_T2 = (
    'C5/1.5 Bb4/.5~ Eb5/1~ C5/1~ | B4/1.5 Bb4/.5~ Eb5/1.5~ r/.5 | D5/1.5 C5/.5~ Bb4/1~ F4/1~ | G4/1 Bb4/.5~ Db5/1~ r/1.5 |'
    'Eb5/1.5 C5/.5~ Ab4/1~ G4/1~ | A4/1 C5/.5~ Eb5/.5~ G5/1.5~ r/.5 | F5/1 Eb5/.5~ C5/1~ Bb4/.5~ Ab4/1~ | B4/.5 Ab4/.5~ F4/1~ D5/1~ r/1 |')


def granny_tracks(s):
    s.track('solo', 'guitar', -2.0, 0.1, 0.22, hp=150, eq=[('pk', 280, -2, 0.9), ('hs', 4000, -3, 0.7)])
    s.track('mute', 'mute', -4.0, -0.12, 0.28, hp=250, lp=4500, eq=[('pk', 900, 4, 0.8), ('pk', 2600, -6, 0.8)])
    s.track('clar', 'clar', -6.0, -0.24, 0.26, hp=200, eq=[('pk', 1300, -1.5, 0.9)], late=0.008)
    s.track('bsn', 'bassoon', -9.0, 0.32, 0.22, hp=90, lp=6000)
    s.track('piano', 'piano', -10.5, -0.42, 0.22, hp=200, eq=[('pk', 350, -3, 0.8)])
    s.track('vibes', 'vibes', -13.5, 0.4, 0.3, hp=230)
    s.track('violas', 'violas', -15.5, 0.3, 0.35, hp=220, lp=6000)
    s.track('strings', 'strings', -17.0, -0.3, 0.35, hp=260, lp=7000)
    s.track('pizz', 'pizz', -10.0, 0.45, 0.26, hp=200)
    s.track('guitar', 'guitar', -10.5, 0.36, 0.1, hp=180, eq=[('pk', 280, -3, 0.9), ('hs', 4000, 3, 0.7)])
    s.track('bass', 'bass', -3.5, 0, 0.04, hp=38, lp=3800, eq=[('pk', 280, -3, 0.9), ('pk', 900, 5, 0.8)])
    s.track('brush', 'brush', -18.0, 0.08, 0.14, hp=200)
    s.track('stir', 'stir', -23.0, 0.08, 0.1, hp=400)
    s.track('chik', 'chik', -21.0, 0.3, 0.1, hp=600)
    s.track('kick', 'kick', -17.0, 0, 0.03, hp=40, lp=2500)
    s.track('wood', 'wood', -22.0, -0.45, 0.24, hp=400)
    s.track('woodl', 'woodlo', -22.0, -0.35, 0.24, hp=300)
    s.track('glock', 'glock', -23.0, -0.4, 0.4, hp=800)
    s.track('xylo', 'xylo', -13.0, 0.22, 0.2, hp=500, lp=9000)
    s.track('crash', 'crashb', -26.0, -0.35, 0.22, hp=500)


def granny(bank):
    s = Song(100, 24, bank, swing=0.61, seed=77, room=0.95)
    granny_tracks(s)
    ch = parse(GRANNY_A + GRANNY_B + GRANNY_A)
    vo = voicings(ch, 52, 69)
    s.line('solo', GRANNY_T1, 0, 0.74)
    s.line('mute', GRANNY_T2, 8, 0.62)
    s.line('solo', GRANNY_T1, 16, 0.78)
    grace(s, 'solo', 0, ('G4', 'Ab4'), 0.55)
    grace(s, 'solo', 16, ('G4', 'Ab4'), 0.55)
    grace(s, 'solo', 64, ('F4', 'G4', 'Ab4'), 0.55)
    # 最後一段豎笛陪著唱，不搶：長音落在吉他換氣的地方
    s.line('clar', 'G4/2 r/2 | r/2 D5/1 Eb5/1~ | Eb5/2 r/2 | r/2 D5/1~ C5/1~ | Bb4/2 r/2 | E5/2 G4/2~ | r/4 | r/2 D5/.5 Eb5/.5~ F5/1~ |', 16, 0.5)
    # 低音管在句尾踏兩步，像阿嬤端著鍋子走過來
    for bar, txt in ((1, 'r/3 Eb3/.5 D3/.5'), (3, 'r/2.5 Bb2/.5 C3/.5 D3/.5'), (5, 'r/3 G3/.5 E3/.5'), (7, 'r/2 Bb2/.5 C3/.5 D3/.5 F3/.5'),
                     (11, 'r/3 E3/.5 G3/.5'), (15, 'r/3 D3/.5 F3/.5'), (17, 'r/3 Eb3/.5 D3/.5'), (19, 'r/2.5 Bb2/.5 C3/.5 D3/.5'), (23, 'r/2 Bb2/.5 C3/.5 D3/.5 F3/.5')):
        s.line('bsn', txt + ' |', bar, 0.62)
    for bar in range(24):
        for h in (1, 3) if bar % 2 == 0 else (1, 2.5, 3):
            i, c = at(ch, bar * 4 + h)
            for k, n in enumerate(vo[i][:4]):
                s.add('piano', bar * 4 + h, 0.35, n, 0.5, shift=0.004 * k)
        for h in (0, 2):
            i, c = at(ch, bar * 4 + h)
            for k, n in enumerate(vo[i][:3]):
                s.add('guitar', bar * 4 + h, 0.6, n, 0.42, shift=0.01 * k)
        for h, v in ((0, .36), (1, .52), (1.5, .24), (2, .36), (3, .55), (3.5, .26)):
            s.add('brush', bar * 4 + h, 0, 0, v)
        s.add('stir', bar * 4, 1.9, 0, 0.5)
        s.add('stir', bar * 4 + 2, 1.9, 0, 0.5)
        for h in (1, 3):
            s.add('chik', bar * 4 + h, 0, 0, 0.46)
        for h in (0, 2):
            s.add('kick', bar * 4 + h, 0, 0, 0.4)
        if bar % 4 == 3:
            for h, k in ((1.5, 'wood'), (2, 'woodl')):
                s.add(k, bar * 4 + h, 0, 0, 0.5)
        if bar % 8 == 7:
            for k, h in enumerate((3, 3.33, 3.67)):
                s.add('brush', bar * 4 + h, 0, 0, 0.4 + 0.07 * k)
        if bar % 8 == 0:
            s.add('crash', bar * 4, 0, 0, 0.35)
    for i, (b0, d, root, q) in enumerate(ch):
        r = near(root, 37)
        r = r + 12 if r < 31 else r
        f = r + 7 if r + 7 <= 46 else r - 5
        nx = near(ch[(i + 1) % len(ch)][2], r)
        nx = nx + 12 if nx < 31 else nx
        s.add('bass', b0, 1.4, r, 0.76)
        if d == 4:
            s.add('bass', b0 + 2, 0.9, f, 0.66)
            s.add('bass', b0 + 3, 0.9, nx + (1 if i % 2 else -1), 0.54)
        else:
            s.add('bass', b0 + 1.5, 0.4, nx + 1, 0.5)
        if b0 >= 32:
            a, bb = sorted(near((root + x) % 12, 60) for x in (QUAL[q][0], QUAL[q][2]))
            s.add('violas', b0, d * 0.98, a, 0.5, slur=i % 4 != 0)
            s.add('strings', b0, d * 0.98, bb + (12 if bb < 58 else 0), 0.45, slur=i % 4 != 0)
        if 32 <= b0 < 64:
            for k, n in enumerate(vo[i][1:]):
                s.add('vibes', b0, d * 0.95, n, 0.42, shift=0.014 * k)
    for bar, ns in ((7, ('Bb5', 'C6', 'Eb6')), (15, ('D6', 'B5', 'Ab5'))):
        for k, n in enumerate(ns):
            s.add('glock', bar * 4 + 2 + k * 0.5, 1.5, midi(n), 0.42)
    s.balance(levels(['solo', 'mute'], clar=-8, bsn=-7.5, piano=-10.5, guitar=-12, vibes=-13, brush=-14))
    return s, ch, ['solo', 'mute']


# ------------------------------------------------------------ 最後 30 秒：各家自己的曲子換檔
def rush(bank, tracks, chords, t1, t2, lead1, lead2, bpm, seed, swing=0.5, color=(), stac=None, end='', **lv):
    """同一段旋律升一個全音、加快、鼓變亮。只有 16 小節，跟主曲用同一批樂手，換過去才不突兀。"""
    s = Song(bpm, 16, bank, swing=swing, seed=seed, room=0.6)
    tracks(s)
    more = dict(hat=('hatb', -20.0, 0.35, 0.08, 1500), clap=('clap', -20.0, -0.15, 0.18, 500), tamb=('tamb', -24.0, 0.5, 0.12, 2500),
                xylo=('xylo', -12.0, 0.2, 0.2, 500), brush=('brush', -17.0, 0.08, 0.12, 200), offl=('pizz', -9.0, -0.4, 0.24, 200),
                offr=('vpizz', -9.0, 0.45, 0.24, 180), crash=('crashb', -25.0, -0.35, 0.22, 400), kick=('kick', -14.0, 0, 0.03, 40))
    for k, (inst, g, pan, send, hp) in more.items():
        if k not in s.tracks:
            s.track(k, inst, g, pan, send, hp=hp)
    up = 2
    ch = [(b, d, (r + up) % 12, q) for b, d, r, q in parse(chords)]
    vo = voicings(ch, 53, 70)
    s.line(lead1, t1, 0, 0.76, up=up, short=stac)
    s.line(lead2, t2, 8, 0.76, up=up)
    # 木琴疊高八度，把旋律擦亮
    s.line('xylo', t1, 0, 0.5, up=up + 12)
    s.line('xylo', t2, 8, 0.5, up=up + (12 if lead2 != 'keys' else 0))
    for bar in range(16):
        for h in (0.5, 1.5, 2.5, 3.5):
            i, c = at(ch, bar * 4 + h)
            for k, n in enumerate(vo[i][1:]):
                s.add('guitar', bar * 4 + h, 0.2, n, 0.56, shift=0.004 * k)
            s.add('offl', bar * 4 + h, 0.25, vo[i][-1] + (12 if vo[i][-1] < 66 else 0), 0.5)
            s.add('offr', bar * 4 + h, 0.25, vo[i][1] + 12, 0.48)
        for h in range(8):
            s.add('hat', bar * 4 + h / 2, 0, 0, 0.6 if h % 2 else 0.45)
        for h in (0, 1, 2, 3):
            s.add('kick', bar * 4 + h, 0, 0, 0.55 if h % 2 == 0 else 0.42)
        for h in (1, 3):
            s.add('clap', bar * 4 + h, 0, 0, 0.55)
            s.add('tamb', bar * 4 + h, 0, 0, 0.6)
            s.add('brush', bar * 4 + h, 0, 0, 0.6)
        if bar % 4 == 3:
            for k, h in enumerate((2.5, 3, 3.25, 3.5, 3.75)):
                s.add('brush', bar * 4 + h, 0, 0, 0.5 + 0.06 * k)
        if bar % 8 == 0:
            s.add('crash', bar * 4, 0, 0, 0.6)
        for key, a, b in color:
            for g in a if bar % 2 == 0 else b:
                s.add(key, bar * 4 + g / 4, 0, 0, 0.55)
    for i, (b0, d, root, q) in enumerate(ch):
        r = near(root, 37)
        r = r + 12 if r < 31 else r
        f = r + (6 if q == 'm7b5' else 7)
        f = f - 12 if f > 46 else f
        nx = near(ch[(i + 1) % len(ch)][2], r)
        nx = nx + 12 if nx < 31 else nx
        cell = (r, r + 12, f, r + 12, r, r + 12, f, nx + (1 if nx < r else -1))
        cell = cell if d == 4 else (r, r + 12, f, nx + (1 if nx < r else -1))
        for k, n in enumerate(cell):
            s.add('bass', b0 + k / 2, 0.42, n, 0.78 if k % 4 == 0 else 0.6 if k % 2 == 0 else 0.48)
    leads = [k for k in dict.fromkeys((lead1, lead2, stac)) if k]
    s.balance(levels(leads, xylo=-7, brush=-13, hat=-18, offl=-9, offr=-10, **lv))
    return s, ch, leads + ['xylo']


def harbour_rush(bank):
    return rush(bank, harbour_tracks, HARBOUR_A + HARBOUR_B, HARBOUR_T1, HARBOUR_T2, 'flute', 'mari', 134, 133,
                color=(('clave', (0, 6, 12), (4, 8)), ('shd', (2, 6, 10, 14), (2, 6, 10, 14)), ('guiro', (), (14,))))


def alley_rush(bank):
    return rush(bank, alley_tracks, ALLEY_A + ALLEY_B, ALLEY_T1, ALLEY_T2, 'tranh', 'rec', 122, 144,
                color=(('wood', (3, 10), (6, 10, 12, 14)), ('woodl', (), (13,)), ('fcym', (0,), ())), rec=-1.5)


def breakfast_rush(bank):
    return rush(bank, breakfast_tracks, BREAKFAST_A + BREAKFAST_B, BREAKFAST_T1, BREAKFAST_T2, 'flute', 'keys', 150, 166, stac='flst',
                color=(('wood', (0, 6, 12), (4, 10)), ('shd', (2, 6, 10, 14), (2, 6, 10, 14))))


def granny_rush(bank):
    return rush(bank, granny_tracks, GRANNY_A + GRANNY_B, GRANNY_T1, GRANNY_T2, 'solo', 'mute', 132, 177, swing=0.58,
                color=(('wood', (0, 6), (4, 10)), ('woodl', (12,), (14,)), ('chik', (4, 12), (4, 12))))


# 檔名（遊戲裡用的）→ (試聽檔名, 作曲函式)
SONGS = {
    'lobby': ('1_大廳_開店前的咖啡', lobby),
    'corner-pizza': ('2_街角披薩_麵團在天上轉', pizza),
    'bay-buffet': ('3_港邊自助餐_海風補菜', harbour),
    'alley-diner': ('4_巷口小館_巷子裡的熱湯', alley),
    'corner-pizza-rush': ('5_最後30秒_披薩館換檔', pizza_rush),
    'breakfast-shop': ('6_早安早餐店_鐵門拉開', breakfast),
    'granny-buffet': ('7_阿嬤自助餐_大鍋飯香', granny),
    'bay-buffet-rush': ('8_最後30秒_港邊自助餐換檔', harbour_rush),
    'alley-diner-rush': ('9_最後30秒_巷口小館換檔', alley_rush),
    'breakfast-shop-rush': ('10_最後30秒_早餐店換檔', breakfast_rush),
    'granny-buffet-rush': ('11_最後30秒_阿嬤自助餐換檔', granny_rush),
}
