"""Prove di montaggio dentro Blender; si lancia con verifica_montaggio.py."""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import mesh as M  # noqa: E402
from scena_base import carica_insieme, copie  # noqa: E402

ARG = sys.argv[sys.argv.index("--") + 1:]
O = carica_insieme(ARG[0], set(json.loads(ARG[1])))
q = math.sqrt(.5)
T = lambda x, y, z: Matrix.Translation((x, y, z))
Rz = lambda g: Matrix.Rotation(math.radians(-g), 4, "Z")      # orario visto da sopra, come gli azimut del progetto


def percorso(titolo, mobili, fermi, passi):
    """passi = [(nome, matrice)]; dice dove i pezzi si toccano lungo la strada e quanto."""
    peggio, alla_fine, lungo = {}, 0.0, []
    for i, (nome, m) in enumerate(passi):
        for k in mobili:
            O[k].matrix_world = m
        bpy.context.view_layer.update()
        tot = 0.0
        for a in mobili:
            for b in fermi:
                v, dove = M.vol_comune(O[a], O[b])
                if v > 0.02:
                    tot += v
                    if v > peggio.get((a, b), (0,))[0]:
                        peggio[a, b] = (v, nome, dove)
        if i == len(passi) - 1:
            alla_fine = tot
        elif tot > 0.02:
            lungo.append(nome)
    for k in mobili:
        O[k].matrix_world = Matrix()
    print(f"|{titolo}: {'libero per tutta la strada' if not lungo else f'tocca in {len(lungo)} posizioni su {len(passi)}, da {lungo[0]} a {lungo[-1]}'}; a fine corsa {alla_fine:.2f} mm3")
    for (a, b), (v, n, dove) in sorted(peggio.items(), key=lambda x: -x[1][0]):
        print(f"|      {a} / {b}: al massimo {v:.2f} mm3, {n}, attorno a {dove}")
    sys.stdout.flush()
    return not lungo


def chiave(titolo, viti, verso, contro, r=1.6, lunga=60):
    """La chiave a brugola arriva dritta sulla testa? Un cilindro lungo 'lunga' dietro ogni testa."""
    for v in viti:
        lo, hi = M.scatola(O[v])
        c = (lo + hi) / 2
        p = Vector((c[0], c[1], hi[2] + .1 if verso > 0 else lo[2] - .1))
        s = M.cilindro(p, (0, 0, verso), r, lunga)
        colpiti = [(k, round(M.vol_comune(s, O[k])[0], 1)) for k in contro]
        colpiti = [x for x in colpiti if x[1] > .02]
        print(f"|{titolo}, {v} in ({c[0]:.0f}, {c[1]:.0f}): {'chiave libera' if not colpiti else f'chiave BLOCCATA da {colpiti}'}")
        bpy.data.objects.remove(s)


CAPPUCCI = copie(O, "Cappuccio microfono")
DISCO = ["Disco", "Anello luce", "Tasto", "Scheda comandi", *CAPPUCCI, *copie(O, "Vite autofilettante 2x6")]
CAM = {s: [f"Camera {s}, guscio davanti", f"Camera {s}, guscio dietro", c, f"Passafilo {'sinistro' if s == 'sinistra' else 'destro'}"] for s, c in (("sinistra", "Cassa DMA45-8"), ("destra", "Cassa DMA45-8 (2)"))}
CONDOTTI = ["Condotto sinistro", "Condotto destro"]
V22 = copie(O, "Vite autofilettante 2.2x10")
num = lambda n: int(n.split("(")[1][:-1]) if "(" in n else 1
V1, V2, V4 = ([v for v in V22 if a <= num(v) <= b] for a, b in ((1, 8), (9, 16), (17, 20)))
V4B = copie(O, "Vite autofilettante 2.2x8")
SU = lambda da, passo: [(f"z={z:g}", T(0, 0, z)) for z in np.arange(-da, .01, passo)]

