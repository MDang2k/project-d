"""Makes the 24 ground textures of the terrain and vegetation spec (docs/superpowers/specs/maps/terrain-vegetation-design.md s2, s7)
from the designer's swatches in .superpowers/vehicle-ref/vegetation/ground_NN_*.webp.

  python tools/ground_textures.py <name ...|all> [--draft]

A swatch is 1024 px. Repeated as it is, its pattern shows, and Terrain3D's own cure (detiling: turned copies) leaves pale streaks where two
copies meet, because it keeps the higher, so brighter, pixel of both. So each texture is quilted here: 2048 px, twice as wide as the swatch,
made of pieces of it (moved, turned, mirrored) that are cut along the path where they differ least. Leave Terrain3D's detiling at 0.

Packed for Terrain3D, 2048 px: <name>_albedo_height.png (colour, alpha = height, 1 is high) and <name>_normal_rough.png (OpenGL normal,
alpha = roughness). In Godot both must stay plain colour textures with mipmaps: the "normal map" import flag would drop the alpha.

--draft: writes into .superpowers/ground-build/ instead of assets/textures/ground/, with pictures of each ground to look at:
two by two tiles lit by the sun, and the ground as a standing player sees it.

The height comes from brightness (dark gaps are low), which is a guess; "bump" sets how strong it is.
"""
import glob, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ROOT, ".superpowers", "vehicle-ref", "vegetation")
N = 1024  # a swatch; the texture is 2 N

# metres: what the swatch covers; the texture covers twice that (see tile). pieces: "lines" keeps rows of the swatch in place and only moves
# pieces along them, "no" repeats the swatch (regular paving). bump: metres between low and high. rough: roughness of the highest and lowest places.
# puddles: smooth and grey places below this limit are water. plates: flat concrete with holes. weeds_up: green stands on the surface.
# ruts: bare earth lies lower than grass. tint: the mean colour, moved towards the painted plants. paint: size of the brush dabs. coarse: share of the height that comes from big shapes (stones, furrows) instead of fine detail. even: how much of the uneven light goes.
GROUNDS = {
    "ground_00_meadow": dict(paint=2.5, metres=2, tint="6C7236", bump=.030, rough=(.95, .90)),
    "ground_01_worn_grass": dict(paint=2.5, metres=2, tint="746B46", bump=.022, rough=(.95, .90)),
    "ground_02_conifer_floor": dict(metres=2, bump=.018, rough=(.95, .90)),
    "ground_03_broadleaf_floor": dict(metres=2, bump=.022, rough=(.85, .92)),
    "ground_04_packed_earth": dict(metres=2, bump=.012, rough=(.95, .95)),
    "ground_05_mud": dict(metres=2, bump=.035, rough=(.62, .50), coarse=.6, puddles=.052, hide_edges=True),
    "ground_06_pebbles": dict(metres=2, bump=.030, rough=(.72, .95), coarse=.6),
    "ground_07_quarry_rock": dict(metres=4, bump=.045, rough=(.82, .95), coarse=.6),
    "ground_08_asphalt": dict(metres=4, bump=.018, rough=(.88, .95)),
    "ground_09_cobbles": dict(pieces="no", metres=2, bump=.025, rough=(.70, .95), coarse=.6),
    "ground_10_gravel": dict(metres=2, bump=.035, rough=(.82, .95), coarse=.6),
    "ground_11_concrete_slabs": dict(pieces="no", metres=4, bump=.040, rough=(.88, .95), even=0, plates=True),
    "ground_12_raked_sand": dict(paint=2.5, pieces="lines", metres=4, bump=.020, rough=(.95, .95), weeds_up=True),
    "ground_13_rubble": dict(metres=2, bump=.045, rough=(.88, .95), coarse=.6),
    "ground_14_farm_track": dict(paint=2.5, pieces="lines", metres=4, tint="747042", bump=.070, rough=(.95, .92), even=0, ruts=True),
    "ground_15_scorched": dict(metres=2, bump=.018, rough=(.95, .85)),
    "ground_16_autumn_leaves": dict(metres=2, bump=.025, rough=(.78, .92)),
    "ground_17_frost_grass": dict(paint=2.5, metres=2, bump=.030, rough=(.60, .88)),
    "ground_18_tall_grass": dict(paint=2.5, metres=2, tint="6A663A", bump=.040, rough=(.95, .90)),
    "ground_19_wild_field": dict(paint=2.5, pieces="lines", metres=2, bump=.040, rough=(.95, .92)),
    "ground_20_reed_bed": dict(metres=2, bump=.030, rough=(.75, .50), puddles=.068),
    "ground_21_bramble": dict(metres=2, bump=.040, rough=(.75, .92)),
    "ground_22_fern_floor": dict(metres=2, bump=.040, rough=(.80, .92)),
    "ground_23_tilled_soil": dict(pieces="lines", metres=2, bump=.060, rough=(.95, .95), coarse=.7, even=0),
}


