#!/usr/bin/env python3
"""Mette tutti gli STL di stampa/ in un solo progetto a piu' piatti per ElegooSlicer.

Uso: python3 piatti.py              scrive stampa/h-buddy_piatti.3mf e stampa/anteprima_piatti.png, poi li ricontrolla
     python3 piatti.py --controlla  rilegge soltanto il 3MF gia' scritto
I profili di sistema si leggono (mai si scrivono) da ~/.config/ElegooSlicer/system, oppure da PROFILI_ELEGOO.
"""
import itertools
import json
import math
import sys
import zipfile
from collections import Counter
from xml.sax.saxutils import quoteattr

sys.dont_write_bytecode = True
import numpy as np  # noqa: E402
import shapely  # noqa: E402
from shapely.geometry import MultiPoint, Polygon, box  # noqa: E402

from piatti_dati import (BIANCO, IMMAGINE, LUCE, MARGINE, PASSO, PROVA, SCURI, SCURO, STOFFA, TUTTI, USCITA,  # noqa: E402
                         area, gira, impostazioni, leggi_stl, sagoma)
from piatti_vista import controlla, disegna  # noqa: E402

# (nome del piatto, filamento, {pezzo: quanti}); i piatti scuri li decide dividi_scuri()
PRIMA = [("Prove (stampa prima questo)", SCURO, dict.fromkeys(PROVA, 1)),
         ("Cupola e cappucci", STOFFA, {"cupola": 1, "cappuccio": 4})]
DOPO = [("Bianchi", BIANCO, {"disco": 1, "tasto": 1}),
        ("Anello luce", LUCE, {"anello_luce": 1}),
        ("Interni", SCURO, {"camera_davanti_sinistra": 1, "camera_davanti_destra": 1, "camera_dietro_sinistra": 1, "camera_dietro_destra": 1, "condotto": 2})]


# ---------------------------------------------------------------- disposizione
DIST = MARGINE + 0.05                         # un pelo in piu', contro gli arrotondamenti


def disponi(pezzi, letto, tra=DIST):
    """[(nome, quarti, x, y)] oppure None se non ci stanno. Tra due sagome convesse la zona proibita e' esatta."""
    lx, ly, vietata = letto
    proibita = lambda a, b, d: MultiPoint((a[:, None] - b[None]).reshape(-1, 2)).convex_hull.buffer(d, 32)
    messi = []
    for nome in sorted(pezzi, key=lambda n: -np.ptp(sagoma(n, 0), axis=0).prod()):
        meglio = None
        for q in (0, 1):
            s = sagoma(nome, q)
            (ax, ay), (bx, by) = s.min(0), s.max(0)
            if bx - ax > lx - 2 * DIST or by - ay > ly - 2 * DIST:
                continue
            libero = box(DIST - ax, DIST - ay, lx - DIST - bx, ly - DIST - by) - proibita(vietata, s, DIST)
            for *_, x, y, altra in messi:
                libero -= proibita(altra + (x, y), s, tra)
            for x, y in shapely.get_coordinates(libero):
                tutti = np.vstack([s + (x, y)] + [a + (u, w) for *_, u, w, a in messi])
                voto = (round(tutti.max(0).max(), 3), round(tutti.max(0).sum(), 3))
                if meglio is None or voto < meglio[0]:
                    meglio = (voto, (nome, q, x, y, s))
        if meglio is None:
            return None
        messi.append(meglio[1])
    # gruppo al centro del piatto, se la zona vietata lo permette
    tutti = np.vstack([s + (x, y) for *_, x, y, s in messi])
    d = np.array([lx, ly]) / 2 - (tutti.min(0) + tutti.max(0)) / 2
    if any(MultiPoint(s + (x, y) + d).convex_hull.distance(Polygon(vietata)) < DIST for *_, x, y, s in messi):
        d = np.zeros(2)
    return [(n, q, round(x + d[0], 3), round(y + d[1], 3)) for n, q, x, y, _ in messi]


