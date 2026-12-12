#!/usr/bin/env python3
"""Write a simple 3D model of the HanElectricity BH-18650-3 cell holder (BT1, BT2) to
../lib/yeg.3dshapes/BatteryHolder_HanElectricity_BH-18650-3.wrl.

No maker or EasyEDA model exists, so this one is drawn from HanElectricity's drawing
BH-18650-3 rev A (2015/5/3, linked from LCSC C49118397):
  body 77.8 x 20.8 mm, 21.35 mm tall; contact tabs 72.3 mm apart, 0.4 x 1.5 mm,
  3.45 mm below the board; locating pegs 2.9 mm across, 55.6 mm apart; black ABS.
The side-wall profile, wall thicknesses and the contacts' shapes are estimates from the
drawing's views: good for renders, not for clearance checks.

Footprint frame (mm): origin at the centre, + contact (pad 1) at x = +36.15, - at -36.15.
VRML is written in KiCad's 0.1 inch units with y up (footprint y is down; the holder is
symmetric in y, so only x and z matter).
"""
import math
import os

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "lib", "yeg.3dshapes", "BatteryHolder_HanElectricity_BH-18650-3.wrl")
U = 1 / 2.54  # mm to KiCad VRML units

L2, W2, H = 77.8 / 2, 20.8 / 2, 21.35   # half length, half width, height
TAB = 72.3 / 2                           # contact tab centres
PEG = 55.6 / 2                           # peg centres
FLOOR, SIDE, END = 1.2, 1.2, L2 - TAB - 0.2   # wall thicknesses (estimated)
AXIS = FLOOR + 18.5 / 2                  # cell axis height


class Mesh:
    def __init__(self):
        self.v, self.f = [], []

    def quad(self, *pts):
        i = len(self.v)
        self.v += pts
        self.f.append(list(range(i, i + len(pts))))

    def box(self, x0, x1, y0, y1, z0, z1):
        c = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
        for a, b, cc, d in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            self.quad(c[a], c[b], c[cc], c[d])

    def prism_xz(self, prof, y0, y1):
        """Extrude a convex-per-column x-z profile (list of (x, z_top), bottom at z=0) along y."""
        for (xa, za), (xb, zb) in zip(prof, prof[1:]):
            self.quad((xa, y0, 0), (xb, y0, 0), (xb, y0, zb), (xa, y0, za))
            self.quad((xa, y1, 0), (xa, y1, za), (xb, y1, zb), (xb, y1, 0))
            self.quad((xa, y0, za), (xb, y0, zb), (xb, y1, zb), (xa, y1, za))
        for x, z in (prof[0], prof[-1]):
            self.quad((x, y0, 0), (x, y0, z), (x, y1, z), (x, y1, 0))

    def cyl(self, axis, c, r, a0, a1, n=24):
        """Cylinder along 'x' or 'z' through centre c (the other two coordinates), from a0 to a1."""
        def p(t, a):
            u, w = r * math.cos(t), r * math.sin(t)
            return (a, c[0] + u, c[1] + w) if axis == "x" else (c[0] + u, c[1] + w, a)
        for k in range(n):
            t0, t1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            self.quad(p(t0, a0), p(t1, a0), p(t1, a1), p(t0, a1))
        for a in (a0, a1):
            i = len(self.v)
            self.v += [p(2 * math.pi * k / n, a) for k in range(n)]
            self.f.append(list(range(i, i + n)))


plastic, metal = Mesh(), Mesh()
# floor, end walls, side walls (higher near the ends, a finger notch in the middle)
plastic.box(-L2, L2, -W2, W2, 0, FLOOR)
for s in (-1, 1):
    plastic.box(*sorted((s * L2, s * (L2 - END))), -W2, W2, 0, H)
    plastic.cyl("z", (s * PEG, 0), 1.45, -2.5, 0)                       # locating pegs
prof = [(-(L2 - END), 18.0), (-30, 18.0), (-22, 12.5), (-10, 12.5), (-8, 7.5),
        (8, 7.5), (10, 12.5), (22, 12.5), (30, 18.0), (L2 - END, 18.0)]
for y0, y1 in ((-W2, -W2 + SIDE), (W2 - SIDE, W2)):
    plastic.prism_xz(prof, y0, y1)
# contacts: a plate on each end wall with a tab down through the board
for s in (-1, 1):
    xi = s * (TAB - 0.2)
    metal.box(*sorted((xi, xi + s * 0.4)), -4.5, 4.5, FLOOR + 1, H - 3)
    metal.box(*sorted((s * TAB - 0.2, s * TAB + 0.2)), -0.75, 0.75, -3.45, FLOOR + 1)
metal.cyl("x", (0, AXIS), 2.6, TAB - 1.4, TAB - 0.2)                     # + button
for k, r in enumerate((4.6, 4.0, 3.4, 2.8)):                              # - spring, four turns
    x = -(TAB - 0.2) + 1.2 * k
    metal.cyl("x", (0, AXIS), r, x, x + 0.5)


def shape(m, rgb, spec, shin):
    pts = ",".join(f"{x * U:.4f} {y * U:.4f} {z * U:.4f}" for x, y, z in m.v)
    idx = ",".join(" ".join(map(str, f)) + " -1" for f in m.f)
    return (f"Shape {{ appearance Appearance {{ material Material {{ diffuseColor {rgb} specularColor {spec}"
            f" ambientIntensity 0.3 shininess {shin} transparency 0 }} }}\n"
            f" geometry IndexedFaceSet {{ solid FALSE creaseAngle 0.5 coord Coordinate {{ point [{pts}] }}"
            f" coordIndex [{idx}] }} }}\n")


with open(OUT, "w", newline="\n") as fh:
    fh.write("#VRML V2.0 utf8\n# HanElectricity BH-18650-3 18650 holder, drawn by tools/gen_holder_model.py "
             "from the maker's drawing (rev A, 2015/5/3)\n")
    fh.write(shape(plastic, "0.07 0.07 0.07", "0.2 0.2 0.2", 0.2))
    fh.write(shape(metal, "0.75 0.75 0.72", "0.9 0.9 0.9", 0.6))
print("wrote", OUT, len(plastic.f) + len(metal.f), "faces")
