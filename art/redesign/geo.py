"""Pure-Python/numpy high-detail 3D geometry builder for messy-pot redesign models.

Coordinate system: glTF +Y up (+X right, +Y up, +Z front / toward camera).
Scale: 1 game tile = 0.75 m. Floor top = y=0.0. Countertop = y=0.52. Table top = y=0.40. Chair seat = y=0.20.
Output format matches src/client/play/scene/library.ts + assets.ts exactly:
  - Each logical asset is a parent glTF node with extras {name, ...} and one child mesh node.
  - COLOR_0 (VEC4, uint8 normalized) = (ao, slot_index / 63, blend, 1.0).
  - Companion JSON holds {slots, palette, blend, gloss, items, ...}.
"""

from __future__ import annotations

import json
import math
import struct
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterable, Sequence

import numpy as np

TILE = 0.75
TOP = 0.52
TABLE_TOP = 0.40
CHAIR_TOP = 0.20
PLATE_DIAMETER = 0.338 * 1.2  # 0.4056 m rendered diameter (ware_plate 0.338 * kit.plate 1.2)


def unit(v: np.ndarray) -> np.ndarray:
    v = np.asarray(v, dtype=np.float64)
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.where(n > 1e-12, n, 1.0)


def smoothstep(edge0: float, edge1: float, x: np.ndarray | float) -> np.ndarray:
    t = np.clip((np.asarray(x, dtype=np.float64) - edge0) / max(edge1 - edge0, 1e-12), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def rot_x(deg: float) -> np.ndarray:
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]], dtype=np.float64)


def rot_y(deg: float) -> np.ndarray:
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]], dtype=np.float64)


def rot_z(deg: float) -> np.ndarray:
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]], dtype=np.float64)


def euler_rot(rx: float = 0.0, ry: float = 0.0, rz: float = 0.0) -> np.ndarray:
    return rot_y(ry) @ rot_x(rx) @ rot_z(rz)


@dataclass
class Part:
    slot: str
    v: np.ndarray  # (N, 3) float64
    f: np.ndarray  # (M, 3) int32
    n: np.ndarray  # (N, 3) float64
    mix: np.ndarray  # (N,) float64 0..1
    ao: np.ndarray = field(default_factory=lambda: np.empty(0))

    def __post_init__(self) -> None:
        self.v = np.asarray(self.v, dtype=np.float64).reshape(-1, 3)
        self.f = np.asarray(self.f, dtype=np.int32).reshape(-1, 3)
        self.n = unit(np.asarray(self.n, dtype=np.float64).reshape(-1, 3))
        self.mix = np.clip(np.asarray(self.mix, dtype=np.float64).reshape(-1), 0.0, 1.0)
        if self.ao.size != len(self.v):
            self.ao = np.ones(len(self.v), dtype=np.float64)

    def copy(self) -> "Part":
        return Part(self.slot, self.v.copy(), self.f.copy(), self.n.copy(), self.mix.copy(), self.ao.copy())


def make_part(slot: str, v, f, n=None, mix: float | np.ndarray = 0.0, ao: float | np.ndarray = 1.0, weld: bool = True) -> Part:
    v = np.asarray(v, dtype=np.float64).reshape(-1, 3)
    f = np.asarray(f, dtype=np.int32).reshape(-1, 3)
    if len(v) == 0 or len(f) == 0:
        return Part(slot, np.zeros((0, 3)), np.zeros((0, 3), dtype=np.int32), np.zeros((0, 3)), np.zeros(0), np.zeros(0))
    if n is None:
        n = compute_normals(v, f, weld=weld)
    if np.ndim(mix) == 0:
        m = np.full(len(v), float(mix), dtype=np.float64)
    else:
        m = np.asarray(mix, dtype=np.float64).reshape(-1)
    if np.ndim(ao) == 0:
        a = np.full(len(v), float(ao), dtype=np.float64)
    else:
        a = np.asarray(ao, dtype=np.float64).reshape(-1)
    return Part(slot, v, f, n, m, a)


def compute_normals(v: np.ndarray, f: np.ndarray, weld: bool = True) -> np.ndarray:
    if len(f) == 0:
        return np.tile([0.0, 1.0, 0.0], (len(v), 1))
    v0, v1, v2 = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    fn = np.cross(v1 - v0, v2 - v0)
    n = np.zeros_like(v)
    np.add.at(n, f[:, 0], fn)
    np.add.at(n, f[:, 1], fn)
    np.add.at(n, f[:, 2], fn)
    if weld:
        _, inv = np.unique(np.round(v, 5), axis=0, return_inverse=True)
        inv = inv.ravel()
        wn = np.zeros((int(inv.max()) + 1, 3), dtype=np.float64)
        np.add.at(wn, inv, n)
        n = wn[inv]
    norms = np.linalg.norm(n, axis=1, keepdims=True)
    n = np.where(norms > 1e-12, n / np.where(norms > 1e-12, norms, 1.0), np.array([[0.0, 1.0, 0.0]]))
    return n


def flatten(parts: Sequence[Part] | Part) -> list[Part]:
    if isinstance(parts, Part):
        return [parts] if len(parts.f) else []
    out: list[Part] = []
    for p in parts:
        out.extend(flatten(p))
    return out


def xform(
    parts: Sequence[Part] | Part,
    t: Sequence[float] = (0.0, 0.0, 0.0),
    ry: float = 0.0,
    rx: float = 0.0,
    rz: float = 0.0,
    s: float | Sequence[float] = 1.0,
    R: np.ndarray | None = None,
) -> list[Part]:
    ps = flatten(parts)
    if R is None:
        R = euler_rot(rx, ry, rz)
    sv = np.array([s, s, s], dtype=np.float64) if np.ndim(s) == 0 else np.asarray(s, dtype=np.float64)
    tv = np.asarray(t, dtype=np.float64)
    mirror = (sv[0] * sv[1] * sv[2]) < 0
    inv_s = np.where(np.abs(sv) > 1e-9, 1.0 / sv, 1.0)
    out = []
    for p in ps:
        nv = (p.v * sv) @ R.T + tv
        nn = unit((p.n * inv_s) @ R.T)
        nf = p.f[:, [0, 2, 1]].copy() if mirror else p.f.copy()
        out.append(Part(p.slot, nv, nf, nn, p.mix.copy(), p.ao.copy()))
    return out


