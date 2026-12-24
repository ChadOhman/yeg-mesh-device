"""Dress the rev A board: a 69 x 58.3 mm rounded rectangle, function labels on the front, art and pin legends on the back.

Run with KiCad's own Python (it needs pcbnew, numpy and Pillow):
    "C:/Program Files/KiCad/9.0/bin/python.exe" tools/style_board.py                  # rewrite the board
    "C:/Program Files/KiCad/9.0/bin/python.exe" tools/style_board.py --preview DIR    # draw the art to PNGs only

The board is the circuit area and nothing else: the battery is an external pack on J2, so there are no cell
holders, no battery column and no shelf. What it changes:
  * Outline: a 69 x 58.3 mm rectangle (x 93..162, y 100..158.3) with 2 mm corners. The GND pours and the In1
    ground plane are set to that rectangle inset 0.3 mm.
  * Designators: passives (R, C, L, F, TH) and the mounting holes lose their silkscreen label; they stay
    on F.Fab. Parts a person touches get a function label in a knockout box instead.
  * Front: function labels only. It has no free area, so there is no wordmark on it.
  * Back (no parts, only through-hole pads and vias): the art the board had before the cell holders came off,
    drawn again for this size. A solid Edmonton skyline with the High Level Bridge and the river stands on a
    ground line above the field connectors, under a halftone aurora with a few stars. The "yeg-node" wordmark
    and its three lines of text, a QR code to the repository and a box to write the node's name in sit in the
    sky. Under the J7 and J6 pins are their pin legends, and there is a warning about shunts on J10-J12.
  * What may print where: nothing prints on a pad or a hole (their solder-mask openings). The vias are tented,
    so the skyline, bridge, river, aurora, wordmark and name box print over them, as they must on a back this
    full of vias. Text keeps off the via holes, and the pin legends, the warning and the QR code keep off the
    whole via, so they stay sharp. The wordmark, text, QR code, name box and warning are placed by a search:
    each goes to the free spot nearest its anchor, whatever the routing does.
  * The wordmark is silkscreen. Before the holders came off it was an opening in the solder mask over the
    ground pour (bare copper); on this board no stretch of the back pour is free of tracks for that.

Everything it adds goes into one group, "yeg-style". A re-run deletes that group and draws it again, so
edit the art here, not in KiCad. It moves no part, no track and no via.
"""
import math
import os
import sys

import numpy as np
import pcbnew
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOARD = os.path.join(HERE, "yeg-node.kicad_pcb")
GROUP = "yeg-style"
REPO_URL = "https://github.com/ChadOhman/yeg-mesh-device"

X0, Y0, X1, Y1 = 93.0, 100.0, 162.0, 158.3   # board rectangle (mm, KiCad page coordinates)
RAD = 2.0                                    # corner radius
W, H = X1 - X0, Y1 - Y0

HIDE_PREFIXES = ("R", "C", "L", "F", "TH", "H")
HIDE_REFS = {"J6", "J7", "SW1", "SW2", "D3"}  # replaced by a function label

K = 20                                       # raster resolution of the placement masks, px/mm


def mm(v):
    return pcbnew.FromMM(v)


# ------------------------------------------------------------------------------------------ primitives
class Art:
    """Silkscreen primitives for one side. The back is drawn as you see it (u from the left, v down)
    and mirrored onto the board when written."""

    def __init__(self, side):
        self.side, self.items = side, []

    def xy(self, u, v):
        return (u, v) if self.side == "F" else (X1 - u, Y0 + v)

    def dot(self, u, v, d):
        self.items.append(("dot", u, v, d))

    def ring(self, u, v, r, w):
        self.items.append(("ring", u, v, r, w))

    def seg(self, u1, v1, u2, v2, w):
        self.items.append(("seg", u1, v1, u2, v2, w))

    def arc(self, cu, cv, r, a0, a1, w):
        """Arc about (cu, cv) from angle a0 to a1 in degrees, anticlockwise as drawn (y up)."""
        p = [(cu + r * math.cos(math.radians(a)), cv - r * math.sin(math.radians(a))) for a in (a0, (a0 + a1) / 2, a1)]
        self.items.append(("arc", p[0], p[1], p[2], w, (cu, cv, r, a0, a1)))

    def poly(self, pts):
        self.items.append(("poly", list(pts)))

    def rect(self, u0, v0, u1, v1):
        self.poly([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])

    def text(self, u, v, s, size=1.0, thick=0.17, angle=0, knockout=False, width=None):
        self.items.append(("text", u, v, s, width or size * 0.85, size, thick, angle, knockout))

    def polyline(self, pts, w):
        for a, b in zip(pts, pts[1:]):
            self.seg(a[0], a[1], b[0], b[1], w)


def text_box(item, pad=0.45):
    """Rough box of a text item, for keeping other art clear of it."""
    _, u, v, s, tw, th, _, angle, _ = item
    half_w, half_h = len(s) * tw * 0.5 + pad, th / 2 + pad
    if angle in (90, 270):
        half_w, half_h = half_h, half_w
    return u - half_w, v - half_h, u + half_w, v + half_h


