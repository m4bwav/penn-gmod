"""Penn Station props as MDL, built with make_models.Mesh and Garry's Mod's studiomdl.

    python tools/penn_models.py      # writes src/modelsrc/, compiles into src/models/penn/

Models do not count against vbsp's 65,536 unique-vertex cap, so the waiting room's giant
fluted Corinthian columns live here. Origin of each column is the top of its pedestal.
"""
import math
import os
import shutil
import subprocess
from pathlib import Path

from make_models import Mesh

ROOT = Path(__file__).resolve().parent.parent
G = Path(os.environ.get("GMOD", "D:/SteamLibrary/steamapps/common/GarrysMod"))
SRC = ROOT / "src" / "modelsrc"
MAT = ROOT / "src" / "materials" / "models" / "penn"
FT = 12
COL_H = 60 * FT          # base to abacus top, matches build_vmf.py COL_TOP - PED
COL_R = 42               # shaft radius at the base (7 ft diameter)

VMTS = {
    "travertine": '"VertexLitGeneric"\n{\n\t"$basetexture" "penn/travertine"\n\t"$surfaceprop" "stone"\n}\n',
    "bronze": '"VertexLitGeneric"\n{\n\t"$basetexture" "models/debug/debugwhite"\n\t"$color2" "[0.32 0.22 0.11]"\n'
              '\t"$phong" "1"\n\t"$phongboost" "2"\n\t"$phongexponent" "20"\n\t"$phongfresnelranges" "[0.4 0.8 1]"\n\t"$surfaceprop" "metal"\n}\n',
    "steel": '"VertexLitGeneric"\n{\n\t"$basetexture" "models/debug/debugwhite"\n\t"$color2" "[0.13 0.14 0.15]"\n'
             '\t"$surfaceprop" "metal"\n}\n',
    "clockface": '"UnlitGeneric"\n{\n\t"$basetexture" "models/debug/debugwhite"\n\t"$color2" "[0.92 0.88 0.76]"\n\t"$surfaceprop" "glass"\n}\n',
    "globe": '"UnlitGeneric"\n{\n\t"$basetexture" "models/debug/debugwhite"\n\t"$color2" "[1 0.9 0.72]"\n\t"$surfaceprop" "glass"\n}\n',
    "tuscan": '"VertexLitGeneric"\n{\n\t"$basetexture" "models/debug/debugwhite"\n\t"$color2" "[0.30 0.10 0.07]"\n'
              '\t"$phong" "1"\n\t"$phongboost" "1"\n\t"$phongexponent" "12"\n\t"$phongfresnelranges" "[0.3 0.6 1]"\n\t"$surfaceprop" "metal"\n}\n',
    "brunswick": '"VertexLitGeneric"\n{\n\t"$basetexture" "models/debug/debugwhite"\n\t"$color2" "[0.06 0.10 0.07]"\n'
                 '\t"$phong" "1"\n\t"$phongboost" "1"\n\t"$phongexponent" "12"\n\t"$phongfresnelranges" "[0.3 0.6 1]"\n\t"$surfaceprop" "metal"\n}\n',
    "marker": '"UnlitGeneric"\n{\n\t"$basetexture" "models/debug/debugwhite"\n\t"$color2" "[1 0.12 0.06]"\n\t"$surfaceprop" "glass"\n}\n',
    "carwin": '"UnlitGeneric"\n{\n\t"$basetexture" "models/debug/debugwhite"\n\t"$color2" "[0.42 0.34 0.22]"\n\t"$surfaceprop" "glass"\n}\n',
    # Session 33: gold "PENNSYLVANIA" lettering after the 1910 DD1 photo (refs/photos/The_New_York_improvement_*14573147270).
    "letter_green": '"VertexLitGeneric"\n{\n\t"$basetexture" "models/penn/letter_green"\n\t"$surfaceprop" "metal"\n}\n',
    "letter_tuscan": '"VertexLitGeneric"\n{\n\t"$basetexture" "models/penn/letter_tuscan"\n\t"$surfaceprop" "metal"\n}\n',
    # Session 43: restaurant props (white table linen, dark bentwood, pale marble counter tops).
    "linen": '"VertexLitGeneric"\n{\n\t"$basetexture" "models/debug/debugwhite"\n\t"$color2" "[0.86 0.85 0.80]"\n\t"$surfaceprop" "cloth"\n}\n',
    "wood": '"VertexLitGeneric"\n{\n\t"$basetexture" "models/debug/debugwhite"\n\t"$color2" "[0.16 0.08 0.04]"\n'
            '\t"$phong" "1"\n\t"$phongboost" "1"\n\t"$phongexponent" "16"\n\t"$phongfresnelranges" "[0.3 0.6 1]"\n\t"$surfaceprop" "wood"\n}\n',
    "marble": '"VertexLitGeneric"\n{\n\t"$basetexture" "penn/travertine"\n\t"$color2" "[1.5 1.5 1.45]"\n\t"$surfaceprop" "stone"\n}\n',
}

# Body colours in sRGB to match the $color2 tints above (debugwhite x color2), gold leaf for the letters.
LETTERS = {"letter_green": (15, 26, 18), "letter_tuscan": (77, 26, 18)}


def lettering_textures():
    """Gold serif PENNSYLVANIA on the body colour, 1024 x 128, as VTF in src/materials/models/penn.
    Font: DejaVu Serif Bold from matplotlib (Bitstream Vera licence, free to embed)."""
    import matplotlib
    from PIL import Image, ImageDraw, ImageFont
    from srctools import vtf
    font = ImageFont.truetype(str(Path(matplotlib.__file__).parent / "mpl-data/fonts/ttf/DejaVuSerif-Bold.ttf"), 84)
    for name, bg in LETTERS.items():
        img = Image.new("RGB", (1024, 128), bg)
        d = ImageDraw.Draw(img)
        d.text((512, 64), "PENNSYLVANIA", font=font, fill=(196, 160, 82), anchor="mm")
        tex = vtf.VTF(1024, 128, fmt=vtf.ImageFormats.DXT1)
        tex.get().copy_from(img.convert("RGBA").tobytes(), vtf.ImageFormats.RGBA8888)
        tex.compute_mipmaps()
        with open(MAT / f"{name}.vtf", "wb") as f:
            tex.save(f)


def _letters(m, mat, xa, xb, za, zb, hw):
    """A lettering plate 0.5 u proud of both body sides (|y| = hw), readable from outside."""
    y = hw + 0.5
    P = lambda x, yy, z, n, u, v: ((x, yy, z), n, (u, v))
    m.quad(mat, P(xb, y, za, (0, 1, 0), 0, 0), P(xa, y, za, (0, 1, 0), 1, 0),
           P(xa, y, zb, (0, 1, 0), 1, 1), P(xb, y, zb, (0, 1, 0), 0, 1))
    m.quad(mat, P(xa, -y, za, (0, -1, 0), 0, 0), P(xb, -y, za, (0, -1, 0), 1, 0),
           P(xb, -y, zb, (0, -1, 0), 1, 1), P(xa, -y, zb, (0, -1, 0), 0, 1))


