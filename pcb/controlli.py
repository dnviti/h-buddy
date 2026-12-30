#!/usr/bin/env python3
"""Controlli indipendenti dai programmi che disegnano le schede.

Leggono i file FINITI (.kicad_pcb, CSV, Gerber, foratura) e li confrontano con le schede tecniche salvate in controlli/fonti,
con ../prototipo/componenti.json e con ../firmware/schede/s31/circuito.h. Una riga per controllo; al primo errore l'uscita è 1.
"""
import csv
import glob
import json
import math
import os
import re
import sys

import pcbnew
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

QUI = os.path.dirname(os.path.abspath(__file__))
FONTI = os.path.join(QUI, "controlli", "fonti")
ESITI = []


def ok(nome, vero, dettaglio=""):
    ESITI.append((bool(vero), nome, dettaglio))
    print(f"  {'ok ' if vero else 'NO '} {nome}{': ' + dettaglio if dettaglio else ''}")


def avviso(nome, dettaglio):
    ESITI.append((None, nome, dettaglio))
    print(f"  ATTENZIONE {nome}: {dettaglio}")


def saltato(nome, dettaglio):
    ESITI.append(("saltato", nome, dettaglio))
    print(f"  --  {nome}: {dettaglio}")


def mm(v):
    return pcbnew.ToMM(v)


class Lettura:
    """Una scheda riletta dal file: reti, piazzole, piste."""

    def __init__(self, nome, ox, oy):
        self.nome, self.ox, self.oy = nome, ox, oy
        self.b = pcbnew.LoadBoard(os.path.join(QUI, nome, f"{nome}.kicad_pcb"))
        self.pad, self.reti = {}, {}
        for f in self.b.GetFootprints():
            for p in f.Pads():
                if p.GetNumber():
                    n = p.GetNetname().lstrip("/")
                    self.pad.setdefault((f.GetReference(), p.GetNumber()), []).append((self.xy(p.GetPosition()), n, p))
                    self.reti.setdefault(n, set()).add((f.GetReference(), p.GetNumber()))

    def xy(self, v):
        return round(mm(v.x) - self.ox, 4), round(self.oy - mm(v.y), 4)

    def rete(self, ref, n):
        return self.pad[(ref, str(n))][0][1]

    def val(self, ref):
        return self.b.FindFootprintByReference(ref).GetValue()

    def oltre(self, ref, n):
        """Rete dall'altra parte di un pezzo a due piedini."""
        return self.rete(ref, "2" if str(n) == "1" else "1")

    def due_poli(self, rete, sigla="R"):
        return [(r, n) for r, n in self.reti[rete] if r.startswith(sigla) and r[len(sigla):].isdigit()]


def nomi(s):
    return [r for r, _ in s]