def recolor(parts: Sequence[Part] | Part, slot: str, mix: float | None = None) -> list[Part]:
    return [
        Part(
            slot,
            p.v.copy(),
            p.f.copy(),
            p.n.copy(),
            np.full(len(p.v), float(mix), dtype=np.float64) if mix is not None else p.mix.copy(),
            p.ao.copy(),
        )
        for p in flatten(parts)
    ]


def ensure_outward(v: np.ndarray, f: np.ndarray) -> np.ndarray:
    """For a closed solid, flip triangle winding if signed volume is negative."""
    vol = np.einsum("ij,ij->", v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]]))
    return f[:, [0, 2, 1]].copy() if vol < 0 else f


def bounds(parts: Sequence[Part] | Part) -> tuple[np.ndarray, np.ndarray]:
    ps = flatten(parts)
    if not ps:
        return np.zeros(3), np.zeros(3)
    lo = np.min([p.v.min(axis=0) for p in ps], axis=0)
    hi = np.max([p.v.max(axis=0) for p in ps], axis=0)
    return lo, hi


def ground(parts: Sequence[Part] | Part, target_y: float = 0.0) -> list[Part]:
    lo, _ = bounds(parts)
    return xform(parts, t=(0.0, target_y - lo[1], 0.0))


def center_xz(parts: Sequence[Part] | Part) -> list[Part]:
    lo, hi = bounds(parts)
    return xform(parts, t=(-(lo[0] + hi[0]) / 2.0, 0.0, -(lo[2] + hi[2]) / 2.0))


def scale_to_width(parts: Sequence[Part] | Part, width_x: float) -> list[Part]:
    lo, hi = bounds(parts)
    cur = max(hi[0] - lo[0], hi[2] - lo[2], 1e-6)
    return xform(parts, s=width_x / cur)


def mix_height(parts: Sequence[Part] | Part, y0: float, y1: float, m0: float = 0.0, m1: float = 1.0) -> list[Part]:
    out = []
    for p in flatten(parts):
        t = smoothstep(y0, y1, p.v[:, 1])
        q = p.copy()
        q.mix = np.clip(m0 + (m1 - m0) * t, 0.0, 1.0)
        out.append(q)
    return out


# ─────────────────────── PRIMITIVES ───────────────────────


def quad(
    slot: str,
    pts: Sequence[Sequence[float]],
    nrm: Sequence[float] | None = None,
    mix: float | Sequence[float] = 0.0,
    ao: float | Sequence[float] = 1.0,
) -> Part:
    """Single oriented quad (p0,p1,p2,p3) CCW from outward normal."""
    v = np.asarray(pts, dtype=np.float64)
    f = np.array([[0, 1, 2], [0, 2, 3]], dtype=np.int32)
    if nrm is None:
        n_vec = unit(np.cross(v[1] - v[0], v[2] - v[0]))
    else:
        n_vec = unit(np.asarray(nrm, dtype=np.float64))
        if np.dot(np.cross(v[1] - v[0], v[2] - v[0]), n_vec) < 0:
            f = f[:, [0, 2, 1]]
    n = np.tile(n_vec, (4, 1))
    m = np.full(4, float(mix)) if np.ndim(mix) == 0 else np.asarray(mix, dtype=np.float64)
    a = np.full(4, float(ao)) if np.ndim(ao) == 0 else np.asarray(ao, dtype=np.float64)
    return Part(slot, v, f, n, m, a)


def box(
    slot: str,
    sx: float,
    sy: float,
    sz: float,
    c: Sequence[float] = (0.0, 0.0, 0.0),
    mix: float = 0.0,
    bottom: bool = True,
) -> Part:
    """Sharp axis-aligned box centered at c=(cx, cy, cz)."""
    cx, cy, cz = c
    x0, x1 = cx - sx / 2, cx + sx / 2
    y0, y1 = cy - sy / 2, cy + sy / 2
    z0, z1 = cz - sz / 2, cz + sz / 2
    faces = [
        ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1), mix * 0.6),
        ([(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)], (0, 0, -1), mix * 1.1),
        ([(x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)], (1, 0, 0), mix * 0.8),
        ([(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], (-1, 0, 0), mix * 0.9),
        ([(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)], (0, 1, 0), mix * 0.2),
    ]
    if bottom:
        faces.append(([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0), mix * 1.4))
    vs, fs, ns, ms = [], [], [], []
    for k, (pts, nrm, mx) in enumerate(faces):
        vs.extend(pts)
        ns.extend([nrm] * 4)
        ms.extend([mx] * 4)
        b = k * 4
        fs.extend([[b, b + 1, b + 2], [b, b + 2, b + 3]])
    return Part(slot, np.array(vs), np.array(fs, dtype=np.int32), np.array(ns), np.array(ms))


