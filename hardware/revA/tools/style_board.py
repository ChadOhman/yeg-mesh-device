"""Dress the rev A board: a full rectangle with rounded corners, function labels, a wordmark and back-side art.

Run with KiCad's own Python (it needs pcbnew and Pillow):
    "C:/Program Files/KiCad/9.0/bin/python.exe" tools/style_board.py                  # rewrite the board
    "C:/Program Files/KiCad/9.0/bin/python.exe" tools/style_board.py --preview DIR    # draw the art to PNGs only

What it changes:
  * Outline: the L becomes a 112.8 x 86.2 mm rectangle with 2 mm corners. The GND pours and the In1 plane
    grow to fill the new shelf below J6/J7, and a row of GND vias stitches its far edge.
  * Designators: passives (R, C, L, F, TH) and the mounting holes lose their silkscreen label; they stay
    on F.Fab. Parts a person touches get a function label in a knockout box instead.
  * Art: pin legends and the wordmark on the front shelf; a halftone sky, skyline, wordmark and QR code on
    the back. All of it is drawn here from primitives, so no font or image file is needed.
  * The two wordmarks are not silkscreen: they are openings in the solder mask over the ground pours,
    so they take the board's finish (gold with ENIG, tinned with HASL).

Everything it adds goes into one group, "yeg-style". A re-run deletes that group and draws it again, so
edit the art here, not in KiCad. It moves no part and no track.
"""
import math
import os
import sys

import pcbnew
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOARD = os.path.join(HERE, "yeg-node.kicad_pcb")
GROUP = "yeg-style"
REPO_URL = "https://github.com/ChadOhman/yeg-mesh-device"

X0, Y0, X1, Y1 = 93.0, 100.0, 205.8, 186.2   # board rectangle (mm, KiCad page coordinates)
RAD = 2.0                                    # corner radius
SHELF_Y = 158.3                              # the old bottom edge: the shelf is everything below it
W, H = X1 - X0, Y1 - Y0

HIDE_PREFIXES = ("R", "C", "L", "F", "TH", "H")
HIDE_REFS = {"J6", "J7", "SW1", "SW2", "D3"}  # replaced by a function label


def mm(v):
    return pcbnew.FromMM(v)


# ------------------------------------------------------------------------------------------ primitives
class Art:
    """Silkscreen primitives for one side. The back is drawn as you see it (u from the left, v down)
    and mirrored onto the board when written."""

    def __init__(self, side, mask=False):
        self.side, self.items, self.mask = side, [], mask     # mask: solder-mask openings, not silkscreen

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


def wordmark_width(xh, word="yeg-node"):
    return wordmark(Art("F"), 0.0, 0.0, xh, word)[0]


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
GROUND = 79.5          # v of the ground line on the back
HILL = (34.0, 95.0)    # the river bank the towers stand on


def skyline_height(u):
    """Height of the skyline above the ground line at u (back view, west on the left). Stylised, from
    the west: Legislature dome, the downtown towers on the bank, Hotel Macdonald, the Muttart pyramids."""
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
        slope(HILL[0], HILL[0] + 4, 0.0, 2.2), box(HILL[0] + 4, HILL[1] - 4, 2.2), slope(HILL[1] - 4, HILL[1], 2.2, 0.0),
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


def skyline_polygon(u0=HILL[0], u1=111.6, step=0.02, base=0.45):
    """One outline for the whole skyline, with a strip of ground under it."""
    n = int(round((u1 - u0) / step))
    top = [(u0 + i * step, skyline_height(u0 + i * step)) for i in range(n + 1)]
    keep = [top[0]]
    for a, b, c in zip(top, top[1:], top[2:]):      # drop points on a straight run
        if abs((b[1] - a[1]) - (c[1] - b[1])) > 1e-6:
            keep.append(b)
    keep.append(top[-1])
    pts = [(u, GROUND - h) for u, h in keep]
    return [(u0, GROUND + base)] + pts + [(u1, GROUND + base)]


def bridge(art):
    """High Level Bridge across the river, west of the bank: deck, truss and piers."""
    deck, chord, a, b = 6.1, 8.3, 1.6, 36.6
    art.seg(a, GROUND - deck, b, GROUND - deck, 0.36)
    art.seg(4.0, GROUND - chord, 33.4, GROUND - chord, 0.24)
    n = 14
    xs = [4.0 + (33.4 - 4.0) * i / n for i in range(n + 1)]
    for i, (p, q) in enumerate(zip(xs, xs[1:])):
        lo, hi = (deck, chord) if i % 2 == 0 else (chord, deck)
        art.seg(p, GROUND - lo, q, GROUND - hi, 0.18)
    art.seg(xs[0], GROUND - deck, xs[0], GROUND - chord, 0.2)
    art.seg(xs[-1], GROUND - deck, xs[-1], GROUND - chord, 0.2)
    for x in (6.6, 15.9, 25.2):                    # piers, clear of the cell-holder tabs at u = 11.2 and 32.6
        art.poly([(x - 0.32, GROUND - deck), (x + 0.32, GROUND - deck), (x + 0.6, GROUND + 0.45), (x - 0.6, GROUND + 0.45)])