# ------------------------------------------------------------------------------------------ wordmark
def wordmark(art, u, base, xh, word="yeg-node"):
    """Draw the wordmark in rounded strokes: every letter is built from one circle, straight stems and
    one hook. u is the left edge, base the baseline, xh the x-height. Returns (right edge, sample points
    along the strokes, stroke width)."""
    w = 0.22 * xh
    rc = (xh - w) / 2
    gap = 0.26 * xh
    start = len(art.items)

    def stem(x, y0, y1):
        art.seg(x, base - y0, x, base - y1, w)

    def bowl(x):
        art.ring(x + xh / 2, base - xh / 2, rc, w)

    def tail(x):  # right-hand stem that drops below the baseline and hooks left (g, y)
        yc = -0.12 * xh
        stem(x + xh - w / 2, xh - w / 2, yc)
        art.arc(x + xh / 2, base - yc, rc, 210, 360, w)

    for ch in word:
        if ch == "o":
            bowl(u)
            adv = xh
        elif ch == "e":
            art.arc(u + xh / 2, base - xh / 2, rc, 0, 315, w)
            art.seg(u + w / 2, base - xh / 2, u + xh - w / 2, base - xh / 2, w)
            adv = xh
        elif ch == "d":
            bowl(u)
            stem(u + xh - w / 2, w / 2, 1.45 * xh - w / 2)
            adv = xh
        elif ch == "g":
            bowl(u)
            tail(u)
            adv = xh
        elif ch == "y":
            stem(u + w / 2, xh - w / 2, w / 2 + rc)
            art.arc(u + xh / 2, base - (w / 2 + rc), rc, 180, 360, w)
            tail(u)
            adv = xh
        elif ch == "n":
            wn = 0.92 * xh
            rn = (wn - w) / 2
            stem(u + w / 2, w / 2, xh - w / 2)
            art.arc(u + wn / 2, base - (xh - w / 2 - rn), rn, 0, 180, w)
            stem(u + wn - w / 2, w / 2, xh - w / 2 - rn)
            adv = wn
        elif ch == "-":
            art.seg(u + 0.10 * xh, base - xh / 2, u + 0.50 * xh, base - xh / 2, w)
            adv = 0.60 * xh
        else:
            raise ValueError(ch)
        u += adv + gap
    return u - gap, stroke_points(art.items[start:]), w


