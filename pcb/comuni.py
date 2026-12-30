"""Attrezzi comuni alle due schede: libreria locale, schema, scheda, sbroglio, file di produzione.

Coordinate dei progettisti: millimetri, x a destra, y in SU, origine nell'angolo in basso a sinistra (scheda principale)
o al centro (scheda comandi). KiCad ha la y in giù: la conversione avviene solo in Scheda.k().
"""
import csv
import json
import math
import os
import re
import shutil
import subprocess
import uuid
import zipfile
from dataclasses import dataclass, field

import pcbnew

QUI = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(QUI, "libreria")
PRETTY = os.path.join(LIB, "altoparlante.pretty")
SIMBOLI = os.path.join(LIB, "altoparlante.kicad_sym")
KSYM, KFP = "/usr/share/kicad/symbols", "/usr/share/kicad/footprints"
DATA, REV = "2026-12-30", {"principale": "1.1", "comandi": "1.0"}
NS = uuid.UUID("a17045a2-5e31-4d53-8d50-736d64763130")
G = 2.54
BORDO = 4      # margine del foglio dello schema, in passi


def uid(chiave):
    return str(uuid.uuid5(NS, chiave))


def esegui(*cmd, **k):
    r = subprocess.run(cmd, capture_output=True, text=True, **k)
    if r.returncode:
        raise SystemExit(f"{' '.join(cmd)}\n{r.stdout}\n{r.stderr}")
    return r.stdout


@dataclass(frozen=True)
class Pezzo:
    """Una riga di distinta. sim/imp = simbolo e impronta KiCad («lib:nome»); alt = altezza sopra la scheda."""
    valore: str
    mpn: str = ""
    marca: str = ""
    lcsc: str = ""
    sim: str = ""
    imp: str = ""
    alt: float = 0.0
    prezzo: float = 0.0      # dollari l'uno, letto su JLCPCB il 30/12/2026 (piccole quantità)
    classe: str = ""         # Basic / Extended / Meccanico
    tht: bool = False


@dataclass
class Posa:
    ref: str
    pezzo: Pezzo
    x: float
    y: float
    rot: float = 0.0
    retro: bool = False


# --------------------------------------------------------------------------- simboli
def _blocco(testo, nome):
    m = re.search(rf'^\t\(symbol "{re.escape(nome)}"\n[\s\S]*?^\t\)', testo, re.M)
    if not m:
        raise KeyError(nome)
    return m.group(0)


def simbolo(lid):
    """Testo del simbolo «lib:nome» pronto per lib_symbols, con l'eventuale «extends» già risolto."""
    lib, nome = lid.split(":")
    t = open(SIMBOLI if lib == "altoparlante" else f"{KSYM}/{lib}.kicad_sym", encoding="utf-8").read()
    b = _blocco(t, nome)
    m = re.search(r'^\t\t\(extends "([^"]+)"\)\n', b, re.M)
    if m:
        padre = m.group(1)
        pb = _blocco(t, padre)
        testa = re.match(r'[^\n]*\n([\s\S]*?)(?=^\t\t\((?:property|symbol) )', pb, re.M).group(1)
        corpi = re.findall(rf'^\t\t\(symbol "{re.escape(padre)}_\d+_\d+"[\s\S]*?^\t\t\)', pb, re.M)
        proprie = set(re.findall(r'^\t\t\((\w+)', b, re.M)) - {"property"}
        testa = "\n".join(r for r in testa.splitlines() if (re.match(r'\t\t\((\w+)', r) or [0, ""])[1] not in proprie)
        dentro = "\n".join(r for r in b.splitlines()[1:-1] if "(extends " not in r)
        corpi = "\n".join(c.replace(f'(symbol "{padre}_', f'(symbol "{nome}_', 1) for c in corpi)
        b = f'\t(symbol "{nome}"\n{testa}\n{dentro}\n{corpi}\n\t)'
    return b.replace(f'(symbol "{nome}"', f'(symbol "{lid}"', 1)


def piedini(testo):
    """numero -> (x, y, angolo, tipo) nelle coordinate del simbolo (y in su)."""
    out = {}
    for m in re.finditer(r'\(pin (\w+) \w+\s+\(at ([-\d.]+) ([-\d.]+) ([-\d.]+)\)[\s\S]*?\(number "([^"]+)"', testo):
        out.setdefault(m.group(5), (float(m.group(2)), float(m.group(3)), int(float(m.group(4))), m.group(1)))
    return out


