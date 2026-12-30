"""One-off edit (29 Dec 2026): side-mount the SMA jack on the top edge and give it a straight antenna feed.

Run with KiCad's own Python, once, on the board as committed in 75300cf (netlist.py must already have
J5 as the edge-mount part):
    "C:/Program Files/KiCad/9.0/bin/python.exe" tools/side_mount_sma.py [output.kicad_pcb]

  * U9 (radio) turns 180 degrees and moves so its ANT pad faces the top edge, straight below the jack.
  * J5 becomes the BWSMA-KE-P001 edge-mount jack at that spot. The feed is one straight track.
  * L3 (static drain) sits on the feed; C19 and C20 follow U9's supply pin; R26 follows NSS.
  * In1 (GND) and In2 (3V3) are cleared under the jack's signal pad, so the 1.5 mm wide pad is referenced
    to the ground pour on B.Cu, 1.5 mm down, and not to In1, 0.21 mm down: about 35 ohm instead of 16 (check_rf_feed.py).
  * Copper of other nets that is now in the way is removed, and those nets are routed again by a small
    grid router (0.1 mm grid, two layers, 45-degree moves). Everything else on the board stays put.
  * GND vias fence the feed and the launch, and stitch the area the old jack left free.
"""
import heapq
import itertools
import math
import os
import random
import sys

import wx
wx.DisableAsserts()
import numpy as np  # noqa: E402
import pcbnew  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOARD = os.path.join(HERE, "yeg-node.kicad_pcb")
F, B = pcbnew.F_Cu, pcbnew.B_Cu
MM = 1e6

FX = 156.5                              # x of the feed, the jack and U9's ANT pad
UC = (FX - 7.0, 115.8)                  # U9 centre
EDGE = 100.0                            # top edge of the board
PLACE = {"U9": (*UC, 90), "L3": (FX - 0.7875, 105.7, 180), "C20": (148.5, 105.35, 90),
         "C19": (145.4, 105.2, 180), "R26": (144.6, 126.6, 180)}
RF_KEEP = (FX - 4.1, 100.0, FX + 4.1, 107.0)   # no other net on either outer layer: jack and feed
VIEW = (138.6, 100.0, 162.0, 136.0)     # window the router may use
G = 0.1                                 # router grid (mm)
CLR = 0.155                             # clearance with a little to spare (rule: 0.15)
VIA_R = 0.3
SEED = int(os.environ.get("SEED", "0"))
ORDER = ["VANE_PWR", "I2C_SDA", "LORA_DIO1", "NRESET", "LORA_BUSY", "LORA_MOSI", "LORA_MISO", "RAIN",
         "LORA_SCK", "LORA_RST", "EN_POD", "LORA_NSS"]     # the routing order that worked best of eight
WIDTH = {"3V3_SW": 0.3, "NRESET": 0.15, "EN_3V3_SW": 0.15}


def v(x, y):
    return pcbnew.VECTOR2I(round(x * MM), round(y * MM))


def xy(p):
    return p.x / MM, p.y / MM


# ------------------------------------------------------------------------------------------ board edits
def place(b):
    for ref, (x, y, rot) in PLACE.items():
        fp = b.FindFootprintByReference(ref)
        fp.SetOrientationDegrees(rot)
        fp.SetPosition(v(x, y))
    old = b.FindFootprintByReference("J5")
    new = pcbnew.FootprintLoad(os.path.join(HERE, "lib", "yeg.pretty"), "SMA_BWSMA-KE-P001_EdgeMount")
    new.SetFPID(pcbnew.LIB_ID("yeg", "SMA_BWSMA-KE-P001_EdgeMount"))
    new.SetReference("J5")
    new.SetValue("SMA")
    new.SetPath(old.GetPath())
    new.SetSheetname(old.GetSheetname())
    new.SetSheetfile(old.GetSheetfile())
    nets = {p.GetNumber(): p.GetNet() for p in old.Pads()}
    b.Delete(old)
    b.Add(new)
    new.SetPosition(v(FX, EDGE))
    for p in new.Pads():
        p.SetNet(nets[p.GetNumber()])
    new.Value().SetVisible(False)
    t = new.Reference()
    t.SetTextSize(v(0.9, 0.9))
    t.SetTextThickness(round(0.14 * MM))
    t.SetPosition(v(FX - 4.6, 104.6))
    for fld in new.GetFields():          # as the other parts: only reference and value show
        if fld.GetName() in ("Datasheet", "Description"):
            fld.SetVisible(False)