def fluted(m, mat, r0, r1, z0, z1, flutes=24, depth=4, rings=6):
    """Tapered shaft with concave flutes: each flute is 4 facets dipping to `depth`."""
    n = flutes * 4
    dip = [0, depth * 0.7, depth, depth * 0.7]
    for k in range(rings):
        za, zb = z0 + (z1 - z0) * k / rings, z0 + (z1 - z0) * (k + 1) / rings
        ra, rb = r0 + (r1 - r0) * k / rings, r0 + (r1 - r0) * (k + 1) / rings
        for j in range(n):
            t0, t1 = 2 * math.pi * j / n, 2 * math.pi * (j + 1) / n
            d0, d1 = dip[j % 4], dip[(j + 1) % 4]
            def v(r, d, z, t, u):
                return ((math.cos(t) * (r - d), math.sin(t) * (r - d), z),
                        (math.cos(t), math.sin(t), 0), (u, z / 128.0))
            m.quad(mat, v(ra, d0, za, t0, j / n * 4), v(ra, d1, za, t1, (j + 1) / n * 4),
                   v(rb, d1, zb, t1, (j + 1) / n * 4), v(rb, d0, zb, t0, j / n * 4))


def corinthian():
    m = Mesh()
    rt = COL_R * 0.86                       # entasis: shaft narrows to the top
    cap_h = 8 * FT
    shaft_top = COL_H - cap_h
    # Attic base: plinth ring, lower torus, scotia, upper torus, fillet.
    m.lathe("travertine", [(0, 0), (COL_R + 14, 0), (COL_R + 14, 10), (COL_R + 12, 12), (COL_R + 14, 18),
                           (COL_R + 10, 24), (COL_R + 4, 26), (COL_R + 4, 30), (COL_R + 9, 33),
                           (COL_R + 6, 38), (COL_R, 40)], 0, 0, 0, 32)
    fluted(m, "travertine", COL_R, rt, 40, shaft_top - 6)
    m.lathe("travertine", [(rt, shaft_top - 6), (rt + 4, shaft_top - 4), (rt + 4, shaft_top), (rt, shaft_top)], 0, 0, 0, 32)
    # Capital: bell flaring to the abacus, two rows of acanthus leaves, corner volutes.
    bell = [(rt, shaft_top), (rt + 2, shaft_top + cap_h * 0.5), (rt + 14, shaft_top + cap_h * 0.85),
            (rt + 20, shaft_top + cap_h * 0.85), (0, shaft_top + cap_h * 0.85)]
    m.lathe("travertine", bell, 0, 0, 0, 32)
    for row, (h, n, r, off) in enumerate(((cap_h * 0.22, 8, rt + 6, 0.0), (cap_h * 0.45, 8, rt + 9, 0.5))):
        for k in range(n):
            t = 2 * math.pi * (k + off) / n
            c = (r * math.cos(t), r * math.sin(t), shaft_top + h)
            m.blob("travertine", c, 9 + 3 * abs(math.cos(t)), 9 + 3 * abs(math.sin(t)), cap_h * 0.2, 6)
    for k in range(4):
        t = math.pi / 4 + k * math.pi / 2
        rv = rt + 20
        m.blob("travertine", (rv * math.cos(t), rv * math.sin(t), shaft_top + cap_h * 0.72), 10, 10, 10, 6)
    # Abacus: square slab with concave-cut sides approximated by a flat square.
    a, z0, z1 = rt + 28, shaft_top + cap_h * 0.85, COL_H
    up, dn = (0, 0, 1), (0, 0, -1)
    uv = lambda x, y: (x / 128.0, y / 128.0)
    c = [(-a, -a), (a, -a), (a, a), (-a, a)]
    m.quad("travertine", *[((x, y, z1), up, uv(x, y)) for x, y in c])
    m.quad("travertine", *[((x, y, z0), dn, uv(x, y)) for x, y in reversed(c)])
    for i in range(4):
        (x0, y0), (x1, y1) = c[i], c[(i + 1) % 4]
        nn = ((y1 - y0) / (2 * a), (x0 - x1) / (2 * a), 0)
        m.quad("travertine", ((x0, y0, z0), nn, (0, 0)), ((x1, y1, z0), nn, (1, 0)),
               ((x1, y1, z1), nn, (1, 0.3)), ((x0, y0, z1), nn, (0, 0.3)))
    return m


LAMP_GLOBE_Z = 15 * FT    # globe centres above the floor; build_vmf.py puts a light there


def lamp():
    """Arcade lamp standard (session 13, after Pennell's etching): a bronze candelabrum, stepped
    base, fluted post, four arms and a top finial, each ending in a frosted globe. Origin on the floor."""
    m = Mesh()
    m.lathe("bronze", [(0, 0), (20, 0), (20, 4), (16, 6), (16, 12), (12, 14), (9, 18), (6, 24), (0, 24)], 0, 0, 0, 16)
    fluted(m, "bronze", 5, 4, 24, 13 * FT, flutes=8, depth=1.2, rings=2)
    top = 13 * FT
    m.lathe("bronze", [(0, top), (8, top), (8, top + 3), (5, top + 6), (5, top + 12), (0, top + 12)], 0, 0, 0, 16)
    g = LAMP_GLOBE_Z
    for k in range(4):
        t = math.pi / 4 + k * math.pi / 2
        ex, ey = 30 * math.cos(t), 30 * math.sin(t)
        m.tube("bronze", (0, 0, top + 6), (ex, ey, g - 10), 2, 1.5, 6)
        m.lathe("bronze", [(0, g - 13), (4, g - 13), (5, g - 8), (0, g - 8)], ex, ey, 0, 10)
        m.sphere("globe", ex, ey, g, 8, 8)
    m.sphere("globe", 0, 0, top + 22, 9, 8)
    return m


def cassatt():
    """Weinman's bronze of Alexander Cassatt (session 14), simplified to a standing figure about
    9 ft tall in a long frock coat: plinth, coat as a lathe, arms as tubes, head. Origin on the floor
    of its niche pedestal top."""
    m = Mesh()
    m.lathe("bronze", [(0, 0), (16, 0), (16, 4), (0, 4)], 0, 0, 0, 12)
    # Coat hem flaring out at the knees, waist, chest, shoulders, collar.
    m.lathe("bronze", [(0, 4), (11, 4), (12, 40), (10, 60), (9, 72), (11, 88), (12, 94), (7, 99), (4, 102), (0, 102)], 0, 0, 0, 14)
    m.sphere("bronze", 0, 0, 108, 6, 10)
    m.tube("bronze", (0, -11, 92), (2, -13, 58), 3, 2.5, 8)       # right arm hanging
    m.tube("bronze", (0, 11, 92), (5, 9, 66), 3, 2.5, 8)          # left arm bent forward
    m.tube("bronze", (5, 9, 66), (10, 4, 62), 2.5, 2, 8)
    return m


