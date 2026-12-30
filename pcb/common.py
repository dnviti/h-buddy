"""Tools shared by the two boards: local library, schematic, board, routing, production files.

Designer coordinates: millimetres, x to the right, y UP, origin at the bottom left corner (main board)
or at the centre (control board). In KiCad y points down: the conversion happens only in Board.k().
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

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(HERE, "library")
PRETTY = os.path.join(LIB, "h-buddy.pretty")
SYMBOLS = os.path.join(LIB, "h-buddy.kicad_sym")
KSYM, KFP = "/usr/share/kicad/symbols", "/usr/share/kicad/footprints"
DATE, REV = "2026-12-30", {"main": "1.2", "control": "1.1"}
NS = uuid.UUID("a17045a2-5e31-4d53-8d50-736d64763130")
G = 2.54
MARGIN = 4      # margin of the schematic sheet, in grid steps


def uid(seed):
    return str(uuid.uuid5(NS, seed))


def execute(*cmd, **k):
    r = subprocess.run(cmd, capture_output=True, text=True, **k)
    if r.returncode:
        raise SystemExit(f"{' '.join(cmd)}\n{r.stdout}\n{r.stderr}")
    return r.stdout


@dataclass(frozen=True)
class Part:
    """One BOM line. symbol/footprint = KiCad symbol and footprint ("lib:name"); height = height above the board."""
    value: str
    mpn: str = ""
    maker: str = ""
    lcsc: str = ""
    symbol: str = ""
    footprint: str = ""
    height: float = 0.0
    price: float = 0.0      # dollars each, read on JLCPCB on 30 December 2026 (small quantities)
    category: str = ""         # Basic / Extended / Mechanical
    tht: bool = False


@dataclass
class Placement:
    ref: str
    part: Part
    x: float
    y: float
    rot: float = 0.0
    back: bool = False


# --------------------------------------------------------------------------- symbols
def _block(text, name):
    m = re.search(rf'^\t\(symbol "{re.escape(name)}"\n[\s\S]*?^\t\)', text, re.M)
    if not m:
        raise KeyError(name)
    return m.group(0)


def symbol_text(lid):
    """Text of the symbol "lib:name" ready for lib_symbols, with any "extends" already resolved."""
    lib, name = lid.split(":")
    t = open(SYMBOLS if lib == "h-buddy" else f"{KSYM}/{lib}.kicad_sym", encoding="utf-8").read()
    b = _block(t, name)
    m = re.search(r'^\t\t\(extends "([^"]+)"\)\n', b, re.M)
    if m:
        parent = m.group(1)
        pb = _block(t, parent)
        head = re.match(r'[^\n]*\n([\s\S]*?)(?=^\t\t\((?:property|symbol) )', pb, re.M).group(1)
        bodies = re.findall(rf'^\t\t\(symbol "{re.escape(parent)}_\d+_\d+"[\s\S]*?^\t\t\)', pb, re.M)
        own = set(re.findall(r'^\t\t\((\w+)', b, re.M)) - {"property"}
        head = "\n".join(r for r in head.splitlines() if (re.match(r'\t\t\((\w+)', r) or [0, ""])[1] not in own)
        inner = "\n".join(r for r in b.splitlines()[1:-1] if "(extends " not in r)
        bodies = "\n".join(c.replace(f'(symbol "{parent}_', f'(symbol "{name}_', 1) for c in bodies)
        b = f'\t(symbol "{name}"\n{head}\n{inner}\n{bodies}\n\t)'
    return b.replace(f'(symbol "{name}"', f'(symbol "{lid}"', 1)


def pins_of(text):
    """number -> (x, y, angle, type) in symbol coordinates (y up)."""
    out = {}
    for m in re.finditer(r'\(pin (\w+) \w+\s+\(at ([-\d.]+) ([-\d.]+) ([-\d.]+)\)[\s\S]*?\(number "([^"]+)"', text):
        out.setdefault(m.group(5), (float(m.group(2)), float(m.group(3)), int(float(m.group(4))), m.group(1)))
    return out


def box_symbol(name, prefix, footprint, datasheet, descr, pins, half_w, top, bottom):
    """Rectangular symbol. pins = [(type, x, y, angle, name, number, hidden)]."""
    e = "(effects (font (size 1.27 1.27))"
    r = [f'\t(symbol "{name}"', '\t\t(pin_names (offset 1.016))', '\t\t(exclude_from_sim no)', '\t\t(in_bom yes)', '\t\t(on_board yes)',
         f'\t\t(property "Reference" "{prefix}" (at {-half_w} {top + 1.5} 0) {e} (justify left)))',
         f'\t\t(property "Value" "{name}" (at {-half_w} {bottom - 1.5} 0) {e} (justify left)))',
         f'\t\t(property "Footprint" "{footprint}" (at 0 0 0) {e} (hide yes)))',
         f'\t\t(property "Datasheet" "{datasheet}" (at 0 0 0) {e} (hide yes)))',
         f'\t\t(property "Description" "{descr}" (at 0 0 0) {e} (hide yes)))',
         f'\t\t(symbol "{name}_0_1"',
         f'\t\t\t(rectangle (start {-half_w} {top}) (end {half_w} {bottom}) (stroke (width 0.254) (type default)) (fill (type background)))',
         '\t\t)', f'\t\t(symbol "{name}_1_1"']
    for kind, x, y, a, n, num, hidden in pins:
        r.append(f'\t\t\t(pin {kind} line (at {x} {y} {a}) (length 2.54){" (hide yes)" if hidden else ""}\n'
                 f'\t\t\t\t(name "{n}" {e}))\n\t\t\t\t(number "{num}" {e}))\n\t\t\t)')
    return "\n".join(r + ['\t\t)', '\t)'])


# --------------------------------------------------------------------------- schematic
class Schematic:
    POWER = {"GND": "GND", "+3V3": "+3V3", "+5V": "+5V", "VBUS": "VBUS"}

    def __init__(self, name, title, comments):
        self.name, self.title, self.comments = name, title, comments
        self.root = uid(f"{name}/root")
        self.body, self.lib, self.pin, self.n, self.np = [], {}, {}, 0, 0

    def _u(self, t):
        self.n += 1
        return uid(f"{self.name}/{t}/{self.n}")

    def _use(self, lid):
        if lid not in self.lib:
            self.lib[lid] = symbol_text(lid)
            self.pin[lid] = pins_of(self.lib[lid])
        return self.pin[lid]

    def wire(self, *p):
        for (x1, y1), (x2, y2) in zip(p, p[1:]):
            if abs(x1 - x2) + abs(y1 - y2) > 1e-4:
                self.body.append(f'\t(wire (pts (xy {x1:.2f} {y1:.2f}) (xy {x2:.2f} {y2:.2f})) (stroke (width 0) (type default)) (uuid "{self._u("w")}"))')

    def _power(self, kind, x, y, rot):
        self.np += 1
        lid, ref = f"power:{kind}", f"#{'FLG' if kind == 'PWR_FLAG' else 'PWR'}{self.np:03d}"
        self._use(lid)
        dx, dy = {0: (0, 4.2 if kind == "GND" else -4.0), 90: (-4.6, 0) if kind != "GND" else (4.6, 0),
                  180: (0, -4.0 if kind == "GND" else 4.2), 270: (4.6, 0) if kind != "GND" else (-4.6, 0)}[rot]
        hidden = " (hide yes)" if kind == "PWR_FLAG" else ""
        self.body.append(
            f'\t(symbol (lib_id "{lid}") (at {x:.2f} {y:.2f} {rot}) (unit 1)\n\t\t(exclude_from_sim no) (in_bom no) (on_board no) (dnp no)\n'
            f'\t\t(uuid "{self._u(ref)}")\n'
            f'\t\t(property "Reference" "{ref}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1 1))) (hide yes))\n'
            f'\t\t(property "Value" "{kind}" (at {x + dx:.2f} {y + dy:.2f} 0) (effects (font (size 1 1))){hidden})\n'
            f'\t\t(property "Footprint" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27))) (hide yes))\n'
            f'\t\t(property "Datasheet" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27))) (hide yes))\n'
            f'\t\t(instances (project "{self.name}" (path "/{self.root}" (reference "{ref}") (unit 1))))\n\t)')

    def _end(self, net, x, y, dx, dy, length, labels=False):
        """From the pin at (x, y) a wire leaves towards (dx, dy) and ends in a power symbol or in a label."""
        x2, y2 = round(x + dx * length, 4), round(y + dy * length, 4)
        self.wire((x, y), (x2, y2))
        if net in self.POWER and not labels:
            down = {(0, 1): 0, (1, 0): 90, (0, -1): 180, (-1, 0): 270}[(dx, dy)]
            self._power(net, x2, y2, down if net == "GND" else (down + 180) % 360)
        else:
            rot = {(1, 0): 0, (0, -1): 90, (-1, 0): 180, (0, 1): 270}[(dx, dy)]
            g = "left" if rot in (0, 90) else "right"
            kind = "global_label" if net in self.POWER else "label"
            shape, g = (" (shape passive)", g) if net in self.POWER else ("", g + " bottom")
            self.body.append(f'\t({kind} "{net}"{shape} (at {x2:.2f} {y2:.2f} {rot}) (effects (font (size 1.15 1.15)) (justify {g})) (uuid "{self._u("l")}"))')

    def flag(self, net, gx, gy):
        x, y = (gx + MARGIN) * G, (gy + MARGIN) * G
        self._power("PWR_FLAG", x, y, 0)
        self._end(net, x, y, *((0, 1) if net == "GND" else (1, 0)), G)

    def place(self, ref, part, gx, gy, nets, rot=0, mirror="", length=1, ref_pos=None, val_pos=None, dnp=False, labels=False):
        """gx, gy in steps of 2.54. nets = {number: net | None}; missing pins are "not connected"."""
        pin, x, y = self._use(part.symbol), round((gx + MARGIN) * G, 4), round((gy + MARGIN) * G, 4)
        c, s = round(math.cos(math.radians(rot))), round(math.sin(math.radians(rot)))
        ref_pos, val_pos = ref_pos or (2.2, -1.0), val_pos or (2.2, 1.2)
        mechanical = part.category == "Mechanical"
        fields = "".join(f'\t\t(property "{k}" "{v}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1 1))) (hide yes))\n'
                       for k, v in (("LCSC", part.lcsc), ("MPN", part.mpn), ("Manufacturer", part.maker)) if v)
        self.body.append(
            f'\t(symbol (lib_id "{part.symbol}") (at {x:.2f} {y:.2f} {rot}){f" (mirror {mirror})" if mirror else ""} (unit 1)\n'
            f'\t\t(exclude_from_sim no) (in_bom {"no" if mechanical else "yes"}) (on_board yes) (dnp {"yes" if dnp else "no"})\n'
            f'\t\t(uuid "{uid(f"{self.name}/{ref}")}")\n'
            f'\t\t(property "Reference" "{ref}" (at {x + ref_pos[0]:.2f} {y + ref_pos[1]:.2f} {rot % 180}) (effects (font (size 1.15 1.15)) (justify left)))\n'
            f'\t\t(property "Value" "{part.value}" (at {x + val_pos[0]:.2f} {y + val_pos[1]:.2f} {rot % 180}) (effects (font (size 1.0 1.0)) (justify left)))\n'
            f'\t\t(property "Footprint" "{part.footprint}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27))) (hide yes))\n'
            f'\t\t(property "Datasheet" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27))) (hide yes))\n{fields}'
            f'\t\t(instances (project "{self.name}" (path "/{self.root}" (reference "{ref}") (unit 1))))\n\t)')
        missing = set(nets) - set(pin)
        if missing:
            raise SystemExit(f"{ref}: pins that do not exist {missing}")
        done = {}
        for num, (px, py, a, kind) in pin.items():
            rx, ry = px * c - py * s, px * s + py * c
            vx, vy = -round(math.cos(math.radians(a))), -round(math.sin(math.radians(a)))     # outwards
            wx, wy = vx * c - vy * s, vx * s + vy * c
            if mirror == "x":
                ry, wy = -ry, -wy
            elif mirror == "y":
                rx, wx = -rx, -wx
            p = (round(x + rx, 4), round(y - ry, 4))
            net = nets.get(num)
            if p in done:
                if done[p] != net:
                    raise SystemExit(f"{ref}.{num}: overlapping pins with different nets {done[p]} / {net}")
                continue
            done[p] = net
            if net is None:
                if kind != "no_connect":
                    self.body.append(f'\t(no_connect (at {p[0]:.2f} {p[1]:.2f}) (uuid "{self._u("nc")}"))')
            else:
                self._end(net, *p, wx, -wy, (length + (3 if labels and net not in self.POWER else 0)) * G, labels)

    def frame(self, title, gx1, gy1, gx2, gy2, note=()):
        self.body.append(f'\t(rectangle (start {(gx1 + MARGIN) * G:.2f} {(gy1 + MARGIN) * G:.2f}) (end {(gx2 + MARGIN) * G:.2f} {(gy2 + MARGIN) * G:.2f}) (stroke (width 0.18) (type dash) (color 60 95 145 1)) (fill (type none)) (uuid "{self._u("r")}"))')
        self.text(title, gx1 + .8, gy1 + 1.3, 1.6, True)
        for i, n in enumerate(note):
            self.text(n, gx1 + .8, gy2 - 0.9 * (len(note) - i) + 0.1, 1.15)

    def text(self, t, gx, gy, size, bold=False):
        t = t.replace('"', "''")
        self.body.append(f'\t(text "{t}" (exclude_from_sim no) (at {(gx + MARGIN) * G:.2f} {(gy + MARGIN) * G:.2f} 0) (effects (font (size {size} {size}){" bold" if bold else ""}) (justify left)) (uuid "{self._u("t")}"))')

    def save(self, folder):
        f = os.path.join(folder, f"{self.name}.kicad_sch")
        with open(f, "w", encoding="utf-8") as h:
            h.write("\n".join(['(kicad_sch', '\t(version 20250114)', '\t(generator "eeschema")', '\t(generator_version "10.0")',
                               f'\t(uuid "{self.root}")', '\t(paper "User" 447.04 330.2)', '\t(title_block', f'\t\t(title "{self.title}")',
                               f'\t\t(date "{DATE}")', f'\t\t(rev "{REV[self.name]}")', '\t\t(company "H-Buddy")',
                               *(f'\t\t(comment {i} "{c}")' for i, c in enumerate(self.comments, 1)), '\t)',
                               '\t(lib_symbols', *self.lib.values(), '\t)', *self.body,
                               '\t(sheet_instances\n\t\t(path "/" (page "1"))\n\t)', ')']) + "\n")
        return f


def nets_from_schematic(sch):
    """(ref, pin) -> net, read from the netlist that KiCad compiles."""
    f = sch + ".net"
    execute("kicad-cli", "sch", "export", "netlist", "--format", "kicadsexpr", "--output", f, sch)
    t = open(f, encoding="utf-8").read()
    os.remove(f)
    out = {}
    for b in t[t.index("(nets"):].split("(net\n")[1:] or t[t.index("(nets"):].split("(net ")[1:]:
        n = re.search(r'\(name "([^"]+)"\)', b).group(1)
        for r, p in re.findall(r'\(node\s+\(ref "([^"]+)"\)\s+\(pin "([^"]+)"\)', b):
            out[(r, p)] = n
    return out


# --------------------------------------------------------------------------- board
LAYERS = {"F": pcbnew.F_Cu, "1": pcbnew.In1_Cu, "2": pcbnew.In2_Cu, "B": pcbnew.B_Cu}
RULES = {"min_clearance": 0.15, "min_copper_edge_clearance": 0.3, "min_hole_clearance": 0.25, "min_hole_to_hole": 0.5,
          "min_silk_clearance": 0.0, "min_text_height": 0.8, "min_text_thickness": 0.12, "min_through_hole_diameter": 0.3,
          "min_track_width": 0.15, "min_via_annular_width": 0.13, "min_via_diameter": 0.56, "min_via_drill": 0.3,
          "solder_mask_to_copper_clearance": 0.0, "use_height_for_length_calcs": True}


def mm(v):
    return pcbnew.FromMM(float(v))


class Board:
    def __init__(self, name, title, layers, ox, oy, placements, nets):
        """(ox, oy) = where the designer's origin falls on the KiCad sheet."""
        self.name, self.ox, self.oy, self.placements, self.nets = name, ox, oy, placements, nets
        self.b = b = pcbnew.BOARD()
        b.SetCopperLayerCount(layers)
        for l in (pcbnew.In1_Cu, pcbnew.In2_Cu)[:layers - 2]:
            b.SetLayerType(l, pcbnew.LT_POWER)      # planes: the router puts no signals there
        d = b.GetDesignSettings()
        d.SetBoardThickness(mm(1.6))
        d.SetAuxOrigin(self.k(0, 0))
        d.m_SolderMaskMargin = 0
        d.m_SolderMaskMinWidth = mm(0.0)
        t = b.GetTitleBlock()
        t.SetTitle(title); t.SetRevision(REV[name]); t.SetDate(DATE); t.SetCompany("H-Buddy")
        self.net = {}
        for n in sorted(set(nets.values())):
            self.net[n] = pcbnew.NETINFO_ITEM(b, n)
            b.Add(self.net[n])
            self.net[n.lstrip("/")] = self.net[n]       # KiCad puts "/" in front of local labels
        self.fp = {}

    def k(self, x, y):
        return pcbnew.VECTOR2I(mm(self.ox + x), mm(self.oy - y))

    def from_k(self, v):
        return round(pcbnew.ToMM(v.x) - self.ox, 4), round(self.oy - pcbnew.ToMM(v.y), 4)

    # outlines
    def line(self, p, q, layer=pcbnew.Edge_Cuts, w=0.1):
        s = pcbnew.PCB_SHAPE(self.b, pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(self.k(*p)); s.SetEnd(self.k(*q)); s.SetLayer(layer); s.SetWidth(mm(w)); self.b.Add(s)

    def arc(self, a, m, z, layer=pcbnew.Edge_Cuts, w=0.1):
        s = pcbnew.PCB_SHAPE(self.b, pcbnew.SHAPE_T_ARC)
        s.SetArcGeometry(self.k(*a), self.k(*m), self.k(*z)); s.SetLayer(layer); s.SetWidth(mm(w)); self.b.Add(s)

    def circle(self, x, y, r, n=3):
        """Arcs, not a single circle: some programs misread a closed circle."""
        q = [(x + r * math.cos(math.pi * k / n), y + r * math.sin(math.pi * k / n)) for k in range(2 * n)]
        for k in range(0, 2 * n, 2):
            self.arc(q[k], q[k + 1], q[(k + 2) % (2 * n)])

    def rounded_rectangle(self, w, h, r):
        q = r * (1 - math.sqrt(.5))
        self.line((r, 0), (w - r, 0)); self.line((w, r), (w, h - r)); self.line((w - r, h), (r, h)); self.line((0, h - r), (0, r))
        self.arc((0, r), (q, q), (r, 0)); self.arc((w - r, 0), (w - q, q), (w, r))
        self.arc((w, h - r), (w - q, h - q), (w - r, h)); self.arc((r, h), (q, h - q), (0, h - r))

    # components
    def mount(self, dnp=()):
        for p in self.placements:
            lib, name = p.part.footprint.split(":")
            f = pcbnew.FootprintLoad(PRETTY if lib == "h-buddy" else f"{KFP}/{lib}.pretty", name)
            if f is None:
                raise SystemExit(f"footprint {p.part.footprint} not found")
            f.SetFPID(pcbnew.LIB_ID(lib, name))
            f.SetReference(p.ref); f.SetValue(p.part.value)
            self.b.Add(f)
            f.SetPosition(self.k(p.x, p.y))
            if p.back:
                f.Flip(self.k(p.x, p.y), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
            f.SetOrientationDegrees(p.rot)
            f.SetPath(pcbnew.KIID_PATH(f"/{uid(f'{self.name}/{p.ref}')}"))
            mechanical = p.part.category == "Mechanical"
            f.SetExcludedFromBOM(mechanical); f.SetExcludedFromPosFiles(mechanical or p.ref in dnp); f.SetDNP(p.ref in dnp)
            for k, v in (("LCSC", p.part.lcsc), ("MPN", p.part.mpn), ("Manufacturer", p.part.maker)):
                if v:
                    f.SetField(k, v)
            for c in f.GetFields():
                c.SetVisible(False)
            for g in list(f.GraphicalItems()):      # no duplicate references on the assembly drawing
                if isinstance(g, pcbnew.PCB_TEXT) and g.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
                    f.Remove(g)
            for z in f.Pads():
                n = z.GetNumber()
                if n and z.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH and (p.ref, n) in self.nets:
                    z.SetNet(self.net[self.nets[(p.ref, n)]])
            self.fp[p.ref] = f

    def pad(self, ref, num, which=0):
        z = [q for q in self.fp[ref].Pads() if q.GetNumber() == str(num)][which]
        return self.from_k(z.GetPosition())

    # copper
    def track(self, net, layer, w, *points, locked=True):
        for p, q in zip(points, points[1:]):
            if math.dist(p, q) < 1e-4:
                continue
            t = pcbnew.PCB_TRACK(self.b)
            t.SetStart(self.k(*p)); t.SetEnd(self.k(*q)); t.SetWidth(mm(w)); t.SetLayer(LAYERS[layer]); t.SetNet(self.net[net]); t.SetLocked(locked)
            self.b.Add(t)

    def via(self, net, x, y, d=0.6, f=0.3, locked=True):
        v = pcbnew.PCB_VIA(self.b)
        v.SetPosition(self.k(x, y)); v.SetWidth(mm(d)); v.SetDrill(mm(f)); v.SetNet(self.net[net]); v.SetLocked(locked)
        self.b.Add(v)

    def zone(self, name, net, layers, points, prio=0, gap=0.2, solid=False, minimum=0.2):
        z = pcbnew.ZONE(self.b)
        z.SetZoneName(name); z.SetNet(self.net[net])
        s = pcbnew.LSET()
        for l in layers:
            s.AddLayer(LAYERS[l])
        z.SetLayerSet(s)
        z.SetAssignedPriority(prio); z.SetLocalClearance(mm(gap)); z.SetMinThickness(mm(minimum))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if solid else pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(mm(0.25)); z.SetThermalReliefSpokeWidth(mm(0.35))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        z.Outline().NewOutline()
        for p in points:
            z.Outline().Append(self.k(*p))
        self.b.Add(z)

    def solid_ground(self, *refs):
        for r in refs:
            for p in self.fp[r].Pads():
                if p.GetNetname() == "GND":
                    p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)

    def keepout(self, name, points, layers, tracks=True, vias=True, pours=True, footprints=False):
        z = pcbnew.ZONE(self.b)
        z.SetIsRuleArea(True); z.SetZoneName(name)
        s = pcbnew.LSET()
        for l in layers:
            s.AddLayer(LAYERS[l])
        z.SetLayerSet(s)
        z.SetDoNotAllowZoneFills(pours); z.SetDoNotAllowTracks(tracks); z.SetDoNotAllowVias(vias); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(footprints)
        z.Outline().NewOutline()
        for p in points:
            z.Outline().Append(self.k(*p))
        self.b.Add(z)

    def no_vias_in_pads(self):
        """Only for routing: a via under the solder would draw it away."""
        for f in list(self.b.GetFootprints()):
            for p in f.Pads():
                if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
                    q, m = p.GetBoundingBox(), mm(.12 if min(p.GetSize().x, p.GetSize().y) > mm(.45) else 0)
                    a, b = self.from_k(pcbnew.VECTOR2I(q.GetLeft() + m, q.GetTop() + m)), self.from_k(pcbnew.VECTOR2I(q.GetRight() - m, q.GetBottom() - m))
                    self.keepout("via", [a, (b[0], a[1]), b, (a[0], b[1])], "FB", tracks=False, pours=False)

    def silk_text(self, t, x, y, h=1.0, w=None, rot=0, back=False, centered=True):
        s = pcbnew.PCB_TEXT(self.b)
        s.SetText(t); s.SetLayer(pcbnew.B_SilkS if back else pcbnew.F_SilkS)
        s.SetPosition(self.k(x, y)); s.SetTextSize(pcbnew.VECTOR2I(mm(h), mm(h))); s.SetTextThickness(mm(w or max(0.15, h * .15)))
        s.SetTextAngleDegrees(rot); s.SetMirrored(back)
        if not centered:
            s.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
        self.b.Add(s)
        return s

    def references(self, outline=None, max_distance=4.5):
        """Puts the component references in the nearest free spot. Those with no room stay only on the assembly drawing."""
        from shapely.geometry import box
        from shapely.ops import unary_union
        occupied = []

        def bb(o, m):
            r = o.GetBoundingBox()
            return box(pcbnew.ToMM(r.GetLeft()) - m, pcbnew.ToMM(r.GetTop()) - m, pcbnew.ToMM(r.GetRight()) + m, pcbnew.ToMM(r.GetBottom()) + m)
        bodies = {}
        for r, f in self.fp.items():
            for z in f.Pads():
                if z.GetLayerSet().Contains(pcbnew.F_Mask) or z.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
                    occupied.append(bb(z, .15))
            for g in f.GraphicalItems():
                if g.GetLayer() in (pcbnew.F_SilkS, pcbnew.Edge_Cuts):
                    occupied.append(bb(g, .15))
                if g.GetLayer() == pcbnew.F_Fab and not f.IsFlipped():
                    bodies[r] = bodies[r].union(bb(g, 0)) if r in bodies else bb(g, 0)
        bodies = {r: c.envelope for r, c in bodies.items()}
        for d in self.b.GetDrawings():
            if d.GetLayer() == pcbnew.F_SilkS:
                occupied.append(bb(d, .15))
        for t in self.b.GetTracks():
            if isinstance(t, pcbnew.PCB_VIA):
                occupied.append(bb(t, -.1))
        without = []
        grid = sorted(((i * .25, j * .25) for i in range(-22, 23) for j in range(-22, 23) if math.hypot(i, j) * .25 < max_distance), key=lambda p: math.hypot(*p))
        for p in sorted(self.placements, key=lambda p: (p.ref[0] in "RC", p.ref)):
            if p.part.category == "Mechanical" or p.back:
                continue
            f, t = self.fp[p.ref], self.fp[p.ref].Reference()
            t.SetLayer(pcbnew.F_SilkS); t.SetVisible(True)
            t.SetTextSize(pcbnew.VECTOR2I(mm(.8), mm(.8))); t.SetTextThickness(mm(.13))
            full = unary_union(occupied + [c for r, c in bodies.items() if r != p.ref])
            large = bodies[p.ref].area > 40
            placed = False
            for dx, dy in grid:
                if not large and bodies[p.ref].contains(box(pcbnew.ToMM(f.GetPosition().x) + dx - .01, pcbnew.ToMM(f.GetPosition().y) + dy - .01,
                                                          pcbnew.ToMM(f.GetPosition().x) + dx + .01, pcbnew.ToMM(f.GetPosition().y) + dy + .01)):
                    continue
                for a in (0, 90):
                    t.SetTextAngleDegrees(a); t.SetPosition(f.GetPosition() + pcbnew.VECTOR2I(mm(dx), mm(dy)))
                    q = bb(t, .03)
                    if not q.intersects(full) and (outline is None or outline.contains(q)) and (large or not q.intersects(bodies[p.ref])):
                        occupied.append(q); placed = True
                        break
                if placed:
                    break
            if not placed:
                t.SetVisible(False); without.append(p.ref)
        return without

    def fill(self):
        self.b.BuildConnectivity()
        pcbnew.ZONE_FILLER(self.b).Fill(self.b.Zones())

    def prune(self):
        """Removes the added ground vias that do not touch ground copper on both sides."""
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
            self.fill()
        return len(via)

    def save(self, folder, stackup=None):
        f = os.path.join(folder, f"{self.name}.kicad_pcb")
        pcbnew.SaveBoard(f, self.b)
        if stackup:
            t = open(f, encoding="utf-8").read()
            t = re.sub(r'\n\t\t\(stackup[\s\S]*?\n\t\t\)', '', t)
            t = t.replace("\t(setup\n", "\t(setup\n" + stackup, 1)
            open(f, "w", encoding="utf-8").write(t)
        return f


def stackup(layers):
    """layers = [(name, type, thickness, material, epsilon)] from top to bottom."""
    r = ['\t\t(stackup', '\t\t\t(layer "F.SilkS" (type "Top Silk Screen") (color "White"))']
    for i, (n, kind, thickness, material, er) in enumerate(layers):
        if kind == "copper":
            r.append(f'\t\t\t(layer "{n}" (type "copper") (thickness {thickness}))')
        elif kind.endswith("Mask"):
            r.append(f'\t\t\t(layer "{n}" (type "{kind}") (color "Green") (thickness {thickness}))')
        else:
            r.append(f'\t\t\t(layer "{n}" (type "{kind}") (thickness {thickness}) (material "{material}") (epsilon_r {er}) (loss_tangent 0.02))')
    r += ['\t\t\t(layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))', '\t\t\t(copper_finish "ENIG")', '\t\t\t(dielectric_constraints no)', '\t\t)']
    return "\n".join(r) + "\n"


def project(folder, name, classes, assign, rules):
    """.kicad_pro file with the manufacturing rules and the net classes, plus the library tables."""
    base = {"bus_width": 12, "diff_pair_gap": 0.2, "diff_pair_via_gap": 0.25, "diff_pair_width": 0.2, "line_style": 0, "microvia_diameter": 0.3,
            "microvia_drill": 0.1, "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)", "wire_width": 6,
            "via_diameter": 0.6, "via_drill": 0.3}
    cl = [{**base, "name": n, "priority": 2147483647 if n == "Default" else i, "clearance": g, "track_width": w} for i, (n, g, w) in enumerate(classes)]
    with open(os.path.join(folder, f"{name}.kicad_pro"), "w", encoding="utf-8") as f:
        json.dump({"board": {"design_settings": {"rules": {**RULES, **rules}}}, "meta": {"filename": f"{name}.kicad_pro", "version": 3},
                   "net_settings": {"classes": cl, "meta": {"version": 4}, "netclass_patterns": [{"netclass": c, "pattern": p if p in Schematic.POWER else "/" + p} for p, c in assign]}},
                  f, indent=2)
        f.write("\n")
    for table, ext, dir_, kind in (("sym", "kicad_sym", "${KICAD10_SYMBOL_DIR}", "sym_lib_table"), ("fp", "pretty", "${KICAD10_FOOTPRINT_DIR}", "fp_lib_table")):
        used = {"h-buddy"}
        src = open(os.path.join(folder, f"{name}.kicad_sch"), encoding="utf-8").read()
        used |= set(re.findall(r'\(lib_id "([^":]+):', src)) if table == "sym" else {i.split(":")[0] for i in re.findall(r'"Footprint" "([^"]+)"', src)}
        with open(os.path.join(folder, f"{table}-lib-table"), "w", encoding="utf-8") as f:
            f.write(f"({kind}\n  (version 7)\n" + "".join(
                f'  (lib (name "{l}")(type "KiCad")(uri "{"${KIPRJMOD}/../library" if l == "h-buddy" else dir_}/{l}.{ext}")(options "")(descr ""))\n'
                for l in sorted(used)) + ")\n")


# --------------------------------------------------------------------------- routing
def route(board, folder, passes=60):
    """Has Freerouting connect the remaining nets and returns tracks and vias in designer coordinates."""
    jar = os.environ.get("FREEROUTING_JAR")
    if not jar:
        raise SystemExit("To redo the routing: FREEROUTING_JAR=/path/to/freerouting-2.6.0.jar python3 generate.py --route")
    dsn, ses = os.path.join(folder, "tmp.dsn"), os.path.join(folder, "tmp.ses")
    before = {t.m_Uuid.AsString() for t in board.b.GetTracks()}
    if not pcbnew.ExportSpecctraDSN(board.b, dsn):
        raise SystemExit("DSN export failed")
    r = subprocess.run(["java", "-jar", jar, "-de", dsn, "-do", ses, "-mp", str(passes), "-mt", "1", "--gui.enabled=false"], capture_output=True, text=True, cwd="/tmp")
    print("\n".join(r.stdout.splitlines()[-6:]))
    if not os.path.exists(ses):
        raise SystemExit(r.stdout + r.stderr)
    if not pcbnew.ImportSpecctraSES(board.b, ses):
        raise SystemExit("SES import failed")
    os.remove(dsn); os.remove(ses)
    out = []
    names = {v: k for k, v in LAYERS.items()}
    fixed = [t for t in board.b.GetTracks() if t.m_Uuid.AsString() in before]
    for t in board.b.GetTracks():
        if t.m_Uuid.AsString() in before:
            continue
        if isinstance(t, pcbnew.PCB_VIA):
            p = board.from_k(t.GetPosition())
            if not any(isinstance(q, pcbnew.PCB_VIA) and math.dist(p, board.from_k(q.GetPosition())) < .01 for q in fixed):
                out.append(["v", t.GetNetname(), *p])
        else:
            a, z = board.from_k(t.GetStart()), board.from_k(t.GetEnd())
            out.append(["p", t.GetNetname(), names[t.GetLayer()], round(pcbnew.ToMM(t.GetWidth()), 3), *a, *z])
    return sorted(out, key=str)


def added_vias(board, traces):
    """The ground vias placed after routing, in the format of apply()."""
    note = [(t[2], t[3]) for t in traces if t[0] == "v" and t[1] == "GND"]
    p = [board.from_k(t.GetPosition()) for t in board.b.GetTracks() if isinstance(t, pcbnew.PCB_VIA) and t.GetNetname() == "GND" and not t.IsLocked()]
    return sorted(["c", "GND", *q] for q in p if not any(math.dist(q, n) < .01 for n in note))


def apply(board, traces):
    for t in traces:
        if t[0] in "vc":        # c = ground via added after routing
            board.via(t[1], t[2], t[3], locked=False)
        else:
            board.track(t[1], t[2], t[3], (t[4], t[5]), (t[6], t[7]), locked=False)


# --------------------------------------------------------------------------- KiCad checks and production
def erc_drc(sch, pcb):
    out = {}
    for name, cmd in (("erc", ["kicad-cli", "sch", "erc", "--severity-all", "--format", "json"]),
                      ("drc", ["kicad-cli", "pcb", "drc", "--schematic-parity", "--severity-all", "--format", "json"])):
        f = f"{sch}.{name}.json"
        execute(*cmd, "--output", f, sch if name == "erc" else pcb)
        d = json.load(open(f))
        os.remove(f)
        out[name] = [v for s in d["sheets"] for v in s["violations"]] if name == "erc" else d["violations"] + d["unconnected_items"] + d["schematic_parity"]
    return out


def print_violations(v, n=40):
    for x in v[:n]:
        print(f"  [{x['severity']}] {x['type']}: {x['description'][:110]}")
        for i in x.get("items", [])[:2]:
            print(f"      {i.get('description', '')[:100]} @ {i['pos']['x']:.2f}, {i['pos']['y']:.2f}")


def gerber(pcb, dest, layers):
    tmp = os.path.join(dest, "gerber")
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    copper = ["F.Cu", "In1.Cu", "In2.Cu", "B.Cu"] if layers == 4 else ["F.Cu", "B.Cu"]
    execute("kicad-cli", "pcb", "export", "gerbers", "--output", tmp + "/", "--layers",
            ",".join(copper + ["F.Paste", "B.Paste", "F.SilkS", "B.SilkS", "F.Mask", "B.Mask", "Edge.Cuts"]),
            "--subtract-soldermask", "--use-drill-file-origin", "--no-x2", "--no-netlist", "--check-zones", pcb)
    execute("kicad-cli", "pcb", "export", "drill", "--output", tmp + "/", "--format", "excellon", "--drill-origin", "plot",
            "--excellon-units", "mm", "--excellon-separate-th", "--excellon-oval-format", "alternate", pcb)
    with zipfile.ZipFile(os.path.join(dest, "gerber.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for n in sorted(os.listdir(tmp)):
            i = zipfile.ZipInfo(n, (2026, 12, 30, 12, 0, 0))
            i.compress_type, i.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            z.writestr(i, open(os.path.join(tmp, n), "rb").read())


def _natural(r):
    m = re.match(r"([A-Z]+)(\d+)", r)
    return m.group(1), int(m.group(2))


def bom(board, dest, not_jlc=(), dnp=()):
    """BOM and CPL for the two manufacturers. JLCPCB: rotation and centre come from the comparison with its footprint (rotations.py);
    without the JLCPCB data their CPL is left alone."""
    import rotations
    rows = {}
    for p in sorted(board.placements, key=lambda p: _natural(p.ref)):
        if p.part.category != "Mechanical" and p.ref not in dnp:
            rows.setdefault(p.part, []).append(p)
    with open(f"{dest}/bom_jlcpcb.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "JLCPCB Part #", "Manufacturer Part #", "Quantity"])
        for z, pp in rows.items():
            q = [p.ref for p in pp if p.ref not in not_jlc]
            if q:
                w.writerow([z.value, ",".join(q), z.footprint.split(":")[1], z.lcsc, z.mpn, len(q)])
    with open(f"{dest}/bom_pcbway.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Item #", "Designator", "Qty", "Manufacturer", "Mfg Part #", "Description / Value", "Package/Footprint", "Type", "Your Instructions / Notes"])
        for i, (z, pp) in enumerate(rows.items(), 1):
            w.writerow([i, ",".join(p.ref for p in pp), len(pp), z.maker, z.mpn, z.value, z.footprint.split(":")[1], "Thru-Hole" if z.tht else "SMD",
                        f"LCSC {z.lcsc}" + ("; mount on the side WITHOUT the other parts" if any(p.back for p in pp) else "")])
    mounted = [p for pp in rows.values() for p in pp]
    with open(f"{dest}/cpl_pcbway.csv", "w", newline="") as fp:
        w = csv.writer(fp)
        w.writerow(["Designator", "Mid X (mm)", "Mid Y (mm)", "Layer", "Rotation"])
        for p in mounted:
            w.writerow([p.ref, f"{p.x:.3f}", f"{p.y:.3f}", "Bottom" if p.back else "Top", f"{p.rot % 360:g}"])
    if rotations.J is not None:
        with open(f"{dest}/cpl_jlcpcb.csv", "w", newline="") as fj:
            j = csv.writer(fj)
            j.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
            for p in mounted:
                if p.ref not in not_jlc:
                    x, y, r = rotations.correction(p)
                    j.writerow([p.ref, f"{x:.3f}mm", f"{y:.3f}mm", "Bottom" if p.back else "Top", f"{r:g}"])
    return rows
