#!/usr/bin/env python3
"""Modelli 3D dei pezzi che la libreria di KiCad non ha: solidi semplici fatti da noi, senza marchi.

Scrive libreria/modelli/{mic,ph2,tqfn,ts1187,usbc}.step con solidcraft-cli. Misure in mm prese dalle impronte e dagli ingombri dei
pezzi; origine e verso sono quelli attesi dalle impronte. Il sesto modello, tasto_12x12x4.3.step, è anch'esso nostro.
"""
import json
import os

import comuni as c

DOVE = os.path.join(c.LIB, "modelli")
NERO, SCURO, METALLO, ORO, PANNA, CHIARO = "#1f1f1f", "#3a3a3a", "#c4c6c8", "#d4ad45", "#e6dcc8", "#e8e8e8"


class Modello:
    """Raccoglie i comandi di SolidCraft e il colore di ogni corpo."""

    def __init__(self):
        self.comandi, self.colori = [], {}

    def fai(self, comando, **k):
        self.comandi.append({"command": comando, "params": k})

    def _corpo(self, nome, colore, operazione, su):
        if nome and operazione == "new":
            self.colori.setdefault(colore, []).append(nome)
            return {"operation": "new", "body_name": nome}
        return {"operation": operazione, "targets": su}

    def scatola(self, x, y, z, nome=None, colore=None, operazione="new", su=None):
        self.fai("solid.box", corner=[x[0], y[0], z[0]], length=round(x[1] - x[0], 3), width=round(y[1] - y[0], 3), height=round(z[1] - z[0], 3),
                 **self._corpo(nome, colore, operazione, su))

    def tondo(self, x, y, z, r, nome=None, colore=None, operazione="new", su=None):
        self.fai("solid.cylinder", base=[x, y, z[0]], radius=r, height=round(z[1] - z[0], 3), **self._corpo(nome, colore, operazione, su))

    def prisma(self, piano, da, spessore, disegno, nome=None, colore=None, operazione="new", su=None):
        """Disegno (comando, parametri) sul piano «XY» o «XZ» spostato di «da» lungo la normale, poi estruso."""
        s = f"s{len(self.comandi)}"
        self.fai("sketch.create", plane=piano, offset=da, name=s)
        self.fai(disegno[0], **disegno[1])
        self.fai("sketch.finish")
        self.fai("solid.extrude", sketch=s, distance=spessore, **self._corpo(nome, colore, operazione, su))

    def salva(self, file):
        comandi = self.comandi + [{"command": "appearance.assign", "params": {"bodies": nomi, "color": k}} for k, nomi in self.colori.items()]
        c.esegui("solidcraft-cli", "run", "-", "--out", os.path.join(DOVE, file), "--quiet", input=json.dumps({"commands": comandi}))


def microfono():
    """4 × 3 × 1,2 mm, foro del suono sotto, verso -y."""
    m = Modello()
    m.scatola((-1.5, 1.5), (-2, 2), (0, .25), "base", NERO)
    m.tondo(0, -.68, (0, .25), .3, operazione="cut", su=["base"])
    m.scatola((-1.35, 1.35), (-1.85, 1.85), (.25, 1.2), "coperchio", METALLO)
    m.fai("solid.fillet", edges=[[x, y, .72] for x in (-1.35, 1.35) for y in (-1.85, 1.85)], radius=.35)
    m.fai("solid.fillet", edges=[[1.35, 0, 1.2]], radius=.2)
    m.tondo(0, -.68, (-.01, 0), 1.0, "anello", ORO)
    m.tondo(0, -.68, (-.01, 0), .55, operazione="cut", su=["anello"])
    for i, (x, y) in enumerate((x, y) for x in (-.85, .85) for y in (.8, 1.5)):
        m.scatola((x - .35, x + .35), (y - .225, y + .225), (-.01, 0), f"piazzola {i + 1}", ORO)
    m.salva("mic.step")


def connettore_cassa():
    """JST PH a 2 poli, orizzontale: bocca verso -y, piedini da saldare a +y, linguette di fissaggio ai lati."""
    m = Modello()
    m.scatola((-4.75, 2.75), (-1.65, 4.35), (0, 5.5), "corpo", PANNA)
    m.scatola((-4.75, 2.75), (4.35, 6.0), (0, 3.0), operazione="join", su=["corpo"])
    m.scatola((-3.75, 1.75), (-1.65, 3.2), (.6, 4.6), operazione="cut", su=["corpo"])
    for x in (-3.5, .5):
        m.scatola((x, x + 1), (.2, 4.35), (4.6, 5.5), operazione="cut", su=["corpo"])
    for i, x in enumerate((-2, 0), 1):
        m.scatola((x - .25, x + .25), (-1.0, 3.2), (2.95, 3.45), f"piolo {i}", METALLO)
        m.scatola((x - .25, x + .25), (6.0, 7.0), (0, .5), f"piedino {i}", METALLO)
    for i, x in enumerate((-5.0, 2.75), 1):
        m.scatola((x, x + .25), (-1.65, 1.65), (0, 2.75), f"linguetta {i}", METALLO)
    m.salva("ph2.step")


