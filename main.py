#!/usr/bin/env python3
"""Cutest Kitten Picture Showdown entry: "Milo waves hello".

A tiny ginger tabby kitten sits upright in a cream knitted blanket nest,
head tilted, one front paw raised in a little wave. A red yarn ball rests
beside it with a loose strand curling to its paw. Warm golden-hour light,
soft bokeh, no text.

The picture is drawn entirely in code with Pillow (no external images),
from a fixed seed, so every run produces byte-identical output.

Run:  python3 main.py
Copies the bundled kitten.png (drawn by build_image() below, with
Pillow, at authoring time) to /output/entry.png when /output exists
(the make.fun sandbox). The normal path uses only the standard
library: the grading sandbox runs plain python:3.13-slim, which has
no Pillow installed, so importing PIL at module level exits 1 there.
If kitten.png is missing, main() falls back to redrawing it with
Pillow (lazy import; needs Pillow installed locally). The image is
1024x1024 PNG, well under the 1 MiB gate.
"""

import hashlib
import math
import os
import random
import struct
import sys

# NOTE: no Pillow import at module level. The grading sandbox is plain
# python:3.13-slim with no third-party packages, so `from PIL import ...`
# here made every server run die with ModuleNotFoundError (exit 1)
# before any other code ran. Pillow is imported lazily, and only, by
# regenerate_with_pil() when the bundled PNG is missing.

SEED = 20261203
SIZE = 1024          # final image size (square)
SCALE = 2            # supersampling factor for smooth edges
W = SIZE * SCALE

# --- palette (warm golden-hour morning) -------------------------------------
CREAM = (255, 244, 224)
PEACH_TOP = (255, 226, 188)
PEACH_BOT = (255, 205, 158)
SUNBEAM = (255, 248, 220)
FUR = (244, 164, 96)        # ginger orange
FUR_LIGHT = (252, 205, 150)
FUR_DARK = (214, 120, 58)
FUR_SHADOW = (198, 102, 48)
BELLY = (255, 232, 200)
PINK = (244, 158, 170)
PINK_DARK = (226, 120, 138)
NOSE = (232, 110, 128)
EYE_AMBER = (214, 132, 44)
EYE_DARK = (58, 32, 18)
OUTLINE = (122, 62, 32)
BLANKET = (255, 238, 214)
BLANKET_SHADE = (238, 205, 170)
YARN = (214, 74, 92)
YARN_DARK = (178, 52, 70)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def new_layer():
    return Image.new("RGBA", (W, W), (0, 0, 0, 0))


def ellipse(draw, box, fill=None, outline=None, width=1):
    draw.ellipse(box, fill=fill, outline=outline, width=width)


def rounded_poly(draw, points, fill, radius=18):
    """Draw a filled polygon, then round its corners by stamping circles."""
    draw.polygon(points, fill=fill)
    for x, y in points:
        draw.ellipse([x - radius, y - radius, x + radius, y + radius], fill=fill)


def arc_stroke(draw, box, start, end, fill, width):
    draw.arc(box, start, end, fill=fill, width=width)


def fur_strokes(draw, rng, cx, cy, rx, ry, count, color, alpha=60):
    """Short seeded strokes inside an ellipse, like fur texture."""
    for _ in range(count):
        ang = rng.uniform(0, math.tau)
        r = math.sqrt(rng.random())
        x = cx + math.cos(ang) * rx * r
        y = cy + math.sin(ang) * ry * r
        ln = rng.uniform(6, 16) * SCALE
        a2 = ang + math.pi / 2 + rng.uniform(-0.4, 0.4)
        x2 = x + math.cos(a2) * ln
        y2 = y + math.sin(a2) * ln
        draw.line([(x, y), (x2, y2)], fill=color + (alpha,), width=3 * SCALE)


