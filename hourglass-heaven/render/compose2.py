"""Heavenly overlay: halo and rays behind the art (never over the chambers), the glass highlights, bloom, sparkles.
Writes overlay-up.png, overlay-down.png and a preview of the widget at 3 moments of the minute.
Usage: python compose2.py RENDERDIR OUTDIR SAND_HEX"""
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


hole = capsules()
keep_out = 1 - hole

# 1. behind: a halo of warm light and soft rays, centred on the neck
cx, cyy = 0.5 * W, (holes["top"]["cy"] + holes["bottom"]["cy"]) / 2 * H
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
r = np.hypot(xx - cx, yy - cyy) / (0.62 * W)
th = np.arctan2(yy - cyy, xx - cx)
rnd = np.random.default_rng(7)
rays = np.zeros_like(r)
for k, ph, wgt in zip(rnd.integers(5, 14, 6), rnd.uniform(0, 6.28, 6), rnd.uniform(0.4, 1.0, 6)):
    rays += wgt * (0.5 + 0.5 * np.cos(k * th + ph)) ** 6
rays = rays / rays.max()
halo = np.clip(1 - r, 0, 1) ** 2.4 * float(E("HALO", "0.55")) + np.clip(1 - r / 1.25, 0, 1) ** 1.5 * rays * float(E("RAYS", "0.28"))
ring = np.exp(-((r - 0.62) / 0.035) ** 2) * float(E("HALORING", "0.22"))       # a thin halo ring
ga = np.clip(halo + ring, 0, 1)[..., None] * keep_out
gcol = np.array([1.0, 0.93, 0.8], np.float32)
pm = gcol * ga
a = ga.copy()

# 2. the art over it, with glass highlights from pass B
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

# 3. bloom from what shines
lum = 0.2126 * A[..., 0] + 0.7152 * A[..., 1] + 0.0722 * A[..., 2]
src_glow = (A[..., :3] * A[..., 3:4]) * (lum > float(E("BT", "0.82")))[..., None]
glow = blur(src_glow, W / 110) * float(E("B1", "0.8")) + blur(src_glow, W / 35) * float(E("B2", "0.6"))
pm = pm + glow
a = np.maximum(a, np.clip(glow.max(axis=2, keepdims=True), 0, 1))

# 4. sparkles floating around, not over the chambers
sp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(sp)
rs = random.Random(11)
for _ in range(int(E("SPARKS", "70"))):
    ang, rad = rs.uniform(0, 2 * math.pi), rs.uniform(0.25, 0.95) * 0.5 * W * 1.15
    x, y = cx + rad * math.cos(ang), cyy + rad * math.sin(ang) * 1.35
    if not (0 <= x < W and 0 <= y < H) or hole[int(y), int(x), 0] > 0:
        continue
    s = rs.uniform(0.6, 1.8) * W / 600
    al = rs.uniform(0.35, 0.95)
    d.ellipse([x - s, y - s, x + s, y + s], fill=(255, 246, 225, int(255 * al)))
spa = np.asarray(sp.filter(ImageFilter.GaussianBlur(0.6 * W / 600))).astype(np.float32) / 255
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
side = np.concatenate([over[y0:y1, c0 + 5:c0 + 10], over[y0:y1, c0 - 10:c0 - 5]], axis=1)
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


def sky():
    t = np.linspace(0, 1, H)[:, None, None]
    s = np.linspace(-1, 1, W)[None, :, None]
    top, mid, bot = np.array([8, 11, 30]), np.array([30, 28, 72]), np.array([14, 11, 30])
    g = np.where(t < 0.5, top + (mid - top) * (t / 0.5), mid + (bot - mid) * ((t - 0.5) / 0.5))
    g = g * (1 - 0.35 * s ** 2)
    return Image.fromarray(np.clip(g, 0, 255).astype(np.uint8)).convert("RGBA")


def frame(e):
    base = sky()
    layer = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(layer)
    for name, f in (("top", 1 - e), ("bottom", e)):
        hl = holes[name]
        w, h = hl["w"] * W, hl["h"] * H
        x0, y0 = hl["cx"] * W - w / 2, hl["cy"] * H - h / 2
        d.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=w / 2, fill=(118, 118, 128, 61))
        if f > 0.002:
            fh = max(h * f, 1)
            d.rounded_rectangle([x0, y0 + h - fh, x0 + w, y0 + h], radius=min(w / 2, fh / 2), fill=SAND + (255,))
    base.alpha_composite(layer)
    base.alpha_composite(img)
    return base.convert("RGB")


shots = [frame(e) for e in (0.08, 0.45, 0.9)]
sheet = Image.new("RGB", (W * 3 + 40, H), (4, 4, 8))
for i, s in enumerate(shots):
    sheet.paste(s, (i * (W + 20), 0))
sheet.save(os.path.join(outdir, "preview.png"))
frame(0.45).save(os.path.join(outdir, "preview-one.png"))
print("preview written")