def bevel_box(
    slot: str,
    sx: float,
    sy: float,
    sz: float,
    r: float = 0.015,
    segs: int = 3,
    c: Sequence[float] = (0.0, 0.0, 0.0),
    mix: float = 0.0,
    top_mix: float | None = None,
) -> Part:
    """Smooth rounded box using superellipsoid-like corner grid (subdivided cube projected onto inset box + sphere r)."""
    hx, hy, hz = sx / 2.0, sy / 2.0, sz / 2.0
    r = min(r, hx * 0.96, hy * 0.96, hz * 0.96)
    if r <= 1e-5 or segs <= 0:
        return box(slot, sx, sy, sz, c, mix)
    ix, iy, iz = max(hx - r, 0.0), max(hy - r, 0.0), max(hz - r, 0.0)
    # Build 6 cube faces with extra edge rings concentrated on the bevel arc
    def axis_coords(half: float, inset: float) -> np.ndarray:
        if inset <= 1e-6:
            ang = np.linspace(-math.pi / 2, math.pi / 2, segs * 2 + 1)
            return np.sin(ang)
        t_pos = np.linspace(0.0, 1.0, segs + 1)
        # Map [-1,1] via flat center + rounded corner bands
        lo = -inset - r * np.sin(t_pos[::-1] * math.pi / 2)[1:]
        hi = inset + r * np.sin(t_pos * math.pi / 2)[1:]
        mid = np.array([-inset, 0.0, inset]) if inset > 0.01 else np.array([-inset, inset])
        return np.concatenate([lo, mid, hi])

    xs = axis_coords(hx, ix)
    ys = axis_coords(hy, iy)
    zs = axis_coords(hz, iz)

    def project(pts: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        cl = np.stack(
            [
                np.clip(pts[:, 0], -ix, ix),
                np.clip(pts[:, 1], -iy, iy),
                np.clip(pts[:, 2], -iz, iz),
            ],
            axis=1,
        )
        d = pts - cl
        ln = np.linalg.norm(d, axis=1, keepdims=True)
        n = np.where(ln > 1e-9, d / np.where(ln > 1e-9, ln, 1.0), np.array([[0.0, 1.0, 0.0]]))
        # Re-normalize pure flat face interior normals cleanly
        return cl + n * r, n

    vs_all, fs_all, ns_all = [], [], []
    base = 0
    face_specs = [
        # (u_arr, v_arr, make_pt(u,v)) oriented CCW outward
        (xs, ys, lambda u, v: (u, v, hz), (0, 0, 1)),
        (xs[::-1], ys, lambda u, v: (u, v, -hz), (0, 0, -1)),
        (zs[::-1], ys, lambda u, v: (hx, v, u), (1, 0, 0)),
        (zs, ys, lambda u, v: (-hx, v, u), (-1, 0, 0)),
        (xs, zs[::-1], lambda u, v: (u, hy, v), (0, 1, 0)),
        (xs, zs, lambda u, v: (u, -hy, v), (0, -1, 0)),
    ]
    for ua, va, fn, fallback_n in face_specs:
        nu, nv = len(ua), len(va)
        U, V = np.meshgrid(ua, va, indexing="xy")  # (nv, nu)
        px, py, pz = fn(U, V)
        if np.ndim(px) == 0:
            px = np.full_like(U, px)
        if np.ndim(py) == 0:
            py = np.full_like(U, py)
        if np.ndim(pz) == 0:
            pz = np.full_like(U, pz)
        raw = np.stack([px, py, pz], axis=-1).reshape(-1, 3)
        # Snap interior normals strictly to face normal for crisp flat reflections
        pt, nrm = project(raw)
        is_flat = (
            (np.abs(raw[:, 0]) < ix - 1e-6) * (np.abs(raw[:, 1]) < iy - 1e-6)
            + (np.abs(raw[:, 0]) < ix - 1e-6) * (np.abs(raw[:, 2]) < iz - 1e-6)
            + (np.abs(raw[:, 1]) < iy - 1e-6) * (np.abs(raw[:, 2]) < iz - 1e-6)
        )
        nrm[is_flat] = np.asarray(fallback_n, dtype=np.float64)
        vs_all.append(pt)
        ns_all.append(nrm)
        jj, ii = np.meshgrid(np.arange(nv - 1), np.arange(nu - 1), indexing="ij")
        a = base + jj * nu + ii
        b = a + 1
        d = a + nu
        e = d + 1
        f = np.concatenate(
            [
                np.stack([a, b, e], axis=-1).reshape(-1, 3),
                np.stack([a, e, d], axis=-1).reshape(-1, 3),
            ],
            axis=0,
        )
        fs_all.append(f)
        base += nu * nv

    v = np.vstack(vs_all) + np.asarray(c, dtype=np.float64)
    n = np.vstack(ns_all)
    f = np.vstack(fs_all).astype(np.int32)
    f = ensure_outward(v - np.asarray(c, dtype=np.float64), f)
    if top_mix is not None:
        m = mix + (top_mix - mix) * smoothstep(-hy, hy, v[:, 1] - c[1])
    else:
        m = np.full(len(v), float(mix), dtype=np.float64)
    return Part(slot, v, f, n, m)


def lathe(
    slot: str,
    profile: Sequence[tuple[float, float]],
    segs: int = 32,
    crease_cos: float = 0.55,
    mix: float | np.ndarray = 0.0,
    closed: bool = True,
    c: Sequence[float] = (0.0, 0.0, 0.0),
) -> Part:
    """Revolve 2D (radius, y) profile around Y axis. Handles sharp creases cleanly (keeps split normals)."""
    prof = np.asarray(profile, dtype=np.float64)
    if len(prof) < 2:
        return make_part(slot, [], [])
    # Segment tangents and outward normals in (r, y) plane; determine orientation from signed area if closed
    if closed and np.hypot(prof[0, 0], prof[-1, 0]) < 1e-4:
        # signed area in (r, y)
        area = 0.5 * np.sum(prof[:-1, 0] * prof[1:, 1] - prof[1:, 0] * prof[:-1, 1])
        if area < 0:
            prof = prof[::-1]
    dr = prof[1:, 0] - prof[:-1, 0]
    dy = prof[1:, 1] - prof[:-1, 1]
    ln = np.hypot(dr, dy)
    ln_s = np.where(ln > 1e-9, ln, 1.0)
    # Outward normal for CCW profile going up on outer wall: (dy, -dr)
    sn_r = dy / ln_s
    sn_y = -dr / ln_s
    # Detect if overall profile goes downward on outer wall and user didn't close at axis
    m_segs = len(prof) - 1

    def blend_n(k0: int, k1: int) -> tuple[float, float]:
        if k0 < 0 or k1 >= m_segs:
            k = k0 if k0 >= 0 else k1
            return sn_r[k], sn_y[k]
        dot = sn_r[k0] * sn_r[k1] + sn_y[k0] * sn_y[k1]
        if dot < crease_cos:
            return sn_r[k1], sn_y[k1]
        nr, ny = sn_r[k0] + sn_r[k1], sn_y[k0] + sn_y[k1]
        ll = math.hypot(nr, ny) or 1.0
        return nr / ll, ny / ll

    ang = np.linspace(0.0, math.tau, segs + 1)
    sin_a, cos_a = np.sin(ang), np.cos(ang)
    vs, ns, fs, ms = [], [], [], []
    is_mix_arr = np.ndim(mix) > 0
    for k in range(m_segs):
        r0, y0 = prof[k]
        r1, y1 = prof[k + 1]
        if math.hypot(r1 - r0, y1 - y0) < 1e-8:
            continue
        if k == 0 or (sn_r[k - 1] * sn_r[k] + sn_y[k - 1] * sn_y[k] < crease_cos):
            n0r, n0y = sn_r[k], sn_y[k]
        else:
            nr, ny = sn_r[k - 1] + sn_r[k], sn_y[k - 1] + sn_y[k]
            ll = math.hypot(nr, ny) or 1.0
            n0r, n0y = nr / ll, ny / ll
        if k == m_segs - 1 or (sn_r[k] * sn_r[k + 1] + sn_y[k] * sn_y[k + 1] < crease_cos):
            n1r, n1y = sn_r[k], sn_y[k]
        else:
            nr, ny = sn_r[k] + sn_r[k + 1], sn_y[k] + sn_y[k + 1]
            ll = math.hypot(nr, ny) or 1.0
            n1r, n1y = nr / ll, ny / ll

        base = sum(len(a) for a in vs)
        ring0 = np.stack([r0 * sin_a, np.full_like(sin_a, y0), r0 * cos_a], axis=1)
        ring1 = np.stack([r1 * sin_a, np.full_like(sin_a, y1), r1 * cos_a], axis=1)
        nr0 = np.stack([n0r * sin_a, np.full_like(sin_a, n0y), n0r * cos_a], axis=1)
        nr1 = np.stack([n1r * sin_a, np.full_like(sin_a, n1y), n1r * cos_a], axis=1)
        vs.extend([ring0, ring1])
        ns.extend([nr0, nr1])
        if is_mix_arr:
            ms.extend([np.full(segs + 1, mix[k]), np.full(segs + 1, mix[k + 1])])
        else:
            ms.extend([np.full(segs + 1, float(mix)), np.full(segs + 1, float(mix))])
        stride = segs + 1
        j = np.arange(segs)
        a = base + j
        b = a + 1
        d = base + stride + j
        e = d + 1
        if r0 > 1e-6:
            fs.append(np.stack([a, b, e], axis=1))
        if r1 > 1e-6:
            fs.append(np.stack([a, e, d], axis=1))
    if not vs:
        return make_part(slot, [], [])
    v = np.vstack(vs) + np.asarray(c, dtype=np.float64)
    n = unit(np.vstack(ns))
    f = np.vstack(fs).astype(np.int32)
    m = np.concatenate(ms)
    return Part(slot, v, f, n, m)


def banded_lathe(
    profile: Sequence[tuple[float, float]],
    slots: Sequence[str],
    segs: int = 40,
    mix_fn: Callable[[str, np.ndarray], np.ndarray] | None = None,
    c: Sequence[float] = (0.0, 0.0, 0.0),
) -> list[Part]:
    """Revolve profile where each segment k uses slots[k], keeping smooth normals across bands."""
    prof = np.asarray(profile, dtype=np.float64)
    assert len(slots) == len(prof) - 1
    out: list[Part] = []
    # Compute smooth normals along full profile first
    dr = prof[1:, 0] - prof[:-1, 0]
    dy = prof[1:, 1] - prof[:-1, 1]
    ln = np.where(np.hypot(dr, dy) > 1e-9, np.hypot(dr, dy), 1.0)
    sn_r, sn_y = dy / ln, -dr / ln
    # Check winding for closed loop
    if np.hypot(prof[0, 0], prof[-1, 0]) < 1e-4:
        area = 0.5 * np.sum(prof[:-1, 0] * prof[1:, 1] - prof[1:, 0] * prof[:-1, 1])
        if area < 0:
            prof = prof[::-1]
            slots = list(slots)[::-1]
            dr = prof[1:, 0] - prof[:-1, 0]
            dy = prof[1:, 1] - prof[:-1, 1]
            ln = np.where(np.hypot(dr, dy) > 1e-9, np.hypot(dr, dy), 1.0)
            sn_r, sn_y = dy / ln, -dr / ln

    m_segs = len(prof) - 1
    ang = np.linspace(0.0, math.tau, segs + 1)
    sin_a, cos_a = np.sin(ang), np.cos(ang)
    groups: dict[str, list[tuple[np.ndarray, np.ndarray, np.ndarray]]] = {}
    for k in range(m_segs):
        r0, y0 = prof[k]
        r1, y1 = prof[k + 1]
        if math.hypot(r1 - r0, y1 - y0) < 1e-8:
            continue
        def n_at(i0: int, i1: int, cur: int) -> tuple[float, float]:
            if i0 < 0 or i1 >= m_segs:
                return sn_r[cur], sn_y[cur]
            if sn_r[i0] * sn_r[i1] + sn_y[i0] * sn_y[i1] < 0.45:
                return sn_r[cur], sn_y[cur]
            nr, ny = sn_r[i0] + sn_r[i1], sn_y[i0] + sn_y[i1]
            ll = math.hypot(nr, ny) or 1.0
            return nr / ll, ny / ll
        n0r, n0y = n_at(k - 1, k, k)
        n1r, n1y = n_at(k, k + 1, k)
        ring0 = np.stack([r0 * sin_a, np.full_like(sin_a, y0), r0 * cos_a], axis=1)
        ring1 = np.stack([r1 * sin_a, np.full_like(sin_a, y1), r1 * cos_a], axis=1)
        nr0 = np.stack([n0r * sin_a, np.full_like(sin_a, n0y), n0r * cos_a], axis=1)
        nr1 = np.stack([n1r * sin_a, np.full_like(sin_a, n1y), n1r * cos_a], axis=1)
        j = np.arange(segs)
        tri = []
        if r0 > 1e-6:
            tri.append(np.stack([j, j + 1, segs + 1 + j + 1], axis=1))
        if r1 > 1e-6:
            tri.append(np.stack([j, segs + 1 + j + 1, segs + 1 + j], axis=1))
        groups.setdefault(slots[k], []).append((np.vstack([ring0, ring1]), np.vstack([nr0, nr1]), np.vstack(tri)))

    cv = np.asarray(c, dtype=np.float64)
    for sl, chunks in groups.items():
        vs, ns, fs = [], [], []
        b = 0
        for v_c, n_c, f_c in chunks:
            vs.append(v_c)
            ns.append(n_c)
            fs.append(f_c + b)
            b += len(v_c)
        vv = np.vstack(vs) + cv
        nn = unit(np.vstack(ns))
        ff = np.vstack(fs).astype(np.int32)
        mm = mix_fn(sl, vv) if mix_fn else np.zeros(len(vv), dtype=np.float64)
        out.append(Part(sl, vv, ff, nn, mm))
    return out


def arc_pts(r: float, y: float, q: float, a0: float, a1: float, steps: int = 5) -> list[tuple[float, float]]:
    return [
        (max(0.0, r + q * math.cos(math.radians(a0 + (a1 - a0) * k / steps))), y + q * math.sin(math.radians(a0 + (a1 - a0) * k / steps)))
        for k in range(steps + 1)
    ]


def catmull_rom(pts: Sequence[Sequence[float]], steps_per_seg: int = 5) -> np.ndarray:
    p = np.asarray(pts, dtype=np.float64)
    if len(p) < 3:
        return p
    ext = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(len(p) - 1):
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        for k in range(steps_per_seg):
            t = k / steps_per_seg
            t2, t3 = t * t, t * t * t
            pt = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
            out.append(pt)
    out.append(p[-1])
    return np.array(out)


def cylinder(slot: str, r: float, h: float, r_top: float | None = None, bevel: float = 0.008, segs: int = 28, c: Sequence[float] = (0.0, 0.0, 0.0), mix: float = 0.0) -> Part:
    """Beveled cylinder resting on y=c[1], extending to y=c[1]+h."""
    rt = r if r_top is None else r_top
    q = min(bevel, h * 0.45, r * 0.45, rt * 0.45)
    if q < 1e-4:
        prof = [(0.0, 0.0), (r, 0.0), (rt, h), (0.0, h)]
    else:
        prof = [(0.0, 0.0), *arc_pts(r - q, q, q, -90, 0, 3), *arc_pts(rt - q, h - q, q, 0, 90, 3), (0.0, h)]
    return lathe(slot, prof, segs=segs, mix=mix, c=c)


def sphere(slot: str, rx: float, ry: float | None = None, rz: float | None = None, segs: int = 24, rings: int = 14, c: Sequence[float] = (0.0, 0.0, 0.0), mix: float = 0.0, warp: Callable[[np.ndarray], np.ndarray] | None = None) -> Part:
    ry = rx if ry is None else ry
    rz = rx if rz is None else rz
    prof = arc_pts(0.0, 0.0, 1.0, -90, 90, rings)
    p = lathe(slot, prof, segs=segs, mix=mix)
    p.v[:, 0] *= rx
    p.v[:, 1] *= ry
    p.v[:, 2] *= rz
    if warp is not None:
        p.v = warp(p.v)
        p.n = compute_normals(p.v, p.f, weld=True)
    else:
        p.n = unit(p.n / np.array([max(rx, 1e-6), max(ry, 1e-6), max(rz, 1e-6)]))
    p.v += np.asarray(c, dtype=np.float64)
    return p


def capsule(slot: str, r: float, length: float, segs: int = 20, rings: int = 6, c: Sequence[float] = (0.0, 0.0, 0.0), mix: float = 0.0) -> Part:
    hl = length / 2.0
    prof = [*arc_pts(0.0, -hl, r, -90, 0, rings), *arc_pts(0.0, hl, r, 0, 90, rings)]
    return lathe(slot, prof, segs=segs, mix=mix, c=c)


def torus(slot: str, R: float, r: float, segs: int = 32, tube_segs: int = 14, c: Sequence[float] = (0.0, 0.0, 0.0), mix: float = 0.0) -> Part:
    prof = [(R + r * math.cos(t), r * math.sin(t)) for t in np.linspace(0, math.tau, tube_segs + 1)]
    # Make sure outward normal points away from tube center
    prof = prof[::-1]
    return lathe(slot, prof, segs=segs, crease_cos=-1.0, mix=mix, closed=False, c=c)


def pipe(slot: str, pts: Sequence[Sequence[float]], radii: float | Sequence[float], segs: int = 16, cap_ends: bool = True, mix: float = 0.0) -> Part:
    """Sweep a circular tube along a 3D polyline using parallel transport frames."""
    P = np.asarray(pts, dtype=np.float64)
    m = len(P)
    if np.ndim(radii) == 0:
        R = np.full(m, float(radii))
    else:
        R = np.asarray(radii, dtype=np.float64)
    # Tangents
    T = np.zeros_like(P)
    T[0] = P[1] - P[0]
    T[-1] = P[-1] - P[-2]
    if m > 2:
        T[1:-1] = P[2:] - P[:-2]
    T = unit(T)
    # Parallel transport frame
    up0 = np.array([0.0, 1.0, 0.0]) if abs(T[0, 1]) < 0.9 else np.array([1.0, 0.0, 0.0])
    N = np.zeros_like(P)
    B = np.zeros_like(P)
    N[0] = unit(np.cross(up0, T[0]))
    B[0] = np.cross(T[0], N[0])
    for i in range(1, m):
        v = np.cross(T[i - 1], T[i])
        s = np.linalg.norm(v)
        if s < 1e-6:
            N[i] = N[i - 1]
        else:
            axis = v / s
            ang = math.acos(float(np.clip(np.dot(T[i - 1], T[i]), -1.0, 1.0)))
            c_, s_ = math.cos(ang), math.sin(ang)
            N[i] = N[i - 1] * c_ + np.cross(axis, N[i - 1]) * s_ + axis * np.dot(axis, N[i - 1]) * (1 - c_)
            N[i] = unit(N[i] - T[i] * np.dot(N[i], T[i]))
        B[i] = np.cross(T[i], N[i])

    ang = np.linspace(0, math.tau, segs + 1)
    ca, sa = np.cos(ang), np.sin(ang)
    vs, ns, fs = [], [], []
    for i in range(m):
        ring_n = ca[:, None] * N[i] + sa[:, None] * B[i]
        ring_v = P[i] + ring_n * R[i]
        vs.append(ring_v)
        ns.append(ring_n)
    stride = segs + 1
    for i in range(m - 1):
        b = i * stride
        j = np.arange(segs)
        fs.append(np.stack([b + j, b + j + 1, b + stride + j + 1], axis=1))
        fs.append(np.stack([b + j, b + stride + j + 1, b + stride + j], axis=1))
    # Verify outward winding on first ring
    v_arr = np.vstack(vs)
    n_arr = np.vstack(ns)
    f_arr = np.vstack(fs).astype(np.int32)
    tri0 = np.cross(v_arr[f_arr[0, 1]] - v_arr[f_arr[0, 0]], v_arr[f_arr[0, 2]] - v_arr[f_arr[0, 0]])
    if np.dot(tri0, n_arr[f_arr[0, 0]]) < 0:
        f_arr = f_arr[:, [0, 2, 1]]
    if cap_ends:
        # Start cap
        c0_idx = len(v_arr)
        v_arr = np.vstack([v_arr, P[0:1]])
        n_arr = np.vstack([n_arr, (-T[0])[None, :]])
        j = np.arange(segs)
        cap0_pts = []
        for k in range(segs):
            v1 = v_arr[k]
            v2 = v_arr[k + 1]
            if np.dot(np.cross(v1 - P[0], v2 - P[0]), -T[0]) >= 0:
                cap0_pts.append([c0_idx, k, k + 1])
            else:
                cap0_pts.append([c0_idx, k + 1, k])
        # End cap
        c1_idx = len(v_arr)
        base_end = (m - 1) * stride
        v_arr = np.vstack([v_arr, P[-1:]])
        n_arr = np.vstack([n_arr, T[-1][None, :]])
        cap1_pts = []
        for k in range(segs):
            v1 = v_arr[base_end + k]
            v2 = v_arr[base_end + k + 1]
            if np.dot(np.cross(v1 - P[-1], v2 - P[-1]), T[-1]) >= 0:
                cap1_pts.append([c1_idx, base_end + k, base_end + k + 1])
            else:
                cap1_pts.append([c1_idx, base_end + k + 1, base_end + k])
        f_arr = np.vstack([f_arr, np.array(cap0_pts + cap1_pts, dtype=np.int32)])
    return Part(slot, v_arr, f_arr, unit(n_arr), np.full(len(v_arr), float(mix)))


def poly_prism(slot: str, pts_xz: Sequence[tuple[float, float]], y0: float, y1: float, mix: float = 0.0, top_only: bool = False) -> Part:
    """Extrude a simple 2D polygon in (x, z) from y0 to y1 using ear-clipping triangulation."""
    pts = np.asarray(pts_xz, dtype=np.float64)
    # Remove duplicate closing point
    if len(pts) > 2 and np.linalg.norm(pts[0] - pts[-1]) < 1e-7:
        pts = pts[:-1]
    # Ensure CCW in (x, -z) == CW in (x, z) so +Y normal points up!
    signed = 0.5 * np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1])
    # For (x, z) plane: cross((dx1, 0, dz1), (dx2, 0, dz2)).y = dz1*dx2 - dx1*dz2
    # So positive (x*z' - x'*z) means normal is -Y -> reverse!
    if signed > 0:
        pts = pts[::-1]
    n_pts = len(pts)
    # Ear clipping on (x, -z)
    p2 = np.stack([pts[:, 0], -pts[:, 1]], axis=1)
    idxs = list(range(n_pts))
    tris: list[tuple[int, int, int]] = []
    guard = n_pts * n_pts + 10
    while len(idxs) > 3 and guard > 0:
        guard -= 1
        clipped = False
        m = len(idxs)
        for k in range(m):
            i0, i1, i2 = idxs[(k - 1) % m], idxs[k], idxs[(k + 1) % m]
            a, b, c_ = p2[i0], p2[i1], p2[i2]
            cross = (b[0] - a[0]) * (c_[1] - a[1]) - (b[1] - a[1]) * (c_[0] - a[0])
            if cross <= 1e-9:
                continue
            inside = False
            for j in idxs:
                if j in (i0, i1, i2):
                    continue
                q = p2[j]
                c1 = (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])
                c2 = (c_[0] - b[0]) * (q[1] - b[1]) - (c_[1] - b[1]) * (q[0] - b[0])
                c3 = (a[0] - c_[0]) * (q[1] - c_[1]) - (a[1] - c_[1]) * (q[0] - c_[0])
                if c1 >= -1e-9 and c2 >= -1e-9 and c3 >= -1e-9:
                    inside = True
                    break
            if not inside:
                tris.append((i0, i1, i2))
                idxs.pop(k)
                clipped = True
                break
        if not clipped:
            break
    if len(idxs) == 3:
        tris.append((idxs[0], idxs[1], idxs[2]))

    vs, ns, fs, ms = [], [], [], []
    # Top face (+Y)
    top_v = np.stack([pts[:, 0], np.full(n_pts, y1), pts[:, 1]], axis=1)
    vs.append(top_v)
    ns.append(np.tile([0.0, 1.0, 0.0], (n_pts, 1)))
    ms.append(np.full(n_pts, float(mix)))
    fs.append(np.array(tris, dtype=np.int32))
    b = n_pts
    if not top_only:
        # Side walls
        for k in range(n_pts):
            k1 = (k + 1) % n_pts
            p0 = (pts[k, 0], y0, pts[k, 1])
            p1 = (pts[k1, 0], y0, pts[k1, 1])
            p2_ = (pts[k1, 0], y1, pts[k1, 1])
            p3 = (pts[k, 0], y1, pts[k, 1])
            ex, ez = pts[k1, 0] - pts[k, 0], pts[k1, 1] - pts[k, 1]
            # outward normal for CCW in (x,-z): (dz, 0, -dx) -> verify!
            nv = unit(np.array([-ez, 0.0, ex]))
            if np.dot(np.cross(np.array(p1) - np.array(p0), np.array(p2_) - np.array(p0)), nv) < 0:
                nv = -nv
            vs.append(np.array([p0, p1, p2_, p3]))
            ns.append(np.tile(nv, (4, 1)))
            ms.append(np.full(4, min(1.0, mix + 0.15)))
            fs.append(np.array([[b, b + 1, b + 2], [b, b + 2, b + 3]], dtype=np.int32))
            b += 4
        # Bottom face (-Y)
        bot_v = np.stack([pts[:, 0], np.full(n_pts, y0), pts[:, 1]], axis=1)
        vs.append(bot_v)
        ns.append(np.tile([0.0, -1.0, 0.0], (n_pts, 1)))
        ms.append(np.full(n_pts, min(1.0, mix + 0.3)))
        fs.append(np.array([(a, c_, b_) for a, b_, c_ in tris], dtype=np.int32) + b)
    return Part(slot, np.vstack(vs), np.vstack(fs).astype(np.int32), unit(np.vstack(ns)), np.concatenate(ms))


