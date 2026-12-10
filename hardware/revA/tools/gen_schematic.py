#!/usr/bin/env python3
"""Generate the rev A KiCad 9 schematic from the netlist in netlist.py.

This is a scaffold: it places every part and attaches a global label to each
pin, so connectivity is exact and checkable (ERC, netlist export) before
anyone draws wires. Once the schematic is being edited by hand in KiCad, stop
regenerating it, or the hand edits will be overwritten.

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
        box_symbol("TPS62840DLC", "U", "TPS62840DLC", "Package_SON:Texas_VSON-HR-8_1.5x2mm_P0.5mm",
                   [("2", "VIN", PW), ("4", "EN", I), ("3", "MODE", I), ("6", "STOP", I), ("5", "VSET", P)],
                   [("7", "SW", "output"), ("8", "VOS", PW), ("1", "GND", PW)],
                   "TI 60 nA Iq 750 mA step-down converter, 1.8-6.5 V in, Vout set by VSET resistor"),
        box_symbol("AHT20", "U", "AHT20", "yeg:Aosong_AHT20_DFN-6_3x3mm_P1.0mm",
                   [("2", "VDD", PW), ("4", "SDA", B), ("3", "SCL", I)],
                   [("5", "GND", PW), ("1", "NC", NC), ("6", "NC", NC)],
                   "Aosong AHT20 humidity/temperature sensor, I2C 0x38"),
        box_symbol("LIS2DH12", "U", "LIS2DH12", "Package_LGA:LGA-12_2x2mm_P0.5mm",
                   [("9", "VDD", PW), ("10", "VDD_IO", PW), ("4", "SDA/SDI/SDO", B), ("1", "SCL/SPC", I),
                    ("2", "CS", I), ("3", "SDO/SA0", I)],
                   [("12", "INT1", "output"), ("11", "INT2", "output"), ("5", "RES", P), ("6", "GND", PW),
                    ("7", "GND", P), ("8", "GND", P)],
                   "ST LIS2DH12 3-axis accelerometer, I2C 0x18/0x19"),
    ]
    return "(kicad_symbol_lib (version 20241209) (generator \"yeg_gen\") (generator_version \"9.0\")\n" + "\n".join(syms) + "\n)\n"


# ---------------------------------------------------------------- sheets

def place_parts(parts):
    """Simple row packing. Returns {ref: (x, y)} in mm, snapped to grid."""
    x0, y0, maxw = 30.48, 30.48, N.SHEET_WIDTH - 30
    x, y, rowh = x0, y0, 0
    pos = {}
    for p in parts:
        d = resolve(p.lib_id)
        xmin, xmax, ymin, ymax = bbox(d)
        nets = [n for n in p.pins.values() if n]
        lab = 4 + 1.0 * max([len(n) for n in nets] + [3])
        w = (xmax - xmin) + 2 * lab + 8
        h = (ymax - ymin) + 14
        if x + w > maxw:
            x, y, rowh = x0, y + rowh, 0
        cx = round((x + lab - xmin) / GRID) * GRID
        cy = round((y + 6 + ymax) / GRID) * GRID
        pos[p.ref] = (cx, cy)
        x += w
        rowh = max(rowh, h)
    return pos


def sym_instance(p, x, y, sheet_path, needed):
    d = resolve(p.lib_id)
    needed[p.lib_id] = d
    props = {unq(x[1]): x for x in d if isinstance(x, list) and x[0] == "property"}
    fp = p.footprint if p.footprint is not None else unq(props.get("Footprint", [0, 0, '""'])[2])
    xmin, xmax, ymin, ymax = bbox(d)
    out = [f'(symbol (lib_id {q(p.lib_id)}) (at {x:.2f} {y:.2f} 0) (unit 1) (exclude_from_sim no)'
           f' (in_bom {"no" if p.ref.startswith("#") else "yes"}) (on_board yes) (dnp {"yes" if p.dnp else "no"})'
           f' (uuid {q(uid(sheet_path, p.ref))})']
    hidden = "(effects (font (size 1.27 1.27)) (hide yes))"
    ref_hide = " (hide yes)" if p.ref.startswith("#") else ""
    out.append(f'  (property "Reference" {q(p.ref)} (at {x:.2f} {y - ymax - 2.54:.2f} 0) (effects (font (size 1.27 1.27)){ref_hide}))')
    out.append(f'  (property "Value" {q(p.value)} (at {x:.2f} {y - ymin + 2.54:.2f} 0) (effects (font (size 1.27 1.27))))')
    out.append(f'  (property "Footprint" {q(fp)} (at {x:.2f} {y:.2f} 0) {hidden})')
    out.append(f'  (property "Datasheet" "" (at {x:.2f} {y:.2f} 0) {hidden})')
    for k, v in p.fields.items():
        out.append(f'  (property {q(k)} {q(v)} (at {x:.2f} {y:.2f} 0) {hidden})')
    for num, *_ in pins_of(d):
        out.append(f'  (pin {q(num)} (uuid {q(uid(sheet_path, p.ref, "pin", num))}))')
    out.append(f'  (instances (project {q(PROJECT)} (path {q(sheet_path)} (reference {q(p.ref)}) (unit 1))))')
    out.append(")")
    return "\n".join(out)


def pin_items(p, x, y, sheet_path):
    d = resolve(p.lib_id)
    items = []
    seen = {}
    names = {num: name for num, name, *_ in pins_of(d)}
    # Keys may be pin numbers or pin names; a name applies to every pin that has it.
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
    p.pins = expanded
    for num, name, px, py, ang, ptype in pins_of(d):
        ax, ay = round(x + px, 2), round(y - py, 2)
        if num not in p.pins:
            raise SystemExit(f"{p.ref} ({p.lib_id}): pin {num} ({name}) not assigned; use None for no-connect")
        net = p.pins[num]
        key = (ax, ay)
        if key in seen:
            if seen[key] != net:
                raise SystemExit(f"{p.ref}: stacked pins at {key} on different nets {seen[key]} / {net}")
            continue
        seen[key] = net
        if net is None:
            items.append(f'(no_connect (at {ax:.2f} {ay:.2f}) (uuid {q(uid(sheet_path, p.ref, "nc", num))}))')
            continue
        la = (ang + 180) % 360
        just = "left" if la in (0, 90) else "right"
        items.append(
            f'(global_label {q(net)} (shape passive) (at {ax:.2f} {ay:.2f} {la}) (fields_autoplaced yes)'
            f' (effects (font (size 1.27 1.27)) (justify {just})) (uuid {q(uid(sheet_path, p.ref, "lbl", num))})'
            f' (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {ax:.2f} {ay:.2f} 0)'
            f' (effects (font (size 1.27 1.27)) (hide yes))))')
    return items


def header(sheet_uuid, title, paper, page_comment):
    return (f'(kicad_sch (version {VERSION}) (generator "eeschema") (generator_version "9.0")\n'
            f'(uuid {q(sheet_uuid)})\n(paper {q(paper)})\n'
            f'(title_block (title {q(title)}) (date "2026-12-10") (rev "A") (company "yeg-mesh-device")'
            f' (comment 1 {q(page_comment)}) (comment 2 "Generated by tools/gen_schematic.py from tools/netlist.py"))\n')


def write_sheet(sheet, root_uuid):
    sheet_uuid = uid("sheet", sheet.file)
    path = f"/{root_uuid}/{sheet_uuid}"
    pos = place_parts(sheet.parts)
    needed = {}
    body = []
    for p in sheet.parts:
        x, y = pos[p.ref]
        body.append(sym_instance(p, x, y, path, needed))
        body.extend(pin_items(p, x, y, path))
    notes = []
    ny = N.SHEET_HEIGHT - 12 - 4 * len(sheet.notes)
    for i, t in enumerate(sheet.notes):
        notes.append(f'(text {q(t)} (exclude_from_sim no) (at 20.32 {ny + 4 * i:.2f} 0)'
                     f' (effects (font (size 1.524 1.524)) (justify left bottom)) (uuid {q(uid(path, "note", str(i)))}))')
    libs = "(lib_symbols\n" + "\n".join(dump(d, 1) for d in needed.values()) + "\n)\n"
    text = (header(sheet_uuid, sheet.title, N.PAPER, sheet.comment) + libs + "\n".join(body) + "\n"
            + "\n".join(notes) + "\n(embedded_fonts no)\n)\n")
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
