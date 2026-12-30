#!/usr/bin/env python3
"""H-Buddy, prototipo su breadboard: controlla i fili contro ../componenti.json e disegna gli SVG e la tabella dei fili.

Uso: python3 genera.py    (scrive disegni/*.svg, le tabelle dei fili nel README e h-buddy-breadboard.pdf; per il PDF serve Chrome)
"""
import html
import json
import math
import pathlib
import re
import shutil
import subprocess
import tempfile

QUI = pathlib.Path(__file__).resolve().parent
DATI = json.loads((QUI.parent / "componenti.json").read_text(encoding="utf-8"))
P = 2.54
COLONNE, LUNGA, ALTA = 63, 165.0, 55.0
RIGHE = {"a": 13.97, "b": 11.43, "c": 8.89, "d": 6.35, "e": 3.81, "f": -3.81, "g": -6.35, "h": -8.89, "i": -11.43, "j": -13.97,
         "S+": -21.59, "S-": -24.13, "G+": 21.59, "G-": 24.13}

# Nome sulla breadboard -> piedino in componenti.json. Tasto e luce, nella versione definitiva, stanno sulla basetta comandi (J6).
ALIAS = {"SW.1": "J6.1", "SW.2": "J6.2", "L.GND": "J6.2", "L.DIN": "J6.3", "L.5V": "J6.4"}
AMP = "LRC BCLK DIN GAIN SD GND VIN".split()
PEZZI = {}
for j, c0 in enumerate((17, 12, 7, 2)):
    PEZZI |= {f"J{j + 1}.{i + 1}": f"f{c0 + i}" for i in range(4)}
PEZZI |= {"R1.1": "j23", "R1.2": "j19",
          "SW.1": "d34", "SW.2": "g36", "L.DIN": "e39", "L.5V": "e40", "L.GND": "e41", "R6.1": "c43", "R6.2": "c39",
          "D1.A": "G+39", "D1.K": "a40", "R2.1": "b45", "R2.2": "b49", "C1.+": "G+52", "C1.-": "G-52", "C2.+": "G+57", "C2.-": "G-57",
          "R7.1": "d63", "R7.2": "d60"}
PEZZI |= {f"U2.{n}": f"e{48 + i}" for i, n in enumerate(AMP)} | {f"U3.{n}": f"e{56 + i}" for i, n in enumerate(AMP)}
# fori coperti dalle schedine degli amplificatori e dal corpo del tasto
COPERTI = {f"{r}{c}" for r in "fghij" for c in [*range(48, 55), *range(56, 63)]} | {f"{r}{c}" for r in "ef" for c in range(33, 38)}

COLORI = {"rosso": "#d62828", "nero": "#1c1c1c", "arancione": "#f77f00", "blu": "#1864ab", "viola": "#7b2cbf", "grigio": "#7d8791",
          "bianco": "#c9c2ae", "verde": "#2a9d4b", "giallo": "#e0b000", "marrone": "#7f4f24"}
