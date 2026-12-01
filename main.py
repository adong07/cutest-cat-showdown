#!/usr/bin/env python3
"""Cutest Cat Picture Showdown - deterministic procedural entry.

Writes one 1024x1024 PNG to $MAKEFUN_OUTPUT_DIR/entry.png (default /output).
Python 3.13 standard library only, no network, no clock, no randomness:
two runs produce byte-identical output.

Scene (a fresh angle, not another box-yawn): a tiny ginger kitten
peeking over a soft cream blanket at golden hour, one paw up,
a small butterfly resting on its ear. Cat fills the frame; background
is a calm warm gradient with a soft sun glow. Judge criteria aimed at:
cuteness at a glance, one clear idea, clean warm light/colour.
"""
import os
import struct
import sys
import zlib
from math import sqrt

W = H = 1024

# ---- palette -------------------------------------------------------------
CREAM = (255, 243, 224)
PEACH = (255, 214, 170)
GOLD = (255, 183, 102)
FUR = (232, 163, 76)        # ginger
FUR_DARK = (205, 128, 43)
FUR_LIGHT = (248, 205, 140)
EAR_INNER = (244, 164, 150)
NOSE = (232, 120, 130)
EYE_BROWN = (74, 46, 26)
EYE_AMBER = (176, 110, 32)
BLANKET = (250, 238, 214)
BLANKET_SHADOW = (232, 205, 165)
YARN = (214, 90, 90)
LEAF = (120, 170, 90)


def clamp(v):
    return 0 if v < 0 else (255 if v > 255 else v)