def modulo(P):
    print("\nModulo ESP32-S31-WROOM-1")
    d = json.load(open(os.path.join(FONTI, "modulo_wroom1_piedini.json"), encoding="utf-8"))
    pin = {n: v[0] for n, v in d["piedini"].items()}
    due = d["seconda_lettura_tabella_3_2_WROOM_1U"]
    ok("tabella 3-1 completa e uguale alla tabella 3-2", len(pin) == 61 and all(pin[k] == v for k, v in due.items()), f"61 piedini, {len(due)} riletti")
    # disegno 11-1 della scheda tecnica (coordinate prese dai tracciati del PDF) contro le piazzole vere, con il modulo dritto
    rif = json.load(open(os.path.join(FONTI, "modulo_wroom1_land_pattern.json")))
    f = P.b.FindFootprintByReference("U1")
    c, a = f.GetPosition(), math.radians(f.GetOrientationDegrees())
    mie = []
    for p in f.Pads():
        q = p.GetPosition()
        x, y = mm(q.x - c.x), mm(q.y - c.y)
        w, h = mm(p.GetSize().x), mm(p.GetSize().y)
        mie.append((x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a) + 12.75, w, h, p.GetNumber()))
    err = max(min(math.dist(r[:2], m[:2]) + abs(r[2] - m[2]) + abs(r[3] - m[3]) for m in mie) for r in rif)
    ok("69 piazzole come nel disegno 11-1", len(mie) == len(rif) == 69 and err < .02, f"scarto massimo {err:.3f} mm")
    # numerazione: 1 in alto a sinistra, 14 in basso a sinistra, 15-26 in basso, 27-40 a destra dal basso, 42 e 49 sopra la pancia
    dove = {m[4]: m[:2] for m in mie}
    giro = dove["1"] == min(mie, key=lambda m: (round(m[0]), m[1]))[:2] and dove["14"][1] > dove["1"][1] and dove["15"][0] < 0 < dove["26"][0] and dove["27"][1] > dove["40"][1] \
        and dove["27"][0] > 8 and dove["49"][0] < dove["42"][0] and dove["50"][1] < dove["55"][1] and dove["56"][1] > dove["61"][1]
    ok("verso della numerazione (figura 3-1)", giro)
    # GPIO attesi, scritti qui a mano e non presi dal generatore
    comp = json.load(open(os.path.join(QUI, "..", "prototipo", "componenti.json"), encoding="utf-8"))["circuito"]["gpio"]
    fw = open(os.path.join(QUI, "..", "firmware", "schede", "s31", "circuito.h"), encoding="utf-8").read()
    fw = {k: int(v) for k, v in re.findall(r"constexpr int (\w+) = (\d+);", fw)}
    att = {"PDM_CLK": (47, "PDM_CLK"), "MIC_A": (44, "MIC_SD_A"), "MIC_B": (42, "MIC_SD_B"), "BCLK": (48, "AUDIO_BCLK"), "WS": (46, "AUDIO_WS"),
           "AMP_DIN": (38, "AMP_DIN"), "TASTO": (3, "TASTO"), "LUCE": (1, "LUCE")}
    ok("GPIO uguali a componenti.json e al firmware", all(comp[k] == g == fw[n] for k, (g, n) in att.items()), ", ".join(f"{k} {g}" for k, (g, _) in att.items()))
    num = {v: k for k, v in pin.items()}
    serie = {"PDM_CLK": "PDM_CLK", "BCLK": "BCLK", "WS": "WS", "AMP_DIN": "AMP_DIN", "TASTO": "TASTO", "LUCE": "LUCE"}
    for k, (g, _) in att.items():
        r = P.rete("U1", num[f"IO{g}"])
        if k in serie:
            ok(f"GPIO{g} (piedino {num[f'IO{g}']}) → {k}", any(P.oltre(*x) == serie[k] for x in P.due_poli(r)), f"rete {r}, poi una resistenza in serie")
        else:
            ok(f"GPIO{g} (piedino {num[f'IO{g}']}) → {k}", r == k and ("J2", {"MIC_A": "6", "MIC_B": "8"}[k]) in P.reti[r], "diretto dal cavo piatto")
    ok("GPIO45, riserva di BCLK, sulla stessa rete di GPIO48", P.rete("U1", num["IO45"]) == P.rete("U1", num["IO48"]))
    ok("USB Serial/JTAG: GPIO33 = D-, GPIO34 = D+", all(any(P.oltre(*x) == n for x in P.due_poli(P.rete("U1", num[g]))) for g, n in (("IO33", "USB_DM_C"), ("IO34", "USB_DP_C"))))
    usb = {n: P.rete("J1", n) for n in ("A6", "B6", "A7", "B7")}
    ok("presa USB: A6/B6 = D+, A7/B7 = D-, diodi in mezzo", usb["A6"] == usb["B6"] == P.rete("U2", 1) == P.rete("U2", 6) == "USB_DP_C" and usb["A7"] == usb["B7"] == P.rete("U2", 3) == P.rete("U2", 4) == "USB_DM_C")
    ok("piedini 3V3, EN, massa", P.rete("U1", num["3V3"]) == "+3V3" and P.rete("U1", num["EN"]) == "EN" and all(P.rete("U1", n) == "GND" for n in pin if pin[n] == "GND"))
    usati = {n for n in pin if not P.rete("U1", n).startswith("unconnected")}
    ok("nessun altro piedino collegato", usati == {num[f"IO{g}"] for g in (47, 44, 42, 48, 45, 46, 38, 3, 1, 33, 34, 60, 61, 37)} | {num[x] for x in ("3V3", "EN", "TX0", "RX0")} | {n for n in pin if pin[n] == "GND"}, f"{len(usati)} usati, {61 - len(usati)} liberi")

    print("\nAvvio")
    for g, perche in ((61, "alto = parte dalla flash; tasto BOOT a massa"), (60, "alto: con 61 basso entra in scaricamento"), (37, "alto = JTAG via USB")):
        r = P.rete("U1", num[f"IO{g}"])
        su = [x for x in P.due_poli(r) if P.oltre(*x) == "+3V3"]
        ok(f"GPIO{g} tirato su", len(su) == 1 and P.val(su[0][0]) == "10k" and not P.due_poli(r, "C"), f"{su[0][0]} 10k, nessun condensatore; {perche}")
    ok("GPIO36 libero", P.rete("U1", num["IO36"]).startswith("unconnected"), "tirato su dentro il modulo (nota 2 della tabella)")
    ok("BOOT e RESET", P.rete("SW2", 1) == P.rete("U1", num["IO61"]) and P.rete("SW1", 1) == "EN" and P.rete("SW1", 2) == P.rete("SW2", 2) == "GND")
    r6 = [x for x in P.due_poli("EN") if P.oltre(*x) == "+3V3"][0][0]
    c10 = [x for x in P.due_poli("EN", "C") if P.oltre(*x) == "GND"][0][0]
    ok("ritardo di EN come da Espressif", P.val(r6) == "10k" and P.val(c10).startswith("1uF"), "10k × 1 µF = 10 ms")
    ok("UART di servizio incrociabile", P.rete("U1", num["RX0"]) == P.rete("J6", 3) and any(P.oltre(*x) == P.rete("J6", 2) for x in P.due_poli(P.rete("U1", num["TX0"]))), "J6: 1 GND, 2 TX, 3 RX, 4 EN, 5 BOOT, 6 3V3")


