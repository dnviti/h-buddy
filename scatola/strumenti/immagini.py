#!/usr/bin/env python3
"""Fa le immagini di immagini/*.png con Blender, dall'insieme SolidCraft. Uso: python3 immagini.py [nome ...]   (senza nomi le fa tutte)"""
import json
import os
import subprocess
import sys

sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import profilo  # noqa: E402
from comuni import PEZZI, PROVE, SCATOLA, cartella_provvisoria, esporta_insieme, in_blender  # noqa: E402

FUORI = os.path.join(SCATOLA, "immagini")
AFFIANCA = {"camera_esplosa": ("I pezzi di una camera", "Il giunto visto dall'alto"), "chiusura_fondo": ("1. Sale girato di 6 gradi", "2. Si gira in senso orario, visto da sotto", "Un gancio sotto il suo dente, da dentro", "La lingua a scatto, da sotto"), "m_06": ("Da sotto", "Dalla bocca, prima del disco")}


def font(h):
    f = ImageFont.truetype(subprocess.run(["fc-match", "Noto Sans", "-f", "%{file}"], capture_output=True, text=True, check=True).stdout, h)
    try:
        f.set_variation_by_axes([600])
    except OSError:                           # carattere non variabile
        pass
    return f


def spezza(d, t, f, largo):
    """Al massimo tre righe, senza superare 'largo'."""
    righe = [""]
    for p in t.replace("  ", "\u00a0\u00a0").split(" "):
        if righe[-1] and d.textlength(righe[-1] + " " + p, f) > largo:
            righe.append(p)
        else:
            righe[-1] = (righe[-1] + " " + p).strip(" ")
    return "\n".join(righe)


def riquadro(d, x, y, t, f):
    """Scritta su bianco, con x, y = angolo in alto a sinistra; torna le sue misure."""
    b = d.multiline_textbbox((0, 0), t, f, spacing=4)
    d.rectangle((x - 6, y - 6, x + b[2] + 6, y + b[3] + 8), (255, 255, 255))
    d.multiline_text((x, y), t, (30, 34, 40), f, spacing=4)