print("|--- ORDINE PROPOSTO")
percorso("1 anello alto sale nella cupola da sotto", ["Anello alto"], ["Cupola"], SU(60, 3))
percorso("2 condotti in posto con la cupola e l'anello alto", CONDOTTI, ["Cupola", "Anello alto", *V2], [("in posto", Matrix())])
percorso("3 anello basso sale attorno ai condotti", ["Anello basso"], ["Cupola", "Anello alto", *CONDOTTI, *V2], SU(40, 2))
davanti = ["Cupola", "Anello alto", "Anello basso", *CONDOTTI, *V1, *V2]
for s, x in (("sinistra", 1), ("destra", -1)):
    altra = [] if s == "sinistra" else CAM["sinistra"]
    passi = [(f"z={z:g}, arretrata di 3", T(-3 * q * x, -3 * q, z)) for z in np.arange(-62, .1, 2)] + [(f"avanti, mancano {a}", T(-a * q * x, -a * q, 0)) for a in (2.5, 2, 1.5, 1, .5, 0)]
    percorso(f"4 camera {s} sale arretrata e poi avanza", CAM[s], davanti + altra, passi)
percorso("4 camera sinistra sale dritta, senza arretrare", CAM["sinistra"], davanti, SU(62, 2))
montato = davanti + CAM["sinistra"] + CAM["destra"]
percorso("5 disco completo scende nella bocca", DISCO, montato + V4B, [(f"z=+{z:g}", T(0, 0, z)) for z in np.arange(24, -.1, -1)])
for g in (90, 180, 270):
    percorso(f"5 disco girato di {g} gradi, a 2 mm dal fondo", ["Disco"], ["Anello alto"], [("a 2 mm", T(0, 0, 2) @ Rz(g)), ("a 2 mm", T(0, 0, 2) @ Rz(g))])
tutto = montato + DISCO + V4 + V4B
percorso("6 base sale sull'anello basso", ["Base"], tutto, SU(14, .5))
FONDO = ["Fondo", "Scheda principale"]
percorso("7 fondo con la scheda: sale girato di 6.3 gradi, poi gira", FONDO, tutto + ["Base"],
         [(f"z={z:g}", T(0, 0, z) @ Rz(6.3)) for z in np.arange(-32, .01, 1)] + [(f"gira, mancano {a:.1f}", Rz(a)) for a in np.linspace(6.3, 0, 12)])
percorso("7 fondo girato dalla parte sbagliata", FONDO, tutto + ["Base"], [(f"z={z:g}", T(0, 0, z) @ Rz(-6.3)) for z in np.arange(-32, .01, 1)])
percorso("7 fondo con la scheda: sale gia' dritto", FONDO, tutto + ["Base"], SU(32, 2))
print("|--- CHIAVI")
chiave("viti anello alto da sotto, prima delle camere", V2, -1, ["Cupola", "Anello alto"])
chiave("viti anello alto da sotto, con i condotti", V2, -1, ["Cupola", "Anello alto", *CONDOTTI])
chiave("viti anello basso da sotto", V1, -1, ["Cupola", "Anello basso", *CONDOTTI])
chiave("viti alte delle camere, dalla bocca senza disco", V4B, 1, ["Cupola", "Anello alto", "Anello basso"])
chiave("viti alte delle camere, dalla bocca col disco", V4B, 1, ["Disco", "Scheda comandi"])
chiave("viti basse delle camere", V4, -1, montato)
chiave("viti basse delle camere, con la base", V4, -1, montato + ["Base"])
chiave("viti anello alto da sotto, con le camere", V2, -1, montato)
print("|--- ORDINI ALTERNATIVI")
percorso("anello alto DOPO l'anello basso", ["Anello alto"], ["Cupola", "Anello basso"], SU(60, 3))
percorso("condotti DOPO l'anello basso, salendo dritti", CONDOTTI, ["Cupola", "Anello basso"], SU(60, 3))
percorso("anello basso DOPO le camere", ["Anello basso"], CAM["sinistra"] + CAM["destra"], SU(60, 3))
percorso("camere DOPO la base", CAM["sinistra"], davanti + ["Base"], [(f"z={z:g}", T(-3 * q, -3 * q, z)) for z in np.arange(-62, .1, 3)])
os._exit(0)
