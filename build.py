#!/usr/bin/env python3
"""The World on One Page -- Friday 27 November 2026.

A broadsheet-style one-image summary of the day's world news, drawn entirely
in code: the page is composed as one SVG (masthead, UTC timeline, numbers
strip, 13 illustrated panels, world map, one-liners, date check, footer) and
rendered with cairosvg at 2x, then downscaled to 1024x1024 with Pillow.

Every story was first reported on Friday 27 November 2026 and is carried by
at least two independent sources, named on the page beside each story.
Illustrations are flat editorial scenes in the news-image illustration kit's
grammar -- layered sky / mid / foreground, tinted ground shadows, bold flat
shapes -- each composed fresh here for the day's stories. No image assets.

Run with the kit venv (cairosvg + Pillow):

    ~/workspace/news-image-kit/venv/bin/python build.py

Writes entry.png next to this file, plus scenes.png (the 13 scenes as a
proof sheet) and silhouettes.png (every scene in solid black: the
silhouette test -- a scene must read instantly in black alone).
"""

import math
import os
import random
from xml.sax.saxutils import escape

import cairosvg
from PIL import Image, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))

# ------------------------------------------------------------------ palette
PAPER = "#f7f2e7"   # cream parchment page
PANEL = "#fffdf6"   # panel card
INK = "#1a2332"     # near-black blue ink
BODY = "#343028"    # body text
MUTE = "#605848"    # muted captions
RULE = "#d8cfb8"    # hairline rule
RED = "#b33a2b"     # editorial red
GOLD = "#966c20"    # gold number badges
CHIP_C = "#274b63"  # CONFIRMED chip
CHIP_O = "#6b4e12"  # OFFICIAL chip
CHIP_R = "#7a3b2e"  # REPORTED chip
TINTS = ["#e9e2cd", "#e2e8e2", "#e8e0d6", "#e0e6ec", "#ece4d6", "#e4e9dc"]

FD = "/usr/share/fonts/truetype"


def _font(kind, size):
    paths = {
        "serif": f"{FD}/liberation/LiberationSerif-Regular.ttf",
        "serif_b": f"{FD}/liberation/LiberationSerif-Bold.ttf",
        "serif_i": f"{FD}/liberation/LiberationSerif-Italic.ttf",
        "sans": f"{FD}/liberation/LiberationSans-Regular.ttf",
        "sans_b": f"{FD}/liberation/LiberationSans-Bold.ttf",
    }
    return ImageFont.truetype(paths[kind], int(round(size * 2)))


def _fam(kind):
    return {
        "serif": "Liberation Serif",
        "serif_b": "Liberation Serif",
        "serif_i": "Liberation Serif",
        "sans": "Liberation Sans",
        "sans_b": "Liberation Sans",
    }[kind]


def _wt(kind):
    return "bold" if kind.endswith("_b") else ("italic" if kind.endswith("_i") else "normal")


# text is measured at 2x with PIL, then halved: SVG units are final pixels.
def tw(s, kind, size):
    return _font(kind, size).getlength(s) / 2.0


def wrap(s, kind, size, maxw):
    words, lines, cur = s.split(), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if tw(t, kind, size) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    return lines


# ------------------------------------------------------------------ svg bits
def _f(v):
    return "%.1f" % v


def rect(x, y, w, h, fill, opacity=1.0, stroke=None, sw=1.0):
    s = '<rect x="%s" y="%s" width="%s" height="%s" fill="%s" opacity="%s"' % (
        _f(x), _f(y), _f(w), _f(h), fill, opacity)
    if stroke:
        s += ' stroke="%s" stroke-width="%s"' % (stroke, _f(sw))
    return s + "/>"


def rrect(x, y, w, h, r, fill, opacity=1.0):
    return ('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s" opacity="%s"/>'
            % (_f(x), _f(y), _f(w), _f(h), _f(r), fill, opacity))


def circ(cx, cy, r, fill, opacity=1.0):
    return '<circle cx="%s" cy="%s" r="%s" fill="%s" opacity="%s"/>' % (
        _f(cx), _f(cy), _f(r), fill, opacity)


def ell(cx, cy, rx, ry, fill, opacity=1.0):
    return '<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="%s" opacity="%s"/>' % (
        _f(cx), _f(cy), _f(rx), _f(ry), fill, opacity)


def poly(points, fill, opacity=1.0):
    pts = " ".join("%s,%s" % (_f(x), _f(y)) for x, y in points)
    return '<polygon points="%s" fill="%s" opacity="%s"/>' % (pts, fill, opacity)


def path(d, fill, stroke=None, sw=0, opacity=1.0):
    s = '<path d="%s" fill="%s" opacity="%s"' % (d, fill, opacity)
    if stroke:
        s += (' stroke="%s" stroke-width="%s" stroke-linecap="round"'
              ' stroke-linejoin="round"' % (stroke, sw))
    return s + "/>"


def line(x1, y1, x2, y2, stroke, sw=1.0, opacity=1.0):
    return ('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="%s" stroke-width="%s" '
            'stroke-linecap="round" opacity="%s"/>'
            % (_f(x1), _f(y1), _f(x2), _f(y2), stroke, _f(sw), opacity))


def text(x, y, s, kind, size, fill=INK, anchor="start"):
    return ('<text x="%s" y="%s" text-anchor="%s" font-family="%s" font-size="%s" '
            'font-weight="%s" fill="%s">%s</text>'
            % (_f(x), _f(y), anchor, _fam(kind), _f(size), _wt(kind), fill,
               escape(s)))


def grad(uid, top, bottom):
    return ('<linearGradient id="%s" x1="0" y1="0" x2="0" y2="1">'
            '<stop offset="0" stop-color="%s"/><stop offset="1" stop-color="%s"/>'
            '</linearGradient>' % (uid, top, bottom))


def grad_rect(uid, top, bottom, w=200, h=200):
    return ('<defs>%s</defs><rect width="%d" height="%d" fill="url(#%s)"/>'
            % (grad(uid, top, bottom), w, h, uid))


def shadow(cx, cy, rx, ry, tint, opacity=0.30):
    """Ground shadow: always a tinted color, never black or gray."""
    return ell(cx, cy, rx, ry, tint, opacity)


def person(cx, base_y, h, color=INK):
    """Standing silhouette: round head on a domed-shoulder body."""
    bw = h * 0.21
    head_r = h * 0.115
    shoulder_y = base_y - h * 0.60
    body = ('M%s,%s L%s,%s A%s,%s 0 0 1 %s,%s L%s,%s Z'
            % (_f(cx - bw), _f(base_y), _f(cx - bw), _f(shoulder_y),
               _f(bw), _f(bw), _f(cx + bw), _f(shoulder_y),
               _f(cx + bw), _f(base_y)))
    head_cy = shoulder_y - bw - head_r * 0.55
    return path(body, color) + circ(cx, head_cy, head_r, color)


def seated(cx, table_y, h, color=INK):
    """Seated figure behind a table: head + shoulder dome."""
    bw = h * 0.30
    dome = ('M%s,%s A%s,%s 0 0 1 %s,%s Z'
            % (_f(cx - bw), _f(table_y), _f(bw), _f(bw * 0.92),
               _f(cx + bw), _f(table_y)))
    head_r = h * 0.17
    head_cy = table_y - bw * 0.92 - head_r * 0.62
    return path(dome, color) + circ(cx, head_cy, head_r, color)


def flag(x, y_top, w, h, c1, c2=None):
    """Waving flag on a pole: curved cloth, optional mid band."""
    pole = line(x, y_top - 6, x, y_top + h + 40, INK, 4)
    wave_top = ('M%s,%s C %s,%s %s,%s %s,%s'
                % (_f(x), _f(y_top), _f(x + w * 0.32), _f(y_top - h * 0.22),
                   _f(x + w * 0.68), _f(y_top + h * 0.20), _f(x + w), _f(y_top - h * 0.05)))
    cloth = (wave_top +
             ' C %s,%s %s,%s %s,%s Z'
             % (_f(x + w * 0.68), _f(y_top + h * 0.86), _f(x + w * 0.32),
                _f(y_top + h * 0.52), _f(x), _f(y_top + h * 0.68)))
    out = pole + path(cloth, c1)
    if c2:
        band = ('M%s,%s C %s,%s %s,%s %s,%s C %s,%s %s,%s %s,%s Z'
                % (_f(x), _f(y_top + h * 0.30),
                   _f(x + w * 0.32), _f(y_top + h * 0.10), _f(x + w * 0.68),
                   _f(y_top + h * 0.48), _f(x + w), _f(y_top + h * 0.26),
                   _f(x + w * 0.68), _f(y_top + h * 0.62), _f(x + w * 0.32),
                   _f(y_top + h * 0.66), _f(x), _f(y_top + h * 0.62)))
        out += path(band, c2, opacity=0.9)
    return out


