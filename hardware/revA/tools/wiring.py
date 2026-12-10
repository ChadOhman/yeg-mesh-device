"""Wired layout for gen_schematic.py.

Each "anchor" (IC, connector, transistor) is drawn with its support parts
next to it:

* A pin on the left or right side gets a horizontal rail. Two-pin parts on
  that net hang down from the rail on real wires, and the rail ends in a
  power symbol or a global label.
* Hanging parts whose far net is local (e.g. an RC compensation network)
  continue downward in a chain.
* Rails are staggered: a lower pin's rail and label stay clear of the parts
  hanging from the pins above it, so wires never cross.
* Pins on the top or bottom of a symbol get a short stub and a power symbol
  or label.
* Parts with no anchor on the sheet are drawn on short rails of their own.

Connections between anchors use global labels (they are often on other
sheets). The generator's output is checked by comparing kicad-cli's netlist
against the previous version, so layout changes can't change connectivity.
"""

GRID = 2.54
HANG_PITCH = 12.7      # spacing between parts hanging from one rail (room for value text)
LABEL_CHAR = 1.05       # approximate label text width per character (mm)
BLOCK_GAP = 20.32
POWER_NETS = {"GND", "3V3", "3V3_SW", "VSYS", "VBAT", "VBUS", "VCHG", "POD_3V3", "AUX_3V3"}


def snap(v):
    return round(round(v / GRID) * GRID, 2)


def rot_xy(px, py, rot):
    """Library pin offset (y up) -> screen offset (y down) for a symbol rotated rot degrees."""
    sx, sy = px, -py
    return {0: (sx, sy), 90: (sy, -sx), 180: (-sx, -sy), 270: (-sy, sx)}[rot]


def pin_side(ang, rot):
    """Side of the body a pin sits on, after rotation: 'L', 'R', 'T', 'B'."""
    a = (ang + rot) % 360   # direction from the pin's end toward the body
    return {0: "L", 180: "R", 90: "B", 270: "T"}[a]


