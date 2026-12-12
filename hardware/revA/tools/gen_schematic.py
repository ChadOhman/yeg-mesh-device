#!/usr/bin/env python3
"""Generate the rev A KiCad 9 schematic from the netlist in netlist.py.

Each IC or connector is drawn with its support parts on real wires next to it
(layout in wiring.py); nets that leave a block use power symbols or global
labels. Connectivity comes only from netlist.py, so after any change compare
kicad-cli's netlist export with the previous one. Once the schematic is being
edited by hand in KiCad, stop regenerating it, or the hand edits will be
overwritten.

Usage:  python gen_schematic.py            (writes ../*.kicad_sch, ../lib/yeg.kicad_sym)
"""
import os
import re
import sys
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import netlist as N  # noqa: E402

KICAD_SYM = os.environ.get("KICAD_SYMBOL_DIR", r"C:/Program Files/KiCad/9.0/share/kicad/symbols")
PROJECT = "yeg-node"
VERSION = "20250114"
GRID = 2.54


def uid(*parts):
    """Deterministic UUIDs so regenerating doesn't churn the diff."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "yeg-node/" + "/".join(parts)))


# ---------------------------------------------------------------- s-expr

def parse(text):
    tokens = re.findall(r'"(?:\\.|[^"\\])*"|\(|\)|[^\s()"]+', text)
    stack = [[]]
    for t in tokens:
        if t == "(":
            stack.append([])
        elif t == ")":
            done = stack.pop()
            stack[-1].append(done)
        else:
            stack[-1].append(t)
    return stack[0]


def dump(node, indent=0):
    if not isinstance(node, list):
        return node
    if all(not isinstance(x, list) for x in node):
        return "(" + " ".join(node) + ")"
    pad = "\t" * (indent + 1)
    head = []
    rest = []
    for x in node:
        if not rest and not isinstance(x, list):
            head.append(x)
        else:
            rest.append(x)
    return "(" + " ".join(head) + "".join("\n" + pad + dump(x, indent + 1) for x in rest) + "\n" + "\t" * indent + ")"


def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'


def unq(s):
    return s[1:-1].replace('\\"', '"').replace("\\\\", "\\") if s.startswith('"') else s


# ---------------------------------------------------------------- symbols

_lib_cache = {}


def lib_symbols(lib):
    if lib not in _lib_cache:
        if lib == "yeg":
            tree = parse(custom_library_text())[0]
        else:
            with open(os.path.join(KICAD_SYM, lib + ".kicad_sym"), encoding="utf-8") as f:
                tree = parse(f.read())[0]
        _lib_cache[lib] = {unq(s[1]): s for s in tree if isinstance(s, list) and s[0] == "symbol"}
    return _lib_cache[lib]


def resolve(lib_id):
    """Return a flattened symbol definition named lib_id (no 'extends')."""
    lib, name = lib_id.split(":")
    syms = lib_symbols(lib)
    sym = syms[name]
    ext = [x for x in sym if isinstance(x, list) and x[0] == "extends"]
    if not ext:
        out = [x for x in sym]
    else:
        parent = resolve(lib + ":" + unq(ext[0][1]))
        pname = unq(ext[0][1])
        child_props = {unq(x[1]): x for x in sym if isinstance(x, list) and x[0] == "property"}
        out = []
        for x in parent:
            if isinstance(x, list) and x[0] == "property" and unq(x[1]) in child_props:
                out.append(child_props.pop(unq(x[1])))
            elif isinstance(x, list) and x[0] == "symbol":
                sub = [y for y in x]
                sub[1] = q(unq(sub[1]).replace(pname.split(":")[-1], name, 1))
                out.append(sub)
            else:
                out.append(x)
        # insert remaining child-only properties after the last property
        idx = max(i for i, x in enumerate(out) if isinstance(x, list) and x[0] == "property") + 1
        for p in child_props.values():
            out.insert(idx, p)
            idx += 1
    out[1] = q(lib_id)
    return out


def pins_of(symdef):
    """[(number, name, x, y, angle, type)] in symbol coordinates (y up)."""
    res = []
    for sub in symdef:
        if isinstance(sub, list) and sub[0] == "symbol":
            for p in sub:
                if isinstance(p, list) and p[0] == "pin":
                    at = next(x for x in p if isinstance(x, list) and x[0] == "at")
                    nm = next(x for x in p if isinstance(x, list) and x[0] == "name")
                    nb = next(x for x in p if isinstance(x, list) and x[0] == "number")
                    res.append((unq(nb[1]), unq(nm[1]), float(at[1]), float(at[2]), int(float(at[3])), p[1]))
    return res


def bbox(symdef):
    xs, ys = [0.0], [0.0]
    for x, y in [(p[2], p[3]) for p in pins_of(symdef)]:
        xs.append(x)
        ys.append(y)
    return min(xs), max(xs), min(ys), max(ys)


# ---------------------------------------------------------------- custom library

def box_symbol(name, ref, value, footprint, left, right, desc, top=(), bottom=()):
    """left/right: lists of (number, name, type) from top to bottom."""
    n = max(len(left), len(right), 2)
    width = max(15.24, 2.54 * (2 + max([len(p[1]) for p in left + right] + [4]) // 2 * 2) * 0.9)
    width = round(width / 2.54) * 2.54
    h = (n + 1) * 2.54
    top_y = round(h / 2 / 2.54) * 2.54
    lines = []
    for i, (num, pname, ptype) in enumerate(left):
        y = top_y - 2.54 * (i + 1)
        lines.append(f'(pin {ptype} line (at {-width/2 - 2.54:.2f} {y:.2f} 0) (length 2.54) (name {q(pname)} (effects (font (size 1.27 1.27)))) (number {q(num)} (effects (font (size 1.27 1.27)))))')
    for i, (num, pname, ptype) in enumerate(right):
        y = top_y - 2.54 * (i + 1)
        lines.append(f'(pin {ptype} line (at {width/2 + 2.54:.2f} {y:.2f} 180) (length 2.54) (name {q(pname)} (effects (font (size 1.27 1.27)))) (number {q(num)} (effects (font (size 1.27 1.27)))))')
    bot = top_y - h
    return f'''(symbol {q(name)} (exclude_from_sim no) (in_bom yes) (on_board yes)
  (property "Reference" {q(ref)} (at {-width/2:.2f} {top_y + 1.27:.2f} 0) (effects (font (size 1.27 1.27)) (justify left)))
  (property "Value" {q(value)} (at {-width/2:.2f} {bot - 1.27:.2f} 0) (effects (font (size 1.27 1.27)) (justify left)))
  (property "Footprint" {q(footprint)} (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
  (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
  (property "Description" {q(desc)} (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
  (symbol {q(name + "_0_1")} (rectangle (start {-width/2:.2f} {top_y:.2f}) (end {width/2:.2f} {bot:.2f}) (stroke (width 0.254) (type default)) (fill (type background))))
  (symbol {q(name + "_1_1")} {" ".join(lines)})
)'''


def custom_library_text():
    P, I, B, PW, NC = "passive", "input", "bidirectional", "power_in", "no_connect"
    syms = [
        box_symbol("CN3722", "U", "CN3722", "Package_SO:TSSOP-16_4.4x5mm_P0.65mm",
                   [("15", "VCC", PW), ("1", "VG", P), ("7", "MPPT", I), ("6", "TEMP", I),
                    ("8", "COM1", P), ("9", "COM2", P), ("11", "COM3", P), ("12", "NC", NC)],
                   [("16", "DRV", "output"), ("13", "CSP", I), ("14", "BAT", I), ("10", "FB", I),
                    ("4", "~{CHRG}", "open_collector"), ("5", "~{DONE}", P),
                    ("3", "GND", PW), ("2", "PGND", PW)],
                   "Consonance CN3722 multi-chemistry PWM charger controller with PV MPPT"),
        box_symbol("E22-900M22S", "U", "E22-900M22S", "yeg:Ebyte_E22-900M22S",
                   [("9", "VCC", PW), ("19", "NSS", I), ("18", "SCK", I), ("17", "MOSI", I),
                    ("16", "MISO", "output"), ("15", "NRST", I), ("14", "BUSY", "output"), ("13", "DIO1", B),
                    ("8", "DIO2", B), ("7", "TXEN", I), ("6", "RXEN", I)],
                   [("21", "ANT", P), ("1", "GND", PW), ("2", "GND", P), ("3", "GND", P), ("4", "GND", P),
                    ("5", "GND", P), ("10", "GND", P), ("11", "GND", P), ("12", "GND", P), ("20", "GND", P),
                    ("22", "GND", P)],
                   "Ebyte E22-900M22S SX1262 module with TCXO, 850-930 MHz"),
        box_symbol("LORA1262-915TCXO", "U", "LORA1262-915TCXO", "yeg:NiceRF_LORA1262",
                   [("13", "VCC", PW), ("5", "NSS", I), ("4", "SCK", I), ("3", "MOSI", I),
                    ("2", "MISO", "output"), ("6", "NRESET", I), ("16", "BUSY", "output"), ("15", "DIO1", B),
                    ("11", "DIO3", B)],
                   [("9", "ANT", P), ("1", "GND", PW), ("8", "GND", P), ("10", "GND", P),
                    ("7", "NC", NC), ("12", "NC", NC), ("14", "NC", NC)],
                   "G-NiceRF LORA1262-915TCXO SX1262 module with TCXO and internal RF switch, 900-940 MHz"),
        box_symbol("TPS62842DGR", "U", "TPS62842DGR", "Package_SO:MSOP-8-1EP_3x3mm_P0.65mm_EP1.5x1.8mm_ThermalVias",
                   [("6", "VIN", PW), ("5", "EN", I), ("3", "MODE", I), ("4", "VSET", P), ("7", "NC", NC)],
                   [("2", "SW", "output"), ("1", "VOS", PW), ("8", "GND", PW), ("9", "EP", P)],
                   "TI 60 nA Iq 750 mA step-down converter, HVSSOP-8 (DGR), 1.8-6.5 V in, Vout 1.8-3.6 V set by VSET resistor"),
        box_symbol("TPS3808DRV", "U", "TPS3808G01DRV", "Package_SON:WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm",
                   [("1", "VDD", PW), ("2", "SENSE", I), ("3", "CT", P), ("4", "~{MR}", I)],
                   [("6", "~{RESET}", "open_collector"), ("5", "GND", PW), ("7", "EP", P)],
                   "TI TPS3808 supervisor, adjustable (G01), WSON-6 2x2 mm (DRV)"),
        box_symbol("AHT20", "U", "AHT20", "yeg:Aosong_AHT20_DFN-6_3x3mm_P1.0mm",
                   [("2", "VDD", PW), ("4", "SDA", B), ("3", "SCL", I)],
                   [("5", "GND", PW), ("1", "NC", NC), ("6", "NC", NC)],
                   "Aosong AHT20 humidity/temperature sensor, I2C 0x38"),
    ]
    return "(kicad_symbol_lib (version 20241209) (generator \"yeg_gen\") (generator_version \"9.0\")\n" + "\n".join(syms) + "\n)\n"


# ---------------------------------------------------------------- sheets

_pwr = [0]


def pwr_counter():
    _pwr[0] += 1
    return _pwr[0]


def expand_pins(p):
    """Turn pin-name keys into pin numbers (a name applies to every pin that has it). Idempotent."""
    if getattr(p, "_expanded", False):
        return
    d = resolve(p.lib_id)
    names = {num: name for num, name, *_ in pins_of(d)}
    expanded = {}
    for key, net in p.pins.items():
        if key in names:
            expanded[key] = net
        else:
            nums = [n for n, nm in names.items() if nm == key]
            if not nums:
                raise SystemExit(f"{p.ref}: no pin numbered or named {key!r} on {p.lib_id}")
            for n in nums:
                expanded.setdefault(n, net)
    missing = set(names) - set(expanded)
    if missing:
        raise SystemExit(f"{p.ref} ({p.lib_id}): pins {sorted(missing)} not assigned; use None for no-connect")
    p.pins = expanded
    p._expanded = True


def body_box(d):
    """Body extents (x0, x1, y0, y1) in library units, from rectangles; else from pin roots."""
    rects = []

    def walk(n):
        if isinstance(n, list):
            if n and n[0] == "rectangle":
                st = next(c for c in n if isinstance(c, list) and c[0] == "start")
                en = next(c for c in n if isinstance(c, list) and c[0] == "end")
                rects.append((float(st[1]), float(st[2]), float(en[1]), float(en[2])))
            for c in n:
                walk(c)
    walk(d)
    if rects:
        xs = [r[0] for r in rects] + [r[2] for r in rects]
        ys = [r[1] for r in rects] + [r[3] for r in rects]
        return min(xs), max(xs), min(ys), max(ys)
    x0, x1, y0, y1 = bbox(d)
    x0, x1, y0, y1 = x0 + 2.54, x1 - 2.54, y0 + 2.54, y1 - 2.54
    if x0 > x1 - 2.54:
        x0, x1 = -1.27, 1.27
    if y0 > y1 - 2.54:
        y0, y1 = -1.27, 1.27
    return x0, x1, y0, y1


def anchor_text(d, x, y, ref, value):
    """Place an IC's reference above and value below its body, clear of top/bottom pins."""
    bx0, bx1, by0, by1 = body_box(d)
    top = [px for _, _, px, py, ang, _ in pins_of(d) if py > by1 - 0.01]
    bot = [px for _, _, px, py, ang, _ in pins_of(d) if py < by0 + 0.01]

    def pick(text, pins, ty):
        w = len(text) * 1.3
        for a, b, tx, j in ((bx0, bx0 + w, bx0, " (justify left)"), (bx1 - w, bx1, bx1, " (justify right)"),
                            (bx1 + 1.27, bx1 + 1.27 + w, bx1 + 1.27, " (justify left)")):
            if not any(a - 1.27 <= px <= b + 1.27 for px in pins):
                return x + tx, ty, j
        return x + bx1 + 1.27, ty, " (justify left)"
    return pick(ref, top, y - by1 - 1.27), pick(value, bot, y - by0 + 2.54)