# (blocco, rete, colore, da, a). «J2.n» è il piedino della CoreBoard.
FILI = [
    (1, "5V", "rosso", "J2.39", "G+46"), (1, "5V", "rosso", "J2.40", "G+48"),
    (1, "GND", "nero", "J2.37", "G-46"), (1, "GND", "nero", "J2.38", "G-48"),
    (1, "GND", "nero", "J2.33", "G-25"), (1, "GND", "nero", "J2.34", "G-27"),
    (1, "3V3", "arancione", "J2.35", "a38"), (1, "3V3", "arancione", "J2.36", "b38"), (1, "3V3", "arancione", "d38", "S+39"),
    (1, "GND", "nero", "S-24", "G-24"), (1, "GND", "nero", "S-46", "G-45"),
    (2, "CLK_ESP", "blu", "J2.13", "f23"),
    (2, "3V3", "arancione", "S+17", "j17"), (2, "GND", "nero", "S-18", "j18"),
    (2, "MIC_A", "viola", "J2.18", "i20"),
    (3, "3V3", "arancione", "S+12", "j12"), (3, "GND", "nero", "S-13", "j13"),
    (3, "3V3", "arancione", "S+7", "j7"), (3, "GND", "nero", "S-9", "j8"),
    (3, "3V3", "arancione", "S+3", "j2"), (3, "GND", "nero", "S-4", "j3"),
    (3, "CLK_MIC", "blu", "g19", "g14"), (3, "CLK_MIC", "blu", "h14", "h9"), (3, "CLK_MIC", "blu", "g9", "g4"),
    (3, "MIC_A", "viola", "h20", "h15"), (3, "MIC_B", "grigio", "h10", "h5"), (3, "MIC_B", "grigio", "J2.20", "i10"),
    (4, "BCLK_ESP", "verde", "J2.14", "a45"), (4, "WS", "giallo", "J2.16", "a48"), (4, "AMP_DIN", "marrone", "J2.22", "a50"),
    (4, "5V", "rosso", "G+49", "a51"), (4, "5V", "rosso", "G+51", "a52"), (4, "GND", "nero", "G-53", "a53"), (4, "5V", "rosso", "G+54", "a54"),
    (5, "WS", "giallo", "d48", "d56"), (5, "BCLK", "verde", "c49", "c57"), (5, "AMP_DIN", "marrone", "b50", "b58"),
    (5, "5V", "rosso", "G+59", "a59"), (5, "GND", "nero", "G-61", "a61"), (5, "5V", "rosso", "G+61", "a62"),
    (5, "3V3", "arancione", "S+61", "e63"),
    (5, "TASTO", "bianco", "J2.10", "a34"), (5, "GND", "nero", "S-36", "j36"),
    (5, "LUCE_ESP", "giallo", "J2.12", "a43"), (5, "GND", "nero", "G-41", "a41"),
]
BLOCCO_PEZZO = {1: ("C1", "C2"), 2: ("J1", "R1"), 3: ("J2", "J3", "J4"), 4: ("U2", "R2"), 5: ("U3", "R7", "SW", "L", "R6", "D1")}
VALORI = DATI["circuito"]["valori"] | {"C1": "470 µF", "C2": "470 µF"}


def spezza(f):
    if f[0] in "SG":
        return f[:2], int(f[2:])
    return f[0], int(f[1:])


def striscia(f):
    if f.startswith("J2."):
        return f
    r, c = spezza(f)
    if len(r) == 2:
        assert 3 <= c <= 61 and (c - 3) % 6 != 5, f"sulla linea di alimentazione il foro {f} non c'è"
        return r
    assert 1 <= c <= COLONNE, f
    return ("giu" if r in "abcde" else "su") + str(c)


def controlla(fino=5):
    """Le reti sulla breadboard devono essere quelle di componenti.json, fino al blocco indicato."""
    montati = {p for b in range(1, fino + 1) for p in BLOCCO_PEZZO[b]}
    pezzi = {k: v for k, v in PEZZI.items() if k.split(".")[0] in montati}
    fili = [f for f in FILI if f[0] <= fino]
    usati = [*pezzi.values(), *(x for f in fili for x in f[3:])]
    doppi = {x for x in usati if usati.count(x) > 1}
    assert not doppi, f"fori usati due volte: {doppi}"
    assert not COPERTI & {x for f in FILI for x in f[3:]}, "filo in un foro coperto"
    padre = {}

    def capo(x):
        while padre.setdefault(x, x) != x:
            x = padre[x]
        return x
    for _, _, _, a, b in fili:
        padre[capo(striscia(a))] = capo(striscia(b))
    attese = {}
    for rete, piedini in DATI["circuito"]["reti"].items():
        attese |= {p.replace("H1.", "J2."): rete for p in piedini}
    trovate = {}
    for p, f in pezzi.items():
        trovate.setdefault(capo(striscia(f)), {})[p] = attese[ALIAS.get(p, p)]
    for _, rete, _, a, b in fili:
        for x in (a, b):
            if x.startswith("J2."):
                trovate.setdefault(capo(x), {})[x] = attese[x]
        trovate.setdefault(capo(striscia(a)), {})[f"filo {a}-{b}"] = rete
    for gruppo in trovate.values():
        assert len(set(gruppo.values())) == 1, f"corto tra reti: {gruppo}"
    nomi = [next(iter(g.values())) for g in trovate.values()]
    if fino == 5:
        assert sorted(nomi) == sorted(DATI["circuito"]["reti"]), f"reti spezzate o mancanti: {set(n for n in nomi if nomi.count(n) > 1)}"
        presi = {ALIAS.get(p, p) for g in trovate.values() for p in g if not p.startswith("filo")}
        assert presi == set(attese), f"piedini mancanti: {set(attese) ^ presi}"
    return len(nomi)