def flame(cx, base, w, h, fill):
    """Single teardrop flame: wide base, S-curved tip."""
    d = ('M%s,%s C %s,%s %s,%s %s,%s C %s,%s %s,%s %s,%s Z'
         % (_f(cx - w / 2), _f(base), _f(cx - w / 2), _f(base - h * 0.45),
            _f(cx - w * 0.16), _f(base - h * 0.60), _f(cx + w * 0.14), _f(base - h),
            _f(cx + w * 0.36), _f(base - h * 0.58), _f(cx + w / 2), _f(base - h * 0.40),
            _f(cx + w / 2), _f(base)))
    return path(d, fill)


def star_points(cx, cy, r_out, r_in, n=12, rot=-90):
    pts = []
    for i in range(n * 2):
        r = r_out if i % 2 == 0 else r_in
        a = math.radians(rot + i * 180.0 / n)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def puffs(cx, cy, r, color, seed=3, spread=2.6, opacity=0.9):
    """Cluster of overlapping circles: smoke / cloud mass."""
    rng = random.Random(seed)
    out = []
    n = 7
    for i in range(n):
        t = i / (n - 1) - 0.5
        px = cx + t * r * spread
        py = cy + rng.uniform(-0.16, 0.16) * r - abs(t) * r * 0.22
        pr = r * rng.uniform(0.62, 1.05) * (1 - abs(t) * 0.25)
        out.append(circ(px, py, pr, color, opacity))
    return "".join(out)


def scene_wrap(inner, uid):
    """A scene is drawn in a 200x200 box; wrap it for placement."""
    return inner

# ------------------------------------------------------------------ scenes
# Every scene is drawn in a 200x200 box, layered back to front
# (sky, far elements, mid, foreground, tinted ground shadow), with 2-5 flat
# colors and colored shadows, never black or gray.

def scene_summit():
    """EU summit: flags, long table, seated leaders."""
    out = [rect(0, 0, 200, 200, "#e9dfc9")]
    out.append(rect(0, 0, 200, 118, "#eee2c8"))
    out.append(rect(0, 118, 200, 82, "#b39c72"))
    out.append(rect(0, 114, 200, 4, "#c8b184"))
    out.append(rect(12, 74, 176, 44, "#e2d2aa"))
    out.append(rect(12, 74, 176, 4, "#cbb384"))
    # three flags: EU blue, German tricolour, French tricolour
    out.append(flag(28, 14, 40, 24, "#2c4a7a"))
    out.append(circ(48, 26, 2.2, "#f2c14e"))
    out.append(circ(40, 21, 1.4, "#f2c14e"))
    out.append(circ(56, 21, 1.4, "#f2c14e"))
    out.append(circ(40, 31, 1.4, "#f2c14e"))
    out.append(circ(56, 31, 1.4, "#f2c14e"))
    out.append(flag(82, 14, 40, 24, "#1a2332", "#b33a2b"))
    out.append(flag(136, 14, 40, 24, "#35507a", "#f7f2e7"))
    out.append(shadow(100, 168, 88, 9, "#7d6440", 0.35))
    out.append(poly([(22, 118), (178, 118), (188, 136), (12, 136)], "#7a4a35"))
    for cx in (48, 100, 152):
        out.append(seated(cx, 122, 62, INK))
    out.append(rect(12, 136, 176, 18, "#5f3826"))
    out.append(rect(12, 136, 176, 4, "#8a5a3b"))
    for cx in (48, 100, 152):
        out.append(rrect(cx - 9, 124, 18, 6, 2, PAPER, 0.95))
    return "".join(out)


def scene_ship():
    """Gulf tanker: grey sea, dome tanks, smoke at the stern, alert flag."""
    out = [grad_rect("sky-ship2", "#dcebf2", "#f6efdd")]
    out.append(circ(168, 30, 15, "#f2c14e", 0.85))
    out.append(puffs(46, 30, 11, "#ffffff", seed=21, opacity=0.95))
    out.append(rect(0, 118, 200, 82, "#2f6f8f"))
    out.append(rect(0, 148, 200, 52, "#27607e"))
    out.append(shadow(100, 156, 82, 8, "#1d4e66", 0.45))
    out.append(poly([(24, 118), (176, 118), (162, 142), (38, 142)], "#22314a"))
    out.append(poly([(38, 142), (162, 142), (156, 150), (44, 150)], RED))
    out.append(rect(24, 113, 152, 5, "#3a4f6e"))
    for i, tx in enumerate((58, 96, 134)):
        out.append(path('M%s,114 A15,10 0 0 1 %s,114 Z' % (_f(tx - 15), _f(tx + 15)), "#d8dee2"))
    out.append(rect(150, 84, 22, 32, "#eef0ea"))
    out.append(rect(150, 84, 22, 6, "#c8553d"))
    out.append(rect(155, 93, 12, 5, INK))
    out.append(rect(160, 72, 4, 12, INK))
    # smoke curling from the stern where the shot hit
    out.append(puffs(34, 96, 12, "#8d99a5", seed=24, opacity=0.9))
    out.append(puffs(22, 82, 9, "#aab4bd", seed=25, opacity=0.85))
    out.append(poly(star_points(34, 108, 13, 6, n=8, rot=-90), "#e2703a"))
    out.append(circ(34, 108, 4, "#f7d774"))
    foam = []
    for fx in range(8, 200, 22):
        foam.append('M%s,164 A11,5 0 0 1 %s,164' % (_f(fx), _f(fx + 22)))
    out.append(path(" ".join(foam), "none", stroke="#dceef5", sw=3, opacity=0.8))
    return "".join(out)