DORIC_H = 35 * FT        # Seventh Avenue colonnade: 35 ft x 4 ft 6 in (dimensions note)


def doric():
    """Roman Doric column of the Seventh Avenue colonnade (session 15): no base, 20 shallow
    flutes with entasis, necking ring, echinus and a square abacus. Origin on the stylobate."""
    m = Mesh()
    r0, rt, cap = 27, 23, 3 * FT
    top = DORIC_H - cap
    fluted(m, "travertine", r0, rt, 0, top - 8, flutes=20, depth=3, rings=5)
    m.lathe("travertine", [(rt, top - 8), (rt + 2, top - 6), (rt + 2, top - 2), (rt, top), (0, top)], 0, 0, 0, 24)
    m.lathe("travertine", [(rt, top), (rt, top + 8), (rt + 3, top + 10), (rt + 9, top + 18), (rt + 10, top + 22),
                           (0, top + 22)], 0, 0, 0, 24)
    a, z0, z1 = rt + 12, top + 22, DORIC_H
    up, dn = (0, 0, 1), (0, 0, -1)
    c = [(-a, -a), (a, -a), (a, a), (-a, a)]
    m.quad("travertine", *[((x, y, z1), up, (x / 128.0, y / 128.0)) for x, y in c])
    m.quad("travertine", *[((x, y, z0), dn, (x / 128.0, y / 128.0)) for x, y in reversed(c)])
    for i in range(4):
        (x0, y0), (x1, y1) = c[i], c[(i + 1) % 4]
        nn = ((y1 - y0) / (2 * a), (x0 - x1) / (2 * a), 0)
        m.quad("travertine", ((x0, y0, z0), nn, (0, 0)), ((x1, y1, z0), nn, (1, 0)),
               ((x1, y1, z1), nn, (1, 0.1)), ((x0, y0, z1), nn, (0, 0.1)))
    return m


LAT_H = 45 * FT          # concourse lattice column: floor to the vault springing (build_vmf.py C_SPRING)


def _bar(m, mat, a, b, w):
    """Square-section steel bar from a to b, w across, as four long quads (ends hide in the joints)."""
    ax = [b[i] - a[i] for i in range(3)]
    ln = math.sqrt(sum(c * c for c in ax)) or 1
    wv = [c / ln for c in ax]
    up = (1, 0, 0) if abs(wv[0]) < 0.9 else (0, 1, 0)
    u = [wv[1] * up[2] - wv[2] * up[1], wv[2] * up[0] - wv[0] * up[2], wv[0] * up[1] - wv[1] * up[0]]
    lu = math.sqrt(sum(c * c for c in u))
    u = [c / lu for c in u]
    v = [wv[1] * u[2] - wv[2] * u[1], wv[2] * u[0] - wv[0] * u[2], wv[0] * u[1] - wv[1] * u[0]]
    h = w / 2
    cs = [(-h, -h), (h, -h), (h, h), (-h, h)]
    P = lambda base, p, q: tuple(base[k] + u[k] * p + v[k] * q for k in range(3))
    for i in range(4):
        (p0, q0), (p1, q1) = cs[i], cs[(i + 1) % 4]
        nx, ny = (p0 + p1) / w, (q0 + q1) / w
        n = tuple(u[k] * nx + v[k] * ny for k in range(3))
        m.quad(mat, (P(a, p0, q0), n, (0, 0)), (P(a, p1, q1), n, (1, 0)),
               (P(b, p1, q1), n, (1, ln / 64)), (P(b, p0, q0), n, (0, ln / 64)))


def lattice():
    """Concourse steel column (session 19, HABS photos): four angle posts on a 3 ft square tied by
    zigzag lacing on every face, a base shoe, and a cap from which four curved arch ribs flare out
    along +-x and +-y into the glass vaults. Origin on the floor."""
    m = Mesh()
    h, c = LAT_H, 16
    m.lathe("steel", [(0, 0), (30, 0), (30, 6), (24, 10), (22, 24), (0, 24)], 0, 0, 0, 4)
    corners = [(-c, -c), (c, -c), (c, c), (-c, c)]
    for x, y in corners:
        _bar(m, "steel", (x, y, 20), (x, y, h - 18), 5)
    step = 30
    for i in range(4):
        (x0, y0), (x1, y1) = corners[i], corners[(i + 1) % 4]
        z, k = 24, 0
        while z + step <= h - 24:
            a, b = ((x0, y0), (x1, y1)) if k % 2 == 0 else ((x1, y1), (x0, y0))
            _bar(m, "steel", (a[0], a[1], z), (b[0], b[1], z + step), 2.5)
            z += step
            k += 1
    m.lathe("steel", [(0, h - 24), (22, h - 24), (22, h - 12), (28, h - 8), (28, h), (0, h)], 0, 0, 0, 4)
    # The vault's own truss ribs (conc_rib_*, conc_diag_*) spring from this cap; the free-standing
    # flared arms it once carried ended in mid-air on the inner rows and ran into the walls on the outer.
    return m


CONC_HX = 3772 // 6                          # concourse bay half-width along x (build_vmf.py BAYS)
CONC_SPANS = {"o": 35 * FT, "m": 30 * FT}    # half-depths of the outer (70 ft) and middle (60 ft) spans
CONC_SPRING, CONC_RISE = 45 * FT, 30 * FT     # build_vmf.py C_SPRING, C_CELL_RISE


def _truss(m, curve, depth=20, n=24):
    """Steel truss rib under a vault: an outer chord 4 u below the glass, an inner chord `depth`
    lower, zigzag lacing between them. curve(t, inset) -> point for t in 0..pi."""
    outer = [curve(math.pi * i / n, 4) for i in range(n + 1)]
    inner = [curve(math.pi * i / n, 4 + depth) for i in range(n + 1)]
    for ch in (outer, inner):
        for p, q in zip(ch, ch[1:]):
            _bar(m, "steel", p, q, 6)
    for i in range(n):
        a, b = (outer[i], inner[i + 1]) if i % 2 == 0 else (inner[i], outer[i + 1])
        _bar(m, "steel", a, b, 3)


def _rib(h, along_x):
    m = Mesh()
    zs, rise = CONC_SPRING, CONC_RISE
    if along_x:
        _truss(m, lambda t, k: ((h - k) * math.cos(t), 0, zs + (rise - k) * math.sin(t)), depth=24)
    else:
        _truss(m, lambda t, k: (0, (h - k) * math.cos(t), zs + (rise - k) * math.sin(t)), depth=24)
    return m


