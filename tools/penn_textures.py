"""Procedural waiting-room materials, tones judged by eye from the HABS photos
(refs/photos/WAITING_ROOM_FROM_SOUTHWEST..., NORTHWEST...): warm grey travertine ashlar,
a coffered vault of round coffers in square frames, pale travertine floor slabs.
Writes src/materials/penn/<name>.vtf + .vmt and previews in shots/tex/.
Needs pip srctools pillow numpy."""
from pathlib import Path

import numpy as np
from PIL import Image
from srctools import vtf

N = 512
ROOT = Path(__file__).resolve().parent.parent
MAT = ROOT / "src" / "materials" / "penn"
rng = np.random.default_rng(1910)


def fbm(n, octaves=5):
    # Seamless fbm: tile each random grid 3x3, resize, keep the middle tile.
    out = np.zeros((n, n))
    for o in range(octaves):
        k = 3 * 2**o
        g = np.tile(rng.random((k, k)), (3, 3))
        img = Image.fromarray((g * 255).astype(np.uint8)).resize((3*n, 3*n), Image.BICUBIC)
        out += (np.asarray(img, float)[n:2*n, n:2*n] / 255 - .5) / 2**o
    return out


def save(img, name, surf="stone"):
    rgb = np.clip(img, 0, 255).astype(np.uint8)
    (ROOT / "shots" / "tex").mkdir(parents=True, exist_ok=True)
    Image.fromarray(rgb).save(ROOT / "shots" / "tex" / f"{name}.png")
    tex = vtf.VTF(N, N, fmt=vtf.ImageFormats.RGB888)
    tex.get().copy_from(np.dstack([rgb, np.full((N, N), 255, np.uint8)]).tobytes(), vtf.ImageFormats.RGBA8888)
    tex.compute_mipmaps()
    MAT.mkdir(parents=True, exist_ok=True)
    with open(MAT / f"{name}.vtf", "wb") as f:
        tex.save(f)
    (MAT / f"{name}.vmt").write_text('"LightmappedGeneric"\n{\n\t"$basetexture" "penn/%s"\n\t"$surfaceprop" "%s"\n}\n'
                                     % (name, surf), encoding="ascii", newline="\n")
    print("wrote", name)


def pits(img, count, tone):
    # Travertine voids: small dark elongated pits along the bedding.
    y, x = np.mgrid[0:N, 0:N]
    for _ in range(count):
        cx, cy = rng.integers(0, N, 2)
        rx, ry = rng.uniform(2, 7), rng.uniform(0.8, 1.8)
        d = ((x - cx + N/2) % N - N/2)**2 / rx**2 + ((y - cy + N/2) % N - N/2)**2 / ry**2
        img[d < 1] *= tone
    return img


TRAV = np.array([122, 112, 98], float)   # session 5: photos read mid-grey, darker than 150
yy, xx = np.mgrid[0:N, 0:N]
bed = np.sin(yy / N * 2*np.pi * 18 + fbm(N, 4) * 6)