def audio(P, C):
    print("\nMicrofoni e casse")
    fw = open(os.path.join(QUI, "..", "firmware", "schede", "s31", "circuito.h"), encoding="utf-8").read()
    pos = [(float(a), float(b)) for a, b in re.findall(r"\{(-?[\d.]+)f, (-?[\d.]+)f\}", fw[fw.index("MICROFONI_MM"):])]
    comp = json.load(open(os.path.join(QUI, "..", "prototipo", "componenti.json"), encoding="utf-8"))["microfono"]["posizioni"]
    for i in range(4):
        ref = f"MK{i + 1}"
        f = C.b.FindFootprintByReference(ref)
        buco = [C.xy(p.GetPosition()) for p in f.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH][0]
        sopra = (-buco[0] + 0.0, buco[1])
        m = comp[f"M{i + 1}"]
        ok(f"M{i + 1}: foro del suono", math.dist(sopra, pos[i]) < .02 and math.dist(sopra, (m["x"], m["y"])) < .02, f"({sopra[0]:.2f}; {sopra[1]:.2f}) visto da sopra, {m['dove']}")
        dato, sel = ("DATI_A", "DATI_A", "DATI_B", "DATI_B")[i], {"GND": "GND", "VDD": "3V3_MIC"}[m["SELECT"]]
        ok(f"M{i + 1}: piedini (tabella 9)", [C.rete(ref, n) for n in range(1, 6)] == [dato, "3V3_MIC", "PDM_CLK", sel, "GND"], f"1 {dato}, 2 VDD, 3 clock, 4 SELECT a {sel}, 5 massa")
    ok("dati A e B dal microfono al cavo", all(any(C.oltre(*x) == b for x in C.due_poli(a)) for a, b in (("DATI_A", "MIC_A"), ("DATI_B", "MIC_B"))), "47 Ω in serie")
    cavo = {str(n): (P.rete("J2", n), C.rete("J1", n)) for n in range(1, 11)}
    ok("cavo piatto: stesse reti sulle due schede", all(a == b for a, b in cavo.values()), ", ".join(f"{n} {a}" for n, (a, _) in cavo.items()))
    ok("dati A e B diretti dal cavo all'ESP32", P.reti["MIC_A"] == {("J2", "6"), ("U1", "30"), ("TP2", "1")} and P.reti["MIC_B"] == {("J2", "8"), ("U1", "28"), ("TP3", "1")}, "nient'altro sui due fili, solo un punto di prova")
    ok("luci ferme durante l'avvio", any(P.oltre(*x) == "GND" for x in P.due_poli("LUCE") if P.val(x[0]).startswith("100k")), "R27, 100k a massa")
    for u in ("U5", "U6"):
        v = [P.xy(t.GetPosition()) for t in P.b.GetTracks() if isinstance(t, pcbnew.PCB_VIA) and t.GetNetname() == "GND"]
        ok(f"{u}: vie di massa sotto il chip", sum(max(abs(x - P.pad[(u, "17")][0][0][0]), abs(y - P.pad[(u, "17")][0][0][1])) < .6 for x, y in v) >= 2)
    for u, sd, r, lim in (("U5", "sinistro", 10, (1.5, 5.5)), ("U6", "destro", 220, (.825, 1.245))):
        v = [3.3 * p / (r + p) for p in (92, 100, 108)]
        rs = [x[0] for x in P.due_poli(P.rete(u, 4))][0]
        ok(f"{u}: canale {sd}", P.val(rs).startswith(f"{r}k") and lim[0] < min(v) and max(v) < lim[1], f"SD_MODE {v[1]:.2f} V ({min(v):.2f}–{max(v):.2f}), ammesso {lim[0]}–{lim[1]}")
        ok(f"{u}: segnali e alimentazione", [P.rete(u, n) for n in (1, 14, 16, 7, 8, 3, 11, 15, 17)] == ["AMP_DIN", "WS", "BCLK", "+5V", "+5V", "GND", "GND", "GND", "GND"])
    ok("casse: + su OUTP, - su OUTN, canali giusti", all(P.oltre(fb, 1) == P.rete(j, n) and P.rete(fb, 1) == P.rete(u, o) for fb, u, o, j, n in
                                                        (("FB1", "U5", 9, "J4", 1), ("FB2", "U5", 10, "J4", 2), ("FB3", "U6", 9, "J5", 1), ("FB4", "U6", 10, "J5", 2))), "J4 sinistra, J5 destra")
    ok("guadagno 6 dB con R25", P.rete("U5", 2) == P.rete("U6", 2) and P.val("R25") == "0" and "+5V" in (P.rete("R25", 1), P.rete("R25", 2)))
    giro = [C.rete(f"LED{i}", 2) == (C.rete("R3", 2) if i == 1 else C.rete(f"LED{i - 1}", 4)) and C.rete(f"LED{i}", 1) == "GND" and C.rete(f"LED{i}", 3) == "+5V" for i in range(1, 13)]
    ok("dodici luci in fila", all(giro), "1 massa, 2 ingresso, 3 5 V, 4 uscita (scheda tecnica OPSCO)")
    ok("traslatore delle luci", [C.rete("U2", n) for n in (2, 3, 4, 5)] == ["LUCE", "GND", "LUCE_5V", "+5V"], "da 3,3 a 5 V: ingresso alto da 2,0 V, le luci chiedono 3,25 V")
    ok("alimentatore dei microfoni", [C.rete("U1", n) for n in (1, 2, 3, 5)] == ["+5V", "GND", "+5V", "3V3_MIC"])
    ok("tasto a massa, tirato su sulla principale", {C.rete("SW1", 1), C.rete("SW1", 2)} == {"TASTO", "GND"} and any(P.oltre(*x) == "+3V3" for x in P.due_poli("TASTO_ESP")))


