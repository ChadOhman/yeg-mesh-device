"""One-off edit (30 Dec 2026): wire the two LM66100 ideal diodes so USB and the battery are never joined.

Run with KiCad's own Python, once, on the board as committed in 72eee1f, after netlist.py has the change and
gen_schematic.py has written the sheets (R46's place in the schematic is read from power.kicad_sch):
    "C:/Program Files/KiCad/9.0/bin/python.exe" tools/fix_power_path_ce.py [output.kicad_pcb]
style_board.py need not follow: run after this edit it draws the same back art, item for item (checked on a copy).

U2 (battery) and U3 (USB) had CE on GND. TI's datasheet (SLVSEZ8A) gives that wiring for a single part that is
always on (section 8.3.1): both parts conducted in both directions, so USB's 5 V reached the pack. The dual
ideal-diode OR circuit (section 9.2.1, figure 15) ties each CE to the other source.

  * U2 pin 3 (CE) moves from GND to VBUS, and U3 pin 3 (CE) from GND to VBAT.
  * R46 (10k, 0402) is added from VBUS to GND: with USB unplugged it holds VBUS, and so U2's CE, at 0 V.
  * The GND via beside each CE pad goes, with its stub: it would now touch a pad of another net. Pin 2 (GND) of
    each part, and R46, get a via of their own to the In1 plane.
  * Round U3 there is room for one track and no more, so that copper is placed by hand (HAND below): pin 2
    leaves to the west on the front and reaches a new GND via; CE drops to the back through a 0.5 mm via and
    runs 0.33 mm beside I2C_SCL to the VBAT via that was already there. R46 and its two vias are placed by hand too.
  * U2's two connections are routed by the grid router of side_mount_sma.py. No other part, track or via moves.
"""
import math
import os
import re
import sys

import side_mount_sma as s
import numpy as np
import pcbnew

STD = "C:/Program Files/KiCad/9.0/share/kicad/footprints"
CE = {"U2": "VBUS", "U3": "VBAT"}       # part: the net its CE pin (3) goes to
R46 = (132.8, 126.9, 180)               # x, y, rotation: pad 2 (GND) on the left, pad 1 (VBUS) on the right
ORDER = os.environ.get("ORDER", "GND:U2,VBUS").split(",")

# Copper placed by hand: (net, layer, width, points) for tracks and (net, x, y, diameter) for vias, drill 0.3.
# The I2C_SCL track on the back runs along y = x + 1.465 here; U3's CE track keeps 0.33 mm from it (y = x + 1.932),
# which also clears LTO_IGATE's via at (127.189, 129.902) by 0.18 mm.
HAND = [
    # R46: GND via on its left, VBUS via above pad 1, on VBUS's track on the back
    ("GND", "F", 0.2, [(132.29, 126.9), (131.7, 126.9)]),
    ("GND", 131.7, 126.9, 0.6),
    ("VBUS", "F", 0.2, [(133.45, 126.9), (133.45, 126.25)]),
    ("VBUS", 133.45, 126.25, 0.6),
    ("VBUS", "B", 0.3, [(133.45, 126.25), (133.52, 126.32)]),
    # U3 pin 3 (CE) to VBAT
    ("VBAT", "F", 0.15, [(128.685, 130.061), (128.196, 130.55)]),
    ("VBAT", 128.196, 130.55, 0.5),
    ("VBAT", "B", 0.15, [(128.196, 130.55), (128.196, 130.128), (127.034, 128.966), (127.0, 129.0)]),
    # U3 pin 2 (GND) out to the west, between LTO_IGATE's via and LED_A's
    ("GND", "F", 0.15, [(128.685, 129.411), (127.9, 129.411), (127.9, 130.05), (127.45, 130.5), (127.1, 130.5), (126.9, 130.7)]),
    ("GND", 126.9, 130.7, 0.6),
]

s.WIDTH = {"VBUS": 0.15, "VBAT": 0.15}  # CE takes no current: as thin as the signal tracks here
s.CLR = 0.16                            # rule: 0.15; the masks are 0.025 mm coarse
s.VIEW = s.X0, s.Y0, s.X1, s.Y1 = 123.0, 122.0, 138.0, 140.0
s.NX, s.NY = round((s.X1 - s.X0) / s.G) + 1, round((s.Y1 - s.Y0) / s.G) + 1
F, B, v, xy = s.F, s.B, s.v, s.xy


def pad(b, ref, num):
    return next(p for p in b.FindFootprintByReference(ref).Pads() if p.GetNumber() == num)


def rewire(b):
    """Move each CE pad to its new net and take away the GND copper that hung on it."""
    for ref, net in CE.items():
        ce = pad(b, ref, "3")
        if ce.GetNetname() != "GND":
            sys.exit(f"{ref} pin 3 is on {ce.GetNetname()}, not GND: this edit has been made already")
        centre = xy(ce.GetPosition())
        near = [t for t in b.GetTracks() if t.GetNetname() == "GND" and
                math.dist(centre, xy(t.GetPosition() if t.GetClass() == "PCB_VIA" else t.GetStart())) < 1.2 and
                (t.GetClass() == "PCB_VIA" or math.dist(centre, xy(t.GetEnd())) < 1.2)]
        gone, grew = [], True
        shapes = [ce.GetEffectiveShape(F)]
        while grew:                                        # everything joined to the pad, a piece at a time
            grew = False
            for t in near:
                if t not in gone and any(t.GetEffectiveShape(F).Collide(sh, 0) for sh in shapes):
                    gone.append(t)
                    shapes.append(t.GetEffectiveShape(F))
                    grew = True
        kinds = sorted(t.GetClass() for t in gone)
        if kinds.count("PCB_VIA") != 1 or len(gone) not in (3, 4):
            sys.exit(f"{ref}: expected the link to pin 2, a stub and one via on the CE pad, found {kinds}")
        for t in gone:
            b.Delete(t)
        ce.SetNet(b.FindNet(net))
        print(f"  {ref} pin 3: GND -> {net}; removed {len(gone) - 1} GND tracks and the via beside the pad")


