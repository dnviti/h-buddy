"""Data of the manual taken from the project files: case/, pcb/, firmware/, prices.json and the Home Assistant integration.

Only "where it is used" is written by hand here. If a source changes and something does not add up, an assert stops the build.
"""
import json
import pathlib
import re
import sys
from collections import Counter

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE), str(ROOT / "case/tools")]
import images as IMG  # noqa: E402
import plates_data as PD  # noqa: E402


def read(f):
    return (ROOT / f).read_text(encoding="utf-8")


DESIGN, PCB = read("case/design.md"), read("pcb/README.md")
PRICES = json.loads(read("docs/manual/prices.json"))
TIMES = json.loads(read("case/print/plate_times.json"))
FABRIC = json.loads(read("case/fabric/dimensions.json"))
BOM = json.loads(read("case/bom.json"))


def table(text, after, start="|"):
    """Rows of a Markdown table: the first one after the sentence "after" that starts with "start". Returns (head, rows)."""
    t = text[text.index(after):]
    t = t[re.search("^" + re.escape(start), t, re.M).start():]
    r = [[c.strip() for c in re.split(r"(?<!\\)\|", x.strip()[1:-1])] for x in re.match(r"(?:\|.*(?:\n|$))+", t)[0].splitlines()]
    return r[0], r[2:]


def num(x, n=2):
    return f"{x:.{n}f}"


euro = lambda x: "€" + num(x)
hours = lambda m: f"{m // 60} h {m % 60:02d} min" if m >= 60 else f"{m} min"
capital = lambda s: s[0].upper() + s[1:]

# ---------------------------------------------------------------- plates, parts, filament
PLATES = {p["number"]: p for p in TIMES["plates"]}
assert BOM["print"]["plates"] == TIMES["plates"], "bom.json and plate_times.json do not agree"
MIN_TOT, G_TOT = sum(p["minutes"] for p in PLATES.values()), sum(p["grams"] for p in PLATES.values())
COLOR = {n: {PD.ALL[k]["filament"] for k in p["parts"]} for n, p in PLATES.items()}
assert all(len(c) == 1 for c in COLOR.values())
COLOR = {n: c.pop() for n, c in COLOR.items()}
assert sum((Counter(p["parts"]) for n, p in PLATES.items() if n > 1), Counter()) == Counter({k: v["count"] for k, v in PD.PRINTED.items()})
# the manual is written in British English
color_name = lambda f: capital(PD.COLORS[f]).replace("Gray", "Grey").replace("gray", "grey")


def plates():
    r = [[str(n), p["name"].replace(" (print this first)", ""), "12 test pieces: {tab:bench}" if n == 1 else ", ".join((f"{q} × " if q > 1 else "") + f"`{k}`" for k, q in p["parts"].items()),
          color_name(COLOR[n]), hours(p["minutes"]), num(p["grams"], 0)] for n, p in PLATES.items()]
    return r + [["", "Total", "", "", hours(MIN_TOT), num(G_TOT, 0)]]


assert len(PLATES[1]["parts"]) == 12


def filament():
    out = []
    for f in PD.COLORS:
        n = [k for k in PLATES if COLOR[k] == f]
        out.append([color_name(f), ", ".join(map(str, n)), num(sum(PLATES[k]["grams"] for k in n), 0) + " g"])
    return out + [["Total", "", num(G_TOT, 0) + " g"]]


NAMES = {"mic_cap": ["mic_cap"], "duct": ["duct"], "chamber, front shell": ["chamber_front_left", "chamber_front_right"], "chamber, rear shell": ["chamber_rear_left", "chamber_rear_right"]}
_, _parts = table(DESIGN, "## Parts", "| Part")


