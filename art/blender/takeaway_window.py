"""外帶窗口共用零件（2-2、2-3、2-4、2-6，問題 100）：牆上開到牆裙以下的洞、外帶窗的框和窗台、矮牆、外帶小物。
窗口的寬度固定 3 格，兩邊的牆留著。每間店的窗頂、遮棚、出餐檯裝飾寫在自己的店面腳本，不放這裡。

高度是照鏡頭到客人的視線算的（客人站在牆外一格，從 0.3 公尺以上要看得到）：
- 後牆：街邊那半 0.46、店內那半 0.52，窗頂 1.50 以上。
- 側牆：街邊那半 0.33、店內那半 0.52，窗頂 1.76 以上；牆裡面往店內凸的東西要再往上讓（每凸 0.1 公尺讓 0.18）。
"""
from __future__ import annotations

import copy
from contextlib import contextmanager

import numpy as np
import shop_parts_5 as S
import shopkit as K
import shops_breakfast_v2 as B2
from dining import T, cap, post
from shopkit import TH, TOP, Hole, Line, hang, smoothstep

BACK_SILL, SIDE_SILL = 0.445, 0.315  # 街邊那半窗台的下緣
BACK_TOP, SIDE_TOP = 1.50, 1.76
STEP = -0.03  # 窗台從這裡分成店內高、街邊低兩階


def span(s, line, cx0, cz0, cx1, cz1, z0, z1, rise=0.0):
    """an opening between two spots on the map, as a Hole of this wall"""
    a, b = sorted((s.u(line, cx0, cz0), s.u(line, cx1, cz1)))
    return Hole((a + b) / 2, b - a, z0, z1, rise, glass=False)


def part_of(line, a, b):
    """the stretch a..b of a straight wall"""
    p = Line(line.at(np.array(float(a))), line.at(np.array(float(b))))
    p.e = [line.e[0] if a < 1e-6 else 0.0, line.e[1] if b > line.L - 1e-6 else 0.0]
    return p


def wall_with_openings(s, line, cuts, holes=(), low=("board", 0.62), rail=True, base=True, **kw):
    """Shop.wall for a wall with doorways and serving windows. Shop.wall lets the panelling run on across a hole;
    here `cuts` go right through it: nothing stands in a doorway, and under a serving window it stops at the sill."""
    at = 0.0

    def piece(a, b):
        if b - a < 0.03:
            return
        inside = []
        for h in holes:
            if a < h.u < b:
                h = copy.copy(h)
                h.u -= a
                inside.append(h)
        ends = tuple(e for e, free in ((-1, a > 1e-6), (1, b < line.L - 1e-6)) if free)
        s.wall(part_of(line, a, b), low=low, rail=rail, base=base, holes=inside, close=ends, **kw)

    for h in sorted(cuts, key=lambda h: h.u):
        a, b = h.u - h.w / 2, h.u + h.w / 2
        piece(at, a)
        door = h.z0 < 0.1
        gap = Hole((b - a) / 2, b - a, h.z0, h.z1, h.rise, glass=False)
        s.wall(part_of(line, a, b), low=None if door else (low[0], h.z0), rail=False, base=False if door else base, holes=[gap], **kw)
        if door:  # the floor goes on through the wall
            s.solid += hang(line, B2.wbox_b(kw.get("coping", "cap"), b - a, 0.014, TH + 0.05, 0, 0.007, -TH / 2), h.u)
        at = b
    piece(at, line.L)


def serving_frame(h, frame="wood", board="top", edge="gold", jamb=0.10, head=0.10):
    """flat: posts, head and a sill in two steps round a serving window. The inner step is level with the counter in front of it"""
    back, front = -TH - 0.02, 0.05
    deep, mid = front - back, (front + back) / 2
    out = []
    for sg in (-1, 1):
        x = sg * (h.w / 2 + jamb / 2 - 0.004)
        out += B2.wbox_b(frame, jamb, h.z1 - h.z0 + 0.06, deep, x, (h.z0 + h.z1) / 2, mid, 0.06)
        out += B2.wbox_b(edge, jamb + 0.03, 0.045, deep + 0.03, x, TOP + 0.022, mid, 0.05)
        out += B2.wbox_b(edge, jamb + 0.03, 0.035, deep + 0.03, x, h.z1 - 0.05, mid, 0.05)
    lintel = 0.02 - back  # the head stays flush with the wall: further out it would cover the top of the guests' heads
    out += B2.wbox_b(frame, h.w + 2 * jamb + 0.06, head, lintel, 0, h.z1 + head / 2 - 0.004, back + lintel / 2, 0.05)
    out += B2.wbox_b(board, h.w, 0.05, front - STEP, 0, TOP - 0.025, (front + STEP) / 2, 0.05)
    out += B2.wbox_b(frame, h.w, TOP - 0.05 - h.z0, 0.05, 0, (TOP - 0.05 + h.z0) / 2, STEP + 0.025, 0.16)
    out += B2.wbox_b(board, h.w, 0.03, STEP + TH, 0, h.z0, (STEP - TH) / 2, 0.12)
    return out


