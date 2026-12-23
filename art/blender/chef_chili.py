"""Chili chef, a boy who thinks he is the hot one. Hat = a chili pulled over the head, its green crown sitting round the brow;
dark spiky hair scorched red at the tips; charcoal tee, waist cloth, baggy trousers and red high-tops."""
from chef_body import *
from chef_face import *

K = 'chili'
PALETTE = dict(skin='#eebb91', blush='#f0785f', white='#fffdf8', light='#ffffff', eyeShade='#c9a08c', pupil='#2c211f', iris='#7c4a33', lash='#4a2c24', lip='#8f4236', brow='#3b2a28',
               hair='#463231', hairTip='#d0553a', hat='#d8412f', hatRim='#f0764a', leaf='#6f9a4c', leafDark='#4e7a38', stem='#89ad5c',
               outfit='#454c55', trim='#f0e2c8', apron='#f0e2c8', apronDark='#d3bf9b', accent='#d8412f', button='#6f9a4c', pants='#b98f63', pantsDark='#98724b', sock='#f4ead8', shoe='#d8412f', sole='#fbf3e4')

# scowl: the lid presses down towards the nose
EYE = Eye(x=.107, w=.050, up=.052, dn=.043, nu=2.7, nd=2.3, tilt=.06, lid=.0235, lid_tilt=.34, lid_arch=0, iris=.0265, iris_h=1.26, gaze=(.013, -.002), lash_w=.0040, flick=.007, flick_up=.30, hl=((-.34, .20, .17),))


def face():
    p, f = head_part(EYE, K)
    m = face_line('mouth_' + K, 'mouth', K, 'lip', f, [(-.018, .4690), (-.008, .4745), (.006, .4750), (.020, .4715)], [.0011, .0021, .0021, .0011])
    b = brow(K, f, [(.044, .6000), (.072, .6170), (.106, .6330), (.146, .6330)], [.0066, .0094, .0088, .0030])
    return [p, m, b] + eye_parts(EYE, K, f)


# ------------------------------------------------------------------ hair: short and spiky, scorched at the tips
def hair():
    D = dict
    L = []
    spike = lambda p0, p1, s1, d, w, k=0: D(path=[(p0, .82), (p0 * .7 + p1 * .3, .735), (p0 * .25 + p1 * .75, s1 + .062), (p1, s1)], w=[.028, w, w * 1.05, w * .62, .010],
                                            h=[.008, .018, .026, .022, .009], o=[.010, .014, .017 + d * .32, d], over=k)
    # back: a low row close to the neck, then thick spikes standing off over it, all of different size
    for p0, p1, z, d, w in ((182, 176, .474, .030, .070), (212, 220, .490, .036, .064), (150, 141, .494, .036, .064)):
        L.append(spike(p0, p1, z, d, w))
    for p0, p1, z, d, w in ((236, 248, .540, .072, .062), (122, 111, .546, .074, .060), (198, 204, .556, .088, .066), (164, 156, .548, .080, .058)):
        L.append(spike(p0, p1, z, d, w))
    for s, p, z, d in ((1, 88, .612, .052), (-1, 90, .604, .056)):                                   # over the ears, pointing back
        L.append(D(path=[(s * 52, .81), (s * 62, .75), (s * 72, .69), (s * p, z)], w=[.026, .052, .056, .038, .009], h=[.008, .016, .023, .019, .008], o=[.010, .014, .024, d]))
        L.append(D(path=[(s * 45, .79), (s * 55, .73), (s * 60, .66), (s * 59, .568)], w=[.022, .036, .036, .026, .009], h=[.007, .013, .016, .013, .008], o=[.010, .012, .014, .013]))
    # brow: three big tufts and two small ones, thrown to his right like a flame in a draught
    for p0, p1, z, d, w in ((40, 50, .640, .030, .040), (26, 28, .668, .028, .032), (-30, -54, .636, .036, .044), (12, -4, .652, .034, .046), (-8, -30, .662, .040, .050)):
        L.append(D(path=[(p0, .82), (p0 * .75 + p1 * .25, .770), (p0 * .3 + p1 * .7, .715), (p1, z)], w=[.024, w, w * 1.05, w * .68, .010], h=[.008, .018, .025, .021, .009], o=[.012, .016, .022, d], over=-.3))
    coat = [(-50, .67, .72), (0, .72, .72), (48, .67, .61), (70, .63, .635), (104, .61, .53), (140, .53, .52), (180, .53, .52), (220, .53, .53), (256, .61, .635), (290, .63, .61)]
    # without a hat the crown is a flame: every tongue sweeps up and back
    top = []
    for a, b, c, d, w in (((-34, .755), (-40, .815), (200, .845), .094, .050), ((8, .745), (4, .805), (150, .848), .112, .056), ((44, .755), (56, .812), (120, .842), .090, .048), ((-88, .77), (-100, .82), (-150, .835), .082, .048), ((92, .77), (104, .82), (150, .832), .080, .046), ((180, .846), (180, .815), (180, .775), .086, .054)):
        top.append(D(path=[a, b, c], w=[.030, w, w * 1.02, w * .66, .010], h=[.010, .026, .034, .028, .010], o=[.010, .026, .060, d], free=1))
    tint = lambda t: .95 * smoothstep(.58, 1.0, t)
    return [undercoat('hair_%s_coat' % K, K, coat), clumps('hair_' + K, K, L, tint=tint), clumps('hairtop_' + K, K, top, 'hairtop', tint=tint)]


PIECES = [face, hair]
for _p in PIECES:
    _p.whole_module = True