def add_r46(b):
    sch = open(os.path.join(s.HERE, "power.kicad_sch"), encoding="utf-8").read()
    m = re.search(r'\(uuid "([0-9a-f-]+)"\)\s*\n\s*\(property "Reference" "R46"', sch)
    if not m:
        sys.exit("R46 is not in power.kicad_sch: change netlist.py and run gen_schematic.py first")
    twin = b.FindFootprintByReference("R35")               # the same part: 10k, 0402
    sheet = b.FindFootprintByReference("U2").GetPath().AsString().rsplit("/", 1)[0]
    fp = pcbnew.FootprintLoad(f"{STD}/Resistor_SMD.pretty", "R_0402_1005Metric")
    fp.SetFPID(twin.GetFPID())
    fp.SetReference("R46")
    fp.SetValue("10k")
    fp.SetPath(pcbnew.KIID_PATH(f"{sheet}/{m.group(1)}"))
    fp.SetDNP(False)
    fp.SetExcludedFromBOM(False)
    b.Add(fp)
    x, y, rot = R46
    fp.SetPosition(v(x, y))
    fp.SetOrientationDegrees(rot)
    for p, net in zip(sorted(fp.Pads(), key=lambda p: p.GetNumber()), ("VBUS", "GND")):
        p.SetNet(b.FindNet(net))
    fp.Reference().SetVisible(False)                       # as the other passives: no label on the silkscreen
    for fld in fp.GetFields():
        if fld.GetName() in ("Datasheet", "Description"):
            fld.SetVisible(False)
    print("  R46 at", R46, "pad 1 (VBUS) at", xy(pad(b, "R46", "1").GetPosition()))


def by_hand(b):
    for item in HAND:
        net = b.FindNet(item[0])
        if isinstance(item[1], str):
            _, layer, w, pts = item
            for a, c in zip(pts, pts[1:]):
                t = pcbnew.PCB_TRACK(b)
                t.SetStart(v(*a))
                t.SetEnd(v(*c))
                t.SetWidth(round(w * s.MM))
                t.SetLayer(F if layer == "F" else B)
                t.SetNet(net)
                b.Add(t)
        else:
            _, x, y, d = item
            vi = pcbnew.PCB_VIA(b)
            vi.SetPosition(v(x, y))
            vi.SetWidth(round(d * s.MM))
            vi.SetDrill(round(0.3 * s.MM))
            vi.SetNet(net)
            b.Add(vi)
    print(f"  placed by hand: {sum(len(i[3]) - 1 for i in HAND if isinstance(i[1], str))} track segments, "
          f"{sum(1 for i in HAND if not isinstance(i[1], str))} vias")


def gnd_via(b, r, ref, num):
    """A via to the In1 plane beside a GND pad, and the stub to it: the nearest place the router can reach."""
    p = pad(b, ref, num)
    px, py = xy(p.GetPosition())
    f, k, vm = r.blocked("GND", 0.2)
    src = {(0, round((py - s.Y0) / s.G), round((px - s.X0) / s.G)): (px, py)}
    spots = sorted((math.dist((px, py), (s.X0 + i * s.G, s.Y0 + j * s.G)), j, i)
                   for j in range(s.NY) for i in range(s.NX)
                   if not vm[j, i] and math.dist((px, py), (s.X0 + i * s.G, s.Y0 + j * s.G)) < 2.5)
    best = None
    for d, j, i in spots[:400]:                            # shortest stub wins, not the nearest spot
        q = (s.X0 + i * s.G, s.Y0 + j * s.G)
        dst = {(0, j, i): q}
        res = r.search(src, dst, f, np.ones_like(k), np.ones_like(vm))
        if res and (best is None or res[0] < best[0]):
            best = (res[0], res[1], dst, q)
        if best and d * 10 > best[0]:                      # nothing further out can be shorter
            break
    if best is None:
        return None
    _, path, dst, q = best
    vi = pcbnew.PCB_VIA(b)
    vi.SetPosition(v(*q))
    vi.SetWidth(round(0.6 * s.MM))
    vi.SetDrill(round(0.3 * s.MM))
    vi.SetNet(b.FindNet("GND"))
    b.Add(vi)
    new = r.draw("GND", 0.2, path, src, dst) + [vi]
    r.items += new
    return new


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else s.BOARD
    b = pcbnew.LoadBoard(s.BOARD)
    rewire(b)
    add_r46(b)
    by_hand(b)
    r = s.Router(b, [])
    for step in ORDER:
        if step.startswith("GND:"):
            ref = step[4:]
            new = gnd_via(b, r, ref, "2")
        else:
            new = r.route(step)
        if new is None:
            b.Save(out + ".stuck.kicad_pcb")
            sys.exit(f"no way through for {step}")
        t = [i for i in new if i.GetClass() == "PCB_TRACK"]
        print(f"  {step:8s} {sum(i.GetLength() for i in t) / s.MM:5.1f} mm, {len(new) - len(t)} vias: " +
              " ".join(f"{b.GetLayerName(i.GetLayer())[0]}({xy(i.GetStart())[0]:.2f},{xy(i.GetStart())[1]:.2f})-({xy(i.GetEnd())[0]:.2f},{xy(i.GetEnd())[1]:.2f})"
                       if i.GetClass() == "PCB_TRACK" else f"via({xy(i.GetPosition())[0]:.2f},{xy(i.GetPosition())[1]:.2f})" for i in new))
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(out)
    print("saved", out)


if __name__ == "__main__":
    main()