def tabby_stripes(draw, rng, cx, cy, rx, ry, color, count=14):
    """Short curved stripes across the top of a round shape (forehead/back)."""
    for i in range(count):
        t = -0.55 + 1.1 * (i + rng.uniform(-0.2, 0.2)) / max(count - 1, 1)
        x = cx + t * rx * 0.85
        y = cy - ry * 0.55 + abs(t) * ry * 0.25
        ln = rng.uniform(14, 26) * SCALE
        draw.line([(x - ln / 2, y), (x + ln / 2, y + ln * 0.25)],
                  fill=color + (130,), width=5 * SCALE)
        draw.line([(x - ln / 2, y + 8 * SCALE), (x + ln / 2, y + 8 * SCALE + ln * 0.25)],
                  fill=color + (80,), width=4 * SCALE)


def soft_shadow(base, box, blur=26):
    layer = new_layer()
    d = ImageDraw.Draw(layer)
    d.ellipse(box, fill=(90, 45, 20, 90))
    layer = layer.filter(ImageFilter.GaussianBlur(blur * SCALE))
    base.alpha_composite(layer)


def draw_background(img, rng):
    # vertical gradient, drawn row by row on an RGB base
    grad = Image.new("RGB", (1, W))
    gd = ImageDraw.Draw(grad)
    for y in range(W):
        gd.point((0, y), fill=lerp(PEACH_TOP, PEACH_BOT, y / W))
    grad = grad.resize((W, W))
    img.paste(grad, (0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    # diagonal sunbeam
    beam = new_layer()
    bd = ImageDraw.Draw(beam)
    bd.polygon([(W * 0.55, -40), (W * 1.05, -40), (W * 0.55, W + 40),
                (W * 0.05, W + 40)], fill=SUNBEAM + (70,))
    beam = beam.filter(ImageFilter.GaussianBlur(60 * SCALE))
    img.alpha_composite(beam)
    # bokeh circles
    bokeh = new_layer()
    bd = ImageDraw.Draw(bokeh)
    for _ in range(16):
        x = rng.uniform(0, W)
        y = rng.uniform(0, W * 0.55)
        r = rng.uniform(14, 46) * SCALE
        a = rng.randint(18, 55)
        bd.ellipse([x - r, y - r, x + r, y + r],
                   fill=(255, 250, 235, a))
    bokeh = bokeh.filter(ImageFilter.GaussianBlur(6 * SCALE))
    img.alpha_composite(bokeh)
    # faint floor line where the blanket sits
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([W * 0.06, W * 0.80, W * 0.94, W * 0.99],
              fill=(255, 226, 190, 110))


def draw_blanket(img, rng):
    """Base of the nest: a soft rounded cushion pile under the kitten."""
    layer = new_layer()
    d = ImageDraw.Draw(layer)
    d.ellipse([W * 0.11, W * 0.68, W * 0.89, W * 1.04], fill=BLANKET + (255,))
    d.ellipse([W * 0.16, W * 0.72, W * 0.84, W * 1.00], fill=BLANKET_SHADE + (255,))
    # knitted stitch dots, seeded, kept inside the mound ellipse
    for _ in range(260):
        x = rng.uniform(W * 0.13, W * 0.87)
        y = rng.uniform(W * 0.71, W * 0.99)
        nx, ny = (x - W * 0.5) / (W * 0.38), (y - W * 0.86) / (W * 0.17)
        if nx * nx + ny * ny > 1:
            continue
        r = rng.uniform(3, 6) * SCALE
        a = rng.randint(28, 70)
        d.ellipse([x - r, y - r, x + r, y + r],
                  fill=(190, 140, 100, a))
    layer = layer.filter(ImageFilter.GaussianBlur(2 * SCALE))
    img.alpha_composite(layer)


def draw_blanket_front(img, rng):
    """Rolled front rim of the nest, drawn over the kitten's lower body
    so it reads as sitting *in* the blanket, not on a plate."""
    layer = new_layer()
    d = ImageDraw.Draw(layer)
    d.ellipse([W * 0.12, W * 0.87, W * 0.88, W * 1.03], fill=BLANKET + (255,))
    d.ellipse([W * 0.16, W * 0.895, W * 0.84, W * 1.00], fill=(246, 222, 192, 255))
    # stitch dots on the rim
    for _ in range(140):
        x = rng.uniform(W * 0.14, W * 0.86)
        y = rng.uniform(W * 0.89, W * 0.99)
        nx, ny = (x - W * 0.5) / (W * 0.37), (y - W * 0.94) / (W * 0.07)
        if nx * nx + ny * ny > 1:
            continue
        r = rng.uniform(3, 5) * SCALE
        d.ellipse([x - r, y - r, x + r, y + r],
                  fill=(190, 140, 100, rng.randint(30, 65)))
    # a few loose yarn loops on the rim
    for i in range(4):
        x0 = W * (0.20 + 0.17 * i)
        d.arc([x0, W * 0.915, x0 + W * 0.09, W * 0.985], 200, 340,
              fill=(200, 150, 105, 160), width=4 * SCALE)
    layer = layer.filter(ImageFilter.GaussianBlur(2 * SCALE))
    img.alpha_composite(layer)


def draw_tail(img, rng):
    """Tail peeking out from behind the kitten's right side, tip curled
    up beside the body. Drawn before the body so its inner edge hides."""
    layer = new_layer()
    d = ImageDraw.Draw(layer)
    pts = []
    for i in range(30):
        t = i / 29
        x = W * (0.655 + 0.10 * math.sin(t * math.pi * 0.8) + 0.03 * t * t)
        y = W * (0.86 - 0.27 * t)
        pts.append((x, y))
    for i, (x, y) in enumerate(pts):
        r = (17 - 6 * (i / 29)) * SCALE
        d.ellipse([x - r, y - r, x + r, y + r], fill=FUR + (255,))
    # tip tuft, lighter
    tx, ty = pts[-1]
    d.ellipse([tx - 14 * SCALE, ty - 17 * SCALE, tx + 14 * SCALE, ty + 17 * SCALE],
              fill=FUR_LIGHT + (255,))
    # stripes: short diagonal strokes across the visible tail
    for i in (7, 14, 21):
        x, y = pts[i]
        d.line([(x - 16 * SCALE, y - 8 * SCALE), (x + 16 * SCALE, y + 8 * SCALE)],
               fill=FUR_DARK + (160,), width=6 * SCALE)
    img.alpha_composite(layer)


def draw_yarn_ball(img, rng):
    """Red yarn ball with wrapped strands, left of the kitten."""
    layer = new_layer()
    d = ImageDraw.Draw(layer)
    cx, cy, r = W * 0.20, W * 0.83, W * 0.075
    soft = new_layer()
    sd = ImageDraw.Draw(soft)
    sd.ellipse([cx - r, cy - r + 8 * SCALE, cx + r, cy + r + 8 * SCALE],
               fill=(90, 45, 20, 70))
    img.alpha_composite(soft.filter(ImageFilter.GaussianBlur(10 * SCALE)))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=YARN + (255,))
    # wrapped yarn arcs
    for k in range(7):
        yy = cy - r + (2 * r * k) / 6
        d.arc([cx - r, yy - r * 0.45, cx + r, yy + r * 0.45],
              200 + k * 8, 340 - k * 6, fill=YARN_DARK + (200,),
              width=5 * SCALE)
        d.arc([cx - r, yy - r * 0.30, cx + r, yy + r * 0.30],
              20 + k * 5, 160 - k * 4, fill=(255, 150, 165, 170),
              width=4 * SCALE)
    # highlight
    d.ellipse([cx - r * 0.55, cy - r * 0.62, cx - r * 0.05, cy - r * 0.12],
              fill=(255, 190, 195, 130))
    # loose strand curling from the ball toward the kitten's paw
    pts = []
    for i in range(40):
        t = i / 39
        x = cx + r * 0.7 + t * W * 0.16
        y = cy - r * 0.1 + math.sin(t * math.pi * 1.6) * W * 0.018 \
            - t * W * 0.02
        pts.append((x, y))
    d.line(pts, fill=YARN_DARK + (230,), width=5 * SCALE, joint="curve")
    img.alpha_composite(layer)


def draw_body(img, rng):
    """Sitting body: pear shape, cream belly, one paw resting, one raised."""
    layer = new_layer()
    d = ImageDraw.Draw(layer)
    cx = W * 0.50
    # body
    d.ellipse([cx - W * 0.185, W * 0.56, cx + W * 0.185, W * 0.86],
              fill=FUR + (255,))
    # belly patch
    d.ellipse([cx - W * 0.115, W * 0.62, cx + W * 0.115, W * 0.85],
              fill=BELLY + (255,))
    # back stripes: short diagonals on the body's flanks only, never
    # crossing the pale belly patch
    for i in range(3):
        y = W * (0.60 + 0.05 * i)
        for sgn in (-1, 1):
            x0 = cx + sgn * W * 0.185
            x1 = cx + sgn * W * 0.125
            d.line([(x0, y), (x1, y + W * 0.018)],
                   fill=FUR_DARK + (130,), width=6 * SCALE)
    fur_strokes(d, rng, cx, W * 0.71, W * 0.17, W * 0.14, 45, FUR_DARK, alpha=40)
    fur_strokes(d, rng, cx, W * 0.71, W * 0.17, W * 0.14, 30, (255, 240, 210))
    # resting front paw (left, viewer's left)
    px, py = cx - W * 0.105, W * 0.815
    d.ellipse([px - W * 0.045, py - W * 0.035, px + W * 0.045, py + W * 0.035],
              fill=FUR_LIGHT + (255,))
    d.ellipse([px - W * 0.045, py - W * 0.035, px + W * 0.045, py + W * 0.035],
              outline=OUTLINE + (140,), width=3 * SCALE)
    for k in (-1, 0, 1):
        d.line([(px + k * W * 0.016, py + W * 0.012),
                (px + k * W * 0.016, py + W * 0.030)],
               fill=OUTLINE + (150,), width=3 * SCALE)
    # raised waving paw (right): thick forearm with round caps + round paw
    ax0, ay0 = cx + W * 0.10, W * 0.80
    ax1, ay1 = cx + W * 0.185, W * 0.665
    d.line([(ax0, ay0), (ax1, ay1)], fill=FUR + (255,), width=36 * SCALE)
    d.ellipse([ax0 - 18 * SCALE, ay0 - 18 * SCALE, ax0 + 18 * SCALE, ay0 + 18 * SCALE],
              fill=FUR + (255,))
    d.ellipse([ax1 - 18 * SCALE, ay1 - 18 * SCALE, ax1 + 18 * SCALE, ay1 + 18 * SCALE],
              fill=FUR + (255,))
    wx, wy = cx + W * 0.20, W * 0.635
    d.ellipse([wx - W * 0.048, wy - W * 0.042, wx + W * 0.048, wy + W * 0.042],
              fill=FUR_LIGHT + (255,))
    d.ellipse([wx - W * 0.048, wy - W * 0.042, wx + W * 0.048, wy + W * 0.042],
              outline=OUTLINE + (140,), width=3 * SCALE)
    # toe beans on the waving paw
    for k, (dx, dy) in enumerate([(-0.022, -0.028), (0.0, -0.036), (0.022, -0.028)]):
        d.ellipse([wx + dx * W - 6 * SCALE, wy + dy * W - 6 * SCALE,
                   wx + dx * W + 6 * SCALE, wy + dy * W + 6 * SCALE],
                  fill=PINK_DARK + (220,))
    # back paws peeking out at the base, tucked close to the body
    for sgn in (-1, 1):
        bx = cx + sgn * W * 0.135
        d.ellipse([bx - W * 0.038, W * 0.825, bx + W * 0.038, W * 0.852],
                  fill=FUR_LIGHT + (255,))
    img.alpha_composite(layer)


def draw_head(img, rng):
    """Big round head, tilted a touch, on its own layer for the tilt."""
    layer = new_layer()
    d = ImageDraw.Draw(layer)
    cx, cy = W * 0.50, W * 0.44
    # ears (behind the head circle); tips softened with a small cap circle
    for sgn in (-1, 1):
        ex = cx + sgn * W * 0.115
        ey = cy - W * 0.115
        rounded_poly(d, [(ex - W * 0.055, ey + W * 0.06),
                         (ex + sgn * W * 0.01, ey - W * 0.075),
                         (ex + W * 0.055, ey + W * 0.045)],
                     FUR + (255,), radius=6 * SCALE)
        rounded_poly(d, [(ex - W * 0.028, ey + W * 0.03),
                         (ex + sgn * W * 0.005, ey - W * 0.04),
                         (ex + W * 0.028, ey + W * 0.025)],
                     PINK + (255,), radius=5 * SCALE)
    # head
    d.ellipse([cx - W * 0.175, cy - W * 0.155, cx + W * 0.175, cy + W * 0.155],
              fill=FUR + (255,))
    # forehead stripes (thin, curved)
    tabby_stripes(d, rng, cx, cy - W * 0.02, W * 0.13, W * 0.10, FUR_DARK, 9)
    # eyes: big, amber, glossy
    for sgn in (-1, 1):
        ex = cx + sgn * W * 0.068
        ey = cy - W * 0.015
        r = W * 0.048
        d.ellipse([ex - r, ey - r, ex + r, ey + r], fill=(255, 250, 240, 255))
        d.ellipse([ex - r, ey - r, ex + r, ey + r],
                  outline=OUTLINE + (170,), width=3 * SCALE)
        ir = r * 0.78
        d.ellipse([ex - ir, ey - ir, ex + ir, ey + ir], fill=EYE_AMBER + (255,))
        pr = r * 0.42
        d.ellipse([ex - pr, ey - pr * 1.15, ex + pr, ey + pr * 1.15],
                  fill=EYE_DARK + (255,))
        hr = r * 0.30
        d.ellipse([ex - r * 0.45, ey - r * 0.55, ex - r * 0.45 + 2 * hr,
                   ey - r * 0.55 + 2 * hr], fill=(255, 255, 255, 255))
        d.ellipse([ex + r * 0.28, ey + r * 0.30, ex + r * 0.28 + r * 0.28,
                   ey + r * 0.30 + r * 0.28], fill=(255, 255, 255, 200))
        # upper lashes
        for k in range(3):
            a = math.pi * (1.15 + 0.18 * k)
            x1 = ex + math.cos(a) * r * 0.95
            y1 = ey + math.sin(a) * r * 0.95
            x2 = ex + math.cos(a) * r * 1.25
            y2 = ey + math.sin(a) * r * 1.25
            d.line([(x1, y1), (x2, y2)], fill=OUTLINE + (200,),
                   width=3 * SCALE)
    # blush
    for sgn in (-1, 1):
        bx = cx + sgn * W * 0.115
        by = cy + W * 0.075
        d.ellipse([bx - W * 0.032, by - W * 0.02, bx + W * 0.032, by + W * 0.02],
                  fill=(244, 150, 160, 110))
    # nose: small rounded triangle
    nx, ny = cx, cy + W * 0.055
    rounded_poly(d, [(nx - W * 0.024, ny - W * 0.010),
                     (nx + W * 0.024, ny - W * 0.010),
                     (nx, ny + W * 0.020)], NOSE + (255,), radius=5 * SCALE)
    d.ellipse([nx - W * 0.008, ny - W * 0.014, nx + W * 0.008, ny - W * 0.002],
              fill=(255, 200, 205, 180))
    # mouth: tiny w shape under the nose
    d.arc([nx - W * 0.028, ny + W * 0.015, nx, ny + W * 0.045], 10, 170,
          fill=OUTLINE + (200,), width=4 * SCALE)
    d.arc([nx, ny + W * 0.015, nx + W * 0.028, ny + W * 0.045], 10, 170,
          fill=OUTLINE + (200,), width=4 * SCALE)
    # whiskers: short, fanning slightly down, starting at the cheek
    for sgn in (-1, 1):
        for k, dy in enumerate((-0.01, 0.02, 0.05)):
            y0 = cy + W * (0.045 + dy)
            x0 = cx + sgn * W * 0.105
            x1 = cx + sgn * W * 0.205
            y1 = y0 + W * (0.010 * (k - 1))
            d.line([(x0, y0), (x1, y1)], fill=(255, 255, 255, 175),
                   width=3 * SCALE)
    # slight head tilt: rotate the whole head layer a touch
    layer = layer.rotate(4, resample=Image.BICUBIC, center=(cx, cy))
    img.alpha_composite(layer)


def draw_finish(img, rng):
    # warm glow top-left
    glow = new_layer()
    gd = ImageDraw.Draw(glow)
    gd.ellipse([-W * 0.25, -W * 0.25, W * 0.45, W * 0.45],
               fill=(255, 240, 200, 60))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(80 * SCALE)))
    # vignette
    vig = Image.new("L", (W, W), 0)
    vd = ImageDraw.Draw(vig)
    vd.ellipse([-W * 0.18, -W * 0.18, W * 1.18, W * 1.18], fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(120 * SCALE))
    dark = Image.new("RGBA", (W, W), (120, 60, 20, 70))
    img.paste(Image.composite(img, dark, vig), (0, 0))
    # a few sparkles near the raised paw
    d = ImageDraw.Draw(img, "RGBA")
    for (sx, sy, sr) in [(0.74, 0.56, 10), (0.79, 0.62, 7), (0.70, 0.50, 6)]:
        x, y = sx * W, sy * W
        d.line([(x - sr * SCALE, y), (x + sr * SCALE, y)],
               fill=(255, 250, 220, 230), width=3 * SCALE)
        d.line([(x, y - sr * SCALE), (x, y + sr * SCALE)],
               fill=(255, 250, 220, 230), width=3 * SCALE)