def scatola(nome, rif, imp, scheda_tecnica, descr, pins, mezza_l, sopra, sotto):
    """Simbolo rettangolare. pins = [(tipo, x, y, angolo, nome, numero, nascosto)]."""
    e = "(effects (font (size 1.27 1.27))"
    r = [f'\t(symbol "{nome}"', '\t\t(pin_names (offset 1.016))', '\t\t(exclude_from_sim no)', '\t\t(in_bom yes)', '\t\t(on_board yes)',
         f'\t\t(property "Reference" "{rif}" (at {-mezza_l} {sopra + 1.5} 0) {e} (justify left)))',
         f'\t\t(property "Value" "{nome}" (at {-mezza_l} {sotto - 1.5} 0) {e} (justify left)))',
         f'\t\t(property "Footprint" "{imp}" (at 0 0 0) {e} (hide yes)))',
         f'\t\t(property "Datasheet" "{scheda_tecnica}" (at 0 0 0) {e} (hide yes)))',
         f'\t\t(property "Description" "{descr}" (at 0 0 0) {e} (hide yes)))',
         f'\t\t(symbol "{nome}_0_1"',
         f'\t\t\t(rectangle (start {-mezza_l} {sopra}) (end {mezza_l} {sotto}) (stroke (width 0.254) (type default)) (fill (type background)))',
         '\t\t)', f'\t\t(symbol "{nome}_1_1"']
    for tipo, x, y, a, n, num, nasc in pins:
        r.append(f'\t\t\t(pin {tipo} line (at {x} {y} {a}) (length 2.54){" (hide yes)" if nasc else ""}\n'
                 f'\t\t\t\t(name "{n}" {e}))\n\t\t\t\t(number "{num}" {e}))\n\t\t\t)')
    return "\n".join(r + ['\t\t)', '\t)'])


