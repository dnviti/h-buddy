#!/usr/bin/env python3
"""Costruisce solidcraft/h-buddy_insieme.sc da step/assieme.step e dalle due schede vere, poi lo ricontrolla. Uso: python3 insieme.py [--controlla]"""
import json
import math
import os
import sys
import zipfile
from collections import Counter

sys.dont_write_bytecode = True
from comuni import ASSIEME, GRUPPI, INSIEME, MECCANICA, PEZZI, SCHEDE, VITI, esegui, misura  # noqa: E402

FILE = INSIEME
ITALIANO = [("C_0603", "Condensatore 0603"), ("C_0805", "Condensatore 0805"), ("CP_Elec", "Condensatore elettrolitico"), ("R_0603", "Resistenza 0603"), ("L_0805", "Ferrite 0805"),
            ("L_Changjiang", "Induttore FNR4030S"), ("D_SMF", "Diodo di protezione SMF"), ("LED_0603", "Spia 0603"), ("LED_SK6812", "Luce SK6812"), ("ts1187", "Pulsante"),
            ("SW-SMD", "Pulsante"), ("SOT-23", "Integrato SOT-23"), ("ESP32", "Modulo ESP32-S31"), ("tqfn", "Amplificatore TQFN-16"), ("TQFN", "Amplificatore TQFN-16"),
            ("ph2", "Connettore cassa JST-PH"), ("CONN-SMD", "Connettore cassa JST-PH"), ("usbc", "Presa USB-C"), ("USB-C", "Presa USB-C"), ("PinHeader", "Pettine di servizio 1x6"),
            ("IDC", "Connettore cavo piatto 2x5"), ("mic", "Microfono IM73D122"), ("MIC-SMD", "Microfono IM73D122"), ("tasto", "Pulsante centrale"), ("Pin", "Piedino luce"), ("principale_PCB", "Circuito principale"),
            ("comandi_PCB", "Circuito comandi")]
# coppie che si toccano apposta: perche'
VOLUTI = [("Vite autofilettante", "", "la vite si scava il filetto nella plastica"),
          ("Stoffa cupola", "Anello basso", "l'anello basso stringe la stoffa"), ("Stoffa cupola", "Anello alto", "l'anello alto stringe la stoffa"),
          ("Stoffa cupola", "Cupola", "stoffa tesa sulla cupola"), ("Guarnizione", "", "schiuma schiacciata"), ("Rondella di schiuma", "", "schiuma schiacciata"),
          ("Passafilo", "Camera", "passafilo incollato nel suo foro"), ("Base", "Anello basso", "bracci a scatto precaricati"), ("Cupola", "Anello basso", "ganci della stoffa precaricati"),
          ("Pulsante centrale", "Circuito comandi", "piedini saldati nella scheda")]


def copia(nome, k):
    return nome if k == 1 else f"{nome} ({k})"


