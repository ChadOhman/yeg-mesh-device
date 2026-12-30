#!/usr/bin/env python3
"""Generate the custom footprints in ../lib/yeg.pretty.

Sources for every dimension are in docs/schematic-revA.md ("Footprints").
The TPS62842 DGR and TPS3808 DRV packages use KiCad's stock footprints
(Package_SO:MSOP-8-1EP_3x3mm_P0.65mm_EP1.5x1.8mm, Package_SON:WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm),
so they are not generated here.
"""
import os
import uuid

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib", "yeg.pretty")
SILK, FAB, CRT = 0.12, 0.10, 0.05


def uid(*p):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "yeg-fp/" + "/".join(p)))


def f(v):
    return f"{v:.4f}".rstrip("0").rstrip(".")


def footprint(name, descr, tags, pads, body_w, body_h, silk, ref_y, extra=(), model=None):
    """pads: [(number, x, y, w, h)]. body centred on origin. silk: list of line segments."""
    hw, hh = body_w / 2, body_h / 2
    # courtyard: 0.25 mm around the union of body and pads, on a 0.01 grid
    xs = [abs(x) + w / 2 for _, x, y, w, h in pads] + [hw]
    ys = [abs(y) + h / 2 for _, x, y, w, h in pads] + [hh]
    cx, cy = round(max(xs) + 0.25, 2), round(max(ys) + 0.25, 2)
    L = [f'(footprint "{name}" (version 20241229) (generator "yeg_gen") (generator_version "9.0") (layer "F.Cu")',
         f'  (descr "{descr}")', f'  (tags "{tags}")',
         f'  (property "Reference" "REF**" (at 0 {f(-ref_y)} 0) (layer "F.SilkS") (uuid "{uid(name, "ref")}")'
         f' (effects (font (size 1 1) (thickness 0.15))))',
         f'  (property "Value" "{name}" (at 0 {f(ref_y)} 0) (layer "F.Fab") (uuid "{uid(name, "val")}")'
         f' (effects (font (size 1 1) (thickness 0.15))))',
         f'  (property "Datasheet" "" (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "{uid(name, "ds")}") (effects (font (size 1 1))))',
         f'  (property "Description" "{descr}" (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "{uid(name, "desc")}") (effects (font (size 1 1))))',
         '  (attr smd)']
    # fab outline with a pin-1 chamfer on the corner nearest pad 1
    p1x, p1y = pads[0][1], pads[0][2]
    sx, sy = (1 if p1x > 0 else -1), (1 if p1y > 0 else -1)
    ch = min(1.0, body_w / 4)
    corners = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]  # clockwise on screen
    poly = []
    for i, (x, y) in enumerate(corners):
        if (x > 0) == (sx > 0) and (y > 0) == (sy > 0):
            for (nx, ny) in (corners[i - 1], corners[(i + 1) % 4]):
                dx, dy = nx - x, ny - y
                n = (dx * dx + dy * dy) ** 0.5
                poly.append((x + ch * dx / n, y + ch * dy / n))
        else:
            poly.append((x, y))
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % len(poly)]
        L.append(f'  (fp_line (start {f(x1)} {f(y1)}) (end {f(x2)} {f(y2)}) (stroke (width {FAB}) (type solid))'
                 f' (layer "F.Fab") (uuid "{uid(name, "fab", str(i))}"))')
    for i, ((x1, y1), (x2, y2)) in enumerate(silk):
        L.append(f'  (fp_line (start {f(x1)} {f(y1)}) (end {f(x2)} {f(y2)}) (stroke (width {SILK}) (type solid))'
                 f' (layer "F.SilkS") (uuid "{uid(name, "silk", str(i))}"))')
    L.append(f'  (fp_rect (start {f(-cx)} {f(-cy)}) (end {f(cx)} {f(cy)}) (stroke (width {CRT}) (type solid)) (fill no)'
             f' (layer "F.CrtYd") (uuid "{uid(name, "crt")}"))')
    for line in extra:
        L.append("  " + line)
    L.append(f'  (fp_text user "${{REFERENCE}}" (at 0 0 0) (layer "F.Fab") (uuid "{uid(name, "fabref")}")'
             f' (effects (font (size {min(1.0, body_w / 4):.2f} {min(1.0, body_w / 4):.2f}) (thickness 0.1))))')
    for num, x, y, w, h in pads:
        L.append(f'  (pad "{num}" smd roundrect (at {f(x)} {f(y)}) (size {f(w)} {f(h)}) (layers "F.Cu" "F.Mask" "F.Paste")'
                 f' (roundrect_rratio 0.25) (uuid "{uid(name, "pad", str(num))}"))')
    if model:
        L.append(f'  (model "{model}" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))')
    L.append(")")
    return "\n".join(L) + "\n"