# --------------------------------------------------------------------------- schema
class Schema:
    ALIM = {"GND": "GND", "+3V3": "+3V3", "+5V": "+5V", "VBUS": "VBUS"}

    def __init__(self, nome, titolo, commenti):
        self.nome, self.titolo, self.commenti = nome, titolo, commenti
        self.radice = uid(f"{nome}/radice")
        self.corpo, self.lib, self.pin, self.n, self.np = [], {}, {}, 0, 0

    def _u(self, t):
        self.n += 1
        return uid(f"{self.nome}/{t}/{self.n}")

    def _usa(self, lid):
        if lid not in self.lib:
            self.lib[lid] = simbolo(lid)
            self.pin[lid] = piedini(self.lib[lid])
        return self.pin[lid]

    def filo(self, *p):
        for (x1, y1), (x2, y2) in zip(p, p[1:]):
            if abs(x1 - x2) + abs(y1 - y2) > 1e-4:
                self.corpo.append(f'\t(wire (pts (xy {x1:.2f} {y1:.2f}) (xy {x2:.2f} {y2:.2f})) (stroke (width 0) (type default)) (uuid "{self._u("w")}"))')

    def _alim(self, tipo, x, y, rot):
        self.np += 1
        lid, ref = f"power:{tipo}", f"#{'FLG' if tipo == 'PWR_FLAG' else 'PWR'}{self.np:03d}"
        self._usa(lid)
        dx, dy = {0: (0, 4.2 if tipo == "GND" else -4.0), 90: (-4.6, 0) if tipo != "GND" else (4.6, 0),
                  180: (0, -4.0 if tipo == "GND" else 4.2), 270: (4.6, 0) if tipo != "GND" else (-4.6, 0)}[rot]
        nasc = " (hide yes)" if tipo == "PWR_FLAG" else ""
        self.corpo.append(
            f'\t(symbol (lib_id "{lid}") (at {x:.2f} {y:.2f} {rot}) (unit 1)\n\t\t(exclude_from_sim no) (in_bom no) (on_board no) (dnp no)\n'
            f'\t\t(uuid "{self._u(ref)}")\n'
            f'\t\t(property "Reference" "{ref}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1 1))) (hide yes))\n'
            f'\t\t(property "Value" "{tipo}" (at {x + dx:.2f} {y + dy:.2f} 0) (effects (font (size 1 1))){nasc})\n'
            f'\t\t(property "Footprint" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27))) (hide yes))\n'
            f'\t\t(property "Datasheet" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27))) (hide yes))\n'
            f'\t\t(instances (project "{self.nome}" (path "/{self.radice}" (reference "{ref}") (unit 1))))\n\t)')

    def _capo(self, rete, x, y, dx, dy, lungo, scritte=False):
        """Dal piedino in (x, y) esce un filo verso (dx, dy) che finisce in un simbolo di alimentazione o in un'etichetta."""
        x2, y2 = round(x + dx * lungo, 4), round(y + dy * lungo, 4)
        self.filo((x, y), (x2, y2))
        if rete in self.ALIM and not scritte:
            giu = {(0, 1): 0, (1, 0): 90, (0, -1): 180, (-1, 0): 270}[(dx, dy)]
            self._alim(rete, x2, y2, giu if rete == "GND" else (giu + 180) % 360)
        else:
            rot = {(1, 0): 0, (0, -1): 90, (-1, 0): 180, (0, 1): 270}[(dx, dy)]
            g = "left" if rot in (0, 90) else "right"
            tipo = "global_label" if rete in self.ALIM else "label"
            forma, g = (" (shape passive)", g) if rete in self.ALIM else ("", g + " bottom")
            self.corpo.append(f'\t({tipo} "{rete}"{forma} (at {x2:.2f} {y2:.2f} {rot}) (effects (font (size 1.15 1.15)) (justify {g})) (uuid "{self._u("l")}"))')

    def bandiera(self, rete, gx, gy):
        x, y = (gx + BORDO) * G, (gy + BORDO) * G
        self._alim("PWR_FLAG", x, y, 0)
        self._capo(rete, x, y, *((0, 1) if rete == "GND" else (1, 0)), G)

    def metti(self, ref, pz, gx, gy, reti, rot=0, specchio="", lungo=1, rif=None, val=None, dnp=False, scritte=False):
        """gx, gy in passi da 2,54. reti = {numero: rete | None}; i piedini mancanti sono «non collegati»."""
        pin, x, y = self._usa(pz.sim), round((gx + BORDO) * G, 4), round((gy + BORDO) * G, 4)
        c, s = round(math.cos(math.radians(rot))), round(math.sin(math.radians(rot)))
        rif, val = rif or (2.2, -1.0), val or (2.2, 1.2)
        mec = pz.classe == "Meccanico"
        camp = "".join(f'\t\t(property "{k}" "{v}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1 1))) (hide yes))\n'
                       for k, v in (("LCSC", pz.lcsc), ("MPN", pz.mpn), ("Marca", pz.marca)) if v)
        self.corpo.append(
            f'\t(symbol (lib_id "{pz.sim}") (at {x:.2f} {y:.2f} {rot}){f" (mirror {specchio})" if specchio else ""} (unit 1)\n'
            f'\t\t(exclude_from_sim no) (in_bom {"no" if mec else "yes"}) (on_board yes) (dnp {"yes" if dnp else "no"})\n'
            f'\t\t(uuid "{uid(f"{self.nome}/{ref}")}")\n'
            f'\t\t(property "Reference" "{ref}" (at {x + rif[0]:.2f} {y + rif[1]:.2f} {rot % 180}) (effects (font (size 1.15 1.15)) (justify left)))\n'
            f'\t\t(property "Value" "{pz.valore}" (at {x + val[0]:.2f} {y + val[1]:.2f} {rot % 180}) (effects (font (size 1.0 1.0)) (justify left)))\n'
            f'\t\t(property "Footprint" "{pz.imp}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27))) (hide yes))\n'
            f'\t\t(property "Datasheet" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27))) (hide yes))\n{camp}'
            f'\t\t(instances (project "{self.nome}" (path "/{self.radice}" (reference "{ref}") (unit 1))))\n\t)')
        manca = set(reti) - set(pin)
        if manca:
            raise SystemExit(f"{ref}: piedini inesistenti {manca}")
        fatti = {}
        for num, (px, py, a, tipo) in pin.items():
            rx, ry = px * c - py * s, px * s + py * c
            vx, vy = -round(math.cos(math.radians(a))), -round(math.sin(math.radians(a)))     # verso l'esterno
            wx, wy = vx * c - vy * s, vx * s + vy * c
            if specchio == "x":
                ry, wy = -ry, -wy
            elif specchio == "y":
                rx, wx = -rx, -wx
            p = (round(x + rx, 4), round(y - ry, 4))
            rete = reti.get(num)
            if p in fatti:
                if fatti[p] != rete:
                    raise SystemExit(f"{ref}.{num}: piedini sovrapposti con reti diverse {fatti[p]} / {rete}")
                continue
            fatti[p] = rete
            if rete is None:
                if tipo != "no_connect":
                    self.corpo.append(f'\t(no_connect (at {p[0]:.2f} {p[1]:.2f}) (uuid "{self._u("nc")}"))')
            else:
                self._capo(rete, *p, wx, -wy, (lungo + (3 if scritte and rete not in self.ALIM else 0)) * G, scritte)

    def riquadro(self, titolo, gx1, gy1, gx2, gy2, note=()):
        self.corpo.append(f'\t(rectangle (start {(gx1 + BORDO) * G:.2f} {(gy1 + BORDO) * G:.2f}) (end {(gx2 + BORDO) * G:.2f} {(gy2 + BORDO) * G:.2f}) (stroke (width 0.18) (type dash) (color 60 95 145 1)) (fill (type none)) (uuid "{self._u("r")}"))')
        self.testo(titolo, gx1 + .8, gy1 + 1.3, 1.6, True)
        for i, n in enumerate(note):
            self.testo(n, gx1 + .8, gy2 - 0.9 * (len(note) - i) + 0.1, 1.15)

    def testo(self, t, gx, gy, dim, grasso=False):
        t = t.replace('"', "''")
        self.corpo.append(f'\t(text "{t}" (exclude_from_sim no) (at {(gx + BORDO) * G:.2f} {(gy + BORDO) * G:.2f} 0) (effects (font (size {dim} {dim}){" bold" if grasso else ""}) (justify left)) (uuid "{self._u("t")}"))')

    def salva(self, cartella):
        f = os.path.join(cartella, f"{self.nome}.kicad_sch")
        with open(f, "w", encoding="utf-8") as h:
            h.write("\n".join(['(kicad_sch', '\t(version 20250114)', '\t(generator "eeschema")', '\t(generator_version "10.0")',
                               f'\t(uuid "{self.radice}")', '\t(paper "User" 447.04 330.2)', '\t(title_block', f'\t\t(title "{self.titolo}")',
                               f'\t\t(date "{DATA}")', f'\t\t(rev "{REV[self.nome]}")', '\t\t(company "H-Buddy")',
                               *(f'\t\t(comment {i} "{c}")' for i, c in enumerate(self.commenti, 1)), '\t)',
                               '\t(lib_symbols', *self.lib.values(), '\t)', *self.corpo,
                               '\t(sheet_instances\n\t\t(path "/" (page "1"))\n\t)', ')']) + "\n")
        return f