def amplificatore():
    """TQFN-16 3 × 3 × 0,75, passo 0,5, piazzola centrale 1,5 × 1,5, punto del piedino 1 verso -x, -y."""
    m = Modello()
    m.scatola((-1.5, 1.5), (-1.5, 1.5), (0, .75), "corpo", SCURO)
    n = 0
    for v in (-.75, -.25, .25, .75):
        q = (v - .125, v + .125)
        for x, y in (((-1.51, -1.1), q), ((1.1, 1.51), q), (q, (-1.51, -1.1)), (q, (1.1, 1.51))):
            n += 1
            m.scatola(x, y, (-.01, .2), operazione="cut", su=["corpo"])
            m.scatola(x, y, (-.01, .2), f"piedino {n}", METALLO)
    m.scatola((-.75, .75), (-.75, .75), (-.01, 0), "piazzola", METALLO)
    m.tondo(-1.2, -1.15, (.74, .75), .14, operazione="cut", su=["corpo"])
    m.tondo(-1.2, -1.15, (.74, .75), .14, "punto", CHIARO)
    m.salva("tqfn.step")


def pulsante():
    """XKB TS-1187A: corpo 5,2 × 5,2, alto 1,5 con il tasto tondo, quattro piedini (6,5 da punta a punta)."""
    m = Modello()
    punti = [[1.29, 2.6], [-1.29, 2.6], [-2.6, 1.29], [-2.6, -1.29], [-1.29, -2.6], [1.29, -2.6], [2.6, -1.29], [2.6, 1.29]]
    ottagono = ("sketch.line", {"points": punti, "closed": True})
    m.prisma("XY", 0, .7, ottagono, "base", NERO)
    m.prisma("XY", .7, .5, ottagono, "lamiera", METALLO)
    m.tondo(0, 0, (1.2, 1.5), 1.0, "tasto", SCURO)
    for i, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1)), 1):
        x, y = sorted((1.9 * sx, 3.25 * sx)), sorted((1.6 * sy, 2.1 * sy))
        m.scatola(x, y, (-.05, .2), operazione="cut", su=["base"])
        m.scatola(x, y, (-.05, .2), f"piedino {i}", METALLO)
    m.salva("ts1187.step")


def presa_usb():
    """USB-C orizzontale a 16 contatti (HRO TYPE-C-31-M-12): bocca verso +y, contatti da saldare verso -y."""
    m = Modello()
    bocca = ("sketch.slot.center_to_center", {"p0": [-2.89, -1.63], "p1": [2.89, -1.63], "width": 2.56})     # sul piano XZ: y del disegno = -z
    m.scatola((-4.47, 4.47), (-4.7, 2.6), (0, 3.25), "guscio", METALLO)
    m.fai("solid.fillet", edges=[[x, -1.05, z] for x in (-4.47, 4.47) for z in (0, 3.25)], radius=1.2)
    m.prisma("XZ", -4.7, 7.3, bocca, operazione="cut", su=["guscio"])
    for x in (-4.47, 4.17):
        for y in ((-4.7, -3.7), (-.45, .35)):
            m.scatola((x, x + .3), y, (-.85, 1.3), operazione="join", su=["guscio"])
    m.prisma("XZ", -4.7, 1.1, bocca, "fondo isolante", NERO)
    m.scatola((-3.35, 3.35), (-3.6, 1.8), (1.28, 1.98), "lingua", SCURO)
    for i, x in enumerate((-2.89, 2.89), 1):
        m.tondo(x, -3.66, (-.85, 0), .25, f"perno {i}", NERO)
    contatti = [(s * x, w) for x, w in ((3.2, .4), (2.4, .4), (1.75, .25), (1.25, .25), (.75, .25), (.25, .25)) for s in (-1, 1)]
    for i, (x, w) in enumerate(contatti, 1):
        m.scatola((x - w / 2, x + w / 2), (-5.3, -4.7), (0, .15), f"contatto {i}", ORO)
    m.salva("usbc.step")


if __name__ == "__main__":
    for f in (microfono, connettore_cassa, amplificatore, pulsante, presa_usb):
        f()
        print(" ", f.__name__)
