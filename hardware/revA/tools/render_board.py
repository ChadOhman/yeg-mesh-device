"""Render the rev A board pictures used in the README into docs/img/.

Run with KiCad's Python (it has Pillow):
    "C:/Program Files/KiCad/9.0/bin/python.exe" tools/render_board.py

Outputs:
    yeg-node-revA-angle.jpg    three-quarter view of the front
    yeg-node-revA-front.jpg    front, straight on
    yeg-node-revA-back.jpg     back, straight on

The pictures show black solder mask with an ENIG (gold) finish. kicad-cli takes its 3D colours from
the colour theme "user" in KiCad's config directory, not from the board file, so this script points
KICAD_CONFIG_HOME at a throwaway directory holding the theme below. Your own KiCad settings are not
touched. The renderer has no matte setting, and the black and gold are approximations.
"""
import json
import os
import subprocess
import sys
import tempfile

from PIL import Image

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # hardware/revA
PCB = os.path.join(HERE, "yeg-node.kicad_pcb")
OUT = os.path.normpath(os.path.join(HERE, "..", "..", "docs", "img"))
NAME = "yeg-node-revA"
CLI = os.environ.get("KICAD_CLI", r"C:\Program Files\KiCad\9.0\bin\kicad-cli.exe")

THEME = {
    "3d_viewer": {
        "board": "rgba(46, 40, 26, 0.92)",
        "copper": "rgb(214, 176, 72)",
        "silkscreen_bottom": "rgb(242, 242, 238)",
        "silkscreen_top": "rgb(242, 242, 238)",
        "soldermask_bottom": "rgba(11, 11, 13, 0.93)",
        "soldermask_top": "rgba(11, 11, 13, 0.93)",
        "solderpaste": "rgb(128, 128, 128)",
        "use_board_stackup_colors": False,
    },
    "meta": {"name": "KiCad Default", "version": 5},
}

PAPER = (232, 234, 237)      # page colour behind the board: light, so the black board shows on GitHub's dark theme
WIDTH = 1600                 # finished width in pixels
MARGIN = 0.035               # border around the board, as a fraction of its width

# name, kicad-cli view arguments
VIEWS = [
    ("angle", ["--side", "top", "--perspective", "--rotate", "310,0,20", "--zoom", "0.8"]),   # 0.8 keeps it in frame
    ("front", ["--side", "top"]),
    ("back", ["--side", "bottom"]),
]


def render(cfg, args, png):
    env = dict(os.environ, KICAD_CONFIG_HOME=cfg)
    r = subprocess.run([CLI, "pcb", "render", *args, "-w", "3600", "-h", "2800", "--quality", "high",
                        "--background", "transparent", "-o", png, PCB],
                       capture_output=True, text=True, env=env)
    if r.returncode != 0 or not os.path.exists(png):
        sys.exit(f"kicad-cli failed: {' '.join(args)}\n{r.stdout}\n{r.stderr}")


def finish(png, jpg):
    """Drop the renderer's floor shadow, crop to the board, put it on the page colour and scale it."""
    im = Image.open(png).convert("RGBA")
    solid = im.getchannel("A").point(lambda v: 255 if v >= 250 else 0)   # the shadow is partly transparent
    im.putalpha(solid)
    box = solid.getbbox()
    m = round((box[2] - box[0]) * MARGIN)
    box = (max(0, box[0] - m), max(0, box[1] - m), min(im.width, box[2] + m), min(im.height, box[3] + m))
    page = Image.new("RGBA", im.size, PAPER + (255,))
    page.alpha_composite(im)
    page = page.crop(box).convert("RGB")
    page = page.resize((WIDTH, round(page.height * WIDTH / page.width)), Image.LANCZOS)
    page.save(jpg, quality=88, optimize=True, progressive=True)
    return page.size


def main():
    os.makedirs(OUT, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        colors = os.path.join(tmp, "cfg", "9.0", "colors")
        os.makedirs(colors)
        with open(os.path.join(colors, "user.json"), "w", encoding="utf-8") as f:
            json.dump(THEME, f, indent=2)
        for name, args in VIEWS:
            png = os.path.join(tmp, name + ".png")
            jpg = os.path.join(OUT, f"{NAME}-{name}.jpg")
            render(os.path.join(tmp, "cfg"), args, png)
            w, h = finish(png, jpg)
            print(f"{jpg}: {w} x {h}, {os.path.getsize(jpg) // 1024} kB")


if __name__ == "__main__":
    main()
