"""Immagini del manuale. Vengono da scatola/ e pcb/ a ogni costruzione: qui ci sono solo ritagli e misure, nessuna copia.

In img/ restano le due schermate della pagina web e il verso della scheda comandi, che si rifà con verso_scheda.py.
"""
import atexit
import pathlib
import shutil
import subprocess
import tempfile

from PIL import Image

QUI = pathlib.Path(__file__).resolve().parent
RADICE = QUI.parent.parent
SCATOLA, DISEGNI = RADICE / "scatola/immagini", RADICE / "pcb/disegni"
CARTA = RADICE / "scatola/stoffa/cartamodello_A4.pdf"
DPI = 300
TMP = pathlib.Path(tempfile.mkdtemp(prefix="manuale_img_"))
atexit.register(shutil.rmtree, TMP, True)
# nome: (file, misura attesa, ritaglio) per i fogli a più riquadri: se il foglio cambia misura ci si ferma
RITAGLI = {
    "giunto": ("camera_esplosa.png", (3030, 984), (1930, 80, 3030, 984)),
    "m_06_sotto": ("m_06.png", (2430, 1041), (0, 60, 1310, 1041)),
    "m_06_bocca": ("m_06.png", (2430, 1041), (1310, 60, 2430, 1041)),
    "gancio_e_lingua": ("chiusura_fondo.png", (2430, 1940), (0, 950, 2430, 1940)),
}
META = {"esploso_sopra": 0, "esploso_sotto": 1}               # l'esploso in due pagine: i nomi si leggono
MODELLI = {"cm_stoffa": (1, 52), "cm_piccoli": (2, 18)}      # pagina, millimetri da togliere in alto (il titolo)
LARGA = 1700                                                  # pixel: 250 punti per pollice a 170 mm


def bordo_bianco(im):
    """Toglie il bianco attorno, senza cambiare scala."""
    g = im.convert("L").point(lambda v: 255 if v < 250 else 0)
    x0, y0, x1, y1 = g.getbbox()
    return im.crop((max(x0 - 6, 0), max(y0 - 6, 0), min(x1 + 6, im.width), min(y1 + 6, im.height)))


def dividi(im, parte):
    """Taglia un disegno alto nella fascia tutta bianca più vicina a metà."""
    g = im.convert("L").resize((1, im.height), Image.BOX)
    vuote = [y for y, v in enumerate(g.get_flattened_data() if hasattr(g, "get_flattened_data") else g.getdata()) if v >= 255 and im.convert("L").crop((0, y, im.width, y + 1)).getextrema()[0] > 250]
    y = min(vuote, key=lambda y: abs(y - im.height * .47))
    return im.crop((0, 0, im.width, y) if parte == 0 else (0, y, im.width, im.height))


def in_due_righe(im):
    """L'anteprima dei piatti è 3 × 3 con otto riquadri: qui diventa 4 × 2."""
    w, h = im.width // 3, im.height // 3
    out = Image.new("RGB", (4 * w, 2 * h), "white")
    for i in range(8):
        out.paste(im.crop((i % 3 * w, i // 3 * h, i % 3 * w + w, i // 3 * h + h)), (i % 4 * w, i // 4 * h))
    return out


def apri(nome):
    """Percorso dell'immagine pronta per il manuale, preparata una volta sola."""
    for est in ("png", "jpg"):
        if (TMP / f"{nome}.{est}").exists():
            return TMP / f"{nome}.{est}"
    if (QUI / "img" / f"{nome}.png").exists():
        return QUI / "img" / f"{nome}.png"
    if nome in MODELLI:
        pag, su = MODELLI[nome]
        subprocess.run(["pdftoppm", "-r", str(DPI), "-f", str(pag), "-l", str(pag), "-singlefile", "-png", str(CARTA), str(TMP / "foglio")], check=True)
        with Image.open(TMP / "foglio.png") as f:
            im = bordo_bianco(f.convert("RGB").crop((0, round(su / 25.4 * DPI), f.width, f.height)))
        im.quantize(64).save(TMP / f"{nome}.png", dpi=(DPI, DPI), optimize=True)
        return TMP / f"{nome}.png"
    if nome in RITAGLI:
        file, misura, taglio = RITAGLI[nome]
        with Image.open(SCATOLA / file) as f:
            assert f.size == misura, f"{file} è cambiato: {f.size}, i ritagli vanno rivisti"
            im = f.convert("RGBA").crop(taglio)
    else:
        vero = "esploso" if nome in META else nome
        file = next(p for p in (SCATOLA / f"{vero}.png", DISEGNI / f"{vero}.png", RADICE / f"scatola/stampa/{vero}.png") if p.exists())
        with Image.open(file) as f:
            im = f.convert("RGBA")
    piano = Image.new("RGB", im.size, "white")
    piano.paste(im, mask=im.getchannel("A"))
    if nome in META:
        piano = dividi(piano, META[nome])
    if nome == "anteprima_piatti":
        piano = in_due_righe(piano)
    if nome not in ("chiuso", "retro", "sotto", "senza_stoffa"):
        piano = bordo_bianco(piano)
    if piano.width > LARGA:
        piano = piano.resize((LARGA, round(piano.height * LARGA / piano.width)), Image.LANCZOS)
    piano.save(TMP / f"{nome}.jpg", quality=88, optimize=True)
    return TMP / f"{nome}.jpg"


def larga_mm(nome):
    """Larghezza vera di un cartamodello, in millimetri."""
    with Image.open(apri(nome)) as i:
        return i.width / DPI * 25.4