def linea(d, a, b, W):
    d.line([a, b], (60, 66, 74), max(2, W // 700))
    r = max(5, W // 280)
    d.ellipse((b[0] - r, b[1] - r, b[0] + r, b[1] + r), (23, 105, 209), (255, 255, 255), 2)


def etichetta(im, voci, h):
    """Scritte ai due lati, o sopra e sotto se l'immagine e' molto larga. «#testo» si scrive proprio li'."""
    W, H = im.size
    f = font(h)
    voci = [tuple(v) for v in voci]
    if W / H > 2.1 and not voci[0][0].startswith("#"):
        alto = round(h * 4.2)
        im2 = Image.new("RGB", (W, H + 2 * alto), (255, 255, 255))
        im2.paste(im, (0, alto))
        im, d = im2, ImageDraw.Draw(im2)
        ordine = sorted((x, y + alto, t) for t, x, y in voci)
        for lato in (0, 1):
            col = ordine[lato::2]
            testi = [spezza(d, t, f, W / len(col) * .86) for *_, t in col]
            larghi = [d.multiline_textbbox((0, 0), t, f, spacing=4)[2] for t in testi]
            xs = []
            for (x, *_), w in zip(col, larghi):
                xs.append(max(x - w / 2, xs[-1][1] + 24 if xs else 10))
                xs[-1] = (xs[-1], xs[-1] + w)
            limite = W - 10
            for i in reversed(range(len(xs))):
                s = min(xs[i][0], limite - larghi[i])
                xs[i], limite = (s, s + larghi[i]), s - 24
            for (x, y, _), t, (s, e) in zip(col, testi, xs):
                b = d.multiline_textbbox((0, 0), t, f, spacing=4)[3]
                ty = alto - b - 26 if not lato else H + alto + 14
                linea(d, ((s + e) / 2, ty + b + 6 if not lato else ty), (x, y), W)
                riquadro(d, s, ty, t, f)
        return im
    d = ImageDraw.Draw(im)
    for t, x, y in voci:
        if t.startswith("#"):
            d.text((x, y), t[1:], (40, 44, 50), f, anchor="mm")
    for lato in (0, 1):
        col = sorted((v for v in voci if not v[0].startswith("#") and (v[1] >= W / 2) == lato), key=lambda v: v[2])
        testi = [spezza(d, t, f, W * .2) for t, *_ in col]
        misure = [d.multiline_textbbox((0, 0), t, f, spacing=4)[2:] for t in testi]
        ys = []
        for (_, _, y), (_, b) in zip(col, misure):
            ys.append(max(y - b / 2, ys[-1][1] + h * .7 if ys else 8))
            ys[-1] = (ys[-1], ys[-1] + b)
        limite = H - 12
        for i in reversed(range(len(ys))):
            s = min(ys[i][0], limite - misure[i][1])
            ys[i], limite = (s, s + misure[i][1]), s - h * .7
        for (_, x, y), t, (w, b), (s, e) in zip(col, testi, misure, ys):
            tx = 14 if not lato else W - 14 - w
            linea(d, (tx + w + 8 if not lato else tx - 8, (s + e) / 2 + 3), (x, y), W)
            riquadro(d, tx, s, t, f)
    return im


def rifinisci(cartella):
    voci = json.load(open(os.path.join(cartella, "voci.json")))
    fatte = {}
    for n, v in voci.items():
        im = Image.open(os.path.join(cartella, n + ".png")).convert("RGBA")
        bianco = Image.new("RGBA", im.size, (255, 255, 255, 255))
        im = Image.alpha_composite(bianco, im).convert("RGB")
        affiancata = n[:-2] in AFFIANCA
        fatte[n] = etichetta(im, v, 32 if affiancata else round(im.width / 56)) if v else im
    for base, titoli in AFFIANCA.items():
        parti = [fatte.pop(f"{base}_{k}") for k in range(1, len(titoli) + 1) if f"{base}_{k}" in fatte]
        if not parti:
            continue
        testa, colonne = 70, 2
        righe = [parti[k:k + colonne] for k in range(0, len(parti), colonne)]
        alti = [max(p.height for p in r) + testa for r in righe]
        im = Image.new("RGB", (max(sum(p.width + 30 for p in r) - 30 for r in righe), sum(alti)), (255, 255, 255))
        d, y, titoli = ImageDraw.Draw(im), 0, iter(titoli)
        for r, alto in zip(righe, alti):
            x = 0
            for p in r:
                d.text((x + p.width / 2, y + testa / 2), next(titoli), (23, 105, 209), font(38), anchor="mm")
                im.paste(p, (x, y + testa + (alto - testa - p.height) // 2))
                x += p.width + 30
            y += alto
        fatte[base] = im
    for n, im in fatte.items():
        im.save(os.path.join(FUORI, n + ".png"), optimize=True)
        print(n, im.size)


def main():
    os.makedirs(FUORI, exist_ok=True)
    giro = profilo.taglio(profilo.triangoli("Stoffa cupola", 0.02), 160)[0]
    orlo = max(range(len(giro)), key=lambda i: (giro[i][0] > 83.9, -abs(giro[i][1] - 32.5)))
    prof = giro[orlo:] + giro[:orlo]
    if prof[len(prof) // 10][1] < prof[0][1]:
        prof = [prof[0], *prof[:0:-1]]
    fine = next(i for i, p in enumerate(prof) if p[0] < 50 and p[1] < 82)
    with cartella_provvisoria() as t:
        dati = dict(obj=os.environ.get("INSIEME_OBJ") or esporta_insieme(t), uscita=t, solo=sys.argv[1:], nomi=[v[0] for v in PEZZI.values()], profilo=prof[:fine][::-1], prove=PROVE, campioni=int(os.environ.get("CAMPIONI", "72")))
        f = os.path.join(t, "dati.json")
        json.dump(dati, open(f, "w"))
        in_blender("scene.py", f)
        rifinisci(t)


if __name__ == "__main__":
    main()