def alimentazione(P, C):
    print("\nAlimentazione, correnti, calore")
    ok("CC1 e CC2: una resistenza da 5,1k ciascuno", all(len(P.due_poli(n)) == 1 and P.val(P.due_poli(n)[0][0]) == "5.1k" and P.oltre(*P.due_poli(n)[0]) == "GND" for n in ("CC1", "CC2")))
    ok("U3 (TPS2553)", [P.rete("U3", n) for n in (1, 2, 3, 5, 6)] == ["VBUS", "GND", "VBUS", "ILIM", "+5V"] and P.val(P.due_poli("ILIM")[0][0]).startswith("15k"), "limite 1,61–1,80 A con 15k (scheda tecnica)")
    ok("U4 (TLV62569)", [P.rete("U4", n) for n in range(1, 6)] == ["+5V", "GND", "SW", "+5V", "FB"])
    v = [.588 * (1 + 100 * .99 / (22 * 1.01)), .6 * (1 + 100 / 22), .612 * (1 + 100 * 1.01 / (22 * .99))]
    ok("tensione a 3,3 V", 3.0 < v[0] and v[2] < 3.6 and P.val([x for x in P.due_poli("FB") if P.oltre(*x) == "GND"][0][0]).startswith("22k"), f"{v[1]:.2f} V ({v[0]:.2f}–{v[2]:.2f}); il modulo accetta 3,0–3,6")
    ok("TVS nel verso giusto", P.rete("D1", 1) == "VBUS" and P.rete("D1", 2) == "GND", "catodo (1) sui 5 V")
    ok("condensatore grande nel verso giusto", P.rete("C3", 1) == "+5V" and P.rete("C3", 2) == "GND", "+ (1) sui 5 V")
    cv = sum({"1": 1, "22": 22, "100n": .1}.get(re.match(r"\d+(?:n)?", P.val(r)).group(0), 0) for r in {x for x, _ in P.reti["VBUS"]} if r[0] == "C")
    ok("capacità diretta sulla presa USB ≤ 10 µF", cv <= 10, f"{cv:g} µF")
    esp33 = .6
    casse, luci = 2 * .81 / .85, 12 * .036
    i5 = casse / 5 + esp33 * 3.33 / .9 / 5 + luci + .01
    ok("corrente massima sotto il limite di U3", i5 < 1.61, f"casse {casse / 5:.2f} + modulo {esp33 * 3.33 / .9 / 5:.2f} + luci tutte bianche {luci:.2f} = {i5:.2f} A su 1,61")
    calore = {"U3": (i5 ** 2 * .135, 182), "U4": (esp33 * 3.33 * .11, 188), "U5": (.81 * .15 + .012, 48)}
    ok("temperature a 45 °C nella scatola", all(45 + p * r < 105 for p, r in calore.values()), ", ".join(f"{u} {45 + p * r:.0f} °C" for u, (p, r) in calore.items()))

    def portata(w, dt=20, esterno=True):      # IPC-2221, rame 35 µm
        return (.048 if esterno else .024) * dt ** .44 * (w / .0254 * 1.378) ** .725
    for S, rete, i in ((P, "SX_P_F", .32), (P, "DX_N_F", .32), (C, "+5V", .45), (C, "3V3_MIC", .01)):
        w = min(mm(t.GetWidth()) for t in S.b.GetTracks() if not isinstance(t, pcbnew.PCB_VIA) and t.GetNetname().lstrip("/") == rete)
        ok(f"{S.nome}: pista più stretta di {rete}", portata(w) > i, f"{w:.2f} mm porta {portata(w):.1f} A, ne passano {i}")
    w = [mm(t.GetWidth()) for t in P.b.GetTracks() if not isinstance(t, pcbnew.PCB_VIA) and t.GetNetname() == "+5V"]
    nv = len([t for t in P.b.GetTracks() if isinstance(t, pcbnew.PCB_VIA) and t.GetNetname() == "+5V"])
    ok("5 V sul piano interno", nv >= 8 and portata(min(w)) > .45, f"{nv} via verso In2, pista più stretta {min(w):.2f} mm = {portata(min(w)):.1f} A")
    limiti = [(P, "U1", "2", "GND", 5.5, "100nF"), (P, "U1", "2", "GND", 8, "22uF"), (P, "U4", "4", "GND", 4.0, "22uF"), (P, "U4", "4", "GND", 2.0, "100nF"), (P, "U3", "1", "GND", 6.5, "1uF"),
              (P, "U5", "7", "GND", 3.0, "100nF"), (P, "U6", "7", "GND", 3.0, "100nF"), (P, "U5", "7", "GND", 5.5, "22uF"), (P, "U6", "7", "GND", 5.5, "22uF"),
              (C, "U1", "1", "GND", 5, "1uF"), (C, "U1", "5", "GND", 6, "22uF"), (C, "U2", "5", "GND", 6, "100nF"),
              *((C, f"MK{i}", "2", "GND", 3.2, "1uF") for i in range(1, 5)), *((C, f"LED{i}", "3", "GND", 5.2, "100nF") for i in range(1, 13))]
    male, peggio = [], 0
    for S, u, n, _, lim, val in limiti:
        p, r = S.pad[(u, n)][0][0], S.rete(u, n)
        d = min((math.dist(p, S.pad[(c, k)][0][0]) for c, k in S.due_poli(r, "C") if S.val(c).startswith(val)), default=99)
        peggio = max(peggio, d / lim)
        if d > lim:
            male.append(f"{S.nome} {u}.{n} {val} a {d:.1f} mm (max {lim})")
    z = next(z for z in P.b.Zones() if z.GetZoneName() == "5V uscita").GetFilledPolysList(pcbnew.F_Cu)
    isole = [Polygon([(mm(z.Outline(k).CPoint(i).x), mm(z.Outline(k).CPoint(i).y)) for i in range(z.Outline(k).PointCount())]).buffer(0) for k in range(z.OutlineCount())]
    dove = [[k for k, g in enumerate(isole) if g.distance(Point(*(mm(v) for v in P.b.FindFootprintByReference(r).FindPadByNumber(n).GetPosition()))) < .01] for r, n in (("U3", "6"), ("C3", "1"), ("C4", "1"), ("U4", "4"))]
    ok("5 V in un solo pezzo di rame da U3 al convertitore", all(dove) and len({k[0] for k in dove}) == 1, "U3, C3, C4, U4")
    ok("condensatori vicini a ogni piedino di alimentazione", not male, "; ".join(male) or f"{len(limiti)} coppie, la più lontana al {peggio * 100:.0f}% del suo limite")