def river(art, blocked):
    """Three broken wavy lines under the skyline."""
    for row, (v, phase) in enumerate([(80.8, 0.0), (82.0, 2.1), (83.15, 4.0)]):
        u, dash = 2.6 + 1.7 * row, 0
        while u < 110.5:
            length = (9.0, 4.5, 12.0, 6.0, 3.5)[(dash + 2 * row) % 5]
            pts = []
            x = u
            while x <= min(u + length, 110.8):
                y = v + 0.22 * math.sin(x / 1.5 + phase)
                if blocked(x, y, 0.3):
                    if len(pts) > 1:
                        art.polyline(pts, 0.2)
                    pts = []
                else:
                    pts.append((x, y))
                x += 0.35
            if len(pts) > 1:
                art.polyline(pts, 0.2)
            u += length + 2.4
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


# ------------------------------------------------------------------------------------------ halftone sky
class Mask:
    """A raster of the places the halftone must stay out of (back view), 20 px/mm."""
    K = 20

    def __init__(self):
        self.im = Image.new("1", (int(W * self.K) + 1, int(H * self.K) + 1), 0)
        self.d = ImageDraw.Draw(self.im)

    def box(self, u0, v0, u1, v1):
        self.d.rectangle([u0 * self.K, v0 * self.K, u1 * self.K, v1 * self.K], fill=1)

    def disc(self, u, v, r):
        self.d.ellipse([(u - r) * self.K, (v - r) * self.K, (u + r) * self.K, (v + r) * self.K], fill=1)

    def poly(self, pts):
        self.d.polygon([(u * self.K, v * self.K) for u, v in pts], fill=1)

    def freeze(self):
        self.px = self.im.load()

    def hit(self, u, v, r=0.0):
        for du, dv in ((0, 0), (r, 0), (-r, 0), (0, r), (0, -r), (.7 * r, .7 * r), (-.7 * r, .7 * r), (.7 * r, -.7 * r), (-.7 * r, -.7 * r)):
            x, y = int((u + du) * self.K), int((v + dv) * self.K)
            if not (0 <= x < self.im.width and 0 <= y < self.im.height) or self.px[x, y]:
                return True
        return False


def sky_level(u, v):
    """Aurora: curtains that hang over the river and climb the battery column, 0 (dark) to 1. It fades
    out toward the circuit area, so the art has no hard edge where the busy part of the board begins."""
    lift = GROUND - v                                  # height above the ground line
    warp = u + 5.5 * math.sin(v / 11.0 + 0.4) + 2.0 * math.sin(v / 4.3 + 2.0) + 0.30 * lift
    curtain = (0.5 + 0.5 * math.sin(warp / 3.7 + 0.9)) ** 2.4
    rays = 0.55 + 0.45 * math.sin(warp / 0.9 + 3.0 * math.sin(v / 17.0)) ** 2      # fine vertical streaks
    hem = min(1.0, max(0.0, (lift - 2.0) / 9.0))       # dark just above the skyline
    top = min(1.0, max(0.0, (v - 1.0) / 16.0)) ** 0.7  # fade out toward the top edge
    if u > COLUMN and v > BAND:                        # in the band: fade east and toward the circuit area
        inner = min(1.0, (v - BAND) / 5.0) * max(0.0, 1.0 - (u - COLUMN) / 30.0) ** 1.2
    elif v <= BAND:                                    # in the column, beside the circuit area
        inner = min(1.0, max(0.0, (COLUMN - u) / 7.0)) ** 0.8
    else:
        inner = 1.0
    return min(1.0, (0.08 + 1.05 * curtain * rays) * hem * top * inner)


COLUMN, BAND = 43.3, 58.9      # the art's inner edges: right of the battery column, top of the band


def halftone(art, mask, pitch=1.0, dmin=0.26, margin=0.18):
    """Dots on a 45-degree grid, sized by sky_level. In the column and in the band under the circuit."""
    a = pitch * math.sqrt(2)
    dmax = pitch - margin
    n = 0
    j = 0
    v = 0.9
    while v < GROUND:
        u = 0.9 + (a / 2 if j % 2 else 0.0)
        while u < W - 0.8:
            if u < COLUMN or v > BAND:
                d = dmax * math.sqrt(sky_level(u, v))
                if d >= dmin and not mask.hit(u, v, d / 2 + 0.12):
                    art.dot(u, v, round(d, 3))
                    n += 1
            u += a
        v += a / 2
        j += 1
    return n