def _diag(hy):
    m = Mesh()
    hx, zs, rise = CONC_HX, CONC_SPRING, CONC_RISE
    for sx in (1, -1):
        _truss(m, lambda t, k, sx=sx: (sx * hx * math.cos(t), hy * math.cos(t), zs + rise * math.sin(t) - k))
    return m


def conc_rib_x():
    """Truss arch over a grid line along x, one bay wide, column cap to column cap. Origin: floor, mid-span."""
    return _rib(CONC_HX, True)


def conc_rib_yo():
    """Truss arch over a grid line along y across an outer (70 ft) span. Origin: floor, mid-span."""
    return _rib(CONC_SPANS["o"], False)


def conc_rib_ym():
    """Truss arch along y across the middle (60 ft) span. Origin: floor, mid-span."""
    return _rib(CONC_SPANS["m"], False)


def conc_diag_o():
    """The two diagonal ribs on the groins of an outer-span cell, column to column. Origin: floor, cell centre."""
    return _diag(CONC_SPANS["o"])


def conc_diag_m():
    """Diagonal ribs of a middle-span cell. Origin: floor, cell centre."""
    return _diag(CONC_SPANS["m"])


CLOCK_R = 5 * FT


def clock():
    """Session 24: concourse clock, a round face 10 ft across in a moulded bronze rim, twelve bronze
    hour bars and hands at ten past ten. Built facing SMD +x, which studiomdl turns to world -y at
    yaw 0 (session 21), so it faces into the concourse from the east wall. Origin: back of the rim, centre."""
    m = Mesh()
    R = CLOCK_R
    o, u, v, w = (0, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)
    m.frame("bronze", [(R - 6, 0), (R + 8, 0), (R + 10, 4), (R + 8, 10), (R + 3, 13), (R, 12), (R - 2, 8)], o, u, v, w, 32)
    m.frame("clockface", [(R - 2, 8), (0, 8)], o, u, v, w, 32)
    for k in range(12):
        t = 2 * math.pi * k / 12
        a, b = R - (16 if k % 3 == 0 else 10), R - 4
        _bar(m, "bronze", (9, a * math.sin(t), a * math.cos(t)), (9, b * math.sin(t), b * math.cos(t)), 4 if k % 3 == 0 else 3)
    for t, ln, wd in ((2 * math.pi * (10 + 1 / 6) / 12, R * 0.55, 4), (2 * math.pi * 2 / 12, R * 0.82, 3)):
        _bar(m, "bronze", (10, -6 * math.sin(t), -6 * math.cos(t)), (10, ln * math.sin(t), ln * math.cos(t)), wd)
    m.frame("bronze", [(0, 8), (4, 9), (3, 12), (0, 12)], o, u, v, w, 12)
    return m


def _box(m, mat, x0, y0, z0, x1, y1, z1):
    """Axis-aligned box, all six faces."""
    P = lambda x, y, z, n: ((x, y, z), n, (x / 64.0 + y / 64.0, z / 64.0))
    m.quad(mat, P(x0, y0, z0, (0, 0, -1)), P(x0, y1, z0, (0, 0, -1)), P(x1, y1, z0, (0, 0, -1)), P(x1, y0, z0, (0, 0, -1)))
    m.quad(mat, P(x0, y0, z1, (0, 0, 1)), P(x1, y0, z1, (0, 0, 1)), P(x1, y1, z1, (0, 0, 1)), P(x0, y1, z1, (0, 0, 1)))
    m.quad(mat, P(x0, y0, z0, (0, -1, 0)), P(x1, y0, z0, (0, -1, 0)), P(x1, y0, z1, (0, -1, 0)), P(x0, y0, z1, (0, -1, 0)))
    m.quad(mat, P(x0, y1, z0, (0, 1, 0)), P(x0, y1, z1, (0, 1, 0)), P(x1, y1, z1, (0, 1, 0)), P(x1, y1, z0, (0, 1, 0)))
    m.quad(mat, P(x0, y0, z0, (-1, 0, 0)), P(x0, y0, z1, (-1, 0, 0)), P(x0, y1, z1, (-1, 0, 0)), P(x0, y1, z0, (-1, 0, 0)))
    m.quad(mat, P(x1, y0, z0, (1, 0, 0)), P(x1, y1, z0, (1, 0, 0)), P(x1, y1, z1, (1, 0, 0)), P(x1, y0, z1, (1, 0, 0)))


def _xprism(m, mat, prof, x0, x1):
    """Extrude an open (y, z) profile, listed left to right over the top, along x from x0 to x1,
    with end caps fanned down to the profile's first height."""
    for k in range(len(prof) - 1):
        (ya, za), (yb, zb) = prof[k], prof[k + 1]
        ln = math.hypot(yb - ya, zb - za) or 1
        nn = (0, (za - zb) / ln, (yb - ya) / ln)
        m.quad(mat, ((x0, ya, za), nn, (0, 0)), ((x1, ya, za), nn, ((x1 - x0) / 64, 0)),
               ((x1, yb, zb), nn, ((x1 - x0) / 64, 1)), ((x0, yb, zb), nn, (0, 1)))
        base = prof[0][1]
        m.quad(mat, ((x0, ya, base), (-1, 0, 0), (0, 0)), ((x0, ya, za), (-1, 0, 0), (0, 1)),
               ((x0, yb, zb), (-1, 0, 0), (1, 1)), ((x0, yb, base), (-1, 0, 0), (1, 0)))
        m.quad(mat, ((x1, yb, base), (1, 0, 0), (0, 0)), ((x1, yb, zb), (1, 0, 0), (0, 1)),
               ((x1, ya, za), (1, 0, 0), (1, 1)), ((x1, ya, base), (1, 0, 0), (1, 0)))


def _wheels(m, x, r):
    """A wheel pair on standard gauge (rail heads at y = +-28), axle at height r above the rail."""
    for y in (-31, 31):
        m.frame("steel", [(0, -3), (r, -3), (r, 3), (0, 3)], (x, y, r), (1, 0, 0), (0, 0, 1), (0, 1, 0), 14)


def _truck(m, x, r=18, base=8 * FT):
    for dx in (-base / 2, base / 2):
        _wheels(m, x + dx, r)
    for y in (-40, 34):
        _box(m, "steel", x - base / 2 - 14, y, r - 8, x + base / 2 + 14, y + 6, r + 10)


DOOR_HW, DOOR_Z = 24, (48, 140)   # pcoach vestibule door openings: half width; sill and head above the rail
GANG_Y, GANG_Z = 22, (48, 140)   # gangway through the coach ends (half width; sill, head); build_vmf.py GANGW
DOOR_IN = 3 * FT                  # door centre from each coach end; build_vmf.py trains() matches