def parts():
    out, seen = [], set()
    for name, n, face, supp, infill, _, _ in _parts:
        k = NAMES.get(name, [name])
        q = sum(PD.PRINTED[x]["count"] for x in k)
        assert all(PD.PRINTED[x]["infill"] == int(infill[:-1]) and PD.PRINTED[x]["supports"] == supp.startswith("yes") for x in k), name
        seen |= set(k)
        where = sorted({p for p in PLATES if p > 1 for x in k if x in PLATES[p]["parts"]})
        out.append(["`" + name.replace("chamber, ", "chamber_").removesuffix(" shell") + "`", str(q) if len(k) == 1 else "1 + 1", capital(face.split(";")[0]), "No" if supp == "no" else capital(supp), infill, ", ".join(map(str, where))])
    assert seen == set(PD.PRINTED)
    return out


_, _mat = table(DESIGN, "**Common settings:**", "| | PETG")
MATERIALS = [[capital(a), b, c] for a, b, c in _mat]
SETTINGS = [["Nozzle", "0.4 mm"], ["Layers", num(float(PD.settings()["layer_height"]), 1) + " mm"], ["Walls", PD.OVERRIDES["wall_loops"] + ", variable width (Arachne)"],
            ["Solid layers top and bottom", f"{PD.OVERRIDES['top_shell_layers']} and {PD.OVERRIDES['bottom_shell_layers']}"], ["Infill, supports and brim", "Already chosen part by part: {tab:parts}"],
            ["Nozzle and bed, PETG", f"{PD.PETG['nozzle_temperature']} °C and {PD.PETG['textured_plate_temp']} °C"], ["Fan, PETG", f"{PD.PETG['fan_min_speed']}–{PD.PETG['fan_max_speed']}%, {PD.PETG['overhang_fan_speed']}% on bridges"]]
assert "0.4 nozzle, 0.2 layers, 4 walls, 5 layers top and bottom" in DESIGN and PD.OVERRIDES["wall_loops"] == "4" and PD.OVERRIDES["top_shell_layers"] == PD.OVERRIDES["bottom_shell_layers"] == "5"

# ---------------------------------------------------------------- screws
_where = {"Lower ring to dome": "a_lower", "Upper ring to dome": "a_upper", "Chambers to lower ring": "a_chambers", "Chambers to upper ring": "a_chambers", "Control board to top disc": "a_disc", "Speakers to chambers": "a_speakers"}
size = lambda v: v.removesuffix(" mm")
SCREW_JOINTS = [(g["joint"], g["screw"], g["quantity"]) for g in BOM["screws"]["groups"]]


def screws():
    r = [[g.replace(" to ", " → "), size(v), str(n), "{sec:" + _where[g] + "}"] for g, v, n in SCREW_JOINTS]
    return r + [["Total", "", str(N_SCREWS), ""]]


N_SCREWS = sum(n for _, _, n in SCREW_JOINTS)
assert f"{N_SCREWS} thread-forming screws in all" in DESIGN and BOM["screws"]["total"] == N_SCREWS and BOM["screws"]["inserts"] == 0

# ---------------------------------------------------------------- prices
ROWS, SHIPPING = PRICES["rows"], PRICES["shipping"]
assert {r["shop"] for r in ROWS} == set(SHIPPING)
KG = sum(PRICES["petg_per_kg"]) / 2
FILAMENT_COST = round(G_TOT / 1000 * KG, 2)
RATE = float(re.search(r"\$1 = €(0\.\d+)", PCB)[1])
FIVE, TWO = int(re.search(r"\*\*\$(\d+) in all", PCB)[1]), int(re.search(r"Assembling only 2 of them: \$(\d+)", PCB)[1])
PER_HEAD = int(re.search(r"€(\d+) for each H-Buddy", PCB)[1])
assert round(FIVE * RATE) == int(re.search(r"about €(\d+): ", PCB)[1])
GOODS = round(sum(r["total"] for r in ROWS) + FILAMENT_COST, 2)
SHIPPING_READ = round(sum(v[0] for v in SHIPPING.values() if v), 2)
shipping = lambda v: "not read" if v is None else euro(v[0]) if v[0] == v[1] else f"{euro(v[0])}–{num(v[1])}"
WHAT = {"ScrewsAndMore": "Screws", "SoundImports": "Two speakers", "Otronic": "Power supply", "eComponent": "Ribbon cable", "Futura": "Speaker leads", "RS Italia": "Button*", "Rijs Textiles": "Fabric", "Diconfa": "Foam*",
        "Reichelt": "Feet", "Crazy Cat Hobby": "Glue", "Sir Nastri": "Sandpaper"}


