#!/usr/bin/env python3
"""Cutest Cat Photo Contest entry.

Draws an original ginger-kitten illustration entirely with the Python
standard library (no external assets, no network, no PIL) and writes it
as a PNG. Rendering happens at 2x and is box-downscaled for smooth,
anti-aliased edges. The PNG encoder is hand-written with zlib+struct.
"""

import math
import os
import struct
import zlib

W = H = 1024
SS = 2  # supersampling factor


def hx(s):
    return (int(s[1:3], 16), int(s[3:5], 16), int(s[5:7], 16))


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.buf = bytearray(w * h * 3)

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(math.ceil(x0)))
        x1 = min(self.w - 1, int(math.floor(x1)))
        if x1 < x0:
            return
        start = (y * self.w + x0) * 3
        n = x1 - x0 + 1
        self.buf[start:start + n * 3] = bytes(color) * n

    def vgradient(self, top, bottom):
        for y in range(self.h):
            t = y / (self.h - 1)
            c = tuple(round(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
            start = y * self.w * 3
            self.buf[start:start + self.w * 3] = bytes(c) * self.w

    def ellipse(self, cx, cy, rx, ry, color, angle=0.0):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        ca, sa = math.cos(angle), math.sin(angle)
        ext = math.sqrt((rx * ca) ** 2 + (ry * sa) ** 2)
        exty = math.sqrt((rx * sa) ** 2 + (ry * ca) ** 2)
        y0 = max(0, int(cy - exty))
        y1 = min(self.h - 1, int(cy + exty) + 1)
        # (u/rx)^2 + (v/ry)^2 <= 1 with u = dx*ca + dy*sa, v = -dx*sa + dy*ca
        A = (ca / rx) ** 2 + (sa / ry) ** 2
        for y in range(y0, y1 + 1):
            dy = y + 0.5 - cy
            B = 2 * dy * (ca * sa / rx ** 2 - sa * ca / ry ** 2)
            C = (dy * sa / rx) ** 2 + (dy * ca / ry) ** 2 - 1
            disc = B * B - 4 * A * C
            if disc < 0:
                continue
            root = math.sqrt(disc)
            self._span(y, cx + (-B - root) / (2 * A), cx + (-B + root) / (2 * A), color)

    def polygon(self, pts, color):
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        y0 = max(0, int(min(ys)))
        y1 = min(self.h - 1, int(max(ys)) + 1)
        n = len(pts)
        for y in range(y0, y1 + 1):
            yc = y + 0.5
            xs = []
            for i in range(n):
                x1, yy1 = pts[i]
                x2, yy2 = pts[(i + 1) % n]
                if (yy1 <= yc < yy2) or (yy2 <= yc < yy1):
                    xs.append(x1 + (yc - yy1) * (x2 - x1) / (yy2 - yy1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(y, xs[i], xs[i + 1], color)

    def thick_path(self, pts, radius, color):
        """Stroke a polyline by stamping discs along it."""
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            dist = math.hypot(x2 - x1, y2 - y1)
            steps = max(1, int(dist / max(1.0, radius * 0.5)))
            for i in range(steps + 1):
                t = i / steps
                self.ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                             radius, radius, color)


def bezier(p0, p1, p2, p3=None, steps=40):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        if p3 is None:
            x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t ** 2 * p2[0]
            y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t ** 2 * p2[1]
        else:
            x = ((1 - t) ** 3 * p0[0] + 3 * (1 - t) ** 2 * t * p1[0]
                 + 3 * (1 - t) * t ** 2 * p2[0] + t ** 3 * p3[0])
            y = ((1 - t) ** 3 * p0[1] + 3 * (1 - t) ** 2 * t * p1[1]
                 + 3 * (1 - t) * t ** 2 * p2[1] + t ** 3 * p3[1])
        pts.append((x, y))
    return pts


def heart(cx, cy, s, color, cv):
    pts = (bezier((cx, cy + 0.85 * s), (cx - 1.25 * s, cy - 0.05 * s),
                  (cx - 0.62 * s, cy - 0.95 * s), (cx, cy - 0.38 * s))
           + bezier((cx, cy - 0.38 * s), (cx + 0.62 * s, cy - 0.95 * s),
                    (cx + 1.25 * s, cy - 0.05 * s), (cx, cy + 0.85 * s)))
    cv.polygon(pts, color)


def sparkle(cx, cy, s, color, cv):
    cv.polygon([(cx, cy - s), (cx + 0.22 * s, cy - 0.22 * s), (cx + s, cy),
                (cx + 0.22 * s, cy + 0.22 * s), (cx, cy + s),
                (cx - 0.22 * s, cy + 0.22 * s), (cx - s, cy),
                (cx - 0.22 * s, cy - 0.22 * s)], color)


def draw():
    cv = Canvas(W * SS, H * SS)
    # palette
    cream_bg, pink_bg = hx("#fff1dc"), hx("#ffd9e4")
    bokeh = hx("#ffe6c8")
    rug, rug_ring = hx("#f7c8d8"), hx("#efaec6")
    fur, fur_dark, fur_deep = hx("#f7a94e"), hx("#e8842c"), hx("#c96a1e")
    outline = hx("#8a4b16")
    cream, white = hx("#fff6e8"), hx("#ffffff")
    pink, pink_soft = hx("#ff8fab"), hx("#ffc2d1")
    blush = hx("#ffb08a")
    ink = hx("#3a2415")
    amber = hx("#b45f06")
    teal, teal_dark = hx("#2ec4b6"), hx("#159a8c")
    gold = hx("#ffc94d")

    # ---- background: warm gradient, bokeh, rug ----
    cv.vgradient(cream_bg, pink_bg)
    for cx, cy, r in [(120, 130, 62), (905, 105, 78), (95, 430, 44),
                      (935, 420, 52), (205, 250, 30), (825, 265, 34),
                      (60, 700, 38), (965, 700, 42)]:
        cv.ellipse(cx, cy, r, r, bokeh)
    cv.ellipse(512, 512, 470, 470, hx("#ffedd2"))  # soft halo behind cat
    cv.ellipse(512, 952, 470, 118, rug)
    cv.ellipse(512, 952, 395, 92, rug_ring)
    cv.ellipse(512, 952, 325, 70, rug)
    cv.ellipse(512, 925, 330, 62, hx("#e79db4"))  # ground shadow

    # floating hearts & sparkles
    heart(128, 300, 34, pink, cv)
    heart(898, 320, 28, pink_soft, cv)
    heart(852, 560, 22, pink, cv)
    heart(150, 575, 20, pink_soft, cv)
    for cx, cy, s in [(215, 150, 26), (800, 150, 30), (905, 500, 22),
                      (105, 480, 20), (700, 90, 20)]:
        sparkle(cx, cy, s, gold, cv)

    # ---- tail curling up on the right ----
    tail = bezier((740, 900), (905, 880), (940, 640), (845, 545), steps=60)
    cv.thick_path(tail, 52, outline)
    cv.thick_path(tail, 44, fur)
    cv.thick_path(tail[-14:], 44, cream)  # cream tip
    for idx in (18, 32, 46):
        px, py = tail[idx]
        tx, ty = tail[idx+2][0]-tail[idx-2][0], tail[idx+2][1]-tail[idx-2][1]
        tl = math.hypot(tx, ty)
        nx, ny = -ty/tl, tx/tl
        cv.thick_path([(px-36*nx, py-36*ny), (px+36*nx, py+36*ny)], 13, fur_dark)

    # ---- body ----
    cv.ellipse(512, 888, 308, 252, outline)
    cv.ellipse(512, 888, 296, 240, fur)
    cv.ellipse(512, 918, 185, 175, cream)  # chest / belly
    # body side stripes
    for sx, sy, ang in [(262, 820, 0.5), (252, 905, 0.25),
                        (762, 820, -0.5), (772, 905, -0.25)]:
        cv.ellipse(sx, sy, 52, 15, fur_dark, angle=ang)

    # ---- ears ----
    for mirror in (1, -1):
        def mx(x):
            return 512 + mirror * (x - 512)
        ear = (bezier((mx(258), 330), (mx(238), 150), (mx(300), 78))
               + bezier((mx(300), 78), (mx(395), 120), (mx(478), 228))
               + [(mx(420), 330)])
        cv.polygon([(512 + (x - 512) * 1.045, 300 + (y - 300) * 1.06) for x, y in ear],
                   outline)
        cv.polygon(ear, fur)
        inner = (bezier((mx(300), 292), (mx(292), 180), (mx(322), 140))
                 + bezier((mx(322), 140), (mx(385), 175), (mx(432), 238))
                 + [(mx(395), 300)])
        cv.polygon(inner, pink_soft)
        inner2 = (bezier((mx(322), 272), (mx(318), 200), (mx(336), 176))
                  + bezier((mx(336), 176), (mx(378), 205), (mx(408), 242))
                  + [(mx(382), 282)])
        cv.polygon(inner2, pink)

    # ---- head ----
    cv.ellipse(512, 468, 342, 308, outline)
    cv.ellipse(512, 468, 330, 296, fur)
    # cheek fluff tufts
    for mirror in (1, -1):
        def mx(x):
            return 512 + mirror * (x - 512)
        cv.polygon([(mx(215), 520), (mx(140), 565), (mx(222), 600),
                    (mx(165), 645), (mx(250), 660)], fur)
    # lighter face mask
    cv.ellipse(512, 545, 258, 205, hx("#fbb96b"))
    # white muzzle
    cv.ellipse(512, 618, 168, 108, cream)
    cv.ellipse(445, 600, 92, 72, cream)
    cv.ellipse(579, 600, 92, 72, cream)

    # forehead tabby stripes
    for x, tilt in [(420, -0.28), (512, 0.0), (604, 0.28)]:
        cv.thick_path(bezier((x, 205), (x + tilt * 60, 262), (x + tilt * 30, 318)),
                      15, fur_dark)
    for x, tilt in [(330, -0.5), (694, 0.5)]:
        cv.thick_path(bezier((x, 255), (x + tilt * 55, 300), (x + tilt * 25, 345)),
                      13, fur_dark)
    # cheek stripes
    for mirror in (1, -1):
        def mx(x):
            return 512 + mirror * (x - 512)
        cv.thick_path(bezier((mx(228), 500), (mx(290), 512), (mx(330), 505)), 11, fur_dark)
        cv.thick_path(bezier((mx(240), 560), (mx(298), 565), (mx(332), 555)), 11, fur_dark)

    # blush
    cv.ellipse(300, 608, 58, 34, blush, angle=0.25)
    cv.ellipse(724, 608, 58, 34, blush, angle=-0.25)

    # ---- eyes: big, glossy, amber ----
    for cx in (388, 636):
        cv.ellipse(cx, 478, 62, 78, white)
        cv.ellipse(cx, 482, 54, 70, amber)
        cv.ellipse(cx, 486, 44, 60, hx("#7a3c05"))
        cv.ellipse(cx, 490, 34, 50, ink)
        cv.ellipse(cx - 16, 452, 17, 24, white)       # main highlight
        cv.ellipse(cx + 18, 522, 9, 12, white)        # bounce light
        cv.ellipse(cx + 20, 448, 6, 8, hx("#ffe9b8"))
        # upper lash line
        cv.thick_path(bezier((cx - 58, 462), (cx - 20, 402), (cx + 34, 404),
                             (cx + 60, 458), steps=36), 9, ink)
        cv.thick_path([(cx + (-58 if cx < 512 else 58), 462),
                       (cx + (-80 if cx < 512 else 80), 438)], 8, ink)
    # soft brows
    cv.thick_path(bezier((338, 382), (388, 362), (438, 380)), 8, fur_deep)
    cv.thick_path(bezier((586, 380), (636, 362), (686, 382)), 8, fur_deep)

    # ---- nose, mouth, tongue ----
    nose = (bezier((478, 584), (512, 572), (546, 584))
            + bezier((546, 584), (540, 612), (512, 622))
            + bezier((512, 622), (484, 612), (478, 584)))
    cv.polygon(nose, hx("#ff7d9c"))
    cv.ellipse(498, 590, 12, 6, hx("#ffb3c6"), angle=-0.4)
    cv.thick_path(bezier((512, 620), (512, 638), (492, 652), (468, 646), steps=30),
                  7, ink)
    cv.thick_path(bezier((512, 620), (512, 638), (532, 652), (556, 646), steps=30),
                  7, ink)
    cv.ellipse(512, 668, 30, 24, pink)  # tiny tongue peeking out
    cv.thick_path([(512, 652), (512, 680)], 4, hx("#e85d84"))

    # whiskers
    for mirror in (1, -1):
        def mx(x):
            return 512 + mirror * (x - 512)
        for y1, y2 in [(585, 560), (612, 612), (638, 662)]:
            cv.thick_path(bezier((mx(360), y1), (mx(255), (y1 + y2) / 2),
                                 (mx(150), y2), steps=30), 4, white)
            cv.thick_path(bezier((mx(360), y1 + 5), (mx(255), (y1 + y2) / 2 + 5),
                                 (mx(150), y2 + 5), steps=30), 2, hx("#d99a5b"))

    # ---- flower tucked by the left ear ----
    fx, fy = 268, 205
    for k in range(5):
        a = -math.pi / 2 + k * 2 * math.pi / 5
        cv.ellipse(fx + 34 * math.cos(a), fy + 34 * math.sin(a), 30, 21,
                   pink, angle=a)
    cv.ellipse(fx, fy, 19, 19, gold)
    cv.ellipse(fx - 5, fy - 5, 6, 6, hx("#ffe29a"))

    # ---- collar + bell ----
    cv.thick_path(bezier((352, 742), (452, 806), (572, 806), (672, 742), steps=48),
                  21, teal)
    cv.thick_path(bezier((352, 742), (452, 806), (572, 806), (672, 742), steps=48),
                  8, teal_dark)
    cv.ellipse(512, 812, 30, 30, outline)
    cv.ellipse(512, 812, 26, 26, gold)
    cv.thick_path([(490, 820), (534, 820)], 5, hx("#c98f1b"))
    cv.ellipse(512, 830, 6, 6, hx("#8a5f0e"))
    cv.ellipse(501, 798, 8, 6, hx("#fff0bd"), angle=-0.5)

    # ---- paws: one down, one raised in a wave ----
    cv.ellipse(330, 958, 98, 58, outline)
    cv.ellipse(330, 958, 88, 50, fur)
    cv.ellipse(330, 966, 62, 36, cream)
    for dx in (-38, 0, 38):
        cv.thick_path([(330 + dx, 938), (330 + dx, 962)], 5, fur_deep)
    # raised arm + paw
    arm = bezier((700, 860), (800, 790), (838, 690), (826, 600), steps=48)
    cv.thick_path(arm, 56, outline)
    cv.thick_path(arm, 47, fur)
    _px, _py = arm[28]
    _tx, _ty = arm[30][0]-arm[26][0], arm[30][1]-arm[26][1]
    _tl = math.hypot(_tx, _ty)
    cv.thick_path([(_px+38*_ty/_tl, _py-38*_tx/_tl),
                   (_px-38*_ty/_tl, _py+38*_tx/_tl)], 12, fur_dark)  # arm stripe
    cv.ellipse(822, 552, 76, 88, outline, angle=0.22)
    cv.ellipse(822, 552, 67, 79, fur, angle=0.22)
    cv.ellipse(822, 578, 40, 44, pink_soft, angle=0.22)   # main pad
    for dx, dy in [(-42, 500), (-14, 482), (16, 482), (44, 502)]:
        cv.ellipse(822 + dx, dy, 15, 19, pink_soft)       # toe beans

    # ---- yarn ball + loose string ----
    yx, yy, yr = 168, 872, 92
    cv.thick_path(bezier((240, 920), (360, 965), (470, 930), (560, 968), steps=48),
                  6, teal_dark)
    cv.ellipse(yx, yy, yr + 7, yr + 7, outline)
    cv.ellipse(yx, yy, yr, yr, teal)
    for dy, bow in [(-52, 26), (-18, 34), (18, 34), (52, 26)]:
        half = math.sqrt(max(1.0, yr * yr - dy * dy)) - 6
        cv.thick_path(bezier((yx - half, yy + dy), (yx, yy + dy + bow),
                             (yx + half, yy + dy), steps=36), 7, teal_dark)
    for dx, bow in [(-46, -24), (0, -30), (46, -24)]:
        half = math.sqrt(max(1.0, yr * yr - dx * dx)) - 6
        cv.thick_path(bezier((yx + dx, yy - half), (yx + dx + bow, yy),
                             (yx + dx, yy + half), steps=36), 6, teal_dark)
    cv.ellipse(yx - 34, yy - 42, 26, 15, hx("#8fe8dd"), angle=-0.6)

    return cv


def downscale(cv):
    """Box-downscale the supersampled canvas to W x H RGB rows."""
    rows = []
    w2 = cv.w
    buf = cv.buf
    for y in range(H):
        row = bytearray(W * 3)
        base0 = (2 * y) * w2 * 3
        base1 = (2 * y + 1) * w2 * 3
        for x in range(W):
            i0 = base0 + 6 * x
            i1 = base1 + 6 * x
            o = 3 * x
            row[o] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3] + 2) >> 2
            row[o + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4] + 2) >> 2
            row[o + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5] + 2) >> 2
        rows.append(bytes(row))
    return rows


def write_png(path, rows):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + row for row in rows)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    out_dir = os.environ.get("OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), downscale(draw()))


if __name__ == "__main__":
    main()
