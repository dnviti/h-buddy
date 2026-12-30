#!/usr/bin/env python3
"""Draws img/board_orientation.png: the disc seen from below, without and with the control board. Takes the assembly from case/. Needed only if the geometry changes.

Usage: python3 board_orientation.py     (needs solidcraft-cli and Blender)
"""
import math
import os
import pathlib
import sys

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "case/tools"))
SIDE = 900
KEEP = {"Top disc": (1, .62, .25, 1), "Control board": (.32, .68, .45, 1), "Button": (.9, .89, .86, 1), "Light ring": (.7, .85, .97, 1), "Mic cap": (.55, .58, .62, 1)}


def in_blender(obj, out):
    import bpy
    from common import PARTS
    from mathutils import Matrix, Vector
    from scene_base import load_assembly
    parts = load_assembly(obj, {v[0] for v in PARTS.values()})
    for name, o in parts.items():
        o.color = KEEP.get(name.split(" (")[0], (1, 1, 1, 1))
        o.hide_render = name.split(" (")[0] not in KEEP
    s = bpy.context.scene
    s.render.engine, s.display.shading.color_type, s.display.shading.show_cavity, s.display.shading.light = "BLENDER_WORKBENCH", "OBJECT", True, "STUDIO"
    s.render.film_transparent, s.render.resolution_x, s.render.resolution_y = True, SIDE, SIDE
    c = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    c.data.type, c.data.ortho_scale = "ORTHO", 104
    bpy.context.collection.objects.link(c)
    s.camera = c
    right, up = Vector((-1, 0, 0)), Vector((0, 1, 0))      # from below, with the front away from the viewer
    towards = right.cross(up)
    c.matrix_world = Matrix.Translation(Vector((0, 0, 80)) + towards * 200) @ Matrix((right, up, towards)).transposed().to_4x4()
    for name, hidden in (("a", True), ("b", False)):
        parts["Control board"].hide_render = hidden
        s.render.filepath = f"{out}/{name}.png"
        bpy.ops.render.render(write_still=True)
    sys.stdout.flush()
    os._exit(0)


def main():
    import subprocess

    from PIL import Image, ImageDraw, ImageFont

    from common import temp_dir, export_assembly
    with temp_dir() as t:
        subprocess.run(["blender", "-b", "--factory-startup", "--python-exit-code", "1", "-P", __file__, "--", export_assembly(t, "0.05"), t], check=True, stdout=subprocess.DEVNULL)
        sheet = Image.new("RGB", (2 * SIDE + 60, SIDE + 170), "white")
        for i, n in enumerate("ab"):
            with Image.open(f"{t}/{n}.png") as im:
                sheet.paste(im, (i * (SIDE + 60), 80), im)
    d = ImageDraw.Draw(sheet)
    f = ImageFont.truetype(subprocess.run(["fc-match", "-f", "%{file}", "IBM Plex Sans:semibold"], capture_output=True, text=True, check=True).stdout, 40)
    k, c = SIDE / 104, SIDE / 2
    for i in (0, 1):
        x = i * (SIDE + 60) + c
        d.text((x, 36), "FRONT, away from you", font=f, fill="#1C2733", anchor="mm")
        d.text((x, SIDE + 130), "BACK, towards you", font=f, fill="#1C2733", anchor="mm")
    px, py = c + 43 * math.sqrt(.5) * k, 80 + c - 43 * math.sqrt(.5) * k      # where the peg is, at the listener's front right
    for i in (0, 1):
        d.ellipse([px - 62 + i * (SIDE + 60), py - 62, px + 62 + i * (SIDE + 60), py + 62], outline="#B3261E", width=9)
    x, y = SIDE + 60 + c, 80 + c + 25 * k                                       # the ribbon connector
    d.rounded_rectangle([x - 100, y - 52, x + 100, y + 52], 12, fill="white", outline="#1C2733", width=5)
    d.text((x, y), "connector", font=ImageFont.truetype(f.path, 34), fill="#1C2733", anchor="mm")
    sheet.quantize(128).save(HERE / "img/board_orientation.png", optimize=True)


if "--" in sys.argv:
    in_blender(*sys.argv[sys.argv.index("--") + 1:])
elif __name__ == "__main__":
    main()
