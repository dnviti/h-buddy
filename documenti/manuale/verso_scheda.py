#!/usr/bin/env python3
"""Disegna img/verso_scheda.png: il disco visto da sotto, senza e con la scheda comandi. Prende l'assieme da scatola/. Serve solo se cambia la geometria.

Uso: python3 verso_scheda.py     (servono solidcraft-cli e Blender)
"""
import math
import os
import pathlib
import sys

sys.dont_write_bytecode = True
QUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(QUI.parent.parent / "scatola/strumenti"))
LATO = 900
TIENI = {"Disco": (1, .62, .25, 1), "Scheda comandi": (.32, .68, .45, 1), "Tasto": (.9, .89, .86, 1), "Anello luce": (.7, .85, .97, 1), "Cappuccio microfono": (.55, .58, .62, 1)}


def in_blender(obj, uscita):
    import bpy
    from comuni import PEZZI
    from mathutils import Matrix, Vector
    from scena_base import carica_insieme
    pezzi = carica_insieme(obj, {v[0] for v in PEZZI.values()})
    for nome, o in pezzi.items():
        o.color = TIENI.get(nome.split(" (")[0], (1, 1, 1, 1))
        o.hide_render = nome.split(" (")[0] not in TIENI
    s = bpy.context.scene
    s.render.engine, s.display.shading.color_type, s.display.shading.show_cavity, s.display.shading.light = "BLENDER_WORKBENCH", "OBJECT", True, "STUDIO"
    s.render.film_transparent, s.render.resolution_x, s.render.resolution_y = True, LATO, LATO
    c = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    c.data.type, c.data.ortho_scale = "ORTHO", 104
    bpy.context.collection.objects.link(c)
    s.camera = c
    destra, su = Vector((-1, 0, 0)), Vector((0, 1, 0))      # da sotto, col davanti lontano da chi guarda
    verso = destra.cross(su)
    c.matrix_world = Matrix.Translation(Vector((0, 0, 80)) + verso * 200) @ Matrix((destra, su, verso)).transposed().to_4x4()
    for nome, nascosta in (("a", True), ("b", False)):
        pezzi["Scheda comandi"].hide_render = nascosta
        s.render.filepath = f"{uscita}/{nome}.png"
        bpy.ops.render.render(write_still=True)
    sys.stdout.flush()
    os._exit(0)


def main():
    import subprocess

    from PIL import Image, ImageDraw, ImageFont

    from comuni import cartella_provvisoria, esporta_insieme
    with cartella_provvisoria() as t:
        subprocess.run(["blender", "-b", "--factory-startup", "--python-exit-code", "1", "-P", __file__, "--", esporta_insieme(t, "0.05"), t], check=True, stdout=subprocess.DEVNULL)
        foglio = Image.new("RGB", (2 * LATO + 60, LATO + 170), "white")
        for i, n in enumerate("ab"):
            with Image.open(f"{t}/{n}.png") as im:
                foglio.paste(im, (i * (LATO + 60), 80), im)
    d = ImageDraw.Draw(foglio)
    f = ImageFont.truetype(subprocess.run(["fc-match", "-f", "%{file}", "IBM Plex Sans:semibold"], capture_output=True, text=True, check=True).stdout, 40)
    k, c = LATO / 104, LATO / 2
    for i in (0, 1):
        x = i * (LATO + 60) + c
        d.text((x, 36), "DAVANTI, lontano da te", font=f, fill="#1C2733", anchor="mm")
        d.text((x, LATO + 130), "DIETRO, verso di te", font=f, fill="#1C2733", anchor="mm")
    px, py = c + 43 * math.sqrt(.5) * k, 80 + c - 43 * math.sqrt(.5) * k      # il posto del piolo, davanti a destra di chi ascolta
    for i in (0, 1):
        d.ellipse([px - 62 + i * (LATO + 60), py - 62, px + 62 + i * (LATO + 60), py + 62], outline="#B3261E", width=9)
    x, y = LATO + 60 + c, 80 + c + 25 * k                                       # il connettore piatto
    d.rounded_rectangle([x - 100, y - 52, x + 100, y + 52], 12, fill="white", outline="#1C2733", width=5)
    d.text((x, y), "connettore", font=ImageFont.truetype(f.path, 34), fill="#1C2733", anchor="mm")
    foglio.quantize(128).save(QUI / "img/verso_scheda.png", optimize=True)


if "--" in sys.argv:
    in_blender(*sys.argv[sys.argv.index("--") + 1:])
elif __name__ == "__main__":
    main()