def display_window(s, line, h, frame="wood", board="trim", bars=(), face=0.055):
    """an ordinary glazed window, low enough to see the guest behind it. bars = where uprights stand, in metres from the middle"""
    s.solid += hang(line, S.gateway(h, frame, face), h.u)
    out = [
        *B2.wbox_b(board, h.w + 2 * face + 0.06, 0.045, 0.09, 0, h.z0 - 0.012, 0.035, 0.06),
        *B2.wbox_b(frame, h.w, 0.03, TH, 0, h.z0 - 0.004, -TH / 2, 0.16),
    ]
    for x in bars:
        out += B2.wbox_b(frame, 0.035, h.z1 - h.z0, 0.045, x, (h.z0 + h.z1) / 2, -0.045, 0.05)
    s.solid += hang(line, out, h.u)
    w, k = h.w / 2, h.z1 - h.z0
    s.glass += hang(line, [cap("glass", [(-w, h.z0, -0.05), (w, h.z0, -0.05), (w, h.z1, -0.05), (-w, h.z1, -0.05)], mix=lambda v: smoothstep(h.z1, h.z0, v[:, 1]))], h.u)
    for x, e in ((-0.62, 0.07), (-0.34, 0.03)):
        q = [(w * x, h.z0 + k * 0.18), (w * x + e, h.z0 + k * 0.18), (w * x + e + k * 0.22, h.z0 + k * 0.60), (w * x + k * 0.22, h.z0 + k * 0.60)]
        s.glass += hang(line, [cap("shine", [(a, b, -0.045) for a, b in q])], h.u)


def low_wall(s, x0, z0, x1, z1, low=("board", 0.54), rail=True, base=True, coping="cap", tall=0.60, **kw):
    """a stretch of half-height wall you can see over, finished on both sides and on top. The room is on the right hand side from 0 to 1"""
    line = Line(s.xy(x0, z0), s.xy(x1, z1))
    s.wall(line, low=low, rail=rail, base=base, tall=tall, coping=coping, close=(-1, 1), **kw)
    return line


def newel(s, x, z, slot="cap", top="trim", h=0.70, w=0.19):
    """the post a low wall ends on, and where it meets a high one"""
    s.put([*B2.wbox(slot, w, w, h, 0, 0, h / 2, 0.06), *B2.wbox_b(slot, w + 0.05, w + 0.05, 0.05, 0, 0, 0.025, 0.1), *B2.wbox_b(top, w + 0.06, w + 0.06, 0.05, 0, 0, h + 0.02, 0.05)], x, z)


def paper_bags(n=3, slot="woodPale", mark="red"):
    """folded take-away bags standing in a row, a round mark on the front"""
    out = []
    for k in range(n):
        x, h = (k - (n - 1) / 2) * 0.15, 0.17 + 0.025 * (k % 2)
        out += B2.wbox(slot, 0.125, 0.075, h, x, 0.01 * (k % 2), h / 2, 0.05 + 0.04 * k)
        out += B2.wbox(slot, 0.13, 0.02, 0.035, x, 0.01 * (k % 2) - 0.03, h - 0.01, 0.3)
        y = 0.01 * (k % 2) - 0.0385
        a = np.linspace(0, 2 * np.pi, 11)[:-1]
        out.append(cap(mark, [(x + 0.034 * np.cos(t), y, h * 0.48 + 0.034 * np.sin(t)) for t in a], (0, -1, 0), 0.0))
    return out


def napkin_box(slot="wain"):
    return [*B2.wbox(slot, 0.16, 0.11, 0.075, 0, 0, 0.0375, 0.06), *B2.wbox("trim", 0.09, 0.03, 0.035, 0, 0, 0.09, 0.02)]


def straw_cup(slot="trim", straws=("red", "wain", "gold")):
    out = [S.lathe(slot, [(0.036, 0.11), (0.030, 0.0)], 12, (0, 0, 0), mix=0.06), S.dot("kick", (0, 0), 0.034, 0.10, 10, 0.1)]
    for k, c in enumerate(straws):
        a = 2.1 * k
        out.append(post(c, (0.012 * np.cos(a), 0.012 * np.sin(a), 0.06), (0.034 * np.cos(a), 0.034 * np.sin(a), 0.21), 0.006, 0.006, 6, k=2))
    return out