def dividi_scuri(letto):
    """Il minor numero di piatti: prova tutti gli ordini, ogni pezzo va nel primo piatto che lo accetta."""
    migliore = None
    for ordine in itertools.permutations(SCURI):
        piatti = []
        for n in ordine:
            for p in piatti:
                if disponi(p + [n], letto):
                    p.append(n)
                    break
            else:
                piatti.append([n])
        if migliore is None or len(piatti) < len(migliore):
            migliore = piatti
    return [(f"Scuri {i} di {len(migliore)} ({', '.join(p).replace('_', ' ')})", SCURO, dict.fromkeys(p, 1))
            for i, p in enumerate(migliore, 1)]


# ---------------------------------------------------------------- scrittura del 3MF
SPAZI = ('unit="millimeter" xml:lang="it-IT" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
         'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
         'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p"')
XML = '<?xml version="1.0" encoding="UTF-8"?>\n'
REL = "http://schemas.openxmlformats.org/package/2006/relationships"
MODELLO = "http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"
meta = lambda k, v: f"<metadata key={quoteattr(k)} value={quoteattr(str(v))}/>\n"


def maglia(t, ident):
    v, i = np.unique(t.reshape(-1, 3), axis=0, return_inverse=True)
    vert = "\n".join('<vertex x="%.9g" y="%.9g" z="%.9g"/>' % tuple(r) for r in v.tolist())
    tri = "\n".join('<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(r) for r in i.reshape(-1, 3).tolist())
    return (f'{XML}<model {SPAZI}>\n<metadata name="BambuStudio:3mfVersion">1</metadata>\n<resources>\n'
            f'<object id="{ident}" p:UUID="{ident:08x}-81cb-4c03-9d28-80fed5dfa1dc" type="model"><mesh>\n<vertices>\n{vert}\n'
            f'</vertices>\n<triangles>\n{tri}\n</triangles>\n</mesh></object>\n</resources>\n<build/>\n</model>\n')


def scrivi(piatti, conf, uscita=USCITA):
    """piatti: [(nome, filamento, [(pezzo, quarti, x, y)])]"""
    lx, ly, _ = area(conf)
    colonne = math.ceil(math.sqrt(len(piatti)))   # stessa griglia che usa lo slicer
    ogg, voci, sett, lastre, rel, file = [], [], [], [], [], {}
    k = 0
    for ip, (titolo, fil, pezzi) in enumerate(piatti):
        ox, oy = ip % colonne * lx * PASSO, -(ip // colonne) * ly * PASSO
        quanti, visti, dentro = Counter(n for n, *_ in pezzi), Counter(), []
        for nome, q, x, y in pezzi:
            k += 1
            visti[nome] += 1
            parte, intero, perc = 2 * k - 1, 2 * k, f"3D/Objects/{nome}_{k}.model"
            detto = nome + (f" {visti[nome]} di {quanti[nome]}" if quanti[nome] > 1 else "")
            t = leggi_stl(nome)
            file[perc] = maglia(t, parte)
            cx, cy = -(t[:, :, :2].min((0, 1)).astype(float) + t[:, :, :2].max((0, 1))) / 2
            a, b = gira(np.eye(2), q)
            ogg.append(f'<object id="{intero}" p:UUID="{intero:08x}-61cb-4c03-9d28-80fed5dfa1dc" type="model"><components>'
                       f'<component p:path="/{perc}" objectid="{parte}" p:UUID="{intero:08x}-b206-40ff-9872-83e8017abed1" '
                       f'transform="1 0 0 0 1 0 0 0 1 {cx:.9g} {cy:.9g} 0"/></components></object>')
            voci.append(f'<item objectid="{intero}" p:UUID="{intero:08x}-b1ec-4553-aec9-835e5b724bb4" transform="{a[0]:g} {a[1]:g} 0 '
                        f'{b[0]:g} {b[1]:g} 0 0 0 1 {ox + x:.6f} {oy + y:.6f} 0" printable="1"/>')
            rel.append(perc)
            d = TUTTI[nome]
            suoi = (meta("brim_type", "outer_only") + meta("brim_width", f"{d['brim']:g}") if d["brim"] else "") + meta("sparse_infill_density", f"{d['pieno']}%") + (meta("enable_support", 1) if d["supporti"] else "")
            sett.append(f'<object id="{intero}">\n{meta("name", detto)}{meta("extruder", fil)}{suoi}<part id="{parte}" subtype="normal_part">\n'
                        f'{meta("name", detto)}{meta("matrix", f"1 0 0 {cx:.9g} 0 1 0 {cy:.9g} 0 0 1 0 0 0 0 1")}'
                        f'{meta("source_file", nome + ".stl")}</part>\n</object>\n')
            dentro.append(f'<model_instance>\n{meta("object_id", intero)}{meta("instance_id", 0)}{meta("identify_id", 1000 + k)}</model_instance>\n')
        lastre.append(f'<plate>\n{meta("plater_id", ip + 1)}{meta("plater_name", titolo)}{meta("locked", "false")}'
                      f'{meta("bed_type", conf["curr_bed_type"])}{meta("thumbnail_file", f"Metadata/plate_{ip + 1}.png")}{"".join(dentro)}</plate>\n')
        file[f"Metadata/plate_{ip + 1}.png"] = disegna([piatti[ip]], conf, 512, False)
        file[f"Metadata/plate_{ip + 1}_small.png"] = disegna([piatti[ip]], conf, 128, False)
    relazioni = lambda righe: f'{XML}<Relationships xmlns="{REL}">\n' + "\n".join(
        f'<Relationship Target="/{t}" Id="rel-{i}" Type="{x}"/>' for i, (t, x) in enumerate(righe, 1)) + "\n</Relationships>\n"
    copertina = "http://schemas.bambulab.com/package/2021/cover-thumbnail-"
    file["_rels/.rels"] = relazioni([("3D/3dmodel.model", MODELLO), ("Metadata/plate_1.png", REL + "/metadata/thumbnail"),
                                     ("Metadata/plate_1.png", copertina + "middle"), ("Metadata/plate_1_small.png", copertina + "small")])
    file["3D/_rels/3dmodel.model.rels"] = relazioni([(r, MODELLO) for r in rel])
    file["3D/3dmodel.model"] = (
        f'{XML}<model {SPAZI}>\n<metadata name="Application">ElegooSlicer-1.5.3.5</metadata>\n<metadata name="OrcaSlicer">2.4.2</metadata>\n'
        f'<metadata name="BambuStudio:3mfVersion">1</metadata>\n<metadata name="Title">H-Buddy</metadata>\n<resources>\n'
        + "\n".join(ogg) + "\n</resources>\n<build>\n" + "\n".join(voci) + "\n</build>\n</model>\n")
    file["Metadata/model_settings.config"] = f"{XML}<config>\n{''.join(sett)}{''.join(lastre)}</config>\n"
    file["Metadata/project_settings.config"] = json.dumps(conf, indent=4, ensure_ascii=False, sort_keys=True)
    tipi = "".join(f'<Default Extension="{e}" ContentType="{c}"/>' for e, c in (
        ("rels", "application/vnd.openxmlformats-package.relationships+xml"),
        ("model", "application/vnd.ms-package.3dmanufacturing-3dmodel+xml"), ("png", "image/png"), ("config", "text/plain")))
    with zipfile.ZipFile(uscita, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", f'{XML}<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">{tipi}</Types>')
        for n, d in file.items():
            z.writestr(n, d)


def main():
    if "--controlla" not in sys.argv:
        conf = impostazioni()
        letto, piatti = area(conf), []
        for titolo, fil, quanti in PRIMA + dividi_scuri(letto) + DOPO:
            pezzi = [n for n, q in quanti.items() for _ in range(q)]
            # dove c'e' posto i pezzi stanno piu' larghi del minimo: il PETG fa fili
            messi = disponi(pezzi, letto, 10) or disponi(pezzi, letto)
            assert messi, f"il piatto {titolo} non basta"
            piatti.append((titolo, fil, messi))
        scrivi(piatti, conf)
        with open(IMMAGINE, "wb") as f:
            f.write(disegna(piatti, conf, 760))
    controlla()


if __name__ == "__main__":
    main()