def livelli():
    print("\nLivelli e fronti")
    ok("ESP32 → amplificatori", .8 * 3.23 > 1.3, "uscita alta ≥ 2,58 V, il MAX98357A chiede 1,3 V")
    ok("ESP32 → clock dei microfoni", .8 * 3.23 > .65 * 3.37 and 3.43 <= 3.23 + .3, "uscita alta ≥ 2,58 V, soglia 0,65 × VDD = 2,19 V; mai più di 0,3 V sopra l'alimentazione dei microfoni")
    avviso("microfoni → ESP32", "Infineon garantisce 0,7 × VDD = 2,3 V, Espressif chiede 0,75 × VDD = 2,5 V: di fatto l'uscita arriva vicino a 3,3 V, ma va misurata (README, rischi)")
    c = 4 * 5 + 20 + 30
    ok("fronte del clock PDM entro 13 ns", 2.2 * 47 * c * 1e-3 < 13, f"47 Ω × {c} pF (4 microfoni, cavo da 20 cm, piste: stima) = {2.2 * 47 * c * 1e-3:.1f} ns")


def geometria(P, C):
    print("\nImpronte, antenna, meccanica")
    def ing(S, ref):
        return [(n, *S.xy(p.GetPosition()), mm(p.GetSize().x), mm(p.GetSize().y)) for (r, n), v in S.pad.items() if r == ref for _, _, p in v]
    f = C.b.FindFootprintByReference("MK1")
    dr = [mm(p.GetDrillSize().x) for p in f.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH][0]
    q = {n: (x, y) for n, x, y, *_ in ing(C, "MK1") if n != "5"}
    porto = [C.xy(p.GetPosition()) for p in f.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH][0]
    att = {"1": (-2.18, .85), "2": (-1.48, .85), "3": (-2.18, -.85), "4": (-1.48, -.85)}     # fig. 13: 0,68 + 0,8 + 0,7 dal foro, 1,7 fra le file
    ok("microfono contro la figura 13 Infineon", all(math.dist((q[n][0] - porto[0], q[n][1] - porto[1]), a) < .01 for n, a in att.items()) and .6 < dr <= .8, f"foro {dr:.2f} mm (consigliato 0,8; la capsula ha 0,6)")
    u = {n: (x - 31.4, y) for n, x, y, *_ in ing(P, "J1") if n != "SH"}
    ok("USB-C contro il disegno HRO", all(abs(u[a][0] - x) < .06 for a, x in (("A1", -3.2), ("A4", -2.4), ("B8", -1.75), ("A5", -1.25), ("B7", -.75), ("A6", -.25), ("A7", .25), ("B6", .75), ("A8", 1.25), ("B5", 1.75), ("A9", 2.4), ("A12", 3.2))), "ordine e passo dei 12 contatti")
    a = {n: (x, y) for n, x, y, *_ in ing(P, "U5")}
    ok("MAX98357A, TQFN 3 × 3 passo 0,5", abs(math.dist(a["1"], a["4"]) - 1.5) < .01 and abs(a["1"][0] - a["12"][0]) > 2.8 and a["1"][1] > a["4"][1] and a["5"][0] < a["8"][0])
    i = {n: (x, y) for n, x, y, *_ in ing(P, "J2")}
    ok("connettore 2×5 contro il disegno XFCN", abs(math.dist(i["1"], i["9"]) - 10.16) < .01 and abs(math.dist(i["1"], i["2"]) - 6.5) < .01, "passo 2,54, piazzole 4,0 × 1,1 su 10,5 mm")
    # antenna: 6 mm fuori dalla scheda, dal centro del modulo
    u1 = P.b.FindFootprintByReference("U1")
    cx, cy = P.xy(u1.GetPosition())
    ok("antenna tutta fuori dalla scheda", u1.GetOrientationDegrees() == 90 and cx - 12.75 + 6 <= .001, f"x da {cx - 12.75:.2f} a {cx - 6.75:.2f}, y da {cy - 9:.1f} a {cy + 9:.1f}; stesso posto della CoreBoard")
    viti = [(x, y) for x, y in ((3.5, 51.5), (61.5, 3.5), (61.5, 51.5))]
    d = min(max(0, math.hypot(max(0, x - 0), max(0, y - (cy + 9), (cy - 9) - y))) for x, y in viti)
    ok("viti di metallo ad almeno 15 mm dall'antenna", d >= 15, f"{d:.1f} mm; nel foro (3,5; 3,5) va il perno di plastica")
    comp = json.load(open(os.path.join(QUI, "..", "prototipo", "componenti.json"), encoding="utf-8"))["coreboard"]
    fori = sorted(P.xy(f.GetPosition()) for f in P.b.GetFootprints() if f.GetReference().startswith("H"))
    bb = P.b.GetBoardEdgesBoundingBox()
    ok("contorno e fori della CoreBoard", fori == sorted(tuple(c) for c in comp["fori"]["centri"]) and abs(mm(bb.GetWidth()) - .1 - comp["larghezza"]) < .01 and abs(mm(bb.GetHeight()) - .1 - comp["altezza"]) < .01, f"{comp['larghezza']} × {comp['altezza']} mm, fori Ø 2,7")
    ok("presa USB-C dov'era", abs(P.xy(P.b.FindFootprintByReference("J1").GetPosition())[0] - comp["usb_c"]["prese"]["UART"]) < .01)
    # attorno ai fori di fissaggio e ai fori del suono
    for S, r in ((P, 3.0), (C, 3.5)):
        male = []
        for f in S.b.GetFootprints():
            if not f.GetReference().startswith("H"):
                continue
            z = Point(S.xy(f.GetPosition())).buffer(r)
            for g in S.b.GetFootprints():
                for p in g.Pads():
                    b = p.GetBoundingBox()
                    x0, y1 = S.xy(pcbnew.VECTOR2I(b.GetLeft(), b.GetTop())); x1, y0 = S.xy(pcbnew.VECTOR2I(b.GetRight(), b.GetBottom()))
                    if g is not f and g.GetReference() != f.GetReference() and z.intersects(box(x0, y0, x1, y1)):
                        male.append(f"{f.GetReference()}/{g.GetReference()}")
        ok(f"{S.nome}: niente attorno ai fori di fissaggio", not male, f"raggio {r} mm" + ("; " + ", ".join(set(male)) if male else ""))
    vie = [C.xy(t.GetPosition()) for t in C.b.GetTracks() if isinstance(t, pcbnew.PCB_VIA)]
    suono = [(-35, 0), (35, 0), (0, 35), (0, -35)]
    ok("faccia in alto piana attorno ai microfoni", min(math.dist(v, s) for v in vie for s in suono) >= 4.5 and not any(
        d.GetLayer() == pcbnew.B_SilkS and min(math.dist(C.xy(d.GetPosition()), s) for s in suono) < 4.5 for d in C.b.GetDrawings()), "nessuna via né scritta entro 4,5 mm")
    sopra = [f.GetReference() for f in C.b.GetFootprints() if f.IsFlipped()]
    ok("sull'altra faccia solo il tasto, al centro", sopra == ["SW1"] and max(math.dist((0, 0), C.xy(p.GetPosition())) for p in C.b.FindFootprintByReference("SW1").Pads()) < 7.5)
    cor = {}
    for S in (P, C):
        for g in S.b.GetFootprints():
            ps = g.GetCourtyard(pcbnew.B_CrtYd if g.IsFlipped() else pcbnew.F_CrtYd)
            if ps.OutlineCount():
                o = ps.Outline(0)
                cor[(S.nome, g.IsFlipped(), g.GetReference())] = Polygon([(mm(o.CPoint(k).x), mm(o.CPoint(k).y)) for k in range(o.PointCount())])
    k = list(cor)
    ok("nessun pezzo sopra un altro", not [1 for a in range(len(k)) for b in range(a) if k[a][:2] == k[b][:2] and cor[k[a]].intersection(cor[k[b]]).area > 1e-6], f"{len(k)} ingombri")
    for S in (P, C):
        paste = unary_union([box(*(mm(v) for v in (b.GetLeft(), b.GetTop(), b.GetRight(), b.GetBottom()))) for g in S.b.GetFootprints() for p in g.Pads()
                             if p.IsOnLayer(pcbnew.F_Paste) for b in [p.GetBoundingBox()]])
        dentro = [S.xy(t.GetPosition()) for t in S.b.GetTracks() if isinstance(t, pcbnew.PCB_VIA) and paste.intersects(Point(mm(t.GetPosition().x), mm(t.GetPosition().y)).buffer(.15))]
        ok(f"{S.nome}: nessun foro di via sotto la pasta", not dentro, str(dentro[:4]) if dentro else f"{sum(isinstance(t, pcbnew.PCB_VIA) for t in S.b.GetTracks())} via")
    piani = [t for t in P.b.GetTracks() if not isinstance(t, pcbnew.PCB_VIA) and t.GetLayer() in (pcbnew.In1_Cu, pcbnew.In2_Cu)]
    ok("piani interni senza piste", not piani, "In1 è massa intera sotto USB e segnali")