def corrugated_panel(
    slot: str,
    width: float,
    height: float,
    depth: float = 0.022,
    ribs: int = 12,
    c: Sequence[float] = (0.0, 0.0, 0.0),
    mix: float = 0.0,
) -> Part:
    """Vertical or horizontal corrugated tin/shutter sheet facing +Z, centered at c."""
    nx = ribs * 4 + 1
    xs = np.linspace(-width / 2, width / 2, nx)
    zs = np.sin(np.linspace(0, ribs * math.tau, nx)) * (depth / 2)
    y0, y1 = -height / 2, height / 2
    v_bot = np.stack([xs, np.full(nx, y0), zs], axis=1)
    v_top = np.stack([xs, np.full(nx, y1), zs], axis=1)
    v = np.vstack([v_bot, v_top]) + np.asarray(c, dtype=np.float64)
    j = np.arange(nx - 1)
    f = np.vstack([np.stack([j, j + 1, nx + j + 1], axis=1), np.stack([j, nx + j + 1, nx + j], axis=1)]).astype(np.int32)
    n = compute_normals(v, f, weld=True)
    m = np.full(len(v), float(mix)) + 0.25 * (0.5 - zs / max(depth, 1e-6)).repeat(2)[: len(v)]
    # Better per-vertex wave shading
    m_wave = np.clip(mix + 0.35 * (0.5 - np.concatenate([zs, zs]) / max(depth, 1e-6)), 0.0, 1.0)
    return Part(slot, v, f, n, m_wave)