def coach(m, x0, ln=80 * FT, doors=False, closed=False):
    """PRR P70-style steel coach (1910s): Tuscan red body 10 ft wide on two four-wheel trucks, a row
    of lit windows each side, clerestory roof, end vestibules. Built along SMD +x from x0.
    doors=True (pcoach, the moving trains): open vestibule doorways on both sides instead of the
    painted door plates; the doors themselves are func_door brushes in build_vmf.py trains().
    closed=True (pcoach_end, the rear coach of a moving train): the SMD -x end is shut: a Tuscan end
    panel, a closed diaphragm with the end door and its window, a buffer beam, steps, grab irons and
    two red marker lamps; the +x end keeps the gangway frame."""
    x1, hw, zf, zb, zr = x0 + ln, 60, 44, 44 + 9 * FT, 44 + 11 * FT
    cut = [(xd - DOOR_HW, xd + DOOR_HW) for xd in (x0 + DOOR_IN, x1 - DOOR_IN)] if doors else []

    def B(mat, a0, b0, c0, a1, b1, c1):   # _box minus the doorways (x span, z DOOR_Z), full width
        pieces = [(a0, a1, c0, c1)]
        for u0, u1 in cut:
            nxt = []
            for p0, p1, q0, q1 in pieces:
                if p1 <= u0 or p0 >= u1 or q1 <= DOOR_Z[0] or q0 >= DOOR_Z[1]:
                    nxt.append((p0, p1, q0, q1))
                    continue
                if p0 < u0:
                    nxt.append((p0, u0, q0, q1))
                if p1 > u1:
                    nxt.append((u1, p1, q0, q1))
                lo, hi = max(p0, u0), min(p1, u1)
                if q0 < DOOR_Z[0]:
                    nxt.append((lo, hi, q0, DOOR_Z[0]))
                if q1 > DOOR_Z[1]:
                    nxt.append((lo, hi, DOOR_Z[1], q1))
            pieces = nxt
        # Moving coach: side slabs only, so no top face of a full-width box shows inside the car.
        ys = [(b0, b0 + 4), (b1 - 4, b1)] if doors else [(b0, b1)]
        for p0, p1, q0, q1 in pieces:
            for y0, y1 in ys:
                _box(m, mat, p0, y0, q0, p1, y1, q1)
    _truck(m, x0 + 9 * FT)
    _truck(m, x1 - 9 * FT)
    _box(m, "steel", x0 + 6, -hw + 8, zf - 10, x1 - 6, hw - 8, zf)             # underframe
    _box(m, "steel", x0 + 20 * FT, -40, zf - 30, x1 - 20 * FT, 40, zf - 10)   # battery and tanks
    B("tuscan", x0 + 6, -hw, zf, x1 - 6, hw, zf + 34)                         # below the windows
    B("tuscan", x0 + 6, -hw, zf + 64, x1 - 6, hw, zb)                         # letter board
    n = 16                                                                    # windows a side
    xs = [x0 + 8 * FT + i * (ln - 16 * FT) / n for i in range(n + 1)]
    for x in xs:                                                              # piers between windows
        B("tuscan", x - 6, -hw, zf + 34, x + 6, hw, zf + 64)
    for xa, xb in ((x0 + 6, xs[0] - 6), (xs[-1] + 6, x1 - 6)):                # vestibule ends, no windows
        B("tuscan", xa, -hw, zf + 34, xb, hw, zf + 64)
    B("carwin", xs[0], -hw + 3, zf + 34, xs[-1], hw - 3, zf + 64)             # glass set back 3 u
    # Roof: a low arch up to the clerestory, then the clerestory and its rounded top.
    _xprism(m, "steel", [(-hw - 2, zb), (-hw + 10, zb + 9), (-40, zb + 14), (-40, zr - 6), (-30, zr - 1),
                         (30, zr - 1), (40, zr - 6), (40, zb + 14), (hw - 10, zb + 9), (hw + 2, zb)], x0 + 4, x1 - 4)
    for xd in ((x0 + DOOR_IN, x1 - DOOR_IN) if not doors else ()):           # vestibule doors
        for y in (-hw - 1, hw - 1):
            _box(m, "steel", xd - 14, y, zf + 4, xd + 14, y + 2, zb - 10)
    for xe in (x0 - 6, x1):                                                   # diaphragms
        if closed and xe < x0:   # rear of the train: shut end (build_vmf.py trains() keeps its brush end wall)
            _box(m, "tuscan", x0 - 2, -hw, zf, x0 + 1, hw, zb)                          # end panel
            _box(m, "steel", xe, -30, zf, xe + 4, 30, zb - 6)                           # closed diaphragm
            _box(m, "tuscan", xe - 1, -14, zf + 4, xe, 14, zb - 12)                     # end door
            _box(m, "carwin", xe - 2, -9, zf + 40, xe - 1, 9, zf + 64)                  # end door window
            _box(m, "steel", xe - 4, -hw + 4, zf - 14, xe + 4, hw - 4, zf - 2)          # buffer beam
            for y in (-hw + 6, hw - 22):                                                # steps and grab irons
                _box(m, "steel", xe - 8, y, zf - 26, xe, y + 16, zf - 22)
                _box(m, "steel", x0 - 4, y + 7, zf + 10, x0 - 2, y + 9, zf + 70)
            for y in (-hw + 10, hw - 10):                                               # red marker lamps
                _box(m, "steel", x0 - 6, y - 5, zb - 20, x0 - 2, y + 5, zb - 8)
                _box(m, "marker", x0 - 8, y - 3, zb - 18, x0 - 6, y + 3, zb - 10)
            continue
        if doors:   # moving coach: a frame round the walk-through gangway (build_vmf.py GANGW)
            for b in ((-30, zf, -GANG_Y, zb - 6), (GANG_Y, zf, 30, zb - 6), (-GANG_Y, GANG_Z[1], GANG_Y, zb - 6)):
                _box(m, "steel", xe, b[0], b[1], xe + 6, b[2], b[3])
        else:
            _box(m, "steel", xe, -30, zf, xe + 6, 30, zb - 6)
    xm = (x0 + x1) / 2                                                        # on the letter board
    _letters(m, "letter_tuscan", xm - 8 * FT, xm + 8 * FT, zf + 72, zf + 96, hw)