def side_rack(slot="wain", top="woodPale", w=0.46, d=0.52, h=0.30, lip=0.05):
    """a low open rack for bags and napkins beside the counter. Lower than a counter and with a raised lip, so it never looks like a place to put food"""
    t = 0.035
    return [
        *B2.wbox(slot, w, d, h, 0, 0, h / 2, 0.06),
        *B2.wbox_b(top, w + 0.03, d + 0.03, 0.03, 0, 0, h + 0.015, 0.05),
        *[p for sg in (-1, 1) for p in B2.wbox(slot, t, d + 0.03, lip, sg * (w / 2 - 0.005), 0, h + 0.03 + lip / 2, 0.08)],
        *[p for sg in (-1, 1) for p in B2.wbox(slot, w + 0.03, t, lip, 0, sg * (d / 2 - 0.005), h + 0.03 + lip / 2, 0.08)],
    ]


def cloth(slots=("red", "trim"), w=0.60, h=0.24, n=5, point=0.05):
    """flat: a short striped cloth hanging from the edge of a counter, with a scalloped hem"""
    out, x = [], np.linspace(-w / 2, w / 2, n + 1)
    for i in range(n):
        a, b, c = x[i], x[i + 1], (x[i] + x[i + 1]) / 2
        k = np.linspace(0, np.pi, 7)
        hem = np.stack([c + np.cos(k) * (b - a) / 2, -h + point - np.sin(k) * point, k * 0], 1)
        out.append(cap(slots[i % len(slots)], np.vstack([[(a, 0, 0), (b, 0, 0)], hem]), (0, 0, 1), 0.04))
    return out


def no_double_paving(s):
    """Streets are laid as four courses of slabs at one height, so they cover each other at the street corners and flicker.
    Take the corner out of the course that runs along the side; the one along the front or back keeps it."""

    def box(p):
        if len(p.v) != 4 or np.ptp(p.v[:, 2]) > 1e-6 or p.n[0][2] < 0.99:
            return None
        lo, hi = p.v.min(0), p.v.max(0)
        square = all(min(abs(v[k] - lo[k]), abs(v[k] - hi[k])) < 1e-4 for v in p.v for k in (0, 1))
        return (*lo[:2], *hi[:2], lo[2]) if square else None

    boxes = [box(p) for p in s.out]
    same = lambda a, b, ks: all(abs(a[k] - b[k]) < 1e-4 for k in ks)
    rows, columns, i = [], [], 0
    while i < len(boxes) - 1:
        a, b = boxes[i], boxes[i + 1]
        kind = None if a is None or b is None else (1, 3, 4) if same(a, b, (1, 3, 4)) else (0, 2, 4) if same(a, b, (0, 2, 4)) else None
        j = i + 1
        while kind and j < len(boxes) and boxes[j] is not None and same(a, boxes[j], kind):
            j += 1
        if kind and j - i > 2:
            k = np.array(boxes[i:j])
            (rows if kind[0] == 1 else columns).append((k[:, 0].min(), k[:, 1].min(), k[:, 2].max(), k[:, 3].max(), a[4], range(i, j)))
        i = j
    taken = {}
    for x0, y0, x1, y1, z, slabs in columns:
        for i in slabs:
            a = boxes[i]
            left = [(a[1], a[3])]
            for r in rows:
                if abs(r[4] - z) > 0.0012 or r[0] > a[2] or r[2] < a[0]:
                    continue
                left = [q for lo, hi in left for q in ((lo, min(hi, r[1] - 0.009)), (max(lo, r[3] + 0.009), hi)) if q[1] - q[0] > 0.02]
            if left != [(a[1], a[3])]:
                p = s.out[i]
                taken[i] = [S.quad(p.slot, [(a[0], lo, z), (a[2], lo, z), (a[2], hi, z), (a[0], hi, z)], (0, 0, 1), float(p.mix[0])) for lo, hi in left]
    s.out = [q for i, p in enumerate(s.out) for q in taken.get(i, [p])]


@contextmanager
def evenly_shaded(s):
    """Shade is worked out at the corners of a face, so two big floor slabs laid side by side meet in a visible step.
    Cut the slabs laid in here along the cell lines, then both sides share the same corners"""
    n = len(s.solid)
    yield
    laid, s.solid[n:] = s.solid[n:], []
    for p in laid:
        lo, hi = p.v.min(0), p.v.max(0)
        if len(p.v) != 4 or min(hi[0] - lo[0], hi[1] - lo[1]) < 1.5 * T:
            s.solid.append(p)
            continue
        xs, ys = (np.linspace(lo[k], hi[k], int(round((hi[k] - lo[k]) / T)) + 1) for k in (0, 1))
        for x0, x1 in zip(xs, xs[1:]):
            for y0, y1 in zip(ys, ys[1:]):
                s.solid.append(S.quad(p.slot, [(x0, y0, lo[2]), (x1, y0, lo[2]), (x1, y1, lo[2]), (x0, y1, lo[2])], (0, 0, 1), float(p.mix[0])))