def rolling_shutter(
    slot: str,
    width: float,
    height: float,
    depth: float = 0.018,
    slats: int = 12,
    c: Sequence[float] = (0.0, 0.0, 0.0),
    mix: float = 0.0,
) -> Part:
    """Horizontal-slatted Taiwanese steel rolling shutter facing +Z."""
    ny = slats * 3 + 1
    ys = np.linspace(-height / 2, height / 2, ny)
    zs = np.sin(np.linspace(0, slats * math.tau, ny)) * (depth / 2)
    x0, x1 = -width / 2, width / 2
    v_l = np.stack([np.full(ny, x0), ys, zs], axis=1)
    v_r = np.stack([np.full(ny, x1), ys, zs], axis=1)
    v = np.vstack([v_l, v_r]) + np.asarray(c, dtype=np.float64)
    j = np.arange(ny - 1)
    f = np.vstack([np.stack([j, ny + j, ny + j + 1], axis=1), np.stack([j, ny + j + 1, j + 1], axis=1)]).astype(np.int32)
    n = compute_normals(v, f, weld=True)
    m_wave = np.clip(mix + 0.4 * (0.5 - np.concatenate([zs, zs]) / max(depth, 1e-6)), 0.0, 1.0)
    return Part(slot, v, f, n, m_wave)