def dd1(m, x0):
    """PRR DD1 electric (1910, built for the Hudson tunnels): two coupled halves, each a 4-4-0 with
    a box cab and a sloped hood toward its outer end, side rods, Brunswick green. About 64 ft over
    both halves. Built along SMD +x from x0."""
    half = 32 * FT
    for k, s in ((0, -1), (1, 1)):
        a = x0 + k * half
        out, inner = (a, a + half) if s < 0 else (a + half, a)
        _box(m, "steel", a + 4, -54, 30, a + half - 4, 54, 42)                   # frame
        for dx in (11 * FT, 18 * FT):                                            # two 68 in drivers
            _wheels(m, inner - s * dx, 34)
        _truck(m, out - s * 5 * FT, r=18, base=5 * FT)                           # leading truck
        rx = sorted((inner - s * 11 * FT, inner - s * 18 * FT))                 # side rods
        for y in (-40, 36):
            _box(m, "steel", rx[0] - 4, y, 30, rx[1] + 4, y + 4, 38)
        cab0, cab1 = sorted((inner, inner - s * 13 * FT))
        _box(m, "brunswick", cab0, -54, 42, cab1, 54, 42 + 10 * FT)              # box cab
        _box(m, "brunswick", cab0 - 2, -58, 42 + 10 * FT, cab1 + 2, 58, 42 + 10 * FT + 8)
        _letters(m, "letter_green", cab0 + 6, cab1 - 6, 42 + 2 * FT, 42 + 2 * FT + 18, 54)
        for y in (-55, 52):                                                      # cab side windows
            _box(m, "carwin", cab0 + 18, y, 42 + 6 * FT, cab0 + 40, y + 3, 42 + 8 * FT)
            _box(m, "carwin", cab1 - 40, y, 42 + 6 * FT, cab1 - 18, y + 3, 42 + 8 * FT)
        h0, h1 = sorted((cab0 if s < 0 else cab1, out))
        _box(m, "brunswick", h0, -40, 42, h1, 40, 42 + 5 * FT)                   # hood
        _xprism(m, "brunswick", [(-40, 42 + 5 * FT), (-30, 42 + 6 * FT), (30, 42 + 6 * FT), (40, 42 + 5 * FT)], h0, h1)
        _box(m, "steel", out - 3, -54, 18, out + 3, 54, 36)                      # pilot beam
        m.frame("globe", [(0, 0), (7, 0), (7, 4), (0, 4)], (out, 0, 42 + 5 * FT), (0, 1, 0), (0, 0, 1), (s, 0, 0), 10)


def train():
    """Session 29: a 1910 Pennsylvania Railroad train for the platforms: three P70-style coaches and
    a DD1 electric at the +x end, which studiomdl turns to world -y (west, toward the tunnels) at
    yaw 0. Origin: rail top, track centre, at the rear of the last coach."""
    m = Mesh()
    for i in range(3):
        coach(m, i * 81 * FT)
    dd1(m, 3 * 81 * FT)
    return m


def eagle():
    """Session 38: one of the stone eagles on the pavilion attics (refs: HABS west end of the south
    facade, Old_Penn_Station_NY_exterior). Stylised: a square plinth, the body and breast as blobs,
    head and hooked beak, half-spread wings raised from the shoulders, tail fanned down behind.
    About 11 ft to the wing tips. Looks along SMD +x (world -y at yaw 0). Origin: plinth bottom centre."""
    m = Mesh()
    _box(m, "travertine", -30, -30, 0, 30, 30, 24)
    _box(m, "travertine", -34, -34, 24, 34, 34, 30)
    m.blob("travertine", (0, 0, 66), 22, 18, 34, 10)            # body
    m.blob("travertine", (12, 0, 80), 16, 15, 22, 8)            # breast
    m.blob("travertine", (20, 0, 112), 9, 8, 10, 8)             # head
    m.tube("travertine", (26, 0, 112), (36, 0, 104), 4, 1, 6)   # beak
    m.tube("travertine", (-14, 0, 44), (-34, 0, 32), 12, 4, 8)  # tail
    for y in (-1, 1):
        m.tube("travertine", (-2, y * 14, 92), (-14, y * 44, 122), 9, 6, 8)        # wing arm
        m.tube("travertine", (-14, y * 44, 122), (-24, y * 62, 132), 6, 2, 8)      # wing tip
        m.blob("travertine", (-12, y * 34, 98), 7, 18, 22, 8)                      # feathers
        m.tube("travertine", (6, y * 8, 36), (8, y * 9, 30), 4, 4, 6)              # talons
    return m


def _reclining(m, s):
    """Session 49: a draped figure reclining on the attic, propped on the elbow nearest the clock,
    one leg out, one drawn up (was four blobs). s = +1/-1 for the clock's two sides."""
    def P(x, d, z):
        return (x, s * d, z)
    m.blob("travertine", P(8, 168, 9), 24, 74, 9, 10)                 # drapery spread on the attic
    m.sphere("travertine", *P(8, 150, 24), 14, 8)                     # hips
    m.tube("travertine", P(10, 150, 24), P(14, 196, 28), 9, 7, 8)     # outstretched thigh
    m.tube("travertine", P(14, 196, 28), P(16, 236, 15), 7, 4, 8)     # shin
    m.tube("travertine", P(2, 150, 26), P(0, 184, 42), 9, 7, 8)       # drawn-up thigh
    m.tube("travertine", P(0, 184, 42), P(2, 220, 17), 7, 4, 8)       # shin
    m.blob("travertine", P(14, 188, 30), 15, 34, 9, 8)                # cloth over the knees
    m.tube("travertine", P(8, 148, 28), P(10, 114, 62), 13, 15, 10)   # torso leaning up
    m.sphere("travertine", *P(10, 112, 64), 13, 8)                    # shoulders
    m.tube("travertine", P(10, 108, 72), P(12, 104, 80), 5, 4, 6)     # neck
    m.sphere("travertine", *P(12, 102, 88), 8, 8)                     # head
    m.tube("travertine", P(8, 116, 66), P(10, 126, 32), 5, 4, 6)      # upper arm, elbow down
    m.tube("travertine", P(10, 126, 32), P(18, 150, 28), 4, 3, 6)     # forearm on the drapery
    m.tube("travertine", P(18, 108, 62), P(26, 128, 46), 5, 4, 6)     # far arm across the body
    m.tube("travertine", P(26, 128, 46), P(24, 150, 38), 4, 3, 6)


def clock_group():
    """Session 38: the Seventh Avenue clock group on the central pavilion attic (exterior refs:
    the clock flanked by two reclining figures). A stone frame round a 7 ft face, a pediment cap,
    two draped figures reclining on the attic top, heads toward the clock. Faces SMD +x, which is
    world +y (the avenue) at yaw 0; session 38's yaw 180 turned the face to the station. Origin: base of the frame, back."""
    m = Mesh()
    R = 42
    H = 48                                                      # session 49: the face sat below the parapet line; raised 4 ft
    _box(m, "travertine", 0, -78, 0, 18, 78, 132 + H)               # frame block
    _box(m, "travertine", 0, -86, 132 + H, 24, 86, 142 + H)             # cornice
    _xprism(m, "travertine", [(-86, 142 + H), (0, 172 + H), (86, 142 + H)], 0, 24)
    o, u, v, w = (18, 0, 66 + H), (0, 1, 0), (0, 0, 1), (1, 0, 0)
    m.frame("travertine", [(R, 0), (R + 8, 0), (R + 10, 4), (R + 6, 8), (R, 8)], o, u, v, w, 32)
    m.frame("clockface", [(R, 2), (0, 2)], o, u, v, w, 32)
    for k in range(12):
        t = 2 * math.pi * k / 12
        a, b = R - (10 if k % 3 == 0 else 6), R - 3
        _bar(m, "bronze", (21, a * math.sin(t), 66 + H + a * math.cos(t)), (21, b * math.sin(t), 66 + H + b * math.cos(t)), 3)
    for t, ln in ((2 * math.pi * (10 + 1 / 6) / 12, R * 0.55), (2 * math.pi * 2 / 12, R * 0.82)):
        _bar(m, "bronze", (22, 0, 66 + H), (22, ln * math.sin(t), 66 + H + ln * math.cos(t)), 3)
    for s in (-1, 1):                                           # reclining figures, heads to the clock
        _reclining(m, s)
    return m


