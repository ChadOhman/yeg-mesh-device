"""Move vias off SMD pads and narrow three footprints' pads (rev A, 12 Dec 2026, after PCBWay's review).

One-off. It was run once, on the board as it stood at commit 0850876, and the board in the repo
already holds the result: run on the current board it finds nothing to do. It is kept so the fix can
be repeated after a re-route, because the autorouter puts vias in pads.

Run with KiCad's Python (it needs pcbnew), from hardware/revA. Without --write it only reports.
    PY="C:/Program Files/KiCad/9.0/bin/python.exe"
    "$PY" tools/move_vias_off_pads.py yeg-node.kicad_pcb --write --out stage1.kicad_pcb
    "$PY" tools/move_vias_off_pads.py stage1.kicad_pcb --manual tools/move_vias_off_pads_u7.py \
          --write --out yeg-node.kicad_pcb
    "$PY" tools/style_board.py      # redraws the back art around the new via positions
The first run takes about three minutes. Afterwards run KiCad's DRC with schematic parity: the
script checks clearances itself, with a little margin, but DRC is the real test.

The first run:
  1. Pads. J3's signal pads go from 0.30/0.60 to 0.27/0.57 mm wide and the exposed pads of U5 and
     U19 from 1.00 to 0.94 mm, which leaves 0.23 mm between pads for a solder-mask bridge (PCBWay
     needs 0.22 mm with black mask).
  2. Vias. Every via whose hole or ring lies on an SMD pad moves to the nearest clear spot beside
     the pad, except the ground vias in the exposed pads listed in KEEP. Three passes, each used
     only for what the one before could not place:
       a. a straight stub from the pad on top, and from the old via spot on the bottom;
       b. stubs found on a 0.05 mm (then 0.025 mm) grid. The bottom stub may join the via's old
          bottom route further along, and the bypassed piece is removed;
       c. the same, after taking out one neighbouring track of another net, which is then
          re-routed around the new via.
  3. Stubs left with a loose end at an old via spot are removed.
  Vias become 0.5/0.3 mm where 0.6/0.3 does not fit. Anything it cannot place is listed as FAILED.

The second run (--manual FILE) skips all of that and executes FILE: hand edits written with the
helpers near the end of this file (get_via, set_via, drop, retarget, line, connect), each of which
checks clearance and stops on a conflict. move_vias_off_pads_u7.py holds the edits for the three
vias under U7 that the passes above could not place. Its coordinates fit only the board the first
run makes from commit 0850876.

It assumes what is true of rev A: every part on the front, no arcs in the routing, tracks only on
the outer layers. The wordmarks' solder-mask openings count as keep-outs.
"""
import heapq
import math
import sys

import wx; wx.DisableAsserts()
import pcbnew

PATH = sys.argv[1]
WRITE = "--write" in sys.argv
OUT = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else PATH
MM = 1e6
b = pcbnew.LoadBoard(PATH)
F, B = pcbnew.F_Cu, pcbnew.B_Cu


def mm(v):
    return int(round(v * MM))


def V(x, y):
    return pcbnew.VECTOR2I(int(x), int(y))


# ---------------------------------------------------------------- 1. pads
fps = {f.GetReference(): f for f in b.GetFootprints()}
n = 0
for p in ([] if "--manual" in sys.argv else fps["J3"].Pads()):
    if p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD or not p.GetNumber() or p.GetNumber().startswith("S"):
        continue
    s = p.GetSize(F)
    new = {mm(0.3): mm(0.27), mm(0.6): mm(0.57)}.get(s.x)
    if new:
        p.SetSize(F, V(new, s.y)); n += 1
for ref in (() if "--manual" in sys.argv else ("U5", "U19")):
    for p in fps[ref].Pads():
        if p.GetNumber() == "7":
            s = p.GetSize(F)
            assert (s.x, s.y) == (mm(1.0), mm(1.6)), (s.x, s.y)
            p.SetSize(F, V(mm(0.94), s.y)); n += 1
print("pads narrowed:", n)

# ---------------------------------------------------------------- 2. vias
CLR = mm(0.16)         # copper clearance to other nets (rule is 0.15)
GAP = mm(0.12)         # via ring to any SMD pad of its own net: keeps the hole 0.27 mm from the opening
HOLE2HOLE = mm(0.27)   # rule is 0.25
EDGE = mm(0.35)
KEEP = {("U6", "9"), ("U5", "7")}   # deliberate ground vias in exposed pads

edge = b.GetBoardEdgesBoundingBox()


class Pad:
    def __init__(self, fp, p):
        self.fp, self.p = fp, p
        self.ref, self.num, self.net = fp.GetReference(), p.GetNumber(), p.GetNetname()
        self.smd = p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD
        self.npth = p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH
        self.layers = [l for l in (F, B) if p.IsOnLayer(l)] if self.smd else [F, B]
        self.poly = pcbnew.SHAPE_POLY_SET()
        p.TransformShapeToPolygon(self.poly, self.layers[0] if p.IsOnLayer(self.layers[0]) else F, 0, 2000,
                                  pcbnew.ERROR_OUTSIDE)
        if self.poly.OutlineCount() == 0:   # NPTH with no copper: use the hole
            self.poly = pcbnew.SHAPE_POLY_SET()
            p.TransformHoleToPolygon(self.poly, 0, 2000, pcbnew.ERROR_OUTSIDE)
        self.bb = p.GetBoundingBox()
        self.c = p.GetPosition()

    def near(self, pt, d):
        bb = self.bb
        return (bb.GetLeft() - d <= pt.x <= bb.GetRight() + d) and (bb.GetTop() - d <= pt.y <= bb.GetBottom() + d)


