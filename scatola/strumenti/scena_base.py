"""Carica l'insieme dentro Blender: un oggetto per pezzo, con nomi corti. Non si lancia da solo: lo usano le scene di immagini.py e verifica_montaggio.py."""
import math
import re

import bpy

import mesh as M


def carica_insieme(obj, nostri):
    """{nome: oggetto}. «Nome», «Nome (2)»...; le schede vere diventano «Scheda principale» e «Scheda comandi»."""
    M.pulisci()
    out, schede = {}, {"Scheda principale": [], "Scheda comandi": []}
    for o in M.carica_corpi(obj):
        breve = re.sub(r"\.\d{3}$", "", o.name)
        m = re.search(r"/([^/]+)\)$", breve)
        testa = breve.split(" (Altop")[0]
        base = re.sub(r" \(\d+\)$", "", testa)
        if base in nostri:
            k = re.search(r"\((\d+)\)$", m[1]) if m else None
            nome = base + (f" ({k[1]})" if k else "")
            assert nome not in out, nome
            o.name = nome
            out[nome] = o
        else:
            schede["Scheda principale" if M.scatola(o)[0][2] < 40 else "Scheda comandi"].append(o)
    for n, l in schede.items():
        out[n] = M.unisci(l, n)
    return out


def liscia(o, gradi=30):
    for p in o.data.polygons:
        p.use_smooth = True
    o.data.set_sharp_from_angle(angle=math.radians(gradi))
    m = o.modifiers.new("facce piane", "WEIGHTED_NORMAL")      # le facce grandi restano piatte anche accanto ai raccordi
    m.keep_sharp, m.weight = True, 100


def copie(O, *nomi):
    """Tutte le copie dei pezzi indicati."""
    return [k for k in O if re.sub(r" \(\d+\)$", "", k) in nomi]