def balustrade():
    """Session 38: a 36 ft run of the balustrade along the top of the side wings (ref: booklet
    14573132588): plinth, turned balusters at 12 in, top rail; a pier at each end. Along SMD +x
    from 0 (world -y at yaw 0). Origin: plinth bottom at the run's start, on the wall face line."""
    m = Mesh()
    L = 36 * FT
    _box(m, "travertine", 0, -9, 0, L, 9, 6)
    _box(m, "travertine", 0, -10, 34, L, 10, 40)
    for x in (0, L - 18):
        _box(m, "travertine", x, -11, 0, x + 18, 11, 42)
    for k in range(2, 35):
        m.lathe("travertine", [(0, 6), (4, 6), (4, 9), (6, 14), (3, 22), (2.5, 26), (4, 30), (4, 34), (0, 34)], k * FT, 0, 0, 8)
    return m


def _chair(m, cx, cy, face):
    """Bentwood cafe chair, seat 18 in up, facing angle `face` (radians, the way a seated diner looks)."""
    fx, fy = math.cos(face), math.sin(face)
    m.lathe("wood", [(0, 17), (8, 17), (8, 18.5), (0, 18.5)], cx, cy, 0, 12)
    for k in range(4):
        t = math.pi / 4 + k * math.pi / 2
        m.tube("wood", (cx + 7 * math.cos(t), cy + 7 * math.sin(t), 17), (cx + 9 * math.cos(t), cy + 9 * math.sin(t), 0), 0.8, 0.7, 6)
    bx, by = cx - 7 * fx, cy - 7 * fy                                          # back hoop behind the seat
    px, py = -fy, fx
    pts = [(bx + 6 * math.cos(a) * px, by + 6 * math.cos(a) * py, 18 + 16 * math.sin(a)) for a in [i * math.pi / 8 for i in range(9)]]
    for a, b in zip(pts, pts[1:]):
        m.tube("wood", a, b, 0.8, 0.8, 6)


def dining_set():
    """Session 43, after the 1910 booklet's restaurant plate: a 4 ft square table with a white cloth
    falling 10 in, on a turned pedestal, and four bentwood chairs. Origin on the floor at the centre."""
    m = Mesh()
    _box(m, "linen", -26, -26, 29, 26, 26, 30)
    for s in (-1, 1):
        _box(m, "linen", -26, s * 26 - 0.5, 19, 26, s * 26 + 0.5, 29)
        _box(m, "linen", s * 26 - 0.5, -26, 19, s * 26 + 0.5, 26, 29)
    m.lathe("wood", [(0, 0), (12, 0), (12, 2), (4, 4), (3, 18), (0, 18)], 0, 0, 0, 12)
    m.lathe("globe", [(0, 30), (1.5, 30), (1, 38), (0, 38)], 0, 0, 0, 8)      # a little vase
    for k in range(4):
        t = k * math.pi / 2
        _chair(m, 34 * math.cos(t), 34 * math.sin(t), t + math.pi)
    return m


def chandelier():
    """Session 43: brass chandelier for the dining room. Origin at the ceiling; a rod 6 ft down
    to a bowl, two rings of six frosted globes about 9 ft down."""
    m = Mesh()
    m.lathe("bronze", [(0, 0), (10, 0), (10, -3), (2, -6), (0, -6)], 0, 0, 0, 12)
    m.tube("bronze", (0, 0, -6), (0, 0, -6 * FT), 1.5, 1.5, 8)
    z = -9 * FT
    m.lathe("bronze", [(0, z - 14), (5, z - 12), (14, z - 2), (16, z + 2), (4, z + 8), (2, -6 * FT), (0, -6 * FT)], 0, 0, 0, 16)
    for r, zz, off in ((34, z, 0), (20, z + 12, math.pi / 6)):
        for k in range(6):
            t = k * math.pi / 3 + off
            ex, ey = r * math.cos(t), r * math.sin(t)
            m.tube("bronze", (0, 0, zz - 2), (ex, ey, zz), 1.2, 1, 6)
            m.lathe("bronze", [(0, zz - 1), (3, zz - 1), (4, zz + 2), (0, zz + 2)], ex, ey, 0, 8)
            m.sphere("globe", ex, ey, zz + 7, 5, 8)
    m.sphere("globe", 0, 0, z - 18, 6, 8)
    return m


def pendant():
    """Session 43: lunch-room pendant lamp, origin at the ceiling: rod 6 ft down, bronze cap, a
    frosted bell globe."""
    m = Mesh()
    m.lathe("bronze", [(0, 0), (6, 0), (6, -2), (0, -2)], 0, 0, 0, 10)
    m.tube("bronze", (0, 0, -2), (0, 0, -6 * FT), 1, 1, 6)
    z = -6 * FT
    m.lathe("bronze", [(0, z), (3, z), (6, z - 4), (0, z - 4)], 0, 0, 0, 12)
    m.lathe("globe", [(0, z - 4), (7, z - 4), (11, z - 12), (12, z - 16), (0, z - 18)], 0, 0, 0, 14)
    return m


def lunch_counter():
    """Session 43, after the booklet's lunch room plate: a 40 ft marble-topped counter on a panelled
    dark-wood front, a bronze foot rail, 16 fixed stools on the customer side, a back service bar.
    Built along SMD y (world x at yaw 0, session 21), stools on SMD -x. Origin on the floor, middle."""
    m = Mesh()
    L = 20 * FT
    _box(m, "wood", -14, -L, 0, 14, L, 40)                     # counter body
    _box(m, "marble", -18, -L - 3, 40, 18, L + 3, 42)           # marble top, overhanging
    for k in range(-19, 20, 2):                                 # raised panels on the stool side
        _box(m, "wood", -15.5, k * FT - 10, 6, -14, k * FT + 10, 34)
    _box(m, "bronze", -22, -L, 6, -20, L, 8)                    # foot rail
    for y in (-L + 12, 0, L - 12):
        m.tube("bronze", (-21, y, 7), (-14, y, 7), 0.8, 0.8, 6)
    _box(m, "marble", 42, -L, 0, 66, L, 36)                     # back service bar, aisle between
    for k in range(16):
        y = -L + 15 + k * 30
        m.lathe("bronze", [(0, 0), (8, 0), (8, 1.5), (2, 3), (1.5, 26), (0, 26)], -36, y, 0, 10)
        m.lathe("wood", [(0, 26), (7, 26), (7.5, 28), (6, 30), (0, 30)], -36, y, 0, 12)
    return m