pads = [Pad(f, p) for f in b.GetFootprints() for p in f.Pads()
        if p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD or p.IsOnLayer(F) or p.IsOnLayer(B)]
# paste-only sub-pads have no copper
pads = [q for q in pads if q.poly.OutlineCount() > 0 and (not q.smd or q.layers)]


class Trk:
    def __init__(self, t=None, a=None, e=None, w=None, layer=None, net=None):
        if t is not None:
            a, e, w, layer, net = t.GetStart(), t.GetEnd(), t.GetWidth(), t.GetLayer(), t.GetNetname()
        self.a, self.e, self.hw, self.layer, self.net = V(a.x, a.y), V(e.x, e.y), w // 2, layer, net
        self.seg = pcbnew.SEG(self.a, self.e)
        self.x0, self.x1 = min(a.x, e.x) - self.hw, max(a.x, e.x) + self.hw
        self.y0, self.y1 = min(a.y, e.y) - self.hw, max(a.y, e.y) + self.hw

    def near(self, pt, d):
        return self.x0 - d <= pt.x <= self.x1 + d and self.y0 - d <= pt.y <= self.y1 + d


class Via:
    def __init__(self, v=None, pos=None, r=None, net=None):
        self.v = v
        if v is not None:
            pos, r, net = v.GetPosition(), v.GetWidth(F) // 2, v.GetNetname()
        self.pos, self.r, self.net = V(pos.x, pos.y), r, net
        self.hole = mm(0.15)


tracks = [Trk(t) for t in b.GetTracks() if t.Type() != pcbnew.PCB_VIA_T]
vias = [Via(t) for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]

# mask openings that are not pads: the wordmarks (keep copper changes well away) and JP1's opening
maskboxes = {F: [], B: []}
for d in b.GetDrawings():
    if d.GetLayer() in (pcbnew.F_Mask, pcbnew.B_Mask):
        bb = d.GetBoundingBox(); bb.Inflate(mm(1.0))
        maskboxes[F if d.GetLayer() == pcbnew.F_Mask else B].append(bb)
for f in b.GetFootprints():
    for d in f.GraphicalItems():
        if d.GetLayer() == pcbnew.F_Mask:
            bb = d.GetBoundingBox(); bb.Inflate(mm(0.2))
            maskboxes[F].append(bb)
keepouts = []
for z in list(b.Zones()) + [z for f in b.GetFootprints() for z in f.Zones()]:
    if z.GetIsRuleArea() and (z.GetDoNotAllowTracks() or z.GetDoNotAllowVias()):
        keepouts.append(z)
print("keepouts:", [(z.GetZoneName(), z.GetDoNotAllowTracks(), z.GetDoNotAllowVias()) for z in keepouts])


def dist(a, c):
    return math.hypot(a.x - c.x, a.y - c.y)


def in_mask(pt, layers=(F, B)):
    return any(bb.Contains(pt) for l in layers for bb in maskboxes[l])


def via_ok(pt, net, r, skip):
    if not (edge.GetLeft() + EDGE + r <= pt.x <= edge.GetRight() - EDGE - r and
            edge.GetTop() + EDGE + r <= pt.y <= edge.GetBottom() - EDGE - r):
        return "edge"
    if in_mask(pt):
        return "mask"
    for z in keepouts:
        if z.GetDoNotAllowVias() and z.Outline().Collide(pt, r):
            return "keepout"
    for q in pads:
        if not q.near(pt, r + mm(0.4)):
            continue
        if q.net != net or not q.net:
            c = mm(0.27) if (q.npth or not q.smd) else CLR
            if q.poly.Collide(pt, r + c):
                return f"pad {q.ref}.{q.num}"
        elif q.poly.Collide(pt, r + GAP):
            return f"own pad {q.ref}.{q.num}"
    for o in vias:
        if o is skip:
            continue
        d = dist(o.pos, pt)
        if d < o.hole + mm(0.15) + HOLE2HOLE:
            return "via hole"
        if o.net != net and d < o.r + r + CLR:
            return "via"
    for t in tracks:
        if t.net != net and t.near(pt, r + CLR) and t.seg.Distance(pt) < t.hw + r + CLR:
            return "track"
    return None


