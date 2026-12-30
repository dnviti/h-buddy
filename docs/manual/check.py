#!/usr/bin/env python3
"""Compares the DOCX and the PDF with the sources, without going through the code that wrote them. Exits with an error if something does not add up.

Usage: python3 check.py [--link]     with --link it also tries the web addresses
"""
import hashlib
import json
import pathlib
import re
import subprocess
import sys
import zipfile
from collections import Counter
from xml.etree import ElementTree as ET

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
R = HERE.parent.parent
DOCX, PDF = HERE.parent / "H-Buddy-Manual.docx", HERE.parent / "H-Buddy-Manual.pdf"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
RID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
z = zipfile.ZipFile(DOCX)
assert z.testzip() is None
doc = ET.fromstring(z.read("word/document.xml"))
rel = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("word/_rels/document.xml.rels"))}
text_of = lambda e: "".join(t.text or "" for t in e.iter(W + "t")).replace("\u00a0", " ")
body = doc.find(W + "body")
tables, last = {}, ""
for e in body:
    if e.tag == W + "p" and text_of(e).strip():
        last = text_of(e)
    elif e.tag == W + "tbl":
        tables.setdefault(last, [[text_of(c) for c in r.findall(W + "tc")] for r in e.findall(W + "tr")])
full = text_of(body)
step_texts = [text_of(p) for p in body.iter(W + "p") if p.find(f"{W}pPr/{W}numPr") is not None]
errors = []


def ok(cond, what):
    if not cond:
        errors.append(what)


def tab(word):
    found = [v for k, v in tables.items() if re.match(r"Table \d+\. " + word, k)]
    assert len(found) == 1, (word, len(found))
    return found[0]


read = lambda f: (R / f).read_text(encoding="utf-8")
design, fit, pcb, fw, prototype = (read(f) for f in ("case/design.md", "case/board_fit.md", "pcb/README.md", "firmware/README.md", "prototype/README.md"))
case_readme = read("case/README.md")
bom, times, prices = (json.loads(read(f)) for f in ("case/bom.json", "case/print/plate_times.json", "docs/manual/prices.json"))
num = lambda s: float(re.search(r"\d+(?:\.\d+)?", s)[0])
minutes = lambda s: sum(int(n) * k for n, k in zip([*re.findall(r"(\d+) h", s), *re.findall(r"(\d+) min", s)], [60, 1] if " h" in s else [1]))
plain = lambda s: re.sub(r"\[([^\]]+)\]\(\S+?\)|[*`]", lambda m: m[1] or "", s).strip()

# 1. plates: times, grams and parts against plate_times.json, bom.json and the 3MF file
rows = tab("Plates, times")[1:]
ok(times["plates"] == bom["print"]["plates"], "plate_times.json and bom.json")
ok(len(rows) == len(times["plates"]) + 1, "number of plates")
for r, p in zip(rows, times["plates"]):
    ok(r[0] == str(p["number"]) and minutes(r[4]) == p["minutes"] and int(r[5]) == round(p["grams"]), f"plate {p['number']}: {r}")
    if p["number"] > 1:
        c = Counter({x.split(" × ")[-1]: int(x.split(" × ")[0]) if " × " in x else 1 for x in r[2].split(", ")})
        ok(c == Counter(p["parts"]), f"parts of plate {p['number']}")
ok(minutes(rows[-1][4]) == bom["print"]["total_minutes"] and int(rows[-1][5]) == round(bom["print"]["total_grams"]), "total of the plates")
cfg = zipfile.ZipFile(R / "case/print/h-buddy_plates.3mf").read("Metadata/model_settings.config").decode()
in3mf = Counter(re.sub(r" \d+ of \d+$", "", re.search(r'key="name" value="([^"]+)"', o)[1]) for o in re.findall(r"<object .*?</object>", cfg, re.S))
ok(in3mf == sum((Counter(p["parts"]) for p in times["plates"]), Counter()), "parts in the 3MF")
tests = set(re.findall(r"test_\w+|mic_cap_x1", " ".join(r[1] for r in tab("Which pieces go together")[1:])))
ok(tests == {p["name"] for p in bom["tests"]}, f"test pieces {tests}")
# 2. parts: quantity, infill, supports, plate
expected = {}
for p in bom["parts"]:
    n = re.sub(r"_(left|right)$", "", p["name"])
    q, *_ = expected.get(n, (0,))
    expected[n] = (q + p["quantity"], p["infill_percent"], p["supports"] != "no", p["plate"])