# ---------------------------------------------------------------- disegno
class Svg:
    def __init__(self, w, h):
        self.w, self.h, self.o = w, h, []

    def add(self, s):
        self.o.append(s)

    def rett(self, x, y, w, h, **k):
        self.add(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" {self.a(k)}/>')

    def cerchio(self, x, y, r, **k):
        self.add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" {self.a(k)}/>')

    def via(self, d, colore, sp, **k):
        self.add(f'<path d="{d}" fill="none" stroke="{colore}" stroke-width="{sp}" stroke-linecap="round" stroke-linejoin="round" {self.a(k)}/>')

    def testo(self, x, y, t, sz=3, colore="#1c2733", anc="start", peso="normal", alone=False, gira=0):
        g = f' transform="rotate({gira} {x:.2f} {y:.2f})"' if gira else ""
        base = f'<text x="{x:.2f}" y="{y:.2f}" font-size="{sz}" text-anchor="{anc}" font-weight="{peso}"{g}'
        if alone:
            self.add(f'{base} fill="#fff" stroke="#fff" stroke-width="{sz * .4:.2f}" stroke-linejoin="round">{html.escape(t)}</text>')
        self.add(f'{base} fill="{colore}">{html.escape(t)}</text>')

    @staticmethod
    def a(k):
        return " ".join(f'{n.replace("_", "-")}="{v}"' for n, v in k.items())

    def salva(self, nome):
        (QUI / "disegni").mkdir(exist_ok=True)
        (QUI / "disegni" / nome).write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}mm" height="{self.h}mm" viewBox="0 0 {self.w} {self.h}" '
            f'font-family="DejaVu Sans, Arial, sans-serif"><rect width="100%" height="100%" fill="#fff"/>\n' + "\n".join(self.o) + "\n</svg>\n", encoding="utf-8")


S = 1.62                      # ingrandimento rispetto al vero
OX, OY = 14.0, 24.0           # angolo in alto a sinistra della breadboard
CX, CY = OX + 38 * S, OY + (ALTA + 22) * S   # angolo in alto a sinistra della CoreBoard


def reale(f):
    """Posizione vera in mm sul tavolo, origine all'angolo della breadboard."""
    if f.startswith("J2."):
        n = int(f[3:])
        return 38 + 8.37 + (n - 1) // 2 * P, ALTA + 22 + (4.25 if n % 2 else 1.7)
    r, c = spezza(f)
    return (LUNGA - 62 * P) / 2 + (c - 1) * P, ALTA / 2 + RIGHE[r]


def pt(f):
    x, y = reale(f)
    return OX + x * S, OY + y * S


def lunghezza(a, b):
    """Lunghezza da usare: cavetti in commercio per la CoreBoard, filo tagliato a misura sulla breadboard."""
    (x1, y1), (x2, y2) = reale(a), reale(b)
    d = math.hypot(x2 - x1, y2 - y1)
    if a.startswith("J2."):
        return next(m for m in (100, 200) if d + 20 <= m)
    return 5 * math.ceil((d + 6) / 5)