def seg_ok(a, e, hw, net, layer, skip):
    s = pcbnew.SEG(a, e)
    n = max(1, int(dist(a, e) / mm(0.1)))
    for i in range(n + 1):
        pt = V(a.x + (e.x - a.x) * i / n, a.y + (e.y - a.y) * i / n)
        if in_mask(pt, (layer,)):
            return "mask"
    for z in keepouts:
        if z.GetDoNotAllowTracks() and z.IsOnLayer(layer) and z.Outline().Collide(s, hw):
            return "keepout"
    mid = V((a.x + e.x) // 2, (a.y + e.y) // 2)
    reach = int(dist(a, e) / 2) + hw
    for q in pads:
        if layer not in q.layers or (q.net == net and q.net) or not q.near(mid, reach + mm(0.4)):
            continue
        c = mm(0.27) if (q.npth or not q.smd) else CLR
        if q.poly.Collide(s, hw + c):
            return f"pad {q.ref}.{q.num}"
    for o in vias:
        if o is skip or o.net == net:
            continue
        if s.Distance(o.pos) < hw + o.r + CLR:
            return "via"
    for t in tracks:
        if t.layer != layer or t.net == net or not t.near(mid, reach + CLR):
            continue
        if s.Distance(t.seg) < hw + t.hw + CLR:
            return "track"
    return None


# ---- grid router, used when no straight stub fits
G = mm(0.05)
NG = 70                     # window is +/- 3.5 mm around the old via
RCLR = mm(0.19)             # raster clearance: 0.15 rule + margin for grid steps


def raster(P, layer, hw, net):
    """Cells a track centre line of half-width hw may not use on this layer."""
    R = hw + RCLR
    blk = bytearray((2 * NG + 1) ** 2)
    W = 2 * NG + 1

    def cells(x0, y0, x1, y1):
        i0 = max(-NG, int(math.floor((x0 - P.x) / G))); i1 = min(NG, int(math.ceil((x1 - P.x) / G)))
        j0 = max(-NG, int(math.floor((y0 - P.y) / G))); j1 = min(NG, int(math.ceil((y1 - P.y) / G)))
        for j in range(j0, j1 + 1):
            for i in range(i0, i1 + 1):
                yield i, j, P.x + i * G, P.y + j * G

    half = NG * G
    def inwin(x0, y0, x1, y1):
        return x1 >= P.x - half and x0 <= P.x + half and y1 >= P.y - half and y0 <= P.y + half

    for i, j, x, y in cells(P.x - half, P.y - half, P.x + half, P.y + half):
        if not (edge.GetLeft() + EDGE + hw <= x <= edge.GetRight() - EDGE - hw and
                edge.GetTop() + EDGE + hw <= y <= edge.GetBottom() - EDGE - hw):
            blk[(j + NG) * W + i + NG] = 1
    for bb in maskboxes[layer]:
        for i, j, x, y in cells(bb.GetLeft() - hw, bb.GetTop() - hw, bb.GetRight() + hw, bb.GetBottom() + hw):
            blk[(j + NG) * W + i + NG] = 1
    for z in keepouts:
        if z.GetDoNotAllowTracks() and z.IsOnLayer(layer):
            bb = z.GetBoundingBox()
            if inwin(bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom()):
                o = z.Outline()
                for i, j, x, y in cells(bb.GetLeft() - hw, bb.GetTop() - hw, bb.GetRight() + hw, bb.GetBottom() + hw):
                    if o.Collide(V(x, y), hw):
                        blk[(j + NG) * W + i + NG] = 1
    for q in pads:
        if layer not in q.layers or (q.net == net and q.net):
            continue
        c = R + (mm(0.11) if (q.npth or not q.smd) else 0)
        bb = q.bb
        if not inwin(bb.GetLeft() - c, bb.GetTop() - c, bb.GetRight() + c, bb.GetBottom() + c):
            continue
        for i, j, x, y in cells(bb.GetLeft() - c, bb.GetTop() - c, bb.GetRight() + c, bb.GetBottom() + c):
            if q.poly.Collide(V(x, y), c):
                blk[(j + NG) * W + i + NG] = 1
    for o in vias:
        if o.net == net:
            continue
        c = o.r + R
        if not inwin(o.pos.x - c, o.pos.y - c, o.pos.x + c, o.pos.y + c):
            continue
        for i, j, x, y in cells(o.pos.x - c, o.pos.y - c, o.pos.x + c, o.pos.y + c):
            if (x - o.pos.x) ** 2 + (y - o.pos.y) ** 2 < c * c:
                blk[(j + NG) * W + i + NG] = 1
    for t in tracks:
        if t.layer != layer or t.net == net:
            continue
        c = t.hw + R
        if not inwin(t.x0 - R, t.y0 - R, t.x1 + R, t.y1 + R):
            continue
        ax, ay, ex, ey = t.a.x, t.a.y, t.e.x, t.e.y
        dx, dy = ex - ax, ey - ay
        L2 = dx * dx + dy * dy
        for i, j, x, y in cells(t.x0 - R, t.y0 - R, t.x1 + R, t.y1 + R):
            u = 0 if L2 == 0 else max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / L2))
            if (x - ax - u * dx) ** 2 + (y - ay - u * dy) ** 2 < c * c:
                blk[(j + NG) * W + i + NG] = 1
    return blk


STEPS = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
         (1, 1, 1.4142), (1, -1, 1.4142), (-1, 1, 1.4142), (-1, -1, 1.4142)]


def flood(blk, sources):
    """Dijkstra over the grid from (i, j) sources; returns distance, parent and source index per cell."""
    W = 2 * NG + 1
    INF = 1e18
    dist_ = [INF] * (W * W)
    par = [-1] * (W * W)
    root = [-1] * (W * W)
    pq = []
    for n_, (i, j) in enumerate(sources):
        if abs(i) > NG or abs(j) > NG:
            continue
        k = (j + NG) * W + i + NG
        if dist_[k] == 0.0:
            continue
        dist_[k] = 0.0
        root[k] = n_
        heapq.heappush(pq, (0.0, k))
    while pq:
        d, k = heapq.heappop(pq)
        if d > dist_[k]:
            continue
        i, j = k % W - NG, k // W - NG
        for di, dj, c in STEPS:
            ni, nj = i + di, j + dj
            if abs(ni) > NG or abs(nj) > NG:
                continue
            nk = (nj + NG) * W + ni + NG
            if blk[nk]:
                continue
            nd = d + c
            if nd < dist_[nk] - 1e-9:
                dist_[nk] = nd
                par[nk] = k
                root[nk] = root[k]
                heapq.heappush(pq, (nd, nk))
    return dist_, par, root