seen = {r[0]: (sum(map(int, r[1].split(" + "))), int(r[4][:-1]), r[3] != "No", int(r[5])) for r in tab("Parts to print")[1:]}
ok(seen == expected, f"parts: {[(k, seen.get(k), expected.get(k)) for k in {*seen, *expected} if seen.get(k) != expected.get(k)]}")
ok(sum(num(r[2]) for r in tab("Filament by colour")[1:-1]) == num(tab("Filament by colour")[-1][2]) == round(bom["print"]["total_grams"]), "filament by colour")
# 3. screws: joint by joint, and those used in the steps
v = tab("Where the screws go")[1:]
clean = lambda s: s.replace(" mm", "")
ok([(a, b, int(n)) for a, b, n, _ in v[:-1]] == [(g["joint"].replace(" to ", " → "), clean(g["screw"]), g["quantity"]) for g in bom["screws"]["groups"]], "screws per joint")
ok(int(v[-1][2]) == bom["screws"]["total"] and f"{v[-1][2]} thread-forming screws in all" in design, "total of the screws")
start, a = (next(i for i, p in enumerate(step_texts) if p.startswith(x)) for x in ("Lay the disc face down", "Turn the finished disc over"))
used = Counter()
for p in step_texts[start:a]:
    if (m := re.search(r"(\d+|one) screws? (\d(?:\.\d)? × \d+)", p)) and not p.startswith("You have used"):
        used[m[2]] += (1 if m[1] == "one" else int(m[1])) * (2 if m[2] in ("3 × 10", "2.2 × 8") else 1)        # repeated for the two chambers
ok(used == Counter({clean(k): n for k, n in bom["screws"]["per_size"].items()}), f"screws in the steps {dict(used)}")
# 4. fabric and foam
c, mic = bom["fabric"]
for x in (f"{c['diameter_mm']} mm", f"{c['hole_mm']} mm", f"{c['slits']} snips of {c['slit_mm']} mm", f"{mic['quantity']} circles of {mic['diameter_mm']} mm", f"at least {c['min_elongation_percent']}%", f"stretched by about {c['stretch_percent']}%"):
    ok(x in full, "fabric: " + x)
ok(Counter((int(r[2]), num(r[3])) for r in tab("Pieces of closed-cell foam")[1:]) == Counter((s["quantity"], s["thickness_mm"]) for s in bom["foams"]), "foams")
ok(not re.search(r"\bfelt pads?\b|\bsheet of felt\b", full, re.I), "felt is not to be bought")
ok([" ".join(x.split()[:2]) for x in bom["assembly_order"]][5:7] == ["two chambers", "top disc"], "assembly order changed in the bill of materials")
order = [full.index(x) for x in ("9.1 The control disc", "9.2 The speakers in the chambers", "9.4 The fabric at the top", "9.5 The two ducts", "9.6 The fabric at the bottom", "9.7 The two chambers", "9.8 Test everything", "9.9 Close the disc", "9.10 The base", "9.11 The main board", "9.12 Close the bottom")]
ok(order == sorted(order), "order of assembly")
# 5. money
eur = lambda s: float(re.search(r"€(\d+(?:\.\d\d)?)", s)[1])
s = tab("Everything except the boards")[1:]
acq = tab("Where to buy them")[1:] + tab("Electronics to buy")[1:] + tab("Materials to buy")[1:]
filament = next(eur(r[2]) for r in s if r[0] == "Filament")
ok(abs(sum(eur(r[-1]) for r in acq) + filament - eur(s[-1][2])) < .006 and abs(sum(eur(r[2]) for r in s[:-1]) - eur(s[-1][2])) < .006, "sum of the parts")
ok(prices["petg_per_kg"][0] <= filament / bom["print"]["total_grams"] * 1000 <= prices["petg_per_kg"][1], "price of the filament")
read_ship = sum(v_[0] for v_ in prices["shipping"].values() if v_)
ok(abs(read_ship - eur(s[-1][3])) < .006 and sum(r[3] == "not read" for r in s) == sum(v_ is None for v_ in prices["shipping"].values()), "shipping")
rate, five, two = float(re.search(r"\$1 = €(\d+\.\d+)", pcb)[1]), int(re.search(r"\*\*\$(\d+) in all", pcb)[1]), int(re.search(r"Assembling only 2 of them: \$(\d+)", pcb)[1])
budget_rows = tab("The cost of the first")[1:]
ok(round(two * rate) == eur(budget_rows[1][1]) and round(eur(s[-1][2]) + read_ship) == eur(budget_rows[0][1]) and abs(eur(budget_rows[2][1]) - eur(budget_rows[0][1]) - eur(budget_rows[1][1])) <= 5, f"budget {budget_rows}")
ok(f"about ${five}, that is €{round(five * rate)}" in full and f"${two}, that is €{round(two * rate)}" in full, "price of the boards")
link = {}
for h in doc.iter(W + "hyperlink"):
    if i := h.get(RID + "id"):
        link.setdefault(text_of(h), rel[i])
