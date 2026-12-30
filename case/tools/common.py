"""Paths, list of parts and calls to solidcraft-cli. Not run on its own: the other scripts in this folder use it."""
import json
import os
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CASE = os.path.dirname(HERE)
STEP = os.path.join(CASE, "step")
ASSEMBLY = os.path.join(STEP, "assembly.step")
STL = os.path.join(CASE, "print", "stl")
TEST_PIECES = os.path.join(CASE, "print", "test-pieces")
MECHANICAL = os.path.join(os.path.dirname(CASE), "pcb", "mechanical")

# name inside the STEP assembly (Italian: the STEP files are kept as delivered): (our name, group, color). +X is the listener's left
PARTS = {
    "Cupola": ("Dome", "Dome and fabric", "#7a8088"),
    "Stoffa cupola": ("Dome fabric", "Dome and fabric", "#8b9097"),
    "Anello alto": ("Upper ring", "Dome and fabric", "#363a40"),
    "Anello basso": ("Lower ring", "Dome and fabric", "#363a40"),
    "Disco": ("Top disc", "Control disc", "#f1efe9"),
    "Anello luce": ("Light ring", "Control disc", "#d6eafa"),
    "Tasto": ("Button", "Control disc", "#f1efe9"),
    "Cappuccio microfono": ("Mic cap", "Microphones", "#7a8088"),
    "Stoffa microfono": ("Mic fabric", "Microphones", "#8b9097"),
    "Guarnizione microfono": ("Mic gasket", "Microphones", "#55595e"),
    "Condotto": ("Left duct", "Speakers", "#e08a45"),
    "Condotto (2)": ("Right duct", "Speakers", "#e08a45"),
    "Guarnizione griglia": ("Left grille gasket", "Speakers", "#55595e"),
    "Guarnizione griglia (2)": ("Right grille gasket", "Speakers", "#55595e"),
    "Camera, guscio davanti": ("Left chamber, front shell", "Speakers", "#cdd0d4"),
    "Camera, guscio davanti (2)": ("Right chamber, front shell", "Speakers", "#cdd0d4"),
    "Camera, guscio dietro": ("Left chamber, rear shell", "Speakers", "#b4b9bf"),
    "Camera, guscio dietro (2)": ("Right chamber, rear shell", "Speakers", "#b4b9bf"),
    "Passafilo": ("Left grommet", "Speakers", "#55595e"),
    "Passafilo (2)": ("Right grommet", "Speakers", "#55595e"),
    "Cassa Dayton DMA45-8": ("DMA45-8 speaker", "Speakers", "#5b626b"),
    "Membrana cassa": ("Speaker cone", "Speakers", "#d9dbde"),
    "Guarnizione cassa": ("Speaker gasket", "Speakers", "#55595e"),
    "Guarnizione condotto": ("Duct gasket", "Speakers", "#55595e"),
    "Rondella di schiuma": ("Foam washer", "Speakers", "#55595e"),
    "Scheda principale": ("Main board", "Electronics", "#2c7a4b"),
    "Scheda comandi": ("Control board", "Electronics", "#2c7a4b"),
    "Cavo piatto": ("Ribbon cable", "Electronics", "#b9bec4"),
    "Base": ("Base", "Base and bottom", "#3f454d"),
    "Fondo": ("Bottom", "Base and bottom", "#3f454d"),
    "Schiuma appoggio": ("Support foam", "Base and bottom", "#55595e"),
    "Piedino adesivo": ("Adhesive foot", "Base and bottom", "#1c1e21"),
    "Cavo USB-C": ("USB-C cable", "USB cable", "#24272b"),
    "Vite autofilettante 2.2x10": ("Thread-forming screw 2.2x10", "Screws", "#b9bec4"),
    "Vite autofilettante 2.2x8": ("Thread-forming screw 2.2x8", "Screws", "#b9bec4"),
    "Vite autofilettante 2x6": ("Thread-forming screw 2x6", "Screws", "#b9bec4"),
    "Vite autofilettante 3x10": ("Thread-forming screw 3x10", "Screws", "#b9bec4"),
}
GROUPS = ["Dome and fabric", "Control disc", "Microphones", "Speakers", "Electronics", "Base and bottom", "Screws", "USB cable"]
SCREWS = {  # joint: (screw, first copy in the assembly, how many)
    "Lower ring to dome": ("Thread-forming screw 2.2x10", 1, 8),
    "Upper ring to dome": ("Thread-forming screw 2.2x10", 9, 8),
    "Chambers to lower ring": ("Thread-forming screw 2.2x10", 17, 4),
    "Chambers to upper ring": ("Thread-forming screw 2.2x8", 1, 2),
    "Control board to top disc": ("Thread-forming screw 2x6", 1, 4),
    "Speakers to chambers": ("Thread-forming screw 3x10", 1, 8),
}
# real boards: position read by comparing their bounding box with that of the simplified one in the assembly (3x4 matrix by rows)
BOARDS = {"main": [1, 0, 0, -33.8, 0, 1, 0, -64.6, 0, 0, 1, 9.9],
          "control": [1, 0, 0, 0, 0, -1, 0, 0, 0, 0, -1, 81.5]}


def cli(args, data=None, ok=(0,)):
    r = subprocess.run(["solidcraft-cli", *args], input=data, capture_output=True, text=True)
    if r.returncode not in ok:
        raise RuntimeError(f"solidcraft-cli {' '.join(args)[:200]}\n{r.stderr[-1500:]}\n{r.stdout[-400:]}")
    return r.stdout


def run(commands, *args):
    """Runs a list of (command, parameters) and returns the results."""
    r = json.loads(cli(["run", "-", "--results", *args], json.dumps({"commands": [{"command": a, "params": b} for a, b in commands]})))
    return r["results"] if isinstance(r, dict) else r


def measure(f):
    """Bodies of a .step or .sc: [{name, volume_mm3, bbox, center_of_mass, ...}]."""
    return json.loads(cli(["eval", f]))


def temp_dir():
    return tempfile.TemporaryDirectory(prefix="hbuddy_")


ASSEMBLY_SC = os.path.join(CASE, "solidcraft", "h-buddy_assembly.sc")


def export_assembly(folder, chord="0.02"):
    """The whole assembly in one OBJ, in the assembled position, with colors."""
    f = os.path.join(folder, "assembly.obj")
    cli(["run", "--in", ASSEMBLY_SC, "--out", f, "--chord", chord, "--flat-faces", "compact", "--curved-faces", "chord", "--quiet"])
    return f


def in_blender(script, *args):
    """Runs a script inside Blender without a window; returns what it wrote after "|"."""
    r = subprocess.run(["nice", "blender", "-b", "--factory-startup", "--python-exit-code", "1", "-P", os.path.join(HERE, script), "--", *args], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stdout[-1500:] + r.stderr[-3000:])
    return [x[1:] for x in r.stdout.splitlines() if x.startswith("|")]
