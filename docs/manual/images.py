"""Pictures of the manual. They come from case/ and pcb/ at every build: here there are only crops and sizes, no copies.

img/ holds the two screenshots of the web page and the orientation of the control board, redrawn with board_orientation.py.
"""
import atexit
import pathlib
import shutil
import subprocess
import tempfile

from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
CASE, DRAWINGS = ROOT / "case/images", ROOT / "pcb/drawings"
PATTERN = ROOT / "case/fabric/pattern_A4.pdf"
DPI = 300
TMP = pathlib.Path(tempfile.mkdtemp(prefix="manual_img_"))
atexit.register(shutil.rmtree, TMP, True)
# name: (file, expected size, crop) for sheets with several panels: if a sheet changes size the build stops
CROPS = {
    "joint": ("chamber_exploded.png", (3030, 984), (1930, 80, 3030, 984)),
    "m_06_under": ("m_06.png", (2430, 1041), (0, 60, 1310, 1041)),
    "m_06_mouth": ("m_06.png", (2430, 1041), (1310, 60, 2430, 1041)),
    "hook_and_tongue": ("bottom_lock.png", (2430, 1940), (0, 950, 2430, 1940)),
}
META = {"exploded_top": 0, "exploded_bottom": 1}               # the exploded view on two pages: the names can be read
TEMPLATES = {"tpl_fabric": (1, 52), "tpl_small": (2, 18)}      # page, millimetres to cut off at the top (the title)
WIDTH_PX = 1700                                                  # pixels: 250 dots per inch at 170 mm


def trim_white(im):
    """Removes the white around, without changing the scale."""
    g = im.convert("L").point(lambda v: 255 if v < 250 else 0)
    x0, y0, x1, y1 = g.getbbox()
    return im.crop((max(x0 - 6, 0), max(y0 - 6, 0), min(x1 + 6, im.width), min(y1 + 6, im.height)))


def split(im, part):
    """Cuts a tall drawing in the all-white band nearest to the middle."""
    g = im.convert("L").resize((1, im.height), Image.BOX)
    blank = [y for y, v in enumerate(g.get_flattened_data() if hasattr(g, "get_flattened_data") else g.getdata()) if v >= 255 and im.convert("L").crop((0, y, im.width, y + 1)).getextrema()[0] > 250]
    y = min(blank, key=lambda y: abs(y - im.height * .47))
    return im.crop((0, 0, im.width, y) if part == 0 else (0, y, im.width, im.height))


def in_two_rows(im):
    """The plate preview is 3 × 3 with eight panels: here it becomes 4 × 2."""
    w, h = im.width // 3, im.height // 3
    out = Image.new("RGB", (4 * w, 2 * h), "white")
    for i in range(8):
        out.paste(im.crop((i % 3 * w, i // 3 * h, i % 3 * w + w, i // 3 * h + h)), (i % 4 * w, i // 4 * h))
    return out


def open_image(name):
    """Path of the picture ready for the manual, prepared only once."""
    for ext in ("png", "jpg"):
        if (TMP / f"{name}.{ext}").exists():
            return TMP / f"{name}.{ext}"
    if (HERE / "img" / f"{name}.png").exists():
        return HERE / "img" / f"{name}.png"
    if name in TEMPLATES:
        page, top = TEMPLATES[name]
        subprocess.run(["pdftoppm", "-r", str(DPI), "-f", str(page), "-l", str(page), "-singlefile", "-png", str(PATTERN), str(TMP / "sheet")], check=True)
        with Image.open(TMP / "sheet.png") as f:
            im = trim_white(f.convert("RGB").crop((0, round(top / 25.4 * DPI), f.width, f.height)))
        im.quantize(64).save(TMP / f"{name}.png", dpi=(DPI, DPI), optimize=True)
        return TMP / f"{name}.png"
    if name in CROPS:
        file, size, box = CROPS[name]
        with Image.open(CASE / file) as f:
            assert f.size == size, f"{file} has changed: {f.size}, the crops need reviewing"
            im = f.convert("RGBA").crop(box)
    else:
        real = "exploded" if name in META else name
        file = next(p for p in (CASE / f"{real}.png", DRAWINGS / f"{real}.png", ROOT / f"case/print/{real}.png") if p.exists())
        with Image.open(file) as f:
            im = f.convert("RGBA")
    flat = Image.new("RGB", im.size, "white")
    flat.paste(im, mask=im.getchannel("A"))
    if name in META:
        flat = split(flat, META[name])
    if name == "plates_preview":
        flat = in_two_rows(flat)
    if name not in ("closed", "back", "underside", "without_fabric"):
        flat = trim_white(flat)
    if flat.width > WIDTH_PX:
        flat = flat.resize((WIDTH_PX, round(flat.height * WIDTH_PX / flat.width)), Image.LANCZOS)
    flat.save(TMP / f"{name}.jpg", quality=88, optimize=True)
    return TMP / f"{name}.jpg"


def width_mm(name):
    """True width of a pattern, in millimetres."""
    with Image.open(open_image(name)) as i:
        return i.width / DPI * 25.4