def sym_instance(p, x, y, sheet_path, needed, rot=0):
    d = resolve(p.lib_id)
    needed[p.lib_id] = d
    props = {unq(x[1]): x for x in d if isinstance(x, list) and x[0] == "property"}
    fp = p.footprint if p.footprint is not None else unq(props.get("Footprint", [0, 0, '""'])[2])
    xmin, xmax, ymin, ymax = bbox(d)
    out = [f'(symbol (lib_id {q(p.lib_id)}) (at {x:.2f} {y:.2f} {rot}) (unit 1) (exclude_from_sim no)'
           f' (in_bom {"no" if p.ref.startswith("#") else "yes"}) (on_board yes) (dnp {"yes" if p.dnp else "no"})'
           f' (uuid {q(uid(sheet_path, p.ref))})']
    hidden = "(effects (font (size 1.27 1.27)) (hide yes))"
    ref_hide = " (hide yes)" if p.ref.startswith("#") else ""
    two = len(pins_of(d)) <= 2 and p.ref[0] not in "JUQ"
    if two:   # small parts: text to the right, left-justified (justify is stored relative to rotation)
        rx, ry, vx, vy = x + 2.54, y - 1.27, x + 2.54, y + 1.27
        just = " (justify right)" if rot == 180 else " (justify left)"
    else:
        (rx, ry, rj), (vx, vy, vj) = anchor_text(d, x, y, p.ref, p.value)
        just = ""
    fa = {90: 270, 270: 90}.get(rot, 0) if two else 0
    rjust = just if two else rj
    vjust = just if two else vj
    out.append(f'  (property "Reference" {q(p.ref)} (at {rx:.2f} {ry:.2f} {fa}) (effects (font (size 1.27 1.27)){rjust}){ref_hide})')
    out.append(f'  (property "Value" {q(p.value)} (at {vx:.2f} {vy:.2f} {fa}) (effects (font (size 1.27 1.27)){vjust}))')
    out.append(f'  (property "Footprint" {q(fp)} (at {x:.2f} {y:.2f} 0) {hidden})')
    out.append(f'  (property "Datasheet" "" (at {x:.2f} {y:.2f} 0) {hidden})')
    for k, v in p.fields.items():
        out.append(f'  (property {q(k)} {q(v)} (at {x:.2f} {y:.2f} 0) {hidden})')
    for num, *_ in pins_of(d):
        out.append(f'  (pin {q(num)} (uuid {q(uid(sheet_path, p.ref, "pin", num))}))')
    out.append(f'  (instances (project {q(PROJECT)} (path {q(sheet_path)} (reference {q(p.ref)}) (unit 1))))')
    out.append(")")
    return "\n".join(out)