def disegna(nome, titolo, blocco):
    """blocco 0 = tutto; altrimenti il blocco nuovo a colori e i precedenti in grigio."""
    g = Svg(297, 205)
    fino = blocco or 5
    visti = lambda b: b <= fino
    g.testo(12, 11, titolo, 6, peso="bold")
    g.testo(12, 17.5, "Vista da sopra, ingrandita 1,6 volte. I numeri nei tondi sono quelli della tabella dei fili." +
            ("" if not blocco else " In grigio ciò che è già montato."), 3.4, "#445")
    g.rett(OX, OY, LUNGA * S, ALTA * S, rx=2, fill="#fbfaf5", stroke="#8c8a80", stroke_width=.6)
    g.rett(OX, OY + (ALTA / 2 - 1.6) * S, LUNGA * S, 3.2 * S, fill="#e9e6da")
    for r, col, segno in (("S+", "#d62828", "+"), ("S-", "#1864ab", "−"), ("G+", "#d62828", "+"), ("G-", "#1864ab", "−")):
        y = OY + (ALTA / 2 + RIGHE[r] + (1.27 if r[1] == "+" else -1.27) * (1 if r[0] == "S" else -1)) * S
        g.via(f"M{pt(r + '3')[0]:.1f},{y:.1f} H{pt(r + '61')[0]:.1f}", col, .35)
        for c in (3, 61):
            g.testo(pt(f"{r}{c}")[0] + (-5 if c == 3 else 5), pt(f"{r}{c}")[1] + 1.4, segno, 4, col, "middle", "bold")
        for c in range(3, 62):
            if (c - 3) % 6 != 5:
                g.cerchio(*pt(f"{r}{c}"), .62, fill="#8f9399")
    for c in range(1, COLONNE + 1):
        for r in "abcdefghij":
            g.cerchio(*pt(f"{r}{c}"), .62, fill="#8f9399")
        if c % 5 == 0 or c == 1:
            for r, dy in (("j", -2.6), ("a", 4.4)):
                g.testo(pt(f"{r}{c}")[0], pt(f"{r}{c}")[1] + dy, str(c), 2.7, "#445", "middle")
    for r in "abcdefghij":
        for c, dx in ((1, -3.4), (63, 3.4)):
            g.testo(pt(f"{r}{c}")[0] + dx, pt(f"{r}{c}")[1] + 1, r, 2.7, "#445", "middle")
    # CoreBoard
    g.rett(CX, CY, 65 * S, 34 * S, fill="#dfe5ef", stroke="#33415c", stroke_width=.6)
    g.rett(CX - 6 * S, CY + 23.8 * S, 30 * S, 10.2 * S, fill="#f3f5f8", stroke="#33415c", stroke_width=.4)
    g.testo(CX + 9 * S, CY + 30 * S, "ESP32-S31", 4, anc="middle", peso="bold")
    g.rett(CX + 49.3 * S, CY + 18.5 * S, 19 * S, 15.5 * S, fill="#c3c9d3", stroke="#4a5568", stroke_width=.4)
    g.testo(CX + 58.5 * S, CY + 27 * S, "RETE", 3.2, anc="middle", peso="bold")
    g.testo(CX + 36 * S, CY + 31 * S, "USB-C da questa parte ↓", 3, "#1b6b33", "middle", "bold")
    g.testo(CX + 33 * S, CY + 12 * S, "J2", 4.5, anc="middle", peso="bold")
    usati = {x for b, _, _, a, z in FILI if visti(b) for x in (a, z)}
    for n in range(1, 41):
        x, y = pt(f"J2.{n}")
        g.cerchio(x, y, 1.05, fill="#c9a227" if f"J2.{n}" in usati else "#fff", stroke="#33415c", stroke_width=.3)

    # pezzi
    def tinta(ref, col):
        b = next(b for b, v in BLOCCO_PEZZO.items() if ref in v)
        return None if not visti(b) else (col if not blocco or b == blocco else "#c6cace")

    for ref, testo in (("U2", "U2 · cassa SINISTRA"), ("U3", "U3 · cassa DESTRA")):
        col = tinta(ref, "#5b8def")
        if col:
            x, y = pt(PEZZI[ref + ".LRC"])
            g.rett(x - 1.28 * S, y - 17.2 * S, 17.8 * S, 19.4 * S, rx=1, fill=col, fill_opacity=.9, stroke="#0353a4", stroke_width=.4)
            g.testo(x + 7.6 * S, y - 11.2 * S, testo.split(" · ")[0], 4.4, anc="middle", peso="bold")
            g.testo(x + 7.6 * S, y - 9 * S, testo.split(" · ")[1], 2.7, anc="middle", peso="bold")
            for dx, segno in ((5.9, "−"), (9.4, "+")):
                g.cerchio(x + dx * S, y - 14.8 * S, 2.4, fill="#fff", stroke="#0353a4", stroke_width=.4)
                g.testo(x + dx * S, y - 14.8 * S + 1.4, segno, 4, anc="middle", peso="bold")
            for n in AMP:
                px, py = pt(PEZZI[f"{ref}.{n}"])
                g.testo(px + 1, py - 2.2, n, 2.5, "#111", gira=-90, peso="bold")
    col = tinta("SW", "#ffffff")
    if col:
        x, y = pt("d35")
        g.rett(x - 6 * S, OY + (ALTA / 2 - 6) * S, 12 * S, 12 * S, rx=1, fill=col, stroke="#333", stroke_width=.5)
        g.testo(x, OY + ALTA / 2 * S + 1.2, "TASTO", 3.3, anc="middle", peso="bold")
    for ref in ("R1", "R2", "R6", "R7", "D1", "C1", "C2"):
        col = tinta(ref, {"R": "#e9cfa0", "D": "#3b4048", "C": "#7fa7d8"}[ref[0]])
        if not col:
            continue
        capi = [pt(v) for k, v in PEZZI.items() if k.startswith(ref + ".")]
        (x1, y1), (x2, y2) = capi
        if ref[0] == "C":
            g.cerchio(x1, (y1 + y2) / 2 + 9.5, 4.1 * S, fill=col, stroke="#224", stroke_width=.4)
            g.via(f"M{x1},{y1} V{(y1 + y2) / 2 + 5}", "#666", .5)
            g.testo(x1, (y1 + y2) / 2 + 9.3, ref, 3.3, anc="middle", peso="bold")
            g.testo(x1, (y1 + y2) / 2 + 13, "470 µF", 2.3, anc="middle")
            g.testo(x1 - 2.6, y1 + 1, "+", 3.4, "#d62828", "middle", "bold", True)
            continue
        g.via(f"M{x1:.2f},{y1:.2f} L{x2:.2f},{y2:.2f}", "#777", .6)
        mx, my, ang = (x1 + x2) / 2, (y1 + y2) / 2, math.degrees(math.atan2(y2 - y1, x2 - x1))
        lungo = min(6.3 * S, math.hypot(x2 - x1, y2 - y1) - 3)
        g.add(f'<g transform="rotate({ang:.1f} {mx:.2f} {my:.2f})"><rect x="{mx - lungo / 2:.2f}" y="{my - 1.9:.2f}" width="{lungo:.2f}" height="3.8" rx="1" fill="{col}" stroke="#5b4521" stroke-width=".3"/>'
              + (f'<rect x="{mx + lungo / 2 - 1.6:.2f}" y="{my - 1.9:.2f}" width="1" height="3.8" fill="#fff"/>' if ref == "D1" else "") + "</g>")
        vert = abs(ang) > 45
        g.testo(mx + (1 if vert else 0), my + (0 if vert else 1), ref, 2.6, "#fff" if ref == "D1" and col == "#3b4048" else "#111", "middle", "bold", gira=-90 if vert else 0)
    for ref, t in (("J1", "M1"), ("J2", "M2"), ("J3", "M3"), ("J4", "M4"), ("L", "LUCE")):
        col = tinta(ref, "#ffe8a3")
        if not col:
            continue
        capi = [(k, pt(v)) for k, v in PEZZI.items() if k.startswith(ref + ".")]
        x0, x1, y = capi[0][1][0], capi[-1][1][0], capi[0][1][1]
        g.rett(x0 - 2, y - 2, x1 - x0 + 4, 4, rx=.8, fill=col, stroke="#555", stroke_width=.4)
        for i, (k, (x, _)) in enumerate(capi):
            if ref == "L":
                g.testo(x, y - 3, k.split(".")[1], 2.2, "#111", "middle", "bold", True)
            else:
                g.testo(x, y + .9, k.split(".")[1], 2.5, "#111", "middle", "bold")
        g.testo((x0 + x1) / 2, y + (5.4 if ref != "L" else -6), t, 2.9, "#111", "middle", "bold", True)
    # fili
    ordine = sorted(enumerate(FILI, 1), key=lambda t: (t[1][0] == blocco, not t[1][3].startswith("J2.")))
    tondi = []
    for n, (b, rete, colore, a, z) in ordine:
        if not visti(b):
            continue
        vivo = not blocco or b == blocco
        (x1, y1), (x2, y2) = pt(a), pt(z)
        if a.startswith("J2."):
            pari = int(a[3:]) % 2 == 0
            k = (int(a[3:]) - 1) // 2
            ym = CY - 6 - (k % 7) * 2.6
            d = f"M{x1:.2f},{y1:.2f} C{x1:.2f},{ym - 10:.2f} {x2:.2f},{ym + 4:.2f} {x2:.2f},{y2:.2f}"
            tondi.append((n, x1 * .72 + x2 * .28, None, vivo, colore, (x1, y1, ym, x2, y2)))
        else:
            dx, dy = x2 - x1, y2 - y1
            lung = math.hypot(dx, dy)
            f = 0 if lung < 16 or abs(dx) < 4 and lung < 30 else min(5, lung * .07)
            mx, my = (x1 + x2) / 2 - dy / lung * f, (y1 + y2) / 2 + dx / lung * f * (-1 if a[0] in "ghij" else 1)
            d = f"M{x1:.2f},{y1:.2f} Q{mx:.2f},{my:.2f} {x2:.2f},{y2:.2f}"
            tondi.append((n, .25 * x1 + .5 * mx + .25 * x2, .25 * y1 + .5 * my + .25 * y2, vivo, colore, None))
        g.via(d, "#fff", 2.3, opacity=.85)
        g.via(d, COLORI[colore] if vivo else "#c2c6ca", 1.25)
        for x, y in ((x1, y1), (x2, y2)):
            g.cerchio(x, y, .95, fill=COLORI[colore] if vivo else "#b0b5ba", stroke="#fff", stroke_width=.25)
    for n in range(1, 41):
        if n in (1, 2, 39, 40) or f"J2.{n}" in usati:
            x, y = pt(f"J2.{n}")
            g.testo(x, y + (4.2 if n % 2 else -2), str(n), 2.4, "#111", "middle", "bold", True)
    for n, x, y, vivo, colore, curva in tondi:
        if not vivo:
            continue
        if curva:
            x1, y1, ym, x2, y2 = curva
            t = .3 + .11 * (n % 4)
            u = 1 - t
            x = u ** 3 * x1 + 3 * u * u * t * x1 + 3 * u * t * t * x2 + t ** 3 * x2
            y = u ** 3 * y1 + 3 * u * u * t * (ym - 10) + 3 * u * t * t * (ym + 4) + t ** 3 * y2
        g.cerchio(x, y, 1.75, fill="#fff", stroke=COLORI[colore], stroke_width=.5)
        g.testo(x, y + .85, str(n), 2.3, "#111", "middle", "bold")
    g.salva(nome)