class Drawing:
    """Collects schematic items and a rough bounding box."""

    def __init__(self, G, sheet_path):
        self.G, self.path = G, sheet_path
        self.items, self.symbols = [], []      # text s-exprs; (part, x, y, rot)
        self.pts = []
        self.n = 0
        self.pwr = 0

    _serial = [0]

    def _id(self, *k):
        Drawing._serial[0] += 1
        return self.G.uid(self.path, "w", str(Drawing._serial[0]), *k)

    def wire(self, x1, y1, x2, y2):
        if (x1, y1) == (x2, y2):
            return
        self.items.append(f'(wire (pts (xy {x1:.2f} {y1:.2f}) (xy {x2:.2f} {y2:.2f})) (stroke (width 0) (type default))'
                          f' (uuid {self.G.q(self._id())}))')
        self.pts += [(x1, y1), (x2, y2)]

    def junction(self, x, y):
        self.items.append(f'(junction (at {x:.2f} {y:.2f}) (diameter 0) (color 0 0 0 0) (uuid {self.G.q(self._id())}))')

    def no_connect(self, x, y):
        self.items.append(f'(no_connect (at {x:.2f} {y:.2f}) (uuid {self.G.q(self._id())}))')
        self.pts.append((x, y))

    def label(self, net, x, y, direction):
        """Global label whose body extends in screen direction 'L','R','U','D' from (x, y)."""
        ang = {"R": 0, "U": 90, "L": 180, "D": 270}[direction]
        just = "left" if ang in (0, 90) else "right"
        self.items.append(
            f'(global_label {self.G.q(net)} (shape passive) (at {x:.2f} {y:.2f} {ang}) (fields_autoplaced yes)'
            f' (effects (font (size 1.27 1.27)) (justify {just})) (uuid {self.G.q(self._id())})'
            f' (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {x:.2f} {y:.2f} 0)'
            f' (effects (font (size 1.27 1.27)) (hide yes))))')
        L = LABEL_CHAR * len(net) + 3
        dx, dy = {"R": (L, 0), "L": (-L, 0), "U": (0, -L), "D": (0, L)}[direction]
        self.pts += [(x, y), (x + dx, y + dy), (x + dx * 0 + 1.5, y + 1.5), (x - 1.5, y - 1.5)]

    def power(self, net, x, y, direction):
        """Power symbol at (x, y) whose body points in screen direction 'U','D','L','R'."""
        lib = "power:GND" if net == "GND" else "power:VCC"
        natural = "D" if net == "GND" else "U"
        order = ["U", "L", "D", "R"]        # +90 degrees each, counter-clockwise on screen
        rot = ((order.index(direction) - order.index(natural)) % 4) * 90
        self.pwr += 1
        ref = f"#PWR{self.G.pwr_counter():03d}"
        self.symbols.append(("power", lib, ref, net, x, y, rot))
        dx, dy = {"U": (0, -4), "D": (0, 4), "L": (-4 - len(net), 0), "R": (4 + len(net), 0)}[direction]
        self.pts += [(x, y), (x + dx, y + dy), (x - 2, y - 2), (x + 2, y + 2)]

    def terminal(self, net, x, y, direction, local=False):
        """End a wire at (x, y) with a power symbol, a global label, or (for nets wired
        entirely here) a small local label that just names the net."""
        if net in POWER_NETS:
            self.power(net, x, y, direction)
        elif local:
            self.local_label(net, x, y, direction)
        else:
            self.label(net, x, y, direction)

    def local_label(self, net, x, y, direction):
        ang = {"R": 0, "U": 90, "L": 180, "D": 270}[direction]
        just = "left" if ang in (0, 90) else "right"
        self.items.append(f'(label {self.G.q(net)} (at {x:.2f} {y:.2f} {ang}) (fields_autoplaced yes)'
                          f' (effects (font (size 1.27 1.27)) (justify {just} bottom)) (uuid {self.G.q(self._id())}))')
        L = LABEL_CHAR * len(net)
        dx, dy = {"R": (L, 0), "L": (-L, 0), "U": (0, -L), "D": (0, L)}[direction]
        self.pts += [(x, y), (x + dx, y + dy)]

    def place(self, part, x, y, rot):
        self.symbols.append(("part", part, x, y, rot))
        for num, name, px, py, ang, t in self.G.pins_of(self.G.resolve(part.lib_id)):
            dx, dy = rot_xy(px, py, rot)
            self.pts.append((x + dx, y + dy))
        self.pts += [(x - 3, y - 3), (x + 3, y + 3)]

    def bbox(self):
        xs = [p[0] for p in self.pts]
        ys = [p[1] for p in self.pts]
        return min(xs), min(ys), max(xs), max(ys)

    def split_wires(self):
        """KiCad joins wires only at endpoints: split every wire at each junction or
        wire end that lies inside it."""
        import re
        wre = re.compile(r"\(wire \(pts \(xy ([-\d.]+) ([-\d.]+)\) \(xy ([-\d.]+) ([-\d.]+)\)\)")
        wires = [tuple(map(float, m.groups())) for t in self.items for m in [wre.match(t)] if m]
        stops = {(float(a), float(b)) for t in self.items
                 for a, b in re.findall(r"^\(junction \(at ([-\d.]+) ([-\d.]+)\)", t)}
        for w in wires:
            stops |= {(w[0], w[1]), (w[2], w[3])}
        out = []
        for t in self.items:
            m = wre.match(t)
            if not m:
                out.append(t)
                continue
            x1, y1, x2, y2 = map(float, m.groups())
            if x1 == x2:
                cuts = sorted({y for (x, y) in stops if abs(x - x1) < 0.01 and min(y1, y2) < y < max(y1, y2)} | {y1, y2})
                segs = [(x1, a, x1, b) for a, b in zip(cuts, cuts[1:])]
            elif y1 == y2:
                cuts = sorted({x for (x, y) in stops if abs(y - y1) < 0.01 and min(x1, x2) < x < max(x1, x2)} | {x1, x2})
                segs = [(a, y1, b, y1) for a, b in zip(cuts, cuts[1:])]
            else:
                segs = [(x1, y1, x2, y2)]
            for i, (a, b, c, d) in enumerate(segs):
                out.append(f'(wire (pts (xy {a:.2f} {b:.2f}) (xy {c:.2f} {d:.2f})) (stroke (width 0) (type default))'
                           f' (uuid {self.G.q(self._id())}))')
        self.items = out

    def shifted(self, dx, dy):
        """Return items and symbols moved by (dx, dy)."""
        import re
        self.split_wires()

        def mv(text):
            def f(m):
                return f"{m.group(1)} {float(m.group(2)) + dx:.2f} {float(m.group(3)) + dy:.2f}"
            return re.sub(r"(\(xy|\(at) (-?[\d.]+) (-?[\d.]+)", f, text)
        items = [mv(t) for t in self.items]
        syms = []
        for s in self.symbols:
            if s[0] == "part":
                syms.append(("part", s[1], s[2] + dx, s[3] + dy, s[4]))
            else:
                syms.append(s[:4] + (s[4] + dx, s[5] + dy, s[6]))
        return items, syms