for r in prices["rows"]:
    ok(link.get(r["name"]) == r["url"], f"link {r['name']}")
    ok(r["confirmed"] or any(x[0] == r["name"] + "*" for x in acq), f"missing asterisk: {r['name']}")
# 6. boards: all the tables taken from pcb/README.md, the sentences to copy and the real files
from_readme = {tuple(plain(x) for x in m.strip()[1:-1].split("|")) for m in pcb.splitlines() if m.startswith("|")}
n_boards = 0
for t in ("Order fields", "Assembly fields", "Where pin 1", "Assembly at PCBWay", "Estimate for 5 pairs", "First test: no short circuit", "Second test: voltages"):
    for r in tab(t)[1:]:
        r = tuple(x for x in r if x != "☐")
        n_boards += 1
        ok(r in from_readme, f"{t}: {r}")
joined = " ".join(text_of(p) for p in body.iter(W + "p"))
for k in ("main", "control"):
    ok(re.search(rf"PCBA Remark, {k} \| `(.*?)`", pcb)[1] in joined, f"sentence to copy, {k}")
    real = hashlib.sha256((R / f"pcb/production/{k}/gerber.zip").read_bytes()).hexdigest()
    ok(real in joined and real in pcb, f"hash of {k}/gerber.zip")
# 7. numbers of the case and of the board fit
for x, f in (("about 52 °C", design), ("about 63 °C", design), ("37 mm", design), ("6 mm high", design), ("19 mm high", design), ("0.2–0.3 mm", fit), ("45–50 degrees", fit), ("about 15 degrees", fit), ("14.6 × 9.0 mm", fit), ("13.8 × 8.2 mm", fit),
             ("12.4 × 7.0", fit), ("1.2 mm lower", fit), ("61 g and 2 h 16", case_readme), ("6.9 mm", case_readme), ("9.1", case_readme), ("0.8 mm", fit), ("0.85 A", prototype), ("76 dB", prototype), ("€175", prototype), ("/dev/ttyACM0", pcb), ("11.9", fit), ("54.4", fit)):
    # the source may write a range with a hyphen
    ok(x in full and (x in f or x.replace("–", "-") in f), f"number {x}")
ok("14.5 mm" in full and "14.5 leaves" in fit, "height of the ribbon plug")
for r in tab("Snaps and hooks")[1:]:
    ok(re.search(rf"^\| {re.escape(r[0])} \| .*? \| {re.escape(r[2])} \| {re.escape(r[3])} \|", design, re.M | re.I), f"margins {r}")
