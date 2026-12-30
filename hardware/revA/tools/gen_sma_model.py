#!/usr/bin/env python3
"""Write a simple 3D model of the BAT Wireless BWSMA-KE-P001 side-mount SMA jack (J5) to
../lib/yeg.3dshapes/SMA_BWSMA-KE-P001.wrl.

Drawn from the mechanical drawing in the maker's datasheet (July 2025, linked from LCSC C496550):
flange 6.5 x 6.5 x 1.5 mm, 9.5 mm from the flange's board face to the mouth, 1/4-36 thread (6.25 mm),
four legs 0.9 mm square and 4 mm long with 4.2 mm between them and a 1.7 mm slot for the board, centre
pin 0.95 mm level with the top legs. The threads are plain rings and the socket depth is an estimate:
good for renders and for checking what the jack overhangs, not for mating checks.

Footprint frame (mm): origin on the board edge at the pin's axis, board toward footprint +y, mouth
toward -y. VRML is in KiCad's 0.1 inch units with y up, so model y = -footprint y. z = 0 is the top
of the board.
"""
import math
import os

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "lib", "yeg.3dshapes", "SMA_BWSMA-KE-P001.wrl")
U = 1 / 2.54      # mm to KiCad VRML units
AX = 0.45         # height of the pin's axis: centre of the 0.9 mm top legs


class Mesh:
    def __init__(self):
        self.v, self.f = [], []

    def face(self, pts):
        i = len(self.v)
        self.v += pts
        self.f.append(list(range(i, i + len(pts))))

    def box(self, x0, x1, y0, y1, z0, z1):
        c = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
        for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            self.face([c[i] for i in q])

    def ring(self, r0, r1, y0, y1, n=40):
        """Tube along y around the pin's axis; r0 = 0 gives a solid cylinder."""
        def p(r, k, y):
            t = 2 * math.pi * k / n
            return (r * math.cos(t), y, AX + r * math.sin(t))
        for k in range(n):
            self.face([p(r1, k, y0), p(r1, k + 1, y0), p(r1, k + 1, y1), p(r1, k, y1)])
            if r0:
                self.face([p(r0, k, y0), p(r0, k, y1), p(r0, k + 1, y1), p(r0, k + 1, y0)])
            for y in (y0, y1):
                self.face([p(r0, k, y), p(r1, k, y), p(r1, k + 1, y), p(r0, k + 1, y)] if r0
                          else [(0, y, AX), p(r1, k, y), p(r1, k + 1, y)])


gold, ptfe = Mesh(), Mesh()
gold.box(-3.25, 3.25, 0, 1.5, AX - 3.25, AX + 3.25)                 # flange
for x in (-2.55, 2.55):
    gold.box(x - 0.45, x + 0.45, -4, 0, 0, 0.9)                     # top legs
    gold.box(x - 0.45, x + 0.45, -4, 0, -2.6, -1.7)                 # bottom legs
gold.ring(0, 0.475, -4, 0)                                          # centre pin
gold.ring(2.1, 2.65, 1.5, 9.5)                                      # barrel
y = 4.0
while y < 8.3:
    gold.ring(2.65, 3.125, y, y + 0.42)                             # thread
    y += 0.7
gold.ring(0.35, 0.65, 1.5, 7.6)                                     # socket contact
ptfe.ring(0.65, 2.1, 1.5, 7.4)


def shape(m, rgb, spec, shin):
    pts = ",".join(f"{x * U:.4f} {y * U:.4f} {z * U:.4f}" for x, y, z in m.v)
    idx = ",".join(" ".join(map(str, f)) + " -1" for f in m.f)
    return (f"Shape {{ appearance Appearance {{ material Material {{ diffuseColor {rgb} specularColor {spec}"
            f" ambientIntensity 0.3 shininess {shin} transparency 0 }} }}\n"
            f" geometry IndexedFaceSet {{ solid FALSE creaseAngle 0.5 coord Coordinate {{ point [{pts}] }}"
            f" coordIndex [{idx}] }} }}\n")


with open(OUT, "w", newline="\n") as fh:
    fh.write("#VRML V2.0 utf8\n# BAT Wireless BWSMA-KE-P001 edge SMA jack, drawn by tools/gen_sma_model.py "
             "from the maker's datasheet drawing\n")
    fh.write(shape(gold, "0.83 0.66 0.22", "0.9 0.8 0.5", 0.5))
    fh.write(shape(ptfe, "0.93 0.93 0.91", "0.2 0.2 0.2", 0.2))
print("wrote", OUT, len(gold.f) + len(ptfe.f), "faces")