def tabella(blocco):
    r = ["| N. | Da | A | Colore | Lunghezza | Rete |", "|---|---|---|---|---|---|"]
    for n, (b, rete, col, a, z) in enumerate(FILI, 1):
        if b == blocco:
            r.append(f"| {n} | {a} | {z} | {col} | {lunghezza(a, z) / 10:g} cm | {rete} |".replace(".5 cm", ",5 cm"))
    return "\n".join(r)


def dima():
    """Dima 1:1 su A4 con i quattro microfoni alla distanza della scatola vera."""
    g = Svg(210, 297)
    cx, cy = 105, 112
    pos = DATI["microfono"]["posizioni"]
    g.testo(105, 16, "H-Buddy · Dima dei microfoni, scala 1:1", 7, anc="middle", peso="bold")
    g.testo(105, 23, "Stampa al 100%, senza «adatta alla pagina». Incolla su cartoncino rigido e ritaglia il cerchio.", 3.6, anc="middle")
    g.cerchio(cx, cy, 49, fill="none", stroke="#222", stroke_width=.4)
    g.cerchio(cx, cy, pos["raggio"], fill="none", stroke="#9aa5b1", stroke_width=.25, stroke_dasharray="2 1.5")
    g.cerchio(cx, cy, 12, fill="none", stroke="#9aa5b1", stroke_width=.3)
    g.testo(cx, cy + 1, "tasto", 3.2, "#667", "middle")
    fx, fy = DATI["microfono"]["foro_del_suono"]
    for m in ("M1", "M2", "M3", "M4"):
        p = pos[m]
        x, y = cx + p["x"], cy - p["y"]
        ang = math.degrees(math.atan2(-p["y"], p["x"]))
        g.add(f'<g transform="translate({x:.2f} {y:.2f}) rotate({ang:.1f})"><rect x="{-fx}" y="{fy - 4.5}" width="25" height="4.5" fill="#ffe8a3" stroke="#8a6d1b" stroke-width=".25"/></g>')
        g.cerchio(x, y, 1, fill="#fff", stroke="#d62828", stroke_width=.4)
        lx, ly = cx + p["x"] * 1.24, cy - p["y"] * 1.24
        g.testo(lx, ly + 1, m, 4.2, anc="middle", peso="bold")
        g.testo(lx, ly + 4.6, p["dove"], 2.6, "#445", "middle")
    g.testo(105, 170, "DAVANTI, verso chi parla", 4.5, "#1b6b33", "middle", "bold")
    g.via("M105,172.5 V180 M102.5,177 L105,180 L107.5,177", "#1b6b33", .7)
    for i, t in enumerate(("Cerchietto rosso = foro del suono: bucalo con una punta da 2 mm.",
                           "Striscia gialla = strisciolina, sotto il cartoncino, con il lato SENZA chip contro il foro.",
                           f"Vicini a {pos['passo']:g} mm, opposti a {pos['passo_opposti']:g} mm".replace(".", ",") + ": sono le distanze della scatola vera.",
                           "Fissala con nastro di carta ai bordi. Niente nastro o colla sul foro.")):
        g.testo(24, 192 + i * 6, t, 3.6)
    g.testo(24, 226, "Dove mettere le casse per la prova dell'eco (di lato, non in scala)", 4.4, peso="bold")
    bx, by = 60, 275
    g.via(f"M24,{by} H186", "#333", .6)
    g.rett(bx, by - 30, 26, 30, fill="#eee6d4", stroke="#7a6a45", stroke_width=.4)
    g.testo(bx + 13, by - 13, "scatola", 3.2, anc="middle")
    g.testo(bx + 13, by - 9, "alta 9 cm", 3.2, anc="middle")
    g.rett(bx - 5, by - 32, 36, 2, fill="#ffe8a3", stroke="#8a6d1b", stroke_width=.3)
    g.testo(bx + 13, by - 34.5, "dima", 3.2, anc="middle", peso="bold")
    g.rett(bx + 32, by - 21, 7, 13, fill="#c6cace", stroke="#333", stroke_width=.4)
    g.testo(bx + 44, by - 17, "cassa: centro a 4,5 cm dal tavolo, a 6 cm dal centro della dima,", 3.2)
    g.testo(bx + 44, by - 12.5, "una a destra e una a sinistra del davanti, girate in fuori di 45°", 3.2)
    g.via("M24,284 H74 M24,282 V286 M74,282 V286", "#111", .4)
    g.testo(77, 285.2, "questa riga deve misurare 50 mm", 3.4)
    g.salva("dima-microfoni.svg")