def grid_mesh(slot: str, P: np.ndarray, wrap_u: bool = False, wrap_v: bool = False, mix: float | np.ndarray = 0.0, flip: bool = False) -> Part:
    """P shape (U, V, 3) parametric surface patch."""
    U, V, _ = P.shape
    v = P.reshape(-1, 3)
    uu = np.arange(U if wrap_u else U - 1)
    vv = np.arange(V if wrap_v else V - 1)
    iu, iv = np.meshgrid(uu, vv, indexing="ij")
    iu1 = (iu + 1) % U
    iv1 = (iv + 1) % V
    a = iu * V + iv
    b = iu1 * V + iv
    c_ = iu1 * V + iv1
    d = iu * V + iv1
    f = np.vstack([np.stack([a, b, c_], axis=-1).reshape(-1, 3), np.stack([a, c_, d], axis=-1).reshape(-1, 3)]).astype(np.int32)
    if flip:
        f = f[:, [0, 2, 1]]
    n = compute_normals(v, f, weld=True)
    m = np.full(len(v), float(mix)) if np.ndim(mix) == 0 else np.asarray(mix, dtype=np.float64).reshape(-1)
    return Part(slot, v, f, n, m)


# ─────────────────────── AO BAKING ───────────────────────


def bake_ao_fast(parts: Sequence[Part], floor_y: float = 0.0, floor_dist: float = 0.35, wall_boxes: Sequence[tuple[np.ndarray, np.ndarray]] | None = None, strength: float = 0.36, inner_darken: float = 0.0) -> list[Part]:
    """Fast deterministic contact/crevice AO without bpy.

    Darkens vertices gently near floor_y (grounded contact shadow), under overhangs (normal.y < 0),
    and near wall_boxes / neighbor geometry centroids. Gives that warm vinyl-toy studio depth!
    """
    ps = flatten(parts)
    if not ps:
        return []
    wb = [(np.asarray(lo, dtype=np.float64), np.asarray(hi, dtype=np.float64)) for lo, hi in (wall_boxes or [])]
    for p in ps:
        ao = np.ones(len(p.v), dtype=np.float64)
        # Ground contact AO
        dy = np.maximum(p.v[:, 1] - floor_y, 0.0)
        ground_ao = 1.0 - strength * 0.72 * np.exp(-dy / max(floor_dist, 0.05)) * np.clip(0.55 - 0.45 * p.n[:, 1], 0.25, 1.0)
        ao *= ground_ao
        # Down-facing underside gentle occlusion
        ao *= 1.0 - strength * 0.38 * np.clip(-p.n[:, 1], 0.0, 1.0)
        # Proximity to wall boxes (soft corner/wall-base AO)
        if wb:
            for lo, hi in wb:
                cl = np.clip(p.v, lo, hi)
                dist = np.linalg.norm(p.v - cl, axis=1)
                # Ignore vertices on the very interior/same box surface facing away
                hit = (dist > 0.002) & (dist < 0.28)
                if hit.any():
                    ao[hit] *= 1.0 - strength * 0.48 * np.exp(-dist[hit] / 0.11)
        if inner_darken > 0:
            # Bowl/cup interior depth cue
            rad = np.hypot(p.v[:, 0], p.v[:, 2])
            ao *= 1.0 - inner_darken * smoothstep(0.18, 0.02, p.v[:, 1] - floor_y) * smoothstep(0.18, 0.0, rad)
        p.ao = np.clip(ao, 0.46, 1.0)
    return ps