def rule_area(b, name, layers, box, tracks=False, vias=False, pour=False):
    z = pcbnew.ZONE(b)
    z.SetIsRuleArea(True)
    ls = pcbnew.LSET()
    for la in layers:
        ls.AddLayer(la)
    z.SetLayerSet(ls)
    z.SetZoneName(name)
    z.SetDoNotAllowTracks(tracks)
    z.SetDoNotAllowVias(vias)
    z.SetDoNotAllowCopperPour(pour)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    set_outline(z, [(box[0], box[1]), (box[2], box[1]), (box[2], box[3]), (box[0], box[3])])
    b.Add(z)


def set_outline(z, pts):
    o = z.Outline()
    o.RemoveAllContours()
    o.NewOutline()
    for x, y in pts:
        o.Append(round(x * MM), round(y * MM))


def areas(b):
    for z in list(b.Zones()):
        n = z.GetZoneName()
        if n == "no-sliver-2":           # belonged to the old jack's pour
            b.Delete(z)
        elif n.startswith("Radio module underside"):
            set_outline(z, [(UC[0] + sx * 7.48, UC[1] + sy * 6.48) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        elif n == "RF_GND":
            x0, y0, x1, y1 = RF_KEEP
            set_outline(z, [(x0, y0 + 0.3), (x1, y0 + 0.3), (x1, y1 + 1.2), (x0, y1 + 1.2)])
    rule_area(b, "J5 launch: signal pad referenced to B.Cu", [pcbnew.In1_Cu, pcbnew.In2_Cu],
              (FX - 1.1, EDGE, FX + 1.1, EDGE + 4.45), pour=True)


# ------------------------------------------------------------------------------------------ geometry
def layers_of(it):
    if it.GetClass() == "PCB_VIA":
        return (F, B)
    return tuple(la for la in (F, B) if it.IsOnLayer(la))


def poly_pts(it, layer, grow):
    s = pcbnew.SHAPE_POLY_SET()
    it.TransformShapeToPolygon(s, layer, round(grow * MM), 5000, pcbnew.ERROR_OUTSIDE)
    return [[xy(s.Outline(k).CPoint(i)) for i in range(s.Outline(k).PointCount())] for k in range(s.OutlineCount())]


X0, Y0, X1, Y1 = VIEW
NX, NY = round((X1 - X0) / G) + 1, round((Y1 - Y0) / G) + 1


def raster(polys):
    """Grid nodes inside the polygons (4x oversampled so a node counts only by its own position)."""
    k = 4
    im = Image.new("1", (NX * k, NY * k))
    d = ImageDraw.Draw(im)
    for p in polys:
        if len(p) > 2:
            d.polygon([((x - X0) / G * k, (y - Y0) / G * k) for x, y in p], fill=1, outline=1)
    return np.asarray(im)[::k, ::k]


def in_view(it):
    bb = it.GetBoundingBox()
    return not (bb.GetRight() / MM < X0 - 1 or bb.GetLeft() / MM > X1 + 1 or bb.GetBottom() / MM < Y0 - 1 or bb.GetTop() / MM > Y1 + 1)


def seg_dist(p, a, c):
    (px, py), (ax, ay), (cx, cy) = p, a, c
    dx, dy = cx - ax, cy - ay
    t = 0 if dx == dy == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    q = (ax + t * dx, ay + t * dy)
    return math.dist(p, q), q


# ------------------------------------------------------------------------------------------ removal
def net_items(b, net):
    for t in b.GetTracks():
        if t.GetNetname() == net:
            yield t


def pads(b):
    for fp in b.GetFootprints():
        yield from fp.Pads()


def inside(p, box):
    return box[0] < p[0] < box[2] and box[1] < p[1] < box[3]


def clip_out(b, t):
    """Delete a track, keeping the part of it left of the router's window."""
    a, c = xy(t.GetStart()), xy(t.GetEnd())
    if a[0] > c[0]:
        a, c = c, a
    if a[0] < X0 < c[0]:
        s = (X0 + 0.1 - a[0]) / (c[0] - a[0])
        t.SetStart(v(*a))
        t.SetEnd(v(X0 + 0.1, a[1] + s * (c[1] - a[1])))
    else:
        b.Delete(t)


def rip(b):
    moved = {"U9", "J5", "L3", "C19", "C20", "R26"}
    radio = {p.GetNetname() for p in b.FindFootprintByReference("U9").Pads()} - {"GND", "3V3", ""}
    radio = {n for n in radio if not n.startswith("unconnected")}
    gone = set()
    # every radio net, and anything of the moved parts' supply that sat at the old places
    for t in list(b.GetTracks()):
        n, a, c = t.GetNetname(), xy(t.GetStart()), xy(t.GetEnd())
        if n in radio and max(a[0], c[0]) > X0:
            gone.add(n)
            clip_out(b, t)
        elif n == "3V3" and inside(a, (147, 118, 156, 127)) or n == "RF_ANT":
            b.Delete(t)
    # whatever now collides with a moved part, the module's underside or the RF area
    under = (UC[0] - 7.5, UC[1] - 6.5, UC[0] + 7.5, UC[1] + 6.5)
    mp = [p for r in moved for p in b.FindFootprintByReference(r).Pads()]
    for t in list(b.GetTracks()):
        n = t.GetNetname()
        if n in radio or not in_view(t):
            continue
        via = t.GetClass() == "PCB_VIA"
        hit = False
        for la in layers_of(t):
            sh = t.GetEffectiveShape(la)
            for p in mp:
                if p.IsOnLayer(la) and (p.GetNetname() != n or via):
                    need = 0.31 if via and p.GetNetname() == n else 0.0
                    tgt = p.GetEffectiveShape(la)
                    if via and p.GetNetname() == n:      # same net: only keep the hole off the pad
                        hole = pcbnew.SHAPE_CIRCLE(t.GetPosition(), round(0.15 * MM))
                        hit |= tgt.Collide(hole, round(0.15 * MM))
                    else:
                        hit |= tgt.Collide(sh, round((0.25 if p.GetNetname() == "RF_ANT" else 0.15) * MM))
            for box, on in ((under, la == F), (RF_KEEP, n != "GND" or via)):
                if on and not (box is RF_KEEP and n == "GND" and not via):
                    r = pcbnew.SHAPE_RECT(v(box[0], box[1]), round((box[2] - box[0]) * MM), round((box[3] - box[1]) * MM))
                    hit |= r.Collide(sh, 0)
        if hit:
            if n not in ("GND",):
                gone.add(n)
            if via:
                b.Delete(t)
            else:
                clip_out(b, t)
    r = Router(b, [])
    for n in gone:                                       # copper left with no pad on it
        for c in r.components(n):
            if not any(i.GetClass() == "PAD" for i in c):
                for i in c:
                    b.Delete(i)
    return gone


def touches(b, p, layer, me, net):
    q = v(*p)
    for pd in pads(b):
        if pd.GetNetname() == net and pd.IsOnLayer(layer) and pd.HitTest(q):
            return True
    for t in net_items(b, net):
        if t.m_Uuid.AsString() != me and layer in layers_of(t) and t.HitTest(q, round(0.05 * MM)):
            return True
    return False


def prune(b, nets=(), keep=()):
    """Remove track ends and vias that lead nowhere (inside the window only)."""
    while True:
        dead = []
        for t in b.GetTracks():
            if (nets and t.GetNetname() not in nets) or not in_view(t) or t.GetNetname() == "GND" or t.GetNetname() in keep:
                continue
            me, net = t.m_Uuid.AsString(), t.GetNetname()
            if t.GetClass() == "PCB_VIA":
                if net == "3V3":
                    continue
                if sum(touches(b, xy(t.GetPosition()), la, me, net) for la in (F, B)) < 2:
                    dead.append(t)
            else:
                for end, other in ((t.GetStart, t.GetEnd), (t.GetEnd, t.GetStart)):
                    p, q = xy(end()), xy(other())
                    if p[0] <= X0 + 0.15 or touches(b, p, t.GetLayer(), me, net):
                        continue
                    # joined part of the way along?  then only the end beyond the last joint is dead
                    joints = []
                    for o in net_items(b, net):
                        if o.m_Uuid.AsString() != me and t.GetLayer() in layers_of(o):
                            for a in {xy(o.GetStart()), xy(o.GetEnd())}:
                                d, on = seg_dist(a, p, q)
                                if d < 0.05 and math.dist(on, q) > 0.05:
                                    joints.append((math.dist(on, p), on))
                    if joints:
                        (t.SetStart if end == t.GetStart else t.SetEnd)(v(*min(joints)[1]))
                    else:
                        dead.append(t)
                        break
        if not dead:
            return
        for t in dead:
            b.Delete(t)


# ------------------------------------------------------------------------------------------ router
class Router:
    def __init__(self, b, nets):
        self.b, self.nets = b, nets
        everything = list(itertools.chain(b.GetTracks(), pads(b)))
        self.items = [i for i in everything if in_view(i)]
        self.beyond = [i for i in everything if not in_view(i)]      # only to see what is joined out there
        self.cache = {}

    def mask(self, it, layer, grow):
        key = (it.m_Uuid.AsString(), layer, round(grow, 3))
        if key not in self.cache:
            self.cache[key] = raster(poly_pts(it, layer, grow))
        return self.cache[key]

    def fixed(self, w):
        """Nodes no track of half-width w/2 (or via) may use, whatever the net: edge, keep-outs, NPTH holes."""
        gx, gy = np.meshgrid(X0 + np.arange(NX) * G, Y0 + np.arange(NY) * G)
        out = []
        for r in (w / 2, w / 2, VIA_R):
            m = (gx > X1 - 0.31 - r) | (gy < Y0 + 0.31 + r) | (gy > Y1 - 0.01) | (gx < X0 + 0.0)
            x0, y0, x1, y1 = RF_KEEP
            m |= (gx > x0 - r) & (gx < x1 + r) & (gy < y1 + r)
            out.append(m)
        ux0, uy0, ux1, uy1 = UC[0] - 7.5, UC[1] - 6.5, UC[0] + 7.5, UC[1] + 6.5
        for k, r in ((0, w / 2 + 0.06), (2, VIA_R)):
            out[k] |= (gx > ux0 - r) & (gx < ux1 + r) & (gy > uy0 - r) & (gy < uy1 + r)
        zones = [z for f in self.b.GetFootprints() for z in f.Zones()]
        for z in zones:
            pts = [xy(z.Outline().Outline(0).CPoint(i)) for i in range(z.Outline().Outline(0).PointCount())]
            bx = (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))
            for k, la, r in ((0, F, w / 2), (1, B, w / 2), (2, F, VIA_R), (2, B, VIA_R)):
                if z.IsOnLayer(la):
                    out[k] |= (gx > bx[0] - r) & (gx < bx[2] + r) & (gy > bx[1] - r) & (gy < bx[3] + r)
        for p in self.items:
            if p.GetClass() == "PAD" and p.GetDrillSize().x and not p.IsOnLayer(F):
                hx, hy = xy(p.GetPosition())
                hr = p.GetDrillSize().x / 2 / MM
                for k, r in ((0, w / 2), (1, w / 2), (2, VIA_R)):
                    out[k] |= np.hypot(gx - hx, gy - hy) < hr + 0.26 + r
        return out

    def blocked(self, net, w):
        f, k, vm = self.fixed(w)
        for it in self.items:
            same = it.GetNetname() == net
            c = max(CLR, 0.255 if it.GetNetname() == "RF_ANT" else 0)
            for la, m in ((F, f), (B, k)):
                if la in layers_of(it):
                    if not same:
                        m |= self.mask(it, la, c + w / 2)
                        vm |= self.mask(it, la, c + VIA_R)
                    elif it.GetClass() == "PAD":         # hole at least 0.15 mm off every pad opening
                        vm |= self.mask(it, la, 0.31)
            if it.GetClass() == "PCB_VIA" and same:      # hole to hole 0.25
                vm |= self.mask(it, F, 0.26)
        return f, k, vm

    def components(self, net):
        its = [i for i in self.items + self.beyond if i.GetNetname() == net]
        par = list(range(len(its)))

        def find(i):
            while par[i] != i:
                i = par[i]
            return i
        for i, j in itertools.combinations(range(len(its)), 2):
            for la in set(layers_of(its[i])) & set(layers_of(its[j])):
                if its[i].GetEffectiveShape(la).Collide(its[j].GetEffectiveShape(la), 0):
                    par[find(i)] = find(j)
                    break
        groups = {}
        for i, it in enumerate(its):
            groups.setdefault(find(i), []).append(it)
        return list(groups.values())

    def nodes(self, group):
        """{(layer, iy, ix): exact point} where a track may start on this copper."""
        out = {}
        for it in group:
            if not in_view(it):
                continue
            if it.GetClass() == "PCB_TRACK":
                a, c, la = xy(it.GetStart()), xy(it.GetEnd()), it.GetLayer()
                n = max(1, int(math.dist(a, c) / G * 2))
                for s in range(n + 1):
                    p = (a[0] + (c[0] - a[0]) * s / n, a[1] + (c[1] - a[1]) * s / n)
                    i, j = round((p[0] - X0) / G), round((p[1] - Y0) / G)
                    if 0 <= i < NX and 0 <= j < NY:
                        _, q = seg_dist((X0 + i * G, Y0 + j * G), a, c)
                        out[(0 if la == F else 1, j, i)] = q
            else:
                x, y = xy(it.GetPosition())
                i, j = round((x - X0) / G), round((y - Y0) / G)
                if 0 <= i < NX and 0 <= j < NY:
                    for la in layers_of(it):
                        out[(0 if la == F else 1, j, i)] = (x, y)
        return out

    def search(self, src, dst, f, k, vm):
        block = (f, k)
        gi = [n[2] for n in dst]
        gj = [n[1] for n in dst]
        bx = (min(gi), max(gi), min(gj), max(gj))

        def h(i, j):
            dx = max(bx[0] - i, 0, i - bx[1])
            dy = max(bx[2] - j, 0, j - bx[3])
            return max(dx, dy) + 0.414 * min(dx, dy)
        dirs = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
        best, prev, heap = {}, {}, []
        for n in src:
            s = (*n, -1)
            best[s] = 0
            heapq.heappush(heap, (h(n[2], n[1]), 0, s))
        while heap:
            _, g, s = heapq.heappop(heap)
            if g > best.get(s, 1e9):
                continue
            la, j, i, d = s
            if (la, j, i) in dst:
                path = [s]
                while s in prev:
                    s = prev[s]
                    path.append(s)
                return g, path[::-1]
            for nd, (dx, dy) in enumerate(dirs):
                if d >= 0 and min((nd - d) % 8, (d - nd) % 8) > 1:      # no corner sharper than 45 degrees
                    continue
                a, c = i + dx, j + dy
                if not (0 <= a < NX and 0 <= c < NY) or (block[la][c, a] and (la, c, a) not in dst):
                    continue
                ng = g + (1.414 if dx and dy else 1) + (0.6 if d >= 0 and nd != d else 0)
                ns = (la, c, a, nd)
                if ng < best.get(ns, 1e9):
                    best[ns] = ng
                    prev[ns] = s
                    heapq.heappush(heap, (ng + h(a, c), ng, ns))
            if not vm[j, i]:
                ns = (1 - la, j, i, -1)
                ng = g + 14
                if ng < best.get(ns, 1e9):
                    best[ns] = ng
                    prev[ns] = s
                    heapq.heappush(heap, (ng + h(i, j), ng, ns))
        return None

    def route(self, net):
        """Join all copper of the net. Returns the items added, or None if there is no way through."""
        w = WIDTH.get(net, 0.2)
        added = []
        f, k, vm = self.blocked(net, w)
        while True:
            comps = self.components(net)
            if len(comps) < 2:
                return added
            comps.sort(key=len)
            src = self.nodes(comps[0])
            dst = {}
            for c in comps[1:]:
                dst.update(self.nodes(c))
            r = self.search(src, dst, f, k, vm) if src and dst else None
            if r is None:
                self.undo(added)
                return None
            new = self.draw(net, w, r[1], src, dst)
            added += new
            self.items += new

    def undo(self, items):
        ids = {i.m_Uuid.AsString() for i in items}
        self.items = [i for i in self.items if i.m_Uuid.AsString() not in ids]
        for i in items:
            self.b.Delete(i)

    def draw(self, net, w, path, src, dst):
        nc = self.b.FindNet(net)
        out = []
        pt = lambda s: (X0 + s[2] * G, Y0 + s[1] * G)

        def seg(a, c, la):
            if math.dist(a, c) < 1e-4:
                return
            t = pcbnew.PCB_TRACK(self.b)
            t.SetStart(v(*a))
            t.SetEnd(v(*c))
            t.SetWidth(round(w * MM))
            t.SetLayer((F, B)[la])
            t.SetNet(nc)
            self.b.Add(t)
            out.append(t)
        first, last = path[0], path[-1]
        seg(src[first[:3]], pt(first), first[0])
        i = 0
        while i < len(path) - 1:
            s, n = path[i], path[i + 1]
            if s[0] != n[0]:
                vi = pcbnew.PCB_VIA(self.b)
                vi.SetPosition(v(*pt(s)))
                vi.SetWidth(round(0.6 * MM))
                vi.SetDrill(round(0.3 * MM))
                vi.SetNet(nc)
                self.b.Add(vi)
                out.append(vi)
                i += 1
                continue
            j = i + 1
            while j + 1 < len(path) and path[j + 1][0] == s[0] and path[j + 1][3] == n[3]:
                j += 1
            seg(pt(s), pt(path[j]), s[0])
            i = j
        seg(pt(last), dst[last[:3]], last[0])
        return out


def supply(b):
    """3V3 is the In2 plane: the moved parts reach it through three vias placed by hand."""
    net = b.FindNet("3V3")
    pin, c20, c19, r26 = ((UC[0] - 1, 107.8), (148.5, 105.83), (146.35, 105.2), (144.09, 126.6))
    for a, c, w in ((pin, c20, 0.4), (c20, (147.4, 105.83), 0.4), ((147.4, 105.83), (147.4, 104.2), 0.4),
                    ((147.4, 105.2), c19, 0.4), (r26, (143.2, 126.6), 0.3)):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(v(*a))
        t.SetEnd(v(*c))
        t.SetWidth(round(w * MM))
        t.SetLayer(F)
        t.SetNet(net)
        b.Add(t)
    for p in ((147.4, 105.2), (147.4, 104.2), (143.2, 126.6)):
        vi = pcbnew.PCB_VIA(b)
        vi.SetPosition(v(*p))
        vi.SetWidth(round(0.6 * MM))
        vi.SetDrill(round(0.3 * MM))
        vi.SetNet(net)
        b.Add(vi)


def cost(items):
    """Length in mm, a via counting as 2 mm."""
    return sum(2.0 if i.GetClass() == "PCB_VIA" else i.GetLength() / MM for i in items)


def route_all(b, nets, out):
    r = Router(b, nets)
    order = sorted(nets)
    done, tries = {}, {}
    # route in turn; when a net is stuck, take out the nets it collides with and put it first
    span = lambda n: sum(1 for c in r.components(n) for _ in c)
    queue = sorted(order, key=span)
    if ORDER:
        queue = [n for n in ORDER if n in nets] + [n for n in queue if n not in ORDER]
    if SEED:                                    # try other orders: SEED=1, 2, ... then keep the best as ORDER
        random.Random(SEED).shuffle(queue)
        print("  order", queue)
    rounds = 0
    while queue:
        rounds += 1
        if rounds > 160:
            sys.exit(f"gave up: {queue}")
        n = queue.pop(0)
        res = r.route(n)
        if res is not None:
            done[n] = res
            continue
        tries[n] = tries.get(n, 0) + 1
        # which already routed nets, once lifted, open a way?  try one, then pairs, cheapest first
        cand = sorted((m for m in done if done[m]), key=lambda m: (tries.get(m, 0), len(done[m])))
        for combo in itertools.chain(((m,) for m in cand), itertools.combinations(cand, 2)):
            saved = [i for m in combo for i in done[m]]
            ids = {i.m_Uuid.AsString() for i in saved}
            keep = r.items
            r.items = [i for i in keep if i.m_Uuid.AsString() not in ids]
            res = r.route(n)
            if res is not None:
                for i in saved:
                    b.Delete(i)
                for m in combo:
                    del done[m]
                    tries[m] = tries.get(m, 0) + 1
                done[n] = res
                queue = list(combo) + queue
                print("  ripped", combo, "for", n)
                break
            r.items = keep
        else:
            for c in r.components(n):
                print("  part of", n, [(i.GetClass(), layers_of(i), xy(i.GetPosition())) for i in c][:4], "nodes", len(r.nodes(c)))
            b.Save(out + ".stuck.kicad_pcb")
            sys.exit(f"no route for {n}; routed {sorted(done)}; left {queue}")
    for _ in range(2):                          # each net again, now that the others stand
        for n in sorted(order, key=lambda m: -cost(done[m])):
            old = done[n]
            ids = {i.m_Uuid.AsString() for i in old}
            keep = r.items
            r.items = [i for i in keep if i.m_Uuid.AsString() not in ids]
            res = r.route(n)
            if res is None or cost(res) >= cost(old) - 0.01:
                if res:
                    r.undo(res)
                r.items = keep
            else:
                for i in old:
                    b.Delete(i)
                done[n] = res
    print(f"  total cost {sum(cost(x) for x in done.values()):.1f}")
    for n in order:
        t = [i for i in done[n] if i.GetClass() == "PCB_TRACK"]
        print(f"  {n:12s} {sum(i.GetLength() for i in t) / MM:6.1f} mm, {len(done[n]) - len(t)} vias")
    return r


# ------------------------------------------------------------------------------------------ ground
def ground(b):
    """The feed, GND stubs for the moved parts, the via fence and stitching for the area the old jack left."""
    gnd, rf = b.FindNet("GND"), b.FindNet("RF_ANT")
    for t in list(b.GetTracks()):
        if t.GetNetname() == "RF_ANT":
            b.Delete(t)
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(v(FX, EDGE + 2.35))
    t.SetEnd(v(FX, UC[1] - 8.0))
    t.SetWidth(round(0.29 * MM))
    t.SetLayer(F)
    t.SetNet(rf)
    b.Add(t)
    r = Router(b, [])

    def via_ok(x, y, extra=0.0):
        f, k, vm = masks
        i, j = round((x - X0) / G), round((y - Y0) / G)
        return 0 <= i < NX and 0 <= j < NY and not vm[j, i]
    global RF_KEEP
    hold, RF_KEEP = RF_KEEP, (0, 0, 0, 0)          # ground vias belong in there
    masks = r.blocked("GND", 0.3)

    def add_via(x, y):
        x, y = X0 + round((x - X0) / G) * G, Y0 + round((y - Y0) / G) * G
        if not via_ok(x, y):
            return False
        vi = pcbnew.PCB_VIA(b)
        vi.SetPosition(v(x, y))
        vi.SetWidth(round(0.6 * MM))
        vi.SetDrill(round(0.3 * MM))
        vi.SetNet(gnd)
        b.Add(vi)
        r.items.append(vi)
        gx, gy = np.meshgrid(X0 + np.arange(NX) * G, Y0 + np.arange(NY) * G)
        masks[2][np.hypot(gx - x, gy - y) < 0.95] = True          # keep fence vias about 1 mm apart
        return True
    n = 0
    # launch and feed: both sides of the pad-to-track step, then along the feed and round the legs
    fence = [(FX + s * dx, y) for y, dx in ((105.0, 1.2), (106.1, 1.2), (105.0, 2.5), (106.1, 2.6), (104.9, 3.5),
                                            (103.4, 3.7), (102.2, 3.7), (101.0, 3.7), (107.1, 3.3)) for s in (-1, 1)]
    fence = [(FX + s * 1.5, y) for y in (101.2, 102.6, 104.0) for s in (-1, 1)] + fence     # between pad 1 and the legs
    fence += [(FX - 2.7, 107.1), (FX + 1.4, 107.2)]     # none lower: style_board.py puts the QR code there
    for p in fence:
        n += add_via(*p)
    print("  fence vias:", n)
    # one via within about 1 mm of each GND pad of the moved parts
    for ref in ("U9", "C19", "C20", "L3"):
        for p in b.FindFootprintByReference(ref).Pads():
            if p.GetNetname() != "GND":
                continue
            px, py = xy(p.GetPosition())
            near = [(math.dist((px, py), xy(t.GetPosition())), xy(t.GetPosition())) for t in b.GetTracks()
                    if t.GetClass() == "PCB_VIA" and t.GetNetname() == "GND"]
            if near and min(near)[0] < 2.0:
                q = min(near)[1]
            else:
                f, k, vm = masks
                opts = sorted((math.dist((px, py), (X0 + i * G, Y0 + j * G)), X0 + i * G, Y0 + j * G)
                              for j in range(NY) for i in range(NX) if not vm[j, i]
                              and abs(X0 + i * G - px) < 3 and abs(Y0 + j * G - py) < 3)
                if not opts:
                    print("  no room for a GND via at", ref, p.GetNumber())
                    continue
                q = opts[0][1:]
                add_via(*q)
            f, k, vm = masks
            src = {(0, round((py - Y0) / G), round((px - X0) / G)): (px, py)}
            dst = {(0, round((q[1] - Y0) / G), round((q[0] - X0) / G)): q}
            res = r.search(src, dst, f, np.ones_like(k), np.ones_like(vm))
            if res:
                r.draw("GND", 0.3, res[1], src, dst)
            else:
                print("  no stub for", ref, p.GetNumber(), "(pour only)")
    # stitching on a 2.5 mm grid where there is room
    m = 0
    vs = [xy(t.GetPosition()) for t in b.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname() == "GND"]
    y = 101.2
    while y < 133.5:   # below this nothing changed
        x = 140.2
        while x < 161.5:
            under = 142 < x < 157 and 107 < y < 122.5         # the QR code's place on the back
            if not under and all(math.dist((x, y), q) > 1.8 for q in vs):
                for dx, dy in ((0, 0), (.3, 0), (-.3, 0), (0, .3), (0, -.3), (.5, .5), (-.5, .5), (.5, -.5), (-.5, -.5)):
                    if add_via(x + dx, y + dy):
                        vs.append((x + dx, y + dy))
                        m += 1
                        break
            x += 2.5
        y += 2.5
    print("  stitching vias:", m)
    RF_KEEP = hold


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else BOARD
    b = pcbnew.LoadBoard(BOARD)
    place(b)
    areas(b)
    nets = rip(b) - {"3V3", "RF_ANT"}
    supply(b)
    print("re-routing", sorted(nets))
    route_all(b, nets, out)
    prune(b, nets)
    ground(b)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(out)
    print("saved", out)


if __name__ == "__main__":
    main()