def impedenza():
    """Coppia USB: due linee larghe 0,50 sopra il piano, stratigrafia JLC04161H-7628. Differenze finite in 2D, con maschera."""
    import numpy as np
    from scipy.sparse import csr_matrix
    from scipy.sparse.linalg import spsolve
    print("\nUSB")
    h, t, w, s, er, em, tm = .2104, .035, .50, 1.4, 4.4, 3.8, .02
    d = .0175
    nx, ny = int(4.6 / d), int(1.6 / d)
    x = (np.arange(nx) + .5) * d - 2.3
    y = np.arange(ny) * d
    X, Y = np.meshgrid(x, y)

    def cap(eps):
        cond = (np.abs(np.abs(X) - (s + w) / 2) <= w / 2) & (Y >= h - 1e-9) & (Y <= h + t + 1e-9)
        V = np.where(cond, np.sign(X), 0.0)
        fisso = cond | (Y == 0) | (np.arange(ny)[:, None] == ny - 1) | (np.arange(nx)[None, :] == 0) | (np.arange(nx)[None, :] == nx - 1)
        n = nx * ny
        I = np.arange(n).reshape(ny, nx)
        R, Cc, D, diag = [], [], [], np.zeros(n)
        for a, b, ea in ((I[:, :-1], I[:, 1:], (eps[:, :-1] + eps[:, 1:]) / 2), (I[:-1], I[1:], (eps[:-1] + eps[1:]) / 2)):
            a, b, ea = a.ravel(), b.ravel(), ea.ravel()
            R += [a, b]; Cc += [b, a]; D += [-ea, -ea]
            np.add.at(diag, a, ea); np.add.at(diag, b, ea)
        A = csr_matrix((np.concatenate(D + [diag]), (np.concatenate(R + [np.arange(n)]), np.concatenate(Cc + [np.arange(n)]))), shape=(n, n))
        v, lib = V.ravel(), ~fisso.ravel()
        v[lib] = spsolve(A[lib][:, lib].tocsc(), -(A[lib][:, ~lib] @ v[~lib]))
        return float(v @ (A @ v)) / 4 * 8.854e-12        # energia con ±1 V: C differenziale = 2W/V², V = 2
    aria = np.ones((ny, nx))
    e = np.where(Y < h - 1e-9, er, 1.0)
    pista = np.abs(np.abs(X) - (s + w) / 2) <= w / 2
    e = np.where((Y >= h - 1e-9) & (Y < np.where(pista, h + t + tm, h + tm)), em, e)
    c0, c1 = cap(aria), cap(e)
    z = 1 / (299792458 * math.sqrt(c0 * c1))
    ok("impedenza differenziale", 81 <= z <= 99, f"{z:.0f} Ω (90 ± 10%); piste da 0,50 mm, 0,21 mm sopra la massa")
    return z