def reti_da_schema(sch):
    """(ref, piedino) -> rete, letto dalla netlist che compila KiCad."""
    f = sch + ".net"
    esegui("kicad-cli", "sch", "export", "netlist", "--format", "kicadsexpr", "--output", f, sch)
    t = open(f, encoding="utf-8").read()
    os.remove(f)
    out = {}
    for b in t[t.index("(nets"):].split("(net\n")[1:] or t[t.index("(nets"):].split("(net ")[1:]:
        n = re.search(r'\(name "([^"]+)"\)', b).group(1)
        for r, p in re.findall(r'\(node\s+\(ref "([^"]+)"\)\s+\(pin "([^"]+)"\)', b):
            out[(r, p)] = n
    return out


# --------------------------------------------------------------------------- scheda
STRATI = {"F": pcbnew.F_Cu, "1": pcbnew.In1_Cu, "2": pcbnew.In2_Cu, "B": pcbnew.B_Cu}
REGOLE = {"min_clearance": 0.15, "min_copper_edge_clearance": 0.3, "min_hole_clearance": 0.25, "min_hole_to_hole": 0.5,
          "min_silk_clearance": 0.0, "min_text_height": 0.8, "min_text_thickness": 0.12, "min_through_hole_diameter": 0.3,
          "min_track_width": 0.15, "min_via_annular_width": 0.13, "min_via_diameter": 0.56, "min_via_drill": 0.3,
          "solder_mask_to_copper_clearance": 0.0, "use_height_for_length_calcs": True}


def mm(v):
    return pcbnew.FromMM(float(v))


