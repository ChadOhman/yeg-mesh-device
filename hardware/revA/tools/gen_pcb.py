"""Create the rev A board (yeg-node.kicad_pcb) from the schematic's netlist: a starting point for layout.

Run with KiCad's own Python, after exporting the netlist:
    kicad-cli sch export netlist --format kicadsexpr -o yeg-node.net yeg-node.kicad_sch
    "C:/Program Files/KiCad/9.0/bin/python.exe" tools/gen_pcb.py yeg-node.net

It writes the outline, a 4-layer stack-up, JLCPCB-safe design rules, every footprint with its nets
and schematic link, a GND plane on In1, and a first placement by function. It refuses to overwrite
an existing board (layout is hand work from here on); pass --force to start over.
After this, keep the board in step with the schematic in KiCad: Tools > Update PCB from Schematic.
"""
import os
import re
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import netlist as N  # noqa: E402  (the schematic's source of truth, for DNP flags)

DNP = {p.ref for sh in N.SHEETS for p in sh.parts if p.dnp}

STD = "C:/Program Files/KiCad/9.0/share/kicad/footprints"
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, "yeg-node.kicad_pcb")

W, H = 75.0, 60.0      # first-pass outline (mm). Shrink once placement settles.
X0, Y0 = 100.0, 100.0  # board origin on the KiCad page
GAP = 0.8              # spacing between packed parts (mm)

# Anchors: (x, y, rotation) relative to the board's top-left corner, rotation in degrees.
# Connectors sit on edges with their openings facing out; RF parts keep to the right.
ANCHORS = {
    "J1": (7.0, 10.0, 270),    # panel input, left edge
    "J2": (8.97, 33.9, 90),    # battery, left edge. The Micro-Fit right-angle footprint's mating face
                               # is 8.97 mm from pin 1, away from the pins: 90° turns it to the left edge.
    "J3": (24.0, 3.73, 180),   # USB-C, top edge. KiCad's USB4105 footprint opens toward +y at 0°,
                               # so 180° faces the opening out; 3.73 puts the shell front on the edge.
    "U7": (40.0, 10.0, 0),     # nRF52840 module, antenna end at the top edge
    # U9, J5 and L3 below are first placements; side_mount_sma.py has the ones on the board since 29 Dec 2026
    "U9": (60.0, 14.0, 0),     # E22 radio
    "J5": (51.0, 29.0, 0),     # SMA jack below the E22 ANT pad (pin 21); centre pin is the origin
    "L3": (51.0, 23.2, 180),   # static-drain shunt, on the feed (approx; route_rf placed it by pad)
    "H1": (69.0, 45.0, 0),     # GND bond to the bulkhead
    "J7": (20.0, 53.5, 0),     # add-on cable, bottom edge
    "J6": (50.0, 53.5, 0),     # sensor pod, bottom edge
}
# Free areas (x0, y0, x1, y1), clear of the anchors and of each other.
AREAS = {
    "power": (13.0, 10.0, 32.0, 36.0),
    "power2": (1.0, 35.5, 32.0, 47.0),
    "mcu": (32.5, 19.0, 50.0, 36.0),
    "radio": (58.5, 25.5, 64.5, 40.5),
    "radio2": (50.5, 30.5, 58.5, 40.5),
    "io": (32.5, 36.5, 64.5, 47.0),
    "col1": (46.8, 0.5, 51.2, 18.5),
    "col2": (69.0, 0.5, 74.5, 26.5),
}
# Each schematic sheet fills its own area first, then overflows into the next ones listed.
ORDER = {
    "Power": ["power", "power2", "io", "col1", "col2"],
    "MCU": ["mcu", "io", "col1", "power2", "col2"],
    "Radio": ["radio2", "radio", "io", "col2", "col1", "power2"],
    "Sensors and IO": ["io", "power2", "mcu", "col1", "col2"],
}


def mm(v):
    return pcbnew.FromMM(v)