def bench():
    """Session 56: a 30 ft double-sided oak waiting-room bench, seats 17 in up either side of a
    central back 3 ft high, panelled end arms, plinth feet. Long along SMD x; origin on the floor at the centre."""
    m = Mesh()
    L = 180
    _box(m, "wood", -L + 6, -4, 0, L - 6, 4, 36)                           # central back
    _box(m, "wood", -L + 6, -6, 34, L - 6, 6, 37)                          # back cap rail
    for s in (-1, 1):
        _box(m, "wood", -L + 6, s * 4 if s > 0 else -22, 15, L - 6, 22 if s > 0 else -4, 17)   # seats
        _box(m, "wood", -L + 6, s * 18 - 1, 2, L - 6, s * 18 + 1, 15)     # seat apron
    for x in (-L, L - 6) + tuple(range(-L + 96, L - 90, 90)):
        e = x in (-L, L - 6)
        _box(m, "wood", x, -24, 0, x + 6, 24, 26 if e else 15)             # end arms, intermediate supports
        if e:
            _box(m, "wood", x - 1, -25, 26, x + 7, 25, 28)                 # arm cap
    _box(m, "wood", -L, -14, 0, L, 14, 2)                                  # plinth
    return m


# Session 39: the clock group read small from the street; studiomdl scales it up.
def pcoach():
    """Moving trains (2026-12-13): one coach centred on the origin, open doorways, no $staticprop
    (parented to a func_tracktrain)."""
    m = Mesh()
    coach(m, -40 * FT, doors=True)
    return m


def pcoach_end():
    """Cab polish (2026-12-13): the rear coach of a moving train, pcoach with the SMD -x end shut."""
    m = Mesh()
    coach(m, -40 * FT, doors=True, closed=True)
    return m


def pdd1():
    """Moving trains: the DD1 alone, origin at its rear end (SMD x 0), front at +64 ft."""
    m = Mesh()
    dd1(m, 0)
    return m


DYNAMIC = {"pcoach", "pcoach_end", "pdd1"}      # parented to the moving trains: no $staticprop

QC_SCALE = {"clock_group": 1.5}

# Session 58: no MDL had a collision model, so the solid="6" props (columns, benches, tables,
# counters, lamps, the statue, the train) were walk-through and the nav mesh ignored them. Each
# listed model gets a $collisionmodel of plain boxes (x0, y0, z0, x1, y1, z1 in SMD units);
# "bbox" uses the render mesh's bounds.
COLLIDE = {
    "corinthian": [(-36, -36, 0, 36, 36, COL_H)],
    "doric": [(-24, -24, 0, 24, 24, DORIC_H)],
    "lamp": [(-16, -16, 0, 16, 16, LAMP_GLOBE_Z)],
    "cassatt": [(-14, -14, 0, 14, 14, 102)],
    "bench": [(-180, -24, 0, 180, 24, 17), (-174, -6, 17, 174, 6, 37)],
    "dining_set": [(-26, -26, 0, 26, 26, 30)],
    "lunch_counter": [(-22, -20 * FT - 3, 0, 18, 20 * FT + 3, 42), (42, -20 * FT, 0, 66, 20 * FT, 36)],
    "train": "bbox",
}


def collision(name, m):
    boxes = COLLIDE[name]
    if boxes == "bbox":
        ps = [v[0] for _, vs in m.tris for v in vs]
        boxes = [tuple(min(p[i] for p in ps) for i in range(3)) + tuple(max(p[i] for p in ps) for i in range(3))]
    c = Mesh()
    for b in boxes:
        _box(c, "phys", *b)
    return c


MODELS = {"pcoach": pcoach, "pcoach_end": pcoach_end, "pdd1": pdd1, "train": train, "clock": clock, "conc_rib_x": conc_rib_x, "conc_rib_yo": conc_rib_yo, "conc_rib_ym": conc_rib_ym, "conc_diag_o": conc_diag_o, "conc_diag_m": conc_diag_m, "lattice": lattice, "corinthian": corinthian, "lamp": lamp, "cassatt": cassatt, "doric": doric, "eagle": eagle, "clock_group": clock_group, "balustrade": balustrade, "dining_set": dining_set, "chandelier": chandelier, "pendant": pendant, "lunch_counter": lunch_counter, "bench": bench}


def build():
    SRC.mkdir(parents=True, exist_ok=True)
    MAT.mkdir(parents=True, exist_ok=True)
    gmat = G / "garrysmod" / "materials" / "models" / "penn"
    gmat.mkdir(parents=True, exist_ok=True)
    for name, text in VMTS.items():
        (MAT / f"{name}.vmt").write_text(text, encoding="ascii", newline="\n")
        shutil.copy(MAT / f"{name}.vmt", gmat)
    lettering_textures()
    for f in MAT.glob("letter_*.vtf"):
        shutil.copy(f, gmat)
    out = ROOT / "src" / "models" / "penn"
    out.mkdir(parents=True, exist_ok=True)
    for name, fn in MODELS.items():
        m = fn()
        (SRC / f"{name}.smd").write_text(m.smd(), encoding="ascii", newline="\n")
        phys = ""
        if name in COLLIDE:
            (SRC / f"{name}_phys.smd").write_text(collision(name, m).smd(), encoding="ascii", newline="\n")
            phys = f'$collisionmodel "{name}_phys.smd" {{\n $concave\n $maxconvexpieces 16\n}}\n'
        (SRC / f"{name}.qc").write_text(phys +
            f'$modelname "penn/{name}.mdl"\n' + (f'$scale {QC_SCALE[name]}\n' if name in QC_SCALE else '') + f'$body body "{name}.smd"\n$cdmaterials "models/penn/"\n' +
            ('' if name in DYNAMIC else '$staticprop\n') + f'$surfaceprop "stone"\n$sequence idle "{name}.smd"\n', encoding="ascii", newline="\n")
        r = subprocess.run([str(G / "bin" / "studiomdl.exe"), "-game", str(G / "garrysmod"), "-nop4",
                            str(SRC / f"{name}.qc")], capture_output=True, text=True)
        if r.returncode or "ERROR" in r.stdout:
            raise SystemExit(r.stdout[-2000:] + r.stderr[-1000:])
        for f in (G / "garrysmod" / "models" / "penn").glob(f"{name}.*"):
            shutil.copy(f, out)
        print("built", name, sorted(p.name for p in out.glob(f"{name}.*")))


if __name__ == "__main__":
    build()