def in_html(md):
    """Il poco Markdown che usa il README."""
    def riga(t):
        t = html.escape(t, quote=False)
        t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
        t = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", t)
        return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda m: f'<a href="{m[2]}">{m[1]}</a>' if m[2].startswith("http") else m[1], t)
    fuori, disegni = [], []      # i disegni occupano una pagina intera e vanno in fondo alla loro sezione
    for blocco in re.split(r"\n\s*\n", re.sub(r"<!--.*?-->", "", md)):
        righe = blocco.strip().split("\n")
        if not righe[0]:
            continue
        if m := re.match(r"!\[(.*)\]\((.*)\)", righe[0]):
            classe = "dima" if "dima" in m[2] else "disegno"
            disegni.append(f'<div class="{classe}">{(QUI / m[2]).read_text(encoding="utf-8")}</div>')
        elif m := re.match(r"(#+) (.*)", righe[0]):
            fuori += disegni
            disegni.clear()
            fuori.append(f"<h{len(m[1])}>{riga(m[2])}</h{len(m[1])}>")
        elif righe[0].startswith("|"):
            celle = [[riga(c.strip()) for c in x.strip("|").split("|")] for x in righe if not x.startswith("|---")]
            corpo = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in x) + "</tr>" for x in celle[1:])
            fuori.append("<table><thead><tr>" + "".join(f"<th>{c}</th>" for c in celle[0]) + f"</tr></thead><tbody>{corpo}</tbody></table>")
        elif m := re.match(r"(-|\d+\.) ", righe[0]):
            voci = re.split(r"\n(?=(?:-|\d+\.) )", blocco.strip())
            tipo = "ul" if m[1] == "-" else "ol"
            fuori.append(f"<{tipo}>" + "".join("<li>" + riga(" ".join(re.sub(r"^(-|\d+\.) ", "", v).split())) + "</li>" for v in voci) + f"</{tipo}>")
        else:
            fuori.append(f"<p>{riga(' '.join(righe))}</p>")
    return "\n".join(fuori + disegni)