# 8. what it can do: only allowed states, and prohibitions stay prohibitions
states = {"Does it", "Planned, to be tried", "Planned for later", "Only with different hardware", "Will not do it"}
cap = [r for t in ("Voice and microphones", "Home commands", "Privacy, network and settings", "Music and sound") for r in tab(t)[1:]]
ok(all(r[1] in states and len(r[2]) > 5 for r in cap) and len(cap) == 40, f"capabilities {len(cap)}")
state_of = {r[0]: r for r in cap}
for x in ("What you have not enabled", "Internal protections of installations", "Working away from home", "Being stopped by just talking", "Removing the sound of a Bluetooth speaker from the microphones", "Stereo from its own speakers"):
    ok(state_of[x][1] == "Will not do it", x)
ok(state_of["Recognising who is speaking"][1] == "Planned for later", "recognising who is speaking")
for x in ("House door and locks", "Gate, garage, roller shutters and alarm", "Scenes and scripts", "Cameras", "Home archive", "Private data aloud", "Searching the internet"):
    ok(state_of[x][1] == "Planned, to be tried" and not re.search(r"\bnever\b", state_of[x][2], re.I), x)
ok(not any(r[1] == "Does it" for r in cap), "an item says it does it without a test")
integration = json.loads(read("docs/manual/integration.json"))
ok([r[0] for r in tab("Switches of each H-Buddy")[1:]] == integration["switches"], "the six switches")
ok(all(x in full for x in (integration["pair"], integration["permissions"])), "menu entries of Home Assistant")
for x in ("assistente: mai", "assistente: con conferma", "assistente: senza conferma", "sì, confermo", "aa:bb:cc:dd:ee:ff", "within earshot", "Mute always wins", "not an electrical disconnection", "unplug the USB-C cable"):
    ok(x in full, x)
# 9. program: commands, lights, files
for x in ("./hb prepare", "./hb build s31_smd", "http://192.168.4.1", "h-buddy-<board>.bin"):
    ok(x in fw and x.replace("<board>", "s31_smd") in full, f"program {x}")
ok("./hb flash s31_smd bench" in full and "./hb flash s31_smd" in pcb and "$board-$voice" in read("firmware/hb") and "build/s31_smd-full/" in full, "flash")
for r in tab("Test commands")[1:]:
    ok(f"`{r[1].split(',')[0].split()[0]}" in fw, f"test command {r[1]}")
lights = {re.sub(r"\W+", " ", r[0].lower()).strip() for r in tab("What the light says")[1:]}
for x in ("breathing blue", "slow orange", "off", "steady dim red", "flashing red", "bright red", "fast white"):
    ok(x in lights and f"| {x} |" in fw, f"light {x}")
ok(f"BOARD_LED_MAX = {int(num(re.search(r'stops it at ([0-9]+)%', full)[1]))};" in read("firmware/boards/s31_smd/board.h"), "limit of the light")
names = read("docs/protocol.md").split("## 9.")[1]
for x in ("H-Buddy-XXXX", "h-buddy-xxxx.local"):
    ok(x in names and x in full, f"name {x}")
# 10. words of the old version and Italian leftovers
for x in (r"\b(threaded|heat-set) inserts?\b", r"\bknobs?\b", r"\bperfboard\b", r"\blids?\b", r"\bcontrol bridge", r"\bbrackets?\b", r"CoreBoard", r"HW-394", r"M[23] ?[×x*] ?\d", r"\bspacers?\b", r"MTS-203", r"\bside switch", r"\bAltoparlante\b", r"another Claude",
          r"\bdocumenti/", r"\bcad/", r"\b(prototipo|scatola)\b", r"/tmp", r"esphome", r"IM72D128", r"componenti\.json", r"parametri\.py", r"\{\w+:\w+\}|@@|\*\*"):
    ok(not (m := re.search(x, full, re.I)), f"old word or mark left: {m and full[max(0, m.start() - 30):m.end() + 20]!r}")
# 11. files named in the text: they must exist
mono = {text_of(x).strip() for x in body.iter(W + "r") if (f := x.find(f"{W}rPr/{W}rFonts")) is not None and "Code" in f.get(W + "ascii", "")}
file = {m[1] for x in mono if (m := re.fullmatch(r"(?:h-buddy/)?((?:case|pcb|prototype|firmware|docs)/[\w./-]*)", x))} - {"firmware/build/s31_smd-full/h-buddy-s31_smd.bin"}
for f in file:
    ok((R / f).exists(), f"missing file {f}")