class Scheda:
    def __init__(self, nome, titolo, strati, ox, oy, pose, reti):
        """(ox, oy) = dove cade l'origine del progettista nel foglio KiCad."""
        self.nome, self.ox, self.oy, self.pose, self.reti = nome, ox, oy, pose, reti
        self.b = b = pcbnew.BOARD()
        b.SetCopperLayerCount(strati)
        for l in (pcbnew.In1_Cu, pcbnew.In2_Cu)[:strati - 2]:
            b.SetLayerType(l, pcbnew.LT_POWER)      # piani: lo sbroglio non ci mette segnali
        d = b.GetDesignSettings()
        d.SetBoardThickness(mm(1.6))
        d.SetAuxOrigin(self.k(0, 0))
        d.m_SolderMaskMargin = 0
        d.m_SolderMaskMinWidth = mm(0.0)
        t = b.GetTitleBlock()
        t.SetTitle(titolo); t.SetRevision(REV[nome]); t.SetDate(DATA); t.SetCompany("H-Buddy")
        self.net = {}
        for n in sorted(set(reti.values())):
            self.net[n] = pcbnew.NETINFO_ITEM(b, n)
            b.Add(self.net[n])
            self.net[n.lstrip("/")] = self.net[n]       # KiCad mette «/» davanti alle etichette locali
        self.fp = {}

    def k(self, x, y):
        return pcbnew.VECTOR2I(mm(self.ox + x), mm(self.oy - y))

    def da_k(self, v):
        return round(pcbnew.ToMM(v.x) - self.ox, 4), round(self.oy - pcbnew.ToMM(v.y), 4)

    # contorni
    def linea(self, p, q, strato=pcbnew.Edge_Cuts, w=0.1):
        s = pcbnew.PCB_SHAPE(self.b, pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(self.k(*p)); s.SetEnd(self.k(*q)); s.SetLayer(strato); s.SetWidth(mm(w)); self.b.Add(s)

    def arco(self, a, m, z, strato=pcbnew.Edge_Cuts, w=0.1):
        s = pcbnew.PCB_SHAPE(self.b, pcbnew.SHAPE_T_ARC)
        s.SetArcGeometry(self.k(*a), self.k(*m), self.k(*z)); s.SetLayer(strato); s.SetWidth(mm(w)); self.b.Add(s)

    def cerchio(self, x, y, r, n=3):
        """Archi, non un cerchio solo: alcuni programmi leggono male il cerchio chiuso."""
        q = [(x + r * math.cos(math.pi * k / n), y + r * math.sin(math.pi * k / n)) for k in range(2 * n)]
        for k in range(0, 2 * n, 2):
            self.arco(q[k], q[k + 1], q[(k + 2) % (2 * n)])

    def rettangolo_tondo(self, w, h, r):
        q = r * (1 - math.sqrt(.5))
        self.linea((r, 0), (w - r, 0)); self.linea((w, r), (w, h - r)); self.linea((w - r, h), (r, h)); self.linea((0, h - r), (0, r))
        self.arco((0, r), (q, q), (r, 0)); self.arco((w - r, 0), (w - q, q), (w, r))
        self.arco((w, h - r), (w - q, h - q), (w - r, h)); self.arco((r, h), (q, h - q), (0, h - r))

    # componenti
    def monta(self, dnp=()):
        for p in self.pose:
            lib, nome = p.pezzo.imp.split(":")
            f = pcbnew.FootprintLoad(PRETTY if lib == "altoparlante" else f"{KFP}/{lib}.pretty", nome)
            if f is None:
                raise SystemExit(f"impronta {p.pezzo.imp} non trovata")
            f.SetFPID(pcbnew.LIB_ID(lib, nome))
            f.SetReference(p.ref); f.SetValue(p.pezzo.valore)
            self.b.Add(f)
            f.SetPosition(self.k(p.x, p.y))
            if p.retro:
                f.Flip(self.k(p.x, p.y), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
            f.SetOrientationDegrees(p.rot)
            f.SetPath(pcbnew.KIID_PATH(f"/{uid(f'{self.nome}/{p.ref}')}"))
            mec = p.pezzo.classe == "Meccanico"
            f.SetExcludedFromBOM(mec); f.SetExcludedFromPosFiles(mec or p.ref in dnp); f.SetDNP(p.ref in dnp)
            for k, v in (("LCSC", p.pezzo.lcsc), ("MPN", p.pezzo.mpn), ("Marca", p.pezzo.marca)):
                if v:
                    f.SetField(k, v)
            for c in f.GetFields():
                c.SetVisible(False)
            for g in list(f.GraphicalItems()):      # niente doppioni di sigla sul disegno di montaggio
                if isinstance(g, pcbnew.PCB_TEXT) and g.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
                    f.Remove(g)
            for z in f.Pads():
                n = z.GetNumber()
                if n and z.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH and (p.ref, n) in self.reti:
                    z.SetNet(self.net[self.reti[(p.ref, n)]])
            self.fp[p.ref] = f

    def pad(self, ref, num, quale=0):
        z = [q for q in self.fp[ref].Pads() if q.GetNumber() == str(num)][quale]
        return self.da_k(z.GetPosition())

    # rame
    def pista(self, rete, strato, w, *punti, fissa=True):
        for p, q in zip(punti, punti[1:]):
            if math.dist(p, q) < 1e-4:
                continue
            t = pcbnew.PCB_TRACK(self.b)
            t.SetStart(self.k(*p)); t.SetEnd(self.k(*q)); t.SetWidth(mm(w)); t.SetLayer(STRATI[strato]); t.SetNet(self.net[rete]); t.SetLocked(fissa)
            self.b.Add(t)

    def via(self, rete, x, y, d=0.6, f=0.3, fissa=True):
        v = pcbnew.PCB_VIA(self.b)
        v.SetPosition(self.k(x, y)); v.SetWidth(mm(d)); v.SetDrill(mm(f)); v.SetNet(self.net[rete]); v.SetLocked(fissa)
        self.b.Add(v)

    def zona(self, nome, rete, strati, punti, prio=0, gioco=0.2, piena=False, minimo=0.2):
        z = pcbnew.ZONE(self.b)
        z.SetZoneName(nome); z.SetNet(self.net[rete])
        s = pcbnew.LSET()
        for l in strati:
            s.AddLayer(STRATI[l])
        z.SetLayerSet(s)
        z.SetAssignedPriority(prio); z.SetLocalClearance(mm(gioco)); z.SetMinThickness(mm(minimo))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if piena else pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(mm(0.25)); z.SetThermalReliefSpokeWidth(mm(0.35))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        z.Outline().NewOutline()
        for p in punti:
            z.Outline().Append(self.k(*p))
        self.b.Add(z)

    def piene(self, *refs):
        for r in refs:
            for p in self.fp[r].Pads():
                if p.GetNetname() == "GND":
                    p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)

    def vietata(self, nome, punti, strati, piste=True, vie=True, colate=True, parti=False):
        z = pcbnew.ZONE(self.b)
        z.SetIsRuleArea(True); z.SetZoneName(nome)
        s = pcbnew.LSET()
        for l in strati:
            s.AddLayer(STRATI[l])
        z.SetLayerSet(s)
        z.SetDoNotAllowZoneFills(colate); z.SetDoNotAllowTracks(piste); z.SetDoNotAllowVias(vie); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(parti)
        z.Outline().NewOutline()
        for p in punti:
            z.Outline().Append(self.k(*p))
        self.b.Add(z)

    def niente_vie_nelle_piazzole(self):
        """Solo per lo sbroglio: una via sotto lo stagno se lo porterebbe via."""
        for f in list(self.b.GetFootprints()):
            for p in f.Pads():
                if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
                    q, m = p.GetBoundingBox(), mm(.12 if min(p.GetSize().x, p.GetSize().y) > mm(.45) else 0)
                    a, b = self.da_k(pcbnew.VECTOR2I(q.GetLeft() + m, q.GetTop() + m)), self.da_k(pcbnew.VECTOR2I(q.GetRight() - m, q.GetBottom() - m))
                    self.vietata("via", [a, (b[0], a[1]), b, (a[0], b[1])], "FB", piste=False, colate=False)

    def scritta(self, t, x, y, h=1.0, w=None, rot=0, retro=False, centro=True):
        s = pcbnew.PCB_TEXT(self.b)
        s.SetText(t); s.SetLayer(pcbnew.B_SilkS if retro else pcbnew.F_SilkS)
        s.SetPosition(self.k(x, y)); s.SetTextSize(pcbnew.VECTOR2I(mm(h), mm(h))); s.SetTextThickness(mm(w or max(0.15, h * .15)))
        s.SetTextAngleDegrees(rot); s.SetMirrored(retro)
        if not centro:
            s.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
        self.b.Add(s)
        return s

    def sigle(self, contorno=None, lontano=4.5):
        """Mette le sigle dei componenti nel punto libero più vicino. Quelle senza posto restano solo sul disegno di montaggio."""
        from shapely.geometry import box
        from shapely.ops import unary_union
        occ = []

        def bb(o, m):
            r = o.GetBoundingBox()
            return box(pcbnew.ToMM(r.GetLeft()) - m, pcbnew.ToMM(r.GetTop()) - m, pcbnew.ToMM(r.GetRight()) + m, pcbnew.ToMM(r.GetBottom()) + m)
        corpi = {}
        for r, f in self.fp.items():
            for z in f.Pads():
                if z.GetLayerSet().Contains(pcbnew.F_Mask) or z.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
                    occ.append(bb(z, .15))
            for g in f.GraphicalItems():
                if g.GetLayer() in (pcbnew.F_SilkS, pcbnew.Edge_Cuts):
                    occ.append(bb(g, .15))
                if g.GetLayer() == pcbnew.F_Fab and not f.IsFlipped():
                    corpi[r] = corpi[r].union(bb(g, 0)) if r in corpi else bb(g, 0)
        corpi = {r: c.envelope for r, c in corpi.items()}
        for d in self.b.GetDrawings():
            if d.GetLayer() == pcbnew.F_SilkS:
                occ.append(bb(d, .15))
        for t in self.b.GetTracks():
            if isinstance(t, pcbnew.PCB_VIA):
                occ.append(bb(t, -.1))
        senza = []
        griglia = sorted(((i * .25, j * .25) for i in range(-22, 23) for j in range(-22, 23) if math.hypot(i, j) * .25 < lontano), key=lambda p: math.hypot(*p))
        for p in sorted(self.pose, key=lambda p: (p.ref[0] in "RC", p.ref)):
            if p.pezzo.classe == "Meccanico" or p.retro:
                continue
            f, t = self.fp[p.ref], self.fp[p.ref].Reference()
            t.SetLayer(pcbnew.F_SilkS); t.SetVisible(True)
            t.SetTextSize(pcbnew.VECTOR2I(mm(.8), mm(.8))); t.SetTextThickness(mm(.13))
            pieno = unary_union(occ + [c for r, c in corpi.items() if r != p.ref])
            grande = corpi[p.ref].area > 40
            messo = False
            for dx, dy in griglia:
                if not grande and corpi[p.ref].contains(box(pcbnew.ToMM(f.GetPosition().x) + dx - .01, pcbnew.ToMM(f.GetPosition().y) + dy - .01,
                                                          pcbnew.ToMM(f.GetPosition().x) + dx + .01, pcbnew.ToMM(f.GetPosition().y) + dy + .01)):
                    continue
                for a in (0, 90):
                    t.SetTextAngleDegrees(a); t.SetPosition(f.GetPosition() + pcbnew.VECTOR2I(mm(dx), mm(dy)))
                    q = bb(t, .03)
                    if not q.intersects(pieno) and (contorno is None or contorno.contains(q)) and (grande or not q.intersects(corpi[p.ref])):
                        occ.append(q); messo = True
                        break
                if messo:
                    break
            if not messo:
                t.SetVisible(False); senza.append(p.ref)
        return senza

    def riempi(self):
        self.b.BuildConnectivity()
        pcbnew.ZONE_FILLER(self.b).Fill(self.b.Zones())

    def pota(self):
        """Toglie le via di massa aggiunte che non toccano rame di massa su tutte e due le facce."""
        b, via = self.b, []
        zone = [z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == "GND"]
        for t in b.GetTracks():
            if isinstance(t, pcbnew.PCB_VIA) and t.GetNetname() == "GND" and not t.IsLocked():
                for l in (pcbnew.F_Cu, pcbnew.B_Cu):
                    if not any(z.IsOnLayer(l) and z.GetFilledPolysList(l).Contains(t.GetPosition()) for z in zone) and \
                       not any(q is not t and not isinstance(q, pcbnew.PCB_VIA) and q.IsOnLayer(l) and q.HitTest(t.GetPosition()) for q in b.GetTracks()):
                        via.append(t)
                        break
        for t in via:
            b.Remove(t)
        if via:
            self.riempi()
        return len(via)

    def salva(self, cartella, stratigrafia=None):
        f = os.path.join(cartella, f"{self.nome}.kicad_pcb")
        pcbnew.SaveBoard(f, self.b)
        if stratigrafia:
            t = open(f, encoding="utf-8").read()
            t = re.sub(r'\n\t\t\(stackup[\s\S]*?\n\t\t\)', '', t)
            t = t.replace("\t(setup\n", "\t(setup\n" + stratigrafia, 1)
            open(f, "w", encoding="utf-8").write(t)
        return f


def stratigrafia(strati):
    """strati = [(nome, tipo, spessore, materiale, epsilon)] dall'alto al basso."""
    r = ['\t\t(stackup', '\t\t\t(layer "F.SilkS" (type "Top Silk Screen") (color "White"))']
    for i, (n, tipo, sp, mat, er) in enumerate(strati):
        if tipo == "copper":
            r.append(f'\t\t\t(layer "{n}" (type "copper") (thickness {sp}))')
        elif tipo.endswith("Mask"):
            r.append(f'\t\t\t(layer "{n}" (type "{tipo}") (color "Green") (thickness {sp}))')
        else:
            r.append(f'\t\t\t(layer "{n}" (type "{tipo}") (thickness {sp}) (material "{mat}") (epsilon_r {er}) (loss_tangent 0.02))')
    r += ['\t\t\t(layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))', '\t\t\t(copper_finish "ENIG")', '\t\t\t(dielectric_constraints no)', '\t\t)']
    return "\n".join(r) + "\n"


def progetto(cartella, nome, classi, assegna, regole):
    """File .kicad_pro con le regole di fabbricazione e le classi di rete, più le tabelle delle librerie."""
    base = {"bus_width": 12, "diff_pair_gap": 0.2, "diff_pair_via_gap": 0.25, "diff_pair_width": 0.2, "line_style": 0, "microvia_diameter": 0.3,
            "microvia_drill": 0.1, "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)", "wire_width": 6,
            "via_diameter": 0.6, "via_drill": 0.3}
    cl = [{**base, "name": n, "priority": 2147483647 if n == "Default" else i, "clearance": g, "track_width": w} for i, (n, g, w) in enumerate(classi)]
    with open(os.path.join(cartella, f"{nome}.kicad_pro"), "w", encoding="utf-8") as f:
        json.dump({"board": {"design_settings": {"rules": {**REGOLE, **regole}}}, "meta": {"filename": f"{nome}.kicad_pro", "version": 3},
                   "net_settings": {"classes": cl, "meta": {"version": 4}, "netclass_patterns": [{"netclass": c, "pattern": p if p in Schema.ALIM else "/" + p} for p, c in assegna]}},
                  f, indent=2)
        f.write("\n")
    for tab, est, dir_, tipo in (("sym", "kicad_sym", "${KICAD10_SYMBOL_DIR}", "sym_lib_table"), ("fp", "pretty", "${KICAD10_FOOTPRINT_DIR}", "fp_lib_table")):
        usate = {"altoparlante"}
        src = open(os.path.join(cartella, f"{nome}.kicad_sch"), encoding="utf-8").read()
        usate |= set(re.findall(r'\(lib_id "([^":]+):', src)) if tab == "sym" else {i.split(":")[0] for i in re.findall(r'"Footprint" "([^"]+)"', src)}
        with open(os.path.join(cartella, f"{tab}-lib-table"), "w", encoding="utf-8") as f:
            f.write(f"({tipo}\n  (version 7)\n" + "".join(
                f'  (lib (name "{l}")(type "KiCad")(uri "{"${KIPRJMOD}/../libreria" if l == "altoparlante" else dir_}/{l}.{est}")(options "")(descr ""))\n'
                for l in sorted(usate)) + ")\n")


# --------------------------------------------------------------------------- sbroglio
def sbroglia(scheda, cartella, passate=60):
    """Fa collegare le reti rimaste a Freerouting e restituisce piste e via nelle coordinate del progettista."""
    jar = os.environ.get("FREEROUTING_JAR")
    if not jar:
        raise SystemExit("Per rifare lo sbroglio: FREEROUTING_JAR=/percorso/freerouting-2.6.0.jar python3 genera.py --sbroglia")
    dsn, ses = os.path.join(cartella, "tmp.dsn"), os.path.join(cartella, "tmp.ses")
    prima = {t.m_Uuid.AsString() for t in scheda.b.GetTracks()}
    if not pcbnew.ExportSpecctraDSN(scheda.b, dsn):
        raise SystemExit("esportazione DSN non riuscita")
    r = subprocess.run(["java", "-jar", jar, "-de", dsn, "-do", ses, "-mp", str(passate), "-mt", "1", "--gui.enabled=false"], capture_output=True, text=True, cwd="/tmp")
    print("\n".join(r.stdout.splitlines()[-6:]))
    if not os.path.exists(ses):
        raise SystemExit(r.stdout + r.stderr)
    if not pcbnew.ImportSpecctraSES(scheda.b, ses):
        raise SystemExit("importazione SES non riuscita")
    os.remove(dsn); os.remove(ses)
    out = []
    nomi = {v: k for k, v in STRATI.items()}
    fisse = [t for t in scheda.b.GetTracks() if t.m_Uuid.AsString() in prima]
    for t in scheda.b.GetTracks():
        if t.m_Uuid.AsString() in prima:
            continue
        if isinstance(t, pcbnew.PCB_VIA):
            p = scheda.da_k(t.GetPosition())
            if not any(isinstance(q, pcbnew.PCB_VIA) and math.dist(p, scheda.da_k(q.GetPosition())) < .01 for q in fisse):
                out.append(["v", t.GetNetname(), *p])
        else:
            a, z = scheda.da_k(t.GetStart()), scheda.da_k(t.GetEnd())
            out.append(["p", t.GetNetname(), nomi[t.GetLayer()], round(pcbnew.ToMM(t.GetWidth()), 3), *a, *z])
    return sorted(out, key=str)


def vie_aggiunte(scheda, tracce):
    """Le vie di massa messe dopo lo sbroglio, nel formato di applica()."""
    note = [(t[2], t[3]) for t in tracce if t[0] == "v" and t[1] == "GND"]
    p = [scheda.da_k(t.GetPosition()) for t in scheda.b.GetTracks() if isinstance(t, pcbnew.PCB_VIA) and t.GetNetname() == "GND" and not t.IsLocked()]
    return sorted(["c", "GND", *q] for q in p if not any(math.dist(q, n) < .01 for n in note))


def applica(scheda, tracce):
    for t in tracce:
        if t[0] in "vc":        # c = via di massa aggiunta dopo lo sbroglio
            scheda.via(t[1], t[2], t[3], fissa=False)
        else:
            scheda.pista(t[1], t[2], t[3], (t[4], t[5]), (t[6], t[7]), fissa=False)


# --------------------------------------------------------------------------- verifiche KiCad e produzione
def erc_drc(sch, pcb):
    out = {}
    for nome, cmd in (("erc", ["kicad-cli", "sch", "erc", "--severity-all", "--format", "json"]),
                      ("drc", ["kicad-cli", "pcb", "drc", "--schematic-parity", "--severity-all", "--format", "json"])):
        f = f"{sch}.{nome}.json"
        esegui(*cmd, "--output", f, sch if nome == "erc" else pcb)
        d = json.load(open(f))
        os.remove(f)
        out[nome] = [v for s in d["sheets"] for v in s["violations"]] if nome == "erc" else d["violations"] + d["unconnected_items"] + d["schematic_parity"]
    return out


def stampa_violazioni(v, n=40):
    for x in v[:n]:
        print(f"  [{x['severity']}] {x['type']}: {x['description'][:110]}")
        for i in x.get("items", [])[:2]:
            print(f"      {i.get('description', '')[:100]} @ {i['pos']['x']:.2f}, {i['pos']['y']:.2f}")


def gerber(pcb, dest, strati):
    tmp = os.path.join(dest, "gerber")
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    rame = ["F.Cu", "In1.Cu", "In2.Cu", "B.Cu"] if strati == 4 else ["F.Cu", "B.Cu"]
    esegui("kicad-cli", "pcb", "export", "gerbers", "--output", tmp + "/", "--layers",
           ",".join(rame + ["F.Paste", "B.Paste", "F.SilkS", "B.SilkS", "F.Mask", "B.Mask", "Edge.Cuts"]),
           "--subtract-soldermask", "--use-drill-file-origin", "--no-x2", "--no-netlist", "--check-zones", pcb)
    esegui("kicad-cli", "pcb", "export", "drill", "--output", tmp + "/", "--format", "excellon", "--drill-origin", "plot",
           "--excellon-units", "mm", "--excellon-separate-th", "--excellon-oval-format", "alternate", pcb)
    with zipfile.ZipFile(os.path.join(dest, "gerber.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for n in sorted(os.listdir(tmp)):
            i = zipfile.ZipInfo(n, (2026, 12, 30, 12, 0, 0))
            i.compress_type, i.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            z.writestr(i, open(os.path.join(tmp, n), "rb").read())


def _naturale(r):
    m = re.match(r"([A-Z]+)(\d+)", r)
    return m.group(1), int(m.group(2))


def distinta(scheda, dest, fuori_jlc=(), dnp=()):
    """BOM e CPL per i due produttori. JLCPCB: rotazione e centro ricavati dal confronto con la sua impronta (rotazioni.py);
    senza i dati di JLCPCB il loro CPL non si tocca."""
    import rotazioni
    righe = {}
    for p in sorted(scheda.pose, key=lambda p: _naturale(p.ref)):
        if p.pezzo.classe != "Meccanico" and p.ref not in dnp:
            righe.setdefault(p.pezzo, []).append(p)
    with open(f"{dest}/bom_jlcpcb.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "JLCPCB Part #", "Manufacturer Part #", "Quantity"])
        for z, pp in righe.items():
            q = [p.ref for p in pp if p.ref not in fuori_jlc]
            if q:
                w.writerow([z.valore, ",".join(q), z.imp.split(":")[1], z.lcsc, z.mpn, len(q)])
    with open(f"{dest}/bom_pcbway.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Item #", "Designator", "Qty", "Manufacturer", "Mfg Part #", "Description / Value", "Package/Footprint", "Type", "Your Instructions / Notes"])
        for i, (z, pp) in enumerate(righe.items(), 1):
            w.writerow([i, ",".join(p.ref for p in pp), len(pp), z.marca, z.mpn, z.valore, z.imp.split(":")[1], "Thru-Hole" if z.tht else "SMD",
                        f"LCSC {z.lcsc}" + ("; mount on the side WITHOUT the other parts" if any(p.retro for p in pp) else "")])
    posati = [p for pp in righe.values() for p in pp]
    with open(f"{dest}/cpl_pcbway.csv", "w", newline="") as fp:
        w = csv.writer(fp)
        w.writerow(["Designator", "Mid X (mm)", "Mid Y (mm)", "Layer", "Rotation"])
        for p in posati:
            w.writerow([p.ref, f"{p.x:.3f}", f"{p.y:.3f}", "Bottom" if p.retro else "Top", f"{p.rot % 360:g}"])
    if rotazioni.J is not None:
        with open(f"{dest}/cpl_jlcpcb.csv", "w", newline="") as fj:
            j = csv.writer(fj)
            j.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
            for p in posati:
                if p.ref not in fuori_jlc:
                    x, y, r = rotazioni.correzione(p)
                    j.writerow([p.ref, f"{x:.3f}mm", f"{y:.3f}mm", "Bottom" if p.retro else "Top", f"{r:g}"])
    return righe