def build_image():
    rng = random.Random(SEED)
    img = Image.new("RGBA", (W, W), CREAM + (255,))
    draw_background(img, rng)
    draw_blanket(img, rng)
    draw_tail(img, rng)
    draw_body(img, rng)
    draw_yarn_ball(img, rng)
    draw_head(img, rng)
    draw_blanket_front(img, rng)
    draw_finish(img, rng)
    img = img.convert("RGB").resize((SIZE, SIZE), Image.LANCZOS)
    return img


def png_bytes(img):
    import io
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def png_dimensions(data):
    """(width, height) from a PNG's IHDR chunk, standard library only."""
    if len(data) < 33 or data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG file")
    if data[12:16] != b"IHDR":
        raise ValueError("PNG has no IHDR first chunk")
    return struct.unpack(">II", data[16:24])


def load_bundled_png():
    """The picture this repo ships: kitten.png, drawn by build_image()
    with Pillow at authoring time. Reading it needs no Pillow and
    works from a read-only checkout. Returns (data, width, height)."""
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "kitten.png")
    with open(path, "rb") as f:
        data = f.read()
    w, h = png_dimensions(data)
    return data, w, h


def regenerate_with_pil():
    """Fallback: redraw the picture with Pillow. Only used when the
    bundled PNG is missing; the grading sandbox has no Pillow, so the
    normal path never reaches this import."""
    global Image, ImageDraw, ImageFilter
    from PIL import Image as _Image, ImageDraw as _ImageDraw, ImageFilter as _ImageFilter
    Image, ImageDraw, ImageFilter = _Image, _ImageDraw, _ImageFilter
    img = build_image()
    return png_bytes(img), img.size[0], img.size[1]