def joined(t, o):
    """Two same-net tracks on one layer that share copper at an end."""
    return (o.seg.Distance(t.a) <= o.hw or o.seg.Distance(t.e) <= o.hw or
            t.seg.Distance(o.a) <= t.hw or t.seg.Distance(o.e) <= t.hw)


def connected(layer, seeds, net, P):
    reach = NG * G
    pool = [t for t in tracks if t.layer == layer and t.net == net and t.near(P, reach)]
    out, todo, seen = list(seeds), list(seeds), {id(t) for t in seeds}
    while todo:
        t = todo.pop()
        for o in pool:
            if id(o) not in seen and joined(t, o):
                seen.add(id(o)); out.append(o); todo.append(o)
    return out


def linear_chain(P, t0, net, skipvia):
    """B segments leading away from P while the route is a plain unbranched line: [(trk, near, far)]."""
    if min(dist(t0.a, P), dist(t0.e, P)) > 1000:
        return None
    chain, near, cur = [], P, t0
    while len(chain) < 12:
        far = cur.e if dist(cur.a, near) <= dist(cur.e, near) else cur.a
        # a side branch landing on this segment's body ends the plain line before it
        used = {id(c[0]) for c in chain} | {id(cur)}
        others = [o for o in tracks if o.layer == B and o.net == net and id(o) not in used and joined(cur, o)]
        at_far = [o for o in others if o.seg.Distance(far) <= o.hw]
        if len(others) != len(at_far):
            break
        chain.append((cur, near, far))
        if any(o is not skipvia and o.net == net and dist(o.pos, far) < o.r for o in vias):
            break
        if any(q.net == net and B in q.layers and q.poly.Collide(far, 0) for q in pads):
            break
        if len(at_far) != 1 or min(dist(at_far[0].a, far), dist(at_far[0].e, far)) > 1000:
            break
        near, cur = far, at_far[0]
    return chain


def line_cells(P, a, e):
    n = max(1, int(dist(a, e) / (G / 2)))
    seen = set()
    for s_ in range(n + 1):
        x = a.x + (e.x - a.x) * s_ / n
        y = a.y + (e.y - a.y) * s_ / n
        ij = (int(round((x - P.x) / G)), int(round((y - P.y) / G)))
        if ij not in seen:
            seen.add(ij)
            yield ij, V(x, y)


