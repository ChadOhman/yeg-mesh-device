"""Write the JLCPCB fabrication and assembly package for rev A into hardware/revA/fab/.

Run with KiCad's Python (it needs pcbnew):
    "C:/Program Files/KiCad/9.0/bin/python.exe" tools/gen_fab.py

Outputs:
    yeg-node-revA-gerbers.zip   Gerbers (4 copper layers, masks, paste, silk, outline) and
                                Excellon drills, PTH and NPTH separate, as JLCPCB's KiCad guide asks
    yeg-node-revA-bom.csv       Comment, Designator, Footprint, LCSC Part #  (grouped)
    yeg-node-revA-cpl.csv       Designator, Mid X, Mid Y, Layer, Rotation   (mm, KiCad rotations)
    not-assembled.txt           parts left off the BOM, and why

The BOM comes from the schematic (the LCSC numbers live there, set by netlist.py). Parts marked
DNP or excluded from the BOM, and parts with no LCSC number (holes, the Tag-Connect footprint,
the solder jumper), are left out. Placement centres are the centre of each footprint's body
outline on F.Fab, which is what JLCPCB matches against, not KiCad's footprint origin.
"""
import csv
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from collections import OrderedDict

import wx; wx.DisableAsserts()  # keep KiCad debug asserts from opening dialogs
import pcbnew

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # hardware/revA
PCB = os.path.join(HERE, "yeg-node.kicad_pcb")
SCH = os.path.join(HERE, "yeg-node.kicad_sch")
OUT = os.path.join(HERE, "fab")
NAME = "yeg-node-revA"
CLI = os.environ.get("KICAD_CLI", r"C:\Program Files\KiCad\9.0\bin\kicad-cli.exe")

LAYERS = ["F.Cu", "In1.Cu", "In2.Cu", "B.Cu", "F.Paste", "B.Paste", "F.Silkscreen", "B.Silkscreen",
          "F.Mask", "B.Mask", "Edge.Cuts"]


def run(*args):
    r = subprocess.run([CLI, *args], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"kicad-cli failed: {' '.join(args)}\n{r.stdout}\n{r.stderr}")


def gerbers():
    tmp = tempfile.mkdtemp()
    run("pcb", "export", "gerbers", "-l", ",".join(LAYERS), "--subtract-soldermask", "--no-x2",
        "--no-netlist", "--precision", "6", "-o", tmp + os.sep, PCB)
    run("pcb", "export", "drill", "--format", "excellon", "--drill-origin", "absolute",
        "--excellon-units", "mm", "--excellon-zeros-format", "decimal", "--excellon-oval-format", "alternate",
        "--excellon-separate-th", "-o", tmp + os.sep, PCB)
    files = sorted(f for f in os.listdir(tmp) if not f.endswith(".gbrjob"))   # JLCPCB doesn't use the job file
    zpath = os.path.join(OUT, f"{NAME}-gerbers.zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(os.path.join(tmp, f), f)
    shutil.rmtree(tmp)
    return zpath, files


def bom():
    tmp = os.path.join(tempfile.mkdtemp(), "raw.csv")
    run("sch", "export", "bom", "--fields", "Reference,Value,Footprint,LCSC,${DNP},${EXCLUDE_FROM_BOM}",
        "--labels", "Ref,Value,Footprint,LCSC,DNP,Excl", "-o", tmp, SCH)
    groups = OrderedDict()
    skipped = []
    with open(tmp, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["DNP"] or r["Excl"]:
                skipped.append((r["Ref"], r["Value"], "DNP" if r["DNP"] else "excluded from BOM"))
                continue
            if not r["LCSC"]:
                skipped.append((r["Ref"], r["Value"], "no LCSC part (board feature or hand-soldered)"))
                continue
            fp = r["Footprint"].split(":")[-1]
            # One line per LCSC number: JLCPCB rejects the same part on two BOM lines.
            g = groups.setdefault((fp, r["LCSC"]), {"vals": [], "refs": []})
            if r["Value"] not in g["vals"]:
                g["vals"].append(r["Value"])
            g["refs"].append(r["Ref"])
    groups = OrderedDict(((" / ".join(g["vals"]), fp, lcsc), g["refs"]) for (fp, lcsc), g in groups.items())
    path = os.path.join(OUT, f"{NAME}-bom.csv")
    key = lambda s: (s.rstrip("0123456789"), int(s[len(s.rstrip("0123456789")):] or 0))
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fp, lcsc), refs in sorted(groups.items(), key=lambda kv: key(sorted(kv[1], key=key)[0])):
            w.writerow([val, ",".join(sorted(refs, key=key)), fp, lcsc])
    assembled = {ref for refs in groups.values() for ref in refs}
    return path, groups, assembled, skipped


def cpl(assembled):
    b = pcbnew.LoadBoard(PCB)
    mm = pcbnew.ToMM
    rows = []
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        if ref not in assembled:
            continue
        # body centre: bounding box of the F.Fab / B.Fab drawing (shapes only), else of the pads
        fab = pcbnew.F_Fab if fp.GetLayer() == pcbnew.F_Cu else pcbnew.B_Fab
        box = None
        for it in fp.GraphicalItems():
            if it.GetLayer() == fab and it.GetClass() == "PCB_SHAPE":
                bb = it.GetBoundingBox()
                if box is None: box = bb
                else: box.Merge(bb)
        if box is None:
            box = fp.GetBoundingBox(False, False)
        c = box.Centre()
        x, y = mm(c.x), -mm(c.y)                      # Gerber Y points up
        rot = fp.GetOrientationDegrees() % 360
        layer = "Top" if fp.GetLayer() == pcbnew.F_Cu else "Bottom"
        rows.append((ref, f"{x:.4f}mm", f"{y:.4f}mm", layer, f"{rot:g}"))
    key = lambda s: (s[0].rstrip("0123456789"), int(s[0][len(s[0].rstrip("0123456789")):] or 0))
    rows.sort(key=key)
    path = os.path.join(OUT, f"{NAME}-cpl.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        w.writerows(rows)
    return path, rows


def main():
    os.makedirs(OUT, exist_ok=True)
    zpath, files = gerbers()
    bpath, groups, assembled, skipped = bom()
    cpath, rows = cpl(assembled)
    with open(os.path.join(OUT, "not-assembled.txt"), "w", encoding="utf-8") as f:
        f.write("Parts left off the JLCPCB BOM and CPL\n\n")
        for ref, val, why in sorted(skipped):
            f.write(f"{ref:5s} {val:32s} {why}\n")
    missing = assembled - {r[0] for r in rows}
    print(f"gerbers: {zpath} ({len(files)} files: {', '.join(files)})")
    print(f"bom: {bpath} ({len(groups)} lines, {len(assembled)} parts)")
    print(f"cpl: {cpath} ({len(rows)} placements)")
    print(f"not assembled: {len(skipped)}")
    if missing:
        sys.exit(f"on the BOM but not on the board: {sorted(missing)}")


if __name__ == "__main__":
    main()
