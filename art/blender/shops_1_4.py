"""1-4 (後巷廚房 / Back-Alley Kitchen): bespoke corrugated-tin back-alley extension (後巷鐵皮加蓋).
Completely redesigned with ZERO shared shell/cabinet/floor helpers from 1-1/1-2/1-3:
  - Huge riveted galvanized-steel exhaust duct (大排風管) starting ABOVE left stove row (0,2..5),
    running forward along the inner left wall, curving via a ribbed multi-segment elbow & iron
    clamping hoops (彎頭與鐵箍) straight OUT through the front-left tin wall into the narrow alley!
  - BOTH left & right inner walls (and recessed back-left wall) built from REAL 3D vertical
    corrugated sheet-metal ribs (波浪鐵皮) patched in mixed cool/weathered tin panel tones with
    visible rivets & rust-brown lower patches — NO dark black left wall!
  - Direct floor contrast (NO divider strip, NO framing border!):
      * Kitchen (x=0..5.5): wet glossy dark-grey cement floor (濕亮的深灰水泥地) + wet sheen
      * Dining (x=5.5..13): vintage retro diamond-patterned linoleum/vinyl tiles (舊的拼花塑膠地磚)
  - Warm glowing orange string lights (橘色燈串) draped across from LEFT corrugated wall to RIGHT
    corrugated wall (clearly visible inside 667x325!) casting subtle warm amber warmth on the floor
    so the cool tin extension feels alive and cozy rather than flat grey!
  - Narrow back-alley exterior (窄後巷): neighbor concrete rear walls, iron window grilles (鐵窗),
    AC units + wrapped refrigerant pipe conduits (冷氣管線), clotheslines with laundry (曬衣繩),
    glossy alley puddles (地上積水), and tall stacks of ventilated plastic baskets (疊高的塑膠籃).
  - ZERO reuse of drink_crates / stool_stack from 1-2!

Single-screen standalone shop (13x8), FINE version only (no lite version yet).
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import shop_parts_5 as S
import shopkit as K
from chef_common import Part, bake_ao, write_glb
from dining import LIGHT, P_, Q, T, cap, disc, move, post, rect, skin, slab, solid
from sdf import V, smoothstep, unit
from shop_base import HIGH, Shop
from shopkit import TOP
import shops as SH

VENUE = 'alley-diner'

# Verbatim copy of origin/mac/browser-test:docs/levels/data/1-4.json grid (never alter!)
MAP_14 = [
    '#1C2C##E#####',
    '3.....,,,,,,#',
    'S....=,,hth,#',
    'S....=,,,,,,#',
    'S....=hth,t,#',
    'K....=,,,,h,#',
    'T.....,,,,,,W',
    '#4=D=##D=####',
]

# Cool patched corrugated tin + wet dark cement + retro vinyl tiles + warm orange string lights!
PAL_14 = dict(
    wall='#9ca7b0',         # weathered cool concrete block neighbor wall
    wallDeep='#737e87',
    wain='#4e687e',         # cool grey-blue corrugated tin sheet (灰藍鐵皮)
    wainB='#728799',        # faded lighter slate-blue patch tin sheet
    wainDeep='#344757',
    trim='#dce3e7',         # pale cream-white vinyl tile / AC pipe wrap / galvanized flash
    trimDeep='#a8b3bb',
    reveal='#c2cbd1',
    cap='#405466',          # dark slate steel roof eaves & framing
    capDeep='#283540',
    tile='#d6cfb8',         # vintage warm-cream retro vinyl floor tile base (舊拼花塑膠地磚)
    tileB='#64888e',        # vintage muted-teal retro vinyl diamond tile accent
    grout='#8d8b7d',
    brick='#868f96',        # narrow back-alley neighbor rear concrete wall
    brickB='#707980',
    brickDeep='#50585e',
    mortar='#a8b0b6',
    kick='#2e3840',
    cab='#4b6376',          # cool steel-blue kitchen cabinets
    cabDeep='#324351',
    cabDoor='#5e798e',
    top='#aeb8c0',          # brushed stainless steel kitchen countertops (rich contrast under white plates!)
    topDeep='#7c8892',
    knob='#e2a24a',         # warm brass pulls & orange-tinted hardware
    wood='#7d8890',         # weathered cool grey structural frame
    woodDark='#434d55',     # dark steel plinths & door frames
    woodPale='#b9c3ca',     # galvanized shelf plate & laundry whites
    cloth='#c8d0d6',        # folded cotton kitchen towels
    rope='#8d9aa2',
    metal='#bec9d0',        # bright galvanized sheet-metal exhaust duct (大排風管)
    metalDark='#68757f',    # ribbed duct hoops, elbow flanges, tracks
    iron='#343c44',         # iron grilles, clamping hoops, cable hangers
    lamp='#eb7e2e',         # warm vibrant orange string light cap (橘色燈串!)
    lampDeep='#ae5118',
    bulb='#ffdf94',         # glowing warm amber filament bulb
    pave='#4f565d',         # wet glossy dark-grey kitchen cement floor (濕亮深灰水泥地)
    paveB='#3d444b',        # darker wet puddle zone drift
    paveDeep='#2c3136',     # wet hairline cement crack / deep dampness
    road='#747c83',         # narrow back-alley wet asphalt/concrete exterior
    roadDeep='#4f565d',     # damp curb shadows
    line='#c0c8ce',         # pale AC conduit wrap highlights / curb line
    pot='#9a5534',          # subtle weathered rust patch on tin sheets (鐵鏽!)
    potDeep='#6c3920',
    red='#cf5a3c',          # red plastic basket accent / laundry shirt
    gold='#e8a950',         # warm vintage amber vinyl diamond accent & light warmth
    crisp='#c78344',        # warm amber floor light tint
    foam='#eff3f5',
    slate='#3c454e',
    water='#5288a4',        # alley puddles & cool teal plastic baskets
    waterDeep='#31586d',
    leaf='#5f8862',         # single back-alley potted plant
    leafDark='#3d5c40',
    leafB='#7fa480',
    petalA='#dda072',       # warm amber-shifted retro vinyl tile beneath string lights!
    petalB='#e8dec4',       # warm cream vinyl tile beneath string lights!
    petalC='#c76b4c',       # terracotta-rust accent tile diamond / rust tint
    grass='#7c6248',        # soft warm-amber light pool center on dark wet cement (feathered to grassDeep!)
    grassDeep='#4f565d',    # exact match to cool wet cement base `pave` for zero hard edges!
    chalk='#eef2f4',
    ember='#f08030',        # glowing warm orange light bulb ring
    glass='#b7d4e2',        # meter pane
    glassDeep='#8aaec0',
    shine='#fff3d1',        # warm ceiling lamp highlight
)

HALL_14 = dict(
    tileA='#b8c1c8', tileB='#a7b2ba', grout='#8c98a1',
    door='#4c6475', doorDark='#324452',
    cushion='#d67b38', cushionDeep='#9c5321',
    check='#528099', checkDark='#34586c',
    wood='#7d8891', woodDark='#4c565e', woodPale='#c4ccd2',
    sill='#58646e', sillDeep='#3a434a',
    mat='#4d6475',
)


# ------------------------------------------------------------------ bespoke geometry primitives for 1-4
def bx4(slot, sx, sy, sz, cx=0.0, cy=0.0, cz=0.0, mix=0.06, bottom=True):
    x0, x1 = cx - sx / 2, cx + sx / 2
    y0, y1 = cy - sy / 2, cy + sy / 2
    z0, z1 = cz - sz / 2, cz + sz / 2
    out = [
        S.quad(slot, [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1), mix * 0.5),
        S.quad(slot, [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0), mix),
        S.quad(slot, [(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)], (0, 1, 0), mix * 1.4),
        S.quad(slot, [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0), mix * 1.2),
        S.quad(slot, [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], (-1, 0, 0), mix * 1.2),
    ]
    if bottom:
        out.append(S.quad(slot, [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)], (0, 0, -1), mix * 1.8))
    return out


def pipe_sweep(slot, pts, radii, sides=20, mix=0.05):
    P = np.asarray(pts, float)
    R = np.asarray([radii] * len(P), float) if np.isscalar(radii) else np.asarray(radii, float)
    m = len(P)
    ang = np.linspace(0.0, math.tau, sides, endpoint=False)
    ca, sa = np.cos(ang), np.sin(ang)
    rings, norms, prev_n = [], [], None
    for i in range(m):
        t = unit((P[1] - P[0])[None])[0] if i == 0 else (unit((P[-1] - P[-2])[None])[0] if i == m - 1 else unit((P[i + 1] - P[i - 1])[None])[0])
        if prev_n is None:
            ref = V(0, 0, 1) if abs(t[2]) < 0.85 else V(0, 1, 0)
            n = unit(np.cross(ref, t)[None])[0]
        else:
            n = prev_n - t * float(prev_n @ t)
            n = unit(n[None])[0] if np.linalg.norm(n) > 1e-4 else unit(np.cross(V(0, 0, 1) if abs(t[2]) < 0.85 else V(0, 1, 0), t)[None])[0]
        b = unit(np.cross(t, n)[None])[0]
        prev_n = n
        rn = ca[:, None] * n[None] + sa[:, None] * b[None]
        rings.append(P[i][None] + rn * R[i])
        norms.append(rn)
    out = [skin(slot, rings, norms, mix=mix, loop=True)]
    out.append(P_(slot, rings[0], [(0, i + 1, i) for i in range(1, sides - 1)], np.tile(-unit((P[1] - P[0])[None])[0], (sides, 1)), mix + 0.08))
    out.append(P_(slot, rings[-1], [(0, i, i + 1) for i in range(1, sides - 1)], np.tile(unit((P[-1] - P[-2])[None])[0], (sides, 1)), mix))
    return out


def rivet_dot(slot, cx, cy, cz, r=0.011, normal=(0, -1, 0)):
    nx, ny, nz = normal
    return post(slot, (cx, cy, cz), (cx + nx * r * 0.9, cy + ny * r * 0.9, cz + nz * r * 0.9), r, r * 0.6, 8, k=2, mix=0.14)


def puddle_patch(cx, cy, rx, ry, seed=1, z=0.0012):
    """subtle dark glossy wet puddle reflecting faint cool sky sheen (地上積水 — natural, NOT bright blue stickers!)"""
    rng = np.random.default_rng(seed)
    n = 20
    angs = np.linspace(0, math.tau, n, endpoint=False)
    radii = 0.84 + 0.20 * np.sin(angs * 3 + seed) + 0.12 * np.cos(angs * 5 - seed * 0.7) + rng.uniform(-0.04, 0.04, n)
    outer = [(cx + math.cos(a) * rx * rr, cy + math.sin(a) * ry * rr, z) for a, rr in zip(angs, radii)]
    inner = [(cx + math.cos(a) * rx * rr * 0.76, cy + math.sin(a) * ry * rr * 0.76, z + 0.0005) for a, rr in zip(angs, radii)]
    # Glossy dark damp rim blending smoothly into reflective cool slate-metal inner mirror
    out = [P_('paveDeep', outer, [(0, i, i + 1) for i in range(1, n - 1)], np.tile(V(0, 0, 1), (n, 1)), 0.22)]
    out.append(P_('metalDark', inner, [(0, i, i + 1) for i in range(1, n - 1)], np.tile(V(0, 0, 1), (n, 1)), 0.42))
    # Subtle soft sky-glint highlight crescent
    gl = [(cx - rx * 0.36, cy + ry * 0.14, z + 0.0010), (cx + rx * 0.08, cy + ry * 0.22, z + 0.0010),
          (cx + rx * 0.16, cy + ry * 0.11, z + 0.0010), (cx - rx * 0.28, cy + ry * 0.03, z + 0.0010)]
    out.append(S.quad('reveal', gl, (0, 0, 1), 0.34))
    return out


def warm_floor_glow_pool(cx, cy, rx, ry, z=0.0018):
    """ultra-soft feathered radial warm-amber light pool on dark wet cement (mix=0 center -> mix=1 exact pave base!)"""
    n_ang, n_rad = 24, 5
    verts, norms, mixes, faces = [(cx, cy, z)], [(0, 0, 1)], [0.12], []
    for ri in range(1, n_rad + 1):
        t = ri / n_rad
        # Smooth cubic fade to exact background `pave` color at t=1.0 -> ZERO hard edge!
        m = float(np.clip(0.12 + 0.88 * (t * t * (3.0 - 2.0 * t)), 0.0, 1.0))
        for ai in range(n_ang):
            a = ai * math.tau / n_ang
            verts.append((cx + math.cos(a) * rx * t, cy + math.sin(a) * ry * t, z))
            norms.append((0, 0, 1))
            mixes.append(m)
    for ai in range(n_ang):
        aj = (ai + 1) % n_ang
        faces.append((0, 1 + ai, 1 + aj))
    for ri in range(1, n_rad):
        b0 = 1 + (ri - 1) * n_ang
        b1 = 1 + ri * n_ang
        for ai in range(n_ang):
            aj = (ai + 1) % n_ang
            faces.append((b0 + ai, b1 + ai, b1 + aj))
            faces.append((b0 + ai, b1 + aj, b0 + aj))
    return [P_('grass', np.array(verts), np.array(faces), np.array(norms), np.array(mixes))]


# ------------------------------------------------------------------ floors: wet glossy cement (kitchen) | retro vinyl tiles (dining) | wet back-alley puddles (outside)
def alley_exterior_and_puddles(s):
    """narrow wet back-alley concrete/asphalt floor outside with glossy dark puddles (地上積水)"""
    s.out.append(S.quad('road', [(*s.xy(-6.5, -4.5), -0.012), (*s.xy(19.5, -4.5), -0.012),
                                 (*s.xy(19.5, 12.5), -0.012), (*s.xy(-6.5, 12.5), -0.012)], (0, 0, 1), 0.18))
    # Subtle weathered concrete slab tonal shifts along left & right narrow alleys (NO framing borders!)
    rng = np.random.default_rng(1404)
    for row_z in np.arange(-2.5, 11.5, 1.35):
        for col_x in np.arange(-4.5, 17.5, 1.50):
            if 0.4 < col_x < 12.5 and 0.4 < row_z < 7.6:
                continue
            xa, ya = s.xy(col_x, row_z + 1.33)
            xb, yb = s.xy(col_x + 1.48, row_z)
            tone = float(rng.uniform(0.05, 0.34))
            s.out.append(S.quad('roadDeep' if rng.random() < 0.36 else 'road',
                                [(xa, ya, -0.009), (xb, ya, -0.009), (xb, yb, -0.009), (xa, yb, -0.009)], (0, 0, 1), tone))
    # Glossy puddles right in the narrow left alley, recessed notch, right alley & front margin!
    for px, pz, rx, ry, sd in (
        (-1.18, 3.35, 0.56, 0.38, 11),
        (-0.92, 6.20, 0.42, 0.28, 12),
        (0.42, 0.46, 0.28, 0.22, 13),
        (13.92, 3.85, 0.48, 0.36, 14),
        (13.85, 6.55, 0.38, 0.25, 15),
        (6.40, 8.55, 0.62, 0.26, 16),
    ):
        wx, wy = s.xy(px, pz)
        s.out += puddle_patch(wx, wy, rx, ry, seed=sd, z=-0.005)


def kitchen_wet_cement_floor(s):
    """kitchen (x=0..5.5, z=0..8, notch clipped): wet glossy dark-grey troweled cement (濕亮深灰水泥地)
    with soft warm amber glow zones beneath the overhead orange string lights!"""
    nx, ny = 20, 26
    xs = np.linspace(0.0, 5.5, nx + 1)
    zs = np.linspace(0.0, 8.0, ny + 1)
    # Recessed back-left notch (0..0.92, 0..0.92) kept strictly exterior
    verts, norms, mixes = [], [], []
    idx = {}
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, z = float(xs[i]), float(zs[j])
            wx, wy = s.xy(x, z)
            # Dark sheen ripples + subtle brighter wet gloss toward center aisle
            m = 0.24 + 0.14 * math.sin(x * 1.15 + z * 0.85) + 0.10 * math.cos(x * 2.1 - z * 1.7)
            for cx_p, cz_p, rr_p in ((2.4, 2.8, 1.3), (3.1, 5.6, 1.4)):
                dd = ((x - cx_p) / rr_p) ** 2 + ((z - cz_p) / rr_p) ** 2
                m += 0.24 * math.exp(-dd * 1.9)
            idx[(i, j)] = len(verts)
            verts.append((wx, wy, 0.0))
            norms.append((0, 0, 1))
            mixes.append(float(np.clip(m, 0.0, 0.72)))
    faces = []
    for j in range(ny):
        for i in range(nx):
            mx = (xs[i] + xs[i + 1]) * 0.5
            mz = (zs[j] + zs[j + 1]) * 0.5
            if mx < 0.90 and mz < 0.90:
                continue
            a = idx[(i, j)]; b = idx[(i + 1, j)]; c = idx[(i + 1, j + 1)]; d = idx[(i, j + 1)]
            faces.append((a, d, b))
            faces.append((b, d, c))
    s.solid.append(P_('pave', np.array(verts), np.array(faces), np.array(norms), np.array(mixes)))
    # Subtle glossy wet sheen pools inside kitchen walkway (dark slate mirror, never bright stickers!)
    for wx_g, wz_g, rx_g, ry_g, sd_g in ((2.25, 2.95, 0.44, 0.32, 21), (3.45, 5.25, 0.40, 0.28, 22)):
        gx, gy = s.xy(wx_g, wz_g)
        s.solid += puddle_patch(gx, gy, rx_g * 0.72, ry_g * 0.72, seed=sd_g, z=0.0013)
    # Ultra-soft feathered warm-amber glow pools directly under the 2 overhead orange string lights (1.32 & 4.10)!
    for lx_w, lz_w, rx_w, ry_w in ((2.95, 1.55, 0.96, 0.46), (2.95, 4.12, 1.04, 0.50)):
        cx_w, cy_w = s.xy(lx_w, lz_w)
        s.solid += warm_floor_glow_pool(cx_w, cy_w, rx_w, ry_w, z=0.0018)
    # One organic curved hairline wet cement fissure
    pts_c = [s.xy(1.6 + 0.14 * k, 3.8 + 0.12 * k + 0.06 * math.sin(k * 0.9)) for k in range(8)]
    s.solid.append(S.line('paveDeep', pts_c, 0.007, 0.0010, 0.25))


def dining_retro_vinyl_floor(s):
    """dining (x=5.5..13.0, z=0..8.0): vintage patterned linoleum/vinyl square tiles (舊的拼花塑膠地磚)
    directly abutting the wet kitchen cement at x=5.5 — ZERO divider line, ZERO border frame!
    Tiles beneath the orange string lights subtly shift warmer cream/amber to sell the warm glow!"""
    xa0, ya0 = s.xy(5.5, 8.0)
    xa1, ya1 = s.xy(13.0, 0.0)
    s.solid.append(S.quad('grout', [(xa0, ya0, -0.001), (xa1, ya0, -0.001), (xa1, ya1, -0.001), (xa0, ya1, -0.001)], (0, 0, 1), 0.18))
    sz = 0.375   # 2x2 retro tiles per grid cell
    nx = int(round((xa1 - xa0) / sz))
    ny = int(round((ya1 - ya0) / sz))
    cw, ch = (xa1 - xa0) / nx, (ya1 - ya0) / ny
    gap = 0.006
    for r in range(ny):
        for c in range(nx):
            mx = xa0 + (c + 0.5) * cw
            my = ya0 + (r + 0.5) * ch
            gx, gz = mx / T + 6.5, 4.0 - my / T
            # Subtle warm orange light spill right beneath the 2 overhead string-light rows (1.32 & 4.10)!
            warm = (abs(gz - 1.48) < 0.72) or (abs(gz - 4.12) < 0.74)
            base_sl = ('petalB' if warm else 'tile') if (r + c) % 2 == 0 else ('petalA' if warm else 'trimDeep')
            hw, hh = cw * 0.5 - gap * 0.5, ch * 0.5 - gap * 0.5
            tone = 0.04 + 0.06 * ((r * 3 + c * 5) % 3)
            s.solid.append(S.quad(base_sl, [(mx - hw, my - hh, 0.0), (mx + hw, my - hh, 0.0), (mx + hw, my + hh, 0.0), (mx - hw, my + hh, 0.0)], (0, 0, 1), tone))
            # Crisp retro geometric diamond inlay inside every vinyl tile!
            q = hw * 0.62
            d_sl = ('gold' if warm else 'tileB') if (r + c) % 2 == 0 else ('petalC' if warm else 'gold')
            s.solid.append(S.quad(d_sl, [(mx, my - q, 0.0008), (mx + q, my, 0.0008), (mx, my + q, 0.0008), (mx - q, my, 0.0008)], (0, 0, 1), 0.05))
            k = hw * 0.22
            s.solid.append(S.quad('trim' if (r + c) % 2 == 0 else 'wain',
                                  [(mx - k, my - k, 0.0014), (mx + k, my - k, 0.0014), (mx + k, my + k, 0.0014), (mx - k, my + k, 0.0014)], (0, 0, 1), 0.04))


# ------------------------------------------------------------------ patched corrugated sheet-metal walls (波浪鐵皮)
def corrugated_run_y(y0, y1, x_face, z0, z1_fn, normal_x=1.0, seed=1, pitch=0.14):
    """REAL 3D vertical corrugated tin panels along Y (left wall: normal_x=+1, right wall: normal_x=-1),
    patched in mixed cool/weathered tin panel colors with horizontal steel purlins, rivets & rust patches!"""
    rng = np.random.default_rng(seed)
    out = []
    if y1 < y0:
        y0, y1 = y1, y0
    L = y1 - y0
    # Split into 3-4 mismatched patched corrugated sheets so it unmistakably screams 鐵皮加蓋!
    n_panels = max(int(round(L / 1.45)), 2)
    ys_p = np.linspace(y0, y1, n_panels + 1)
    palette_cycle = [('wain', 'wainB'), ('metal', 'reveal'), ('wainB', 'metal'), ('wain', 'wainDeep')]
    for p_i in range(n_panels):
        pa, pb = float(ys_p[p_i]), float(ys_p[p_i + 1])
        sl_a, sl_b = palette_cycle[(p_i + seed) % len(palette_cycle)]
        n_ribs = max(int(round((pb - pa) / pitch)), 3)
        ys = np.linspace(pa, pb, 2 * n_ribs + 1)
        for i in range(2 * n_ribs):
            ya, yb = float(ys[i]), float(ys[i + 1])
            xa = x_face + (0.026 if (i % 2 == 0) else 0.004) * normal_x
            xb = x_face + (0.004 if (i % 2 == 0) else 0.026) * normal_x
            za = float(z1_fn(ya))
            zb = float(z1_fn(yb))
            sl = sl_a if (i % 2 == 0) else sl_b
            # Occasional subtle weathered rust sheet strip near the bottom seam!
            if rng.random() < 0.16 and i % 2 == 0:
                out.append(S.quad('pot', [(xa, ya, z0), (xb, yb, z0), (xb, yb, z0 + 0.18), (xa, ya, z0 + 0.18)], (normal_x, 0, 0), 0.18 + float(rng.uniform(0.0, 0.14))))
            n_rib = tuple(unit(V(normal_x, -0.38 if (i % 2 == 0) else 0.38, 0.0)[None])[0])
            pts = [(xa, ya, z0), (xb, yb, z0), (xb, yb, zb), (xa, ya, za)]
            if normal_x < 0:
                pts = pts[::-1]
            out.append(S.quad(sl, pts, n_rib, 0.04 + 0.12 * (i % 2)))
        # Visible steel vertical overlap seam strip & rivet column between patched tin sheets!
        if p_i > 0:
            z_sm = float(z1_fn(pa))
            out += bx4('iron', 0.032, 0.034, z_sm - z0, x_face + 0.020 * normal_x, pa, (z0 + z_sm) * 0.5, mix=0.18)
            for rz_r in np.linspace(z0 + 0.14, z_sm - 0.12, 4):
                out.append(rivet_dot('metal', x_face + 0.036 * normal_x, pa, float(rz_r), r=0.011, normal=(normal_x, 0, 0)))
    # Horizontal steel angle purlins running along entire corrugated wall (lower rust guard + mid + top flashing!)
    for z_frac, sl_b in ((0.03, 'potDeep'), (0.58, 'metalDark')):
        ya_m, yb_m = y0, y1
        z_a, z_b = float(z1_fn(ya_m)) * z_frac + 0.03, float(z1_fn(yb_m)) * z_frac + 0.03
        out.append(post(sl_b, (x_face + 0.030 * normal_x, ya_m, z_a), (x_face + 0.030 * normal_x, yb_m, z_b), 0.020, 0.020, 8, k=2, mix=0.16))
        for ry_b in np.linspace(ya_m + 0.25, yb_m - 0.25, max(int(L / 0.65), 2)):
            zb_r = float(z1_fn(ry_b)) * z_frac + 0.03
            out.append(rivet_dot('iron', x_face + 0.042 * normal_x, float(ry_b), zb_r, r=0.010, normal=(normal_x, 0, 0)))
    # Backing core thickness behind ribs (cool mid-slate, NEVER pitch black!)
    zm_a, zm_b = float(z1_fn(y0)), float(z1_fn(y1))
    # Cap top cleanly so ribs & backing never leave upward holes
    out += bx4('wainDeep', 0.14, L + 0.02, max(zm_a, zm_b), x_face - 0.072 * normal_x, (y0 + y1) * 0.5, max(zm_a, zm_b) * 0.5, mix=0.10)
    if abs(zm_a - zm_b) > 0.04:
        out = out[:-6]
        bx_in, bx_out = x_face - 0.002 * normal_x, x_face - 0.145 * normal_x
        if normal_x > 0:
            out.append(S.quad('wain', [(bx_in, y0, z0), (bx_in, y1, z0), (bx_in, y1, zm_b), (bx_in, y0, zm_a)], (1, 0, 0), 0.12))
            out.append(S.quad('wainB', [(bx_out, y1, z0), (bx_out, y0, z0), (bx_out, y0, zm_a), (bx_out, y1, zm_b)], (-1, 0, 0), 0.14))
            out.append(S.quad('cap', [(bx_out, y0, zm_a), (bx_in + 0.045, y0, zm_a), (bx_in + 0.045, y1, zm_b), (bx_out, y1, zm_b)], (0, 0, 1), 0.10))
            out.append(S.quad('capDeep', [(bx_out, y0, z0), (bx_in, y0, z0), (bx_in, y0, zm_a), (bx_out, y0, zm_a)], (0, -1, 0), 0.18))
            out.append(S.quad('capDeep', [(bx_in, y1, z0), (bx_out, y1, z0), (bx_out, y1, zm_b), (bx_in, y1, zm_b)], (0, 1, 0), 0.18))
        else:
            out.append(S.quad('wain', [(bx_in, y1, z0), (bx_in, y0, z0), (bx_in, y0, zm_a), (bx_in, y1, zm_b)], (-1, 0, 0), 0.12))
            out.append(S.quad('wainB', [(bx_out, y0, z0), (bx_out, y1, z0), (bx_out, y1, zm_b), (bx_out, y0, zm_a)], (1, 0, 0), 0.14))
            out.append(S.quad('cap', [(bx_in - 0.045, y0, zm_a), (bx_out, y0, zm_a), (bx_out, y1, zm_b), (bx_in - 0.045, y1, zm_b)], (0, 0, 1), 0.10))
            out.append(S.quad('capDeep', [(bx_in, y0, z0), (bx_out, y0, z0), (bx_out, y0, zm_a), (bx_in, y0, zm_a)], (0, -1, 0), 0.18))
            out.append(S.quad('capDeep', [(bx_out, y1, z0), (bx_in, y1, z0), (bx_in, y1, zm_b), (bx_out, y1, zm_b)], (0, 1, 0), 0.18))
    return out


def corrugated_run_x(x0, x1, y_face, z0, z1, normal_y=-1.0, seed=5, pitch=0.14):
    """REAL 3D vertical corrugated patched tin panels facing -Y (back kitchen & dining upper walls!)"""
    rng = np.random.default_rng(seed)
    out = []
    L = abs(x1 - x0)
    n_panels = max(int(round(L / 1.55)), 1)
    xs_p = np.linspace(x0, x1, n_panels + 1)
    palette_cycle = [('wain', 'wainB'), ('metal', 'reveal'), ('wainB', 'metal')]
    for p_i in range(n_panels):
        pa, pb = float(xs_p[p_i]), float(xs_p[p_i + 1])
        sl_a, sl_b = palette_cycle[(p_i + seed) % len(palette_cycle)]
        n_ribs = max(int(round((pb - pa) / pitch)), 3)
        xs = np.linspace(pa, pb, 2 * n_ribs + 1)
        for i in range(2 * n_ribs):
            xa, xb = float(xs[i]), float(xs[i + 1])
            ya = y_face + (0.026 if (i % 2 == 0) else 0.004) * normal_y
            yb = y_face + (0.004 if (i % 2 == 0) else 0.026) * normal_y
            sl = sl_a if (i % 2 == 0) else sl_b
            if rng.random() < 0.15 and i % 2 == 0:
                out.append(S.quad('pot', [(xa, ya, z0), (xb, yb, z0), (xb, yb, z0 + 0.22), (xa, ya, z0 + 0.22)], (0, normal_y, 0), 0.16))
            n_rib = tuple(unit(V(-0.38 if (i % 2 == 0) else 0.38, normal_y, 0.0)[None])[0])
            pts = [(xa, ya, z0), (xb, yb, z0), (xb, yb, z1), (xa, ya, z1)]
            if normal_y > 0:
                pts = pts[::-1]
            out.append(S.quad(sl, pts, n_rib, 0.04 + 0.12 * (i % 2)))
        if p_i > 0:
            out += bx4('iron', 0.032, 0.034, z1 - z0, pa, y_face + 0.022 * normal_y, (z0 + z1) * 0.5, mix=0.18)
            for rz_r in np.linspace(z0 + 0.14, z1 - 0.12, 4):
                out.append(rivet_dot('metal', pa, y_face + 0.038 * normal_y, float(rz_r), r=0.011, normal=(0, normal_y, 0)))
    out += bx4('metalDark', L + 0.02, 0.040, 0.036, (x0 + x1) * 0.5, y_face + 0.028 * normal_y, z0 + 0.025, mix=0.16)
    out += bx4('cap', L + 0.04, 0.046, 0.038, (x0 + x1) * 0.5, y_face + 0.028 * normal_y, z1 - 0.018, mix=0.12)
    return out


# ------------------------------------------------------------------ hero prop 1: BIG THICK EXHAUST DUCT starting ABOVE LEFT STOVES (0,2..5) curving OUT front-left!
def left_wall_hero_exhaust_duct(lx, y_start, y_exit, z_h=1.18):
    """chunky riveted galvanized exhaust system starting RIGHT ABOVE left stoves (0,2..5):
    - Compact canopy collector skirt hugging wall (<=0.32m projection so stoves & cooks stay 100% clear!)
    - Thick 24-sided cylindrical main duct (r=0.135m!) running forward along the left corrugated wall
    - Raised iron clamping hoops (鐵箍) with hex bolt ears every 0.65m
    - Ribbed 90-degree curved elbow (彎頭) swinging cleanly LEFT OUT through the front-left tin wall
      into the narrow back alley, terminating in a rain-louvered exhaust cowl!"""
    out = []
    cx_d = lx + 0.20
    r_d = 0.135
    # Low-profile galvanized exhaust collector hood angled above stoves (0,2..5), never obscuring pots!
    out += bx4('metalDark', 0.30, abs(y_start - y_exit) - 0.55, 0.048, lx + 0.15, (y_start + y_exit) * 0.5 + 0.26, z_h - 0.12, mix=0.14)
    out += bx4('metal', 0.26, abs(y_start - y_exit) - 0.62, 0.036, lx + 0.13, (y_start + y_exit) * 0.5 + 0.26, z_h - 0.08, mix=0.06)
    # Main straight thick duct path -> ribbed 90° bend -> exit through left wall into alley!
    y_bend = y_exit + 0.52
    bend_pts = [(cx_d, y_start, z_h), (cx_d, y_bend + 0.38, z_h)]
    bend_r = 0.52
    for a in np.linspace(0.0, math.pi * 0.5, 9):
        bx_p = (cx_d - bend_r) + math.cos(a) * bend_r
        by_p = (y_bend) - math.sin(a) * bend_r
        bend_pts.append((bx_p, by_p, z_h))
    bend_pts.append((lx - 1.05, y_bend - bend_r, z_h))
    out += pipe_sweep('metal', bend_pts, r_d, sides=24, mix=0.06)
    # Ribbed iron clamping hoops (鐵箍) & bolt flanges along straight duct!
    for hy in np.linspace(y_exit + 0.92, y_start - 0.22, 5):
        out += pipe_sweep('iron', [(cx_d, float(hy) - 0.025, z_h), (cx_d, float(hy) + 0.025, z_h)], r_d + 0.020, sides=24, mix=0.18)
        out += bx4('metalDark', 0.055, 0.046, 0.046, cx_d + r_d + 0.028, float(hy), z_h, mix=0.16)
        # Wall hanger bracket strapping duct to corrugated tin wall!
        out += bx4('iron', 0.22, 0.032, 0.032, lx + 0.09, float(hy), z_h + r_d * 0.72, mix=0.22)
    # Ribbed elbow collars accentuating the curved 彎頭!
    for a in (0.35, 0.78, 1.22):
        bx_p = (cx_d - bend_r) + math.cos(a) * bend_r
        by_p = y_bend - math.sin(a) * bend_r
        tx_p, ty_p = -math.sin(a) * 0.025, -math.cos(a) * 0.025
        out += pipe_sweep('metalDark', [(bx_p - tx_p, by_p - ty_p, z_h), (bx_p + tx_p, by_p + ty_p, z_h)], r_d + 0.018, sides=24, mix=0.18)
    # End cap on back start of duct (cleanly sealed!)
    out += pipe_sweep('metalDark', [(cx_d, y_start, z_h), (cx_d, y_start + 0.05, z_h)], r_d + 0.014, sides=24, mix=0.16)
    # Exterior louvered rain cowl facing out into the narrow left alley
    ex_x = lx - 1.05
    ex_y = y_bend - bend_r
    out += pipe_sweep('metalDark', [(ex_x + 0.06, ex_y, z_h), (ex_x - 0.06, ex_y, z_h)], r_d + 0.028, sides=24, mix=0.16)
    out += bx4('capDeep', 0.14, 0.34, 0.32, ex_x - 0.06, ex_y, z_h, mix=0.16)
    for lz in (-0.09, -0.02, 0.05):
        out.append(S.quad('iron', [(ex_x - 0.14, ex_y - 0.13, z_h + lz), (ex_x - 0.14, ex_y + 0.13, z_h + lz),
                                   (ex_x - 0.16, ex_y + 0.13, z_h + lz - 0.04), (ex_x - 0.16, ex_y - 0.13, z_h + lz - 0.04)], (-0.9, 0, -0.4), 0.18))
    # Wall escutcheon flange collar where duct punches out through the left corrugated wall
    out += bx4('metalDark', 0.06, 0.38, 0.38, lx - 0.02, ex_y, z_h, mix=0.16)
    return out


# ------------------------------------------------------------------ hero prop 2: WARM ORANGE STRING LIGHTS (橘色燈串) across left -> right wall!
def orange_string_lights(x_left, x_right, y_pos, z_end=1.34, sag=0.16, n_bulbs=9):
    """chunky glowing warm orange bulb festoon cable spanning left wall to right wall:
    high enough to clear all cook/guest heads & order bubbles, prominent inside 667x325!"""
    out = []
    pts = []
    for k in range(25):
        t = k / 24.0
        px = x_left + (x_right - x_left) * t
        pz = z_end - sag * 4.0 * t * (1.0 - t)
        pts.append((px, y_pos, pz))
    out += pipe_sweep('iron', pts, 0.011, sides=8, mix=0.22)
    # Mounting brackets at both walls
    for wx in (x_left, x_right):
        out += bx4('iron', 0.05, 0.05, 0.06, wx, y_pos, z_end, mix=0.20)
    # Chunky warm glowing orange industrial bulb sockets & bulbs (sleek & clear of SIGHT rays!)
    for i in range(n_bulbs):
        t = (i + 0.5) / n_bulbs
        px = x_left + (x_right - x_left) * t
        pz = z_end - sag * 4.0 * t * (1.0 - t)
        out.append(post('iron', (px, y_pos, pz), (px, y_pos, pz - 0.036), 0.007, 0.007, 8, k=2))
        out.append(post('lamp', (px, y_pos, pz - 0.032), (px, y_pos, pz - 0.060), 0.030, 0.056, 16, k=2, mix=0.04))
        out.append(S.blob('bulb', (px, y_pos, pz - 0.076), (0.040, 0.040, 0.042), 14, 10, low=-0.95, mix=0.0))
        out.append(post('ember', (px, y_pos, pz - 0.056), (px, y_pos, pz - 0.066), 0.054, 0.054, 16, k=2, mix=0.02))
    return out


# ------------------------------------------------------------------ hero prop 3: tall stacked ventilated plastic baskets (疊高的塑膠籃)
def ventilated_baskets(n=5, slots=('water', 'red', 'trim', 'water', 'gold'), w=0.40, d=0.29, h=0.145):
    """stack of empty ventilated utilitarian Taiwanese plastic baskets (zero food inside!)"""
    out = []
    for i in range(n):
        z = i * (h + 0.001)
        sl = slots[i % len(slots)]
        dx = 0.007 * math.cos(i * 2.1)
        out += bx4(sl, w, d, 0.024, dx, 0, z + 0.012, mix=0.16)
        out += bx4(sl, w + 0.028, d + 0.028, 0.026, dx, 0, z + h - 0.013, mix=0.04)
        for sx in (-1, 1):
            for sy in (-1, 1):
                out += bx4(sl, 0.034, 0.034, h - 0.054, dx + sx * (w * 0.5 - 0.020), sy * (d * 0.5 - 0.020), z + h * 0.5 - 0.002, mix=0.10)
        for rz in (z + h * 0.36, z + h * 0.62):
            for sy in (-1, 1):
                out += bx4(sl, w - 0.068, 0.014, 0.022, dx, sy * (d * 0.5 - 0.012), rz, mix=0.08)
            for sx in (-1, 1):
                out += bx4(sl, 0.014, d - 0.068, 0.022, dx + sx * (w * 0.5 - 0.012), 0, rz, mix=0.12)
        if i == n - 1:
            out += bx4('kick', w - 0.05, d - 0.05, 0.012, dx, 0, z + 0.026, mix=0.32)
            for sx in (-1, 1):
                out += bx4('slate', 0.022, 0.11, 0.018, dx + sx * (w * 0.5 + 0.008), 0, z + h - 0.014, mix=0.18)
    return out


def ac_conduit_bundle(x_wall, y_pos, z_top=1.28, nx=1.0):
    """wrapped cream-white AC refrigerant pipe conduit running vertically & curving neatly into wall (冷氣管線)"""
    out = []
    out += pipe_sweep('trim', [(x_wall + 0.04 * nx, y_pos, 0.04), (x_wall + 0.04 * nx, y_pos, z_top - 0.16),
                               (x_wall + 0.04 * nx, y_pos + 0.22, z_top)], 0.026, sides=12, mix=0.06)
    out += pipe_sweep('metalDark', [(x_wall + 0.04 * nx, y_pos - 0.055, 0.04), (x_wall + 0.04 * nx, y_pos - 0.055, z_top - 0.20)], 0.013, sides=10, mix=0.12)
    for cz in (0.32, 0.68, 1.02):
        out += bx4('iron', 0.055, 0.11, 0.022, x_wall + 0.03 * nx, y_pos - 0.02, cz, mix=0.20)
    return out


def mop_bucket_set():
    """blue plastic mop bucket + angled wooden mop handle leaning cleanly (bespoke back-alley utility!)"""
    # S.lathe expects inner bottom->top -> rim -> outer top->bottom for strict outward normals!
    prof = [(0.0, 0.015), (0.106, 0.015), (0.130, 0.24), (0.136, 0.26), (0.148, 0.26), (0.148, 0.24), (0.120, 0.0), (0.0, 0.0)]
    out = [
        S.lathe('water', prof, 22, (0, 0, 0), mix=0.08),
        post('iron', (-0.14, 0, 0.23), (0.14, 0, 0.23), 0.008, 0.008, 8, k=2),
        post('woodPale', (-0.04, 0.0, 0.08), (0.08, -0.05, 0.88), 0.013, 0.013, 10, k=2, mix=0.08),
        S.blob('cloth', (-0.04, 0.0, 0.07), (0.075, 0.065, 0.055), 12, 8, low=-0.6, mix=0.18),
    ]
    return out


# ------------------------------------------------------------------ counters: rounded pill pass divider + brushed stainless steel tops!
def alley_steel_counter(s, pts, doors_spec=(), joints=(), slats_sides=False):
    p = [(*s.xy(x, z), rr * T) for x, z, rr in pts]
    s.waist += [[x, z] for x, z, rr in pts if 0.44 < rr and [x, z] not in s.waist]
    a = sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))
    O = K.plan(p if a > 0 else p[::-1], Q(0.22, 0.32))
    s.solid += K.counter(O, [(*s.xy(x, z), yaw, w) for x, z, yaw, w in doors_spec], body='cab', front='cabDoor', top='top')
    for a_, b_ in joints:
        a_, b_ = s.xy(*a_), s.xy(*b_)
        d = unit((b_ - a_)[None])[0]
        n = np.array([-d[1], d[0]]) * 0.0028
        s.solid.append(S.quad('topDeep', [(*(a_ + n), TOP + 0.0011), (*(a_ - n), TOP + 0.0011), (*(b_ - n), TOP + 0.0011), (*(b_ + n), TOP + 0.0011)], (0, 0, 1), 0.16))
    if slats_sides:
        s.solid += K.slats(O, 0.12, TOP - 0.058, 0.032, pitch=0.145, slot='cab', gap=0.008)
    s.solid.append(solid('capDeep', lambda i=0.: O(0.022 + i), [(0.016, 0.055, 0, -1), (0, 0.055, 1, 0), (0, 0.120, 1, 0), (0.016, 0.120, 0, 1)], 0.16))
    s.solid.append(solid('metalDark', lambda i=0.: O(0.026 + i), [(0.014, TOP - 0.064, 0, -1), (0, TOP - 0.064, 1, 0), (0, TOP - 0.038, 1, 0), (0.014, TOP - 0.038, 0, 1)], 0.12))
    pm, mm = O(0.070)
    s.shade.append(K.shade(np.vstack([pm, pm[:1]]), np.vstack([mm, mm[:1]]), 0.20, 0.0024))
    return O


# ------------------------------------------------------------------ main 1-4 shop builder
def shop_1_4():
    # Recessed back-left corner notch behind (0,0)#!
    pts = [(0.92, -.02, 0), (13.02, -.02, 0), (13.02, 8.02, 0), (-.02, 8.02, 0), (-.02, 0.92, 0), (0.92, 0.92, 0)]
    s = Shop(
        '1-4',
        VENUE,
        MAP_14,
        pts,
        lambda x, z: np.full(np.shape(z), HIGH),
        dict(cell=[7, 0], yaw=0, venue=VENUE),
        dict(plates=[[3, 7], [7, 7]], wash=[12, 6], washed=[11, 6]),
        PAL_14,
    )
    s.hall = HALL_14

    # 1. THREE CONTRASTING ZONES (NO divider lines, NO border frames!)
    alley_exterior_and_puddles(s)
    kitchen_wet_cement_floor(s)
    dining_retro_vinyl_floor(s)

    bx = lambda c: float(s.xy(c, 0)[0])
    by = float(s.xy(0, 0)[1]) + 0.04
    lx = float(s.xy(0, 0)[0]) - 0.04
    rx = float(s.xy(13.0, 0)[0]) + 0.04
    zy = lambda r: float(s.xy(0, r)[1])
    fy_front = zy(8.0) - 0.04

    # 2. PATCHED CORRUGATED TIN WALLS (LEFT + RIGHT + BACK-LEFT + BACK-RIGHT!) + SLANTED ROOF EDGE!
    # Back-left kitchen tin wall (0.92..6.92) + notch recess walls
    s.solid += move(bx4('wainDeep', 6.02 * T, 0.24, 1.48, 0, 0.12, 0.74, mix=0.12), t=(bx(3.92), by, 0.0))
    s.solid += corrugated_run_x(bx(0.95), bx(6.90), by - 0.008, 0.0, 1.42, normal_y=-1.0, seed=141)
    # Recessed back-left corner notch (strictly tucked inside 0..0.92 so HEAD >= 0.36m at (1,1)!)
    s.solid += move(bx4('wainDeep', 0.14, 0.94 * T, 1.32, -0.07, 0, 0.66, mix=0.12), t=(bx(0.92), zy(0.46), 0.0))
    s.solid += move(bx4('cap', 0.20, 0.98 * T, 0.06, -0.07, 0, 1.35, mix=0.14), t=(bx(0.92), zy(0.46), 0.0))
    s.solid += move(bx4('wainDeep', 0.96 * T, 0.18, 1.26, 0, 0.09, 0.63, mix=0.12), t=(bx(0.46), zy(0.92), 0.0))
    s.solid += corrugated_run_x(bx(0.0), bx(0.92), zy(0.92) - 0.010, 0.0, 1.22, normal_y=-1.0, seed=143)
    # Slanted corrugated tin roof eaves crowning kitchen back wall!
    sl_n = 18
    xs_r = np.linspace(bx(0.92), bx(6.96), 2 * sl_n + 1)
    zs_r = np.where(np.arange(2 * sl_n + 1) % 2, 0.026, 0.0)
    slope_drop = (xs_r - bx(0.92)) / (bx(6.96) - bx(0.92)) * 0.16
    G_roof = [np.c_[xs_r, np.full(len(xs_r), by + 0.30), 1.56 - slope_drop + zs_r],
              np.c_[xs_r, np.full(len(xs_r), by - 0.24), 1.40 - slope_drop + zs_r]]
    s.solid.append(skin('cap', G_roof, np.tile(unit(V(0.02, -0.26, 1.0)[None])[0], (2, len(xs_r), 1)),
                        np.tile(np.where(np.arange(2 * sl_n + 1) % 2, 0.04, 0.26), 2), False))
    s.solid.append(post('capDeep', (bx(0.92), by - 0.24, 1.40), (bx(6.96), by - 0.24, 1.24), 0.026, 0.026, 6, k=2, mix=0.20))

    # Back-right dining wall (8.08..13.0) — mixed weathered concrete dado + patched corrugated tin upper!
    s.solid += move(bx4('wainDeep', 4.96 * T, 0.24, 1.44, 0, 0.12, 0.72, mix=0.10), t=(bx(10.56), by, 0.0))
    s.solid += move(bx4('wall', 4.94 * T, 0.032, 0.56, 0, -0.016, 0.28, mix=0.10), t=(bx(10.56), by, 0.0))
    s.solid += corrugated_run_x(bx(8.10), bx(12.98), by - 0.008, 0.56, 1.40, normal_y=-1.0, seed=144)
    s.solid += move(bx4('cap', 5.02 * T, 0.32, 0.068, 0, 0.12, 1.47, mix=0.14), t=(bx(10.56), by, 0.0))
    # Header lintel above door E at (7,0) (strictly clear z>=1.18m!)
    s.solid += move(bx4('wain', 1.16 * T + 0.04, 0.24, 1.44 - 1.18, 0, 0.12, (1.18 + 1.44) * 0.5, mix=0.08), t=(bx(7.50), by, 0.0))
    s.solid += move(bx4('cap', 1.20 * T, 0.32, 0.068, 0, 0.12, 1.47, mix=0.14), t=(bx(7.50), by, 0.0))
    s.solid += move(bx4('capDeep', 1.30 * T, 0.08, 0.055, 0, 0.02, 1.21, mix=0.18), t=(bx(7.50), by, 0.0))

    # LEFT INNER WALL (x=0, z=0.92..8.0) — FULL BRIGHT PATCHED CORRUGATED TIN sloping gently forward!
    y_l_back, y_l_front = zy(0.92), zy(8.02)
    z_left_fn = lambda y: 1.54 - (y_l_back - y) / (y_l_back - y_l_front) * 0.22
    s.solid += corrugated_run_y(y_l_front, y_l_back, lx, 0.0, z_left_fn, normal_x=1.0, seed=145)

    # RIGHT INNER WALL (x=13, z=0..6.0) — FULL BRIGHT PATCHED CORRUGATED TIN!
    y_r_back, y_r_front = zy(0.0), zy(6.02)
    z_right_fn = lambda y: 1.54 - (y_r_back - y) / (y_r_back - y_r_front) * 0.20
    s.solid += corrugated_run_y(y_r_front, y_r_back, rx, 0.0, z_right_fn, normal_x=-1.0, seed=146)
    # Short corrugated curb beside (12,6)W sink (z=6..8)
    s.solid += corrugated_run_y(zy(8.02), zy(6.02), rx, 0.0, lambda _y: 0.72, normal_x=-1.0, seed=147)

    # Low front corrugated curb walls under (5..6,7)# & (9..12,7)#
    for c0, c1 in ((5.0, 7.0), (9.0, 13.0)):
        wl = (c1 - c0) * T
        s.solid += move(bx4('wain', wl, 0.16, 0.42, 0, 0, 0.21, mix=0.10), t=(bx((c0 + c1) * 0.5), fy_front, 0.0))
        s.solid += move(bx4('cap', wl + 0.04, 0.22, 0.044, 0, 0, 0.438, mix=0.14), t=(bx((c0 + c1) * 0.5), fy_front, 0.0))

    # 3. HERO PROPS: THICK LEFT-WALL EXHAUST DUCT + WARM ORANGE STRING LIGHTS + STACKED PLASTIC BASKETS!
    # (A) BIG THICK EXHAUST DUCT running above left stoves (0,2..5) forward, curving OUT front-left into alley!
    s.solid += left_wall_hero_exhaust_duct(lx + 0.02, zy(1.55), zy(6.35), z_h=1.18)

    # (B) TWO WARM GLOWING ORANGE STRING LIGHT LINES spanning LEFT corrugated wall -> RIGHT corrugated wall!
    # Kept strictly >= 1.24m high (clear of cook/guest heads!) and compact so they glow brightly with minimal occlusion!
    s.solid += orange_string_lights(lx + 0.03, rx - 0.03, zy(1.32), z_end=1.48, sag=0.10, n_bulbs=9)
    s.solid += orange_string_lights(lx + 0.03, rx - 0.03, zy(4.10), z_end=1.44, sag=0.09, n_bulbs=9)

    # (C) Utensil rail & vintage slate chalkboard menu (no text!) + electric meter + glass pane
    Rx_wall = np.array([[1., 0., 0.], [0., 0., -1.], [0., 1., 0.]])
    s.solid += move(S.rail(0.92, [(-0.30, S.tool('ladle')), (0.0, S.tool('turner', 0.22)), (0.30, S.tool('ladle', 0.21))]), Rx_wall, (bx(2.85), by - 0.024, 0.90))
    s.solid += move(bx4('woodDark', 0.68, 0.028, 0.40, 0, -0.014, 0.0, mix=0.16) + bx4('slate', 0.60, 0.030, 0.34, 0, -0.016, 0.0, mix=0.22), t=(bx(10.45), by - 0.022, 0.96))
    for k_c, rz_c in enumerate((0.09, 0.02, -0.04, -0.10)):
        s.solid += move(bx4('chalk', 0.36 - 0.05 * (k_c % 2), 0.010, 0.016, -0.05, -0.034, rz_c, mix=0.05), t=(bx(10.45), by - 0.022, 0.96))
        s.solid += move(bx4('lamp', 0.06, 0.010, 0.016, 0.19, -0.034, rz_c, mix=0.06), t=(bx(10.45), by - 0.022, 0.96))
    s.solid.append(post('slate', (bx(12.18), by - 0.018, 0.94), (bx(12.18), by - 0.032, 0.94), 0.175, 0.175, 24, k=2, mix=0.18))
    s.solid += move(S.wall_fan(0.155), Rx_wall, (bx(12.18), by - 0.032, 0.94))
    s.solid += move(S.meter(), t=(bx(8.46), by - 0.055, 0.80))
    s.glass.append(S.quad('glass', [(bx(8.46) - 0.04, by - 0.120, 0.78), (bx(8.46) + 0.04, by - 0.120, 0.78), (bx(8.46) + 0.04, by - 0.120, 0.86), (bx(8.46) - 0.04, by - 0.120, 0.86)], (0, -1, 0), 0.1))

    # 4. COUNTERS: stainless steel tops + rounded pill-end pass divider + varied cabinet bays!
    alley_steel_counter(s, [(1.0, 0.0, 0.0), (5.0, 0.0, 0.0), (5.0, 1.0, 0.08), (1.0, 1.0, 0.08)],
                        joints=[((x, 0.04), (x, 0.96)) for x in (2, 3, 4)])
    _, fy_k = s.xy(0.0, 1.0 - 0.034 / T)
    fy_k -= 0.012
    for cx, kind in ((1.5, 'doorL'), (2.5, 'drawers3'), (3.5, 'shelf'), (4.5, 'doorR')):
        dx = float(s.xy(cx, 0)[0])
        if kind in ('doorL', 'doorR'):
            fl = 1 if kind == 'doorL' else -1
            s.solid += bx4('capDeep', 0.58, 0.020, 0.34, dx, fy_k, 0.28, mix=0.14)
            s.solid += bx4('cabDoor', 0.52, 0.024, 0.28, dx, fy_k - 0.006, 0.28, mix=0.05)
            s.solid.append(rivet_dot('knob', dx + fl * 0.18, fy_k - 0.020, 0.28, r=0.016, normal=(0, -1, 0)))
        elif kind == 'drawers3':
            for rz in (0.16, 0.275, 0.39):
                s.solid += bx4('capDeep', 0.58, 0.020, 0.098, dx, fy_k, rz, mix=0.15)
                s.solid += bx4('cabDoor', 0.53, 0.024, 0.080, dx, fy_k - 0.006, rz, mix=0.06)
                s.solid += bx4('knob', 0.090, 0.020, 0.018, dx, fy_k - 0.022, rz, mix=0.08)
        else:
            s.solid += bx4('kick', 0.58, 0.016, 0.34, dx, fy_k + 0.002, 0.28, mix=0.35)
            s.solid += bx4('metalDark', 0.58, 0.044, 0.028, dx, fy_k - 0.012, 0.26, mix=0.12)
            s.solid += bx4('cloth', 0.18, 0.036, 0.052, dx - 0.10, fy_k - 0.012, 0.30, mix=0.06)
            s.solid += bx4('metal', 0.10, 0.036, 0.10, dx + 0.13, fy_k - 0.012, 0.325, mix=0.10)

    alley_steel_counter(s, [(0.0, 1.0, 0.0), (1.0, 1.0, 0.08), (1.0, 6.0, 0.08), (0.0, 6.0, 0.0)],
                        doors_spec=[(1.0 - 0.034 / T, 1.5, -90, 0.56)],
                        joints=[((0.04, z), (0.96, z)) for z in (2, 3, 4, 5)], slats_sides=True)

    # Rounded pill-end pass divider separating wet cement kitchen & retro vinyl dining! (4-2 style!)
    alley_steel_counter(s, [(5.0, 2.0, 0.44), (6.0, 2.0, 0.44), (6.0, 6.0, 0.44), (5.0, 6.0, 0.44)],
                        doors_spec=[(5.0 + 0.034 / T, z + 0.5, 90, 0.54) for z in range(2, 6)] + [(6.0 - 0.034 / T, z + 0.5, -90, 0.54) for z in range(2, 6)],
                        joints=[((5.04, z), (5.96, z)) for z in (3, 4, 5)])

    alley_steel_counter(s, [(1.0, 7.0, 0.08), (5.0, 7.0, 0.08), (5.0, 8.0, 0.0), (1.0, 8.0, 0.0)],
                        joints=[((x, 7.04), (x, 7.96)) for x in (2, 3, 4)], slats_sides=True)
    alley_steel_counter(s, [(7.0, 7.0, 0.08), (9.0, 7.0, 0.08), (9.0, 8.0, 0.0), (7.0, 8.0, 0.0)],
                        joints=[((8.0, 7.04), (8.0, 7.96))], slats_sides=True)
    alley_steel_counter(s, [(12.0, 6.0, 0.08), (13.0, 6.0, 0.0), (13.0, 7.0, 0.0), (12.0, 7.0, 0.08)])

    # 5. NON-COUNTER `#` ALCOVES — HERO STACKED PLASTIC BASKETS (疊高的塑膠籃, zero drink_crates/stool_stack!)
    s.step([(5.0, 0.0, 0), (7.0, 0.0, 0), (7.0, 1.0, 0), (5.0, 1.0, 0)], 0.08, 'kick', 'woodDark')
    s.put(ventilated_baskets(n=6, slots=('water', 'trim', 'red', 'water', 'gold', 'water')), 5.48, 0.44, 0.08, 6)
    s.put(ventilated_baskets(n=4, slots=('gold', 'pot', 'trim', 'water'), w=0.36, d=0.26, h=0.14), 6.28, 0.48, 0.08, -8)

    s.step([(0.0, 7.0, 0), (1.0, 7.0, 0), (1.0, 8.0, 0), (0.0, 8.0, 0)], 0.08, 'kick', 'woodDark')
    gx, gy = s.xy(0.46, 7.46)
    s.put(S.gas_bottle('water', 0.42, 0.11), 0.46, 7.46, 0.08, 0)
    s.solid += move([S.ring2('iron', (0, 0), 0.120, 0.015, 0.28, n=24, mix=0.18)], t=(gx, gy, 0.0))

    s.step([(5.0, 7.0, 0), (7.0, 7.0, 0), (7.0, 8.0, 0), (5.0, 8.0, 0)], 0.08, 'kick', 'woodDark')
    s.put(mop_bucket_set(), 5.65, 7.44, 0.08, 22)
    s.put(ventilated_baskets(n=2, slots=('lamp', 'water'), w=0.34, d=0.24, h=0.14), 6.42, 7.44, 0.08, -10)

    s.step([(12.0, 0.0, 0), (13.0, 0.0, 0), (13.0, 6.0, 0), (12.0, 6.0, 0)], 0.08, 'kick', 'woodDark')
    s.put(ventilated_baskets(n=6, slots=('trim', 'water', 'red', 'water', 'gold', 'trim')), 12.48, 0.50, 0.08, -5)
    s.put(ventilated_baskets(n=3, slots=('red', 'trim', 'water'), w=0.34, d=0.25, h=0.14), 12.48, 1.56, 0.08, 8)
    s.put(S.basins(3, r=0.16, slots=('water', 'trim', 'lamp')), 12.48, 2.55, 0.08, 0)
    s.put(ventilated_baskets(n=2, slots=('gold', 'water'), w=0.34, d=0.25, h=0.14), 12.48, 3.55, 0.08, -6)
    s.put(S.gas_bottle('metalDark', 0.42, 0.11), 12.48, 4.45, 0.08, 0)
    s.put(S.pot_plant('leafy', 1.05, 5, 'pot'), 12.48, 5.28, 0.08, 0)

    s.step([(9.0, 7.0, 0), (13.0, 7.0, 0), (13.0, 8.0, 0), (9.0, 8.0, 0)], 0.08, 'kick', 'woodDark')
    s.put(ventilated_baskets(n=2, slots=('water', 'trim'), w=0.34, d=0.25, h=0.14), 9.75, 7.42, 0.08, -8)
    s.put(ventilated_baskets(n=2, slots=('red', 'gold'), w=0.34, d=0.25, h=0.14), 10.75, 7.42, 0.08, 10)
    s.put(S.basins(2, r=0.15, slots=('water', 'lamp')), 12.30, 7.42, 0.08, 0)

    # 6. NARROW BACK-ALLEY EXTERIOR: NEIGHBOR REAR WALLS + IRON WINDOW GRILLES + AC CONDUITS + LAUNDRY + BASKETS!
    # Left neighbor rear wall (x=-2.35) + right neighbor rear wall (x=14.95) framing a cramped back alley!
    s.out += move(bx4('brick', 0.28, 9.8 * T, 1.56, -0.14, 0, 0.78, mix=0.12), t=(bx(-2.35), zy(3.6), 0.0))
    s.out += move(bx4('capDeep', 0.34, 9.9 * T, 0.07, -0.14, 0, 1.59, mix=0.16), t=(bx(-2.35), zy(3.6), 0.0))
    s.out += move(bx4('brick', 0.28, 9.8 * T, 1.56, 0.14, 0, 0.78, mix=0.12), t=(bx(14.95), zy(3.6), 0.0))
    s.out += move(bx4('capDeep', 0.34, 9.9 * T, 0.07, 0.14, 0, 1.59, mix=0.16), t=(bx(14.95), zy(3.6), 0.0))
    # Rear neighbor cinderblock wall behind door & recessed corner
    s.out += move(bx4('brick', 6.8 * T, 0.24, 1.44, 0, 0.12, 0.72, mix=0.14), t=(bx(-2.4), by + 0.55, 0.0))
    s.out += move(bx4('brick', 6.8 * T, 0.24, 1.44, 0, 0.12, 0.72, mix=0.14), t=(bx(15.2), by + 0.55, 0.0))

    # Iron security window grilles (鐵窗) protruding from both left & right neighbor rear walls!
    Rz_left_in = np.array([[0., -1., 0.], [1., 0., 0.], [0., 0., 1.]])
    Rz_right_in = np.array([[0., 1., 0.], [-1., 0., 0.], [0., 0., 1.]])
    for gz_w in (2.2, 5.2):
        # Recessed dark window cavity + iron grille cage!
        s.out += move(bx4('slate', 0.04, 0.92, 0.62, 0, 0, 0.0, mix=0.22), t=(bx(-2.35) + 0.015, zy(gz_w), 0.98))
        s.out += move(S.grille(0.96, 0.66, slot='iron', kind=0, d=0.08), Rz_left_in, (bx(-2.35) + 0.04, zy(gz_w), 0.98))
        s.out += move(bx4('slate', 0.04, 0.92, 0.62, 0, 0, 0.0, mix=0.22), t=(bx(14.95) - 0.015, zy(gz_w), 0.98))
        s.out += move(S.grille(0.96, 0.66, slot='iron', kind=1, d=0.08), Rz_right_in, (bx(14.95) - 0.04, zy(gz_w), 0.98))

    # AC outdoor units + wrapped AC refrigerant pipe conduits (冷氣管線) in both narrow alleys!
    s.out += move(S.aircon(0.58, 0.38, 0.24), Rz_left_in, (bx(-2.35) + 0.14, zy(3.70), 0.36))
    s.out += ac_conduit_bundle(bx(-2.35), zy(3.40), z_top=1.42, nx=1.0)
    s.out += move(S.aircon(0.58, 0.38, 0.24), Rz_right_in, (bx(14.95) - 0.14, zy(3.65), 0.36))
    s.out += ac_conduit_bundle(bx(14.95), zy(3.98), z_top=1.42, nx=-1.0)

    # Clotheslines with hanging laundry (曬衣繩!) stretched cleanly across BOTH narrow back alleys!
    s.out += S.laundry((bx(-2.30), zy(2.65), 1.38), (lx - 0.16, zy(2.15), 1.34), seed=1401, h=0.38)
    s.out += S.laundry((rx + 0.16, zy(2.55), 1.32), (bx(14.90), zy(2.05), 1.36), seed=1402, h=0.38)

    # Grouped narrow-alley utility props (stacked baskets, gas bottle, mop bucket — zero drink_crates/stool_stack!)
    s.put(ventilated_baskets(n=4, slots=('water', 'trim', 'red', 'water'), w=0.36, d=0.26, h=0.14), -1.35, 1.32, 0.0, 12, to='out')
    s.put(ventilated_baskets(n=3, slots=('gold', 'water', 'trim'), w=0.36, d=0.26, h=0.14), -1.42, 4.90, 0.0, -14, to='out')
    s.put(mop_bucket_set(), -0.95, 7.20, 0.0, -25, to='out')
    s.put(ventilated_baskets(n=5, slots=('red', 'water', 'trim', 'gold', 'water'), w=0.38, d=0.27, h=0.14), 14.05, 1.35, 0.0, -8, to='out')
    s.put(S.gas_bottle('water', 0.42, 0.11), 14.12, 4.88, 0.0, 0, to='out')
    s.put(ventilated_baskets(n=3, slots=('water', 'trim', 'red'), w=0.34, d=0.24, h=0.14), 14.10, 6.95, 0.0, 14, to='out')
    # Recessed back-left corner pocket utility
    s.put(S.basins(2, r=0.16, slots=('metalDark', 'water')), 0.36, 0.42, 0.0, 0, to='out')

    # Soft wall shade strips
    s.shade.append(K.shade(np.array([(bx(0.92), by - 0.02), (bx(13.0), by - 0.02)]), np.array([(0, -1), (0, -1)]), 0.24, 0.0024))
    s.shade.append(K.shade(np.array([(lx + 0.02, zy(8.0)), (lx + 0.02, zy(0.92))]), np.array([(1, 0), (1, 0)]), 0.22, 0.0024))
    s.shade.append(K.shade(np.array([(rx - 0.02, zy(0.0)), (rx - 0.02, zy(8.0))]), np.array([(-1, 0), (-1, 0)]), 0.22, 0.0024))

    s.floor = []
    return s


# ------------------------------------------------------------------ standalone fine-only builder & QA
def build_1_4():
    LIGHT[0] = False
    s = shop_1_4()
    g = 17.0
    plane = P_('roadDeep', [(-g, -g, -.020), (g, -g, -.020), (g, g, -.020), (-g, g, -.020)], [(0, 1, 2), (0, 2, 3)], np.tile(V(0, 0, 1), (4, 1)))
    block = [p for p in s.solid + s.out if p.slot not in ('line', 'foam', 'water', 'bulb', 'ember', 'glass')]
    bake_ao(block + [plane], s.solid + s.out, Q(80, 128), .42)
    for p in s.glass + s.shade:
        p.ao = np.ones(len(p.v))
    out = {}
    tall = lambda p: p.v[:, 2].max() > .60
    for name, ps in (('', [p for p in s.solid if not tall(p)]), ('_walls', [p for p in s.solid if tall(p)]), ('_out', s.out), ('_glass', s.glass), ('_shade', s.shade)):
        done = []
        for p in ps:
            ao = np.clip(p.ao, 0, 1)
            ao = np.ones(len(ao)) if p.slot in SH.DRY else .25 + .75 * ao
            slot = 'kick' if p.slot == 'shade' else p.slot
            p.color = np.stack([p.mix if name == '_shade' else ao, np.full(len(p.v), SH.SLOTS.index(slot) / 63), p.mix], 1)
            done.append(p)
        out[name] = SH.weld(done) if done else (np.zeros((0, 3), np.float32), np.zeros((0, 3), np.int32), np.zeros((0, 3), np.float32), np.zeros((0, 3), np.float32))
    return s, out


def build_standalone(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    s, res = build_1_4()
    parts, n = [], {}
    for part, (v, f, nn, c) in res.items():
        if len(f) == 0:
            continue
        p = Part(f'shop_1-4{part}', 'body', 'shop', 'shop', '', v, f, nn)
        p.color, p.extras = c, dict(item=p.name)
        parts.append(p)
        n[part[1:] or 'inside'] = len(f)
    info = dict(
        venue=s.venue,
        map=s.rows,
        places=s.places,
        palette=s.palette,
        hall=s.hall,
        cells=[s.W, s.H],
        floor=s.floor,
        door=s.door,
        waist=s.waist,
        tris=n,
    )
    write_glb(os.path.join(out_dir, '1-4.glb'), parts)
    print('1-4 fine', n, sum(n.values()), flush=True)
    meta = dict(
        slots=SH.SLOTS,
        palette=SH.PAL,
        blend=SH.BLEND,
        gloss=SH.GLOSS,
        venues={VENUE: SH.VENUES.get(VENUE, {})},
        shops={'1-4': info},
    )
    with open(os.path.join(out_dir, '1-4.json'), 'w') as fp:
        json.dump(meta, fp, indent=1, ensure_ascii=False)
    return meta


def run_qa(out_dir):
    import qa_shops
    meta = json.load(open(os.path.join(out_dir, '1-4.json')))['shops']['1-4']
    W_, H_ = meta['cells']
    qa_info = dict(
        map=meta['map'],
        waist=meta['waist'],
        door=meta['door'],
        zone=dict(rect=[0, 0, W_, H_], own=[0, 0, W_, H_], gates=[], more=[], stands=False),
    )
    p = os.path.join(out_dir, '1-4.glb')
    line, bad = qa_shops.check((p, '1-4', qa_info, False))
    print(line, flush=True)
    print('QA', 'OK' if not bad else f'{bad} PROBLEMS', flush=True)
    return bad


if __name__ == '__main__':
    out = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', '1-4')
    build_standalone(out)
    if os.environ.get('QA'):
        sys.exit(1 if run_qa(out) else 0)
