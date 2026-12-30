"""Rotazione e centro per il CPL di JLCPCB.

JLCPCB appoggia ogni pezzo con la PROPRIA impronta, che spesso è girata rispetto a quella di KiCad. Qui le due impronte si confrontano
piazzola per piazzola (stesso numero, o stessa funzione): si trova di quanto è girata quella di JLCPCB e dove cade il suo centro.
Se nessuna rotazione combacia, il programma si ferma.

Le impronte di JLCPCB non sono ridistribuibili e non stanno qui: senza controlli/fonti/impronte_jlcpcb.json il confronto si salta
e cpl_jlcpcb.csv resta quello approvato (README.md, «Le impronte di JLCPCB»).
"""
import functools
import json
import math
import os

import pcbnew

import comuni

DATI = os.path.join(comuni.QUI, "controlli", "fonti", "impronte_jlcpcb.json")
SALTATO = "saltato: dati JLCPCB non ridistribuibili"
J = json.load(open(DATI, encoding="utf-8"))["pezzi"] if os.path.exists(DATI) else None
if J is None:
    print(f"  rotazioni per JLCPCB {SALTATO}; cpl_jlcpcb.csv resta quello approvato")
# numeri diversi, stessa funzione: {codice: {numero JLCPCB: numero nostro}}
CAMBIO = {"C2286": {"1": "2", "2": "1"},                                        # LED: da loro 1 = anodo, da noi 1 = catodo
          "C5563886": {"5": "-"},                                               # massa ad anello: da loro il centro è il foro, da noi un punto del bordo
          "C165948": {"A1B12": "A1", "B1A12": "B1", "A4B9": "A4", "B4A9": "B4"}}
# pezzi senza verso: contano solo le posizioni
SENZA_VERSO = {"C318884", "C87494"}
TOLLERANZA = 0.6    # mm: le piazzole possono essere più lunghe o più corte, ma non altrove


def _nostre(imp):
    lib, nome = imp.split(":")
    f = pcbnew.FootprintLoad(comuni.PRETTY if lib == "altoparlante" else f"{comuni.KFP}/{lib}.pretty", nome)
    out = {}
    for p in f.Pads():
        if p.GetNumber() and p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH:
            q = p.GetPosition()
            out.setdefault(p.GetNumber(), []).append((pcbnew.ToMM(q.x), pcbnew.ToMM(q.y)))
    return out


@functools.lru_cache(None)
def confronto(lcsc, imp):
    """(gradi antiorari, dx, dy, scarto massimo, piazzole confrontate); dx, dy = centro dell'ingombro nel sistema della nostra impronta, y in su."""
    noi, loro, c = _nostre(imp), J[lcsc]["piazzole"], CAMBIO.get(lcsc, {})
    migliori = []
    for g in (0, 90, 180, 270):
        s, k = round(math.sin(math.radians(g))), round(math.cos(math.radians(g)))
        cop = []
        for n, x, y, *_ in loro:
            a = (x * k + y * s, -x * s + y * k)       # antiorario sullo schermo, y in giù
            if lcsc in SENZA_VERSO:
                tutte = [q for v in noi.values() for q in v]
                cop.append((a, min(tutte, key=lambda q: math.dist(a, _rel(q, tutte)))))
            elif len(noi.get(c.get(n, n), [])) == 1:
                cop.append((a, noi[c.get(n, n)][0]))
        dx = sum(q[0] - a[0] for a, q in cop) / len(cop)
        dy = sum(q[1] - a[1] for a, q in cop) / len(cop)
        err = max(math.hypot(q[0] - a[0] - dx, q[1] - a[1] - dy) for a, q in cop)
        migliori.append((round(err, 3), g, round(dx, 3), round(-dy, 3), len(cop)))
    migliori.sort()
    err, g, dx, dy, n = migliori[0]
    if err > TOLLERANZA or n < 2:
        raise SystemExit(f"{lcsc} / {imp}: nessuna rotazione combacia {migliori}")
    # il «Mid X/Y» di JLCPCB è il centro dell'ingombro delle piazzole, non l'origine del disegno
    cx = (min(x - w / 2 for _, x, _, w, _ in loro) + max(x + w / 2 for _, x, _, w, _ in loro)) / 2
    cy = -(min(y - h / 2 for _, _, y, _, h in loro) + max(y + h / 2 for _, _, y, _, h in loro)) / 2
    s, k = math.sin(math.radians(g)), math.cos(math.radians(g))
    return g, round(dx + cx * k - cy * s, 3), round(dy + cx * s + cy * k, 3), err, n


def _rel(q, tutte):
    cx, cy = (sum(p[i] for p in tutte) / len(tutte) for i in (0, 1))
    return q[0] - cx, q[1] - cy


def correzione(p):
    if p.pezzo.lcsc not in J:       # modulo ESP32: JLCPCB non pubblica l'impronta, vale quella della scheda tecnica
        if "WROOM" not in p.pezzo.mpn and not p.pezzo.imp.startswith(("Resistor_SMD", "Capacitor_SMD")):
            raise SystemExit(f"{p.ref}: manca l'impronta JLCPCB di {p.pezzo.lcsc}")
        return p.x, p.y, p.rot % 360
    g, dx, dy, *_ = confronto(p.pezzo.lcsc, p.pezzo.imp)
    a = math.radians(p.rot)
    return p.x + dx * math.cos(a) - dy * math.sin(a), p.y + dx * math.sin(a) + dy * math.cos(a), (p.rot + g) % 360