# ─────────────────────── MERGING & GLB WRITER ───────────────────────


def merge_by_slot(parts: Sequence[Part]) -> tuple[np.ndarray, np.ndarray, np.ndarray, list[tuple[str, int, int]]]:
    """Concatenate parts into single vertex/index buffers, recording slot names per vertex."""
    ps = [p for p in flatten(parts) if len(p.f) > 0 and len(p.v) > 0]
    if not ps:
        return np.zeros((0, 3)), np.zeros((0, 3)), np.zeros((0, 3), dtype=np.int32), []
    vs, ns, fs, aos, mixs, slots_v = [], [], [], [], [], []
    base = 0
    for p in ps:
        vs.append(p.v)
        ns.append(p.n)
        fs.append(p.f + base)
        aos.append(p.ao)
        mixs.append(p.mix)
        slots_v.extend([p.slot] * len(p.v))
        base += len(p.v)
    return np.vstack(vs), unit(np.vstack(ns)), np.vstack(fs).astype(np.int32), np.concatenate(aos), np.concatenate(mixs), slots_v


def write_bundle(
    glb_path: str | Path,
    json_path: str | Path,
    nodes_dict: dict[str, list[Part]],
    book: dict,
    extras_fn: Callable[[str], dict] | None = None,
    meta_extra: dict | None = None,
) -> dict:
    """Write standard uncompressed glTF 2.0 binary (.glb) + companion .json.

    Each entry in nodes_dict becomes:
      parent node (name=k, extras={name: k, ...}) -> child mesh node (mesh=mesh_idx).
    This structure matches src/client/play/scene/assets.ts partsOf() natively!
    """
    slots: list[str] = list(book["slots"])
    assert len(slots) <= 64, f"Too many palette slots ({len(slots)} > 64)"
    slot_idx = {s: i for i, s in enumerate(slots)}

    buf = bytearray()
    views: list[dict] = []
    acc: list[dict] = []
    meshes: list[dict] = []
    gltf_nodes: list[dict] = []
    root_indices: list[int] = []
    items_meta: dict[str, dict] = {}

    def add_arr(a: np.ndarray, target: int, ctype: int, typ: str, mm: bool = False, norm: bool = False) -> int:
        while len(buf) % 4:
            buf.append(0)
        raw = a.tobytes()
        views.append({"buffer": 0, "byteOffset": len(buf), "byteLength": len(raw), "target": target})
        buf.extend(raw)
        d: dict = {
            "bufferView": len(views) - 1,
            "componentType": ctype,
            "count": int(len(a)) if typ != "SCALAR" else int(a.size),
            "type": typ,
        }
        if mm:
            d["min"] = [float(x) for x in a.min(axis=0)]
            d["max"] = [float(x) for x in a.max(axis=0)]
        if norm:
            d["normalized"] = True
        acc.append(d)
        return len(acc) - 1

    for name, raw_parts in nodes_dict.items():
        ps = [p for p in flatten(raw_parts) if len(p.f) > 0]
        if not ps:
            continue
        vs, ns, fs, aos, mixs, slots_v = merge_by_slot(ps)
        # Validate palette slots
        missing = set(slots_v) - set(slot_idx)
        assert not missing, f"Node {name} references unknown palette slots: {missing}"
        s_ids = np.array([slot_idx[s] for s in slots_v], dtype=np.float64)
        col = np.stack([aos, s_ids / 63.0, mixs, np.ones_like(aos)], axis=1)
        col_u8 = np.round(np.clip(col, 0.0, 1.0) * 255.0).astype(np.uint8)

        pos_f32 = vs.astype(np.float32)
        nrm_f32 = ns.astype(np.float32)
        idx_u32 = fs.astype(np.uint32).ravel()

        p_acc = add_arr(pos_f32, 34962, 5126, "VEC3", mm=True)
        n_acc = add_arr(nrm_f32, 34962, 5126, "VEC3")
        c_acc = add_arr(col_u8, 34962, 5121, "VEC4", norm=True)
        i_acc = add_arr(idx_u32, 34963, 5125, "SCALAR")

        mesh_i = len(meshes)
        meshes.append(
            {
                "name": name,
                "primitives": [{"attributes": {"POSITION": p_acc, "NORMAL": n_acc, "COLOR_0": c_acc}, "indices": i_acc}],
            }
        )
        child_i = len(gltf_nodes)
        gltf_nodes.append({"name": f"{name}_mesh", "mesh": mesh_i})
        parent_i = len(gltf_nodes)
        extras = extras_fn(name) if extras_fn else {"name": name, "item": name}
        gltf_nodes.append({"name": name, "children": [child_i], "extras": extras})
        root_indices.append(parent_i)

        lo, hi = pos_f32.min(axis=0), pos_f32.max(axis=0)
        sz = hi - lo
        items_meta[name] = {
            "tris": int(len(fs)),
            "size": [round(float(sz[0]), 4), round(float(sz[2]), 4), round(float(sz[1]), 4)],  # [w, d, h] matching foods.json
            "bboxYUp": {
                "min": [round(float(x), 4) for x in lo],
                "max": [round(float(x), 4) for x in hi],
                "size": [round(float(x), 4) for x in sz],
            },
            "floor": round(float(lo[1]), 4),
        }

    g = {
        "asset": {"version": "2.0", "generator": "messy-pot art/redesign/geo.py"},
        "scene": 0,
        "scenes": [{"nodes": root_indices}],
        "nodes": gltf_nodes,
        "meshes": meshes,
        "accessors": acc,
        "bufferViews": views,
        "buffers": [{"byteLength": len(buf)}],
    }
    js = json.dumps(g, separators=(",", ":")).encode("utf-8")
    js += b" " * (-len(js) % 4)
    buf.extend(b"\0" * (-len(buf) % 4))

    glb_p = Path(glb_path)
    glb_p.parent.mkdir(parents=True, exist_ok=True)
    with glb_p.open("wb") as fh:
        fh.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(buf)))
        fh.write(struct.pack("<II", len(js), 0x4E4F534A) + js)
        fh.write(struct.pack("<II", len(buf), 0x004E4942) + bytes(buf))

    out_json = dict(book)
    out_json["items"] = items_meta
    if meta_extra:
        out_json.update(meta_extra)
    jp = Path(json_path)
    jp.parent.mkdir(parents=True, exist_ok=True)
    jp.write_text(json.dumps(out_json, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"bytes": glb_p.stat().st_size, "nodes": len(root_indices), "items": items_meta}
