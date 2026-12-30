#!/usr/bin/env python3
"""Scrive distinta.json: pezzi stampati, viti, schiume, stoffa e acquisti, confrontati con progetto.md. Uso: python3 distinta.py   (dopo affetta.py e cartamodello.py)"""
import json
import os
import re
import sys
from collections import Counter

sys.dont_write_bytecode = True
from comuni import SCATOLA, VITI  # noqa: E402
from piatti_dati import COLORI, PETG, PROVA, STAMPATI, file_stl  # noqa: E402

USCITA = os.path.join(SCATOLA, "distinta.json")
leggi = lambda *p: json.load(open(os.path.join(SCATOLA, *p), encoding="utf-8"))
A_COSA_SERVE = {
    "prova_anello_alto": "con prova_disco: scatto del disco", "prova_disco": "con prova_anello_alto: scatto del disco", "prova_base": "in prova_anello_basso: scatto della base; con prova_fondo: gancio",
    "prova_anello_basso": "con prova_base: scatto; con prova_cupola e due viti 2.2 × 10: stoffa", "prova_fondo": "in prova_base: gancio che gira", "prova_cupola": "con prova_anello_basso: la stoffa tiene",
    "prova_microfono": "con cappuccio_x1: stoffa del microfono", "cappuccio_x1": "in prova_microfono: stoffa del microfono", "prova_giunto_linguetta": "da incollare a prova_giunto_gola",
    "prova_giunto_gola": "da incollare a prova_giunto_linguetta", "prova_tenuta_a": "con prova_tenuta_b, schiuma da 3 mm e quattro viti 3 × 10: tenuta dell'aria", "prova_tenuta_b": "con prova_tenuta_a: tenuta dell'aria"}
DOVE_VITI = {
    "Anello basso su cupola": ("da sotto, in croce; tirano la stoffa", "chiave 1,5 mm"), "Anello alto su cupola": ("da sotto, in croce; fermano la stoffa alla bocca", "chiave 1,5 mm, gambo di almeno 60 mm"),
    "Camere su anello basso": ("da sotto, due per camera", "chiave 1,5 mm"), "Camere su anello alto": ("dalla bocca, una per camera, prima del disco", "chiave 1,5 mm"),
    "Scheda comandi su disco": ("dal lato componenti, in croce; premono i quattro microfoni", "chiave 1,5 mm"), "Casse su camere": ("da davanti, quattro per cassa, in croce", "chiave 2 mm")}
DOVE_SCHIUMA = {
    "Guarnizione microfono": "tra ogni cappuccio e la scheda comandi", "Guarnizione cassa": "tra flangia della cassa e guscio davanti", "Guarnizione condotto": "tra cassa e condotto",
    "Guarnizione griglia": "bordo curvo del condotto, contro la cupola", "Schiuma appoggio": "sui due appoggi alti del fondo, sotto le camere", "Rondella di schiuma": "sulle orecchie delle camere, sotto l'anello basso"}
MISURE_SCHIUMA = {"Guarnizione microfono": "Ø 6,4 mm, foro Ø 2,5", "Guarnizione cassa": "46 × 46 mm, foro Ø 40,5, quattro fori Ø 3,3 a interasse 35,5", "Guarnizione condotto": "46 × 46 mm fuori, 41 × 41 dentro",
                  "Guarnizione griglia": "cornice sagomata, sul cartamodello", "Schiuma appoggio": "Ø 9 mm", "Rondella di schiuma": "Ø 8 mm, foro Ø 5,2"}


def tabella_progetto():
    """Righe della tabella «Pezzi» di progetto.md: {pezzo: (quanti, supporti, pieno, bordo)}."""
    t = open(os.path.join(SCATOLA, "progetto.md"), encoding="utf-8").read()
    t = t[t.index("## Pezzi"):t.index("*Ogni pezzo")]
    out = {}
    for riga in re.findall(r"^\| (.+) \|$", t, re.M)[1:]:
        nome, n, faccia, supporti, pieno, *_ = [c.strip() for c in riga.split(" | ")]
        voce = (supporti.startswith("sì"), int(pieno.rstrip("%")), 4.0 if re.search(r"bordo[^;]*4 mm", faccia) else 0.0)
        if nome.startswith("camera"):
            for lato in ("sinistra", "destra"):
                out[f"camera_{'davanti' if 'davanti' in nome else 'dietro'}_{lato}"] = (1, *voce)
        else:
            out[nome] = (int(n.split()[0]), *voce)
    return out