def stroke_points(items, step=0.15):
    """Points along the centre lines of segments, rings and arcs."""
    pts = []
    for it in items:
        if it[0] == "seg":
            _, u1, v1, u2, v2, _ = it
            n = max(1, int(math.hypot(u2 - u1, v2 - v1) / step))
            pts += [(u1 + (u2 - u1) * i / n, v1 + (v2 - v1) * i / n) for i in range(n + 1)]
        elif it[0] == "ring":
            _, u, v, r, _ = it
            pts += [(u + r * math.cos(a / 20), v + r * math.sin(a / 20)) for a in range(126)]
        elif it[0] == "arc":
            cu, cv, r, a0, a1 = it[5]
            n = max(2, int(abs(a1 - a0) / 6))
            pts += [(cu + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
                     cv - r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    return pts


# ------------------------------------------------------------------------------------------ skyline
def skyline_height(u):
    """Height of the skyline above the ground line at u, in the units of the original 112 mm drawing (west
    on the left): Legislature dome, the downtown towers on the bank, Hotel Macdonald, the Muttart pyramids.
    sx() and sy() squeeze it onto this board."""
    h = 0.0

    def box(a, b, top):
        return top if a <= u <= b else 0.0

    def slope(a, b, ha, hb):
        return ha + (hb - ha) * (u - a) / (b - a) if a <= u <= b else 0.0

    def peak(a, b, bottom, top):  # gable roof or pyramid
        return bottom + (top - bottom) * (1 - abs(u - (a + b) / 2) / ((b - a) / 2)) if a <= u <= b else 0.0

    def dome(a, b, bottom, rise):
        t = (u - (a + b) / 2) / ((b - a) / 2)
        return bottom + rise * math.sqrt(max(0.0, 1 - t * t)) if a <= u <= b else 0.0

    parts = [
        # the bank: a ramp up from the river, flat under downtown, down again before the pyramids
        slope(34.0, 38.0, 0.0, 2.2), box(38.0, 91.0, 2.2), slope(91.0, 95.0, 2.2, 0.0),
        # Legislature: wings, centre block, drum, dome, lantern
        box(37.6, 47.4, 4.4), box(40.2, 44.8, 5.4), box(41.2, 43.8, 6.9), dome(41.0, 44.0, 6.9, 2.3), box(42.35, 42.65, 10.2),
        # downtown
        box(50.0, 53.2, 7.6),
        box(53.8, 57.0, 10.2), box(55.25, 55.55, 12.2),
        slope(57.6, 61.4, 13.2, 11.3),
        box(62.0, 65.6, 14.0), box(62.6, 65.0, 15.3), box(63.3, 64.3, 16.0),
        box(66.2, 68.6, 12.5),
        box(69.2, 72.8, 9.5), dome(69.2, 72.8, 9.5, 1.6),
        box(73.4, 76.8, 11.6),
        box(77.4, 80.2, 9.0),
        box(80.8, 83.6, 6.9), box(81.4, 83.0, 7.8),
        # Hotel Macdonald: a block with three steep roofs
        box(85.2, 91.4, 4.7), peak(85.4, 87.6, 4.7, 6.7), peak(87.2, 89.4, 4.7, 7.6), peak(89.0, 91.2, 4.7, 6.7),
        # Muttart Conservatory pyramids
        peak(96.4, 101.8, 0.0, 4.3), peak(100.4, 104.2, 0.0, 2.9), peak(103.4, 108.6, 0.0, 4.5), peak(107.6, 110.8, 0.0, 2.6),
    ]
    for p in parts:
        h = max(h, p)
    return h


# The drawing is in the units of the old 112 mm board: the bridge from 1.6 to 36.6, the town on its bank from
# 34 to 95, the pyramids from 96 to 111.6. sx() and sy() squeeze it onto this board.
SKY_SX, SKY_SY = 0.605, 0.72     # 0.605 times as wide, 0.72 times as tall
SKY_U0 = 1.0                     # board u of the drawing's west end
GROUND = 40.4                    # board v of the ground line: below the SMA jack's pads, above J8's


def sx(u):
    return SKY_U0 + (u - 1.6) * SKY_SX


def sy(h):
    return GROUND - h * SKY_SY


def skyline_polygon(u0=34.0, u1=111.6, step=0.02, base=0.25):
    """One outline for the whole skyline, with a strip of ground under it (board u, v)."""
    n = int(round((u1 - u0) / step))
    top = [(u0 + i * step, skyline_height(u0 + i * step)) for i in range(n + 1)]
    keep = [top[0]]
    for a, b, c in zip(top, top[1:], top[2:]):      # drop points on a straight run
        if abs((b[1] - a[1]) - (c[1] - b[1])) > 1e-6:
            keep.append(b)
    keep.append(top[-1])
    return [(sx(u0), sy(-base))] + [(sx(u), sy(h)) for u, h in keep] + [(sx(u1), sy(-base))]


def clipped(art, blocked, u1, v1, u2, v2, w):
    """A straight line, left out wherever blocked() says a pad or hole is in the way."""
    n = max(1, int(math.hypot(u2 - u1, v2 - v1) / 0.1))
    run = []
    for i in range(n + 1):
        p = (u1 + (u2 - u1) * i / n, v1 + (v2 - v1) * i / n)
        if blocked(p[0], p[1], w / 2 + 0.05):
            if len(run) > 1:
                art.seg(run[0][0], run[0][1], run[-1][0], run[-1][1], w)
            run = []
        else:
            run.append(p)
    if len(run) > 1:
        art.seg(run[0][0], run[0][1], run[-1][0], run[-1][1], w)


def bridge(art, blocked):
    """High Level Bridge across the river, west of the bank: deck, truss and piers."""
    deck, chord, a, b, t0, t1 = 6.1, 8.3, 1.6, 36.6, 4.0, 33.4

    def line(ua, ha, ub, hb, w):
        clipped(art, blocked, sx(ua), sy(ha), sx(ub), sy(hb), w)

    line(a, deck, b, deck, 0.28)
    line(t0, chord, t1, chord, 0.2)
    n = 12
    xs = [t0 + (t1 - t0) * i / n for i in range(n + 1)]
    for i, (p, q) in enumerate(zip(xs, xs[1:])):
        lo, hi = (deck, chord) if i % 2 == 0 else (chord, deck)
        line(p, lo, q, hi, 0.15)
    line(t0, deck, t0, chord, 0.18)
    line(t1, deck, t1, chord, 0.18)
    for x in (6.6, 15.9, 25.2):
        art.poly([(sx(x - 0.5), sy(deck)), (sx(x + 0.5), sy(deck)), (sx(x + 0.95), sy(-0.25)), (sx(x - 0.95), sy(-0.25))])


RIVER = [(41.9, 0.0), (43.5, 2.1), (45.1, 4.0), (46.7, 1.2)]     # v and phase of each row of waves


def river(art, blocked):
    """Rows of broken wavy lines under the skyline. They run between the pads of J8, J10 and J12."""
    for row, (v, phase) in enumerate(RIVER):
        u, dash = 1.5 + 1.1 * row, 0
        while u < W - 1.6:
            length = (6.0, 3.0, 8.0, 4.0, 2.4)[(dash + 2 * row) % 5]
            pts = []
            x = u
            while x <= min(u + length, W - 1.4):
                y = v + 0.16 * math.sin(x / 1.0 + phase)
                if blocked(x, y, 0.3):
                    if len(pts) > 1:
                        art.polyline(pts, 0.16)
                    pts = []
                else:
                    pts.append((x, y))
                x += 0.25
            if len(pts) > 1:
                art.polyline(pts, 0.16)
            u += length + 1.6
            dash += 1


# ------------------------------------------------------------------------------------------ QR code
def qr_matrix(data):
    sys.path.insert(0, os.path.join(os.path.dirname(pcbnew.__file__), "..", "..", "..", "share", "kicad", "scripting", "plugins"))
    sys.path.insert(0, "C:/Program Files/KiCad/9.0/share/kicad/scripting/plugins")
    import kicad_qrcode
    q = kicad_qrcode.QRCode()
    q.setTypeNumber(3)                                           # 29 x 29, 53 bytes at level L
    q.setErrorCorrectLevel(kicad_qrcode.ErrorCorrectLevel.L)
    q.addData(data)
    q.make()
    n = q.getModuleCount()
    return [[q.isDark(r, c) for c in range(n)] for r in range(n)]


def qr(art, u, v, module, data, quiet=2):
    """A QR code with its top-left at (u, v). Silkscreen is the light colour, so the light modules and
    the quiet zone are printed and the dark modules are left as bare mask."""
    m = qr_matrix(data)
    n = len(m)
    size = (n + 2 * quiet) * module
    for r in range(-quiet, n + quiet):
        c = -quiet
        while c < n + quiet:
            light = lambda cc: not (0 <= r < n and 0 <= cc < n and m[r][cc])
            if light(c):
                e = c
                while e < n + quiet and light(e):
                    e += 1
                art.rect(u + (c + quiet) * module, v + (r + quiet) * module - 0.01,
                         u + (e + quiet) * module, v + (r + quiet + 1) * module + 0.01)
                c = e
            else:
                c += 1
    return size


# ------------------------------------------------------------------------------------------ placement masks
class Mask:
    """A raster of the places art must stay out of (back view), K px/mm. fit() finds where an item goes."""

    def __init__(self):
        self.im = Image.new("1", (int(W * K) + 1, int(H * K) + 1), 0)
        self.d = ImageDraw.Draw(self.im)

    def box(self, u0, v0, u1, v1):
        self.d.rectangle([u0 * K, v0 * K, u1 * K, v1 * K], fill=1)

    def disc(self, u, v, r):
        self.d.ellipse([(u - r) * K, (v - r) * K, (u + r) * K, (v + r) * K], fill=1)

    def poly(self, pts):
        self.d.polygon([(u * K, v * K) for u, v in pts], fill=1)

    def freeze(self):
        self.px = self.im.load()

    def copy(self):
        m = Mask()
        m.im = self.im.copy()
        m.d = ImageDraw.Draw(m.im)
        m.freeze()
        return m

    def hit(self, u, v, r=0.0):
        for du, dv in ((0, 0), (r, 0), (-r, 0), (0, r), (0, -r), (.7 * r, .7 * r), (-.7 * r, .7 * r), (.7 * r, -.7 * r), (-.7 * r, -.7 * r)):
            x, y = int((u + du) * K), int((v + dv) * K)
            if not (0 <= x < self.im.width and 0 <= y < self.im.height) or self.px[x, y]:
                return True
        return False

    def fit(self, foot, anchor):
        """foot: an 'L' image, K px/mm, 255 where the item needs clear space. Returns (u, v) of the image's
        top-left corner at the clear position whose centre is nearest anchor (u, v), or None."""
        bad = np.array(self.im, dtype=np.float32)
        mk = (np.array(foot) > 0).astype(np.float32)
        (hh, ww), (hm, wm) = bad.shape, mk.shape
        if hm > hh or wm > ww:
            return None
        big = (hh + hm, ww + wm)
        c = np.fft.irfft2(np.fft.rfft2(bad, s=big) * np.fft.rfft2(mk[::-1, ::-1], s=big), s=big)[hm - 1:hh, wm - 1:ww]
        ys, xs = np.nonzero(c < 0.5)
        if len(ys) == 0:
            return None
        i = np.argmin(((xs + wm / 2) / K - anchor[0]) ** 2 + ((ys + hm / 2) / K - anchor[1]) ** 2)
        return float(xs[i]) / K, float(ys[i]) / K

    def claim(self, foot, u, v):
        self.im.paste(1, (int(round(u * K)), int(round(v * K))), foot)
        self.freeze()


def foot_rect(w, h):
    f = Image.new("L", (int(round(w * K)), int(round(h * K))), 0)
    ImageDraw.Draw(f).rectangle([0, 0, f.width, f.height], fill=255)
    return f


def foot_strokes(pts, r, pad, size):
    """Footprint of strokes: a disc of radius r about every sample point; pad mm of border."""
    f = Image.new("L", (int(round(size[0] * K)), int(round(size[1] * K))), 0)
    d = ImageDraw.Draw(f)
    for u, v in pts:
        d.ellipse([(u + pad - r) * K, (v + pad - r) * K, (u + pad + r) * K, (v + pad + r) * K], fill=255)
    return f


# ------------------------------------------------------------------------------------------ halftone sky
def sky_level(u, v):
    """Aurora: curtains that hang over the town, 0 (dark) to 1. Dark just above the skyline, fading out
    toward the top edge."""
    lift = GROUND - v                                  # height above the ground line
    warp = u + 4.2 * math.sin(v / 8.5 + 0.4) + 1.6 * math.sin(v / 3.4 + 2.0) + 0.30 * lift
    curtain = (0.5 + 0.5 * math.sin(warp / 3.3 + 0.9)) ** 2.4
    rays = 0.55 + 0.45 * math.sin(warp / 0.85 + 3.0 * math.sin(v / 13.0)) ** 2     # fine vertical streaks
    hem = min(1.0, max(0.0, (lift - 2.0) / 8.0))       # dark just above the skyline
    top = min(1.0, max(0.0, (v - 0.6) / 9.0)) ** 0.7   # fade out toward the top edge
    return min(1.0, (0.08 + 1.05 * curtain * rays) * hem * top)


def halftone(art, mask, pitch=1.0, dmin=0.26, margin=0.18):
    """Dots on a 45-degree grid over the whole sky, sized by sky_level, wherever the mask leaves room."""
    a = pitch * math.sqrt(2)
    dmax = pitch - margin
    n = 0
    j = 0
    v = 0.9
    while v < GROUND:
        u = 0.9 + (a / 2 if j % 2 else 0.0)
        while u < W - 0.8:
            d = dmax * math.sqrt(sky_level(u, v))
            if d >= dmin and not mask.hit(u, v, d / 2 + 0.12):
                art.dot(u, v, round(d, 3))
                n += 1
            u += a
        v += a / 2
        j += 1
    return n


def stars(art, mask, count=34):
    """A few small dots in the dark parts of the sky."""
    seed, placed, tries = 12345, [], 0
    while len(placed) < count and tries < 20000:
        tries += 1
        seed = (seed * 1103515245 + 12345) % 2 ** 31
        u = 1.5 + (seed % 10007) / 10007 * (W - 3.0)
        seed = (seed * 1103515245 + 12345) % 2 ** 31
        v = 1.5 + (seed % 10007) / 10007 * (GROUND - 4.5)
        seed = (seed * 1103515245 + 12345) % 2 ** 31
        d = (0.3, 0.3, 0.36, 0.45)[seed % 4]
        if sky_level(u, v) > 0.10 or mask.hit(u, v, 0.6) or any(math.hypot(u - a, v - b) < 2.2 for a, b in placed):
            continue
        placed.append((u, v))
        art.dot(u, v, d)
    return len(placed)


# ------------------------------------------------------------------------------------------ the two sides
# J7 and J6: net of each pin -> legend
SHORT = {"AUX_3V3": "3V3", "POD_3V3": "3V3", "WIND": "WIND", "RAIN": "RAIN", "VANE_PWR": "VPWR", "VANE_ADC": "VADC",
         "ONEWIRE": "1WIRE", "I2C_SDA": "SDA", "I2C_SCL": "SCL", "GND": "GND"}
TITLES = {"J7": "J7 WEATHER", "J6": "J6 POD"}
LEGEND_V, TITLE_V = 52.75, 55.2    # board v of the pin names (below the pads) and of the connector titles
                                   # (between the two rows of stitching vias)
LINES = [("LORA MESH NODE", 1.15, 0.98, 0.19), ("REV A  \u00b7  EDMONTON, ALBERTA", 0.9, 0.76, 0.15),
         ("53.5\u00b0N  113.5\u00b0W", 0.9, 0.76, 0.15)]      # text, height, width, stroke


def back_art(board):
    art = Art("B")

    # Four rasters of where things may not go (back view):
    #   hard    the edge, and every pad and hole (a solder-mask opening): nothing prints there
    #   strict  hard, every via, and what is already placed: for the legends, the warning and the QR code
    #   fine    hard, every via hole, and what is already placed: for the other text
    #   open_   hard and what is already placed: for the wordmark and the name box, which may cross vias
    #   sky     hard and a margin round everything placed: for the aurora and the stars
    hard = Mask()
    for u0, v0, u1, v1 in ((0, 0, W, 0.7), (0, H - 0.7, W, H), (0, 0, 0.7, H), (W - 0.7, 0, W, H)):
        hard.box(u0, v0, u1, v1)
    for cu, cv in ((RAD, RAD), (W - RAD, RAD), (RAD, H - RAD), (W - RAD, H - RAD)):
        for i in range(0, 91, 3):
            for rr in (RAD - 0.35, RAD + 0.2, RAD + 0.75):
                du, dv = rr * math.cos(math.radians(i)), rr * math.sin(math.radians(i))
                hard.disc(cu + (du if cu > W / 2 else -du), cv + (dv if cv > H / 2 else -dv), 0.4)
    for f in board.GetFootprints():
        for p in f.Pads():
            if p.IsOnLayer(pcbnew.B_Cu) or p.GetDrillSizeX() > 0:
                bb = p.GetBoundingBox()
                hard.box(X1 - pcbnew.ToMM(bb.GetRight()) - 0.35, pcbnew.ToMM(bb.GetTop()) - Y0 - 0.35,
                         X1 - pcbnew.ToMM(bb.GetLeft()) + 0.35, pcbnew.ToMM(bb.GetBottom()) - Y0 + 0.35)
    hard.freeze()
    strict, fine, open_, sky = hard.copy(), hard.copy(), hard.copy(), hard.copy()
    for t in board.GetTracks():
        if t.GetClass() == "PCB_VIA":
            u, v = X1 - pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y) - Y0
            strict.disc(u, v, 0.5)
            fine.disc(u, v, pcbnew.ToMM(t.GetDrillValue()) / 2 + 0.12)

    def claim(draw, margin=0.0):
        """Mark a placed item in every raster: draw(mask, grow) paints it grown by 'grow' mm."""
        for m in (strict, fine, open_):
            draw(m, 0.0)
            m.freeze()
        draw(sky, margin)
        sky.freeze()

    def claim_box(b, margin=0.0):
        claim(lambda m, g: m.box(b[0] - g, b[1] - g, b[2] + g, b[3] + g), margin)

    for m in (strict, fine, open_, sky):
        m.freeze()
    placed = {}

    # pin legends under the field connectors, in the order of the real pins (the back is mirrored, so the
    # names read right to left of the front view). The names come from the pad nets.
    for ref in ("J7", "J6"):
        fp = board.FindFootprintByReference(ref)
        pads = sorted(fp.Pads(), key=lambda p: int(p.GetNumber()))
        xs = []
        for p in pads:
            name = SHORT[p.GetNetname().split("/")[-1]]
            u = X1 - pcbnew.ToMM(p.GetPosition().x)
            art.text(u, LEGEND_V, name, size=0.8, width=0.68, thick=0.15)
            claim_box(text_box(art.items[-1], 0.15))
            xs.append(u)
        art.text(sum(xs) / len(xs), TITLE_V, TITLES[ref], size=0.8, width=0.68, thick=0.15)
        claim_box(text_box(art.items[-1], 0.15))
        placed[ref] = [p.GetNetname() for p in pads]

    # skyline, bridge and river. The skyline is one solid shape, so it must not meet a pad at all.
    sk = skyline_polygon()
    for (ua, va), (ub, vb) in zip(sk, sk[1:] + sk[:1]):
        n = max(1, int(math.hypot(ub - ua, vb - va) / 0.1))
        for i in range(n + 1):
            u, v = ua + (ub - ua) * i / n, va + (vb - va) * i / n
            if hard.hit(u, v, 0.1):
                raise SystemExit(f"the skyline meets a pad or the board edge at ({u:.1f}, {v:.1f}): move GROUND or change the squeeze")
    art.poly(sk)

    def paint_skyline(m, g):
        m.poly(sk)
        if g:
            for (ua, va), (ub, vb) in zip(sk, sk[1:]):          # a dark margin all round the silhouette
                n = max(1, int(math.hypot(ub - ua, vb - va) / 0.3))
                for i in range(n + 1):
                    m.disc(ua + (ub - ua) * i / n, va + (vb - va) * i / n, g)
    claim(paint_skyline, 0.85)
    bridge(art, hard.hit)
    claim_box((sx(0.8), sy(9.3), sx(37.4), sy(-1.0)))
    river(art, hard.hit)
    claim_box((0.0, GROUND, W, RIVER[-1][0] + 0.5))

    # the warning about the chemistry shunts, along the top edge: one line, else two, clear of every via
    for warn in (("LI-ION PACK: NO SHUNTS ON J10-J12",), ("LI-ION PACK ON J2:", "NO SHUNTS ON J10-J12")):
        ww = max(len(t) for t in warn) * 0.7 + 0.6
        foot = foot_rect(ww, len(warn) * 1.4 + 0.4)
        pos = strict.fit(foot, (15.0, 2.4))
        if pos:
            for i, line in enumerate(warn):
                art.text(pos[0] + ww / 2, pos[1] + 0.9 + 1.4 * i, line, size=0.85, width=0.7, thick=0.15)
            claim_box((pos[0], pos[1], pos[0] + ww, pos[1] + len(warn) * 1.4 + 0.4), 0.4)
            print("warning", warn, "at", pos)
            break
    else:
        raise SystemExit("no room for the shunt warning on the back")

    # QR code to the repository: modules of 0.4 mm, a quiet zone of two modules, clear of every via
    module = 0.4
    size = (29 + 4) * module
    foot = foot_rect(size + 0.6, size + 0.6)
    pos = strict.fit(foot, (9.0, 16.0))
    if pos is None:
        raise SystemExit("no room for the QR code on the back")
    qr(art, pos[0] + 0.3, pos[1] + 0.3, module, REPO_URL)
    claim_box((pos[0], pos[1], pos[0] + size + 0.6, pos[1] + size + 0.6), 0.5)
    print("QR code at", pos)

    # wordmark on one line, as big as fits, with its three lines of text under it
    for xh in (3.6, 3.4, 3.2, 3.0, 2.8, 2.6, 2.4):
        w, pad = 0.22 * xh, 0.6
        probe = Art("F")
        right = wordmark(probe, pad, pad + 1.45 * xh, xh)[0]
        size_wm = (right + pad, pad + 1.45 * xh + 0.62 * xh + pad)
        foot = foot_strokes(stroke_points(probe.items), w / 2 + 0.3, 0.0, size_wm)
        pos = open_.fit(foot, (38.5, 14.0))
        if pos and abs(pos[0] + size_wm[0] / 2 - 38.5) < 6 and abs(pos[1] + size_wm[1] / 2 - 14.0) < 3.5:
            _, pts, w = wordmark(art, pos[0] + pad, pos[1] + pad + 1.45 * xh, xh)
            claim(lambda m, g: [m.disc(p[0], p[1], w / 2 + 0.3 + g) for p in pts], 0.45)
            wm = (pos[0], pos[1], pos[0] + size_wm[0], pos[1] + size_wm[1])
            print("wordmark", xh, "at", pos)
            break
    else:
        raise SystemExit("no room for the wordmark on the back")

    # the three lines as one block, so they stay together, under the wordmark
    pad, pitch = 0.3, 2.0
    widths = [len(t) * tw + 2 * pad for t, th, tw, _ in LINES]
    bw, bh = max(widths), pitch * (len(LINES) - 1) + LINES[0][1] + 2 * pad
    foot = Image.new("L", (int(bw * K), int(bh * K)), 0)
    fd = ImageDraw.Draw(foot)
    for i, ((t, th, tw, _), lw) in enumerate(zip(LINES, widths)):
        cy = pad + LINES[0][1] / 2 + i * pitch
        fd.rectangle([(bw - lw) / 2 * K, (cy - th / 2 - pad) * K, (bw + lw) / 2 * K, (cy + th / 2 + pad) * K], fill=255)
    pos = open_.fit(foot, ((wm[0] + wm[2]) / 2 + 6.0, wm[3] + bh / 2 + 0.2))
    if pos:
        for i, (t, th, tw, thick) in enumerate(LINES):
            art.text(pos[0] + bw / 2, pos[1] + pad + LINES[0][1] / 2 + i * pitch, t, size=th, width=tw, thick=thick)
            claim_box(text_box(art.items[-1], 0.1), 1.0)
        print("text lines at", pos)
    else:
        print("no room for the text lines")

    # a box to write the node's name in: a frame with its label, the inside left bare (the biggest that fits)
    for bw, bh in ((22.0, 6.0), (20.0, 6.0), (18.0, 5.5), (16.0, 5.0), (14.0, 4.5), (12.0, 4.0)):
        foot = foot_rect(bw + 0.8, bh + 0.8)
        pos = open_.fit(foot, (28.0, 6.5))
        if pos and pos[1] + bh / 2 < 9.5:
            bu, bv = pos[0] + 0.4, pos[1] + 0.4
            art.polyline([(bu, bv), (bu + bw, bv), (bu + bw, bv + bh), (bu, bv + bh), (bu, bv)], 0.2)
            art.text(bu + 0.45 + 3.2, bv + 0.9, "NODE NAME", size=0.8, width=0.68, thick=0.15)
            claim_box((bu - 0.1, bv - 0.1, bu + bw + 0.1, bv + bh + 0.1), 0.5)
            sky.box(0.0, 0.0, bu + bw + 0.6, bv)      # no stray dots between the warning, the QR code and the box
            sky.box(0.0, 0.0, bu, bv + bh)
            sky.freeze()
            print("name box", bw, bh, "at", pos)
            break
    else:
        print("no room for the name box")

    # the sky, in what is left
    n = halftone(art, sky)
    n += stars(art, sky)
    return art, n, placed, hard.im


def front_art():
    art = Art("F")
    # function labels beside the parts they name (positions checked against pads and other labels)
    k = dict(size=1.0, width=0.8, thick=0.17, knockout=True)
    art.text(103.1, 102.2, "SOLAR", **k)
    art.text(103.1, 104.05, "7.5-24V", size=0.85, width=0.75, thick=0.14)
    art.text(94.15, 108.75, "+", size=1.1, thick=0.2)
    art.text(94.15, 115.44, "-", size=1.1, thick=0.2)
    art.text(104.6, 131.0, "J2 PACK", angle=90, **k)
    art.text(124.62, 102.15, "USER", **k)
    art.text(145.6, 138.8, "RESET", **k)
    art.text(136.2, 136.3, "STATUS", **k)
    art.text(150.95, 133.75, "GND BOND", **k)
    art.text(149.1, 121.75, "ANT", **k)
    art.text(149.1, 123.35, "915MHz", size=0.85, width=0.72, thick=0.14)
    art.text(114.9, 145.4, "ESP32", **k)
    return art


# ------------------------------------------------------------------------------------------ writing the board
def add(board, group, item):
    board.Add(item)
    group.AddItem(item)


def write(board, group, art):
    layer = pcbnew.F_SilkS if art.side == "F" else pcbnew.B_SilkS

    def pt(u, v):
        x, y = art.xy(u, v)
        return pcbnew.VECTOR2I(mm(x), mm(y))

    for it in art.items:
        if it[0] == "text":
            _, u, v, s, tw, th, thick, angle, knockout = it
            t = pcbnew.PCB_TEXT(board)
            t.SetText(s)
            t.SetLayer(layer)
            t.SetTextSize(pcbnew.VECTOR2I(mm(tw), mm(th)))
            t.SetTextThickness(mm(thick))
            t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
            t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
            t.SetTextAngleDegrees(angle)
            t.SetMirrored(art.side == "B")
            t.SetIsKnockout(knockout)
            t.SetPosition(pt(u, v))
            add(board, group, t)
            continue
        s = pcbnew.PCB_SHAPE(board)
        s.SetLayer(layer)
        if it[0] == "dot":
            s.SetShape(pcbnew.SHAPE_T_CIRCLE)
            s.SetCenter(pt(it[1], it[2]))
            s.SetEnd(pt(it[1] + it[3] / 2, it[2]))
            s.SetFilled(True)
            s.SetWidth(0)
        elif it[0] == "ring":
            s.SetShape(pcbnew.SHAPE_T_CIRCLE)
            s.SetCenter(pt(it[1], it[2]))
            s.SetEnd(pt(it[1] + it[3], it[2]))
            s.SetFilled(False)
            s.SetWidth(mm(it[4]))
        elif it[0] == "seg":
            s.SetShape(pcbnew.SHAPE_T_SEGMENT)
            s.SetStart(pt(it[1], it[2]))
            s.SetEnd(pt(it[3], it[4]))
            s.SetWidth(mm(it[5]))
        elif it[0] == "arc":
            s.SetShape(pcbnew.SHAPE_T_ARC)
            s.SetArcGeometry(pt(*it[1]), pt(*it[2]), pt(*it[3]))
            s.SetWidth(mm(it[4]))
        elif it[0] == "poly":
            s.SetShape(pcbnew.SHAPE_T_POLY)
            s.SetPolyPoints([pt(u, v) for u, v in it[1]])
            s.SetFilled(True)
            s.SetWidth(0)
        add(board, group, s)


def outline(board):
    for d in [d for d in board.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]:
        board.Delete(d)

    def shape(kind):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(kind)
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(mm(0.1))
        board.Add(s)
        return s

    def v(x, y):
        return pcbnew.VECTOR2I(mm(x), mm(y))

    r, k = RAD, RAD * (1 - math.sqrt(0.5))
    for a, b in (((X0 + r, Y0), (X1 - r, Y0)), ((X1, Y0 + r), (X1, Y1 - r)), ((X1 - r, Y1), (X0 + r, Y1)), ((X0, Y1 - r), (X0, Y0 + r))):
        s = shape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(v(*a))
        s.SetEnd(v(*b))
    for a, m_, b in (((X0, Y0 + r), (X0 + k, Y0 + k), (X0 + r, Y0)), ((X1 - r, Y0), (X1 - k, Y0 + k), (X1, Y0 + r)),
                     ((X1, Y1 - r), (X1 - k, Y1 - k), (X1 - r, Y1)), ((X0 + r, Y1), (X0 + k, Y1 - k), (X0, Y1 - r))):
        shape(pcbnew.SHAPE_T_ARC).SetArcGeometry(v(*a), v(*m_), v(*b))


def pours(board):
    """The GND pours (F.Cu, B.Cu) and the In1 ground plane: the outline inset 0.3 mm, as the 3V3 plane."""
    for z in board.Zones():
        if z.GetNetname() != "GND" or z.GetIsRuleArea() or z.GetZoneName() == "RF_GND":
            continue
        o = z.Outline()
        o.RemoveAllContours()
        o.NewOutline()
        for x, y in ((X0 + 0.3, Y0 + 0.3), (X1 - 0.3, Y0 + 0.3), (X1 - 0.3, Y1 - 0.3), (X0 + 0.3, Y1 - 0.3)):
            o.Append(mm(x), mm(y))
        z.SetNeedRefill(True)


def designators(board):
    for f in board.GetFootprints():
        ref = f.GetReference()
        if ref.rstrip("0123456789") in HIDE_PREFIXES or ref in HIDE_REFS:
            f.Reference().SetVisible(False)


def preview(art, path, k=12, under=None):
    im = Image.new("RGB", (int(W * k), int(H * k)), (24, 34, 30))
    d = ImageDraw.Draw(im)
    ox, oy = (X0, Y0) if art.side == "F" else (0, 0)
    white = (235, 235, 228)
    if under is not None:                      # what the art keeps out of: pads, holes, vias, the edge
        shade = under.convert("L").resize(im.size).point(lambda v: 70 if v else 0)
        im.paste((150, 60, 60), (0, 0), shade)

    def p(u, v):
        return ((u - ox) * k, (v - oy) * k)

    for it in art.items:
        if it[0] == "dot":
            r = it[3] / 2
            d.ellipse([p(it[1] - r, it[2] - r), p(it[1] + r, it[2] + r)], fill=white)
        elif it[0] == "ring":
            r = it[3] + it[4] / 2
            d.ellipse([p(it[1] - r, it[2] - r), p(it[1] + r, it[2] + r)], outline=white, width=max(1, int(it[4] * k)))
        elif it[0] == "seg":
            d.line([p(it[1], it[2]), p(it[3], it[4])], fill=white, width=max(1, int(it[5] * k)))
            for u, v in ((it[1], it[2]), (it[3], it[4])):
                d.ellipse([p(u - it[5] / 2, v - it[5] / 2), p(u + it[5] / 2, v + it[5] / 2)], fill=white)
        elif it[0] == "arc":
            for u, v in stroke_points([it], 0.05):
                d.ellipse([p(u - it[4] / 2, v - it[4] / 2), p(u + it[4] / 2, v + it[4] / 2)], fill=white)
        elif it[0] == "poly":
            d.polygon([p(u, v) for u, v in it[1]], fill=white)
        elif it[0] == "text":
            b = text_box(it, 0.2)
            d.rectangle([p(b[0], b[1]), p(b[2], b[3])], outline=(120, 200, 255))
            d.text(p(b[0], b[1]), it[3], fill=(120, 200, 255))
    im.save(path)


def main():
    board = pcbnew.LoadBoard(BOARD)
    if "--preview" in sys.argv:
        out = sys.argv[sys.argv.index("--preview") + 1]
        back, n, legends, hard = back_art(board)
        preview(back, os.path.join(out, "style-back.png"), under=hard)
        front = front_art()
        preview(front, os.path.join(out, "style-front.png"))
        print(f"preview: {n} dots, {len(back.items)} back items, legends {legends}")
        return
    for g in list(board.Groups()):
        if g.GetName() == GROUP:
            for item in list(g.GetItems()):
                board.Delete(item)
            board.Delete(g)
    outline(board)
    pours(board)
    designators(board)
    group = pcbnew.PCB_GROUP(board)
    group.SetName(GROUP)
    board.Add(group)
    front = front_art()
    back, n, legends, _ = back_art(board)
    write(board, group, front)
    write(board, group, back)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(BOARD)
    print(f"wrote {BOARD}: {len(front.items)} front items, {len(back.items)} back items ({n} dots)")


if __name__ == "__main__":
    main()