def parse_netlist(path):
    s = open(path, encoding="utf-8").read()
    comps = {}
    for block in s.split("(comp (ref ")[1:]:
        ref = re.match(r'"([^"]+)"', block).group(1)
        block = block.split("(libparts")[0]
        value = re.search(r'\(value "([^"]*)"\)', block).group(1)
        fp = re.search(r'\(footprint "([^"]*)"\)', block)
        sheet = re.search(r'\(sheetpath \(names "/([^/"]*)/?"\) \(tstamps "([^"]+)"\)', block)
        uuid = re.search(r'\(tstamps "([^"/]+)"\)\)', block).group(1)
        comps[ref] = dict(value=value, fp=fp.group(1) if fp else "", sheet=sheet.group(1),
                          path=sheet.group(2) + uuid, dnp=ref in DNP)
    nets = {}
    for m in re.finditer(r'\(net \(code "?\d+"?\) \(name "([^"]+)"\)(.*?)\)\s*(?=\(net |\)\s*\)\s*$)', s, re.S):
        for ref, pin in re.findall(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"', m.group(2)):
            nets[(ref, pin)] = m.group(1)
    return comps, nets


def load_fp(fp):
    lib, name = fp.split(":")
    path = os.path.join(HERE, "lib", "yeg.pretty") if lib == "yeg" else f"{STD}/{lib}.pretty"
    m = pcbnew.FootprintLoad(path, name)
    if m is None:
        raise SystemExit(f"cannot load footprint {fp}")
    m.SetFPID(pcbnew.LIB_ID(lib, name))
    return m


def outline(board):
    pts = [(0, 0), (W, 0), (W, H), (0, H)]
    for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetStart(pcbnew.VECTOR2I(mm(X0 + ax), mm(Y0 + ay)))
        seg.SetEnd(pcbnew.VECTOR2I(mm(X0 + bx), mm(Y0 + by)))
        seg.SetLayer(pcbnew.Edge_Cuts)
        seg.SetWidth(mm(0.1))
        board.Add(seg)


def rules(board):
    ds = board.GetDesignSettings()
    board.SetCopperLayerCount(4)
    # JLCPCB 4-layer capability is finer; these leave margin and keep the cheapest via size.
    ds.m_TrackMinWidth = mm(0.127)
    ds.m_MinClearance = mm(0.127)
    ds.m_ViasMinSize = mm(0.45)
    ds.m_MinThroughDrill = mm(0.3)   # 0.3 mm is JLCPCB's standard hole; 0.2 mm costs extra
    ds.m_CopperEdgeClearance = mm(0.3)
    nc = ds.m_NetSettings.GetDefaultNetclass()
    nc.SetClearance(mm(0.15))
    nc.SetTrackWidth(mm(0.2))
    nc.SetViaDiameter(mm(0.6))
    nc.SetViaDrill(mm(0.3))


def gnd_plane(board, layer):
    z = pcbnew.ZONE(board)
    ls = pcbnew.LSET()  # ZONE.SetLayer() ignores inner layers from Python; a layer set works
    ls.AddLayer(layer)
    z.SetLayerSet(ls)
    z.SetNetCode(board.FindNet("GND").GetNetCode())
    z.SetLocalClearance(mm(0.2))
    z.SetMinThickness(mm(0.2))
    o = z.Outline()
    o.NewOutline()
    for x, y in [(0.3, 0.3), (W - 0.3, 0.3), (W - 0.3, H - 0.3), (0.3, H - 0.3)]:
        o.Append(mm(X0 + x), mm(Y0 + y))
    board.Add(z)


def size(m):
    b = m.GetBoundingBox(False)
    return pcbnew.ToMM(b.GetWidth()), pcbnew.ToMM(b.GetHeight())


def place_at(m, x, y, rot):
    m.SetOrientationDegrees(rot)
    m.SetPosition(pcbnew.VECTOR2I(mm(X0 + x), mm(Y0 + y)))
    # move so the bounding box (not the footprint origin) is centred on (x, y)
    b = m.GetBoundingBox(False)
    c = b.GetCenter()
    m.Move(pcbnew.VECTOR2I(mm(X0 + x) - c.x, mm(Y0 + y) - c.y))


class Shelf:
    """Shelf-packs footprints left to right, row by row, into one area. Keeps its cursor between sheets."""

    def __init__(self, area):
        self.x0, self.y0, self.x1, self.y1 = area
        self.x, self.y, self.row = self.x0, self.y0, 0.0

    def put(self, m):
        w, h = size(m)
        x, y, row = self.x, self.y, self.row
        if x + w > self.x1 and x > self.x0:
            x, y, row = self.x0, y + row + GAP, 0.0
        if x + w > self.x1 or y + h > self.y1:
            return False
        place_at(m, x + w / 2, y + h / 2, m.GetOrientationDegrees())
        self.x, self.y, self.row = x + w + GAP, y, max(row, h)
        return True


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if os.path.exists(OUT) and "--force" not in sys.argv:
        raise SystemExit(f"{OUT} exists; layout is hand work now. Pass --force to start over.")
    comps, nets = parse_netlist(args[0])
    board = pcbnew.CreateEmptyBoard()
    rules(board)
    outline(board)
    for name in sorted(set(nets.values())):
        board.Add(pcbnew.NETINFO_ITEM(board, name))
    by_sheet = {}
    for ref, c in sorted(comps.items()):
        if not c["fp"]:
            continue
        m = load_fp(c["fp"])
        m.SetReference(ref)
        m.SetValue(c["value"])
        m.SetPath(pcbnew.KIID_PATH(c["path"]))
        # match the schematic symbol's attributes, or the parity check flags every difference
        m.SetDNP(c["dnp"])
        m.SetExcludedFromBOM(False)
        for pad in m.Pads():
            net = nets.get((ref, pad.GetNumber()))
            if net:
                pad.SetNet(board.FindNet(net))
        board.Add(m)
        if ref in ANCHORS:
            place_at(m, *ANCHORS[ref])
        else:
            by_sheet.setdefault(c["sheet"], []).append((ref, m))
    shelves = {k: Shelf(v) for k, v in AREAS.items()}
    parked = Shelf((2.0, H + 3, W, H + 60))
    unplaced = []
    for sheet in ["Power", "MCU", "Radio", "Sensors and IO"]:
        for ref, m in sorted(by_sheet.get(sheet, []), key=lambda rm: -size(rm[1])[1]):
            if not any(shelves[a].put(m) for a in ORDER[sheet]):
                parked.put(m)
                unplaced.append(ref)
    gnd_plane(board, pcbnew.In1_Cu)
    board.Save(OUT)
    print(f"wrote {OUT}: {len(comps)} parts, {len(set(nets.values()))} nets, {W} x {H} mm")
    if unplaced:
        print("parked off-board (no room):", unplaced)


main()