STILE = """@page{size:A4;margin:16mm 16mm 15mm} @page largo{size:A4 landscape;margin:0} @page intera{size:A4;margin:0}
body{font:10.2pt/1.42 'DejaVu Sans',Arial,sans-serif;color:#1c2733;margin:0} h1{font-size:21pt;margin:0 0 6pt} h2{font-size:14.5pt;margin:15pt 0 5pt;break-after:avoid}
h3{font-size:11.5pt;margin:11pt 0 4pt;break-after:avoid} p{margin:0 0 6pt} table{border-collapse:collapse;width:100%;margin:4pt 0 8pt;font-size:9.2pt} td,th{border:.6pt solid #b9c2cc;padding:3pt 5pt;text-align:left;vertical-align:top}
th{background:#e9eef5} tr{break-inside:avoid} li{margin-bottom:2.5pt} ul,ol{margin:0 0 7pt;padding-left:16pt} code{font-family:'DejaVu Sans Mono',monospace;font-size:90%;background:#eef1f5;padding:0 2pt}
a{color:#0353a4;text-decoration:none} h3{break-before:page} .disegno{page:largo;break-before:page} .dima{page:intera;break-before:page} svg{display:block}"""


def pdf():
    chrome = next(filter(None, map(shutil.which, ("google-chrome", "chromium", "chromium-browser"))))
    with tempfile.TemporaryDirectory() as d:
        pagina = pathlib.Path(d) / "p.html"
        pagina.write_text(f'<!doctype html><html lang="it"><meta charset="utf-8"><title>H-Buddy: prototipo su breadboard</title><style>{STILE}</style><body>'
                          + in_html((QUI / "README.md").read_text(encoding="utf-8")) + "</body></html>", encoding="utf-8")
        subprocess.run([chrome, "--headless", "--disable-gpu", f"--user-data-dir={d}/c", "--no-pdf-header-footer", f"--print-to-pdf={QUI / 'h-buddy-breadboard.pdf'}", pagina.as_uri()],
                       check=True, stderr=subprocess.DEVNULL, timeout=60)


if __name__ == "__main__":
    for b in range(1, 6):
        controlla(b)
    disegna("breadboard.svg", "H-Buddy · Prototipo completo", 0)
    for b, t in enumerate(("Blocco 1 · Alimentazione", "Blocco 2 · Un microfono", "Blocco 3 · Quattro microfoni", "Blocco 4 · Un amplificatore", "Blocco 5 · Tutto"), 1):
        disegna(f"blocco-{b}.svg", f"H-Buddy · {t}", b)
    dima()
    leggimi = QUI / "README.md"
    testo = leggimi.read_text(encoding="utf-8")
    for b in range(1, 6):
        inizio, fine = f"<!-- fili {b}: scritti da genera.py -->", f"<!-- fine fili {b} -->"
        testo = testo[:testo.index(inizio) + len(inizio)] + "\n\n" + tabella(b) + "\n\n" + testo[testo.index(fine):]
    leggimi.write_text(testo, encoding="utf-8")
    pdf()
    print(f"{controlla()} reti uguali a componenti.json, {len(FILI)} fili, {len(PEZZI)} piedini")