def blur(a, s):
    return nd.gaussian_filter(a, s, mode="wrap")


def norm(a, lo=1, hi=99):
    p, q = np.percentile(a, (lo, hi))
    return np.clip((a - p) / max(q - p, 1e-6), 0, 1)


def hide_edges(c):
    """The weeds of this swatch stand only along its border, so they would draw a grid. Lay the swatch's own middle over the border."""
    moved = np.roll(c, (N // 2, N // 2), (0, 1)); y, x = np.mgrid[:N, :N]
    edge = np.minimum(np.minimum(x, N - 1 - x), np.minimum(y, N - 1 - y)).astype(float)
    wobble = blur(np.random.default_rng(5).standard_normal((N, N)), 22); wobble *= 45 / np.abs(wobble).max()
    k = np.clip((edge + wobble * np.clip(edge / 60, 0, 1) - 120) / 36, 0, 1)[..., None]; k = k * k * (3 - 2 * k)
    return c * k + moved * (1 - k)


def tile(name):
    """Metres one texture covers."""
    return 2 * GROUNDS[name]["metres"]


def cut(e):
    """Cheapest path down a strip of errors (rows, across): the column of the path in each row."""
    cost = e.copy()
    for k in range(1, len(e)):
        a = np.pad(cost[k - 1], 1, constant_values=np.inf); cost[k] += np.minimum(np.minimum(a[:-2], a[1:-1]), a[2:])
    path = np.empty(len(e), int); path[-1] = cost[-1].argmin()
    for k in range(len(e) - 2, -1, -1):
        lo = max(path[k + 1] - 1, 0); path[k] = lo + cost[k, lo:path[k + 1] + 2].argmin()
    return path


def quilt(c, pieces, seed):
    """Image quilting (Efros and Freeman 2001) that also closes around the edges: 2N x 2N out of pieces of the swatch c."""
    if pieces == "no":
        return np.tile(c, (2, 2, 1))
    rng = np.random.default_rng(seed); step, over = 256, 112; P = step + over; count = 2 * N // step; out = np.zeros((2 * N, 2 * N, 3)); rows = np.arange(P)[:, None]; across = np.arange(over)

    def piece(y, x, t):
        a = c[np.ix_((np.arange(P) + y) % N, (np.arange(P) + x) % N)]
        a = a[:, ::-1] if t & 4 else a
        return np.rot90(a, t & 3)

    for i in range(count):
        for j in range(count):
            at = np.ix_((np.arange(P) + i * step) % (2 * N), (np.arange(P) + j * step) % (2 * N)); old = out[at]
            sides = [k for k, on in enumerate((j > 0, j == count - 1, i > 0, i == count - 1)) if on]  # left, right, top, bottom
            strip = lambda a, k: (a[:, :over], a[:, -over:], a[:over].swapaxes(0, 1), a[-over:].swapaxes(0, 1))[k]
            best = None
            for _ in range(90 if sides else 1):
                y, x = rng.integers(0, N, 2); t = int(rng.integers(0, 8))
                if pieces == "lines":
                    y, t = i * step % N, 4 * (t & 1)
                new = piece(y, x, t); d = sum(((strip(new, k)[::4, ::4] - strip(old, k)[::4, ::4]) ** 2).mean() for k in sides)
                if best is None or d < best[0]:
                    best = d, new
            new = best[1]; m = np.ones((P, P))
            for k in sides:
                a, b = strip(new, k), strip(old, k); path = cut(((a - b) ** 2).sum(2) + .03 * np.maximum(a, b).mean(2) ** 2)[:, None]  # rather through dark gaps
                strip(m, k)[:] *= (across > path) if k in (0, 2) else (across <= path)
            m = nd.gaussian_filter(m, .9)[..., None]; out[at] = new * m + old * (1 - m)
    return out


def painted(c, r):
    """Kuwahara filter with eight round brushes: every pixel takes the colour of its calmest side, which turns photo grain into dabs."""
    lum = c @ (.30, .59, .11); q = r * .45; mean = np.dstack([blur(c[..., k], q) for k in range(3)]); var = np.maximum(blur(lum ** 2, q) - blur(lum, q) ** 2, 0)
    total = out = 0
    for k in range(8):
        o = tuple(int(round(r * .7 * f(k * np.pi / 4))) for f in (np.sin, np.cos)); w = 1 / (np.roll(var, o, (0, 1)) + 2e-5) ** 4
        out = out + np.roll(mean, o, (0, 1)) * w[..., None]; total = total + w
    return out / total[..., None]


def make(name):
    """Returns the colour+height and normal+roughness pictures of one ground, as float arrays 0..1."""
    g = dict(pieces="free", paint=4, tint="", coarse=.4, even=.6, puddles=0, hide_edges=False, plates=False, weeds_up=False, ruts=False) | GROUNDS[name]
    c = np.asarray(Image.open(os.path.join(REF, name + ".webp")).convert("RGB").resize((N, N), Image.LANCZOS)) / 255.0
    if g["hide_edges"]:
        c = hide_edges(c)
    c = quilt(c, g["pieces"], int(name[7:9])); raw = c  # the puddles are found by their lack of grain, which the paint filter takes away everywhere
    if g["paint"]:
        c = painted(c, g["paint"])
    if g["tint"]:  # nearer to the colour of the plants that stand on it
        c = np.clip(c * (np.array([int(g["tint"][k:k + 2], 16) for k in (0, 2, 4)]) / 255 / c.mean((0, 1))), 0, 1)
    lum = c @ (.30, .59, .11)
    low = blur(lum, 130); c = np.clip(c * (1 + g["even"] * (lum.mean() / low - 1))[..., None], 0, 1); lum = c @ (.30, .59, .11)

    if g["weeds_up"]:
        weed = np.clip((np.median(lum) - .13 - blur(lum, 2)) / .06, 0, 1); lum = lum * (1 - weed) + (np.median(lum) + .06) * weed
    big = norm(blur(lum, 9) - blur(lum, 90)); fine = norm(blur(lum, 1.6) - blur(lum, 14))
    h = norm(g["coarse"] * big + (1 - g["coarse"]) * fine, .5, 99.5)
    if g["plates"]:
        top = np.clip((blur(lum - 1.5 * np.maximum(c[..., 1] - c[..., 2], 0), 2.5) - .24) / .12, 0, 1); h = top * (.85 + .15 * h) + (1 - top) * .3 * h
    if g["ruts"]:
        h = .45 * h + .55 * norm(blur(c[..., 1] - c[..., 0], 14))
    rough = g["rough"][1] + (g["rough"][0] - g["rough"][1]) * h
    if g["puddles"]:  # they lie flat and low, and shine
        grain = raw @ (.30, .59, .11); stir = np.sqrt(blur((grain - blur(grain, 2)) ** 2, 7)) + .3 * np.maximum(blur(raw[..., 0] - raw[..., 2], 7), 0)
        wet = np.clip((g["puddles"] - stir) / .012 + .5, 0, 1); h = h * (1 - wet) + .12 * wet; rough = rough * (1 - wet) + .12 * wet
    px = g["metres"] / N; s = blur(h, .8) * g["bump"] / px
    dx = (np.roll(s, -1, 1) - np.roll(s, 1, 1)) / 2; dy = (np.roll(s, -1, 0) - np.roll(s, 1, 0)) / 2  # dy: down the picture
    n = np.dstack((-dx, dy, np.ones_like(s))); n /= np.linalg.norm(n, axis=2, keepdims=True)
    return np.dstack((c, h)), np.dstack((n * .5 + .5, rough))


def save(a, path):
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8), "RGBA").save(path)