def header(sheet_uuid, title, paper, page_comment):
    return (f'(kicad_sch (version {VERSION}) (generator "eeschema") (generator_version "9.0")\n'
            f'(uuid {q(sheet_uuid)})\n(paper {q(paper)})\n'
            f'(title_block (title {q(title)}) (date "2026-12-10") (rev "A") (company "yeg-mesh-device")'
            f' (comment 1 {q(page_comment)}) (comment 2 "Generated by tools/gen_schematic.py from tools/netlist.py"))\n')


def power_instance(lib_id, ref, net, x, y, rot, sheet_path, needed):
    needed[lib_id] = resolve(lib_id)
    tx, ty = {0: (x, y - 3.81), 180: (x, y + 3.81), 90: (x - 4.45, y), 270: (x + 4.45, y)}[rot]
    if lib_id == "power:GND":
        tx, ty = {0: (x, y + 3.81), 180: (x, y - 3.81), 90: (x + 4.45, y), 270: (x - 4.45, y)}[rot]
    # sideways symbols: horizontal text, justified away from the symbol (angle/justify are relative)
    fa, fj = 0, ""
    if rot in (90, 270):
        fa = 90 if rot == 270 else 270
        left_of = tx < x
        fj = " (justify right)" if left_of else " (justify left)"
    return (f'(symbol (lib_id {q(lib_id)}) (at {x:.2f} {y:.2f} {rot}) (unit 1) (exclude_from_sim no) (in_bom no)'
            f' (on_board yes) (dnp no) (uuid {q(uid(sheet_path, ref))})\n'
            f'  (property "Reference" {q(ref)} (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
            f'  (property "Value" {q(net)} (at {tx:.2f} {ty:.2f} {fa}) (effects (font (size 1.27 1.27)){fj}))\n'
            f'  (property "Footprint" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
            f'  (property "Datasheet" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
            f'  (pin "1" (uuid {q(uid(sheet_path, ref, "pin"))}))\n'
            f'  (instances (project {q(PROJECT)} (path {q(sheet_path)} (reference {q(ref)}) (unit 1))))\n)')