def stars(art, mask, count=46):
    """A few small dots in the dark sky over the city."""
    seed, placed = 12345, []
    while len(placed) < count:
        seed = (seed * 1103515245 + 12345) % 2 ** 31
        u = COLUMN + 8 + (seed % 10007) / 10007 * (W - COLUMN - 10)
        seed = (seed * 1103515245 + 12345) % 2 ** 31
        v = BAND + 0.8 + (seed % 10007) / 10007 * (GROUND - BAND - 4)
        seed = (seed * 1103515245 + 12345) % 2 ** 31
        d = (0.3, 0.3, 0.36, 0.45)[seed % 4]
        if mask.hit(u, v, 0.6) or any(math.hypot(u - a, v - b) < 2.2 for a, b in placed):
            continue
        placed.append((u, v))
        art.dot(u, v, d)


# ------------------------------------------------------------------------------------------ the two sides
def back_art(board=None):
    art, mask = Art("B"), Mask()

    # keep-outs: the board edge and its corners, every pad, hole and via on the back
    for u0, v0, u1, v1 in ((0, 0, W, 0.7), (0, H - 0.7, W, H), (0, 0, 0.7, H), (W - 0.7, 0, W, H)):
        mask.box(u0, v0, u1, v1)
    for cu, cv in ((RAD, RAD), (W - RAD, RAD), (RAD, H - RAD), (W - RAD, H - RAD)):
        for i in range(0, 91, 3):
            for rr in (RAD - 0.35, RAD + 0.2, RAD + 0.75):
                du, dv = rr * math.cos(math.radians(i)), rr * math.sin(math.radians(i))
                mask.disc(cu + (du if cu > W / 2 else -du), cv + (dv if cv > H / 2 else -dv), 0.4)
    if board is not None:
        for f in board.GetFootprints():
            for p in f.Pads():
                if p.IsOnLayer(pcbnew.B_Cu) or p.GetDrillSizeX() > 0:
                    bb = p.GetBoundingBox()
                    mask.box(X1 - pcbnew.ToMM(bb.GetRight()) - 0.4, pcbnew.ToMM(bb.GetTop()) - Y0 - 0.4,
                             X1 - pcbnew.ToMM(bb.GetLeft()) + 0.4, pcbnew.ToMM(bb.GetBottom()) - Y0 + 0.4)
        for t in board.GetTracks():
            if t.GetClass() == "PCB_VIA":
                mask.disc(X1 - pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y) - Y0, 0.5)
    mask.freeze()
    solid = Mask()            # pads and edges only: what the line art must avoid
    solid.im = mask.im.copy()
    solid.d = ImageDraw.Draw(solid.im)
    solid.freeze()

    # skyline, bridge and river
    sk = skyline_polygon()
    art.poly(sk)
    mask.poly(sk)
    for (ua, va), (ub, vb) in zip(sk, sk[1:]):          # a dark margin all round the silhouette
        n = max(1, int(math.hypot(ub - ua, vb - va) / 0.3))
        for i in range(n + 1):
            mask.disc(ua + (ub - ua) * i / n, va + (vb - va) * i / n, 0.85)
    bridge(art)
    mask.box(0.8, GROUND - 9.3, 37.4, GROUND + 1)
    river(art, solid.hit)

    # wordmark and its lines of text, centred in the column
    xh = 4.0
    wm = wordmark_width(xh)
    u0, base = (43.8 - wm) / 2, 33.0
    gold = Art("B", mask=True)       # bare ground pour through the mask: the board's finish shows
    _, pts, w = wordmark(gold, u0, base, xh)
    for p in pts:
        mask.disc(p[0], p[1], w / 2 + 0.75)
    lines = [(base + 6.6, "LORA MESH NODE", 1.25, 0.2), (base + 9.2, "REV A  ·  EDMONTON, ALBERTA", 1.0, 0.16),
             (base + 11.4, "53.5°N  113.5°W", 1.0, 0.16)]
    for v, s, size, thick in lines:
        art.text(21.9, v, s, size=size, thick=thick)
        mask.box(*text_box(art.items[-1], 0.7))

    # QR code to the repository, over the pyramids
    module = 0.42
    size = (29 + 4) * module
    qu, qv = 110.9 - size, 59.6
    qr(art, qu, qv, module, REPO_URL)
    mask.box(qu - 0.7, qv - 0.7, qu + size + 0.7, qv + size + 0.7)

    mask.freeze()
    n = halftone(art, mask)
    stars(art, mask)
    return art, gold, n