class Layout:
    def __init__(self, G, sheet, sheet_path):
        self.G, self.sheet, self.path = G, sheet, sheet_path
        self.parts = sheet.parts
        for p in self.parts:
            G.expand_pins(p)
        self.anchor_nets = {}
        for p in self.parts:
            if self.is_anchor(p):
                for n in set(p.pins.values()):
                    if n:
                        self.anchor_nets.setdefault(n, []).append(p.ref)
        self.placed = set()
        # how many pins each net has across the whole design
        self.other_sheet_nets = {n for sh in G.N.SHEETS if sh is not sheet for q_ in sh.parts for n in q_.pins.values() if n}
        self.occ = {}
        for sh in G.N.SHEETS:
            for q_ in sh.parts:
                if q_.lib_id == "power:PWR_FLAG":
                    continue
                G.expand_pins(q_)
                for n in q_.pins.values():
                    if n:
                        self.occ[n] = self.occ.get(n, 0) + 1

    # -------------------------------------------------------------- classification
    def is_anchor(self, p):
        if p.lib_id == "power:PWR_FLAG":
            return False
        return len(p.pins) >= 3 or p.ref[0] in "JUQ"

    def two_pin(self, p):
        return not self.is_anchor(p) and p.lib_id != "power:PWR_FLAG"

    def nets_of(self, p):
        return [p.pins[k] for k in sorted(p.pins)]

    def assign_satellites(self):
        """Map each two-pin part to (anchor ref, net) or to a chain parent or to orphans."""
        attach, chain, orphans = {}, {}, []
        sats = [p for p in self.parts if self.two_pin(p)]
        last_anchor = None
        for p in self.parts:
            if self.is_anchor(p):
                last_anchor = p
                continue
            if not self.two_pin(p):
                continue
            nets = [n for n in self.nets_of(p) if n and n != "GND"]
            cands = [(len(self.anchor_nets[n]), n) for n in nets if n in self.anchor_nets]
            if not cands:
                continue
            cands.sort()
            # Parts listed right after an IC belong to it: prefer that IC when it shares a net.
            mine = [n for _, n in cands if last_anchor is not None and last_anchor.ref in self.anchor_nets[n]]
            if mine:
                attach[p.ref] = (last_anchor.ref, mine[0])
            else:
                n = cands[0][1]
                attach[p.ref] = (self.anchor_nets[n][0], n)
        # chains: parts with no anchor net hang below a part that reaches their net
        pending = [p for p in sats if p.ref not in attach]
        progress = True
        while pending and progress:
            progress = False
            for p in list(pending):
                for parent in sats:
                    if parent is p or any(v[0] == parent.ref for v in chain.values()):
                        continue
                    if parent.ref in attach:
                        near = attach[parent.ref][1]
                    elif parent.ref in chain:
                        near = chain[parent.ref][1]
                    else:
                        continue
                    far = self.far_net(parent, near)
                    if far and far != "GND" and far not in self.anchor_nets and far in self.nets_of(p):
                        chain[p.ref] = (parent.ref, far)
                        pending.remove(p)
                        progress = True
                        break
        orphans = [p for p in pending]
        return attach, chain, orphans

    def far_net(self, p, near):
        nets = self.nets_of(p)
        if near in nets:
            others = [n for n in nets if n != near]
            return others[0] if others else near
        return None

    # -------------------------------------------------------------- hanging parts
    def hang(self, D, p, x, y, near_net, chain_kids):
        """Hang part p below (x, y), whose net is near_net. Returns the bottom y used."""
        d = self.G.resolve(p.lib_id)
        pins = [(num, px, py) for num, name, px, py, ang, t in self.G.pins_of(d)]
        near_pin = next(num for num, n in p.pins.items() if n == near_net)
        far_pin = next((num for num in p.pins if num != near_pin), near_pin)
        best = None
        for rot in (0, 180, 90, 270):
            o = {num: rot_xy(px, py, rot) for num, px, py in pins}
            (nx, ny), (fx, fy) = o[near_pin], o[far_pin]
            if abs(nx - fx) < 0.01 and ny < fy:
                best = (rot, nx, ny, fy)
                break
        if best is None:
            raise SystemExit(f"{p.ref}: can't orient vertically")
        rot, nx, ny, fy = best
        top = y + GRID
        D.wire(x, y, x, top)
        cx, cy = x - nx, top - ny
        D.place(p, cx, cy, rot)
        bottom = cy + fy
        far = p.pins[far_pin]
        kids = chain_kids.get(p.ref, [])
        if kids:
            # local only when the chain pair is the whole net; otherwise other parts label it globally
            members = sum(1 for q in self.parts if far in q.pins.values())
            if far in self.other_sheet_nets or members > 2:
                D.label(far, x, bottom + GRID / 2, "L")
            else:
                D.local_label(far, x, bottom + GRID / 2, "L")
            return self.hang(D, kids[0], x, bottom, far, chain_kids)
        if far is None:
            D.no_connect(x, bottom)
        elif far == "GND":
            D.power("GND", x, bottom, "D")
        elif far in POWER_NETS:
            D.power(far, x, bottom, "D")
        else:
            D.label(far, x, bottom, "D")
        return bottom + max(4.0, LABEL_CHAR * len(far or "") + 3 if far not in POWER_NETS and far != "GND" else 4.0)

    # -------------------------------------------------------------- blocks
    def draw_anchor(self, a, sats_by_net, chain_kids):
        D = Drawing(self.G, self.path)
        d = self.G.resolve(a.lib_id)
        # put the anchor's pins on the 2.54 mm grid (some symbols have them on 1.27)
        p0 = self.G.pins_of(d)[0]
        ox, oy = p0[2] - snap(p0[2]), -p0[3] - snap(-p0[3])
        D.place(a, -ox, -oy, 0)
        seen = {}
        rows = {"L": [], "R": [], "T": [], "B": []}
        for num, name, px, py, ang, t in self.G.pins_of(d):
            x, y = rot_xy(px, py, 0)
            x, y = round(x - ox, 2), round(y - oy, 2)
            key = (round(x, 2), round(y, 2))
            if key in seen:
                continue
            seen[key] = num
            net = a.pins[num]
            side = pin_side(ang, 0)
            if net is None:
                D.no_connect(x, y)
                continue
            hs = sats_by_net.pop((a.ref, net), []) if net != "GND" else []
            if side in "LR":
                rows[side].append((y, x, net, hs))
            else:
                if hs:
                    sats_by_net[(a.ref, net)] = hs
                rows[side].append((x, y, net, []))
        # top/bottom pins: stub and terminal; adjacent pins on one net share one terminal
        for side in "TB":
            sgn = -1 if side == "T" else 1
            for run in self.runs(sorted(rows.get(side, [])), key=0):
                (x0, y0, net, _), xl = run[0], run[-1][0]
                for x, y, _, _ in run:
                    D.wire(x, y, x, y + sgn * GRID)
                if len(run) > 1:
                    D.wire(x0, y0 + sgn * GRID, xl, y0 + sgn * GRID)
                    D.wire(x0, y0 + sgn * GRID, x0, y0 + sgn * GRID * 2)
                    for x, *_ in run[:-1]:
                        D.junction(x, y0 + sgn * GRID)
                ty = y0 + sgn * GRID * (2 if len(run) > 1 else 1)
                D.terminal(net, x0, ty, "U" if side == "T" else "D")
        for side, sgn in (("L", -1), ("R", 1)):
            done = []    # (y, extent) of rows already drawn (lower rows first)
            resolved = []
            for y, x, net, hs in sorted(rows[side], key=lambda r: -r[0]):
                if not hs and (a.ref, net) in sats_by_net:
                    hs = sats_by_net.pop((a.ref, net))
                resolved.append((y, x, net, hs))
            for run in self.runs(resolved, key=0, desc=True):
                y, x, net, hs = run[0]
                if len(run) > 1:
                    # several adjacent pins, one net, nothing hanging: short stubs, one terminal
                    for yy, xx, _, _ in run:
                        D.wire(xx, yy, xx + sgn * GRID, yy)
                    D.wire(x + sgn * GRID, run[-1][0], x + sgn * GRID, y)
                    D.wire(x + sgn * GRID, y, x + sgn * GRID * 2, y)
                    D.terminal(net, x + sgn * GRID * 2, y, "L" if sgn < 0 else "R")
                    for yy, *_ in run[:-1]:
                        D.junction(x + sgn * GRID, yy)
                    for yy, *_ in run:
                        done.append((yy, GRID * 2 + 4 + len(net)))
                    continue
                heights = [self.chain_height(h, chain_kids) for h in hs]
                span = max(heights) if heights else 0
                clear = max([e for (yy, e) in done if y < yy <= y + span + GRID] + [0])
                ws = [self.text_width(h, chain_kids) for h in hs]
                tw = ws[0] if (hs and sgn < 0) else 0     # left side: the part's text faces the anchor
                pos = snap(max(GRID * 2, clear + GRID * 2 + (tw if clear else 0), tw)) if hs else GRID
                xs = []
                for i in range(len(hs)):
                    if i == 0:
                        xs.append(pos)
                    else:
                        gap = ws[i - 1] if sgn > 0 else ws[i]
                        xs.append(xs[-1] + max(GRID * 2, gap))
                end = (xs[-1] + (ws[-1] if sgn > 0 else 0) + GRID * 2) if hs else GRID
                end = snap(end)
                D.wire(x, y, x + sgn * end, y)
                for hx, h in zip(xs, hs):
                    D.junction(x + sgn * hx, y)
                    self.hang(D, h, x + sgn * hx, y, net, chain_kids)
                local = self.occ.get(net, 0) == 1 + len(hs)
                D.terminal(net, x + sgn * end, y, "L" if sgn < 0 else "R", local)
                tlen = (LABEL_CHAR * len(net) + 4) if net not in POWER_NETS else 4 + len(net)
                done.append((y, end + tlen))
        return D

    @staticmethod
    def runs(rows, key, desc=False):
        """Group rows into runs of pins 2.54 mm apart on one net with nothing hanging."""
        out = []
        for r in rows:
            # rows are sorted along the side, so consecutive rows have no pin between them
            if out and not r[3] and not out[-1][-1][3] and out[-1][-1][2] == r[2]:
                out[-1].append(r)
            else:
                out.append([r])
        return out

    def text_width(self, p, chain_kids):
        w = 0
        while p is not None:
            w = max(w, max(len(p.ref), len(p.value)) * 1.3 + 3.81)
            kids = chain_kids.get(p.ref, [])
            p = kids[0] if kids else None
        return snap(max(w, GRID * 3) + GRID / 2)

    def chain_height(self, p, chain_kids):
        h = 0
        while p is not None:
            d = self.G.resolve(p.lib_id)
            ps = self.G.pins_of(d)
            ys = [py for _, _, px, py, _, _ in ps] + [px for _, _, px, py, _, _ in ps]
            h += max(abs(v) for v in ys) * 2 + GRID
            kids = chain_kids.get(p.ref, [])
            p = kids[0] if kids else None
        return h + 6

    def draw_orphans(self, orphans, flags, chain_kids=None, near=None):
        """Parts with no anchor: a short rail per net, parts hanging from it."""
        D = Drawing(self.G, self.path)
        singles = [p for p in orphans if len(p.pins) == 1]
        pinless = [p for p in orphans if not p.pins]
        orphans = [p for p in orphans if len(p.pins) > 1]
        groups = {}
        for p in orphans:
            nets = [n for n in self.nets_of(p) if n and n not in POWER_NETS]
            # hang a part by the net it was attached by, so its chain continues from the far pin
            key = (near or {}).get(p.ref) or (nets[0] if nets else self.nets_of(p)[0])
            groups.setdefault(key, []).append(p)
        x0 = 0.0
        for net, ps in groups.items():
            D.terminal(net, x0, 0, "L")
            xs = [x0 + GRID * 2]
            for q_ in ps[:-1]:
                xs.append(xs[-1] + max(HANG_PITCH, self.text_width(q_, {})))
            D.wire(x0, 0, xs[-1], 0)
            for i, (hx, p) in enumerate(zip(xs, ps)):
                if i < len(ps) - 1:
                    D.junction(hx, 0)
                self.hang(D, p, hx, 0, net, chain_kids or {})
            x0 = xs[-1] + 20.32
        for p in singles:
            # One-pin parts (mounting holes): symbol with its pin wired straight to the net's symbol
            num, name, px, py, ang, t = self.G.pins_of(self.G.resolve(p.lib_id))[0]
            ox, oy = rot_xy(px, py, 0)
            D.place(p, x0 - ox, -oy, 0)
            D.wire(x0, 0, x0, GRID)
            D.power(p.pins[num], x0, GRID, "D")
            x0 += 15.24
        for p in pinless:
            # No pins at all (plain mounting holes): just the symbol, in a row
            D.place(p, x0, 0, 0)
            D.pts += [(x0 - 3, -4), (x0 + 3, 4)]
            x0 += 10.16
        for f in flags:
            net = f.pins["1"]
            D.symbols.append(("part", f, x0, 0, 0))
            D.pts += [(x0 - 3, -6), (x0 + 3, 6)]
            D.wire(x0, 0, x0, GRID)
            D.power(net, x0, GRID, "D")
            x0 += 15.24
        return D

    # -------------------------------------------------------------- sheet
    def build(self, width):
        attach, chain, orphans = self.assign_satellites()
        sats_by_net, chain_kids = {}, {}
        for p in self.parts:
            if p.ref in attach:
                sats_by_net.setdefault(attach[p.ref], []).append(p)
            if p.ref in chain:
                chain_kids.setdefault(chain[p.ref][0], []).append(p)
        blocks = []
        for a in self.parts:
            if not self.is_anchor(a):
                continue
            blocks.append(self.draw_anchor(a, sats_by_net, chain_kids))
            # parts the anchor could not hang (e.g. on its top pins) go in a small block beside it
            mine = [k for k in sats_by_net if k[0] == a.ref]
            if mine:
                near = {p.ref: k[1] for k in mine for p in sats_by_net[k]}
                blocks.append(self.draw_orphans([p for k in mine for p in sats_by_net.pop(k)], [], chain_kids, near))
        left_over = [p for lst in sats_by_net.values() for p in lst]
        left_near = {p.ref: k[1] for k, lst in sats_by_net.items() for p in lst}
        flags = [p for p in self.parts if p.lib_id == "power:PWR_FLAG"]
        if orphans or left_over or flags:
            blocks.append(self.draw_orphans(orphans + left_over, flags, chain_kids, left_near))
        # pack blocks into rows
        x, y, rowh = 25.4, 30.48, 0
        items, syms = [], []
        for D in blocks:
            x0, y0, x1, y1 = D.bbox()
            w, h = x1 - x0, y1 - y0
            if x + w > width - 25 and x > 25.4:
                x, y, rowh = 25.4, y + rowh + BLOCK_GAP, 0
            dx, dy = snap(x - x0), snap(y - y0)
            it, sy = D.shifted(dx, dy)
            items += it
            syms += sy
            x += w + BLOCK_GAP
            rowh = max(rowh, h)
        drawn = {e[1].ref for e in syms if e[0] == "part"}
        missing = [p.ref for p in self.parts if p.ref not in drawn]
        if missing:
            raise SystemExit(f"{self.path}: parts not drawn: {missing}")
        return items, syms, y + rowh