def scene_breach():
    """Cloud breach: dark server room, warning triangle, broken lock."""
    out = [rect(0, 0, 200, 200, "#141d2c")]
    for gx in range(24, 200, 44):
        out.append(line(gx, 12, gx, 188, "#26334a", 1.5))
    for gy in (52, 102, 152):
        out.append(line(12, gy, 188, gy, "#26334a", 1.5))
    # three server racks
    for rx in (22, 82, 142):
        out.append(rect(rx, 44, 36, 118, "#1d2c42"))
        out.append(rect(rx, 44, 36, 5, "#31435e"))
        for ry in (60, 78, 96, 114, 132):
            out.append(rect(rx + 5, ry, 18, 4, "#35b57a" if (ry // 18) % 2 else "#f2c14e"))
            out.append(circ(rx + 30, ry + 2, 2, "#e05a4e"))
    # warning triangle over the middle rack
    out.append(poly([(100, 30), (136, 92), (64, 92)], "#f2c14e"))
    out.append(poly([(100, 42), (126, 84), (74, 84)], "#e8a91c"))
    out.append(rect(97, 56, 6, 18, "#141d2c"))
    out.append(circ(100, 82, 3.5, "#141d2c"))
    # broken padlock at the base
    out.append(rrect(84, 150, 32, 26, 4, "#c8553d"))
    out.append(path('M90,150 A10,10 0 0 1 110,150', "none", stroke="#c8553d", sw=5))
    out.append(line(104, 138, 114, 128, "#c8553d", 5))
    out.append(circ(100, 162, 4, "#f7f2e7"))
    out.append(shadow(100, 180, 70, 7, "#0a1220", 0.5))
    return "".join(out)


def scene_drones():
    """Drone night over Ukraine: five drones, one burst, a pylon."""
    out = [grad_rect("sky-drone", "#1c2438", "#3a2c4c")]
    rng = random.Random(7)
    for _ in range(22):
        out.append(circ(rng.uniform(6, 194), rng.uniform(6, 80),
                        rng.uniform(0.8, 1.8), "#ffffff", 0.7))
    # power pylon silhouette, bottom left
    out.append(poly([(18, 200), (34, 118), (50, 200)], "#141d2c"))
    out.append(line(22, 150, 46, 150, "#141d2c", 4))
    out.append(line(26, 132, 42, 132, "#141d2c", 4))
    out.append(line(34, 118, 34, 108, "#141d2c", 4))
    # city windows, bottom right
    for bx, bw, bh in ((120, 26, 52), (150, 30, 70), (184, 16, 44)):
        out.append(rect(bx, 200 - bh, bw, bh, "#141d2c"))
        for wy in range(200 - bh + 8, 192, 14):
            for wx in range(bx + 5, bx + bw - 4, 9):
                if rng.random() < 0.4:
                    out.append(rect(wx, wy, 3, 4, "#f2c14e", 0.9))
    # five drones: X arms, body, red light
    for dx, dy, s in ((58, 52, 1.0), (100, 34, 1.15), (146, 58, 0.9),
                      (80, 88, 0.8), (128, 96, 0.85)):
        w = 16 * s
        out.append(line(dx - w, dy - w * 0.5, dx + w, dy + w * 0.5, "#c8d2dc", 3))
        out.append(line(dx - w, dy + w * 0.5, dx + w, dy - w * 0.5, "#c8d2dc", 3))
        out.append(circ(dx - w, dy - w * 0.5, 3 * s, "#8d99a5"))
        out.append(circ(dx + w, dy - w * 0.5, 3 * s, "#8d99a5"))
        out.append(circ(dx - w, dy + w * 0.5, 3 * s, "#8d99a5"))
        out.append(circ(dx + w, dy + w * 0.5, 3 * s, "#8d99a5"))
        out.append(rect(dx - 6 * s, dy - 3.5 * s, 12 * s, 7 * s, "#e8edf0"))
        out.append(circ(dx, dy + 6 * s, 2.5, "#e05a4e"))
    # one drone bursts over the city
    out.append(poly(star_points(164, 108, 26, 12, n=10), "#e2703a"))
    out.append(poly(star_points(164, 108, 16, 8, n=10, rot=-72), "#f7d774"))
    out.append(circ(164, 108, 5, "#fdf3d0"))
    return "".join(out)


def scene_blast():
    """Blast at dusk: starburst over a skyline, smoke, rooftops."""
    out = [grad_rect("sky-blast2", "#463a5e", "#d98a54")]
    rng = random.Random(5)
    for _ in range(14):
        out.append(circ(rng.uniform(6, 194), rng.uniform(6, 56),
                        rng.uniform(0.8, 1.6), "#ffffff", 0.55))
    out.append(puffs(100, 44, 20, "#57465e", seed=51, spread=2.6))
    out.append(puffs(150, 58, 16, "#6e5a6e", seed=52))
    for bx, bw, bh in ((6, 30, 52), (40, 24, 72), (68, 34, 44),
                       (140, 28, 64), (172, 22, 48)):
        out.append(rect(bx, 168 - bh, bw, bh, "#2c2440"))
        for wy in range(168 - bh + 8, 162, 14):
            for wx in range(bx + 6, bx + bw - 5, 10):
                if rng.random() < 0.4:
                    out.append(rect(wx, wy, 3, 5, "#f2c14e", 0.9))
    out.append(shadow(100, 172, 84, 8, "#33203a", 0.45))
    out.append(poly(star_points(100, 104, 62, 30), "#e2703a"))
    out.append(poly(star_points(100, 104, 42, 21, rot=-74), "#f09a4e"))
    out.append(poly(star_points(100, 104, 26, 13, rot=-98), "#f7d774"))
    out.append(circ(100, 104, 11, "#fdf3d0"))
    for _ in range(10):
        a = rng.uniform(-0.4, math.pi + 0.4)
        r = rng.uniform(56, 76)
        out.append(circ(100 + r * math.cos(a), 104 + r * math.sin(a) * 0.72,
                        rng.uniform(1.2, 2.4), "#f7d774", 0.9))
    out.append(rect(0, 176, 200, 24, "#1d1830"))
    out.append(poly([(10, 176), (36, 160), (62, 176)], "#1d1830"))
    out.append(poly([(140, 176), (166, 158), (192, 176)], "#1d1830"))
    return "".join(out)


def scene_lab():
    """Ebola lab: flask, virus dots, red-cross clinic sign."""
    out = [rect(0, 0, 200, 200, "#e3ece2")]
    out.append(rect(0, 0, 200, 40, "#d5e0d3"))
    out.append(rect(0, 158, 200, 42, "#b9c4a4"))
    out.append(shadow(100, 166, 66, 8, "#8a9a7a", 0.35))
    # clinic sign
    out.append(rrect(140, 14, 46, 26, 4, "#f7f2e7"))
    out.append(rect(158, 18, 10, 18, RED))
    out.append(rect(152, 24, 22, 6, RED))
    # big flask
    out.append(path('M88,52 L112,52 L112,72 L132,128 A14,14 0 0 1 118,142 L82,142 '
                    'A14,14 0 0 1 68,128 L88,72 Z', "#f4f8f2"))
    out.append(path('M88,52 L112,52 L112,72 L132,128 A14,14 0 0 1 118,142 L82,142 '
                    'A14,14 0 0 1 68,128 L88,72 Z', "none", stroke="#5b7a5e", sw=3))
    out.append(path('M74,112 L126,112 L132,128 A14,14 0 0 1 118,142 L82,142 '
                    'A14,14 0 0 1 68,128 Z', "#35b57a"))
    out.append(rect(84, 46, 32, 8, "#5b7a5e"))
    out.append(circ(92, 122, 4, "#ffffff", 0.7))
    out.append(circ(108, 130, 3, "#ffffff", 0.7))
    # virus dots with spikes
    for vx, vy, vr in ((36, 66, 10), (164, 78, 12), (52, 128, 8), (158, 130, 9)):
        for k in range(8):
            a = math.radians(k * 45)
            out.append(line(vx + vr * 0.8 * math.cos(a), vy + vr * 0.8 * math.sin(a),
                            vx + vr * 1.5 * math.cos(a), vy + vr * 1.5 * math.sin(a),
                            "#b33a2b", 2.5))
        out.append(circ(vx, vy, vr, "#b33a2b"))
        out.append(circ(vx - vr * 0.3, vy - vr * 0.3, vr * 0.35, "#e8a49a"))
    # test tubes on the bench
    for tx, th in ((56, 26), (72, 34)):
        out.append(rect(tx, 158 - th, 8, th, "#dfe9ee"))
        out.append(rect(tx, 158 - th, 8, 6, "#35b57a"))
    return "".join(out)


def scene_storm():
    """Thanksgiving storm: slate clouds, slanting rain, lightning, roofs."""
    out = [grad_rect("sky-storm2", "#46536c", "#232c40")]
    out.append(rect(0, 168, 200, 32, "#141d2c"))
    for hx, hw, hh in ((10, 56, 26), (76, 62, 34), (146, 46, 24)):
        out.append(poly([(hx - 4, 172), (hx + hw / 2, 172 - hh), (hx + hw + 4, 172)], "#141d2c"))
        out.append(rect(hx, 172 - hh + 10, hw, 30, "#141d2c"))
        out.append(circ(hx + hw * 0.3, 176, 2.5, "#f2c14e", 0.95))
        out.append(circ(hx + hw * 0.65, 182, 2.5, "#f2c14e", 0.8))
    out.append(rect(0, 190, 200, 10, "#2c3a52"))
    rng = random.Random(9)
    for gx in range(8, 200, 18):
        for gy in (76, 106, 136):
            x = gx + rng.uniform(-4, 4)
            y = gy + rng.uniform(-8, 8)
            out.append(line(x, y, x - 5, y + 16, "#a9c6de", 2.5, 0.6))
    out.append(puffs(52, 42, 28, "#5d6c86", seed=31, spread=2.2))
    out.append(puffs(130, 34, 32, "#667691", seed=32, spread=2.2))
    out.append(puffs(90, 58, 28, "#333f55", seed=34, spread=2.4))
    out.append(poly([(104, 66), (86, 108), (98, 108), (82, 146),
                     (112, 92), (98, 92), (118, 66)], "#f7d774"))
    # leaning power pole, wires sagging
    out.append(line(176, 96, 188, 172, "#141d2c", 5))
    out.append(path('M188,104 C 160,116 140,112 118,100', "none", stroke="#141d2c", sw=2))
    out.append(path('M186,124 C 158,136 138,132 116,120', "none", stroke="#141d2c", sw=2))
    return "".join(out)


def scene_vote():
    """Hung parliament: arc of seats with one empty place, red banner."""
    out = [rect(0, 0, 200, 200, "#e6dcc4")]
    out.append(rect(0, 0, 200, 44, "#ded0ac"))
    out.append(rect(0, 40, 200, 4, "#c8b184"))
    cx, cy = 100, 216
    parties = [(196, 262, RED), (262, 288, "#d9a441"), (288, 345, "#35507a")]
    for ring, r in enumerate((76, 94, 112, 130)):
        a = 196.0
        while a <= 344.0:
            x = cx + r * math.cos(math.radians(a))
            y = cy + r * math.sin(math.radians(a))
            col = next(c for lo, hi, c in parties if lo <= a < hi)
            if abs(a - 270) < 5 and ring == 1:
                # the missing seat: one place short of a majority
                out.append('<g transform="rotate(%s %s %s)">%s</g>'
                           % (_f(a + 90), _f(x), _f(y),
                              rrect(x - 5, y - 4, 10, 8, 2, "none")))
                out[-1] = out[-1].replace('fill="none"', 'fill="none" stroke="#b33a2b" stroke-width="2"')
            else:
                out.append('<g transform="rotate(%s %s %s)">%s</g>'
                           % (_f(a + 90), _f(x), _f(y), rrect(x - 5, y - 4, 10, 8, 2, col)))
            a += 10.5 - ring * 1.0
    out.append(ell(cx, 176, 60, 13, "#c9b184"))
    out.append(shadow(cx, 178, 46, 6, "#8a7a56", 0.3))
    out.append(rrect(cx - 22, 156, 44, 11, 3, "#6e4230"))
    out.append(seated(cx - 11, 158, 30, INK))
    out.append(seated(cx + 11, 158, 30, INK))
    out.append(rrect(cx - 34, 52, 68, 18, 3, RED))
    out.append(text(cx, 65, "65 / 130", "sans_b", 11, PAPER, anchor="middle"))
    return "".join(out)


def scene_chart():
    """Shanghai rally: dark panel, grid, rising line, big green number."""
    out = [rect(0, 0, 200, 200, "#141d2c")]
    for gx in range(30, 200, 34):
        out.append(line(gx, 16, gx, 168, "#26334a", 1.5))
    for gy in (48, 88, 128):
        out.append(line(16, gy, 184, gy, "#26334a", 1.5))
    pts = [(20, 152), (52, 138), (78, 146), (104, 108),
           (128, 118), (152, 80), (176, 88), (188, 52)]
    area = pts + [(188, 168), (20, 168)]
    out.append(poly(area, "#35b57a", 0.16))
    d = "M" + " L".join("%s,%s" % (_f(x), _f(y)) for x, y in pts)
    out.append(path(d, "none", stroke="#35b57a", sw=5))
    (x0, y0), (x1, y1) = pts[-2], pts[-1]
    ang = math.atan2(y1 - y0, x1 - x0)
    ah = [(x1 + 14 * math.cos(ang - 2.65), y1 + 14 * math.sin(ang - 2.65)),
          (x1 + 14 * math.cos(ang + 2.65), y1 + 14 * math.sin(ang + 2.65))]
    out.append(poly([(x1 + 10 * math.cos(ang), y1 + 10 * math.sin(ang))] + ah, "#35b57a"))
    out.append(circ(x1, y1, 5, "#35b57a"))
    out.append(circ(x1, y1, 2.2, "#f2ede0"))
    out.append(line(16, 168, 184, 168, "#3c4c68", 2.5))
    out.append(text(20, 40, "+3.74%", "sans_b", 24, "#f2ede0", anchor="start"))
    out.append(text(20, 190, "SHANGHAI · 1 DAY", "sans", 9, "#93a5bd", anchor="start"))
    return "".join(out)


def scene_bank():
    """ECB: classical bank front, columns, euro coin on the steps."""
    out = [grad_rect("sky-bank", "#dfe9ee", "#f3ead6")]
    out.append(rect(0, 168, 200, 32, "#b6a582"))
    out.append(shadow(100, 176, 72, 8, "#8a7a56", 0.35))
    bx, bw = 46, 108
    cx = bx + bw / 2
    out.append(rect(bx - 12, 158, bw + 24, 6, "#ddd0ae"))
    out.append(rect(bx - 7, 151, bw + 14, 6, "#e7dcc0"))
    out.append(rect(bx - 2, 144, bw + 4, 6, "#efe6cf"))
    out.append(rect(cx - 13, 100, 26, 44, "#4a3f30"))
    out.append(rect(cx - 2, 100, 4, 44, "#33291d"))
    for i in range(4):
        x = bx + 8 + i * (bw - 28) / 3
        out.append(rect(x, 82, 11, 62, "#f4ecd8"))
        out.append(rect(x + 7, 82, 3, 62, "#ddd0ae"))
        out.append(rect(x - 1, 77, 13, 5, "#e7dcc0"))
        out.append(rect(x - 1, 141, 13, 4, "#e7dcc0"))
    out.append(rect(bx - 5, 66, bw + 10, 11, "#e7dcc0"))
    out.append(poly([(bx - 9, 66), (bx + bw + 9, 66), (cx, 38)], "#efe6cf"))
    out.append(poly([(bx + 6, 63), (bx + bw - 6, 63), (cx, 44)], "#ddd0ae"))
    out.append(circ(cx, 56, 4.5, "#b33a2b"))
    # euro coin leaning on the steps
    out.append(circ(152, 158, 20, "#d9a441"))
    out.append(circ(152, 158, 16, "#e8c25e"))
    out.append(text(152, 165, "€", "serif_b", 20, "#6b4e12", anchor="middle"))
    out.append(flag(cx - 1, 12, 22, 13, RED, PAPER))
    return "".join(out)


def scene_courthouse():
    """Courthouse: pediment, columns, steps, gavel in front."""
    out = [grad_rect("sky-court2", "#dfe9ee", "#f3ead6")]
    out.append(rect(0, 168, 200, 32, "#b6a582"))
    out.append(shadow(100, 176, 72, 8, "#8a7a56", 0.35))
    bx, bw = 40, 120
    cx = bx + bw / 2
    out.append(rect(bx - 12, 158, bw + 24, 6, "#ddd0ae"))
    out.append(rect(bx - 7, 151, bw + 14, 6, "#e7dcc0"))
    out.append(rect(bx - 2, 144, bw + 4, 6, "#efe6cf"))
    out.append(rect(cx - 13, 100, 26, 44, "#4a3f30"))
    out.append(rect(cx - 2, 100, 4, 44, "#33291d"))
    for i in range(5):
        x = bx + 8 + i * (bw - 32) / 4
        out.append(rect(x, 82, 11, 62, "#f4ecd8"))
        out.append(rect(x + 7, 82, 3, 62, "#ddd0ae"))
        out.append(rect(x - 1, 77, 13, 5, "#e7dcc0"))
        out.append(rect(x - 1, 141, 13, 4, "#e7dcc0"))
    out.append(rect(bx - 5, 66, bw + 10, 11, "#e7dcc0"))
    out.append(poly([(bx - 9, 66), (bx + bw + 9, 66), (cx, 38)], "#efe6cf"))
    out.append(poly([(bx + 6, 63), (bx + bw - 6, 63), (cx, 44)], "#ddd0ae"))
    out.append(circ(cx, 56, 4.5, "#b33a2b"))
    out.append(flag(cx - 1, 12, 22, 13, RED, PAPER))
    # gavel on its block, foreground right
    gx, gy = 158, 172
    out.append(ell(gx + 4, gy + 10, 26, 5, "#8a7a56", 0.35))
    out.append(rrect(gx - 14, gy + 4, 34, 6, 3, "#5f3826"))
    out.append('<g transform="rotate(-28 %s %s)">' % (_f(gx), _f(gy)))
    out.append(rrect(gx - 19, gy - 20, 9, 13, 2, "#6e4230"))
    out.append(rrect(gx + 11, gy - 20, 9, 13, 2, "#6e4230"))
    out.append(rect(gx - 10, gy - 17, 21, 8, "#8a5a3b"))
    out.append(rrect(gx - 2, gy - 10, 5, 20, 2, "#8a5a3b"))
    out.append("</g>")
    return "".join(out)


def scene_rocket():
    """Missile on its pad at dawn: tower, plume, smoke banks."""
    out = ['<defs>%s</defs>' % grad("sky-rocket2", "#20365e", "#f0a35e")]
    out.append(rect(0, 0, 200, 200, "url(#sky-rocket2)"))
    rng = random.Random(7)
    for _ in range(18):
        out.append(circ(rng.uniform(6, 194), rng.uniform(6, 70),
                        rng.uniform(0.8, 1.8), "#ffffff", 0.75))
    out.append(rect(0, 172, 200, 28, "#2c2340"))
    out.append(shadow(100, 178, 62, 7, "#191430", 0.4))
    out.append(rect(72, 84, 8, 88, INK))
    out.append(rect(60, 84, 26, 6, INK))
    out.append(rect(78, 108, 16, 5, INK))
    out.append(rect(78, 132, 16, 5, INK))
    cx = 104
    out.append(path('M%s,36 C %s,54 %s,64 %s,76 L%s,128 L%s,128 L%s,76 '
                    'C %s,64 %s,54 %s,36 Z'
                    % (_f(cx), _f(cx - 13), _f(cx - 15), _f(cx - 15),
                       _f(cx - 15), _f(cx + 15), _f(cx + 15), _f(cx + 15),
                       _f(cx + 13), _f(cx)), "#f4ecd9"))
    out.append(path('M%s,68 C %s,52 %s,42 %s,36 C %s,42 %s,52 %s,68 '
                    'C %s,62 %s,62 %s,68 Z'
                    % (_f(cx - 15), _f(cx - 12), _f(cx - 5), _f(cx),
                       _f(cx + 5), _f(cx + 12), _f(cx + 15), _f(cx + 7),
                       _f(cx - 7), _f(cx - 15)), RED))
    out.append(circ(cx, 86, 7, "#c8b184"))
    out.append(circ(cx, 86, 5, "#35507a"))
    out.append(path('M%s,108 L%s,138 L%s,128 L%s,118 Z'
                    % (_f(cx - 15), _f(cx - 30), _f(cx - 15), _f(cx - 15)), RED))
    out.append(path('M%s,108 L%s,138 L%s,128 L%s,118 Z'
                    % (_f(cx + 15), _f(cx + 30), _f(cx + 15), _f(cx + 15)), RED))
    out.append(rect(cx - 15, 122, 30, 6, INK))
    out.append(flame(cx, 172, 40, 44, "#e2703a"))
    out.append(flame(cx, 170, 28, 36, "#f09a4e"))
    out.append(flame(cx, 166, 16, 26, "#f7d774"))
    out.append(puffs(62, 176, 18, "#b39a90", seed=11))
    out.append(puffs(142, 178, 20, "#cbb7a8", seed=12))
    out.append(puffs(100, 186, 22, "#8d7683", seed=13))
    return "".join(out)


def scene_scales():
    """Scales of justice on a plinth, maple leaf above."""
    out = [grad_rect("sky-scales", "#e8e4d8", "#d9cfb8")]
    out.append(rect(0, 166, 200, 34, "#b6a582"))
    out.append(shadow(100, 174, 70, 8, "#8a7a56", 0.35))
    out.append(rect(78, 150, 44, 16, "#ddd0ae"))
    out.append(rect(72, 162, 56, 6, "#e7dcc0"))
    # central pillar and beam
    out.append(rect(96, 62, 8, 90, "#6e5a3b"))
    out.append(circ(100, 58, 6, "#6e5a3b"))
    out.append(line(34, 76, 166, 76, "#6e5a3b", 5))
    out.append(line(34, 76, 34, 88, "#6e5a3b", 3))
    out.append(line(166, 76, 166, 88, "#6e5a3b", 3))
    # two pans
    out.append(path('M22,88 A16,12 0 0 0 54,88 Z', "#c8553d"))
    out.append(path('M146,88 A16,12 0 0 0 178,88 Z', "#c8553d"))
    out.append(line(38, 88, 38, 100, "#c8553d", 2))
    out.append(line(162, 88, 162, 100, "#c8553d", 2))
    out.append(circ(38, 100, 3, "#c8553d"))
    out.append(circ(162, 100, 3, "#c8553d"))
    # maple leaf above the beam
    leaf = [(100, 18), (106, 28), (116, 24), (112, 34), (122, 34),
            (112, 42), (114, 50), (100, 44), (86, 50), (88, 42),
            (78, 34), (88, 34), (84, 24), (94, 28)]
    out.append(poly(leaf, RED))
    out.append(line(100, 44, 100, 52, RED, 2))
    return "".join(out)


SCENES = {
    "summit": scene_summit, "ship": scene_ship, "breach": scene_breach,
    "drones": scene_drones, "blast": scene_blast, "lab": scene_lab,
    "storm": scene_storm, "vote": scene_vote, "chart": scene_chart,
    "bank": scene_bank, "courthouse": scene_courthouse,
    "rocket": scene_rocket, "scales": scene_scales,
}

# ------------------------------------------------------------------ stories
# Panels: (num, region, headline, summary, chip kind, chip sources, scene)
# chip: C = CONFIRMED (2+ outlets), O = OFFICIAL (on the record),
#       R = REPORTED (one outlet).
PANELS = [
    (1, "EUROPE · BRUSSELS",
     "EU summit ends with no budget deal and Ukraine loan on hold",
     "After 12 hours of talks, leaders left Brussels without agreeing the "
     "2028\u20132034 budget; 24 states back a \u20ac45bn loan for Ukraine, "
     "but no decision until December.",
     "C", "AP, REUTERS, CNBC", "summit"),
    (2, "MIDDLE EAST · GULF OF OMAN",
     "US disables a second ship defying its Iran port blockade",
     "A US aircraft fired on the stern of a Palau-flagged ship in the Gulf "
     "of Oman after warnings; the crew was unharmed.",
     "C", "CBS, AL JAZEERA, PBS", "ship"),
    (3, "US · CYBER",
     "Hackers breach the US Air Force\u2019s Cloud One platform",
     "Intruders broke into the Air Force\u2019s flagship cloud system, "
     "halting migrations and freezing software updates.",
     "R", "REUTERS", "breach"),
    (4, "UKRAINE · WAR",
     "Russia fires 155 drones at Ukraine in one night",
     "Air defences downed 110 drones, but strikes hit 27 sites and killed "
     "a man in Zaporizhzhia; NATO jets scrambled.",
     "C", "KYIV POST, EURONEWS, PBS", "drones"),
    (5, "GAZA · CONFLICT",
     "Israeli strikes kill four in Gaza; Hamas chief\u2019s son survives",
     "Strikes killed at least four on Friday. Hamas said Israel tried to "
     "kill Izz al-Din al-Hayya, its leader\u2019s son, and he survived.",
     "C", "AL JAZEERA, MIDDLE EAST EYE", "blast"),
    (6, "DR CONGO · HEALTH",
     "Congo Ebola outbreak passes 12,000 cases",
     "Confirmed cases reached 12,021 with 5,904 deaths, the second-largest "
     "outbreak on record, as fighting in Ituri forces responders to pull "
     "out.",
     "C", "CBC, UPI, NPR", "lab"),
    (7, "US · WEATHER",
     "Thanksgiving storms leave hundreds of thousands in the dark",
     "Power was out for hundreds of thousands on Friday after storms hit "
     "both coasts; the Macy\u2019s parade moved to Saturday.",
     "C", "BBC, GUARDIAN, UPI", "storm"),
    (8, "NEW ZEALAND · POLITICS",
     "New Zealand coalition falls one seat short of a majority",
     "Luxon\u2019s coalition won 65 of 130 seats; the new centrist "
     "Opportunity Party now decides the next government.",
     "C", "GUARDIAN, JAPAN TIMES, EURONEWS", "vote"),
    (9, "CHINA · MARKETS",
     "Shanghai jumps 3.74% in its biggest gain in two years",
     "Chinese stocks surged as factory profits grew again and AI "
     "manufacturing drove exports; the Hang Seng rose 3.32% and world "
     "markets followed.",
     "C", "CNBC, FRANCE 24", "chart"),
    (10, "EUROPE · ECONOMY",
     "Spain\u2019s Hern\u00e1ndez de Cos chosen as next ECB president",
     "The former Bank of Spain governor was selected to lead the European "
     "Central Bank and will succeed Christine Lagarde next year.",
     "C", "CNBC, UPI, FT", "bank"),
    (11, "KENYA · JUSTICE",
     "Cult leader convicted over 123 more deaths",
     "A Kenyan court found Paul Mackenzie guilty over the deaths of 123 "
     "followers who starved after he urged them to fast.",
     "C", "AL JAZEERA, BBC, UPI", "courthouse"),
    (12, "NORTH KOREA · DEFENCE",
     "Kim calls for a bigger nuclear arsenal",
     "Kim Jong Un called for more nuclear weapons and enshrined the "
     "North\u2019s nuclear status in its constitution.",
     "C", "NPR, EURONEWS, FRANCE 24", "rocket"),
    (13, "CANADA · JUSTICE",
     "Canada\u2019s top court upholds Quebec\u2019s religious symbols ban",
     "The Supreme Court largely upheld Quebec\u2019s 2019 law barring public "
     "servants from wearing religious symbols at work.",
     "C", "BBC, PBS, DW", "scales"),
]

# One-liners: (num, text, source tag)
ONELINERS = [
    (14, "Spain votes Sunday as conservatives lead the polls; S\u00e1nchez makes his final pitch", "BBC, AL JAZEERA"),
    (15, "Zelensky calls it strange for Trump to call Putin a friend; Kyiv offers a Black Sea ceasefire", "BBC, AL JAZEERA"),
    (16, "Mecca pact states condemn Houthi attacks on Saudi Arabia at an Islamabad meeting", "AL JAZEERA, THE HINDU"),
    (17, "Iran calls Thursday\u2019s Kuwait drone deaths a Ukrainian \u201cfalse flag\u201d; Rome and Kuwait blame Tehran", "NY POST, FOX NEWS"),
    (18, "Baghdad orders a federal takeover of Kurdish oil exports and border crossings", "AL JAZEERA, OILPRICE"),
    (19, "US tariff plan draws pushback, including from Japan", "JAPAN TIMES, BBC"),
    (20, "Norse Atlantic grounds all flights and Poundland collapses, putting 11,000 jobs at risk", "BBC, SKY NEWS"),
    (21, "Germany approves its largest defence rise since the Cold War", "EL PA\u00cdS, CNBC"),
    (22, "Estonia to shut its Russia road crossings on 1 December; NATO jets scramble over a Latvia drone", "EURONEWS, LE FIGARO"),
    (23, "Taiwan holds local elections Saturday in a test for Lai", "GUARDIAN, ASAHI"),
    (24, "Uganda begins testing a Moderna Ebola vaccine as the Congo outbreak grows", "ASHARQ, SCMP"),
    (25, "Earth passes 2\u00b0C warming for seventh straight day", "MERCOPRESS, PHYS.ORG"),
    (26, "UN warns hunger will deepen across 16 hotspots over six months", "CBC, NPR"),
    (27, "Eight migrants found dead on a boat off Canary Islands", "FOLHA, AL JAZEERA"),
    (28, "Argentina bars its central bank from funding state", "AL JAZEERA, STRAITS TIMES"),
    (29, "Bangladesh garment workers clash with police over pay; 400 factories closed", "TBS, THE HINDU"),
    (30, "Lula picks banker Trabuco as finance minister", "MERCOPRESS, EL PA\u00cdS"),
    (31, "Mexico files a formal complaint over the DEA\u2019s cartel tip line", "AL JAZEERA, CBS"),
    (32, "Venezuela to repeal law barring opposition from office", "AL JAZEERA, EL PA\u00cdS"),
    (33, "UK net migration falls to 77,000, down 60% in a year", "LE FIGARO, FOLHA"),
    (34, "Costa Rica bars UN rapporteur Albanese from entry", "AL JAZEERA, MEE"),
    (35, "Ireland beat Australia 38\u201314 in the Nations Championship finale", "BBC, ABC"),
    (36, "Diesel tanker capsizes off Ibiza; 1 dead, 16 rescued", "BBC, FRANCE 24"),
    (37, "Indonesia ends search for 14 missing miners after flood kills 13", "AFP, BBC"),
    (38, "Serbia sets a presidential vote for 27 December", "AL JAZEERA, AP"),
    (39, "New York Senate leader Andrea Stewart-Cousins dies at 76", "AP, NY SENATE"),
    (40, "Biden memoir sells about 21,000 copies in its first week", "AP, CIRCANA"),
]

TIMELINE = [
    ("00:30", "Russia fires 155 drones at Ukraine overnight"),
    ("01:00", "NZ final count: coalition 65 of 130, one short"),
    ("07:00", "Shanghai jumps 3.74%, best in two years"),
    ("09:37", "Zambia holds its rate at 10.75%"),
    ("12:30", "US: Republicans rethink tariffs"),
    ("15:29", "S. Africa\u2019s Purple Group probes a cyber breach"),
    ("17:34", "US disables a 2nd ship off Iran"),
    ("22:44", "ACLU moves to block ICE unmasking"),
]

NUMBERS = [
    ("12,021", "Ebola cases in Congo; 5,904 dead"),
    ("155", "drones fired at Ukraine in one night"),
    ("+3.74%", "Shanghai\u2019s biggest gain in two years"),
    ("123", "deaths in the Mackenzie verdict"),
    ("65 of 130", "NZ coalition seats, one short"),
    ("\u20ac45bn", "Ukraine loan left on hold"),
]

DATE_LEFT_OUT = [
    "Houthi missile hits Saudi Aramco\u2019s Jazan refinery, one worker killed",
    "Gaza strikes kill 10, incl. Hamas official Khaled Abu Nada",
    "Kuwait drone strike kills two Italian technicians",
    "UK writes to 100,000 reservists",
    "Trump invites Putin to the Miami G20",
    "IISS: Russian sabotage in Europe up 16%",
    "Bangkok refinery blast injures nine",
]
DATE_LEFT_OUT_WED = [
    "FCC approves SpaceX\u2019s one million satellites",
    "Cairo tanker explosion kills 31",
]
DATE_NOT_YET = [
    "Spain votes Sun 29 Nov",
    "Taiwan votes Sat 28 Nov",
    "Serbia votes 27 Dec",
    "Estonia shuts crossings 1 Dec",
    "G20 in Miami 14\u201315 Dec",
]

# Map pins: (story num, lon, lat)
PINS = [
    (1, 3.0, 51.0), (2, 57.0, 24.0), (3, -79.0, 37.0), (4, 33.0, 52.0),
    (5, 34.5, 31.5), (6, 29.5, 1.5), (7, -73.0, 38.0), (8, 174.8, -41.3),
    (9, 121.5, 31.2), (10, 7.0, 49.0), (11, 40.1, -3.2), (12, 125.8, 39.0),
    (13, -78.0, 47.0),
]
REGIONS = [("Europe", 3), ("N. America", 3), ("Asia", 4),
           ("Africa", 2), ("Oceania", 1)]

# Simplified continent outlines (lon, lat), drawn for this page.
LAND = {
    "namerica": [(-168, 66), (-140, 70), (-125, 72), (-108, 73), (-95, 80),
                 (-85, 70), (-80, 73), (-76, 62), (-65, 60), (-55, 52),
                 (-65, 45), (-70, 42), (-75, 38), (-76, 35), (-80, 32),
                 (-81, 26), (-84, 30), (-89, 29), (-94, 29), (-97, 26),
                 (-97, 22), (-94, 18), (-90, 14), (-83, 9), (-79, 9),
                 (-86, 13), (-92, 15), (-97, 16), (-105, 20), (-110, 23),
                 (-114, 29), (-120, 34), (-124, 40), (-124, 47), (-130, 54),
                 (-150, 60), (-165, 60)],
    "samerica": [(-79, 9), (-72, 12), (-62, 10), (-52, 5), (-50, 0),
                 (-44, -3), (-35, -8), (-39, -13), (-40, -20), (-48, -26),
                 (-52, -33), (-58, -39), (-62, -41), (-65, -45), (-67, -50),
                 (-68, -54), (-71, -54), (-73, -46), (-73, -37), (-71, -30),
                 (-70, -20), (-75, -15), (-79, -8), (-80, -4), (-77, 1)],
    "africa": [(-17, 15), (-10, 29), (-6, 35), (10, 37), (20, 32), (30, 31),
               (35, 28), (43, 12), (48, 11), (51, 10), (44, 0), (40, -8),
               (38, -18), (36, -26), (31, -29), (25, -34), (19, -35),
               (17, -30), (14, -22), (12, -15), (13, -5), (9, -1), (8, 4),
               (-8, 4), (-13, 8), (-17, 12)],
    "europe": [(-10, 36), (-9, 43), (-2, 44), (0, 46), (-5, 48), (0, 50),
               (5, 53), (8, 55), (8, 57), (18, 56), (21, 55), (24, 58),
               (28, 59), (30, 60), (25, 66), (20, 70), (32, 70), (42, 68),
               (48, 66), (50, 60), (45, 52), (40, 48), (35, 45), (30, 46),
               (28, 41), (23, 40), (22, 37), (15, 38), (12, 44), (10, 44),
               (7, 44), (3, 42), (0, 39), (-2, 37)],
    "asia": [(30, 66), (50, 68), (70, 72), (90, 75), (110, 74), (130, 72),
             (150, 70), (170, 66), (178, 65), (170, 60), (158, 52),
             (142, 50), (140, 42), (135, 36), (129, 33), (122, 31),
             (120, 25), (110, 20), (108, 15), (106, 9), (103, 5), (100, 8),
             (98, 15), (95, 17), (92, 16), (90, 22), (86, 20), (80, 13),
             (77, 8), (73, 19), (66, 25), (61, 25), (57, 26), (52, 28),
             (48, 29), (44, 29), (42, 35), (36, 36), (30, 41), (28, 46),
             (30, 55), (28, 60)],
    "seasia": [(95, 5), (100, 0), (105, -3), (110, -4), (115, -2), (120, 0),
               (125, 1), (130, 0), (135, -2), (140, -3), (145, -5),
               (140, -7), (130, -6), (120, -7), (110, -7), (102, -4),
               (96, 2)],
    "australia": [(113, -22), (114, -30), (118, -35), (124, -33), (130, -32),
                  (135, -35), (138, -36), (140, -38), (145, -38),
                  (150, -37), (153, -30), (153, -25), (150, -22),
                  (146, -19), (142, -15), (142, -11), (137, -12),
                  (135, -15), (132, -12), (128, -14), (122, -17),
                  (117, -20)],
    "japan": [(130, 31), (133, 34), (137, 35), (140, 37), (141, 40),
              (142, 44), (140, 45), (138, 39), (135, 34), (131, 32)],
    "uk": [(-5, 50), (-3, 53), (-5, 56), (-7, 58), (-5, 58), (-3, 55),
           (-1, 52), (-1, 51)],
    "nz": [(167, -45), (172, -41), (174, -39), (176, -37), (174, -40),
           (170, -44)],
}

# ------------------------------------------------------------------ layout
W = H = 1024
MX = 16
CW = 992
GAP = 6


def hline(x, y, w, fill=RULE, width=1.0):
    return line(x, y, x + w, y, fill, width)


def chip(x, y, label, sources, kind):
    """Status chip: CONFIRMED / OFFICIAL / REPORTED + source names."""
    fill = {"C": CHIP_C, "O": CHIP_O, "R": CHIP_R}[kind]
    s = "%s · %s" % (label, sources)
    w = tw(s, "sans_b", 8.5) + 10
    return (rect(x, y, w, 13, fill) +
            text(x + 5, y + 10, s, "sans_b", 8.5, "#ffffff")), w


def num_badge(x, y, n, r=9):
    return (circ(x, y, r, RED) +
            text(x, y + 3.5, str(n), "sans_b", 10, "#ffffff", anchor="middle"))


def masthead():
    out = [text(MX, 19, "THE WORLD ON ONE PAGE", "sans_b", 11, RED)]
    out.append(text(MX + CW, 18, "40 STORIES · 6 CONTINENTS · 12 FIELDS",
                    "sans_b", 9, MUTE, anchor="end"))
    out.append(text(MX + CW / 2, 58, "Friday 27 November 2026", "serif_b", 37,
                    INK, anchor="middle"))
    out.append(hline(MX, 68, CW, INK, 2.5))
    out.append(hline(MX, 71.5, CW, INK, 1))
    return "".join(out)


def strip_label(x, y, h, l1, l2):
    return (rect(x, y, 84, h, RED) +
            text(x + 42, y + h / 2 - 2, l1, "sans_b", 9.5, "#ffffff", anchor="middle") +
            text(x + 42, y + h / 2 + 10, l2, "sans_b", 9.5, "#ffffff", anchor="middle"))


def strip_timeline(y):
    out = [strip_label(MX, y, 44, "THE DAY", "IN UTC")]
    x0 = MX + 92
    n = len(TIMELINE)
    colw = (CW - 92) / n
    for i, (tme, ev) in enumerate(TIMELINE):
        x = x0 + i * colw
        if i:
            out.append(line(x - 5, y + 2, x - 5, y + 40, RULE, 1))
        out.append(text(x, y + 11, tme, "sans_b", 10.5, INK))
        yy = y + 14
        for l in wrap(ev, "sans", 8, colw - 9)[:3]:
            out.append(text(x, yy + 9, l, "sans", 8, MUTE))
            yy += 10
    out.append(hline(MX, y + 48, CW, RULE, 1))
    return "".join(out), y + 52


def strip_numbers(y):
    out = [strip_label(MX, y, 42, "THE DAY", "IN NUMBERS")]
    x0 = MX + 92
    n = len(NUMBERS)
    colw = (CW - 92) / n
    for i, (num, lab) in enumerate(NUMBERS):
        x = x0 + i * colw
        if i:
            out.append(line(x - 5, y + 2, x - 5, y + 38, RULE, 1))
        out.append(text(x, y + 17, num, "serif_b", 17, INK))
        yy = y + 21
        for l in wrap(lab, "sans", 7.8, colw - 9)[:2]:
            out.append(text(x, yy + 8, l, "sans", 7.8, MUTE))
            yy += 9.5
    out.append(hline(MX, y + 46, CW, RULE, 1))
    return "".join(out), y + 50


def panel(x, y, w, h, st, tint_i, lead=False):
    num, region, head, summ, kind, srcs, art = st
    out = [rect(x, y, w, h, PANEL, stroke=RULE, sw=1)]
    tint = TINTS[tint_i % len(TINTS)]
    if lead:
        aw = ah = 114
        art_x, art_y = x + 6, y + 6
        tx0, twd = x + 128, w - 128 - 8
    else:
        aw = ah = 90
        art_x, art_y = x + 6, y + 6
        tx0, twd = x + 102, w - 102 - 7
    out.append(rect(art_x, art_y, aw, ah, tint))
    out.append('<svg x="%s" y="%s" width="%s" height="%s" viewBox="0 0 200 200">%s</svg>'
               % (_f(art_x), _f(art_y), _f(aw), _f(ah), SCENES[art]()))
    ty = y + (7 if lead else 7)
    out.append(num_badge(tx0 + 8, ty + 6, num))
    out.append(text(tx0 + 21, ty + 9, region, "sans_b", 8, RED))
    label = {"C": "CONFIRMED", "O": "OFFICIAL", "R": "REPORTED"}[kind]
    chip_svg, _ = chip(tx0, y + h - 17, label, srcs, kind)
    out.append(chip_svg)
    hy = ty + 12
    hf = "serif_b"
    hsize = 14.5 if lead else 11.5
    hlh = 16 if lead else 12.8
    for l in wrap(head, hf, hsize, twd)[:3 if lead else 2]:
        out.append(text(tx0, hy + hsize - 2.5, l, hf, hsize, INK))
        hy += hlh
    sy = hy + 1
    sf_size = 9.8 if lead else 9.2
    slh = 12 if lead else 10.8
    bottom = y + h - 21
    maxl = max(1, int((bottom - sy) // slh))
    ls = wrap(summ, "sans", sf_size, twd)
    if len(ls) > maxl:
        ls = ls[:maxl]
        ls[-1] = ls[-1].rstrip(".,") + "…"
    for l in ls:
        out.append(text(tx0, sy + sf_size - 2, l, "sans", sf_size, BODY))
        sy += slh
    return "".join(out)


def map_panel(x, y, w, h):
    out = [rect(x, y, w, h, PANEL, stroke=RULE, sw=1)]
    out.append(text(x + 7, y + 13, "WHERE IT HAPPENED", "sans_b", 8.5, RED))
    mx, my, mw, mh = x + 7, y + 16, w - 14, h - 36
    out.append(rect(mx, my, mw, mh, "#e4e9ec"))

    def proj(lon, lat):
        return (mx + (lon + 180) / 360 * mw, my + (85 - lat) / 145 * mh)

    for name, pts in LAND.items():
        out.append(poly([proj(lo, la) for lo, la in pts], "#c4ccb2"))
    for num, lon, lat in PINS:
        px, py = proj(lon, lat)
        out.append(circ(px, py, 5.5, RED))
        out.append(text(px, py + 2.5, str(num), "sans_b", 6.5, "#ffffff",
                        anchor="middle"))
    counts = " · ".join("%s %d" % (n, c) for n, c in REGIONS)
    out.append(text(x + 7, y + h - 8, counts, "sans", 7.5, MUTE))
    return "".join(out)


def panels_block(y):
    out = []
    lead_h = 122
    out.append(panel(MX, y, 566, lead_h, PANELS[0], 0, lead=True))
    out.append(panel(MX + 566 + GAP, y, CW - 566 - GAP, lead_h, PANELS[1], 1))
    y += lead_h + GAP
    rowh = 102
    colw = (CW - 2 * GAP) / 3
    for r in range(3):
        for c in range(3):
            st = PANELS[2 + r * 3 + c]
            out.append(panel(MX + c * (colw + GAP), y, colw, rowh, st,
                             2 + r * 3 + c))
        y += rowh + GAP
    out.append(panel(MX, y, colw, 102, PANELS[11], 11))
    out.append(panel(MX + colw + GAP, y, colw, 102, PANELS[12], 12))
    out.append(map_panel(MX + 2 * (colw + GAP), y, colw, 102))
    return "".join(out), y + 102


def also_block(y):
    out = [text(MX, y + 9, "ALSO ON FRIDAY 27 NOVEMBER", "sans_b", 9.5, RED)]
    out.append(hline(MX, y + 13, CW, RULE, 1))
    y += 18
    gap = 14
    colw = (CW - 2 * gap) / 3
    per = 9
    for c in range(3):
        x = MX + c * (colw + gap)
        yy = y
        for num, text_, src in ONELINERS[c * per:(c + 1) * per]:
            out.append(circ(x + 5.5, yy + 6.5, 5.5, GOLD))
            out.append(text(x + 5.5, yy + 9, str(num), "sans_b", 7, "#ffffff",
                            anchor="middle"))
            avail = colw - 15
            tagw = tw(src, "sans_b", 7) + 5
            # Never silently drop words: a one-liner that cannot fit in
            # two lines with its source tag beside the last line is a
            # build error, not something to truncate (2026-11-28: the
            # old code stripped words off the last line until the tag
            # fit, losing e.g. "Islands", "office", "entry", "rescued").
            ls = wrap(text_, "sans", 9, avail)
            if len(ls) > 2:
                raise ValueError(
                    "one-liner #%d needs %d lines (max 2): %r"
                    % (num, len(ls), text_))
            if tw(ls[-1], "sans", 9) + tagw > avail:
                raise ValueError(
                    "one-liner #%d: source tag does not fit after the "
                    "last line: %r" % (num, text_))
            for i, l in enumerate(ls):
                out.append(text(x + 14, yy + 9 + i * 10.5, l, "sans", 9, BODY))
            ly = yy + (len(ls) - 1) * 10.5
            out.append(text(x + 14 + tw(ls[-1], "sans", 9) + 4, ly + 9, src,
                            "sans_b", 7, MUTE))
            yy += 19
    return "".join(out), y + per * 19


def date_check(y):
    h = 64
    out = [rect(MX, y, CW, h, "#f3ecda", stroke=GOLD, sw=1)]
    out.append(text(MX + 8, y + 14, "DATE CHECK", "sans_b", 9, RED))
    rx = MX + 628
    out.append(line(rx - 8, y + 5, rx - 8, y + h - 5, GOLD, 1))
    out.append(text(rx, y + 14, "Not yet, by Friday\u2019s end:", "sans_b", 8.5, INK))
    left = ("Left out on purpose \u2014 first reported Thu 26 Nov:  " +
            "  ·  ".join(DATE_LEFT_OUT))
    yy = y + 16
    for l in wrap(left, "sans", 8, 600)[:3]:
        out.append(text(MX + 8, yy + 7, l, "sans", 8, BODY))
        yy += 9.5
    wed = ("First reported Wed 25 Nov:  " + "  ·  ".join(DATE_LEFT_OUT_WED))
    for l in wrap(wed, "sans", 8, 600)[:1]:
        out.append(text(MX + 8, yy + 7, l, "sans", 8, BODY))
        yy += 9.5
    s2 = "  ·  ".join(DATE_NOT_YET)
    yy = y + 16
    for l in wrap(s2, "sans", 8, CW - 628 - 8)[:4]:
        out.append(text(rx, yy + 7, l, "sans", 8, BODY))
        yy += 9.5
    return "".join(out), y + h


def footer(y):
    out = [hline(MX, y, CW, INK, 1.5)]
    out.append(text(MX, y + 11, "Every story first reported Fri 27 Nov 2026.",
                    "sans_b", 8.5, INK))
    out.append(text(MX + 268, y + 11,
                    "CONFIRMED = two or more outlets · OFFICIAL = on the record · REPORTED = one outlet",
                    "sans", 8.5, MUTE))
    out.append(text(MX + CW, y + 11,
                    "Sources: Reuters, AP, AFP, BBC, DW, Al Jazeera, UN, IISS, NPR, CBC, UPI, PBS",
                    "sans", 8.5, MUTE, anchor="end"))
    return "".join(out), y + 14


# ------------------------------------------------------------------ render
def build_page_svg():
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" '
             'viewBox="0 0 1024 1024">']
    parts.append(rect(0, 0, 1024, 1024, PAPER))
    parts.append(masthead())
    s, y = strip_timeline(78)
    parts.append(s)
    s, y = strip_numbers(y + 2)
    parts.append(s)
    s, y = panels_block(y + 2)
    parts.append(s)
    s, y = also_block(y + 6)
    parts.append(s)
    s, y = date_check(y + 2)
    parts.append(s)
    s, y = footer(y + 2)
    parts.append(s)
    parts.append("</svg>")
    print("page bottom y =", y)
    assert y <= 1024, "page overflows: bottom y=%s" % y
    return "".join(parts)


def render_png(svg_text, path, width=2048):
    cairosvg.svg2png(bytestring=svg_text.encode("utf-8"),
                     write_to="/tmp/_render_2048.png",
                     output_width=width, output_height=width)
    img = Image.open("/tmp/_render_2048.png")
    img = img.resize((1024, 1024), Image.LANCZOS)
    img.save(path, "PNG", optimize=True)
    print("wrote", path, os.path.getsize(path), "bytes", img.size)


def proof_sheets():
    """Scenes proof sheet + black-silhouette sheet (the silhouette test)."""
    import re
    cell = 256
    cols, rows = 4, 4
    sheet_w, sheet_h = cols * cell, rows * cell
    for name, black in (("scenes.png", False), ("silhouettes.png", True)):
        parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
                 'viewBox="0 0 %d %d">' % (sheet_w, sheet_h, sheet_w, sheet_h)]
        parts.append(rect(0, 0, sheet_w, sheet_h, "#ffffff"))
        for i, key in enumerate(SCENES):
            cx, cy = (i % cols) * cell, (i // cols) * cell
            inner = SCENES[key]()
            if black:
                # Silhouette: every shape black, background white.
                inner = re.sub(r'fill="#[0-9a-fA-F]{6}"', 'fill="#111111"', inner)
                inner = re.sub(r'fill="url\(#[^"]+\)"', 'fill="#111111"', inner)
                inner = re.sub(r'stroke="#[0-9a-fA-F]{6}"', 'stroke="#111111"', inner)
                inner = re.sub(r' opacity="[^"]+"', '', inner)
                # the first fill in each scene is its full-bleed background rect
                inner = re.sub(r'fill="#111111"', 'fill="#ffffff"', inner, count=1)
            parts.append('<svg x="%d" y="%d" width="200" height="200" '
                         'viewBox="0 0 200 200">%s</svg>' % (cx + 28, cy + 8, inner))
            parts.append(text(cx + cell / 2, cy + 232, key, "sans_b", 14, INK,
                              anchor="middle"))
        parts.append("</svg>")
        cairosvg.svg2png(bytestring="".join(parts).encode("utf-8"),
                         write_to=os.path.join(HERE, name),
                         output_width=sheet_w, output_height=sheet_h)
        print("wrote", name, os.path.getsize(os.path.join(HERE, name)), "bytes")


def check_oneliners_in_svg(svg):
    """Hard fail if any one-liner lost a word in rendering.

    Reconstructs the page's displayed text from the SVG <text> elements
    and requires every one-liner to appear in full. This is the second
    line of defence behind the hard-fail in also_block(): even if a
    future edit changes the layout, a truncated one-liner can never
    reach entry.png silently again.
    """
    import re
    from html import unescape
    shown = " ".join(unescape(t) for t in
                     re.findall(r"<text[^>]*>(.*?)</text>", svg, re.S))
    shown = re.sub(r"\s+", " ", shown)
    for num, text_, _src in ONELINERS:
        if text_ not in shown:
            raise ValueError("one-liner #%d not fully rendered: %r"
                             % (num, text_))


def main():
    svg = build_page_svg()
    with open(os.path.join(HERE, "page.svg"), "w") as f:
        f.write(svg)
    check_oneliners_in_svg(svg)
    render_png(svg, os.path.join(HERE, "entry.png"))
    size = os.path.getsize(os.path.join(HERE, "entry.png"))
    if size > 1048576:
        img = Image.open(os.path.join(HERE, "entry.png"))
        img.save(os.path.join(HERE, "entry.png"), "JPEG", quality=88,
                 optimize=True)
        print("PNG too big; saved as JPEG",
              os.path.getsize(os.path.join(HERE, "entry.png")), "bytes")
    proof_sheets()


if __name__ == "__main__":
    main()
