#!/usr/bin/env python3
"""Rifà tutto da zero: librerie, schemi, schede, file per JLCPCB e PCBWay, disegni, STEP. Si ferma al primo errore di ERC, DRC o dei controlli.

    python3 genera.py                 tutto, con le piste salvate in tracce_*.json
    python3 genera.py --sbroglia      rifà anche le piste (serve FREEROUTING_JAR), poi tutto il resto
    python3 genera.py --esporta       Gerber e disegni dalle schede così come sono, senza rifarle
    python3 genera.py --prova         solo schemi, schede ed ERC/DRC
    python3 genera.py principale ...  una scheda sola
"""
import json
import os
import subprocess
import sys

import comandi
import comuni as c
import libreria
import principale


def esporta(m, sch, pcb):
    dest = os.path.join(c.QUI, "produzione", m.NOME)
    os.makedirs(dest, exist_ok=True)
    c.gerber(pcb, dest, m.STRATI)
    import consegna
    consegna.disegni(m, sch, pcb)


def una(m, sbroglia, prova):
    cart = os.path.join(c.QUI, m.NOME)
    os.makedirs(cart, exist_ok=True)
    sch = m.schema(cart)
    c.progetto(cart, m.NOME, m.CLASSI, m.ASSEGNA, getattr(m, "REGOLE", {}))
    reti = c.reti_da_schema(sch)
    pcb = os.path.join(cart, f"{m.NOME}.kicad_pcb")
    ftr = os.path.join(c.QUI, f"tracce_{m.NOME}.json")
    if sbroglia:
        m.scheda(reti, True).salva(cart, m.STRAT)
        import pcbnew
        s = m.scheda(reti, True)
        s.b = pcbnew.LoadBoard(pcb)         # riletta con le classi di rete del progetto
        s.fp = {f.GetReference(): f for f in s.b.GetFootprints()}
        s.riempi()
        t = c.sbroglia(s, cart)
        with open(ftr, "w") as f:
            f.write("[\n" + ",\n".join(json.dumps(r) for r in t) + "\n]\n")
    s = m.scheda(reti)
    t = json.load(open(ftr))
    c.applica(s, t)
    m.serigrafia(s)
    if sbroglia:        # le vie di massa schivano le scritte: si decidono qui e poi restano ferme, anche se cambia un testo
        m.cuciture(s)
        s.riempi(); s.pota()
        with open(ftr, "w") as f:
            f.write("[\n" + ",\n".join(json.dumps(r) for r in t + c.vie_aggiunte(s, t)) + "\n]\n")
    s.riempi()
    senza = s.sigle(m.interno(), getattr(m, "SIGLE", 4.5))
    s.salva(cart, m.STRAT)
    if senza:
        print("  sigle senza posto sulla serigrafia:", ", ".join(senza))
    v = c.erc_drc(sch, pcb)
    print(f"  ERC {len(v['erc'])}, DRC + collegamenti + parità {len(v['drc'])}")
    if v["erc"] or v["drc"]:
        c.stampa_violazioni(v["erc"]); c.stampa_violazioni(v["drc"])
        if not prova:
            raise SystemExit(1)
    if prova:
        return
    esporta(m, sch, pcb)
    c.distinta(s, os.path.join(c.QUI, "produzione", m.NOME), getattr(m, "A_MANO_JLC", ()))


def main():
    a = sys.argv[1:]
    libreria.tutto()
    for m in (principale, comandi):
        if m.NOME in a or not {"principale", "comandi"} & set(a):
            if "--esporta" in a:
                f = os.path.join(c.QUI, m.NOME, m.NOME)
                v = c.erc_drc(f + ".kicad_sch", f + ".kicad_pcb")
                print(f"{m.NOME}: ERC {len(v['erc'])}, DRC + collegamenti + parità {len(v['drc'])}")
                esporta(m, f + ".kicad_sch", f + ".kicad_pcb")
            else:
                una(m, "--sbroglia" in a, "--prova" in a)
    if "--prova" not in a:
        import controlli
        controlli.tutti()


if __name__ == "__main__":
    os.chdir(c.QUI)
    main()