def grid_path(P, par, k):
    W = 2 * NG + 1
    pts = []
    while k != -1:
        pts.append((k % W - NG, k // W - NG))
        k = par[k]
    pts.reverse()
    out = [pts[0]]
    for a, c, e in zip(pts, pts[1:], pts[2:]):
        if (c[0] - a[0], c[1] - a[1]) != (e[0] - c[0], e[1] - c[1]):
            out.append(c)
    if len(pts) > 1:
        out.append(pts[-1])
    return [V(P.x + i * G, P.y + j * G) for i, j in out]


def smooth(pts, hw, net, layer, skip):
    """Replace grid staircases with the longest straight runs that still clear everything."""
    out, i = [pts[0]], 0
    while i < len(pts) - 1:
        j = len(pts) - 1
        while j > i + 1 and seg_ok(pts[i], pts[j], hw, net, layer, skip):
            j -= 1
        out.append(pts[j]); i = j
    return out


POWER = {"GND", "3V3", "3V3_SW", "VBAT", "VSYS", "VIN_RAW", "CHG_CSP", "VANE_PWR"}
TIERS = [(mm(0.05), 70, mm(0.12)), (mm(0.025), 110, mm(0.06))]


def route(v, q, touch, inside, widths, tiers=None, accept=None):
    """Find a via spot and stubs to it on a grid. Returns a dict describing the change, or None."""
    global G, NG, RCLR, GAP
    P = v.pos
    if v.net in POWER:
        widths = [w for w in widths if w >= mm(0.2)]
    for G, NG, GAP in (tiers or TIERS):
        RCLR = mm(0.15) + int(0.8 * G)
        W = 2 * NG + 1
        # where a top-side stub may start: inside the pad, or on a top track already joined to it
        fsrc = []          # (ij, exact point)
        ftracks = connected(F, touch[F], v.net, P) if touch[F] else []
        chain = linear_chain(P, touch[B][0], v.net, v) if len(touch[B]) == 1 else None
        for w in widths:
            hw = w // 2
            fsrc = []
            bb = q.bb
            for j in range(-NG, NG + 1):
                y = P.y + j * G
                if not (bb.GetTop() <= y <= bb.GetBottom()):
                    continue
                for i in range(-NG, NG + 1):
                    x = P.x + i * G
                    if bb.GetLeft() <= x <= bb.GetRight() and all(
                            q.poly.Collide(V(x + a_, y + b_), 0)
                            for a_, b_ in ((hw, 0), (-hw, 0), (0, hw), (0, -hw))):
                        fsrc.append(((i, j), V(x, y)))
            if not inside and touch[F]:
                fsrc.append(((0, 0), P))
            for t in ftracks:
                fsrc += list(line_cells(P, t.a, t.e))
            if not fsrc:
                fsrc = [((0, 0), P)]
            dF, pF, rF = flood(raster(P, F, hw, v.net), [s_[0] for s_ in fsrc])
            bsrc = []          # (ij, exact point, chain index or None)
            if touch[B]:
                bw = max(mm(0.15), min(w, max(2 * t.hw for t in touch[B])))
                if chain:
                    for n_, (t, near, far) in enumerate(chain):
                        bsrc += [(ij, pt, n_) for ij, pt in line_cells(P, near, far)]
                else:
                    bsrc.append(((0, 0), P, None))
                    for t in connected(B, touch[B], v.net, P):
                        bsrc += [(ij, pt, None) for ij, pt in line_cells(P, t.a, t.e)]
                dB, pB, rB = flood(raster(P, B, bw // 2, v.net), [s_[0] for s_ in bsrc])
            cells = []
            lim = mm(6.0) / G
            for k in range(W * W):
                if dF[k] > lim or (touch[B] and dB[k] > lim):
                    continue
                cells.append((dF[k] + (dB[k] if touch[B] else 0), k))
            cells.sort()
            for r in sorted({v.r, mm(0.25)}, reverse=True):
                for cost, k in cells:
                    i, j = k % W - NG, k // W - NG
                    pt = V(P.x + i * G, P.y + j * G)
                    if via_ok(pt, v.net, r, v):
                        continue
                    segs = []
                    pts = grid_path(P, pF, k)
                    ex = fsrc[rF[k]][1]
                    if dist(ex, pts[0]) > 1000:
                        pts.insert(0, ex)
                    pts = smooth(pts, hw, v.net, F, v)
                    segs += [(a_, e_, hw, F) for a_, e_ in zip(pts, pts[1:])]
                    trim = None
                    if touch[B]:
                        pts = grid_path(P, pB, k)
                        _, ex, n_ = bsrc[rB[k]]
                        if dist(ex, pts[0]) > 1000:
                            pts.insert(0, ex)
                        pts = smooth(pts, bw // 2, v.net, B, v)
                        segs += [(a_, e_, bw // 2, B) for a_, e_ in zip(pts, pts[1:])]
                        if n_ is not None and dist(ex, P) > 1000:
                            trim = (chain, n_, ex)
                    if any(seg_ok(a_, e_, h_, v.net, l_, v) for a_, e_, h_, l_ in segs if dist(a_, e_) > 0):
                        continue
                    res = dict(pt=pt, r=r, segs=segs, cost=cost * G / MM, w=w, trim=trim)
                    if accept:
                        ok = accept(res)
                        if ok is None:
                            return None
                        if not ok:
                            continue
                    return res
    return None


MANUAL = sys.argv[sys.argv.index("--manual") + 1] if "--manual" in sys.argv else None

# which vias sit on pads
jobs = []
for v in ([] if MANUAL else vias):
    hit = None
    for q in pads:
        if not q.smd or not q.near(v.pos, v.r):
            continue
        if q.poly.Collide(v.pos, v.hole):
            hit = (q, "hole"); break
        if q.poly.Collide(v.pos, v.r) and hit is None:
            hit = (q, "ring")
    if hit and (hit[0].ref, hit[0].num) not in KEEP:
        jobs.append((v, hit[0], hit[1]))
print("vias on pads to move:", len(jobs), " kept:", sum(
    1 for v in vias for q in pads if q.smd and (q.ref, q.num) in KEEP and q.poly.Collide(v.pos, v.hole)))

CAND = sorted(((d, a) for d in [x * 0.05 for x in range(7, 61)] for a in range(0, 360, 15)),
              key=lambda t: t[0] + (0 if t[1] % 45 == 0 else 0.12))
moved = []


def add_track(a_, e_, w_, layer, net):
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(a_); t.SetEnd(e_); t.SetWidth(w_); t.SetLayer(layer); t.SetNet(net)
    b.Add(t)
    tracks.append(Trk(t))
    tracks[-1].item = t


item_of = {}
for t_ in b.GetTracks():
    if t_.Type() != pcbnew.PCB_VIA_T:
        item_of[(t_.GetStart().x, t_.GetStart().y, t_.GetEnd().x, t_.GetEnd().y, t_.GetLayer())] = t_


def board_item(t):
    return getattr(t, "item", None) or item_of[(t.a.x, t.a.y, t.e.x, t.e.y, t.layer)]


def context(v, q, kind):
    P = v.pos
    assert q.net == v.net, (q.ref, q.num, q.net, v.net)
    touch = {F: [], B: []}
    odd = []
    for t in tracks:
        if t.net != v.net or not t.near(P, v.r):
            continue
        d = t.seg.Distance(P)
        if d <= t.hw:
            touch[t.layer].append(t)
        elif d < t.hw + v.r:
            odd.append(t)
    inside = q.poly.Collide(P, 0)
    wmax = max([2 * t.hw for l in (F, B) for t in touch[l]] or [mm(0.3)])
    wmax = max(mm(0.2), min(mm(0.4), wmax))
    widths = sorted({wmax, mm(0.2), mm(0.15)}, reverse=True)
    if v.net in POWER:
        widths = [w for w in widths if w >= mm(0.2)]
    tag = f"{q.ref}.{q.num} {v.net} {kind}" + (f" [odd tracks {len(odd)}]" if odd else "")
    return P, touch, inside, widths, tag


def commit(v, res, tag):
    if res["r"] != v.r:
        v.r = res["r"]
        v.v.SetWidth(F, 2 * v.r); v.v.SetWidth(B, 2 * v.r)
    note = ""
    if res["trim"]:
        chain, n_, J = res["trim"]
        for t, near, far in chain[:n_]:
            b.Remove(board_item(t)); tracks.remove(t)
        t, near, far = chain[n_]
        it = board_item(t)
        if dist(J, far) <= 1000:
            b.Remove(it); tracks.remove(t)
        else:
            if dist(V(it.GetStart().x, it.GetStart().y), near) <= dist(V(it.GetEnd().x, it.GetEnd().y), near):
                it.SetStart(J)
            else:
                it.SetEnd(J)
            tracks.remove(t)
            nt = Trk(it); nt.item = it
            tracks.append(nt)
        note = f", joins its B route {sum(dist(c[1], c[2]) for c in chain[:n_]) / MM + dist(chain[n_][1], J) / MM:.2f} mm along"
    moved.append(f"{tag}: ROUTED {res['cost']:.2f} mm of stub in {len(res['segs'])} segments, "
                 f"{res['w']/MM:.2f} wide, via {2*v.r/MM:.2f}, grid {G/MM}{note}")
    v.pos = res["pt"]
    v.v.SetPosition(res["pt"])
    for a_, e_, h_, l_ in res["segs"]:
        if dist(a_, e_) > 0:
            add_track(a_, e_, 2 * h_, l_, v.v.GetNet())


def process(v, q, kind, use_router):
    global GAP
    GAP = mm(0.12)
    P, touch, inside, widths, tag = context(v, q, kind)
    anchor = P if inside else q.c
    two_pad = len([x for x in pads if x.fp is q.fp and x.smd]) == 2
    fpc = q.fp.GetPosition()
    if not use_router:
        for w in widths:
            hw = w // 2
            cands = []
            for d, a in CAND:
                pt = V(P.x + mm(d) * math.cos(math.radians(a)), P.y + mm(d) * math.sin(math.radians(a)))
                pen = 0.6 if two_pad and dist(pt, fpc) < dist(q.c, fpc) else 0.0   # under the part
                cands.append((d + (0 if a % 45 == 0 else 0.12) + pen, d, a, pt))
            cands.sort(key=lambda c: c[0])
            for _, d, a, pt in cands:
                if via_ok(pt, v.net, v.r, v):
                    continue
                segs = [(anchor, pt, hw, F)]
                if not inside and touch[F]:
                    segs.append((P, pt, hw, F))
                if touch[B]:
                    bw = max(mm(0.15), min(w, max(2 * t.hw for t in touch[B])))
                    segs.append((P, pt, bw // 2, B))
                if any(seg_ok(a_, e_, h_, v.net, l_, v) for a_, e_, h_, l_ in segs):
                    continue
                moved.append(f"{tag}: straight {d:.2f} mm at {a} deg, {w/MM:.2f} wide"
                             f"{', B jumper' if touch[B] else ''}")
                v.pos = pt
                v.v.SetPosition(pt)
                for a_, e_, h_, l_ in segs:
                    add_track(a_, e_, 2 * h_, l_, v.v.GetNet())
                return True
        return False
    res = route(v, q, touch, inside, widths)
    if not res:
        return False
    commit(v, res, tag)
    return True


# ---- rip-up: move one neighbouring track out of the way and re-route it around the new via
def run_of(t0, P, lim):
    """The unbranched run of tracks through t0, clipped to the box of half-size lim around P."""
    def inbox(p_):
        return abs(p_.x - P.x) <= lim and abs(p_.y - P.y) <= lim

    def walk(pt):
        out, cur = [], t0
        while len(out) < 40:
            if any(o.net == t0.net and dist(o.pos, pt) < o.r for o in vias):
                break
            if any(q.net == t0.net and t0.layer in q.layers and q.near(pt, 0) and q.poly.Collide(pt, 0) for q in pads):
                break
            nxt = [o for o in tracks if o.layer == t0.layer and o.net == t0.net and id(o) not in used
                   and o.near(pt, 0) and o.seg.Distance(pt) <= o.hw]
            if len(nxt) != 1:
                break
            o = nxt[0]
            if min(dist(o.a, pt), dist(o.e, pt)) > 1000:
                break
            far = o.e if dist(o.a, pt) <= dist(o.e, pt) else o.a
            out.append((o, pt, far)); used.add(id(o)); cur, pt = o, far
        return out

    used = {id(t0)}
    fwd = walk(t0.e)
    back = walk(t0.a)
    run = [(o, far, near) for o, near, far in reversed(back)] + [(t0, t0.a, t0.e)] + fwd
    s_ = len(back)
    dx, dy = t0.e.x - t0.a.x, t0.e.y - t0.a.y
    L2 = dx * dx + dy * dy
    u = 0 if L2 == 0 else max(0.0, min(1.0, ((P.x - t0.a.x) * dx + (P.y - t0.a.y) * dy) / L2))
    C = V(t0.a.x + u * dx, t0.a.y + u * dy)
    if not inbox(C):
        return None

    def clip(a, e):
        n = max(1, int(dist(a, e) / mm(0.02)))
        last = a
        for i in range(1, n + 1):
            p_ = V(a.x + (e.x - a.x) * i / n, a.y + (e.y - a.y) * i / n)
            if not inbox(p_):
                return last, False
            last = p_
        return e, True

    iy, start = s_, C
    while True:
        Y, whole = clip(start, run[iy][2])
        if not whole or iy == len(run) - 1:
            break
        start = run[iy][2]; iy += 1
    ix, start = s_, C
    while True:
        X, whole = clip(start, run[ix][1])
        if not whole or ix == 0:
            break
        start = run[ix][1]; ix -= 1
    if dist(X, Y) < mm(0.3):
        return None
    keep = []
    if dist(X, run[ix][1]) > 1000:
        keep.append((run[ix][1], X, 2 * run[ix][0].hw))
    if dist(Y, run[iy][2]) > 1000:
        keep.append((Y, run[iy][2], 2 * run[iy][0].hw))
    return dict(layer=t0.layer, net=t0.net, w=2 * t0.hw, X=X, Y=Y, drop=[r_[0] for r_ in run[ix:iy + 1]], keep=keep)


def try_reroute(run, res, P, v):
    """With the via at its new spot, find a new path for the dropped run. Returns its points or None."""
    old = (v.pos, v.r)
    v.pos, v.r = res["pt"], res["r"]
    tmp = [Trk(a=a_, e=e_, w=2 * h_, layer=l_, net=v.net) for a_, e_, h_, l_ in res["segs"] if dist(a_, e_) > 0]
    tracks.extend(tmp)
    try:
        W = 2 * NG + 1
        hw = run["w"] // 2
        blk = raster(P, run["layer"], hw, run["net"])
        ends = []
        for pt in (run["X"], run["Y"]):
            ci, cj = int(round((pt.x - P.x) / G)), int(round((pt.y - P.y) / G))
            ends.append((ci, cj))
            n_ = int(mm(0.15) / G) + 1
            for j in range(cj - n_, cj + n_ + 1):
                for i in range(ci - n_, ci + n_ + 1):
                    if abs(i) <= NG and abs(j) <= NG:
                        blk[(j + NG) * W + i + NG] = 0
        d_, par, _ = flood(blk, [ends[0]])
        k = (ends[1][1] + NG) * W + ends[1][0] + NG
        if d_[k] > 1e17:
            return None
        pts = [run["X"]] + grid_path(P, par, k) + [run["Y"]]
        pts = [p_ for n_, p_ in enumerate(pts) if n_ == 0 or dist(p_, pts[n_ - 1]) > 0]
        pts = smooth(pts, hw, run["net"], run["layer"], None)
        if any(seg_ok(a_, e_, hw, run["net"], run["layer"], None) for a_, e_ in zip(pts, pts[1:])):
            return None
        return pts
    finally:
        v.pos, v.r = old
        for t in tmp:
            tracks.remove(t)


TIERS_R = [(mm(0.05), 80, mm(0.06)), (mm(0.025), 120, mm(0.06))]


def process_ripup(v, q, kind):
    global G, NG, GAP, RCLR
    P, touch, inside, widths, tag = context(v, q, kind)
    for tier in TIERS_R:
        G, NG, GAP = tier
        lim = NG * G - mm(0.3)
        cands = sorted((t for t in tracks if t.net != v.net and t.near(P, mm(1.6)) and t.seg.Distance(P) < mm(1.6)),
                       key=lambda t: t.seg.Distance(P))
        tried = set()
        for t in cands:
            if id(t) in tried or t not in tracks:
                continue
            run = run_of(t, P, lim)
            if not run:
                continue
            tried |= {id(o) for o in run["drop"]}
            for o in run["drop"]:
                tracks.remove(o)
            keepT = [Trk(a=a_, e=e_, w=w_, layer=run["layer"], net=run["net"]) for a_, e_, w_ in run["keep"]]
            tracks.extend(keepT)
            state = {"n": 0, "bad": [], "plan": None}

            def accept(res):
                if state["n"] >= 12:
                    return None
                if any(dist(res["pt"], p_) < mm(0.2) for p_ in state["bad"]):
                    return False
                state["n"] += 1
                plan = try_reroute(run, res, P, v)
                if plan:
                    state["plan"] = plan
                    return True
                state["bad"].append(res["pt"])
                return False

            res = route(v, q, touch, inside, widths, tiers=[tier], accept=accept)
            for o in keepT:
                tracks.remove(o)
            if not res:
                tracks.extend(run["drop"])
                continue
            netinfo = board_item(run["drop"][0]).GetNet()
            for o in run["drop"]:
                b.Remove(board_item(o))
            for a_, e_, w_ in run["keep"]:
                add_track(a_, e_, w_, run["layer"], netinfo)
            pts = state["plan"]
            for a_, e_ in zip(pts, pts[1:]):
                add_track(a_, e_, run["w"], run["layer"], netinfo)
            lname = "F" if run["layer"] == F else "B"
            commit(v, res, tag + f" (re-routed {sum(dist(a_, e_) for a_, e_ in zip(pts, pts[1:]))/MM:.1f} mm of {run['net']} on {lname})")
            return True
    return False


oldpos = [V(j[0].pos.x, j[0].pos.y) for j in jobs]
todo = sorted(jobs, key=lambda j: (j[1].ref, j[1].num))
todo = [j for j in todo if not process(*j, use_router=False)]
print("straight stubs:", len(moved), " left for the router:", len(todo), flush=True)
while todo:
    left = [j for j in todo if not process(*j, use_router=True)]
    if len(left) == len(todo):
        break
    todo = left
print("after the router:", len(moved), " left for rip-up:", len(todo), flush=True)
CLR = mm(0.152)
while todo and "--no-ripup" not in sys.argv:
    left = []
    for j in todo:
        ok = process_ripup(*j)
        print("   rip-up", j[1].ref, j[1].num, "ok" if ok else "no", flush=True)
        if not ok:
            left.append(j)
    if len(left) == len(todo):
        break
    todo = left


# stubs left at the old via spots with nothing on their end
def loose(t, pt):
    if any(o.net == t.net and dist(o.pos, pt) <= o.r for o in vias):
        return False
    if any(q.net == t.net and t.layer in q.layers and q.near(pt, 0) and q.poly.Collide(pt, 0) for q in pads):
        return False
    return not any(o is not t and o.layer == t.layer and o.net == t.net and o.near(pt, 0)
                   and o.seg.Distance(pt) <= o.hw for o in tracks)


removed = 0
while True:
    gone = [t for t in tracks for pt in (t.a, t.e)
            if any(dist(pt, p_) < mm(0.4) for p_ in oldpos) and loose(t, pt)]
    if not gone:
        break
    for t in {id(t): t for t in gone}.values():
        b.Remove(board_item(t)); tracks.remove(t); removed += 1
print("loose stubs removed:", removed)



# ---- hand edits (--manual script): small helpers over the same obstacle lists
def P_(x, y):
    return V(mm(x), mm(y))


def get_via(net, x, y):
    c = [o for o in vias if o.net == net and dist(o.pos, P_(x, y)) < mm(0.05)]
    assert len(c) == 1, (net, x, y, len(c))
    return c[0]


def set_via(o, x, y, dia=None):
    o.pos = P_(x, y)
    o.v.SetPosition(o.pos)
    if dia:
        o.r = mm(dia) // 2
        o.v.SetWidth(F, 2 * o.r); o.v.SetWidth(B, 2 * o.r)
    why = via_ok(o.pos, o.net, o.r, o)
    assert why is None, ("via", o.net, x, y, why)


def get_track(net, layer, x0, y0, x1, y1):
    a, e = P_(x0, y0), P_(x1, y1)
    c = [t for t in tracks if t.net == net and t.layer == layer and
         ((dist(t.a, a) < mm(0.01) and dist(t.e, e) < mm(0.01)) or (dist(t.a, e) < mm(0.01) and dist(t.e, a) < mm(0.01)))]
    assert len(c) == 1, (net, x0, y0, x1, y1, len(c))
    return c[0]


def drop(net, layer, x0, y0, x1, y1):
    t = get_track(net, layer, x0, y0, x1, y1)
    b.Remove(board_item(t)); tracks.remove(t)


def retarget(net, layer, x0, y0, x1, y1, nx, ny):
    """Move the (x0, y0) end of a track to (nx, ny)."""
    t = get_track(net, layer, x0, y0, x1, y1)
    it = board_item(t)
    old, new = P_(x0, y0), P_(nx, ny)
    if dist(V(it.GetStart().x, it.GetStart().y), old) <= dist(V(it.GetEnd().x, it.GetEnd().y), old):
        it.SetStart(new)
    else:
        it.SetEnd(new)
    tracks.remove(t)
    nt = Trk(it); nt.item = it
    tracks.append(nt)


def netinfo(net):
    return b.FindNet(net)


def line(net, layer, w, *xy):
    """Straight tracks through the given points, each checked for clearance."""
    pts = [P_(x, y) for x, y in xy]
    for a_, e_ in zip(pts, pts[1:]):
        why = seg_ok(a_, e_, mm(w) // 2, net, layer, None)
        assert why is None, ("line", net, a_.x / MM, a_.y / MM, e_.x / MM, e_.y / MM, why)
        add_track(a_, e_, mm(w), layer, netinfo(net))


def connect(net, layer, w, x0, y0, x1, y1):
    """Grid-route a track between two points, around whatever is in the way."""
    global G, NG, RCLR
    A, Z = P_(x0, y0), P_(x1, y1)
    G = mm(0.025)
    RCLR = mm(0.15) + int(0.8 * G)
    P = V((A.x + Z.x) // 2, (A.y + Z.y) // 2)
    NG = int((dist(A, Z) / 2 + mm(1.5)) / G)
    W = 2 * NG + 1
    hw = mm(w) // 2
    blk = raster(P, layer, hw, net)
    ends = []
    for pt in (A, Z):
        ci, cj = int(round((pt.x - P.x) / G)), int(round((pt.y - P.y) / G))
        ends.append((ci, cj))
        n_ = int(mm(0.15) / G) + 1
        for j in range(cj - n_, cj + n_ + 1):
            for i in range(ci - n_, ci + n_ + 1):
                if abs(i) <= NG and abs(j) <= NG:
                    blk[(j + NG) * W + i + NG] = 0
    d_, par, _ = flood(blk, [ends[0]])
    k = (ends[1][1] + NG) * W + ends[1][0] + NG
    assert d_[k] < 1e17, ("connect: no path", net, x0, y0, x1, y1)
    pts = [A] + grid_path(P, par, k) + [Z]
    pts = [p_ for n_, p_ in enumerate(pts) if n_ == 0 or dist(p_, pts[n_ - 1]) > 0]
    pts = smooth(pts, hw, net, layer, None)
    for a_, e_ in zip(pts, pts[1:]):
        why = seg_ok(a_, e_, hw, net, layer, None)
        assert why is None, ("connect", net, a_.x / MM, a_.y / MM, e_.x / MM, e_.y / MM, why)
        add_track(a_, e_, mm(w), layer, netinfo(net))
    print(f"   connect {net} {'F' if layer == F else 'B'}: {len(pts) - 1} segments, "
          f"{sum(dist(a_, e_) for a_, e_ in zip(pts, pts[1:])) / MM:.2f} mm")


if MANUAL:
    CLR = mm(0.152)
    GAP = mm(0.06)
    exec(compile(open(MANUAL, encoding="utf-8").read(), MANUAL, "exec"))

for m in moved:
    print("  moved", m)
print("moved", len(moved), "failed", len(todo))
for v, q, kind in todo:
    print(f"  FAILED {q.ref}.{q.num} {v.net} {kind} at ({v.pos.x/MM:.3f},{v.pos.y/MM:.3f})")

if WRITE:
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(OUT)
    print("wrote", OUT)
