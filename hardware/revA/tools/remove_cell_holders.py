"""One-off edit (12 Dec 2026): take the on-board cell holders off the board and cut it down to the circuit area.

Run with KiCad's own Python, once, before style_board.py:
    "C:/Program Files/KiCad/9.0/bin/python.exe" tools/remove_cell_holders.py

  * deletes the footprints BT1, BT2 (cell holders) and H6, H7 (mounting holes at the foot of the battery column)
  * deletes every GND via outside the new 69 x 58.3 mm outline
  * deletes the battery feed that ran from J2 pin 1 to the holders: all /Power/VBAT_PACK copper except the
    short run J2.1 -> via -> F1.1, which is the live path to the rest of the net (the fuse)
  * deletes the three silkscreen notes about the cells (they sat on the battery column, outside the group
    "yeg-style" that style_board.py rewrites)
  * shrinks the GND_TOP, GND_BOT and In1.Cu GND zones to the new outline inset 0.3 mm and refills the zones

It moves nothing inside the circuit area. style_board.py then draws the new outline and the artwork.
"""
import os

import wx
wx.DisableAsserts()
import pcbnew  # noqa: E402

BOARD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "yeg-node.kicad_pcb")
X0, Y0, X1, Y1 = 93.0, 100.0, 162.0, 158.3
MM = 1e6
OBSOLETE_NOTES = {"Li-ion cells: no shunts on J10-J12", "Never with a pack on J2", "18650 Li-ion only"}
KEEP_FEED = {   # live VBAT_PACK copper: (layer, from, to) of J2.1 -> via -> ... -> F1.1, and the via itself
    "via": (106.054, 131.0371),
    "B.Cu": [((101.97, 133.9), (103.1911, 133.9)), ((103.1911, 133.9), (106.054, 131.0371))],
    "F.Cu": [((106.5179, 130.5732), (106.054, 131.0371)), ((108.7954, 130.5732), (106.5179, 130.5732)),
             ((108.8554, 130.5732), (108.7954, 130.5732)), ((109.0217, 130.7395), (108.8554, 130.5732)),
             ((109.0217, 131.5717), (109.0217, 130.7395)), ((109.155, 131.705), (109.0217, 131.5717))],
}


def near(p, q):
    return abs(p.x / MM - q[0]) < 0.001 and abs(p.y / MM - q[1]) < 0.001


def keep_feed(b, t):
    if t.Type() == pcbnew.PCB_VIA_T:
        return near(t.GetPosition(), KEEP_FEED["via"])
    for a, c in KEEP_FEED[b.GetLayerName(t.GetLayer())]:
        if (near(t.GetStart(), a) and near(t.GetEnd(), c)) or (near(t.GetStart(), c) and near(t.GetEnd(), a)):
            return True
    return False


def main():
    b = pcbnew.LoadBoard(BOARD)
    for f in list(b.GetFootprints()):
        if f.GetReference() in ("BT1", "BT2", "H6", "H7"):
            b.Delete(f)
    outside = lambda p: not (X0 <= p.x / MM <= X1 and Y0 <= p.y / MM <= Y1)
    n_feed = n_gnd = 0
    for t in list(b.GetTracks()):
        if t.GetNetname().endswith("VBAT_PACK") and not keep_feed(b, t):
            b.Delete(t)
            n_feed += 1
        elif t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == "GND" and outside(t.GetPosition()):
            b.Delete(t)
            n_gnd += 1
    for d in list(b.GetDrawings()):
        if d.GetClass() == "PCB_TEXT" and d.GetText() in OBSOLETE_NOTES:
            b.Delete(d)
    for z in b.Zones():
        if z.GetNetname() == "GND" and not z.GetIsRuleArea() and z.Outline().TotalVertices() == 4 \
                and z.GetZoneName() in ("GND_TOP", "GND_BOT", ""):
            o = z.Outline()
            o.RemoveAllContours()
            o.NewOutline()
            for x, y in ((X0 + 0.3, Y0 + 0.3), (X1 - 0.3, Y0 + 0.3), (X1 - 0.3, Y1 - 0.3), (X0 + 0.3, Y1 - 0.3)):
                o.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
            z.SetNeedRefill(True)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(BOARD)
    print(f"deleted {n_feed} VBAT_PACK tracks/vias and {n_gnd} GND vias")


main()