# Ashlar: 4 courses x 2 blocks per tile, half-block offset, thin light joints, horizontal bedding.
img = np.zeros((N, N, 3))
ch, bw = N // 4, N // 2
for c in range(4):
    off = (bw // 2) * (c % 2)
    for b in range(3):
        x0, x1 = max(0, b*bw - off), min(N, (b+1)*bw - off)
        if x1 > x0:
            img[c*ch:(c+1)*ch, x0:x1] = TRAV * (1 + rng.uniform(-.05, .05)) * [1, 1 + rng.uniform(-.02, .02), 1 + rng.uniform(-.04, .02)]
img *= (1 + fbm(N, 6) * 0.10 + bed * 0.025)[..., None]
img = pits(img, 260, 0.78)
for c in range(4):
    img[c*ch:c*ch+3] = img[c*ch:c*ch+3] * 0.55 + TRAV * 1.1 * 0.45
    off = (bw // 2) * (c % 2)
    for b in range(3):
        x = (b*bw - off) % N
        img[c*ch:(c+1)*ch, x:x+3] = img[c*ch:(c+1)*ch, x:x+3] * 0.55 + TRAV * 1.1 * 0.45
save(img, "travertine_ashlar")

# Plain dressed travertine for trim, entablature and pedestals: no joints.
img = TRAV * 1.05 * (1 + fbm(N, 6) * 0.08 + bed * 0.02)[..., None]
save(pits(img, 160, 0.8), "travertine")

# Vault: round coffers in octagonal frames on a diagonal lattice (session 5, matching the
# HABS photos), four per tile at the square corners and centre, rosette in each.
PLAS = np.array([170, 160, 144], float)
img = PLAS * (1 + fbm(N, 5) * 0.06)[..., None]
cell = N // 2
u, w = (xx + cell/2) % cell - cell/2, (yy + cell/2) % cell - cell/2
u2, w2 = xx % cell - cell/2, yy % cell - cell/2
pick = np.hypot(u, w) > np.hypot(u2, w2)
u, w = np.where(pick, u2, u), np.where(pick, w2, w)
r = np.hypot(u, w)
octo = np.maximum(np.maximum(abs(u), abs(w)), (abs(u) + abs(w)) / np.sqrt(2))
shade = np.ones_like(r)
shade = np.where(octo < 84, 0.86, shade)              # octagonal frame, first step
shade = np.where(r < 70, 0.62, shade)                 # deep round coffer
shade = np.where((r < 70) & (r > 62), 0.78, shade)
shade = np.where((r < 62) & (r > 55), 0.9, shade)
shade = np.where((octo >= 84) & (octo < 90), 1.12, shade)  # lit rib edge
img *= shade[..., None]
img[(r < 70) & (w < -0.3 * r)] *= 0.9                # top lip casts shadow downward
ros = np.clip((16 - r) / 4, 0, 1) * (0.8 + 0.2 * np.cos(np.arctan2(w, u) * 8))
img = img * (1 - ros[..., None]) + PLAS * 1.15 * ros[..., None]
save(img, "vault_coffer", "plaster")

# Floor: 2x2 pale travertine slabs with dark joints.
FL = np.array([168, 160, 146], float)
img = np.zeros((N, N, 3))
for i in range(2):
    for j in range(2):
        img[i*cell:(i+1)*cell, j*cell:(j+1)*cell] = FL * (1 + rng.uniform(-.04, .04))
img *= (1 + fbm(N, 6) * 0.08 + bed * 0.015)[..., None]
img = pits(img, 120, 0.85)
for k in (0, cell):
    img[k:k+2] *= 0.6
    img[:, k:k+2] *= 0.6
save(img, "floor_travertine")

# Shopfront (session 10): bronze frame, dark sign band on top, transom lights, three tall
# plate-glass panes over a low bronze stall riser. One tile spans a 30 x 18 ft front.
BR = np.array([78, 62, 40], float)
img = BR * (1 + fbm(N, 4) * 0.08)[..., None]
GL = np.array([210, 200, 170], float)
def pane(y0, y1, x0, x1, tone):
    g = np.linspace(1.05, 0.85, y1 - y0)[:, None, None]
    img[y0:y1, x0:x1] = GL * tone * g
img[20:84, 16:N-16] = np.array([30, 26, 20], float)        # sign band
for k in range(3):
    x0 = 24 + k * (N - 48) // 3
    x1 = x0 + (N - 48) // 3 - 12
    pane(100, 150, x0, x1, 0.95)                             # transom
    pane(162, 440, x0, x1, 1.0)                              # plate glass
img[440:N] = BR * 0.8
# The tile spans one 45 ft bay along the wall; the 30 ft front fills its middle two thirds.
front = np.asarray(Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((N * 2 // 3, N)), float)
img = BR * 0.7 * np.ones((N, N, 3))
img[:, N // 6:N // 6 + N * 2 // 3] = front
save(img, "shopfront", "metal")

# Session 15, Seventh Avenue: granite sidewalk flags (4x4 per tile) and grey asphalt.
SWK = np.array([150, 148, 142], float)
img = np.zeros((N, N, 3))
c4 = N // 4
for i in range(4):
    for j in range(4):
        img[i*c4:(i+1)*c4, j*c4:(j+1)*c4] = SWK * (1 + rng.uniform(-.05, .05))
img *= (1 + fbm(N, 6) * 0.12)[..., None]
for k in range(0, N, c4):
    img[k:k+3] *= 0.55
    img[:, k:k+3] *= 0.55
save(img, "sidewalk", "concrete")
img = np.array([70, 70, 72], float) * (1 + fbm(N, 6) * 0.18 + (rng.random((N, N)) - .5) * 0.12)[..., None]
save(img, "asphalt", "concrete")

# Session 19, train concourse roof: pale wired glass in a dark steel glazing grid (8 x 4 panes per
# tile, heavier bars every second row), after the HABS concourse photos. Low texlight in lights.rad.
CG = np.array([196, 204, 206], float)
img = CG * (1 + fbm(N, 5) * 0.06)[..., None]
img *= np.linspace(1.04, 0.94, N)[:, None, None]
ST = np.array([38, 40, 42], float)
for k in range(0, N, N // 8):
    img[:, k:k + 6] = ST
for k in range(0, N, N // 4):
    w = 12 if (k // (N // 4)) % 2 == 0 else 6
    img[k:k + w] = ST
save(img, "conc_glass", "glass")

# Session 44, restaurant rooms after the 1910 booklet plates: dark oak wainscot, one tile = 8 x 8 ft
# (FACEUV in build_vmf.py), two raised panels per tile between stiles and rails; plain oak for
# pilasters and cap rails; a silvered mirror (plain grey base, env_cubemap does the work).
OAK = np.array([92, 58, 34], float)
grain = np.sin(xx / N * 2*np.pi * 3 + fbm(N, 5) * 9 + yy / N * 0.0) * 0.5 + fbm(N, 6) * 0.6
wood = OAK * (1 + grain * 0.12)[..., None]
save(wood.copy(), "wood_plain", "wood")
vg = np.sin(yy / N * 2*np.pi * 2 + fbm(N, 5) * 9) * 0.5 + fbm(N, 6) * 0.6   # vertical grain in the panels
img = OAK * 0.92 * (1 + vg * 0.12)[..., None]
rail, stile, bev = N // 8, N // 16, N // 40
img[:rail] = wood[:rail]
img[N - rail:] = wood[N - rail:]
for x0 in (0, N // 2 - stile, N - stile):
    img[:, x0:x0 + 2 * stile if x0 == N // 2 - stile else x0 + stile] = wood[:, x0:x0 + 2 * stile if x0 == N // 2 - stile else x0 + stile]
for px0 in (stile, N // 2 + stile):                    # raised field: lit top/left bevel, shaded bottom/right
    px1 = px0 + N // 2 - 2 * stile
    img[rail:rail + bev, px0:px1] *= 1.25
    img[N - rail - bev:N - rail, px0:px1] *= 0.6
    img[rail:N - rail, px0:px0 + bev] *= 1.15
    img[rail:N - rail, px1 - bev:px1] *= 0.7
img[N // 2 - 2:N // 2 + 2] *= 1.0
save(img, "wood_panel", "wood")
img = np.array([150, 152, 150], float) * (1 + fbm(N, 6) * 0.03)[..., None]
img[:6] *= 0.5
img[-6:] *= 0.5
save(img, "mirror", "glass")
(MAT / "mirror.vmt").write_text('"LightmappedGeneric"\n{\n\t"$basetexture" "penn/mirror"\n\t"$color" "[0.35 0.35 0.35]"\n'
                                '\t"$envmap" "env_cubemap"\n\t"$envmaptint" "[0.8 0.8 0.78]"\n\t"$surfaceprop" "glass"\n}\n',
                                encoding="ascii", newline="\n")

# Session 45, after compare_dining.jpg: the booklet plates show light walls above the wainscot and a
# deep ceiling of square coffers. Cream plaster for the restaurant walls; one coffer per tile
# (10 x 10 ft, FACEUV in build_vmf.py): a light grid of ribs, three stepped mouldings going in,
# the recess shaded darker toward its far edges and a small rosette in the middle.
PLASTER = np.array([200, 194, 178], float)   # session 46: cooler, read yellow under the warm lights
img = PLASTER * (1 + fbm(N, 6) * 0.04)[..., None]
save(img, "plaster", "plaster")
img = PLASTER * (1 + fbm(N, 6) * 0.04)[..., None]
d = np.minimum(np.minimum(xx, N - 1 - xx), np.minimum(yy, N - 1 - yy))      # distance in from the tile edge
rib, step = 40, 18
for k, tone in enumerate((0.82, 0.70, 0.60)):
    ring = (d >= rib + k * step) & (d < rib + (k + 1) * step)
    lit = (yy < xx) & (yy < N - 1 - xx) | (xx < yy) & (xx < N - 1 - yy)    # upper/left faces catch the light
    img[ring] *= np.where(lit[ring], tone + 0.12, tone - 0.08)[:, None]
inner = d >= rib + 3 * step
img[inner] *= 0.55 + 0.25 * ((d[inner] - (rib + 3 * step)) / (N / 2 - rib - 3 * step))[:, None]
r = np.hypot(xx - N / 2, yy - N / 2)
img[r < 34] = PLASTER * 0.95
img[(r > 22) & (r < 26)] *= 0.7
save(img, "ceiling_coffer", "plaster")

# Session 48: exterior window glass. ext_glass used window_glass (blue pane grid) darkened; seen
# from the street it read as a blue lattice. Plain dark slate with a faint vertical sheen instead.
img = np.array([34, 37, 42], float) * (1 + fbm(N, 6) * 0.06 - yy / N * 0.15)[..., None]
save(img, "ext_glass", "glass")
(MAT / "ext_glass.vmt").write_text('"LightmappedGeneric"\n{\n\t"$basetexture" "penn/ext_glass"\n'
                                   '\t"$envmap" "env_cubemap"\n\t"$envmaptint" "[0.3 0.3 0.3]"\n\t"$surfaceprop" "glass"\n}\n',
                                   encoding="ascii", newline="\n")

# Moving trains (2026-12-13): the inside of each coach and its vestibule doors are func_tracktrain /
# func_door brushes, unlit so the cars read as lit inside wherever the train is (lightmaps stay where
# vrad baked them). car_wall and car_door are mapped once over their height (build_vmf.py car_uv).
UNLIT_CAR = '"UnlitGeneric"\n{\n\t"$basetexture" "penn/%s"\n\t"$surfaceprop" "%s"\n}\n'


def save_unlit(img, name, surf):
    save(img, name, surf)
    (MAT / f"{name}.vmt").write_text(UNLIT_CAR % (name, surf), encoding="ascii", newline="\n")


def rows(spec):
    """N x N image from (v0, v1, rgb) bands over the height, top first, with a little grain."""
    img = np.zeros((N, N, 3))
    for v0, v1, c in spec:
        img[int(v0 * N):int(v1 * N)] = c
    return img + fbm(N, 4)[..., None] * 8


# 1910 coach: mahogany wainscot, dark window band with brass rails, green plush seat backs, cream
# clerestory ceiling, linoleum floor, varnished wooden vestibule doors with a window.
save_unlit(rows([(0, .06, (196, 170, 120)), (.06, .10, (150, 112, 48)), (.10, .42, (30, 34, 40)),
                 (.42, .46, (150, 112, 48)), (.46, .70, (46, 78, 52)), (.70, 1, (92, 46, 26))]), "car_wall", "wood")
save_unlit(rows([(0, 1, (88, 62, 44))]), "car_floor", "wood")
save_unlit(rows([(0, .4, (226, 214, 180)), (.4, .6, (248, 236, 200)), (.6, 1, (226, 214, 180))]), "car_ceil", "wood")
save_unlit(rows([(0, .05, (70, 36, 20)), (.05, .40, (28, 32, 38)), (.40, .45, (70, 36, 20)), (.45, 1, (104, 54, 30))]),
           "car_door", "wood")
save_unlit(rows([(0, .15, (58, 92, 62)), (.15, 1, (46, 78, 52))]), "car_seat", "carpet")   # green plush seats