# J7 and J6 pins, left to right: (x of pin 1, pitch, names)
LEGENDS = {
    "J7": (103.54, 3.81, ["3V3", "WIND", "RAIN", "VPWR", "VADC", "1WIRE", "GND", "GND"], "J7 WEATHER"),
    "J6": (136.84, 3.81, ["3V3", "SDA", "SCL", "GND"], "J6 POD"),
}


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

    # the shelf: a tab under each field connector, a leader from every pin to its name
    for x1, pitch, names, title in LEGENDS.values():
        art.text(x1 + pitch * (len(names) - 1) / 2, 160.35, title, **k)
        for i, name in enumerate(names):
            x = x1 + pitch * i
            art.seg(x, 162.4, x, 169.3, 0.15)
            art.dot(x, 162.4, 0.55)
            art.text(x, 172.6, name, size=0.95, width=0.8, thick=0.16, angle=90)

    # wordmark, revision tag and a box to write the node's name in
    # bare ground pour, like the back. The baseline keeps the tails of y and g 0.5 mm above the row of
    # stitching vias at y = 184.35, so no via is opened up.
    gold = Art("F", mask=True)
    xh, base = 3.4, 181.45
    right, _, _ = wordmark(gold, 96.6, base, xh)
    art.text(right + 4.2, base - xh / 2, "REV A", size=1.2, width=1.0, thick=0.2, knockout=True)
    art.text(142.9, 180.6, "NODE", angle=90, **k)
    art.rect(143.95, 177.75, 160.2, 183.45)
    return art, gold


# ------------------------------------------------------------------------------------------ writing the board
def add(board, group, item):
    board.Add(item)
    group.AddItem(item)


def write(board, group, art):
    layer = pcbnew.F_SilkS if art.side == "F" else pcbnew.B_SilkS
    if art.mask:
        layer = pcbnew.F_Mask if art.side == "F" else pcbnew.B_Mask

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
    """Grow the GND pours and the In1 ground plane from the L to the full rectangle."""
    for z in board.Zones():
        if z.GetNetname() != "GND" or z.Outline().TotalVertices() != 6:
            continue
        o = z.Outline()
        o.RemoveAllContours()
        o.NewOutline()
        for x, y in ((X0 + 0.3, Y0 + 0.3), (X1 - 0.3, Y0 + 0.3), (X1 - 0.3, Y1 - 0.3), (X0 + 0.3, Y1 - 0.3)):
            o.Append(mm(x), mm(y))
        z.SetNeedRefill(True)


def stitch(board):
    """GND vias along the shelf's bottom edge, 5 mm apart, tying both pours to the In1 plane."""
    net = board.FindNet("GND")
    have = {(round(pcbnew.ToMM(t.GetPosition().x), 2), round(pcbnew.ToMM(t.GetPosition().y), 2))
            for t in board.GetTracks() if t.GetClass() == "PCB_VIA"}
    x = 94.45
    while x < 160:
        if (round(x, 2), 184.35) not in have:
            via = pcbnew.PCB_VIA(board)
            via.SetPosition(pcbnew.VECTOR2I(mm(x), mm(184.35)))
            via.SetViaType(pcbnew.VIATYPE_THROUGH)
            via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
            via.SetWidth(pcbnew.F_Cu, mm(0.6))
            via.SetDrill(mm(0.3))
            via.SetNet(net)
            board.Add(via)
        x += 5.0


def designators(board):
    for f in board.GetFootprints():
        ref = f.GetReference()
        if ref.rstrip("0123456789") in HIDE_PREFIXES or ref in HIDE_REFS:
            f.Reference().SetVisible(False)


def preview(art, path, k=12):
    im = Image.new("RGB", (int(W * k), int(H * k)), (24, 34, 30))
    d = ImageDraw.Draw(im)
    ox, oy = (X0, Y0) if art.side == "F" else (0, 0)
    white = (235, 235, 228)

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
        back, gold, n = back_art(board)
        back.items += gold.items
        preview(back, os.path.join(out, "style-back.png"))
        front, front_gold = front_art()
        front.items += front_gold.items
        preview(front, os.path.join(out, "style-front.png"))
        print(f"preview: {n} halftone dots, {len(back.items)} back items")
        return
    for g in list(board.Groups()):
        if g.GetName() == GROUP:
            for item in list(g.GetItems()):
                board.Delete(item)
            board.Delete(g)
    outline(board)
    pours(board)
    stitch(board)
    designators(board)
    group = pcbnew.PCB_GROUP(board)
    group.SetName(GROUP)
    board.Add(group)
    front, front_gold = front_art()
    back, gold, n = back_art(board)
    write(board, group, front)
    write(board, group, front_gold)
    write(board, group, back)
    write(board, group, gold)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(BOARD)
    print(f"wrote {BOARD}: {len(front.items)} front items, {len(back.items)} back items ({n} halftone dots)")


main()