def costruisci():
    os.makedirs(os.path.dirname(FILE), exist_ok=True)
    quante = Counter()
    for b in misura(ASSIEME)["bodies"]:
        n = b["name"].split(" (assieme:1/")[0]
        quante[n] += 1
    assert set(quante) == set(PEZZI) and sum(quante.values()) == 87, quante
    lista = {c["name"]: c for c in esegui([("component.list", {"compact": True})], "--in", ASSIEME)[0]["components"]}
    cmd = [("component.rename", {"component": 0, "name": "H-Buddy"}), ("component.unlock", {"component": "assieme"})]
    assieme = lista["assieme"]["id"]
    # i corpi appartengono alla lettura dello STEP, che sta in questo componente: i gruppi vanno li' dentro
    cmd.append(("component.rename", {"component": assieme, "name": "Altoparlante H-Buddy"}))
    for g in GRUPPI:
        cmd.append(("component.create", {"name": g, "parent": assieme, "activate": False, "grounded": True}))
    for g in VITI:
        cmd.append(("component.create", {"name": g, "parent": "Viteria", "activate": False, "grounded": True}))
    dove = {(v, i): g for g, (v, da, n) in VITI.items() for i in range(da, da + n)}
    occorrenze = {o["name"]: o["id"] for c in esegui([("component.list", {"compact": True})], "--in", ASSIEME)[0]["components"] for o in c["occurrences"]}
    vere = ("Scheda principale", "Scheda comandi")
    for n, (nostro, gruppo, colore) in PEZZI.items():
        if n in vere:
            continue
        for k in range(1, quante[n] + 1):
            o = occorrenze[copia(n, k)]
            cmd.append(("occurrence.reparent", {"occurrence": o, "parent": dove.get((n, k), gruppo)}))
            cmd.append(("occurrence.ground", {"occurrence": o, "grounded": True}))
        cmd.append(("body.rename", {"body": n, "name": nostro}))
        cmd.append(("appearance.assign", {"bodies": [nostro], "color": colore}))
    esegui(cmd, "--in", ASSIEME, "--save", FILE)
    # riletto perche' i corpi hanno cambiato nome
    # nomi dei componenti sinistro/destro e schede vere al posto di quelle semplificate
    tutti = esegui([("component.list", {"compact": True, "bodies": True})], "--in", FILE)[0]["components"]
    cmd = [("component.rename", {"component": c["id"], "name": c["bodies"][0]}) for c in tutti if c["bodies"] and c["bodies"][0] != c["name"] and c["name"] not in vere]
    cmd.append(("component.delete", {"components": ["Scheda principale", "Scheda comandi"]}))
    for nome, m in SCHEDE.items():
        cmd.append(("component.activate", {"component": "Elettronica"}))
        cmd.append(("file.insert_step", {"path": os.path.join(MECCANICA, nome + ".step"), "link": False, "name": "Scheda " + nome, "matrix": m}))
    cmd.append(("component.activate", {"component": "root"}))
    esegui(cmd, "--in", FILE, "--save", FILE)
    tutti = esegui([("component.list", {"compact": True, "bodies": True})], "--in", FILE)[0]["components"]
    cmd = []
    nostri = {v[0] for v in PEZZI.values()} | set(GRUPPI) | set(VITI) | {"Altoparlante H-Buddy"}
    per_id = {c["id"]: c for c in tutti}
    for c in tutti:
        if c["id"] == 0 or c["name"] in nostri:
            continue
        chi = c
        while chi["name"].split(" (")[0] in ("COMPOUND", "SOLID"):      # i modelli a più solidi: KiCad li avvolge, il nome è del genitore
            chi = per_id[chi["occurrences"][0]["parent"]]
        nome = next((it for pre, it in ITALIANO if chi["name"].startswith(pre)), "Corpo della luce" if chi["name"] == "Body" else None)
        assert nome, c["name"]
        cmd.append(("component.rename", {"component": c["id"], "name": nome}))
        for b in c["bodies"]:
            cmd.append(("body.rename", {"bodies": [b], "name": nome}))
    for occ in [o["id"] for c in tutti for o in c["occurrences"] if c["name"] in ("Scheda principale", "Scheda comandi")]:
        cmd.append(("occurrence.ground", {"occurrence": occ, "grounded": True}))
    esegui(cmd, "--in", FILE, "--save", FILE)
    if os.path.exists(FILE + ".bak"):
        os.remove(FILE + ".bak")