def write_sheet(sheet, root_uuid):
    import wiring
    sheet_uuid = uid("sheet", sheet.file)
    path = f"/{root_uuid}/{sheet_uuid}"
    width, height, paper = N.SHEET_WIDTH, N.SHEET_HEIGHT, N.PAPER
    items, syms, bottom = wiring.Layout(sys.modules[__name__], sheet, path).build(width)
    if bottom + 10 + 4 * len(sheet.notes) > height - 20:
        width, height, paper = 841, 594, "A1"
        _pwr[0] -= sum(1 for s_ in syms if s_[0] == "power")
        items, syms, bottom = wiring.Layout(sys.modules[__name__], sheet, path).build(width)
    needed = {}
    body = []
    for s_ in syms:
        if s_[0] == "part":
            _, p, x, y, rot = s_
            body.append(sym_instance(p, x, y, path, needed, rot))
        else:
            _, lib_id, ref, net, x, y, rot = s_
            body.append(power_instance(lib_id, ref, net, x, y, rot, path, needed))
    notes = []
    ny = bottom + 10
    for i, t in enumerate(sheet.notes):
        notes.append(f'(text {q(t)} (exclude_from_sim no) (at 25.4 {ny + 4 * i:.2f} 0)'
                     f' (effects (font (size 1.524 1.524)) (justify left bottom)) (uuid {q(uid(path, "note", str(i)))}))')
    libs = "(lib_symbols\n" + "\n".join(dump(d, 1) for d in needed.values()) + "\n)\n"
    text = (header(sheet_uuid, sheet.title, paper, sheet.comment) + libs + "\n".join(body) + "\n"
            + "\n".join(items) + "\n" + "\n".join(notes) + "\n(embedded_fonts no)\n)\n")
    with open(os.path.join(OUT, sheet.file), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return sheet_uuid


def write_root(sheets):
    root_uuid = uid("root")
    blocks = []
    for i, s in enumerate(sheets):
        su = write_sheet(s, root_uuid)
        x, y, w, h = 30.48 + 60.96 * i, 50.8, 45.72, 30.48
        blocks.append(
            f'(sheet (at {x:.2f} {y:.2f}) (size {w:.2f} {h:.2f}) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no)'
            f' (fields_autoplaced yes) (stroke (width 0.1524) (type solid)) (fill (color 0 0 0 0.0000)) (uuid {q(su)})\n'
            f'  (property "Sheetname" {q(s.name)} (at {x:.2f} {y - 0.71:.2f} 0) (effects (font (size 1.27 1.27)) (justify left bottom)))\n'
            f'  (property "Sheetfile" {q(s.file)} (at {x:.2f} {y + h + 0.59:.2f} 0) (effects (font (size 1.27 1.27)) (justify left top)))\n'
            f'  (instances (project {q(PROJECT)} (path {q("/" + root_uuid)} (page {q(str(i + 2))}))))\n)')
    notes = [f'(text {q(t)} (exclude_from_sim no) (at 30.48 {110 + 5 * i:.2f} 0) (effects (font (size 1.524 1.524)) (justify left bottom))'
             f' (uuid {q(uid("root", "note", str(i)))}))' for i, t in enumerate(N.ROOT_NOTES)]
    text = (header(root_uuid, "YEG mesh node rev A", "A4", "Root sheet") + "(lib_symbols)\n" + "\n".join(blocks) + "\n"
            + "\n".join(notes) + '\n(sheet_instances (path "/" (page "1")))\n(embedded_fonts no)\n)\n')
    with open(os.path.join(OUT, PROJECT + ".kicad_sch"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def main():
    os.makedirs(os.path.join(OUT, "lib"), exist_ok=True)
    with open(os.path.join(OUT, "lib", "yeg.kicad_sym"), "w", encoding="utf-8", newline="\n") as f:
        f.write(dump(parse(custom_library_text())[0]) + "\n")
    refs = [p.ref for s in N.SHEETS for p in s.parts if not p.ref.startswith("#")]
    dupes = sorted({r for r in refs if refs.count(r) > 1})
    if dupes:
        raise SystemExit(f"duplicate references: {dupes}")
    write_root(N.SHEETS)
    print(f"wrote {len(N.SHEETS)} sheets, {len(refs)} parts")


if __name__ == "__main__":
    main()
