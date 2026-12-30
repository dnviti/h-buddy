"""Percorsi, elenco dei pezzi e chiamate a solidcraft-cli. Non si lancia da solo: lo usano gli altri script di questa cartella."""
import json
import os
import subprocess
import tempfile

QUI = os.path.dirname(os.path.abspath(__file__))
SCATOLA = os.path.dirname(QUI)
STEP = os.path.join(SCATOLA, "step")
ASSIEME = os.path.join(STEP, "assieme.step")
STL = os.path.join(SCATOLA, "stampa", "stl")
PROVE = os.path.join(SCATOLA, "stampa", "prove")
MECCANICA = os.path.join(os.path.dirname(SCATOLA), "pcb", "meccanica")

# nome nell'assieme STEP: (nome nostro, gruppo, colore). +X e' la sinistra di chi ascolta
PEZZI = {
    "Cupola": ("Cupola", "Cupola e stoffa", "#7a8088"),
    "Stoffa cupola": ("Stoffa cupola", "Cupola e stoffa", "#8b9097"),
    "Anello alto": ("Anello alto", "Cupola e stoffa", "#363a40"),
    "Anello basso": ("Anello basso", "Cupola e stoffa", "#363a40"),
    "Disco": ("Disco", "Disco comandi", "#f1efe9"),
    "Anello luce": ("Anello luce", "Disco comandi", "#d6eafa"),
    "Tasto": ("Tasto", "Disco comandi", "#f1efe9"),
    "Cappuccio microfono": ("Cappuccio microfono", "Microfoni", "#7a8088"),
    "Stoffa microfono": ("Stoffa microfono", "Microfoni", "#8b9097"),
    "Guarnizione microfono": ("Guarnizione microfono", "Microfoni", "#55595e"),
    "Condotto": ("Condotto sinistro", "Casse", "#e08a45"),
    "Condotto (2)": ("Condotto destro", "Casse", "#e08a45"),
    "Guarnizione griglia": ("Guarnizione griglia sinistra", "Casse", "#55595e"),
    "Guarnizione griglia (2)": ("Guarnizione griglia destra", "Casse", "#55595e"),
    "Camera, guscio davanti": ("Camera sinistra, guscio davanti", "Casse", "#cdd0d4"),
    "Camera, guscio davanti (2)": ("Camera destra, guscio davanti", "Casse", "#cdd0d4"),
    "Camera, guscio dietro": ("Camera sinistra, guscio dietro", "Casse", "#b4b9bf"),
    "Camera, guscio dietro (2)": ("Camera destra, guscio dietro", "Casse", "#b4b9bf"),
    "Passafilo": ("Passafilo sinistro", "Casse", "#55595e"),
    "Passafilo (2)": ("Passafilo destro", "Casse", "#55595e"),
    "Cassa Dayton DMA45-8": ("Cassa DMA45-8", "Casse", "#5b626b"),
    "Membrana cassa": ("Membrana cassa", "Casse", "#d9dbde"),
    "Guarnizione cassa": ("Guarnizione cassa", "Casse", "#55595e"),
    "Guarnizione condotto": ("Guarnizione condotto", "Casse", "#55595e"),
    "Rondella di schiuma": ("Rondella di schiuma", "Casse", "#55595e"),
    "Scheda principale": ("Scheda principale", "Elettronica", "#2c7a4b"),
    "Scheda comandi": ("Scheda comandi", "Elettronica", "#2c7a4b"),
    "Cavo piatto": ("Cavo piatto", "Elettronica", "#b9bec4"),
    "Base": ("Base", "Base e fondo", "#3f454d"),
    "Fondo": ("Fondo", "Base e fondo", "#3f454d"),
    "Schiuma appoggio": ("Schiuma appoggio", "Base e fondo", "#55595e"),
    "Piedino adesivo": ("Piedino adesivo", "Base e fondo", "#1c1e21"),
    "Cavo USB-C": ("Cavo USB-C", "Cavo USB", "#24272b"),
    "Vite autofilettante 2.2x10": ("Vite autofilettante 2.2x10", "Viteria", "#b9bec4"),
    "Vite autofilettante 2.2x8": ("Vite autofilettante 2.2x8", "Viteria", "#b9bec4"),
    "Vite autofilettante 2x6": ("Vite autofilettante 2x6", "Viteria", "#b9bec4"),
    "Vite autofilettante 3x10": ("Vite autofilettante 3x10", "Viteria", "#b9bec4"),
}
GRUPPI = ["Cupola e stoffa", "Disco comandi", "Microfoni", "Casse", "Elettronica", "Base e fondo", "Viteria", "Cavo USB"]
VITI = {  # giunto: (vite, prima copia nell'assieme, quante)
    "Anello basso su cupola": ("Vite autofilettante 2.2x10", 1, 8),
    "Anello alto su cupola": ("Vite autofilettante 2.2x10", 9, 8),
    "Camere su anello basso": ("Vite autofilettante 2.2x10", 17, 4),
    "Camere su anello alto": ("Vite autofilettante 2.2x8", 1, 2),
    "Scheda comandi su disco": ("Vite autofilettante 2x6", 1, 4),
    "Casse su camere": ("Vite autofilettante 3x10", 1, 8),
}
# schede vere: posizione letta confrontando il loro riquadro con quello semplificato dell'assieme (matrice 3x4 per righe)
SCHEDE = {"principale": [1, 0, 0, -33.8, 0, 1, 0, -64.6, 0, 0, 1, 9.9],
          "comandi": [1, 0, 0, 0, 0, -1, 0, 0, 0, 0, -1, 81.5]}


def cli(args, dati=None, ok=(0,)):
    r = subprocess.run(["solidcraft-cli", *args], input=dati, capture_output=True, text=True)
    if r.returncode not in ok:
        raise RuntimeError(f"solidcraft-cli {' '.join(args)[:200]}\n{r.stderr[-1500:]}\n{r.stdout[-400:]}")
    return r.stdout


def esegui(comandi, *args):
    """Lancia una lista di (comando, parametri) e torna i risultati."""
    r = json.loads(cli(["run", "-", "--results", *args], json.dumps({"commands": [{"command": a, "params": b} for a, b in comandi]})))
    return r["results"] if isinstance(r, dict) else r


def misura(f):
    """Corpi di un .step o .sc: [{name, volume_mm3, bbox, center_of_mass, ...}]."""
    return json.loads(cli(["eval", f]))


def cartella_provvisoria():
    return tempfile.TemporaryDirectory(prefix="hbuddy_")


INSIEME = os.path.join(SCATOLA, "solidcraft", "h-buddy_insieme.sc")


def esporta_insieme(cartella, corda="0.02"):
    """Tutto l'insieme in un OBJ, nella posizione montata, con i colori."""
    f = os.path.join(cartella, "insieme.obj")
    cli(["run", "--in", INSIEME, "--out", f, "--chord", corda, "--flat-faces", "compact", "--curved-faces", "chord", "--quiet"])
    return f


def in_blender(script, *args):
    """Lancia uno script dentro Blender senza finestra; torna quello che ha scritto dopo «|»."""
    r = subprocess.run(["nice", "blender", "-b", "--factory-startup", "--python-exit-code", "1", "-P", os.path.join(QUI, script), "--", *args], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stdout[-1500:] + r.stderr[-3000:])
    return [x[1:] for x in r.stdout.splitlines() if x.startswith("|")]
