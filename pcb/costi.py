#!/usr/bin/env python3
"""Stima per N schede assemblate da JLCPCB, tipo «Standard», una faccia. Prezzi dei pezzi in pezzi.py (jlcpcb.com, 30/12/2026).

Tariffe: jlcpcb.com/help/article/pcb-assembly-price, letta il 30/12/2026. Schede nude: preventivi JLCPCB per misure simili
(72 × 56 mm, ENIG: 4 strati 25,10 $, 2 strati 19,10 $), dicembre 2026. Spedizione, IVA e dogana sono fuori.
"""
import sys

import pcbnew

import comandi
import comuni as c
import principale

AVVIO, STENCIL, CARICO, PUNTO = 25.56, 8.21, 1.53, .0016
NUDE = {"principale": 25.10, "comandi": 19.10}


def stima(m, n):
    fuori = getattr(m, "A_MANO_JLC", ())
    p = [x for x in m.POSE if x.pezzo.classe != "Meccanico" and x.ref not in fuori]
    pezzi = n * sum(x.pezzo.prezzo for x in p)
    est = len({x.pezzo for x in p})
    b = pcbnew.LoadBoard(f"{c.QUI}/{m.NOME}/{m.NOME}.kicad_pcb")
    punti = n * sum(1 for x in p for z in b.FindFootprintByReference(x.ref).Pads() if z.GetNumber() and z.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH)
    v = {"schede nude, ENIG": NUDE[m.NOME], "avvio e stampino": AVVIO + STENCIL, f"caricamento di {est} tipi di pezzo": est * CARICO,
         f"{punti} saldature": punti * PUNTO, f"componenti ({len(p)} per scheda)": pezzi}
    return v


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    tot = 0
    for m in (principale, comandi):
        v = stima(m, n)
        print(f"\n{m.NOME}, {n} pezzi")
        for k, x in v.items():
            print(f"  {k:<45}{x:>9.2f} $")
        print(f"  {'totale':<45}{sum(v.values()):>9.2f} $")
        tot += sum(v.values())
    print(f"\nTutto: {tot:.0f} $, cioè {tot / n:.0f} $ per altoparlante (più spedizione, IVA e dogana)")