# ---- pictures to look at

SUN = np.array((-.45, .40, .80)) / np.linalg.norm((-.45, .40, .80))


def lit(ah, nr, u, v, eye, sun=SUN):
    """Colour of the ground at texture places u, v (0..1 = one tile) seen from direction eye (x right, y up the picture, z up)."""
    M = ah.shape[0]; i = (v * M).astype(int) % M, (u * M).astype(int) % M; a, b = ah[i], nr[i]; n = b[..., :3] * 2 - 1
    half = sun + eye; half = half / np.linalg.norm(half, axis=-1, keepdims=True); p = 2 / np.maximum(b[..., 3], .05) ** 4
    shine = np.clip((n * half).sum(-1), 0, 1) ** p * (p + 2) * .012
    return a[..., :3] ** 2.2 * (1.05 * np.clip(n @ sun, 0, 1) + .32)[..., None] + np.minimum(shine, .8)[..., None] * .5


def screen(a):
    return Image.fromarray((np.clip(a, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8))


def from_above(ah, nr, size, tiles=2):
    k = 3; t = (np.arange(size * k) + .5) / (size * k) * tiles; u, v = np.meshgrid(t, t)
    a = lit(ah, nr, u, v, np.array((0., 0, 1))); return screen(a.reshape(size, k, size, k, 3).mean((1, 3)))


def from_eyes(ah, nr, metres, w, h, k=4):
    """A standing player's view, 1.65 m up, looking a little down."""
    x, y = np.meshgrid(((np.arange(w * k) + .5) / (w * k) - .5) * 1.5, (.5 - (np.arange(h * k) + .5) / (h * k)) * 1.5 * h / w)
    t = np.radians(-28); d = np.dstack((x, np.cos(t) - y * np.sin(t), np.sin(t) + y * np.cos(t))); d /= np.linalg.norm(d, axis=2, keepdims=True)
    far = np.where(d[..., 2] < -.02, 1.65 / np.maximum(-d[..., 2], .02), 1e3); gx, gy = d[..., 0] * far, d[..., 1] * far
    a = lit(ah, nr, gx / metres + .3, -gy / metres, -d); a[d[..., 2] >= -.02] = (.62, .68, .74)
    return screen(a.reshape(h, k, w, k, 3).mean((1, 3)))


def main(argv):
    draft = "--draft" in argv; names = [a for a in argv if not a.startswith("--")]; names = list(GROUNDS) if names == ["all"] else names
    bad = [n for n in names if n not in GROUNDS]
    if bad or not names:
        sys.exit(f"unknown ground {bad}; one of: {', '.join(GROUNDS)}")
    out = os.path.join(ROOT, *((".superpowers", "ground-build") if draft else ("assets", "textures", "ground"))); os.makedirs(out, exist_ok=True)
    for name in names:
        ah, nr = make(name); save(ah, os.path.join(out, name + "_albedo_height.png")); save(nr, os.path.join(out, name + "_normal_rough.png"))
        if name == "ground_23_tilled_soil" and not draft:  # plain 2 x 2 m copies for the soil of the vegetable rows: a model's normal map loses its alpha in Godot
            for part, what in ((ah, "albedo"), (nr, "normal")):
                Image.fromarray((np.clip(part[:N, :N, :3], 0, 1) * 255 + .5).astype(np.uint8)).save(os.path.join(ROOT, "assets", "textures", "vegetation", f"soil_tilled_{what}.png"))
        c, g = ah[..., :3].mean((0, 1)) * 255, GROUNDS[name]
        print(f"GROUND {name}: {tile(name)} m, mean #{''.join('%02X' % int(v) for v in c)}, height mean {ah[..., 3].mean():.2f}, "
              f"steepest 1% {np.degrees(np.arccos(np.percentile(nr[..., 2] * 2 - 1, 1))):.0f} deg, shiny {(nr[..., 3] < .3).mean():.1%}", flush=True)
        if draft:
            sheet = Image.new("RGB", (400 + 6 + 400 + 6 + 711, 400), (20, 20, 20))
            gray = Image.fromarray((ah[..., 3] * 255).astype(np.uint8)).convert("RGB").resize((200, 200)); sheet.paste(gray, (0, 0))
            sheet.paste(Image.fromarray((nr[..., 3] * 255).astype(np.uint8)).convert("RGB").resize((200, 200)), (200, 0))
            sheet.paste(Image.fromarray((ah[..., :3] * 255).astype(np.uint8)).resize((200, 200)), (0, 200)); sheet.paste(Image.fromarray((nr[..., :3] * 255).astype(np.uint8)).resize((200, 200)), (200, 200))
            sheet.paste(from_above(ah, nr, 400), (406, 0)); sheet.paste(from_eyes(ah, nr, tile(name), 711, 400), (812, 0))
            ImageDraw.Draw(sheet).text((8, 6), name, fill=(255, 220, 0)); sheet.save(os.path.join(out, name + "_view.png"))
    if draft:
        views = sorted(glob.glob(os.path.join(out, "ground_*_view.png")))
        for k in range(0, len(views), 8):
            pics = [Image.open(v).resize((1015, 267), Image.LANCZOS) for v in views[k:k + 8]]; sheet = Image.new("RGB", (2 * 1015 + 10, 4 * 277))
            for i, p in enumerate(pics):
                sheet.paste(p, (i % 2 * 1025, i // 2 * 277))
            sheet.save(os.path.join(out, f"_sheet_{k // 8 + 1}.png"))


if __name__ == "__main__":
    main(sys.argv[1:])
