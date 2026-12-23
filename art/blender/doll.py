"""Dolls (v4): body plan and the small tools every piece uses. Heads are in doll_head.py, clothes in doll_body.py, characters in doll_<name>.py.

Everything is a formula (sdf.py), so seams are rounded and normals exact. Limb groups, pivots and extras are the same as chef.glb, so
walking and dress-up code keep working; `lids` (shut eyes) is the only new group.
"""
import math
import numpy as np
import sdf
import chef_common
from sdf import V, unit, smin, smax, smoothstep
from chef_common import Part, sculpt, mirror, merge, moved, sweep, ball, disc_patch, ray_poly

SHOULDER = (.104, .004, .326)                           # a doll's body: small, narrow, short limbs
HIP = (.060, .002, .118)
chef_common.PIVOTS.update({'eyes': (0, -.200, .492), 'lids': (0, -.200, .492), 'armL': SHOULDER, 'armR': (-SHOULDER[0], SHOULDER[1], SHOULDER[2]),
                           'legL': HIP, 'legR': (-HIP[0], HIP[1], HIP[2])})          # a face may set its own eye pivot (doll_head.eyes)


def front_line(name, cat, var, slot, f, pts, w, t=.0014, n=15, lift=.0003, seg=6, span=104):
    """a small raised line on the face; pts = (x, z) seen from the front"""
    uv = sdf.bezier(pts, n)
    o = np.stack([uv[:, 0], uv[:, 0] * 0 - .5, uv[:, 1]], 1)
    p = sdf.march(f, o, np.repeat(V(0, 1, 0)[None], n, 0))
    nn = unit(sdf.grad(f, p, .004))
    v, fa, nr = sweep(p + nn * lift, nn, sdf.sample_smooth(w, n), t, seg, span=span)
    return Part(name, 'head', cat, var, slot, v, fa, nr)


def pad(q, lat, th, r=None):
    """a soft slab lying on any surface: q = distance above that surface, lat = signed distance to its outline (negative = inside)"""
    r = np.minimum(th * .48, .014) if r is None else np.minimum(r, th * .49)
    u, w = lat + r, np.abs(q - th / 2) - th / 2 + r
    return np.hypot(np.maximum(u, 0), np.maximum(w, 0)) + np.minimum(np.maximum(u, w), 0) - r


def loop(pts, smooth=9):
    """closed smooth function of an angle in degrees through (angle, value) points"""
    a = np.array(sorted((p % 360, v) for p, v in pts), float)
    x = np.r_[a[-2:, 0] - 360, a[:, 0], a[:2, 0] + 360]
    y = np.r_[a[-2:, 1], a[:, 1], a[:2, 1]]
    g = np.arange(-30, 391)
    t = np.interp(g, x, y)
    k = np.hanning(2 * smooth + 3)[1:-1]
    t = np.convolve(np.pad(t, smooth, mode='edge'), k / k.sum(), 'valid')
    return lambda q: np.interp(np.asarray(q) % 360, g, t)


def polar(P, c, R):
    """angle around an axis (degrees, 0 = front, + = chef's left) and angle away from it (radians)"""
    q = (P - V(*c)) @ np.asarray(R)
    return np.degrees(np.arctan2(q[:, 0], -q[:, 1])) % 360, np.arctan2(np.hypot(q[:, 0], q[:, 1]), q[:, 2])


def tilt(back, side=0.0, turn=0.0):
    """headwear axes tilted back / to the chef's left (degrees); columns = local x, y, z"""
    return sdf.rot((0, 0, 1), math.radians(turn)) @ sdf.rot((0, 1, 0), math.radians(side)) @ sdf.rot((1, 0, 0), -math.radians(back))