def main():
    tempi, misure = leggi("stampa", "tempi_piatti.json"), leggi("stoffa", "misure.json")
    progetto = tabella_progetto()
    assert progetto == {n: (d["quanti"], d["supporti"], d["pieno"], d["brim"]) for n, d in STAMPATI.items()}, "tabella dei pezzi diversa da progetto.md"
    piatto = {n: p["numero"] for p in tempi["piatti"] for n in p["pezzi"]}

    def pezzo(n, d, **altro):
        t = tempi["pezzi"][n]
        return dict(nome=n, file=os.path.relpath(file_stl(n), SCATOLA), quantita=d["quanti"], piatto=piatto[n], materiale="PETG", colore=COLORI[d["filamento"]], pieno_percento=d["pieno"],
                    supporti="solo dal piatto" if d["supporti"] else "no", bordo_di_adesione_mm=d["brim"], grammi_uno=t["grammi"], minuti_uno=t["minuti"], **altro)

    viti = [dict(giunto=g, vite=v.replace("Vite autofilettante ", "").replace("x", " × ") + " mm", tipo="autofilettante per plastica, testa cilindrica a brugola", quantita=n, dove=DOVE_VITI[g][0], attrezzo=DOVE_VITI[g][1]) for g, (v, _, n) in VITI.items()]
    totali = Counter()
    for v in viti:
        totali[v["vite"]] += v["quantita"]
    detto = int(re.search(r"In tutto (\d+) viti", open(os.path.join(SCATOLA, "progetto.md"), encoding="utf-8").read())[1])
    assert sum(totali.values()) == detto == 34
    s = misure["stoffa"]
    dati = dict(
        nota="Pesi e tempi calcolati da ElegooSlicer, non misurati. Niente è stato ancora stampato o montato.",
        stampa=dict(progetto="stampa/h-buddy_piatti.3mf", stampante="Elegoo Centauri Carbon 2, ugello 0,4", programma=tempi["programma"], strato_mm=0.2, pareti=4, strati_sopra_sotto=5, generatore_pareti="Arachne",
                    ugello_gradi=int(PETG["nozzle_temperature"]), piatto_gradi=int(PETG["textured_plate_temp"]), ventola_percento=[int(PETG["fan_min_speed"]), int(PETG["fan_max_speed"])], ventola_ponti_percento=int(PETG["overhang_fan_speed"]),
                    piatti=tempi["piatti"], minuti_totali=sum(p["minuti"] for p in tempi["piatti"]), grammi_totali=round(sum(p["grammi"] for p in tempi["piatti"]), 1),
                    grammi_senza_prove=round(sum(p["grammi"] for p in tempi["piatti"][1:]), 1), minuti_senza_prove=sum(p["minuti"] for p in tempi["piatti"][1:])),
        pezzi=[pezzo(n, d) for n, d in STAMPATI.items()], prove=[pezzo(n, d, serve_a=A_COSA_SERVE[n]) for n, d in PROVA.items()],
        viti=dict(totale=sum(totali.values()), per_misura=dict(totali), gruppi=viti, inserti=0, dadi=0, scorta="una decina per misura: servono anche per le prove"),
        schiume=[dict(nome=n, spessore_mm=d["spessore"], montata_mm=d["montata"], quantita=d["pezzi"], misure=MISURE_SCHIUMA[n], dove=DOVE_SCHIUMA[n], celle="chiuse", **({"striscia_alternativa_mm": [2.5, misure["striscia_griglia"]]} if n == "Guarnizione griglia" else {}))
                 for n, d in misure["schiume"].items()],
        stoffa=[dict(nome="Stoffa della cupola", quantita=1, diametro_mm=round(2 * s["raggio_taglio"]), foro_mm=round(2 * s["raggio_foro"]), taglietti=16, taglietto_mm=8, riga_rossa_mm=round(2 * s["raggio_orlo"]), riga_blu_mm=round(2 * s["raggio_cresta"]),
                     tiro_percento=round(100 * (s["tiro"] - 1)), allungamento_minimo_percento=60, spessore_mm=0.6, spessore_ammesso_mm=[0.45, 0.8]),
                dict(nome="Stoffa dei microfoni", quantita=4, diametro_mm=misure["cerchio_microfoni"], rifilare_a_mm=3)],
        acquisti=[dict(nome="Cassa Dayton Audio DMA45-8", quantita=2, misure="flangia 46 × 46 × 3 mm, profondità 26,1 mm"),
                  dict(nome="Scheda principale v1.1", quantita=1, misure="65 × 55 mm"), dict(nome="Scheda comandi v1.0", quantita=1, misure="Ø 79 mm"), dict(nome="Cavo piatto 2 × 5 con due connettori", quantita=1, misure="passo 2,54 mm"),
                  dict(nome="Piedino adesivo", quantita=4, misure="Ø 12,7 × 3,5 mm"), dict(nome="Passafilo in gomma o TPU", quantita=2, misure="Ø 4,4 mm, foro Ø 2,4, lungo 2,5", nota="nell'assieme STEP ma non in progetto.md; il silicone chiude comunque il foro"),
                  dict(nome="Rete elastica in 4 direzioni", quantita=1, misure="40 × 30 cm, circa 0,6 mm"), dict(nome="Schiuma adesiva a celle chiuse, 1,5 mm", quantita=1, misure="ritaglio 5 × 5 cm"),
                  dict(nome="Schiuma adesiva a celle chiuse, 2 mm", quantita=1, misure="ritaglio 15 × 10 cm"), dict(nome="Schiuma adesiva a celle chiuse, 3 mm", quantita=1, misure="foglio 15 × 15 cm"),
                  dict(nome="Colla epossidica a due componenti, lenta", quantita=1, misure="25 ml", dove="giunto delle camere e condotti"), dict(nome="Silicone neutro", quantita=1, misure="tubetto", dove="foro del cavo delle camere"),
                  dict(nome="Cavo a due fili con connettore JST-PH a 2 poli", quantita=2, misure="circa 15-20 cm l'uno"), dict(nome="Ovatta di poliestere", quantita=1, misure="1,5-2 g per camera"),
                  dict(nome="Cavo USB-C e alimentatore 5 V 3 A", quantita=1, misure="gomma della spina al massimo 13,6 × 8 mm")],
        attrezzi=["chiave a brugola 1,5 mm, gambo di almeno 60 mm", "chiave a brugola 2 mm", "punte da 1,8, 1,9 e 2,6 mm da girare a mano", "carta vetrata grana 120", "forbici, taglierino, compasso", "cacciavite piatto per riaprire il fondo"],
        ordine_di_montaggio=["disco completo, sul banco", "due camere complete, sul banco", "anello alto e stoffa sulla cupola", "due condotti", "anello basso", "due camere", "disco a scatto", "base a scatto", "scheda principale sul fondo", "fondo girato e piedini"],
        prima_del_disco="Provare tutta l'elettronica: scattato il disco, con le camere montate, non c'è una via verificata per toglierlo.")
    with open(USCITA, "w", encoding="utf-8") as f:
        json.dump(dati, f, ensure_ascii=False, indent=1)
    print(f"{len(dati['pezzi'])} pezzi ({sum(p['quantita'] for p in dati['pezzi'])} stampe), {len(dati['prove'])} prove, viti {dict(totali)}, schiume {sum(x['quantita'] for x in dati['schiume'])}, tutto uguale alla tabella di progetto.md")


if __name__ == "__main__":
    main()