def spending():
    r = [[n, WHAT[n], euro(sum(x["total"] for x in ROWS if x["shop"] == n)), shipping(SHIPPING[n])] for n in WHAT]
    r.append(["Filament", f"{num(G_TOT, 0)} g, at about {euro(KG)} per kilo", euro(FILAMENT_COST), "–"])
    return r + [["Total", "", euro(GOODS), f"{euro(SHIPPING_READ)} plus those not read"]]


def budget():
    return [["Everything except the boards, with the shipping that was read", f"€{TOTAL_NO_BOARDS}"], ["Boards: **two assembled pairs**, the sensible minimum", f"€{round(TWO * RATE)}"], ["Total for the first H-Buddy", f"about €{FIRST}"]]


TOTAL_NO_BOARDS, TOTAL_AVERAGE = round(GOODS + SHIPPING_READ), round(GOODS + SHIPPING_READ + PER_HEAD)
FIRST = round(TOTAL_NO_BOARDS + round(TWO * RATE), -1)


def purchases(group):
    return [[f"[{r['name']}]({r['url']})" + ("" if r["confirmed"] else "*"), r["needed"], r.get("where", ""), r["shop"], euro(r["total"])] for r in ROWS if r["group"] == group]


def screw_purchases():
    use = {"v2x6": "Fine as they are", "v3x10": "Fine as they are", "v22x95": "Sheet-metal screw, a fallback: **try it first** on the test pieces. For the two 8 mm ones file off 1.5 mm", "surcharge": "Not charged if you buy more and go over €15"}
    return [[f"[{r['name']}]({r['url']})", r["needed"], use[r["id"]], euro(r["total"])] for r in ROWS if r["group"] == "screws"]


# ---------------------------------------------------------------- fabric and foam
_s = FABRIC["fabric"]
D_FABRIC, D_HOLE, D_MIC = round(2 * _s["cut_radius"]), round(2 * _s["hole_radius"]), round(FABRIC["mic_circle"])
_c, _m = BOM["fabric"]
PULL, MIN_STRETCH, SNIP, RED, BLUE = (_c[k] for k in ("stretch_percent", "min_elongation_percent", "slit_mm", "red_line_mm", "blue_line_mm"))
assert (D_FABRIC, D_HOLE, D_MIC, _c["slits"], _c["thickness_mm"], _c["allowed_thickness_mm"]) == (_c["diameter_mm"], _c["hole_mm"], _m["diameter_mm"], 16, 0.6, [0.45, 0.8])
USED = {"Mic gasket": "In front of each microphone, at the bottom of the mic cap", "Support foam": "On the two tall rests of the bottom (part of it, not print supports)", "Foam washer": "On the ears of the chambers", "Speaker gasket": "Between speaker and chamber",
        "Duct gasket": "On the edge of the speaker, towards the duct", "Grille gasket": "On the curved edge of the duct, towards the dome"}
SHAPE = {"Mic gasket": "Disc {a}, hole Ø {f}", "Support foam": "Disc {a}", "Foam washer": "Disc {a}, hole Ø {f}", "Speaker gasket": "Square {a}, hole Ø {f} and 4 screw holes",
         "Duct gasket": "Frame {a}, opening 41 × 41 mm", "Grille gasket": "Curved frame, or a strip 2.5 wide and {strip} mm long"}