def e22():
    # 14 x 20 mm module, castellated pads on the long edges, 1.27 mm pitch.
    # Checked against Ebyte's dimension drawing (cdebyte.com product page, Pin Definition tab):
    # pad 12 is 2.00 mm from its end, pad 22 1.00 mm, 5.57 mm between pads 19 and 20.
    # Module pads are 0.8 wide x 0.9 deep; these lands cover them and extend 1 mm outside.
    # Pads 1-11 on the right edge from y=+9.0 up to -8.0 (gap between 3 and 4),
    # pads 12-22 on the left edge from -8.0 down to +9.0. Top view, counter-clockwise.
    ys = [9.0, 7.73, 6.46, 0.89, -0.38, -1.65, -2.92, -4.19, -5.46, -6.73, -8.0]
    W, H = 2.0, 0.9
    pads = [(i + 1, 7.0, y, W, H) for i, y in enumerate(ys)]
    pads += [(12 + i, -7.0, y, W, H) for i, y in enumerate(reversed(ys))]
    hw, hh = 7.0, 10.0
    g = H / 2 + 0.25  # silk clearance from pad edge
    silk = [((-hw - 0.1, -hh - 0.1), (hw + 0.1, -hh - 0.1)),          # far end (pad 11/12 side)
            ((-hw - 0.1, hh + 0.1), (hw + 0.1, hh + 0.1)),            # pin-1 end
            ((hw + 0.1, hh + 0.1), (hw + 0.1, 9.0 + g)),
            ((-hw - 0.1, hh + 0.1), (-hw - 0.1, 9.0 + g)),
            ((hw + 0.1, -hh - 0.1), (hw + 0.1, -8.0 - g)),
            ((-hw - 0.1, -hh - 0.1), (-hw - 0.1, -8.0 - g)),
            ((hw + 0.1, 6.46 - g), (hw + 0.1, 0.89 + g)),
            ((-hw - 0.1, 6.46 - g), (-hw - 0.1, 0.89 + g)),
            ((hw + 0.1, hh + 0.1), (hw + 1.1, hh + 0.1))]                # pin-1 mark: end line runs on under pad 1
    return footprint("Ebyte_E22-900M22S",
                     "Ebyte E22-900M22S SX1262 module, 14x20 mm, 22 castellated pads, 1.27 mm pitch",
                     "LoRa SX1262 Ebyte module", pads, 14.0, 20.0, silk, 11.5)


def nicerf_lora1262():
    # G-NiceRF LORA1262-915TCXO (LCSC C5356643), 16 x 16 mm, 16 castellated pads at 2.00 mm pitch.
    # Land pattern from JLCPCB/LCSC's EasyEDA footprint for C5356643
    # (WIRELM-SMD_16P-L16.0-W16.0-P2.00): pad rows 16.0 mm apart (centres on the module edges),
    # pads 2.0 mm across the edge x 1.2 mm along it, 1 mm outside the body.
    # Pin names (EasyEDA symbol, matching NiceRF's LoRa1262 pin table): pins 1-8 down the left
    # edge, 9-16 up the right edge, top view. Pin 9 is ANT.
    W, H = 2.0, 1.2
    pads = [(i + 1, -8.0, -7.0 + 2.0 * i, W, H) for i in range(8)]
    pads += [(9 + i, 8.0, 7.0 - 2.0 * i, W, H) for i in range(8)]
    s = 8.1
    silk = [((-s, -s), (s, -s)), ((-s, s), (s, s)), ((-s - 1.0, -s), (-s, -s))]  # pin-1 mark at the top-left
    return footprint("NiceRF_LORA1262",
                     "G-NiceRF LORA1262 SX1262 module with TCXO, 16x16 mm, 16 castellated pads, 2.00 mm pitch",
                     "LoRa SX1262 NiceRF module", pads, 16.0, 16.0, silk, 9.3,
                     # 3D model: converted from the JLCEDA/EasyEDA Official Library model for C5356643
                     # (https://lceda.cn/, https://easyeda.com); see lib/yeg.3dshapes/README.md.
                     model="${KIPRJMOD}/lib/yeg.3dshapes/NiceRF_LORA1262.wrl")


def aht20():
    # Aosong AHT20 datasheet V1.0 fig. 8 (recommended PCB land): 0.8 x 0.5 mm pads,
    # 1.0 mm pitch, rows 2.0 mm apart (centres). No exposed pad (fig. 1 bottom view).
    # Table 5 (top view): pin 1 top-left, counter-clockwise.
    pads = [(1, -1.0, -1.0, 0.8, 0.5), (2, -1.0, 0.0, 0.8, 0.5), (3, -1.0, 1.0, 0.8, 0.5),
            (4, 1.0, 1.0, 0.8, 0.5), (5, 1.0, 0.0, 0.8, 0.5), (6, 1.0, -1.0, 0.8, 0.5)]
    h = 1.5 + 0.11
    silk = [((-0.5, -h), (0.5, -h)), ((-0.5, h), (0.5, h)), ((-1.6, -1.61), (-1.0, -1.61))]  # pin-1 mark over pad 1
    return footprint("Aosong_AHT20_DFN-6_3x3mm_P1.0mm",
                     "Aosong AHT20, 3x3 mm 6-pad DFN without exposed pad, land per datasheet V1.0 fig. 8",
                     "humidity temperature sensor AHT20", pads, 3.0, 3.0, silk, 2.6,
                     # 3D model: converted from the JLCEDA/EasyEDA Official Library model for C2757850
                     # (https://lceda.cn/, https://easyeda.com); its pin-1 dot lands on pad 1 unrotated.
                     model="${KIPRJMOD}/lib/yeg.3dshapes/Aosong_AHT20.wrl")