def produzione(P, C):
    print("\nFile per il produttore")
    dati = os.path.join(FONTI, "impronte_jlcpcb.json")      # non ridistribuibili: chi ha una copia sua la mette qui
    J = json.load(open(dati, encoding="utf-8"))["pezzi"] if os.path.exists(dati) else None
    cambio = {"C2286": {"1": "2", "2": "1"}, "C165948": {"A1B12": "A1", "B1A12": "B1", "A4B9": "A4", "B4A9": "B4"}, "C5563886": {"5": None}}
    simmetrici = {"C318884"}
    for S in (P, C):
        dest = os.path.join(QUI, "produzione", S.nome)
        bom = list(csv.DictReader(open(f"{dest}/bom_jlcpcb.csv", encoding="utf-8")))
        cpl = {r["Designator"]: r for r in csv.DictReader(open(f"{dest}/cpl_jlcpcb.csv"))}
        cpw = {r["Designator"]: r for r in csv.DictReader(open(f"{dest}/cpl_pcbway.csv"))}
        bpw = list(csv.DictReader(open(f"{dest}/bom_pcbway.csv", encoding="utf-8")))
        montati = {f.GetReference() for f in S.b.GetFootprints() if not f.IsExcludedFromBOM()}
        refs = [r for b in bom for r in b["Designator"].split(",")]
        mano = montati - set(refs)
        ok(f"{S.nome}: BOM, CPL e scheda hanno gli stessi pezzi", set(refs) == set(cpl) and len(refs) == len(set(refs)) and set(cpw) == montati == {r for b in bpw for r in b["Designator"].split(",")}
           and mano <= {"SW1"}, f"{len(bom)} righe, {len(refs)} pezzi" + (f"; a mano: {', '.join(mano)}" if mano else ""))
        scarto, visti = 0, 0
        for b in bom if J is not None else ():
            cod = b["JLCPCB Part #"]
            if cod not in J:
                continue
            pz, m = J[cod]["piazzole"], cambio.get(cod, {})
            cx = (min(x - w / 2 for _, x, _, w, _ in pz) + max(x + w / 2 for _, x, _, w, _ in pz)) / 2
            cy = (min(y - h / 2 for _, _, y, _, h in pz) + max(y + h / 2 for _, _, y, _, h in pz)) / 2
            for r in b["Designator"].split(","):
                q = cpl[r]
                a = math.radians(float(q["Rotation"]))
                X, Y = float(q["Mid X"][:-2]), float(q["Mid Y"][:-2])
                for n, x, y, *_ in pz:
                    n = m.get(n, n)
                    if n is None or (r, n) not in S.pad and cod not in simmetrici:
                        continue        # linguette di fissaggio con un altro nome
                    u, v = x - cx, -(y - cy)
                    p = (X + u * math.cos(a) - v * math.sin(a), Y + u * math.sin(a) + v * math.cos(a))
                    tutte = [z[0] for (rr, _), l in S.pad.items() if rr == r for z in l] if cod in simmetrici else [z[0] for z in S.pad[(r, n)]]
                    scarto = max(scarto, min(math.dist(p, z) for z in tutte))
                visti += 1
        testo = f"{S.nome}: ogni pezzo del CPL cade sulle sue piazzole, piedino per piedino"
        if J is None:
            saltato(testo, "saltato: dati JLCPCB non ridistribuibili")
        else:
            ok(testo, scarto < .35, f"{visti} pezzi con l'impronta di JLCPCB, scarto massimo {scarto:.2f} mm")
        g = sorted(os.path.basename(f) for f in glob.glob(f"{dest}/gerber/*"))
        strati = 4 if S.nome == "principale" else 2
        ok(f"{S.nome}: Gerber completi", len([x for x in g if "_Cu." in x]) == strati and all(any(k in x for x in g) for k in ("F_Mask", "B_Mask", "F_Paste", "F_Silk", "B_Silk", "Edge_Cuts", "-PTH.drl", "-NPTH.drl")), f"{len(g)} file")
        diam = {}
        for x in g:
            if x.endswith(".drl"):
                t = open(f"{dest}/gerber/{x}").read()
                for n, dd in re.findall(r"^T(\d+)C([\d.]+)", t, re.M):
                    diam[float(dd)] = diam.get(float(dd), 0) + len(re.findall(rf"^T{n}\n((?:[XYG].*\n)+)", t, re.M) and re.findall(rf"^T{n}\n((?:[XYG].*\n)+)", t, re.M)[0].splitlines())
        ok(f"{S.nome}: fori da 0,30 mm in su", min(diam) >= .3, ", ".join(f"Ø {k:g} × {v}" for k, v in sorted(diam.items())))


def tutti():
    ESITI.clear()
    P, C = Lettura("principale", 100, 120), Lettura("comandi", 100, 100)
    modulo(P); audio(P, C); alimentazione(P, C); livelli(); geometria(P, C); impedenza(); produzione(P, C)
    no, avv, salt = ([e for e in ESITI if e[0] is v] for v in (False, None, "saltato"))
    print(f"\n{len(ESITI) - len(no) - len(avv) - len(salt)} controlli riusciti, {len(no)} falliti, {len(avv)} da tenere d'occhio, {len(salt)} saltati")
    with open(os.path.join(QUI, "controlli", "esito.txt"), "w", encoding="utf-8") as f:
        f.write("".join(f"{'saltato' if v == 'saltato' else 'ATTENZIONE' if v is None else 'ok' if v else 'NO'}\t{n}\t{d}\n" for v, n, d in ESITI))
    if no:
        raise SystemExit(1)


if __name__ == "__main__":
    tutti()