assert set(FABRIC["foams"]) == set(USED)
_n = lambda x: num(x, 1).removesuffix(".0")


def foams():
    out = []
    for k, v in sorted(FABRIC["foams"].items(), key=lambda x: x[1]["thickness"]):
        x, y = v["footprint"]
        a = f"{_n(x)} × {_n(y)} mm" if k in ("Speaker gasket", "Duct gasket") else f"Ø {_n(x)}"
        out.append(["☐", SHAPE[k].format(a=a, f=_n(max(v["holes"], default=0)), strip=round(FABRIC["grille_strip"])), str(v["quantity"]), _n(v["thickness"]) + " mm", USED[k]])
    return out


# ---------------------------------------------------------------- boards: tables of pcb/README.md
_clean = lambda r: [[c.replace("\\|", "|") for c in x] for x in r]
BOARD_ORDER = _clean(table(PCB, "### 2. The board")[1])
ASSEMBLY = [r for r in _clean(table(PCB, "### 3. The assembly")[1]) if "Remark" not in r[0]]
ORDER_NOTES = {k: re.search(rf"\| PCBA Remark, {k} \| `(.*?)` \|", PCB)[1] for k in ("main", "control")}
PREVIEW = [[a, b] for a, b in table(PCB, "### 4. The parts preview")[1]]
PCBWAY = [r for r in _clean(table(PCB, "## Ordering from PCBWay")[1]) if r[0] != "Notes"]
COSTS = table(PCB, "## What it costs")[1]
POWER_OFF = [["☐", *r] for r in table(PCB, "**A. Without power.**")[1]]
POWER_ON = [["☐", *r] for r in table(PCB, "**B. With limited current.**")[1]]
# only the current files: the block with the hashes of the reviewed Italian versions comes after it
HASHES = re.findall(r"^([0-9a-f]{64})  (.+)$", PCB[:PCB.index("The files reviewed on")], re.M)
assert len(HASHES) == 2 and len(PREVIEW) > 10 and len(COSTS) == 6

# ---------------------------------------------------------------- snaps, mould
SNAPS = [[capital(a), b, c, d] for a, b, c, d, _ in table(DESIGN, "## Snaps and hooks")[1]]
MOULD = [["`" + r[0].replace("chamber, ", "chamber_").removesuffix(" shell") + "`", r[6]] for r in _parts]
UNDERCUTS = [[capital(a), b, capital(d) if d != "-" else "Nothing"] for a, b, _, d in table(DESIGN, "## Mould\n")[1]]

# ---------------------------------------------------------------- names and numbers used in the text
_ha = json.loads(read("docs/manual/integration.json"))
LED_MAX = int(re.search(r"BOARD_LED_MAX = (\d+)", read("firmware/boards/s31_smd/board.h"))[1])
NUMBERS = dict(n_screws=N_SCREWS, n_plates=len(PLATES), tests_time=hours(PLATES[1]["minutes"]), tests_g=num(PLATES[1]["grams"], 0), d_fabric=D_FABRIC, d_hole=D_HOLE, d_mic=D_MIC, stretch_pull=PULL,
               min_stretch=MIN_STRETCH, snip=SNIP, trim=_m["trim_to_mm"], total_avg=TOTAL_AVERAGE, first=FIRST, per_head=PER_HEAD, five=FIVE, five_eur=round(FIVE * RATE), two=TWO, two_eur=round(TWO * RATE),
               spools=PRICES["new_spools"], read_on=PRICES["read_on"], led_max=LED_MAX, ha_name=_ha["name"], ha_pair=_ha["pair"], ha_permissions=_ha["permissions"])


def wrap(t, n=82):
    """A long sentence over several lines for a code box."""
    lines = [""]
    for x in t.split():
        if len(lines[-1]) + len(x) >= n:
            lines.append("")
        lines[-1] = f"{lines[-1]} {x}".strip()
    return lines