def sma_edge():
    # BAT Wireless BWSMA-KE-P001 (LCSC C496550), side-mount SMA jack. Dimensions from the mechanical
    # drawing in its datasheet (July 2025): body 6.5 mm square, flange 1.5 mm, 9.5 mm from flange face
    # to mouth; four legs 0.9 mm square and 4 mm long, centres 5.1 mm apart (4.2 mm between them,
    # 6.0 mm over them); the two leg rows leave a 1.7 mm slot for a 1.6 mm board; centre pin 0.95 mm,
    # level with the top legs. The datasheet gives no land pattern: these lands are the legs plus
    # 0.25 mm a side, and 0.28 mm a side for the pin.
    # Origin: the pin's axis on the board edge. At 0 deg the board lies toward +y and the mouth faces -y.
    # Copper stops 0.3 mm short of the edge. No paste: JLCPCB lists the part for wave soldering.
    name = "SMA_BWSMA-KE-P001_EdgeMount"
    descr = "BAT Wireless BWSMA-KE-P001 SMA jack, edge mount for 1.6 mm boards, mouth toward -y"
    y0, y1 = 0.3, 4.4
    cy, h = (y0 + y1) / 2, y1 - y0
    L = [f'(footprint "{name}" (version 20241229) (generator "yeg_gen") (generator_version "9.0") (layer "F.Cu")',
         f'  (descr "{descr}")', '  (tags "SMA edge mount jack coaxial")',
         f'  (property "Reference" "REF**" (at 0 5.6 0) (layer "F.SilkS") (uuid "{uid(name, "ref")}")'
         ' (effects (font (size 1 1) (thickness 0.15))))',
         f'  (property "Value" "{name}" (at 0 -10.8 0) (layer "F.Fab") (uuid "{uid(name, "val")}")'
         ' (effects (font (size 1 1) (thickness 0.15))))',
         f'  (property "Datasheet" "" (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "{uid(name, "ds")}") (effects (font (size 1 1))))',
         f'  (property "Description" "{descr}" (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "{uid(name, "desc")}") (effects (font (size 1 1))))',
         '  (attr smd)']

    def rect(layer, x0, ya, x1, yb, w):
        L.append(f'  (fp_rect (start {f(x0)} {f(ya)}) (end {f(x1)} {f(yb)}) (stroke (width {w}) (type solid)) (fill no)'
                 f' (layer "{layer}") (uuid "{uid(name, layer, f(x0), f(ya))}"))')
    rect("F.Fab", -3.25, -1.5, 3.25, 0, FAB)          # flange
    rect("F.Fab", -3.125, -9.5, 3.125, -1.5, FAB)     # threaded barrel
    for x in (-2.55, 0, 2.55):
        rect("F.Fab", x - 0.45, 0, x + 0.45, 4.0, FAB)  # legs and pin
    rect("F.CrtYd", -3.5, -9.75, 3.5, 4.65, CRT)
    rect("B.CrtYd", -3.5, -9.75, 3.5, 4.65, CRT)
    for x in (-3.42, 3.42):
        L.append(f'  (fp_line (start {f(x)} 0.4) (end {f(x)} 4.4) (stroke (width {SILK}) (type solid))'
                 f' (layer "F.SilkS") (uuid "{uid(name, "silk", f(x))}"))')
    for i, (num, x, w, side) in enumerate((("1", 0, 1.5, "F"), ("2", -2.55, 1.4, "F"), ("2", 2.55, 1.4, "F"),
                                           ("2", -2.55, 1.4, "B"), ("2", 2.55, 1.4, "B"))):
        L.append(f'  (pad "{num}" smd rect (at {f(x)} {f(cy)}) (size {f(w)} {f(h)}) (layers "{side}.Cu" "{side}.Mask")'
                 f' (zone_connect 2) (uuid "{uid(name, "pad", str(i))}"))')
    # 3D model drawn by gen_sma_model.py from the same drawing
    L.append('  (model "${KIPRJMOD}/lib/yeg.3dshapes/SMA_BWSMA-KE-P001.wrl" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))')
    return "\n".join(L + [")"]) + "\n"


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, text in (("Ebyte_E22-900M22S", e22()), ("NiceRF_LORA1262", nicerf_lora1262()), ("Aosong_AHT20_DFN-6_3x3mm_P1.0mm", aht20()),
                       ("SMA_BWSMA-KE-P001_EdgeMount", sma_edge())):
        with open(os.path.join(OUT, name + ".kicad_mod"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        print("wrote", name)


if __name__ == "__main__":
    main()
