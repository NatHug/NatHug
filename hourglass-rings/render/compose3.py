"""Clouds and light behind the art (never over the chambers), glass highlights, a little glitter.
Writes overlay-up.png, overlay-down.png, and previews in light and dark mode at 3 moments of the minute.
Usage: python compose3.py RENDERDIR OUTDIR SAND_HEX|auto"""
import json, os, sys, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

src, outdir, sand_hex = sys.argv[1], sys.argv[2], sys.argv[3]
E = os.environ.get
os.makedirs(outdir, exist_ok=True)
A = np.asarray(Image.open(os.path.join(src, "passA.png")).convert("RGBA")).astype(np.float32) / 255
B = np.asarray(Image.open(os.path.join(src, "passB.png")).convert("RGBA")).astype(np.float32) / 255
holes = json.load(open(os.path.join(src, "holes.json")))
H, W = A.shape[:2]


def capsules(pad=0.0):
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    for hl in holes.values():
        w, h = hl["w"] * W + 2 * pad, hl["h"] * H + 2 * pad
        x0, y0 = hl["cx"] * W - w / 2, hl["cy"] * H - h / 2
        d.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=w / 2, fill=255)
    return np.asarray(m).astype(np.float32)[..., None] / 255


def blur(img, r):
    out = np.zeros_like(img)
    for c in range(img.shape[2]):
        ch = Image.fromarray((np.clip(img[..., c], 0, 1) * 255).astype(np.uint8))
        out[..., c] = np.asarray(ch.filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255
    return out


def fbm(seed, octaves=7, base=2.5, gain=0.52):
    rng = np.random.default_rng(seed)
    acc, amp, tot = np.zeros((H, W), np.float32), 1.0, 0.0
    for o in range(octaves):
        cells = base * 2 ** o
        gw, gh = int(cells) + 3, int(cells * H / W) + 3
        g = rng.random((gh, gw)).astype(np.float32)
        img = Image.fromarray((g * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
        acc += amp * np.asarray(img).astype(np.float32) / 255
        tot += amp
        amp *= gain
    return acc / tot


hole = capsules()
keep_out = 1 - hole
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
u, v = xx / W, yy / H

# 1. clouds: a billowing bank below the hourglass and wisps at its sides, fading out at the picture's edges
n1, n2 = fbm(3), fbm(9, base=5)
billow = 0.65 * n1 + 0.35 * (1 - np.abs(2 * n2 - 1))
bank = np.clip((v - 0.62) / 0.3, 0, 1) ** 0.8                 # strong at the bottom
sides = np.clip((np.abs(u - 0.5) - 0.18) / 0.3, 0, 1) * np.clip(1 - np.abs(v - 0.55) / 0.45, 0, 1)
want = np.clip(0.75 * bank + 0.55 * sides + float(E("CLOUDBASE", "0.08")), 0, 1)
dens = billow - (1 - want) * 0.75 - 0.18
ca = np.clip(dens / 0.16, 0, 1)
ca = ca * ca * (3 - 2 * ca)
ex = np.clip(np.minimum(u, 1 - u) / 0.2, 0, 1)
ey = np.clip((1 - v) / 0.1, 0, 1) * np.clip(v / 0.12, 0, 1)
edge = (ex * ex * (3 - 2 * ex)) * (ey * ey * (3 - 2 * ey))
ca = ca * edge
# shade: lit from the upper left
lit = dens - np.roll(np.roll(dens, 6, axis=0), 5, axis=1)
shade = 1 / (1 + np.exp(-lit * 28))
dark, light = np.array([0.78, 0.77, 0.83]), np.array([1.0, 0.985, 0.98])
ccol = dark + (light - dark) * shade[..., None]
ca = ca[..., None] * float(E("CLOUDA", "0.95")) * keep_out
ccol = blur(ccol * ca, 0.8) / np.maximum(blur(ca, 0.8), 1e-3)
ca = blur(ca, 0.8)

cpath = os.path.join(src, "passC.png")
if os.path.exists(cpath) and E("CLOUD2D") != "1":
    C = np.asarray(Image.open(cpath).convert("RGBA").resize((W, H), Image.BICUBIC)).astype(np.float32) / 255
    ca = blur(C[..., 3:4] * edge[..., None], 1.2 * W / 600) * float(E("CLOUDA", "1.0")) * keep_out
    ccol = blur(C[..., :3] * C[..., 3:4], 1.2 * W / 600) / np.maximum(blur(C[..., 3:4], 1.2 * W / 600), 1e-3)
    print("clouds: rendered")

# a soft warm radiance behind the centre
cx, cyy = 0.5 * W, (holes["top"]["cy"] + holes["bottom"]["cy"]) / 2 * H
r = np.hypot(xx - cx, (yy - cyy) * 0.85) / (0.55 * W)
ga = (np.clip(1 - r, 0, 1) ** 2.2 * float(E("HALO", "0.35")))[..., None] * keep_out
gcol = np.array([1.0, 0.94, 0.9], np.float32)

pm = gcol * ga
a = ga.copy()
pm = ccol * ca + pm * (1 - ca)
a = ca + a * (1 - ca)

# 2. the art, with glass highlights from pass B
art_a = A[..., 3:4]
art_pm = A[..., :3] * art_a
brgb, ba = B[..., :3], B[..., 3:4]
m = brgb.max(axis=2, keepdims=True)
ha = np.clip((m - float(E("HT", "0.07"))) * float(E("HG", "1.2")), 0, 1) * ba
hcol = 0.4 + 0.6 * brgb / np.maximum(m, 1e-3)
art_pm = hcol * ha + art_pm * (1 - ha)
art_a = ha + art_a * (1 - ha)
pm = art_pm + pm * (1 - art_a)
a = art_a + a * (1 - art_a)

# 3. a gentle bloom of what shines
lum = 0.2126 * A[..., 0] + 0.7152 * A[..., 1] + 0.0722 * A[..., 2]
src_glow = (A[..., :3] * A[..., 3:4]) * (lum > float(E("BT", "0.93")))[..., None]
glow = blur(src_glow, W / 120) * float(E("B1", "0.4")) + blur(src_glow, W / 40) * float(E("B2", "0.2"))
pm = pm + glow
a = np.maximum(a, np.clip(glow.max(axis=2, keepdims=True), 0, 1))

# 4. a little rose-gold glitter in the air
sp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(sp)
rs = random.Random(11)
for _ in range(int(E("SPARKS", "40"))):
    x, y = rs.uniform(0.05, 0.95) * W, rs.uniform(0.04, 0.7) * H
    if hole[int(y), int(x), 0] > 0:
        continue
    s = rs.uniform(0.6, 1.5) * W / 600
    d.ellipse([x - s, y - s, x + s, y + s], fill=(255, 226, 205, int(255 * rs.uniform(0.4, 0.9))))
spa = np.asarray(sp.filter(ImageFilter.GaussianBlur(0.5 * W / 600))).astype(np.float32) / 255
pm = spa[..., :3] * spa[..., 3:4] + pm * (1 - spa[..., 3:4])
a = spa[..., 3:4] + a * (1 - spa[..., 3:4])

a = np.clip(np.maximum(a, pm.max(axis=2, keepdims=True)), 0, 1)
straight = np.where(a > 1e-4, pm / np.maximum(a, 1e-4), 0)
over = np.concatenate([np.clip(straight, 0, 1), a], axis=2)
img = Image.fromarray((over * 255 + 0.5).astype(np.uint8), "RGBA")
img.save(os.path.join(outdir, "overlay-up.png"), optimize=True)
img.rotate(180).save(os.path.join(outdir, "overlay-down.png"), optimize=True)
print("overlay", img.size, os.path.getsize(os.path.join(outdir, "overlay-up.png")), "bytes")

# the stream's color, and the sand tint that matches it under the glass
hb = holes["bottom"]
y0, y1, c0 = int((hb["cy"] - hb["h"] * 0.3) * H), int((hb["cy"] + hb["h"] * 0.1) * H), W // 2
core = np.median(np.array([A[y, c0 - 3:c0 + 4, :3][A[y, c0 - 3:c0 + 4, :3].sum(1).argmax()] for y in range(y0, y1)]), axis=0)
rows = [y for y in range(y0, y1) if over[y, c0 - 12:c0 + 13, 3].max() < 0.6 or True]
rows = [y for y in range(y0, y1) if np.median(np.concatenate([over[y, c0 + 5:c0 + 10, 3], over[y, c0 - 10:c0 - 5, 3]])) < 0.5]
core = np.median(np.array([A[y, c0 - 3:c0 + 4, :3][A[y, c0 - 3:c0 + 4, :3].sum(1).argmax()] for y in rows]), axis=0)
side = np.concatenate([over[rows, c0 + 5:c0 + 10], over[rows, c0 - 10:c0 - 5]], axis=1)
ag, gc = float(np.median(side[..., 3])), np.median(side[..., :3].reshape(-1, 3), axis=0)
T = np.clip((core - gc * ag) / max(1 - ag, 0.3), 0, 1)
match = "#%02X%02X%02X" % tuple(int(c * 255 + 0.5) for c in T)
print("stream", "#%02X%02X%02X" % tuple(int(c * 255) for c in core), "glass alpha", round(ag, 3), "matching tint", match)
if sand_hex == "auto":
    sand_hex = match


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


SAND = hexrgb(sand_hex)
print("sand", sand_hex)
MESH = {"light": ["#F4EFF2", "#F9F5F6", "#F4EFF2", "#EDE5EC", "#FFFFFF", "#EDE5EC", "#E6DDE6", "#EFE8EE", "#E6DDE6"],
        "dark": ["#14101C", "#1B1626", "#14101C", "#221B30", "#372B49", "#221B30", "#18131F", "#201A2A", "#18131F"]}


def sky(mode):
    c = np.array([hexrgb(h) for h in MESH[mode]], np.float32).reshape(3, 3, 3)
    small = Image.fromarray(c.astype(np.uint8)).resize((W, H), Image.BILINEAR)
    return small.convert("RGBA")


def frame(e, mode):
    base = sky(mode)
    layer = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(layer)
    track = (118, 118, 128, 31 if mode == "light" else 61)
    for name, f in (("top", 1 - e), ("bottom", e)):
        hl = holes[name]
        w, h = hl["w"] * W, hl["h"] * H
        x0, y0 = hl["cx"] * W - w / 2, hl["cy"] * H - h / 2
        d.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=w / 2, fill=track)
        if f > 0.002:
            fh = max(h * f, 1)
            d.rounded_rectangle([x0, y0 + h - fh, x0 + w, y0 + h], radius=min(w / 2, fh / 2), fill=SAND + (255,))
    base.alpha_composite(layer)
    base.alpha_composite(img)
    return base.convert("RGB")


for mode in ("light", "dark"):
    shots = [frame(e, mode) for e in (0.08, 0.45, 0.9)]
    sheet = Image.new("RGB", (W * 3 + 40, H), (128, 128, 128))
    for i, s in enumerate(shots):
        sheet.paste(s, (i * (W + 20), 0))
    sheet.save(os.path.join(outdir, "preview-%s.png" % mode))
frame(0.45, "light").save(os.path.join(outdir, "preview-one.png"))
print("previews written")