class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)

    def blend(self, x, y, color, alpha):
        if x < 0 or x >= self.w or y < 0 or y >= self.h or alpha <= 0:
            return
        i = (y * self.w + x) * 3
        if alpha >= 1:
            self.px[i], self.px[i + 1], self.px[i + 2] = color
            return
        inv = 1.0 - alpha
        self.px[i] = clamp(int(self.px[i] * inv + color[0] * alpha))
        self.px[i + 1] = clamp(int(self.px[i + 1] * inv + color[1] * alpha))
        self.px[i + 2] = clamp(int(self.px[i + 2] * inv + color[2] * alpha))

    def ellipse(self, cx, cy, rx, ry, color, soft=1.5):
        """Filled ellipse with a soft anti-aliased edge."""
        x0 = max(0, int(cx - rx - 2))
        x1 = min(self.w - 1, int(cx + rx + 2))
        y0 = max(0, int(cy - ry - 2))
        y1 = min(self.h - 1, int(cy + ry + 2))
        for y in range(y0, y1 + 1):
            dy = (y - cy) / ry
            for x in range(x0, x1 + 1):
                dx = (x - cx) / rx
                d = dx * dx + dy * dy
                if d >= 1.15:
                    continue
                if d <= 1.0:
                    a = 1.0
                else:
                    a = max(0.0, 1.0 - (sqrt(d) - 1.0) / 0.07)
                self.blend(x, y, color, a)

    def triangle(self, p1, p2, p3, color):
        (x1, y1), (x2, y2), (x3, y3) = p1, p2, p3
        x0 = max(0, int(min(x1, x2, x3)))
        x1b = min(self.w - 1, int(max(x1, x2, x3)))
        y0 = max(0, int(min(y1, y2, y3)))
        y1b = min(self.h - 1, int(max(y1, y2, y3)))
        den = (y2 - y3) * (x1 - x3) + (x3 - x2) * (y1 - y3)
        if den == 0:
            return
        for y in range(y0, y1b + 1):
            for x in range(x0, x1b + 1):
                a = ((y2 - y3) * (x - x3) + (x3 - x2) * (y - y3)) / den
                b = ((y3 - y1) * (x - x3) + (x1 - x3) * (y - y3)) / den
                c = 1 - a - b
                if a >= 0 and b >= 0 and c >= 0:
                    self.blend(x, y, color, 1.0)

    def disc(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def line(self, x1, y1, x2, y2, color, width=3):
        steps = int(max(abs(x2 - x1), abs(y2 - y1))) * 2 + 1
        r = width / 2.0
        for i in range(steps + 1):
            t = i / steps
            x = int(x1 + (x2 - x1) * t)
            y = int(y1 + (y2 - y1) * t)
            self.ellipse(x, y, r, r, color, soft=0.5)

    def stripe(self, cx, cy, rx, ry, color):
        self.ellipse(cx, cy, rx, ry, color)


def png_bytes(canvas):
    def chunk(kind, data):
        c = struct.pack(">I", len(data)) + kind + data
        return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)
        raw += canvas.px[y * stride:(y + 1) * stride]
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + chunk(b"IEND", b"")
    )


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    c = Canvas(W, H)

    # ---- warm golden-hour background: vertical gradient + sun glow ----
    for y in range(H):
        t = y / (H - 1)
        # cream -> peach -> soft gold, warmer toward the bottom
        r = int(255 - 18 * t)
        g = int(244 - 62 * t)
        b = int(226 - 78 * t)
        i = y * W * 3
        c.px[i:i + W * 3] = bytes((r, g, b)) * W
    # soft sun glow, top right
    for yy in range(0, 520):
        for xx in range(560, W):
            d = sqrt((xx - 830) ** 2 + (yy - 190) ** 2) / 420.0
            if d < 1:
                a = (1 - d) * 0.35
                c.blend(xx, yy, (255, 236, 190), a)

    # ---- blanket the kitten peeks over (bottom third, soft curve) ----
    for y in range(690, H):
        # top edge dips in the middle so the kitten sits in a hollow
        edge = 760 + int(46 * ((512 - abs(y - 512)) / 512.0)) if False else None
        c.px[y * W * 3:(y + 1) * W * 3] = bytes(BLANKET) * W
    # blanket top edge: a gentle scallop, drawn as overlapping discs
    for cx in range(0, W + 1, 96):
        c.ellipse(cx, 712, 62, 34, BLANKET)
    c.ellipse(512, 730, 260, 26, BLANKET_SHADOW)
    # blanket stitch dashes
    for x in range(40, W - 40, 64):
        c.ellipse(x, 768, 14, 5, (214, 178, 132))

    # ---- kitten: body hinted behind blanket, head big and centred ----
    # ears (behind head)
    c.triangle((330, 330), (390, 150), (470, 320), FUR)
    c.triangle((654, 330), (594, 150), (514, 320), FUR)
    c.triangle((360, 300), (395, 190), (445, 295), EAR_INNER)
    c.triangle((624, 300), (589, 190), (539, 295), EAR_INNER)
    # head
    c.ellipse(512, 480, 235, 215, FUR)
    # cheeks / muzzle (lighter)
    c.ellipse(512, 560, 150, 105, FUR_LIGHT)
    c.ellipse(512, 585, 105, 70, CREAM)
    # forehead tabby stripes
    for (sx, sy, rx, ry) in [(430, 300, 16, 42), (512, 285, 16, 46), (594, 300, 16, 42)]:
        c.stripe(sx, sy, rx, ry, FUR_DARK)
    # cheek stripes
    c.stripe(310, 480, 34, 12, FUR_DARK)
    c.stripe(714, 480, 34, 12, FUR_DARK)

    # ---- eyes: big, amber, looking up-left, with highlights ----
    for ex in (415, 609):
        c.ellipse(ex, 470, 52, 58, (255, 255, 255))
        c.ellipse(ex, 472, 38, 44, EYE_AMBER)
        c.ellipse(ex - 4, 474, 22, 28, EYE_BROWN)
        c.ellipse(ex - 12, 458, 10, 12, (255, 255, 255))
        c.ellipse(ex + 6, 488, 5, 6, (255, 255, 255))
    # ---- nose, mouth, whiskers ----
    c.triangle((492, 545), (532, 545), (512, 568), NOSE)
    c.ellipse(512, 572, 8, 6, (190, 90, 100))
    # little "w" mouth
    c.line(512, 575, 488, 592, (150, 80, 70), 4)
    c.line(512, 575, 536, 592, (150, 80, 70), 4)
    whisker = (120, 110, 100)
    for (x1, y1, x2, y2) in [
        (380, 545, 210, 515), (380, 565, 215, 565), (380, 585, 220, 615),
        (644, 545, 814, 515), (644, 565, 809, 565), (644, 585, 804, 615),
    ]:
        c.line(x1, y1, x2, y2, whisker, 3)

    # ---- one paw up over the blanket, pink pads ----
    c.ellipse(400, 712, 62, 46, FUR)
    c.ellipse(400, 712, 62, 46, FUR_LIGHT)
    c.ellipse(385, 704, 14, 16, (240, 150, 150))
    c.ellipse(408, 698, 14, 16, (240, 150, 150))
    c.ellipse(397, 722, 18, 12, (240, 150, 150))
    # yarn ball beside the paw
    c.disc(625, 770, 52, YARN)
    c.ellipse(625, 770, 52, 52, (232, 120, 120))
    for dy in (-28, 0, 28):
        c.line(580, 770 + dy, 670, 770 + dy - 12, (180, 60, 60), 3)
    c.line(625, 770, 700, 825, (180, 60, 60), 3)

    # ---- tiny butterfly on the right ear ----
    bx, by = 610, 175
    c.ellipse(bx - 22, by - 10, 22, 14, (255, 220, 130))
    c.ellipse(bx + 22, by - 10, 22, 14, (255, 220, 130))
    c.ellipse(bx - 16, by + 12, 16, 11, (255, 200, 110))
    c.ellipse(bx + 16, by + 12, 16, 11, (255, 200, 110))
    c.ellipse(bx, by, 4, 12, (90, 70, 60))

    data = png_bytes(c)
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print(f"wrote {path} {len(data)} bytes", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