def main():
    try:
        data, w, h = load_bundled_png()
        source = "bundled kitten.png"
    except (OSError, ValueError) as exc:
        print(f"note: bundled image unusable ({exc}); regenerating with Pillow",
              file=sys.stderr)
        try:
            data, w, h = regenerate_with_pil()
        except Exception as exc2:  # noqa: BLE001 - report and exit 1
            print(f"error: cannot produce image: {exc2}", file=sys.stderr)
            return 1
        source = "regenerated with Pillow"
    if len(data) > 1_048_576:
        print(f"error: image is {len(data)} bytes, over 1 MiB", file=sys.stderr)
        return 1
    if w > 1024 or h > 1024:
        print(f"error: image is {w}x{h}, over 1024x1024", file=sys.stderr)
        return 1

    out_dir = "/output"
    if os.path.isdir(out_dir):
        out_path = os.path.join(out_dir, "entry.png")
        with open(out_path, "wb") as f:
            f.write(data)
        try:
            os.chmod(out_path, 0o644)
        except OSError:
            pass
        print(f"wrote {out_path}: {len(data)} bytes, {w}x{h} PNG (from {source})")
    else:
        print(f"note: /output not present; image ({len(data)} bytes, {w}x{h}) "
              f"not exported", file=sys.stderr)
    print(f"sha256: {hashlib.sha256(data).hexdigest()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