def controlla():
    err = []

    def esito(ok, testo):
        print("  OK  " if ok else "  NO  ", testo, flush=True)
        if not ok:
            err.append(testo)

    peso = os.path.getsize(FILE) / 1e6
    ev = misura(FILE)
    avvisi = [(t["name"], t.get("error")) for t in ev["timeline"] if t.get("error")]
    esito(not avvisi, f"si apre senza errori, {peso:.1f} MB {avvisi or ''}")
    with zipfile.ZipFile(FILE) as z:
        doc = z.read("document.json").decode()
    esito("/home/" not in doc and "/tmp/" not in doc and not json.loads(doc).get("links"), "autonomo: nessun percorso esterno")
    corpi = {}
    for b in ev["bodies"]:
        corpi.setdefault(b["name"].split(" (")[0], []).append(b)
    voluti = {v[0] for v in PEZZI.values()}
    nostri = [b for n, l in corpi.items() if n in voluti for b in l]
    schede = len(ev["bodies"]) - len(nostri)
    print(f"      {len(ev['bodies'])} corpi: {len(nostri)} dell'assieme STEP + {schede} delle due schede vere")
    esito(len(nostri) == 85, "85 corpi dell'assieme (87 meno le due schede semplificate)")
    peggio, scarto, resto = 0, 0, list(nostri)
    for a in misura(ASSIEME)["bodies"]:
        n = a["name"].split(" (assieme:1/")[0]
        if n in ("Scheda principale", "Scheda comandi"):
            continue
        b = min((x for x in resto if x["name"].split(" (")[0] == PEZZI[n][0]), key=lambda x: math.dist(x["center_of_mass"], a["center_of_mass"]))
        resto.remove(b)
        peggio = max(peggio, abs(b["volume_mm3"] / a["volume_mm3"] - 1))
        scarto = max(scarto, *(abs(a["bbox"][e][i] - b["bbox"][e][i]) for e in ("min", "max") for i in range(3)))
    esito(not resto and peggio < 1e-3 and scarto < 0.01, f"uguali allo STEP: volume entro {100 * peggio:.5f}%, posizione entro {scarto:.5f} mm")
    lo, hi = ([f(b["bbox"][e][i] for b in nostri if b["name"] != "Cavo USB-C") for i in range(3)] for f, e in ((min, "min"), (max, "max")))
    print("      ingombro senza cavo USB:", [round(h - l, 2) for l, h in zip(lo, hi)], "mm, z da", round(lo[2], 2), "a", round(hi[2], 2))
    viti = sum(len(l) for n, l in corpi.items() if n.startswith("Vite"))
    esito(viti == 34, f"{viti} viti")
    lista = esegui([("component.list", {"compact": True, "bodies": True})], "--in", FILE)[0]["components"]
    padre = next(c["id"] for c in lista if c["name"] == "Altoparlante H-Buddy")
    radice = [c["name"] for c in lista if any(o["parent"] == padre for o in c["occurrences"])]
    esito(sorted(radice) == sorted(GRUPPI), f"gruppi: {', '.join(radice)}")
    r = esegui([("inspect.interference", {"bodies": sorted({b["name"] for b in nostri}), "skip_within": "occurrence", "budget_s": 900}),
                ("inspect.interference", {"bodies": sorted({b["name"] for b in nostri}), "against": sorted({b["name"] for b in ev["bodies"]} - {b["name"] for b in nostri}), "budget_s": 900})], "--in", FILE)
    conta, altre = Counter(), []
    for x in [y for q in r for y in q["interferences"]]:
        for a, b, perche in VOLUTI:
            if any(p.startswith(a) and q.startswith(b) for p, q in ((x["a"], x["b"]), (x["b"], x["a"]))):
                conta[perche] += 1
                break
        else:
            altre.append(x)
    for k, v in conta.items():
        print(f"      voluti {v}: {k}")
    print(f"      non calcolate: {[(u['a'], u['b']) for q in r for u in q['unchecked']]}")
    for x in sorted(altre, key=lambda x: -x["volume_mm3"]):
        print(f"      da guardare: {x['a']} / {x['b']}: {x['volume_mm3']:.3f} mm3")
    esito(not altre, "nessun'altra compenetrazione, schede vere comprese")
    print("ESITO:", "tutto a posto" if not err else err)
    return bool(err)


if __name__ == "__main__":
    if "--controlla" not in sys.argv:
        costruisci()
    sys.exit(controlla())