ok(len(file) > 8, f"files named {file}")
# 12. cross-references, figures, 1:1 scale
marks = {b.get(W + "name") for b in doc.iter(W + "bookmarkStart")}
refs = [h.get(W + "anchor") for h in doc.iter(W + "hyperlink") if h.get(W + "anchor")]
ok(all(a_ in marks for a_ in refs) and len(refs) > 60, "internal cross-references")
used_img = {rel[b.get(RID + "embed")] for b in doc.iter(A + "blip")}
ok(used_img == {"media/" + n.split("/")[-1] for n in z.namelist() if n.startswith("word/media/")}, "pictures not used in the DOCX")
ok(all(f'"{p.stem}"' in read("docs/manual/content.py") for p in (HERE / "img").iterdir()), "pictures not used in img/")
for p in body.iter("{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}inline"):
    if "1:1" in p.find("{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}docPr").get("descr"):
        wide = int(p.find("{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}extent").get("cx")) / 36000
        px = int.from_bytes(z.read("word/" + rel[next(p.iter(A + "blip")).get(RID + "embed")])[16:20], "big")
        ok(abs(wide - px / 300 * 25.4) < .1, f"scale of the pattern: {wide}")
# 13. PDF: revision, pages, contents, fonts
pages = subprocess.run(["pdftotext", "-layout", str(PDF), "-"], capture_output=True, text=True, check=True).stdout.replace("\u00a0", " ").split("\f")[:-1]
rev = set(re.findall(r"Revision (\d+)", "\n".join(pages)))
ok(len(rev) == 1 and all(f"Revision {min(rev)} · " in p for p in pages), f"revision not on every page {rev}")
with_pictures = {int(x.split()[0]) for x in subprocess.run(["pdfimages", "-list", str(PDF)], capture_output=True, text=True, check=True).stdout.splitlines()[2:]}
short = [i + 1 for i, p in enumerate(pages) if len(p.split()) <= 30 and i + 1 not in with_pictures]
ok(not short, f"nearly empty pages {short}")
for i, p in enumerate(pages):
    r = [x.strip() for x in p.splitlines() if x.strip() and not re.match(r"\s*Page \d+ of", x)]
    ok(i < 3 or not re.match(r"\d+(\.\d+)? {1,3}[A-Z]|Table \d+\. ", r[-1]), f"heading alone at the foot of page {i + 1}: {r[-1]}")
toc = re.findall(r"^\s*(\d+(?:\.\d+)?)\s+(\S.*?)\s*\.{3,}\s*(\d+)\s*$", "\n".join(pages[1:3]), re.M)
ok(len(toc) > 60, f"short contents {len(toc)}")
for n, t, p in toc:
    ok(re.search(rf"(?m)^ *{re.escape(n)} +{re.escape(t.split()[0])}", pages[int(p) - 1]), f"contents: {n} {t} is not on page {p}")
font = subprocess.run(["pdffonts", str(PDF)], capture_output=True, text=True, check=True).stdout.splitlines()[2:]
ok(font and all(re.search(r"\s(yes|no)\s+(yes|no)\s+(yes|no)\s+\d+\s+\d+$", f)[1] == "yes" for f in font), "fonts not embedded")
if "--link" in sys.argv:
    for u in sorted(set(link.values())):
        r = subprocess.run(["curl", "-sSL", "-o", "/dev/null", "-m", "25", "-A", "Mozilla/5.0 (X11; Linux x86_64) Firefox/140.0", "-w", "%{http_code}", u], capture_output=True, text=True)
        print(r.stdout or r.stderr.strip(), u)
print(f"{len(times['plates'])} plates, {len(seen)} parts, {sum(used.values())} screws in the steps, {len(prices['rows'])} prices, {n_boards} rows from the boards, {len(file)} files named, {len(refs)} cross-references, {len(link)} links, {len(toc)} contents entries, {len(pages)} pages, {len(font)} fonts")
print("\n".join("ERROR " + g for g in errors) or "all good")
sys.exit(bool(errors))
